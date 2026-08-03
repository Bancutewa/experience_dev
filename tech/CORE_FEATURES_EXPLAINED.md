# Tổng Hợp Các Chức Năng Quan Trọng & Hướng Giải Quyết Chi Tiết (ClipFlow AI)

> **Đường dẫn repo:** `c:\project\tool-cutclip\tool-reup-video`  
> **Tệp tài liệu:** `tian-context/CORE_FEATURES_EXPLAINED.md`  
> **Ngày cập nhật:** 03/08/2026

---

## 📋 Danh Sách Các Chức Năng Quan Trọng Được Phân Tích

1. **Chức năng 1:** Tải & Chuẩn hóa Video Nguồn (Downloader, Cookie Auto-refresh, HEVC Transcode)
2. **Chức năng 2:** Thuật toán Căn chỉnh Thời lượng Audio - Video (Localization Alignment & Speed Adjustment)
3. **Chức năng 3:** Động cơ Biên tập & Trộn Audio/Video đa luồng bằng FFmpeg Engine (`editor.py`)
4. **Chức năng 4:** Hệ thống Hàng chờ Task Ngầm & Ngắt Lệnh Ngay Lập Tức (Async Worker Registry & Killable Subprocess)
5. **Chức năng 5:** Thuật toán Trích xuất Highlight theo Hook-First Policy & Xử lý LLM Robust (`highlights.py`)
6. **Chức năng 6:** Cơ chế State Machine trên SQLite & Phục hồi khi Crash Server (`project_queue.py`)
7. **Chức năng 7:** Cơ chế Điều chỉnh Nhịp Giọng đọc & Đèn Báo Trạng Thái Traffic Light (Adaptive Voice Tempo)
8. **Chức năng 8:** Kiến trúc Tổng thể Hệ thống, Triết lý Human-in-the-Loop & Provider LLM Linh Hoạt (`project_orchestrator.py`)

---

## 1. Tải & Chuẩn Hóa Video Nguồn (Ingest Pipeline)

### 🔴 Vấn đề cần giải quyết:
- Link video từ TikTok, Douyin, YouTube, Facebook Reel có cấu trúc mã hóa khác nhau, thường bị chặn bởi Captcha hoặc Cookie hết hạn.
- YouTube giới hạn độ phân giải 360p nếu không có PO Token (Proof of Origin).
- Trình duyệt và một số công cụ mã hóa không đọc được định dạng video HEVC (H.265) hoặc ProRes (bị đen hình hoặc chỉ có tiếng).

### 🟢 Hướng giải quyết (Step-by-step):
1. **Bước 1 (Cookie Management):** Dùng Playwright chạy Chromium ngầm để tự động lấy & refresh cookie Douyin/TikTok định kỳ.
2. **Bước 2 (PO Token Provider):** Bật một node service nhỏ bằng Node.js để sinh `po_token` gửi kèm theo `yt-dlp` để tải YouTube 1080p/4K.
3. **Bước 3 (Tải Video & Kiểm tra Codec):** Dùng `yt-dlp` tải video về `storage/`. Dùng `ffprobe` kiểm tra video codec (`_probe_video_codec`).
4. **Bước 4 (Transcode HEVC $\rightarrow$ H.264):** Nếu video gốc dùng codec `hevc` / `h265`, hệ thống gọi FFmpeg chuyển đổi về `libx264` + `yuv420p` để tương thích 100% với HTML5 video player và các tool xử lý tiếp theo.

### 💻 Code thực tế từ hệ thống (`backend/app/pipeline/downloader.py`):

```python
def _transcode_hevc_if_needed(path: Path, media_format: Optional[str] = None) -> Path:
    """Chuyển mã file HEVC/H.265 (nếu có) sang H.264 để trình duyệt không bị đen hình.

    Douyin/TikTok thường trả về video HEVC; Chrome/Firefox chỉ phát audio / đen hình.
    """
    if (media_format or "mp4").lower() not in ("mp4", "m4v", ""):
        return path
    if path.suffix.lower() not in (".mp4", ".m4v", ".mov"):
        return path
    codec = _probe_video_codec(path)
    if not codec or codec not in ("hevc", "h265", "hev1", "hvc1"):
        return path

    out = path.with_name(f"{path.stem}_h264.mp4")
    log.info("transcoding HEVC→H.264 for browser play: %s", path.name)
    try:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(path),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                str(out),
            ],
            capture_output=True,
            text=True,
            timeout=1800,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        log.warning("HEVC transcode failed for %s: %s", path, exc)
        if out.exists():
            try:
                out.unlink()
            except OSError:
                pass
        return path

    if proc.returncode != 0 or not out.is_file() or out.stat().st_size < 1000:
        log.warning("HEVC transcode non-zero for %s: %s", path, (proc.stderr or "")[-400:])
        if out.exists():
            try:
                out.unlink()
            except OSError:
                pass
        return path

    try:
        path.unlink()
    except OSError:
        pass
    final = path if path.suffix.lower() == ".mp4" else path.with_suffix(".mp4")
    try:
        out.replace(final)
    except OSError:
        return out
    log.info("HEVC transcode done → %s", final.name)
    return final
```

---

## 2. Thuật Toán Căn Chỉnh Thời Lượng Audio - Video (Localization Alignment)

### 🔴 Vấn đề cần giải quyết:
Khi dịch kịch bản từ tiếng Trung sang tiếng Việt và dùng giọng TTS để lồng tiếng:
- Tiếng Việt thường dài hơn tiếng Trung từ 20% - 40%.
- Giọng TTS đọc bị trễ so với hình ảnh video gốc (khung hình đã chuyển sang cảnh khác nhưng tiếng cũ vẫn đang đọc).

### 🟢 Hướng giải quyết (Step-by-step):

```mermaid
flowchart TD
    DurationDiff{Độ lệch thời lượng\nTTS vs Video gốc}
    DurationDiff -->|TTS dài hơn ít < 15%| AudioSpeedup[Co/giãn tốc độ đọc TTS\natempo filter hoặc rubberband]
    DurationDiff -->|TTS dài hơn nhiều > 15%| SlowVideo[Tự động làm chậm đoạn Video gốc\nsetpts filter trên từng clip -> Concat]
```

1. **Bước 1 (Tính toán độ lệch):** So sánh `planned_end` của câu gốc và độ dài thực tế của file TTS vừa sinh (`target_time`).
2. **Bước 2 (Căn chỉnh Audio):** Áp dụng bộ lọc `pyrubberband` (hoặc `atempo` trong FFmpeg) để tăng tốc độ đọc của TTS lên tối đa 1.15x (nghe vẫn tự nhiên, không bị méo tiếng).
3. **Bước 3 (Căn chỉnh Video - Cut & Slow Video Clip):** Nếu TTS vẫn dài hơn khung hình dù đã tăng tốc độ đọc, hệ thống cắt video thành từng clip tương ứng với từng segment, áp dụng bộ lọc `setpts` trong FFmpeg để kéo chậm đoạn video đó, sau đó ghép (concat) lại thành video hoàn chỉnh.

### 💻 Code thực tế từ hệ thống (`backend/app/services/tts_services/alignment.py`):

```python
def _cut_video_get_duration(
    idx: int,
    task: Dict[str, Any],
    novoice_mp4: str,
    preset: str,
    crf: str,
    fps_mode: List[str],
) -> Dict[str, Any]:
    """
    Cắt một phân đoạn từ video gốc (đã tắt tiếng), tự động kéo chậm khung hình (PTS slow-down)
    nếu giọng đọc TTS mới dài hơn khung hình gốc.

    Chạy song song trong ProcessPoolExecutor.
    """
    task["actual_duration"] = 0

    input_video_path = Path(novoice_mp4).resolve().as_posix()
    source_duration_ms = task["end"] - task["start"]
    if source_duration_ms <= 0:
        return task

    target_duration_ms = task.get("target_time", source_duration_ms)
    ss_time = ms_to_time_string(ms=task["start"], sepflag=".")
    source_duration_s = source_duration_ms / 1000.0
    pts_factor = task.get("pts", 1.0)

    cmd = [
        "-y",
        "-ss", ss_time,
        "-t", f"{source_duration_s:.6f}",
        "-i", input_video_path,
    ]

    # Nếu pts_factor != 1.0 (cần làm chậm/nhanh video), áp dụng filter setpts
    if abs(pts_factor - 1.0) > 0.001:
        cmd.extend(["-filter:v", f"setpts={pts_factor:.6f}*PTS"])

    cmd.extend([
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", crf,
        "-an",  # Không chứa luồng audio
    ])
    cmd.extend(fps_mode)
    cmd.append(task["filename"])

    # Thực thi lệnh FFmpeg cắt và xử lý tốc độ clip
    run_ffmpeg(cmd)
    
    # Đo lại thời lượng thực tế của clip vừa cắt
    actual_dur_s = get_video_duration(task["filename"])
    task["actual_duration"] = int(round(actual_dur_s * 1000))
    return task
```

---

## 3. Động Cơ Biên Tập & Trộn Audio/Video Đa Luồng (`editor.py`)

### 🔴 Vấn đề cần giải quyết:
Để tạo ra một video hoàn chỉnh, hệ thống phải kết hợp cùng lúc nhiều xử lý nặng:
- Đổi tỉ lệ khung hình (Crop/Scale sang 9:16, 16:9, 1:1).
- Chèn phụ đề Hardcode (.ass).
- Trộn 3 nguồn âm thanh khác nhau: **Giọng lồng TTS mới** + **Nhạc nền BGM gốc** (đã tách) + **Giọng gốc** (giảm volume làm nền/ducking).

### 🟢 Hướng giải quyết (Step-by-step):
Sử dụng **Complex Filter Graph của FFmpeg** để xử lý tất cả các luồng trong **ĐÚNG 1 LẦN ENCODE** (tránh encode lại nhiều lần làm suy giảm chất lượng video).

```
Inputs:
 [0:v] Video gốc ────────> [scale & crop] ──> [burn ass sub] ──> Output Video
 [1:a] Giọng đọc TTS ────> [volume=1.0] ──┐
 [2:a] Nhạc nền BGM ────> [volume=0.3] ──┼─> [amix/amerge] ────> Output Audio
 [3:a] Giọng gốc ────────> [volume=0.05] ─┘
```

### 💻 Code thực tế từ hệ thống (`backend/app/pipeline/editor.py`):

```python
def extract_audio(input_path: str, output_path: str) -> str:
    """Tách audio nguồn về PCM 44.1 kHz stereo chuẩn cho Demucs / Whisper."""
    _run(
        [
            settings.ffmpeg_bin,
            "-y",
            "-i",
            input_path,
            "-vn",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            output_path,
            "-loglevel",
            "error",
        ]
    )
    return output_path


def render_clip(
    video_path: str,
    start_sec: float,
    end_sec: float,
    output_path: str,
    *,
    aspect_ratio: str = "9:16",
    subtitle_path: Optional[str] = None,
    original_volume: float = 1.0,
) -> str:
    """Cắt một phân đoạn video, crop tỉ lệ khung hình, burn phụ đề .ass và xuất MP4."""
    duration = end_sec - start_sec
    cmd = [
        settings.ffmpeg_bin,
        "-y",
        "-ss", f"{start_sec:.3f}",
        "-t", f"{duration:.3f}",
        "-i", video_path,
    ]

    vf_filters = []
    # 1. Scale và Crop khung hình theo aspect ratio (ví dụ 9:16 = 1080x1920)
    w, h = ASPECT_DIMS.get(aspect_ratio, (1080, 1920))
    vf_filters.append(f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}")

    # 2. Chèn phụ đề .ass trực tiếp vào khung hình (Burn-in Subtitle)
    if subtitle_path and Path(subtitle_path).exists():
        escaped = subtitle_path.replace("\\", "/").replace(":", "\\:")
        vf_filters.append(f"ass='{escaped}'")

    cmd.extend(["-vf", ",".join(vf_filters)])

    # 3. Điều chỉnh âm lượng audio và encode H.264 + AAC
    if original_volume != 1.0:
        cmd.extend(["-af", f"volume={original_volume:.2f}"])

    cmd.extend(_VIDEO_ENC)  # ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"]
    cmd.extend(_AUDIO_ENC)  # ["-c:a", "aac", "-b:a", "128k"]
    cmd.extend(["-r", str(_FPS), output_path])

    _run(cmd)
    return output_path
```

---

## 4. Hệ Thống Task Ngầm & Ngắt Lệnh Tức Thì (Run Registry & Subprocess Abort)

### 🔴 Vấn đề cần giải quyết:
- Các lệnh như Whisper bóc băng, Demucs tách nhạc hay FFmpeg render chạy rất lâu (từ vài phút đến hàng chục phút).
- Khi người dùng bấm nút **Hủy (Stop/Pause)** trên giao diện, nếu không xử lý khéo, các tiến trình con (subprocess) của FFmpeg/Python vẫn sẽ tiếp tục chạy ngầm, gây lãng phí CPU/RAM hoặc treo server.

### 🟢 Hướng giải quyết (Step-by-step):
1. **Bước 1 (Context Tracking):** Sử dụng `ContextVar` trong Python (`_current_project_id`) để theo dõi `project_id` hiện tại của worker thread đang chạy.
2. **Bước 2 (Subprocess Registry):** Mỗi khi khởi chạy một lệnh CLI (`ffmpeg`, `whisper_cli`, `demucs_cli`), tiến trình được tạo với `start_new_session=True` và đăng ký vào `_runs[project_id].processes`.
3. **Bước 3 (Signal Termination):** Khi nhận lệnh Cancel từ API (`request_stop`), hệ thống phát tín hiệu `SIGTERM` tới Process Group của task đó, chờ 2 giây grace period rồi ném `SIGKILL` nếu chưa dừng, đồng thời quăng ngoại lệ `ProjectStopped`.

### 💻 Code thực tế từ hệ thống (`backend/app/workers/run_registry.py`):

```python
_current_project_id: ContextVar[int | None] = ContextVar(
    "run_registry_project_id", default=None
)

@dataclass
class _RunState:
    project_id: int
    action: str
    stop_requested: bool = False
    processes: list[subprocess.Popen] = field(default_factory=list)

_runs: dict[int, _RunState] = {}


def run_command(
    argv: Sequence[str],
    *,
    project_id: int | None = None,
    timeout: float | None = None,
    cwd: str | os.PathLike[str] | None = None,
    env: Mapping[str, str] | None = None,
    capture_output: bool = True,
    text: bool = True,
    check: bool = False,
) -> subprocess.CompletedProcess:
    """Thực thi một lệnh CLI (FFmpeg/Whisper/Demucs) dưới dạng killable process group."""
    pid = int(project_id) if project_id is not None else current_project_id()
    cmd = list(argv)
    
    # Nếu không gán project_id (chạy test/script lẻ) -> Chạy subprocess.run bình thường
    if pid is None:
        return subprocess.run(cmd, capture_output=capture_output, text=text, timeout=timeout, cwd=cwd, env=env, check=check)

    # Nếu người dùng đã bấm Cancel từ trước -> Dừng ngay lập tức
    if is_stop_requested(pid):
        raise ProjectStopped()

    # Khởi tạo subprocess với session riêng để quản lý Process Group
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
        text=text,
        cwd=cwd,
        env=dict(env) if env is not None else None,
        start_new_session=True,
    )

    # Đăng ký process vào registry để sẵn sàng ngắt khi người dùng bấm Stop
    register_process(pid, proc)
    try:
        out, err = proc.communicate(timeout=timeout)
    finally:
        unregister_process(pid, proc)

    # Sau khi chạy xong, kiểm tra lại xem có yêu cầu ngắt hay không
    if is_stop_requested(pid):
        raise ProjectStopped()

    return subprocess.CompletedProcess(args=cmd, returncode=proc.returncode, stdout=out, stderr=err)


def request_stop(project_id: int) -> None:
    """Tiêu diệt tức thì toàn bộ tiến trình con thuộc về project_id."""
    pid = int(project_id)
    with _lock:
        state = _runs.get(pid)
        if state is None:
            return
        state.stop_requested = True
        procs = list(state.processes)

    for proc in procs:
        _kill_process(proc)


def _kill_process(proc: subprocess.Popen) -> None:
    """Gửi SIGTERM -> Chờ 2 giây grace period -> Gửi SIGKILL nếu chưa tắt."""
    if proc.poll() is not None:
        return
    pgid = os.getpgid(proc.pid) if hasattr(os, "getpgid") else None

    # Gửi SIGTERM
    if pgid:
        os.killpg(pgid, signal.SIGTERM)
    else:
        proc.terminate()

    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return
        time.sleep(0.05)

    # Ép buộc diệt bằng SIGKILL nếu quá 2s grace period
    if pgid:
        os.killpg(pgid, signal.SIGKILL)
    else:
        proc.kill()
```

---

---

## 5. Thuật Toán Trích Xuất Highlight theo Hook-First Policy & Xử Lý LLM Robust (`highlights.py`)

### 🔴 Vấn đề cần giải quyết:
- Video ngắn (Short-form video như TikTok/Reels) sống chết ở 3 giây đầu tiên. Nếu chọn đoạn thông tin hay nhưng mở đầu chậm chạp, video sẽ bị bỏ qua ngay lập tức.
- Model LLM (như OpenAI / DeepSeek / MiniMax) khi trả về response JSON thường mắc lỗi định dạng như dính markdown fence (```json), thừa dấu phẩy (trailing comma), hoặc trả thêm text tự do làm vỡ JSON parser chuẩn.
- Các video dài (dạng podcast / webinar) có transcript vượt quá giới hạn context window của LLM.

### 🟢 Hướng giải quyết (Step-by-step):
1. **Chấm điểm 4 chiều (Hook-First Policy):** Đánh giá ứng viên theo công thức trọng số:
   $$\text{Score} = 0.40 \times \text{Hook} + 0.25 \times \text{Insight} + 0.20 \times \text{Emotion} + 0.15 \times \text{Completeness}$$
   Khi điểm tổng gần bằng nhau (trong khoảng margin), đoạn có **Hook score** cao hơn sẽ được ưu tiên xếp trước.
2. **Chunking Transcript:** Chia transcript dài thành các đoạn nhỏ (`_chunk_segments`, tối đa 12,000 ký tự/chunk), cho LLM chọn lọc/tóm tắt từng chunk trước khi tổng hợp danh sách điểm highlight cuối cùng.
3. **Parse JSON Phòng Thủ (Defensive LLM Parsing):** Hàm `parse_candidates()` áp dụng chuỗi gỡ rào phòng thủ:
   - Gỡ bỏ fence Markdown ```json ... ```.
   - Sử dụng regex / parser loại bỏ dấu phẩy thừa trước dấu `}` hoặc `]`.
   - Trích xuất vùng JSON object `{...}` dựa trên đếm cân bằng ngoặc.
4. **Lọc Trùng Lấp (Overlap Filter):** `normalize_candidates()` lọc bỏ các ứng viên có thời gian trùng lấp nhau trên 50%, đảm bảo các đoạn highlight đa dạng.

### 💻 Code thực tế từ hệ thống (`backend/app/pipeline/highlights.py`):

```python
SCORE_WEIGHTS = {
    "hook": 0.40,        # Sức hút / câu mở đầu trong ~3 giây đầu
    "insight": 0.25,     # Giá trị thông tin / kiến thức
    "emotion": 0.20,     # Cảm xúc / kịch tính
    "completeness": 0.15 # Độ trọn vẹn của phân đoạn
}

def rank_candidates(candidates: list[HighlightCandidate]) -> list[HighlightCandidate]:
    """Xếp hạng candidate: Score cao đứng trước; nếu score xấp xỉ thì Hook cao hơn thắng."""
    return sorted(candidates, key=_rank_key, reverse=True)

def _rank_key(item: HighlightCandidate) -> tuple[int, int, float]:
    score_bucket = int(item.score // SCORE_TIE_MARGIN)
    return (score_bucket, item.hook_score, item.score)
```

---

## 6. Cơ Chế State Machine trên SQLite & Phục Hồi Khi Crash Server (`project_queue.py`)

### 🔴 Vấn đề cần giải quyết:
- Ứng dụng là **Local-First**, chạy trên máy cá nhân của người dùng. Việc bắt buộc cài đặt Redis/Celery là quá đỗi rườm rà (over-engineering).
- Nếu máy tính bị sập nguồn hoặc tắt ứng dụng đột ngột giữa chừng (khi đang bóc băng hay render), công việc không được làm mất tiến độ đã duyệt của người dùng.

### 🟢 Hướng giải quyết (Step-by-step):
1. **Lưu State trong DB:** Sử dụng SQLite `app.db` làm nguồn sự thật duy nhất (Single Source of Truth). Cột `status` trong table lưu trạng thái hiện tại (`transcribing`, `translating`, `awaiting_review`, `queued_for_render`, v.v.).
2. **State Machine Resolver:** Hàm `pending_action_for_status(status)` ánh xạ duy nhất mỗi trạng thái DB về đúng action tương ứng cần thực thi.
3. **In-memory Daemon Worker:** Hàng đợi task nền dùng `queue.Queue` thuần của Python với thread daemon nhẹ nhàng.
4. **Crash Recovery (`requeue_pending`):** Khi hệ thống khởi động lại, `requeue_pending()` quét toàn bộ DB tìm các project đang ở trạng thái dang dở (pending/queued) và tự động đưa lại vào `queue.Queue` để tiếp tục chạy từ đúng bước đó.
5. **Vòng đời DB Session với `owns_session` Pattern:** Mỗi hàm orchestrator tự quản lý session DB an toàn: tự tạo session mới nếu chạy từ worker, hoặc tái sử dụng session có sẵn nếu gọi từ API test.

### 💻 Code thực tế từ hệ thống (`backend/app/pipeline/project_queue.py` & `main.py`):

```python
# Phục hồi job dở dang khi restart ứng dụng (main.py)
worker.start_workers()
project_queue.start()
requeued = project_queue.requeue_pending()
log.info("Requeued %d pending project tasks on startup", requeued)

# Ánh xạ trạng thái DB sang Action (project_queue.py)
def pending_action_for_status(status: str) -> str | None:
    STATUS_ACTION_MAP = {
        "queued_for_analyze": "analyze",
        "queued_for_translate": "translate",
        "queued_for_tts": "tts",
        "queued_for_render": "render",
    }
    return STATUS_ACTION_MAP.get(status)
```

---

## 7. Cơ Chế Điều Chỉnh Nhịp Giọng Đọc & Đèn Báo Trạng Thái Traffic Light (Adaptive Voice Tempo)

### 🔴 Vấn đề cần giải quyết:
- Giọng TTS tiếng Việt khi lồng tiếng thường bị ép tốc độ quá nhanh nếu câu dịch dài hơn thời lượng video gốc, dẫn đến âm thanh bị méo hoặc giật cục.
- Cần có cơ chế cảnh báo rõ ràng cho người dùng biết câu nào đã chuẩn và câu nào bị vượt thời lượng quá mức.

### 🟢 Hướng giải quyết (Step-by-step):
1. **Giới hạn Voice Tempo Thích Ứng:** Tốc độ đọc TTS (`voice_tempo`) được khống chế an toàn trong khoảng **0.95x – 1.5x** (`config.py`).
2. **LLM Rewrite Loop:** Nếu đo file audio TTS thực tế vượt quá thời lượng khung hình, hệ thống gọi LLM viết lại câu ngắn hơn (tối đa `voice_rewrite_attempts` = 2 lần).
3. **Traffic Light Validation System:** Giao diện SPA hiển thị đèn trạng thái trực quan:
   - 🟢 **Đèn xanh (Green):** Thời lượng TTS vừa khít hoặc nằm trong dải điều chỉnh an toàn.
   - 🟡 **Đèn vàng (Yellow):** Thời lượng lệch nhẹ, đã tự động co giãn tempo/video.
   - 🔴 **Đèn đỏ (Red):** Câu quá dài, LLM viết lại 2 lần vẫn vượt ngưỡng. **Hệ thống chặn Render** cho tới khi người dùng tự tay sửa/duyệt trên UI (`project_orchestrator.py`).

---

## 8. Kiến Trúc Tổng Thể, Triết Lý Human-in-the-Loop & Provider LLM Linh Hoạt

### 🔴 Vấn đề cần giải quyết:
- Chất lượng và chi phí của các model LLM (OpenAI, DeepSeek, MiniMax, Gemini...) thay đổi liên tục; ứng dụng không được phép khóa cứng (lock-in) vào một nhà cung cấp cụ thể.
- Việc tự động hóa 100% không qua con người kiểm duyệt dễ dẫn đến video bị lỗi vietsub, cắt nhầm cảnh hoặc sai giọng lồng.
- Tránh vi phạm pháp lý / bản quyền video khi làm tool reup.

### 🟢 Hướng giải quyết (Step-by-step):
1. **Triết lý Human-in-the-Loop (Con người kiểm duyệt):** 
   AI làm các công việc nặng (bóc lời, chấm highlight, dịch, lồng tiếng), nhưng hệ thống dừng lại ở các mốc `awaiting_review` / `awaiting_source_review` để con người duyệt và tinh chỉnh mốc thời gian, bản dịch, giọng đọc trước khi chuyển sang bước Render MP4.
2. **Ranh giới Đạo đức & Pháp lý:**
   Hệ thống thiết kế theo cam kết công khai: KHÔNG xóa watermark gốc, KHÔNG spoof fingerprint nhận diện, KHÔNG bypass DRM bảo vệ.
3. **LLM Provider Swappable qua Config:**
   Hệ thống hỗ trợ `LLM_PRESETS` (DeepSeek, MiniMax, OpenAI-compatible). Chỉ cần thay đổi `LLM_BASE_URL`, `LLM_API_KEY` và `LLM_MODEL` trong `.env` là toàn bộ pipeline tự động kết nối provider mới mà không phải sửa dòng code nào.
4. **Kiến trúc SPA & Refactor Orchestrator:**
   Frontend React SPA giao tiếp với FastAPI Backend qua HTTP/JSON + JWT. Đường dẫn xử lý chính chuyển hoàn toàn qua `project_orchestrator.py`, giữ `pipeline/orchestrator.py` làm shim tương thích ngược (deprecated).

---

## 🎯 Tóm Tắt Tổng Quan Sự Kết Hợp Các Chức Năng

```
[1. Ingest & Cookie] ──> Tải video & Transcode H.264
       │
[2. Whisper & Demucs] ──> Bóc lời (speech-to-text) & Tách nhạc nền BGM
       │
[3. LLM Engine] ──> Hook-First Highlight / Dịch kịch bản / Flexible LLM Provider (.env)
       │
[4. Human-in-the-Loop] ──> Người dùng duyệt trên SPA (Đèn Traffic Light Xanh/Vàng/Đỏ)
       │
[5. Adaptive Tempo & Alignment] ──> Căn chỉnh nhịp TTS (0.95-1.5x) & PTS Slow Video Clip
       │
[6. FFmpeg Mix Engine] ──> Burn phụ đề ASS + Trộn 3 luồng âm thanh ──> Video MP4 Final
```

*(Tất cả các luồng trên đều chạy qua **State Machine SQLite** có khả năng tự phục hồi khi restart, và được quản lý bởi **RunRegistry** để đảm bảo Stop/Pause tức thì).*

