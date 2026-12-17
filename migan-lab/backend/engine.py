"""MI-GAN image inference. No temporal/frame-reference algorithm is used."""
import os
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[1]
MODEL_REPO = "andraniksargsyan/migan"
MODEL_FILE = "migan_pipeline_v2.onnx"
_session = None
_device = None
_lock = threading.Lock()


def release():
    global _session, _device
    _session, _device = None, None
    import gc
    gc.collect()


def session(device="auto"):
    global _session, _device
    with _lock:
        if _session is not None and device == _device:
            return _session
        model = ROOT / "models" / MODEL_FILE
        if not model.exists():
            from huggingface_hub import hf_hub_download
            hf_hub_download(MODEL_REPO, MODEL_FILE, local_dir=str(model.parent))
        # CUDA 12/cuDNN 9 DLLs installed by ORT extras, or supplied by PyTorch.
        if device != "cpu" and hasattr(ort, "preload_dlls"):
            ort.preload_dlls(directory="")
        providers = ["CPUExecutionProvider"]
        if device != "cpu" and "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "CUDAExecutionProvider")
        options = ort.SessionOptions()
        options.intra_op_num_threads = min(4, os.cpu_count() or 1)
        options.inter_op_num_threads = 1
        # Release a previous provider session before allocating a replacement.
        _session = None
        candidate = ort.InferenceSession(str(model), sess_options=options, providers=providers)
        # ORT may otherwise retry a failed CUDA run on CPU and mutate providers
        # mid-job; an explicit device request must never silently change device.
        candidate.disable_fallback()
        if device == "cuda" and "CUDAExecutionProvider" not in candidate.get_providers():
            raise RuntimeError("Không khởi tạo được CUDA. Chọn CPU/Auto hoặc kiểm tra CUDA/cuDNN; xem README.")
        _session, _device = candidate, device
        return _session


def bounds(roi, width, height):
    x, y, w, h = roi
    x1, y1 = round(x * width), round(y * height)
    x2, y2 = round((x + w) * width), round((y + h) * height)
    x1, y1 = max(0, min(width - 1, x1)), max(0, min(height - 1, y1))
    return x1, y1, max(x1 + 1, min(width, x2)), max(y1 + 1, min(height, y2))


def inpaint(frame, settings, model):
    """Explicit context crop -> 512 square -> ONNX -> ROI-only composite.

    Feeding a 512x512 image makes the ONNX pipeline's internal minimum 512
    crop cover the entire input, so the user controls the spatial context.
    Optional horizontal tiles avoid squeezing a wide subtitle band into one image.
    """
    height, width = frame.shape[:2]
    x1, y1, x2, y2 = bounds(settings.roi, width, height)
    rw, rh = x2 - x1, y2 - y1
    tile = settings.tile_width or rw
    overlap = min(settings.tile_overlap, max(0, tile - 1))
    starts = [0]
    while starts[-1] + tile < rw:
        starts.append(min(starts[-1] + tile - overlap, rw - tile))
    acc = np.zeros((rh, rw, 3), np.float32)
    weights = np.zeros((rh, rw, 1), np.float32)
    inference_seconds = 0.0
    pad_left, pad_top, pad_right, pad_bottom = getattr(settings, "context_padding", None) or (settings.context_x, settings.context_y, settings.context_x, settings.context_y)
    for offset in starts:
        a, b = x1 + offset, min(x2, x1 + offset + tile)
        left, top = max(0, a - pad_left), max(0, y1 - pad_top)
        right, bottom = min(width, b + pad_right), min(height, y2 + pad_bottom)
        crop = frame[top:bottom, left:right]
        mask = np.full(crop.shape[:2], 255, np.uint8)
        # Mask all subtitle pixels visible in the crop, including adjacent tiles.
        mask[y1 - top:y2 - top, max(0, x1 - left):min(right - left, x2 - left)] = 0
        rgb = cv2.cvtColor(cv2.resize(crop, (512, 512)), cv2.COLOR_BGR2RGB)
        small_mask = cv2.resize(mask, (512, 512), interpolation=cv2.INTER_NEAREST)
        inputs = {"image": np.ascontiguousarray(rgb.transpose(2, 0, 1)[None]),
                  "mask": np.ascontiguousarray(small_mask[None, None])}
        tick = time.perf_counter()
        prediction = model.run(None, inputs)[0]
        inference_seconds += time.perf_counter() - tick
        prediction = np.clip(prediction[0].transpose(1, 2, 0), 0, 255).astype(np.uint8)
        restored = cv2.resize(cv2.cvtColor(prediction, cv2.COLOR_RGB2BGR), (right - left, bottom - top))
        patch = restored[y1 - top:y2 - top, a - left:b - left]
        weight = np.ones((1, b - a, 1), np.float32)
        fade = min(overlap, (b - a) // 2)
        if fade and offset:
            weight[:, :fade, 0] = np.linspace(0.01, 1, fade)
        if fade and b < x2:
            weight[:, -fade:, 0] = np.linspace(1, 0.01, fade)
        acc[:, offset:offset + b - a] += patch * weight
        weights[:, offset:offset + b - a] += weight
    patch = acc / np.maximum(weights, 1e-8)
    feather = settings.feather
    if feather:
        yy, xx = np.mgrid[:rh, :rw]
        distance = np.minimum(np.minimum(xx + 1, rw - xx), np.minimum(yy + 1, rh - yy))
        alpha = np.minimum(distance.astype(np.float32) / (feather + 1), 1)[..., None]
        patch = patch * alpha + frame[y1:y2, x1:x2] * (1 - alpha)
    result = frame.copy()
    result[y1:y2, x1:x2] = np.clip(patch, 0, 255).astype(np.uint8)
    return result, inference_seconds, len(starts)
