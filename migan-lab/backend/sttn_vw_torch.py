"""VideoWipe TorchBackend (verbatim encode/transform/decode logic) behind the
same ONNX-mode pipeline (sttn_onnx.predict/composite), so only the runtime differs.

TorchBackend source: https://github.com/KKenny0/videowipe/blob/09571965119cb7b975b7f32bf397c52df6aeecc3/src/videowipe/backends.py
(GPL-3.0). Kept as upstream: fp32 weights, channels_last on CUDA inputs, autocast
only around the transformer, numpy round-trip between stages. Decoder returns
raw logits; tanh/uint8 is done by the shared pipeline exactly as for ONNX.
"""
import gc
import hashlib
from types import SimpleNamespace

import numpy as np

from .sttn_yao import WEIGHT, SHA256

_session = None


def release():
    global _session
    if _session is not None:
        torch = _session['torch']
        _session = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


class _Stage:
    """Mimics the ort.InferenceSession calls used by sttn_onnx.run()."""
    def __init__(self, fn):
        self.fn = fn
    def get_inputs(self):
        return [SimpleNamespace(name='x', type='tensor(float)')]
    def run(self, _outputs, feed):
        return [self.fn(feed['x'])]


def session(device):
    global _session
    if _session is not None and _session['requested'] == device:
        return _session['stages']
    release()
    import torch
    from .vendor.videowipe_sttn import InpaintGenerator
    actual = 'cuda:0' if device != 'cpu' and torch.cuda.is_available() else 'cpu'
    if device == 'cuda' and actual == 'cpu':
        raise RuntimeError('VideoWipe TorchBackend: PyTorch CUDA không khả dụng')
    if not WEIGHT.is_file() or hashlib.sha256(WEIGHT.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError('Thiếu/sai detext_trial.pth (= infer_model.pth). Chạy python -m backend.download_yao_auto.')
    dev = torch.device(actual)
    # --- TorchBackend.__init__ ---
    model = InpaintGenerator().to(dev)
    data = torch.load(WEIGHT, map_location=dev, weights_only=True)
    model.load_state_dict(data['netG'])
    model.eval()

    # --- TorchBackend.encode ---
    def encode(tensor):
        with torch.no_grad():
            t = torch.from_numpy(np.ascontiguousarray(tensor)).to(dev)
            if t.is_cuda:
                t = t.to(memory_format=torch.channels_last)
            feats = model.encoder(t)
        return feats.cpu().numpy()

    # --- TorchBackend.transform ---
    def transform(feats):
        with torch.no_grad():
            t = torch.from_numpy(np.ascontiguousarray(feats)).to(dev)
            if t.is_cuda:
                t = t.to(memory_format=torch.channels_last)
            with torch.cuda.amp.autocast(enabled=t.is_cuda):
                result = model.infer(t)
        return result.cpu().numpy()

    # --- TorchBackend.decode, minus tanh/uint8 (done by shared pipeline) ---
    def decode(feats):
        with torch.no_grad():
            t = torch.from_numpy(np.ascontiguousarray(feats)).to(dev)
            return model.decoder(t).float().cpu().numpy()

    stages = dict(encoder=_Stage(encode), transformer=_Stage(transform), decoder=_Stage(decode))
    _session = dict(requested=device, device=actual, torch=torch, model=model, stages=stages)
    return stages


def device():
    return _session['device'] if _session else None
