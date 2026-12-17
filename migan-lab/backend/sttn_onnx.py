"""Adapter for VideoWipe's STTN ONNX graphs. No Torch dependency.

Temporal windows follow the neighbor/reference approach in VideoWipe, with an
additional explicit reference limit. Spatial crop follows this app's four-sided
ROI context. This is a configurable adapter, not the unmodified VideoWipe CLI.
See THIRD_PARTY.md for artifacts, provenance and licensing.
"""
import gc
import time

import cv2
import numpy as np
import onnxruntime as ort

from .engine import bounds
from .model_files import FILES, ROOT, ensure_sttn

_sessions = None
_device = None
_configuration = None


def release():
    global _sessions, _device, _configuration
    _sessions, _device, _configuration = None, None, None
    gc.collect()


def session(device, configuration=None, precision='fp32', max_workspace=False):
    global _sessions, _device, _configuration
    configuration=(precision,configuration,max_workspace)
    if _sessions is not None and device == _device and configuration == _configuration:
        return _sessions
    release()
    if precision=='fp16':
        if device=='cpu' or 'CUDAExecutionProvider' not in ort.get_available_providers():
            raise RuntimeError('STTN ONNX FP16 cần CUDA. Chọn bản ONNX FP32 để chạy CPU.')
        from .onnx_fp16 import ensure_fp16
        folder=ensure_fp16()
    else:
        folder = ensure_sttn()
    if device != "cpu":
        ort.preload_dlls(directory="")
    providers = ["CPUExecutionProvider"]
    if device != "cpu" and "CUDAExecutionProvider" in ort.get_available_providers():
        # FP32 graphs do not need CuDNN's potentially multi-GB exhaustive
        # workspace. Avoid power-of-two arena growth across dynamic T shapes.
        providers.insert(0, ("CUDAExecutionProvider", {"cudnn_conv_use_max_workspace": "1" if max_workspace else "0", "arena_extend_strategy": "kSameAsRequested"}))
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    sessions = {}
    for name in ("encoder", "transformer", "decoder"):
        model = ort.InferenceSession(str(folder / f"sttn_{name}.onnx"), sess_options=options, providers=providers)
        model.disable_fallback()
        if (device == "cuda" or precision=='fp16') and "CUDAExecutionProvider" not in model.get_providers():
            raise RuntimeError(f"STTN {name}: không khởi tạo được CUDA")
        sessions[name] = model
    _sessions, _device, _configuration = sessions, device, configuration
    return sessions


def references(center, length, neighbors, stride, limit):
    """A fixed stride grid, excluding neighbors; keep closest references up to limit.

    Sort the final subset chronologically. Count is an upper bound: a short
    scene, the stride grid and exclusions may leave fewer reference frames.
    """
    candidates = [i for i in range(0, length, stride) if i not in neighbors]
    selected = sorted(candidates, key=lambda i: (abs(i - center), i))[:limit]
    return sorted(selected)


def crop_bounds(settings, width, height):
    x1, y1, x2, y2 = bounds(settings.roi, width, height)
    l, t, r, b = settings.context_padding or (settings.context_x, settings.context_y, settings.context_x, settings.context_y)
    return max(0, x1-l), max(0, y1-t), min(width, x2+r), min(height, y2+b)


def run(model, value):
    input=model.get_inputs()[0]
    dtype=np.float16 if input.type=='tensor(float16)' else np.float32
    return model.run(None, {input.name: np.ascontiguousarray(value,dtype=dtype)})[0]


def predict(frames, settings, models, check_cancel, target_only=None):
    """Return native 640x120 BGR predictions for a bounded group of frames."""
    height, width = frames[0].shape[:2]
    left, top, right, bottom = crop_bounds(settings, width, height)
    cuts = [0]
    previous = None
    for index, frame in enumerate(frames):
        gray = cv2.cvtColor(cv2.resize(frame, (80,45)), cv2.COLOR_BGR2GRAY).astype(np.int16)
        if previous is not None and settings.scene_threshold and np.abs(gray-previous).mean() > settings.scene_threshold:
            cuts.append(index)
        previous = gray
    cuts.append(len(frames))
    predictions = [None] * len(frames)
    seconds, ref_counts, context_counts, examples = 0., [], [], []
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        check_cancel()
        if target_only is not None and not lo <= target_only < hi:
            continue
        crops = [cv2.cvtColor(cv2.resize(frame[top:bottom,left:right],(640,120)),cv2.COLOR_BGR2RGB) for frame in frames[lo:hi]]
        array = np.stack(crops).transpose(0,3,1,2).astype(np.float32) / 127.5 - 1
        tick = time.perf_counter()
        features = run(models["encoder"],array)
        seconds += time.perf_counter()-tick
        length = hi-lo
        sums = np.zeros((length,120,640,3),np.float32)
        counts = np.zeros(length,np.int32)
        radius = settings.neighbor_radius
        for center in range(0,length,radius):
            check_cancel()
            neighbors = list(range(max(0,center-radius),min(length,center+radius+1)))
            if target_only is not None and target_only-lo not in neighbors:
                continue
            refs = references(center,length,neighbors,settings.reference_stride,settings.reference_count)
            ids = neighbors+refs
            ref_counts.append(len(refs)); context_counts.append(len(ids))
            if len(examples)<8:
                examples.append(dict(center=lo+center,neighbors=[lo+i for i in neighbors],references=[lo+i for i in refs]))
            tick = time.perf_counter()
            transformed = run(models["transformer"],features[ids])
            # A single target needs only its decoder output, while preserving
            # the same transformer windows and averaging used by the full clip.
            chosen = neighbors if target_only is None else [target_only-lo]
            positions = [neighbors.index(i) for i in chosen]
            raw = run(models["decoder"],transformed[positions])
            seconds += time.perf_counter()-tick
            if raw.dtype==np.float16 and not np.isfinite(raw).all():
                raise RuntimeError('STTN ONNX FP16 sinh NaN/Inf; hãy dùng FP32 cho đoạn này.')
            # Keep image postprocessing in FP32 for both variants. Only graph
            # inference/weights change precision in the comparison.
            rgb = np.clip((np.tanh(raw.astype(np.float32,copy=False))+1)*127.5,0,255).astype(np.uint8).transpose(0,2,3,1)
            for index, image in zip(chosen,rgb):
                sums[index] += image[:,:,::-1]
                counts[index] += 1
        for index in np.flatnonzero(counts):
            predictions[lo+index] = np.clip(sums[index]/counts[index],0,255).astype(np.uint8)
    stats = dict(onnx_seconds=seconds, reference_counts=ref_counts, context_counts=context_counts,
                 scene_cuts=len(cuts)-2, windows=len(ref_counts), examples=examples,
                 crop=[left,top,right,bottom], input_frames=len(frames))
    return predictions, stats


def composite(frame, prediction, settings):
    height,width = frame.shape[:2]
    x1,y1,x2,y2 = bounds(settings.roi,width,height)
    left,top,right,bottom = crop_bounds(settings,width,height)
    restored = cv2.resize(prediction,(right-left,bottom-top))
    patch = restored[y1-top:y2-top,x1-left:x2-left].astype(np.float32)
    if settings.feather:
        rh,rw = patch.shape[:2]
        yy,xx = np.mgrid[:rh,:rw]
        distance = np.minimum(np.minimum(xx+1,rw-xx),np.minimum(yy+1,rh-yy))
        alpha = np.minimum(distance.astype(np.float32)/(settings.feather+1),1)[...,None]
        patch = patch*alpha+frame[y1:y2,x1:x2]*(1-alpha)
    output = frame.copy()
    output[y1:y2,x1:x2] = np.clip(patch,0,255).astype(np.uint8)
    return output
