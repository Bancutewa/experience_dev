"""Yao STTN_AUTO network, plus the former local FP16 streaming pipeline.

Unmasked RGB encoder, all grid references by default, uint8 predictions and
sequential 50/50 blending. Scene boundaries flush before starting a new batch.
The optional manual context mode reproduces the old source2 test crop exactly.
"""
import gc
import hashlib
import sys
import time

import cv2
import numpy as np
from .engine import ROOT, bounds
from .sttn_det import refs
from .sttn_onnx import crop_bounds, composite
from .vendor.yao_inpaint_tools import get_inpaint_area_by_mask

WEIGHT = ROOT / 'models/sttn-yao-auto/infer_model.pth'
SHA256 = 'c8408c9dd1300bd7000ea3a81b8236db89d9c0f185837781e38283c1e464675b'
_session = None
_configuration = None


def release():
    global _session, _configuration
    _session, _configuration = None, None
    gc.collect()
    torch = sys.modules.get('torch')
    cuda = getattr(torch, 'cuda', None)
    if cuda is not None and cuda.is_initialized():
        cuda.empty_cache()


def session(device, precision='fp16'):
    global _session, _configuration
    if _session is not None and _configuration == (device, precision):
        return _session
    release()
    import torch
    from .vendor.yao_auto_network import InpaintGenerator
    actual = 'cuda' if device != 'cpu' and torch.cuda.is_available() else 'cpu'
    if device == 'cuda' and actual != 'cuda':
        raise RuntimeError('STTN_AUTO Yao: PyTorch CUDA không khả dụng')
    if not WEIGHT.is_file() or hashlib.sha256(WEIGHT.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError('Thiếu/sai trọng số STTN_AUTO Yao. Chạy setup-sttn-det.cmd rồi python -m backend.download_yao_auto.')
    torch.set_num_threads(4)
    torch.backends.cudnn.benchmark = True
    network = InpaintGenerator(init_weights=False).to(actual)
    network.load_state_dict(torch.load(WEIGHT,map_location='cpu',weights_only=True)['netG'],strict=True)
    network.eval()
    # CPU always uses FP32; report the actual precision rather than requested.
    half = precision == 'fp16' and actual == 'cuda'
    if half:
        network.half()
    _session = dict(network=network, torch=torch, device=actual, precision='fp16' if half else 'fp32')
    _configuration = (device,precision)
    return _session


def context_bands(settings,width,height):
    if settings.yao_context_mode == 'manual':
        return [crop_bounds(settings,width,height)]
    x1,y1,x2,y2=bounds(settings.roi,width,height)
    mask=np.zeros((height,width),np.uint8);mask[y1:y2,x1:x2]=255
    band_height=min(height,max(1,int(width*3/16)))
    return [(0,top,width,bottom) for top,bottom,_,_ in get_inpaint_area_by_mask(width,height,band_height,mask)]


class SceneBatchReader:
    """Keep cuts and batch boundaries identical to the old full-video script."""
    def __init__(self, read_frame_at, settings, width, height):
        self.read_frame_at=read_frame_at
        self.threshold=settings.scene_threshold
        self.analysis_bottom=max(1,bounds(settings.roi,width,height)[1]-12)
        self.previous=None
        self.last_cut=0

    def read(self,start,stop,check_cancel):
        frames=[];cuts=0
        for index in range(start,stop):
            check_cancel()
            frame=self.read_frame_at(index)
            gray=cv2.resize(cv2.cvtColor(frame[:self.analysis_bottom],cv2.COLOR_BGR2GRAY),(160,90))
            difference=0 if self.previous is None else np.abs(gray.astype(np.int16)-self.previous.astype(np.int16)).mean()
            self.previous=gray
            cut=self.threshold>0 and difference>self.threshold and index-self.last_cut>=5
            if cut:
                self.last_cut=index
                if frames:
                    cuts+=1
                    break
            # read_frame_at caches a boundary frame; re-reading it at the next
            # call does not advance the decoder or count the cut twice.
            frames.append(frame)
        return frames,cuts


def predict(frames,settings,model,check_cancel,target_only=None):
    torch,network,device=model['torch'],model['network'],model['device']
    height,width=frames[0].shape[:2]
    bands=context_bands(settings,width,height)
    outputs=[f.copy() for f in frames]
    stats=dict(onnx_seconds=0.,reference_counts=[],context_counts=[],windows=0,scene_cuts=0,
               examples=[],input_frames=len(frames),crop=list(bands[0]),bands=[list(b) for b in bands])
    for left,top,right,bottom in bands:
        check_cancel()
        rgb=np.stack([cv2.cvtColor(cv2.resize(f[top:bottom,left:right],(640,120)),cv2.COLOR_BGR2RGB) for f in frames])
        tick=time.perf_counter()
        with torch.inference_mode():
            # Operation order matches the original AutoEngine, including FP16
            # normalization and conversion to uint8 before overlap blending.
            tensors=torch.from_numpy(rgb.transpose(0,3,1,2).copy()).to(device).to(torch.float16 if model['precision']=='fp16' else torch.float32)/127.5-1
            features=network.encoder(tensors)
            del tensors
            comps=[None]*len(frames)
            for center in range(0,len(frames),settings.neighbor_radius):
                check_cancel()
                neighbors=list(range(max(0,center-settings.neighbor_radius),min(len(frames),center+settings.neighbor_radius+1)))
                if target_only is not None and target_only not in neighbors:
                    continue
                references=refs(center,len(frames),neighbors,settings.reference_stride,settings.reference_count)
                transformed=network.infer(features[neighbors+references])
                prediction=torch.tanh(network.decoder(transformed[:len(neighbors)]))
                prediction=((prediction+1)*127.5).clamp(0,255).float().cpu().permute(0,2,3,1).numpy()
                stats['reference_counts'].append(len(references));stats['context_counts'].append(len(neighbors)+len(references));stats['windows']+=1
                if len(stats['examples'])<8:
                    stats['examples'].append(dict(center=center,neighbors=neighbors,references=references))
                for offset,index in enumerate(neighbors):
                    if target_only is not None and index!=target_only:
                        continue
                    image=prediction[offset].astype(np.uint8)
                    comps[index]=image if comps[index] is None else comps[index].astype(np.float32)*.5+image.astype(np.float32)*.5
            if device=='cuda':
                torch.cuda.synchronize()
        stats['onnx_seconds']+=time.perf_counter()-tick
        x1,y1,x2,y2=bounds(settings.roi,width,height)
        for index,comp in enumerate(comps):
            if comp is None:
                continue
            if settings.yao_context_mode=='manual':
                outputs[index]=composite(frames[index],cv2.cvtColor(comp.astype(np.uint8),cv2.COLOR_RGB2BGR),settings)
            else:
                # Match original script: uint8 conversion precedes native resize.
                restored=cv2.cvtColor(cv2.resize(comp.astype(np.uint8),(right-left,bottom-top)),cv2.COLOR_RGB2BGR)
                l,t,r,b=max(left,x1),max(top,y1),min(right,x2),min(bottom,y2)
                outputs[index][t:b,l:r]=restored[t-top:b-top,l-left:r-left]
    return outputs,stats
