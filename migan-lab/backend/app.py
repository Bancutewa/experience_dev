import json
import math
import os
import shutil
import subprocess
import threading
import time
import uuid
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

import cv2
import numpy as np
import psutil
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from . import engine, sttn_onnx, sttn_det, sttn_yao, sttn_vw_torch
from .resources import ram_sample, gpu_sample, torch_sample, update_peaks
from .reporting import summarize, report_text

ROOT = engine.ROOT
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
MODEL_FOLDERS = {'migan':'MI_GAN', 'sttn_onnx':'STTN_AUTO_ONNX', 'sttn_onnx_fp16':'STTN_AUTO_ONNX_FP16', 'sttn_det':'STTN_DET', 'sttn_yao':'STTN_AUTO_YAO', 'sttn_vw_torch':'STTN_AUTO_VW_TORCH'}
folder_index = {}


def job_folder(jid):
    if len(jid) != 32 or any(c not in '0123456789abcdef' for c in jid):
        raise HTTPException(404, 'Job không tồn tại')
    cached=folder_index.get(jid)
    if cached is not None and cached.parent==DATA and cached.is_dir():
        return cached
    for name in [jid, *(f'{prefix}_{jid}' for prefix in MODEL_FOLDERS.values())]:
        folder = DATA / name
        if folder.is_dir():
            folder_index[jid]=folder
            return folder
    for folder in DATA.iterdir():
        if folder.is_dir():
            try:
                item=json.loads((folder/'report.json').read_text(encoding='utf-8'))
                if item.get('id')==jid:
                    folder_index[jid]=folder
                    return folder
            except (OSError,ValueError,AttributeError):
                pass
    return DATA / jid


def output_video(folder,item):
    name=item.get('output_filename','result.mp4')
    if not isinstance(name,str) or Path(name).name!=name or not name.endswith('.mp4') or '\\' in name:
        raise ValueError('Tên video đầu ra không hợp lệ')
    return folder/name

@asynccontextmanager
async def lifespan(app):
    yield
    # A reload must not wait for a full video job to finish at Python exit.
    for item in jobs.values():
        if item["status"] in {"queued", "running", "finishing"}:
            item["cancel"] = True
    await asyncio.to_thread(executor.shutdown, wait=True, cancel_futures=True)


app = FastAPI(title="Inpainting Lab — MI-GAN / STTN AUTO / STTN DET", version="0.4.0", lifespan=lifespan)
videos = {}
jobs = {}
job_lock = threading.Lock()
executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="migan")
cv2.setNumThreads(2)


class LocalVideo(BaseModel):
    path: str


class Settings(BaseModel):
    video_id: str
    model: Literal["migan", "sttn_onnx", "sttn_onnx_fp16", "sttn_det", "sttn_yao", "sttn_vw_torch"] = "migan"
    mode: Literal["frame", "clip"] = "clip"
    roi: tuple[float, float, float, float]
    start: float = Field(0, ge=0)
    duration: float = Field(15, ge=0, le=86400)
    fps: float = Field(0, ge=0, le=120)
    context_x: int = Field(64, ge=0, le=4096)
    context_y: int = Field(96, ge=0, le=4096)
    # Optional independent left/top/right/bottom margins; retain old x/y API.
    context_padding: tuple[int, int, int, int] | None = None
    tile_width: int = Field(512, ge=0, le=4096)
    tile_overlap: int = Field(64, ge=0, le=2048)
    feather: int = Field(0, ge=0, le=64)
    device: Literal["auto", "cuda", "cpu"] = "auto"
    crf: int = Field(18, ge=0, le=40)
    preset: Literal["ultrafast", "fast", "medium", "slow"] = "fast"
    reference_count: int = Field(2, ge=-1, le=24)
    reference_stride: int = Field(10, ge=1, le=120)
    neighbor_radius: int = Field(5, ge=1, le=10)
    batch_frames: int = Field(50, ge=10, le=150)
    scene_threshold: float = Field(25, ge=0, le=255)
    mask_mode: Literal["color", "ocr_color"] = "ocr_color"
    mask_color: Literal["white_cyan", "white_cyan_yellow"] = "white_cyan"
    mask_dilation: int = Field(3, ge=0, le=15)
    mask_brightness: int = Field(190, ge=0, le=254)
    mask_legacy_filter: bool = False
    yao_precision: Literal['fp16', 'fp32'] = 'fp16'
    onnx_max_workspace: bool = False
    yao_context_mode: Literal['auto', 'manual'] = 'auto'

    @model_validator(mode="after")
    def validate_roi(self):
        x, y, w, h = self.roi
        if not all(math.isfinite(v) for v in self.roi) or min(x, y) < 0 or min(w, h) <= 0 or x + w > 1.000001 or y + h > 1.000001:
            raise ValueError("ROI phải nằm trong ảnh, dạng x,y,width,height chuẩn hoá 0..1")
        if self.model == "migan" and self.tile_width and (self.tile_width < 32 or self.tile_overlap >= self.tile_width):
            raise ValueError("Tile tối thiểu 32 px, overlap phải nhỏ hơn tile")
        if self.context_padding is not None and any(v < 0 or v > 4096 for v in self.context_padding):
            raise ValueError("Mỗi cạnh ngữ cảnh phải từ 0 đến 4096 px")
        if self.model not in {"sttn_det", "sttn_yao"} and self.reference_count < 0:
            raise ValueError("Chỉ STTN_DET / AUTO Yao hỗ trợ -1 = tham chiếu không giới hạn")
        if not all(math.isfinite(v) for v in (self.start, self.duration, self.fps, self.scene_threshold)):
            raise ValueError("Thời gian/FPS không hợp lệ")
        return self


def metadata(path):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise ValueError("Không đọc được video")
        fps = cap.get(cv2.CAP_PROP_FPS)
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        ok, frame = cap.read()
        if not ok or not math.isfinite(fps) or fps <= 0 or count <= 0:
            raise ValueError("Video không có frame/FPS hợp lệ")
        h, w = frame.shape[:2]
        return dict(width=w, height=h, fps=fps, frames=count, duration=count / fps)
    finally:
        cap.release()


def register(path):
    path = path.expanduser().resolve()
    if not path.is_file():
        raise HTTPException(400, "Không tìm thấy file video")
    if path.suffix.lower() not in {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}:
        raise HTTPException(400, "Định dạng video chưa hỗ trợ")
    try:
        info = metadata(path)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    vid = uuid.uuid4().hex
    videos[vid] = dict(id=vid, name=path.name, path=str(path), **info)
    return {**videos[vid], "url": f"/api/videos/{vid}/content"}


def get_video(vid):
    if vid not in videos:
        for item in history():
            original = item.get('source', {})
            if original.get('id') == vid and Path(original.get('path', '')).is_file():
                videos[vid] = original
                break
    if vid not in videos:
        raise HTTPException(404, "Video không tồn tại; mở lại video sau khi restart backend")
    return videos[vid]


def ffmpeg():
    binary = os.environ.get("FFMPEG_BINARY") or shutil.which("ffmpeg")
    if binary:
        return binary
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


@app.get("/api/health")
def health():
    import onnxruntime as ort
    return dict(model="MI-GAN / STTN ONNX", temporal=True, providers=ort.get_available_providers(),
                model_cached=(ROOT / "models" / engine.MODEL_FILE).exists(), ffmpeg=ffmpeg(),
                models=["migan", "sttn_onnx", "sttn_onnx_fp16", "sttn_det", "sttn_yao", "sttn_vw_torch"], masked_cached=sttn_det.WEIGHT.exists(), yao_cached=sttn_yao.WEIGHT.exists(),
                onnx_fp16_cached=(ROOT/'models/sttn-videowipe-fp16/manifest.json').is_file(),
                sttn_cached=all((ROOT / "models" / "sttn-videowipe" / name).is_file() for name in sttn_onnx.FILES))


@app.post("/api/videos/local")
def local(body: LocalVideo):
    return register(Path(body.path.strip().strip('"')))


@app.post("/api/videos/upload")
def upload(file: UploadFile):
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}:
        raise HTTPException(400, "Định dạng không hỗ trợ")
    path = DATA / (uuid.uuid4().hex + suffix)
    try:
        with path.open("wb") as stream:
            shutil.copyfileobj(file.file, stream, length=1024 * 1024)
        return register(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    finally:
        file.file.close()


@app.get("/api/videos/{vid}/content")
def source(vid: str):
    return FileResponse(get_video(vid)["path"])


@app.post("/api/jobs", status_code=202)
def create_job(body: Settings):
    video = get_video(body.video_id).copy()
    if body.start >= video["duration"]:
        raise HTTPException(400, "Thời điểm bắt đầu nằm ngoài video")
    with job_lock:
        if any(j["status"] in {"queued", "running", "finishing"} for j in jobs.values()):
            raise HTTPException(409, "Đang có job chạy. Huỷ hoặc đợi job hiện tại xong.")
        jid = uuid.uuid4().hex
        stamp=datetime.now().strftime('%Y-%m-%d_%H-%M-%S-%f')[:-3]
        base=f'{stamp}_{MODEL_FOLDERS[body.model]}'
        suffix=0
        while True:
            folder=DATA/(base if suffix==0 else f'{base}-{suffix:02}')
            try:
                folder.mkdir()
                break
            except FileExistsError:
                suffix+=1
        folder_index[jid]=folder
        jobs[jid] = dict(id=jid, status="queued", stage="Đang đợi", progress=0,
                         settings=body.model_dump(), metrics={}, cancel=False, source=video,
                         output_path=str(folder / (folder.name+'.mp4')), folder_name=folder.name,
                         export_name=folder.name,output_filename=folder.name+'.mp4',created_at=time.time())
        executor.submit(run_job, jid, video, body, folder)
    jobs[jid]['summary']=summarize(jobs[jid])
    return jobs[jid]


@app.get("/api/jobs/{jid}")
def job_status(jid: str):
    if jid not in jobs:
        saved = saved_job(jid)
        if saved is None:
            raise HTTPException(404, "Job không tồn tại")
        jobs[jid] = saved
    jobs[jid]['summary']=summarize(jobs[jid])
    if jobs[jid]['status'] in {'done','error','cancelled'}:
        jobs[jid].setdefault('urls',{})['report.txt']=f'/api/jobs/{jid}/report.txt'
    return jobs[jid]


def saved_job(jid):
    if len(jid) != 32 or any(c not in '0123456789abcdef' for c in jid):
        return None
    item=read_saved_job(job_folder(jid))
    return item if item and item['id']==jid else None


def read_saved_job(folder):
    try:
        item = json.loads((folder / 'report.json').read_text(encoding='utf-8'))
        jid=item.get('id','')
        if len(jid)!=32 or any(c not in '0123456789abcdef' for c in jid) or item.get('status') != 'done' or not output_video(folder,item).is_file():
            return None
        folder_index[jid]=folder
        item['saved_at'] = (folder / 'report.json').stat().st_mtime
        item['output_path'] = str(output_video(folder,item))
        item['export_name'] = item.get('export_name',folder.name)
        item['summary']=summarize(item)
        item.setdefault('urls',{})['report.txt']=f'/api/jobs/{jid}/report.txt'
        return item
    except (OSError, ValueError,AttributeError,TypeError):
        return None


@app.get('/api/history')
def history():
    # Reports are the durable index, including runs from older app versions.
    result = []
    for folder in DATA.iterdir():
        if folder.is_dir():
            item = read_saved_job(folder)
            if item:
                result.append(item)
    return sorted(result, key=lambda item: item['saved_at'], reverse=True)


@app.post("/api/jobs/{jid}/cancel")
def cancel(jid: str):
    job_status(jid)["cancel"] = True
    return {"ok": True}


@app.get("/api/jobs/{jid}/{filename}")
def artifact(jid: str, filename: str):
    if filename not in {"result.mp4", "before.png", "after.png", "report.json", "report.txt", "mask.png", "mask_overlay.png"}:
        raise HTTPException(404)
    item=job_status(jid)
    if filename=='report.txt' and item['status'] in {'done','error','cancelled'}:
        download=item.get('export_name',item.get('folder_name',jid))
        return Response(report_text(item),media_type='text/plain; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="{download}.txt"'})
    path = output_video(job_folder(jid),item) if filename=='result.mp4' else job_folder(jid)/filename
    # Only expose artifacts after a job finishes, so a browser never caches a partial MP4.
    if job_status(jid)["status"] != "done" or not path.is_file():
        raise HTTPException(404)
    download=item.get('export_name',item.get('folder_name',jid))
    return FileResponse(path,filename=download+'.mp4' if filename=='result.mp4' else download+'_details.json' if filename=='report.json' else filename,content_disposition_type='inline')


class Cancelled(Exception):
    pass


def run_job(jid, video, settings, folder):
    job = jobs[jid]
    started = time.perf_counter()
    stop_monitor = threading.Event()
    process = psutil.Process()
    samples = dict(**ram_sample(process), peak_gpu_device_mb=None, mean_cpu_percent=None)
    update_peaks(samples)
    job["metrics"] = dict(samples)

    def monitor():
        cpu_sum, cpu_count = 0., 0
        gpu_sum, gpu_count = 0., 0
        process.cpu_percent()
        while not stop_monitor.wait(1):
            try:
                samples.update(ram_sample(process))
                samples.update(gpu_sample())
                utilization=samples.get('gpu_utilization_percent')
                if utilization is not None:
                    gpu_sum+=utilization;gpu_count+=1
                    samples['mean_gpu_utilization_percent']=gpu_sum/gpu_count
                    samples['peak_gpu_utilization_percent']=max(samples.get('peak_gpu_utilization_percent',0),utilization)
                samples.update(torch_sample())
                cpu_sum += process.cpu_percent() / (psutil.cpu_count() or 1)
                cpu_count += 1
                samples["mean_cpu_percent"] = cpu_sum / cpu_count
                update_peaks(samples)
                # Publish even while a long encoder/transformer call has not
                # produced any frames. Do not rely on the output-frame loop.
                job["metrics"] = {**job.get("metrics", {}), **samples, 'elapsed_seconds':round(time.perf_counter()-started,2)}
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break

    watcher = threading.Thread(target=monitor, daemon=True)
    watcher.start()
    cap, encoder = None, None
    done, inference, tiles = 0, 0., 0
    temporal = dict(reference_counts=[], context_counts=[], windows=0, scene_cuts=0, examples=[], input_frames=0)
    try:
        job.update(status="running", stage="Nạp model (lần đầu có thể tải từ Hugging Face)")
        load_tick = time.perf_counter()
        if settings.model != "sttn_vw_torch":
            sttn_vw_torch.release()
        if settings.model == "migan":
            sttn_yao.release()
            sttn_onnx.release()
            sttn_det.release()
            model = engine.session(settings.device)
            providers = model.get_providers()
        elif settings.model in {"sttn_onnx", "sttn_onnx_fp16"}:
            sttn_yao.release()
            engine.release()
            sttn_det.release()
            precision='fp16' if settings.model=='sttn_onnx_fp16' else 'fp32'
            model = sttn_onnx.session(settings.device, (settings.reference_count, settings.reference_stride, settings.neighbor_radius, settings.batch_frames), precision=precision, max_workspace=settings.onnx_max_workspace)
            provider_sessions = {name: item.get_providers() for name, item in model.items()}
            providers = [p for p in model["encoder"].get_providers() if all(p in values for values in provider_sessions.values())]
            job["provider_sessions"] = provider_sessions
            job["runtime"] = {"precision": precision, "backend":"ONNX Runtime", "source":"VideoWipe v0.1.0", "fp16_conversion":"local; unsupported ops remain FP32" if precision=='fp16' else None, "cuda_conv_use_max_workspace":settings.onnx_max_workspace, "arena_extend_strategy": "kSameAsRequested"}
        elif settings.model == "sttn_vw_torch":
            sttn_yao.release(); engine.release(); sttn_onnx.release(); sttn_det.release()
            model = sttn_vw_torch.session(settings.device)
            providers = ["CUDAExecutionProvider" if sttn_vw_torch.device().startswith('cuda') else "CPUExecutionProvider"]
            job['runtime'] = dict(backend='PyTorch', algorithm='VideoWipe TorchBackend', precision='fp32 weights + autocast(transformer)', pipeline='same as STTN_AUTO ONNX', checkpoint_sha256=sttn_yao.SHA256)
        elif settings.model == "sttn_yao":
            sttn_vw_torch.release(); engine.release(); sttn_onnx.release(); sttn_det.release()
            model = sttn_yao.session(settings.device, settings.yao_precision)
            providers = ["CUDAExecutionProvider" if model['device']=='cuda' else "CPUExecutionProvider"]
            job['runtime'] = dict(backend='PyTorch', algorithm='Yao STTN_AUTO', precision=model['precision'], context_mode=settings.yao_context_mode, blend='sequential 50/50', checkpoint_sha256=sttn_yao.SHA256)
        else:
            sttn_yao.release()
            engine.release(); sttn_onnx.release()
            model = sttn_det.session(settings.device)
            providers = ["CUDAExecutionProvider" if model["device"] == "cuda" else "CPUExecutionProvider"]
            job["runtime"] = {"precision": "float32", "backend": "PyTorch", "algorithm": "Yao STTN_DET", "mask_per_frame": True}
        load_seconds = time.perf_counter() - load_tick
        if job["cancel"]:
            raise Cancelled()
        fps = settings.fps or video["fps"]
        duration = min(settings.duration or video["duration"], video["duration"] - settings.start)
        total = 1 if settings.mode == "frame" else max(1, math.ceil(duration * fps - 1e-8))
        job.update(total_frames=total, providers=providers, stage="Đang xoá vùng ROI", model=settings.model)
        cap = cv2.VideoCapture(video["path"])
        start_index = min(video["frames"] - 1, int(settings.start * video["fps"] + 1e-6))
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_index)
        current_index, cached = start_index - 1, None
        # One decoder streams original frames sequentially for both algorithms.
        def read_frame_at(output_index):
            nonlocal current_index, cached
            target = min(video["frames"] - 1, int((settings.start + output_index / fps) * video["fps"] + 1e-6))
            while current_index < target:
                if job["cancel"]:
                    raise Cancelled()
                ok, frame = cap.read()
                if not ok:
                    raise RuntimeError(f"Không giải mã được frame {current_index + 1}; video có thể là VFR hoặc hỏng")
                current_index += 1
                cached = frame
            if cached is None:
                raise RuntimeError("Không đọc được frame đầu")
            return cached

        def check_cancel():
            if job["cancel"]:
                raise Cancelled()
        height, width = video["height"], video["width"]
        if settings.mode == "clip":
            # Write directly to FFmpeg; memory stays bounded for long videos.
            # Audio comes from the same original time range, resampled fps retains duration.
            command = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0", "-ss", str(settings.start), "-i", video["path"], "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "libx264", "-preset", settings.preset, "-crf", str(settings.crf), "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(duration), "-movflags", "+faststart", str(output_video(folder,job))]
            log = (folder / "ffmpeg.log").open("wb")
            try:
                encoder = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            finally:
                log.close()
        process_tick = time.perf_counter()
        batch, predictions, batch_start, mask_batch = None, None, 0, None
        mask_seconds, mask_pixels = 0., 0
        det_bands = []
        scene_reader = sttn_yao.SceneBatchReader(read_frame_at,settings,width,height) if settings.model=='sttn_yao' else None
        for i in range(total):
            check_cancel()
            if settings.model == "migan":
                original = read_frame_at(i)
                output, seconds, tiles = engine.inpaint(original, settings, model)
            else:
                if batch is None or i >= batch_start + len(batch):
                    batch_start = i
                    # Preview gets the first temporal batch of the selected clip,
                    # just as full processing does, but emits only its first frame.
                    available = max(1, math.ceil(duration * fps - 1e-8)) if settings.mode == "frame" else total
                    stop = min(i + settings.batch_frames, available)
                    job["stage"] = f"STTN: lấy ngữ cảnh frame {i + 1}–{stop}"
                    batch_cuts = 0
                    if scene_reader is not None:
                        batch,batch_cuts = scene_reader.read(i,stop,check_cancel)
                    else:
                        batch = [read_frame_at(j) for j in range(i, stop)]
                    if settings.model in {"sttn_onnx", "sttn_onnx_fp16", "sttn_vw_torch"}:
                        predictions, stats = sttn_onnx.predict(batch, settings, model, check_cancel, target_only=0 if settings.mode == "frame" else None)
                    elif settings.model == 'sttn_yao':
                        job['stage'] = 'STTN_AUTO Yao: encoder / transformer / decoder'
                        predictions,stats=sttn_yao.predict(batch,settings,model,check_cancel,target_only=0 if settings.mode=='frame' else None)
                        stats['scene_cuts'] = batch_cuts
                        job['temporal_bands'] = stats['bands']
                    else:
                        job["stage"] = "STTN_DET: tạo mask nét chữ"
                        tick=time.perf_counter()
                        mask_batch=[]
                        for frame in batch:
                            check_cancel()
                            mask_batch.append(sttn_det.stroke_mask(frame,settings))
                        mask_seconds+=time.perf_counter()-tick
                        job["stage"] = "STTN_DET: encoder / transformer / decoder"
                        predictions,stats=sttn_det.predict(batch,mask_batch,settings,model,check_cancel,target_only=0 if settings.mode=="frame" else None)
                        mask_pixels+=stats["mask_pixels"]
                        det_bands.extend(stats["bands"])
                    for key in ("reference_counts", "context_counts"):
                        temporal[key].extend(stats[key])
                    for key in ("windows", "scene_cuts", "input_frames"):
                        temporal[key] += stats[key]
                    temporal["crop"] = stats["crop"]
                    for example in stats["examples"]:
                        if len(temporal["examples"]) < 12:
                            temporal["examples"].append({"batch_start": i, **example})
                    inference += stats["onnx_seconds"]
                original = batch[i - batch_start]
                if settings.model in {"sttn_onnx", "sttn_onnx_fp16", "sttn_vw_torch"}:
                    output = sttn_onnx.composite(original, predictions[i - batch_start], settings)
                else:
                    output = predictions[i-batch_start]
                seconds, tiles = 0., 1
                job["stage"] = "STTN: ghép vùng ROI / xuất frame"
            inference += seconds
            if i == 0:
                cv2.imwrite(str(folder / "before.png"), original)
                cv2.imwrite(str(folder / "after.png"), output)
                if settings.model == "sttn_det":
                    mask=mask_batch[0]
                    cv2.imwrite(str(folder / "mask.png"),mask)
                    overlay=original.copy(); active=mask>0
                    overlay[active]=(overlay[active].astype(np.float32)*.45+np.array([40,60,255])*.55).astype(np.uint8)
                    cv2.imwrite(str(folder / "mask_overlay.png"),overlay)
            if encoder:
                encoder.stdin.write(output.tobytes())
            done = i + 1
            elapsed = time.perf_counter() - process_tick
            job.update(progress=round(done / total * 100, 1), processed_frames=done,
                       metrics=dict(elapsed_seconds=round(time.perf_counter() - started, 2),
                                    processing_fps=round(done / max(elapsed, .001), 2),
                                    eta_seconds=round((total - done) * elapsed / done, 1), **samples))
        processing_seconds = time.perf_counter() - process_tick
        job["stage"] = "Hoàn tất mã hoá video / âm thanh"
        encoding_tick = time.perf_counter()
        if encoder:
            encoder.stdin.close()
            while encoder.poll() is None:
                if job["cancel"]:
                    raise Cancelled()
                if time.perf_counter() - encoding_tick > 180:
                    raise RuntimeError("FFmpeg quá thời gian hoàn tất 180 giây")
                time.sleep(.2)
            if encoder.returncode:
                raise RuntimeError((folder / "ffmpeg.log").read_text(errors="replace")[-3000:])
        wall = time.perf_counter() - started
        temporal_metrics = {}
        if settings.model in {"sttn_onnx", "sttn_onnx_fp16", "sttn_det", "sttn_yao", "sttn_vw_torch"}:
            temporal_metrics = dict(reference_min=min(temporal["reference_counts"], default=0),
                                    reference_max=max(temporal["reference_counts"], default=0),
                                    reference_mean=round(float(np.mean(temporal["reference_counts"])), 2) if temporal["reference_counts"] else 0,
                                    context_frames_max=max(temporal["context_counts"], default=0),
                                    temporal_windows=temporal["windows"], scene_cuts=temporal["scene_cuts"])
            job["temporal"] = {**temporal, "native_input": [432,240] if settings.model=="sttn_det" else [640,120], "reference_unit": "output frames within each scene/batch"}
        if settings.model=="sttn_det":
            temporal_metrics.update(mask_seconds=round(mask_seconds,3),mask_pixels=mask_pixels)
            job["mask"]={"mode":settings.mask_mode,"color":settings.mask_color,"dilation":settings.mask_dilation,"legacy_filter":settings.mask_legacy_filter,"bands":det_bands}
        job.update(status="finishing", stage="Lưu báo cáo", progress=100,
                   urls={name: f"/api/jobs/{jid}/{name}" for name in ["before.png", "after.png", "report.json", "report.txt"] + (["result.mp4"] if encoder else []) + (["mask.png","mask_overlay.png"] if settings.model=="sttn_det" else [])},
                   metrics=dict(total_seconds=round(wall, 3), model_load_seconds=round(load_seconds, 3),
                                processing_seconds=round(processing_seconds, 3), onnx_seconds=round(inference if settings.model in {"migan","sttn_onnx","sttn_onnx_fp16"} else 0, 3),
                                model_seconds=round(inference,3), torch_seconds=round(inference if settings.model in {"sttn_det","sttn_yao"} else 0,3),
                                encode_flush_seconds=round(time.perf_counter() - encoding_tick, 3),
                                frames=done, tiles_per_frame=tiles, output_fps=fps, duration_seconds=duration if encoder else 0,
                                processing_fps=round(done / max(processing_seconds, .001), 2),
                                end_to_end_fps=round(done / max(wall, .001), 2), **samples, **temporal_metrics))
    except Cancelled:
        job.update(status="cancelled", stage="Đã huỷ")
    except Exception as exc:
        job.update(status="error", stage="Có lỗi", error=str(exc))
    finally:
        stop_monitor.set()
        watcher.join(timeout=3)
        job["metrics"] = {**job.get("metrics", {}), **samples}
        if cap:
            cap.release()
        if encoder and encoder.poll() is None:
            encoder.kill()
            encoder.wait()
        if encoder and encoder.stdin and not encoder.stdin.closed:
            encoder.stdin.close()
        if job["status"] != "finishing":
            output_video(folder,job).unlink(missing_ok=True)
        final_status = "done" if job["status"] == "finishing" else job["status"]
        job['metrics'].setdefault('total_seconds',round(time.perf_counter()-started,3))
        job['summary']=summarize(job)
        (folder/(job.get('export_name',folder.name)+'.txt')).write_text(report_text({**job,'status':final_status}),encoding='utf-8')
        (folder / "report.json").write_text(json.dumps({**job, "status": final_status, "stage": "Hoàn tất" if final_status == "done" else job["stage"], "source": video, "notes": ["STTN_AUTO Yao dùng PyTorch FP16/FP32, không OCR/mask nét chữ; cut sẽ kết thúc nhóm, trộn50/50. MI-GAN xử lý từng frame. STTN_AUTO ONNX tách cảnh trong nhóm; STTN_DET xử lý nhóm với mask từng frame, không tự tách cảnh. Reference_count=-1 của DET lấy tất cả ứng viên trên lưới reference_stride; số không âm là mức tối đa.", "AUTO dùng ROI/context resize 640x120. DET theo lõi Yao, dải full-width từ mask resize 432x240, trộn 50/50; app bảo toàn pixel ngoài mask ở độ phân giải gốc. Preview dùng nhóm đầu của đoạn đã chọn. DET không phải pipeline 3 tile của source_STTN_15s cũ.", "VRAM là đỉnh bộ nhớ toàn GPU 0, có thể gồm ứng dụng khác; RAM/CPU thuộc backend.", "Video CFR: FPS=0 giữ FPS gốc; FPS khác resample đầu ra, không giữ frame chưa xử lý."]}, ensure_ascii=False, indent=2), encoding="utf-8")
        job.update(status=final_status, stage="Hoàn tất" if final_status == "done" else job["stage"])


FRONTEND_DIST = ROOT / "frontend" / "dist"
if (FRONTEND_DIST / "index.html").is_file():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def frontend_dev():
        return '<h1>Inpainting Lab API</h1><p>React/Vite: <a href="http://127.0.0.1:5173">http://127.0.0.1:5173</a></p><p><a href="/docs">API docs</a></p>'
