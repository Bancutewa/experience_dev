# 04. Phân tích sâu 4 loại Worker (Workers Deep Dive)

Tất cả các tác vụ tính toán nặng trong dự án đều được thực thi bởi các module con trong package [`backend/app/compute_services/`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/compute_services/).

Bài viết này mổ xẻ chi tiết công nghệ, thuật toán và cơ chế tối ưu bên trong từng loại Worker.

---

## 1. Whisper Worker — Bóc lời tiếng nói (Speech-to-Text ASR)

- **Module:** `app.compute_services.whisper`
- **Hàng đợi:** `reup.whisper`
- **Thư viện cốt lõi:** `faster-whisper` (sử dụng engine tối ưu hóa CTranslate2).

```mermaid
flowchart LR
    AudioIn["Audio WAV / MP3"] --> VAD["Silero VAD\n(Lọc bỏ khoảng lặng)"]
    VAD --> CTranslate2["faster-whisper Model\n(medium / large-v3)"]
    CTranslate2 --> PostProcess["Hybrid Merger\n(Gộp từ & tách câu gap ≥ 0.35s)"]
    PostProcess --> SegmentsJSON["39 Segments JSON\n[start, end, text]"]
```

### Các kỹ thuật tối ưu quan trọng:
1. **Silero VAD (Voice Activity Detection):** Lọc bỏ toàn bộ đoạn im lặng hoặc tiếng thở trước khi đưa vào Whisper, giúp giảm 30% - 50% thời gian xử lý và tránh hiện tượng hallucination (Whisper tự bịa chữ khi gặp đoạn im lặng).
2. **Hybrid Segment Merger:** Tự động tính toán khoảng cách phát âm (`gap >= 0.35s`) và dấu câu để chia thành các đoạn phụ đề ngắn gọn, tự nhiên, khớp nhịp video.
3. **Cấu hình phần cứng linh hoạt:**
   - **Chạy CPU:** `WHISPER_DEVICE=cpu` + `WHISPER_COMPUTE_TYPE=int8` (CTranslate2 lượng tử hóa 8-bit, chạy cực nhanh trên CPU mà không bị giảm độ chính xác).
   - **Chạy GPU:** `WHISPER_DEVICE=cuda` + `WHISPER_COMPUTE_TYPE=float16`.

---

## 2. Visual OCR Worker — Bóc phụ đề cứng bằng hình ảnh

- **Module:** `app.compute_services.ocr`
- **Hàng đợi:** `reup.ocr`
- **Thư viện cốt lõi:** `PaddleOCR` và thuật toán trích xuất khung hình từ `video-subtitle-extractor` (VSE).

### Khi nào dùng Visual OCR thay vì Whisper?
- Video gốc có nhạc nền quá to, âm thanh bị rè, lồng tiếng đè nhiều lớp khiến Whisper nghe không rõ.
- Video Douyin / TikTok / Reels có sẵn phụ đề chữ trên màn hình (hard-sub).

```mermaid
flowchart TD
    Video["Source Video MP4"] --> CropROI["Cắt vùng phụ đề (ROI Bounding Box)"]
    CropROI --> Sampling["Lấy mẫu khung hình (Sample FPS = 2.0)"]
    Sampling --> PaddleOCR["PaddleOCR Text Detection & Recognition"]
    PaddleOCR --> Deduplicate["Khử trùng lặp (Text Similarity ≥ 85%)"]
    Deduplicate --> OCRTimeline["Subtitle Timeline ASS / JSON"]
```

### Các tham số cấu hình chính:
- `VISUAL_OCR_SAMPLE_FPS`: Tần số lấy mẫu khung hình (mặc định `2.0` fps = 0.5s lấy 1 frame).
- `VISUAL_OCR_TEXT_SIMILARITY_THRESHOLD`: Ngưỡng so khớp chữ (`0.85` = 85%) để gộp các frame có chữ giống nhau vào cùng 1 câu phụ đề liên tục.
- `VISUAL_OCR_BOUNDARY_PRECISION_MS`: Tinh chỉnh độ chính xác biên thời gian bắt đầu / kết thúc (`200ms`).

---

## 3. Render Worker — Xuất bản & Hợp nhất Video (Video Compositor)

- **Module:** `app.compute_services.render`
- **Hàng đợi:** `reup.render`
- **Công cụ cốt lõi:** `FFmpeg` (kết hợp `libass`, `filter_complex`).

Render là tác vụ phức tạp nhất vì phải kết hợp đồng thời 5 luồng dữ liệu vào 1 file video hoàn chỉnh:

```mermaid
flowchart TB
    subgraph Inputs ["Dữ liệu đầu vào"]
        V_Source["Video gốc"]
        A_BGM["Nhạc nền gốc (đã tách lời)"]
        A_Dub["Audio lồng tiếng TTS"]
        Sub_ASS["File phụ đề (.ass)"]
        Img_Logo["Ảnh Logo / Watermark"]
        Blur_Box["Tọa độ làm mờ chữ cũ"]
    end

    subgraph FFmpeg_Pipeline ["Bộ lọc FFmpeg Complex Filter"]
        F_Blur["delogo / boxblur Filter (Xóa phụ đề cũ)"]
        F_Sub["ass Filter (Burn phụ đề mới theo style)"]
        F_Logo["overlay Filter (Chèn logo & opacity)"]
        F_Audio["amix / loudnorm (Trộn BGM + Lồng tiếng + Cân bằng âm)"]
    end

    Inputs --> FFmpeg_Pipeline
    FFmpeg_Pipeline --> H264_Enc["Hardware Encoder (h264_nvenc) hoặc Software (libx264)"]
    H264_Enc --> VideoOut["Final Export MP4"]
```

### Tự động nhận diện phần cứng (Hardware Acceleration):
Module `app.compute_services.utils.encoder` sẽ tự động quét hệ thống:
- Nếu thấy card NVIDIA GPU có hỗ trợ NVENC: Tự động dùng `h264_nvenc` (tốc độ render nhanh gấp 5 - 10 lần).
- Nếu không có GPU (hoặc máy CPU): Tự động fallback sang encoder chuẩn `libx264`.

---

## 4. Transcode Worker — Chuyển mã tối ưu Web

- **Module:** `app.compute_services.transcode`
- **Hàng đợi:** `reup.transcode`
- **Mục đích:** Video tải về từ Douyin/Kuaishou thường dùng chuẩn nén **HEVC (H.265)**. Hầu hết trình duyệt web (Chrome/Firefox/Safari) không thể phát trực tiếp hoặc không thể kéo thanh tua (scrub) video HEVC mượt mà.
- **Giải pháp:** Worker chuyển đổi sang định dạng **H.264 High Profile** (`yuv420p`), đồng thời dịch chuyển metadata `moov atom` lên đầu file (`-movflags +faststart`) để trình duyệt có thể phát video ngay lập tức mà không cần chờ tải hết file.

---

## 5. Vòng đời Worker & Cơ chế Graceful Drain (Tắt an toàn)

Khi nâng cấp code hoặc deploy lại container Docker, một vấn đề lớn là: **Làm sao để tắt Worker mà không làm hỏng video đang render dở?**

ClipFlow AI triển khai cơ chế **Graceful Drain** đạt chuẩn Wave 7:

```mermaid
stateDiagram-v2
    [*] --> Consuming: Khởi động & Subscribe RabbitMQ
    Consuming --> ProcessingJob: Nhận delivery từ Queue
    ProcessingJob --> JobCompleted: Xử lý xong & Bắn Event + ACK
    JobCompleted --> Consuming: Chờ job tiếp theo

    ProcessingJob --> DrainRequested: Nhận tín hiệu SIGTERM / SIGINT
    state DrainRequested {
        [*] --> StopNewDelivery: Ngừng nhận thêm job mới từ RabbitMQ
        StopNewDelivery --> FinishCurrentJob: Vẫn tiếp tục xử lý nốt job đang encode
        FinishCurrentJob --> SendFinalAck: Gửi kết quả & ACK job hiện tại
    }
    DrainRequested --> DrainComplete: Ghi log 'drain complete'
    DrainComplete --> [*]: Thoát tiến trình an toàn (Exit 0)
```

### Mã nguồn xử lý Signal (Signal Handler):
```python
# File: backend/app/compute_services/main.py
def _handle_signal(signum: int, _frame: Any) -> None:
    request_stop()  # Bật cờ worker_stop, ngắt basic_consume
    log.info("drain requested signal=%s", signal.Signals(signum).name)

previous_handlers = {
    signum: signal.signal(signum, _handle_signal)
    for signum in (signal.SIGTERM, signal.SIGINT)
}
```
👉 Khi bạn bấm `Ctrl + C` hoặc Docker gửi lệnh `docker stop` (SIGTERM), Worker sẽ **không bị tắt phụt ngay lập tức** mà sẽ hoàn thành nốt job đang chạy rồi mới thoát sạch sẽ!

---

> ➡️ **Tiếp theo:** Đọc bài [**05. Chiến lược Lưu trữ Media & Assets**](./05-storage-and-assets.md) để tìm hiểu cách quản lý file media dung lượng lớn bằng Signed URLs.
