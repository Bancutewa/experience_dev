# 02. Thiết kế Kiến trúc Tổng thể (Architecture Design)

Bài viết này đi sâu vào cấu trúc mã nguồn, ranh giới giữa các module và thiết kế phân tầng trong dự án ClipFlow AI.

---

## 1. Sơ đồ phân tầng hệ thống (System Layering)

Hệ thống được tổ chức theo 3 khối vật lý độc lập nhưng kết nối chặt chẽ với nhau:

```text
┌────────────────────────────────────────────────────────────────────────────────┐
│                             1. CONTROL PLANE (MAIN)                            │
│                                                                                │
│   FastAPI Web App (backend/app/main.py)                                        │
│   ├── app/api/                     (REST APIs: /api/auth, /api/projects, ...)  │
│   ├── app/api/internal/            (Internal APIs: /internal/jobs, /assets)    │
│   ├── app/application/             (Studio Operations & Document Orchestrator) │
│   ├── app/domain/                  (Business Entities & Error definitions)     │
│   ├── app/models/                  (SQLAlchemy Models: Project, Studio, Asset) │
│   └── app/core/db.py               (PostgreSQL Engine & SessionLocal - SINGLE WRITER)
└─────────────────────────┬──────────────────────────────────────▲───────────────┘
                          │ 1. Publish Job ID                    │ 4. Consume Events
                          ▼                                      │
┌────────────────────────────────────────────────────────────────┴───────────────┐
│                           2. MESSAGE BROKER (RABBITMQ)                         │
│                                                                                │
│   Durable Queues:                                                              │
│   ├── reup.whisper  ───► [ Payload: { "job_id": "cjob_..." } ]                │
│   ├── reup.ocr      ───► [ Payload: { "job_id": "cjob_..." } ]                │
│   ├── reup.render   ───► [ Payload: { "job_id": "cjob_..." } ]                │
│   └── reup.transcode───► [ Payload: { "job_id": "cjob_..." } ]                │
│   Event Exchange & Queue:                                                      │
│   └── reup.job.events (Fanout Exchange ──► reup.job.events Queue)              │
└─────────────────────────┬──────────────────────────────────────────────────────┘
                          │ 2. Subscribe & Claim Job
                          ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│                           3. COMPUTE PLANE (WORKERS)                           │
│                                                                                │
│   Entry: python -m app.compute_services.main                                   │
│   ├── const/                       (Service IDs: ocr, whisper, render, trans)  │
│   ├── infra/                       (HTTP Fetcher, Event Consumer, AMQP Client) │
│   ├── utils/                       (Domain Ports, Assets & Job Handlers)       │
│   ├── whisper/                     (Whisper Runner & Audio Preprocessor)       │
│   ├── ocr/                         (Visual OCR & ROI Bounding Extractor)       │
│   ├── render/                      (FFmpeg Builder & Audio/Sub Compositor)     │
│   └── transcode/                   (H.264 Encoder & FastStart Optimizer)      │
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Phân tích chi tiết từng khối kiến trúc

### A. Control Plane (Main API Process)

- **Vị trí code:** `backend/app/`
- **Nhiệm vụ chính:**
  1. Xác thực người dùng (JWT HS256, User Quotas, Admin Role).
  2. Quản lý trạng thái Studio Document (cấu hình phụ đề, vùng xóa chữ blur, vị trí logo, audio tracks).
  3. Chạy các tác vụ nhẹ trong tiến trình (In-process Queue): Tải video bằng `yt-dlp`, dịch văn bản bằng `LLM` (DeepSeek/Gemini), sinh audio lồng tiếng (`Edge-TTS` / `ElevenLabs`). (Tách giọng `Demucs` nay chạy ở worker qua `reup.demucs`.)
  4. Quản lý cơ sở dữ liệu `PostgreSQL` (`DATABASE_URL`, migration bằng Alembic).

#### 🔒 Nguyên tắc: "Main is the sole DB writer"
- Dự án dùng **PostgreSQL** (client-server) — về kỹ thuật nhiều service có thể cùng kết nối.
- Nhưng vẫn giữ nguyên tắc **chỉ Main ghi DB**: worker có thể chạy trên máy GPU thuê ngoài (RunPod/Vast.ai), không nên cầm credential DB; schema chỉ cần đồng bộ ở một nơi; mọi chuyển trạng thái job đi qua một chỗ (`handle_compute_event`) nên dễ chống trùng/đua.
- Do đó: **Compute Worker KHÔNG có `DATABASE_URL`**. Worker chỉ đọc/ghi thông qua Internal API của Main và event RabbitMQ.
- (Bản đầu của dự án dùng SQLite — khi đó lý do còn là tránh `database is locked`.)

---

### B. Message Broker (RabbitMQ Topology)

RabbitMQ được sử dụng với cấu hình **Durable (bền vững qua restart)**, bao gồm 2 nhóm kênh truyền thông:

#### 1. Hàng đợi nhận việc (Work Queues)
| Tên Queue | Mục đích | Định dạng Payload |
| :--- | :--- | :--- |
| `reup.whisper` | Tác vụ bóc lời tiếng nói ASR | `{"job_id": "cjob_abc123"}` |
| `reup.ocr` | Tác vụ trích xuất phụ đề cứng bằng hình ảnh | `{"job_id": "cjob_def456"}` |
| `reup.render` | Tác vụ render và burn phụ đề video | `{"job_id": "cjob_ghi789"}` |
| `reup.transcode` | Tác vụ chuyển mã video sang H.264 | `{"job_id": "cjob_jkl012"}` |

> 📌 **Lưu ý quan trọng:** Payload trong queue chỉ chứa chuỗi `job_id`. Toàn bộ dữ liệu cấu hình chi tiết (ngôn ngữ, prompt, volume, vùng crop, đường dẫn media) được lưu trong bảng `compute_jobs` của DB và Worker sẽ kéo qua API khi claim job.

#### 2. Kênh sự kiện ngược dòng (Event Stream)
- **Exchange:** `reup.job.events` (Fanout Exchange).
- **Queue:** `reup.job.events` (Durable).
- **Chức năng:** Cho phép Worker gửi tín hiệu tiến độ `%` hoặc thông báo hoàn tất/thất bại về cho Main.

---

### C. Compute Plane (Compute Worker Process)

- **Vị trí code:** `backend/app/compute_services/`
- **Điểm chạy (Entrypoint):** `python -m app.compute_services.main`
- **Quy tắc Import (Import Direction Boundary):**
  - Worker **chỉ được import** các module trong `app.compute_services.*` và `app.core.rabbit`.
  - Worker **tuyệt đối không được import** `app.api`, `app.models`, `app.workers.project_queue` hay `app.application.studio_operations`.
  - Điều này đảm bảo Worker hoàn toàn độc lập, có thể chạy ở bất kỳ máy nào mà không bị dính líu đến logic của Web API.

---

## 3. Ranh giới bảo mật & API nội bộ (Internal API Security)

Main API mở ra 3 endpoint nội bộ dành riêng cho Worker dưới tiền tố `/internal/*`:

```http
GET  /internal/jobs/{job_id}            # Worker lấy cấu hình chi tiết của Job
GET  /internal/assets/{asset_id}         # Worker tải file media (video, audio, font)
POST /internal/jobs/{job_id}/finalize   # Worker báo hoàn thành và đính kèm output
```

### 🛡️ Cơ chế xác thực Token nội bộ (`COMPUTE_SERVICE_TOKEN`)
- Các endpoint `/internal/*` **không dùng JWT của người dùng** (vì Worker chạy nền, không có session user).
- Chúng yêu cầu một Token bí mật dùng chung thông qua Header HTTP:
  ```http
  X-Compute-Token: <giá trị của COMPUTE_SERVICE_TOKEN>
  ```
- Nếu Token rỗng hoặc không khớp, Main API sẽ lập tức trả về mã lỗi `401 Unauthorized` hoặc `403 Forbidden`.

```mermaid
sequenceDiagram
    participant W as Compute Worker
    participant M as Main API (/internal/*)
    
    Note over W: Worker nhận tin nhắn từ RabbitMQ
    W->>M: GET /internal/jobs/cjob_123<br/>Header: X-Compute-Token: secret123
    alt Token sai hoặc rỗng
        M-->>W: HTTP 401 Unauthorized
        Note over W: Worker dừng lại và báo lỗi Auth Preflight
    else Token chính xác
        M-->>W: HTTP 200 OK + Job Descriptor JSON
        Note over W: Worker bắt đầu bóc lời / render
    end
```

---

> ➡️ **Tiếp theo:** Đọc bài [**03. Cơ chế Giao tiếp & Giao thức**](./03-communication-and-protocols.md) để xem chi tiết từng bước luồng dữ liệu chạy từ lúc User bấm nút trên Web đến khi render xong video.
