"""STTN_DET adapter following YaoFANGUK's masked PyTorch inference.

432x240 input, mask before encoder AND masked transformer, neighbor/reference
windows, uint8-before-composition and 50/50 overlap blending follow upstream.
The app extends the call to accept masks per frame and restores native pixels
outside the actual masks, avoiding an extra resize of unmasked background.
"""
import gc
import hashlib
import sys
import time

import cv2
import numpy as np

from .engine import ROOT, bounds

WEIGHT = ROOT / "models/sttn-masked/sttn.pth"
SHA256 = "25b0c2c30042d82efd1893bd42ec726764262d94115393a1718f8d65d2a7817b"
_session = None
_device = None
_ocr = None


def release():
    global _session, _device, _ocr
    _session, _device, _ocr = None, None, None
    gc.collect()
    torch = sys.modules.get("torch")
    if torch is not None and torch.cuda.is_available():
        torch.cuda.empty_cache()


def session(device):
    global _session, _device
    if _session is not None and device == _device:
        return _session
    release()
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("Chạy setup-sttn-det.cmd để cài PyTorch cho STTN_DET.") from exc
    from .vendor.sttn_network import InpaintGenerator
    if not WEIGHT.is_file():
        raise RuntimeError("Thiếu models/sttn-masked/sttn.pth. Xem README phần STTN_DET.")
    if hashlib.sha256(WEIGHT.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError("Trọng số STTN_DET không khớp SHA-256 đã kiểm tra")
    actual = "cuda" if device != "cpu" and torch.cuda.is_available() else "cpu"
    if device == "cuda" and actual != "cuda":
        raise RuntimeError("STTN_DET cần PyTorch CUDA; hãy chọn CPU hoặc cài bản CUDA")
    torch.set_num_threads(4)
    torch.backends.cudnn.benchmark = True
    network = InpaintGenerator(init_weights=False).to(actual)
    network.load_state_dict(torch.load(WEIGHT, map_location="cpu", weights_only=True)["netG"], strict=True)
    network.eval()
    _session = dict(network=network, device=actual, torch=torch)
    _device = device
    return _session


def ocr_engine():
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1,
                        det_limit_type="max", det_limit_side_len=960,
                        use_cls=False, use_rec=False)
    return _ocr


def stroke_mask(frame, settings):
    """White/cyan + 3px dilation reproduces the original stroke rule.

    OCR is outside STTN_DET, just as in Yao's workflow. The legacy preset uses
    the original detector-box/recognition filters, scaled to the chosen ROI.
    Color-only mode does not run OCR and can be used on a manual narrow ROI.
    """
    height, width = frame.shape[:2]
    x1, y1, x2, y2 = bounds(settings.roi, width, height)
    boxes = [(x1,y1,x2-1,y2-1)]
    if settings.mask_mode == "ocr_color":
        engine = ocr_engine()
        result, _ = engine(frame[y1:y2,x1:x2], use_cls=False, use_rec=False)
        boxes = []
        if result is not None:
            for polygon in result:
                x,y,w,h = cv2.boundingRect(np.asarray(polygon).astype(int))
                x += x1; y += y1
                if settings.mask_legacy_filter and (width,height,x1,y1,x2,y2)==(852,480,0,375,852,445):
                    # Original source.mp4 filter: band y375:445, centre
                    # y387:436; bbox padded 5x4 and clamped y385:442.
                    if not (w>=23 and 16<=h<=65 and y1+12<=y+h/2<=y1+61 and x<x1+(x2-x1)-42 and x+w>x1+45):
                        continue
                    b=(max(x1,x-5),max(y1+10,y-4),min(x2-1,x+w+5),min(y2-3,y+h+4))
                else:
                    b=(max(x1,x-5),max(y1,y-4),min(x2-1,x+w+5),min(y2-1,y+h+4))
                a,c,d,e = b
                recognized, _ = engine(frame[c:e+1,a:d+1],use_det=False,use_cls=False,use_rec=True)
                valid = recognized and any((score>=.65 and any('\u4e00'<=ch<='\u9fff' for ch in text)) or
                                           (score>.7 and sum(ch.isalpha() for ch in text)>=2) for text,score in recognized)
                if valid:
                    boxes.append(b)
    mask = np.zeros((height,width),np.uint8)
    for l,t,r,bottom in boxes:
        pixels = frame[t:bottom+1,l:r+1].astype(np.int16)
        if not pixels.size:
            continue
        blue,green,red = cv2.split(pixels)
        white = (np.minimum(np.minimum(blue,green),red)>settings.mask_brightness) & (np.maximum(np.maximum(blue,green),red)-np.minimum(np.minimum(blue,green),red)<65)
        cyan = (blue>160)&(green>130)&(red<195)&(blue-red>40)
        stroke = white|cyan
        if settings.mask_color == "white_cyan_yellow":
            stroke |= (red>160)&(green>130)&(blue<150)&(red-blue>40)
        local = stroke.astype(np.uint8)*255
        if settings.mask_dilation:
            size = 2*settings.mask_dilation+1
            local = cv2.dilate(local,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(size,size)))
        mask[t:bottom+1,l:r+1] |= local
    return mask


def refs(center, length, neighbors, stride, limit):
    selected = [i for i in range(0,length,stride) if i not in neighbors]
    if limit >= 0:
        selected = sorted(sorted(selected,key=lambda i:(abs(i-center),i))[:limit])
    return selected


def predict(frames, masks, settings, model, check_cancel, target_only=None):
    from .vendor.yao_inpaint_tools import get_inpaint_area_by_mask
    torch, network, device = model["torch"], model["network"], model["device"]
    height,width = frames[0].shape[:2]
    split_h = min(height,max(1,int(height*5/9) if height>width else int(width*5/18)))
    union = np.maximum.reduce(masks)
    bands = get_inpaint_area_by_mask(width,height,split_h,union)
    outputs = [frame.copy() for frame in frames]
    stats = dict(onnx_seconds=0., reference_counts=[], context_counts=[], windows=0, scene_cuts=0,
                 examples=[], input_frames=len(frames), crop=[0,0,width,height], bands=[],
                 mask_pixels=sum(int(np.count_nonzero(mask)) for mask in masks))
    for band in bands:
        check_cancel()
        top,bottom = band[:2]
        stats["bands"].append([0,top,width,bottom])
        # Upstream Stack converts BGR to RGB, ToTorchFormatTensor /255,
        # then *2-1. Resize masks LINEAR as in the referenced implementation.
        rgb = np.stack([cv2.cvtColor(cv2.resize(f[top:bottom],(432,240)),cv2.COLOR_BGR2RGB) for f in frames])
        resized_masks = np.stack([cv2.resize(m[top:bottom],(432,240)) for m in masks])
        binary = (resized_masks>.5).astype(np.uint8)[...,None]
        tick=time.perf_counter()
        with torch.inference_mode():
            tensors = (torch.from_numpy(rgb.transpose(0,3,1,2).copy()).float().div(255)*2-1).to(device)
            mt = (torch.from_numpy(resized_masks[:,None].copy()).float().div(255)>.5).float().to(device)
            features = network.encoder(tensors*(1-mt))
            comps=[None]*len(frames)
            for center in range(0,len(frames),settings.neighbor_radius):
                check_cancel()
                neighbors=list(range(max(0,center-settings.neighbor_radius),min(len(frames),center+settings.neighbor_radius+1)))
                if target_only is not None and target_only not in neighbors:
                    continue
                reference = refs(center,len(frames),neighbors,settings.reference_stride,settings.reference_count)
                ids=neighbors+reference
                stats["reference_counts"].append(len(reference));stats["context_counts"].append(len(ids));stats["windows"]+=1
                if len(stats["examples"])<8:
                    stats["examples"].append(dict(center=center,neighbors=neighbors,references=reference))
                transformed=network.infer(features[ids],mt[ids])
                pred=torch.tanh(network.decoder(transformed[:len(neighbors)]))
                pred=((pred+1)/2).cpu().permute(0,2,3,1).numpy()*255
                for offset,index in enumerate(neighbors):
                    if target_only is not None and index!=target_only:
                        continue
                    image=pred[offset].astype(np.uint8)*binary[index]+rgb[index]*(1-binary[index])
                    comps[index]=image if comps[index] is None else comps[index].astype(np.float32)*.5+image.astype(np.float32)*.5
            if device=="cuda":
                torch.cuda.synchronize()
        stats["onnx_seconds"]+=time.perf_counter()-tick
        for index, comp in enumerate(comps):
            if comp is None:
                continue
            restored=cv2.cvtColor(cv2.resize(comp,(width,bottom-top)).astype(np.uint8),cv2.COLOR_RGB2BGR)
            # Native mask guard keeps pixels outside letters exactly unchanged.
            active=masks[index][top:bottom]>0
            outputs[index][top:bottom][active]=restored[active]
    stats["crop"]=[0,min((b[1] for b in stats["bands"]),default=0),width,max((b[3] for b in stats["bands"]),default=height)]
    return outputs,stats
