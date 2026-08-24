# 03. Cơ chế Giao tiếp & Giao thức (Communication & Protocols)

Bài viết này mổ xẻ chi tiết từng bước luồng dữ liệu (Data Flow) và giao thức mạng từ khi người dùng bấm nút trên giao diện Web cho tới khi tác vụ hoàn thành.

---

## 1. Sơ đồ tuần tự toàn diện (End-to-End Sequence Diagram)

Dưới đây là sơ đồ tương tác 11 bước hoàn chỉnh của một tác vụ xử lý (ví dụ: Bóc lời Whisper):

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 Người dùng (Browser)
    participant SPA as 💻 React SPA
    participant API as 🚀 Main API (FastAPI)
    participant DB as 💾 SQLite DB
    participant RMQ as 📬 RabbitMQ
    participant W as ⚙️ Compute Worker

    User->>SPA: Bấm nút "Bóc lời (Whisper)"
    SPA->>API: POST /api/projects/{id}/studio/operations
    Note over API: 1. Tạo bản ghi StudioOperation & compute_jobs
    API->>DB: INSERT compute_jobs (status='queued')
    API->>DB: COMMIT Transaction
    
    Note over API: 2. Dispatch Job ID vào RabbitMQ
    API->>RMQ: Basic.Publish {"job_id": "cjob_123"} -> reup.whisper
    API-->>SPA: HTTP 200 OK (operation_id='op_xyz', status='queued')

    Note over RMQ,W: 3. Worker nhận message từ hàng đợi
    RMQ->>W: Basic.Deliver {"job_id": "cjob_123"}
    
    Note over W,API: 4. Worker lấy cấu hình chi tiết & Asset
    W->>API: GET /internal/jobs/cjob_123 (Header: X-Compute-Token)
    API-->>W: JSON Job Descriptor (source_lang, prompt, asset_ids)
    W->>API: GET /internal/assets/ast_source_video
    API-->>W: Binary Data (File Video / Audio)

    Note over W: 5. Worker thực thi model AI (Whisper CPU/GPU)
    loop Quá trình xử lý (Báo tiến độ)
        W->>RMQ: Publish {"event":"progress", "job_id":"cjob_123", "fraction": 0.45} -> reup.job.events
        RMQ->>API: Deliver Event -> Main Event Consumer
        API->>DB: UPDATE StudioOperation SET progress=45%
        SPA->>API: GET /api/projects/{id}/studio/document (Polling)
        API-->>SPA: Document JSON (progress: 45%)
    end

    Note over W: 6. Xử lý xong (39 segments)
    W->>RMQ: Publish {"event":"completed", "job_id":"cjob_123", "result": {...}} -> reup.job.events
    W->>RMQ: Basic.Ack (Xác nhận đã xử lý xong)
    RMQ->>API: Deliver "completed" Event
    API->>DB: UPDATE StudioOperation SET status='done', output_json=...
    API->>DB: Map segments vào Studio Transcript Document
    
    SPA->>API: Polling kiểm tra trạng thái
    API-->>SPA: Document JSON (status: 'done', segments: [...])
    Note over SPA: Giao diện hiển thị phụ đề hoàn tất!
```

---

## 2. Chi tiết từng giai đoạn giao tiếp

### Giai đoạn 1: Job Dispatch (Main API ➔ RabbitMQ)
Khi người dùng kích hoạt một node trong Studio (ASR, OCR, Render):
1. **Commit DB trước khi Dispatch:** Main API tạo bản ghi trong bảng `compute_jobs` với `status = 'queued'` và gọi `db.commit()` **trước khi bắn tin nhắn**.
   > 💡 *Tại sao phải commit trước?* Nếu bắn tin nhắn trước khi commit, Worker có thể nhận message cực nhanh và gọi lại `GET /internal/jobs/{id}` khi DB của Main chưa kịp ghi xong, dẫn tới lỗi `404 Not Found`.
2. **Publish nhẹ vào RabbitMQ:**
   ```python
   # File: backend/app/compute_services/infra/job_queue.py
   queue = "reup.whisper"  # hoặc reup.ocr, reup.render
   payload = {"job_id": "cjob_9f40af01d8f867c86a3301351bb12331"}
   rabbit.publish(queue, payload, confirm=True)
   ```

---

### Giai đoạn 2: Claim Job & Fetch Metadata (Worker ➔ Main API)
Worker nhận message từ queue thông qua callback `subscribe()`:
1. **Auth Preflight:** Worker gửi header `X-Compute-Token` để lấy thông tin chi tiết:
   ```http
   GET /internal/jobs/cjob_9f40af01d8f867c86a3301351bb12331 HTTP/1.1
   Host: 127.0.0.1:8000
   X-Compute-Token: work-flow
   Accept: application/json
   ```
2. **Phản hồi từ Main API:**
   ```json
   {
     "job_id": "cjob_9f40af01d8f867c86a3301351bb12331",
     "operation": "whisper",
     "status": "queued",
     "config": {
       "source_language": "zh",
       "initial_prompt": ""
     },
     "assets": {
       "source": {
         "asset_id": "ast_123456",
         "download_url": "http://127.0.0.1:8000/internal/assets/ast_123456"
       }
     }
   }
   ```
3. **Tải File Media:** Worker tải file audio/video từ `download_url` về thư mục tạm `storage/temp/` trên máy worker để xử lý.

---

### Giai đoạn 3: Báo cáo Tiến độ (Progress Event Stream)
Trong quá trình xử lý (ví dụ: Faster-Whisper đang chạy từng chunk hoặc FFmpeg đang encode từng frame):
- Worker bắn event tiến độ vào Exchange `reup.job.events`:
  ```json
  {
    "event": "progress",
    "job_id": "cjob_9f40af01d8f867c86a3301351bb12331",
    "fraction": 0.45
  }
  ```
- **Chế độ gửi Non-confirm (`confirm=False`):** Các bản tin tiến độ được gửi dạng Best-effort (không bắt buộc chờ ACK) để tránh làm chậm tốc độ xử lý của Worker.

---

### Giai đoạn 4: Hoàn thành & Xác nhận (Finalize & AMQP ACK)
1. **Bắn Event Hoàn Tất:**
   ```json
   {
     "event": "completed",
     "job_id": "cjob_9f40af01d8f867c86a3301351bb12331",
     "result": {
       "language": "zh",
       "segments": [
         {"id": "seg_0", "start": 0.0, "end": 1.82, "text": "你好世界"}
       ]
     }
   }
   ```
2. **Main Cập nhật DB:** Luồng `rabbit-main` trên Main API nhận event này, cập nhật bảng `StudioOperation` thành `status='done'`, lưu JSON phụ đề vào Database và cập nhật Studio Document.
3. **Gửi AMQP ACK (`basic_ack`):** Worker gửi ACK về RabbitMQ để xóa vĩnh viễn job ra khỏi hàng đợi.

---

## 3. Cơ chế Khắc phục Lỗi & Tự động Thử lại (Fault Tolerance & Retry)

Hệ thống xử lý sự cố mạng và crash theo cơ chế cực kỳ chặt chẽ:

| Kịch bản sự cố | Cơ chế xử lý của hệ thống |
| :--- | :--- |
| **Worker bị tắt đột ngột (Power loss / Kill -9)** | Vì chưa gửi `Basic.Ack`, RabbitMQ phát hiện mất kết nối TCP và tự động **Requeue (đưa lại job vào hàng đợi)** để worker khác xử lý. |
| **Lỗi nghiệp vụ không thể thử lại (vd: File video hỏng)** | Worker gửi event `{"event": "failed", "retryable": false, "error": "Invalid video file"}` và gửi ACK. Main lưu trạng thái `failed` trên giao diện người dùng. |
| **Main API khởi động lại (Restart)** | Trong hàm `lifespan` lúc khởi động, Main quét bảng `compute_jobs` tìm các job còn dở dạng `queued` quá thời gian quy định (`QUEUED_JOB_RETRY_GRACE`) và tự động **Republish** vào RabbitMQ. |
| **RabbitMQ bị ngắt kết nối tạm thời** | Module `app.core.rabbit` có cơ chế tự động kết nối lại (`auto-reconnect`) sau mỗi `3.0s` cho đến khi broker online trở lại. |

---

> ➡️ **Tiếp theo:** Đọc bài [**04. Phân tích sâu 4 loại Worker**](./04-workers-deep-dive.md) để tìm hiểu chi tiết các công nghệ xử lý AI và render bên trong từng worker.
