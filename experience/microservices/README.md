# 🏛️ Tổng quan Kiến trúc Microservices & Compute Plane (ClipFlow AI)

Chào mừng bạn đến với bộ tài liệu chuyên sâu về **Kiến trúc Microservices / Compute Plane** của dự án **ClipFlow AI** (`tool-reup-video`).

Bộ tài liệu này được biên soạn nhằm giúp bạn hiểu rõ từ bản chất lý thuyết, quyết định kiến trúc, cơ chế giao tiếp giữa các service cho tới cách thức vận hành thực tế trên cả môi trường **Local (CPU)** lẫn **Distributed Cloud / VPS (GPU)**.

---

## 🗺️ Bản đồ kiến trúc tổng thể (Architecture Map)

Dưới đây là sơ đồ tương tác giữa toàn bộ các thành phần trong hệ thống:

```mermaid
flowchart TB
    subgraph Client_Layer ["1. Client Layer"]
        SPA["💻 React + Vite SPA\n(Port 5173 / 8000)"]
    end

    subgraph Control_Plane ["2. Control Plane (Main API - Port 8000)"]
        API["🚀 FastAPI Main Process\n- Auth JWT & User Quotas\n- Project & Studio Management\n- In-process: Download yt-dlp, TTS, LLM"]
        DB[("💾 PostgreSQL\n(Main là bên DUY NHẤT ghi DB)")]
        InternalAPI["🔐 Internal API (/internal/*)\n- Cấp job info & signed asset URLs qua Token"]
        API <--> DB
        API --> InternalAPI
    end

    subgraph Message_Broker ["3. Message Broker (RabbitMQ - Port 5672)"]
        subgraph Work_Queues ["Work Queues (Job Dispatch)"]
            Q_Whisper["📬 reup.whisper"]
            Q_OCR["📬 reup.ocr"]
            Q_Render["📬 reup.render"]
            Q_Transcode["📬 reup.transcode"]
            Q_More["📬 reup.subtitle_region · reup.storyboard\nreup.demucs · reup.diarization"]
        end
        subgraph Event_Stream ["Event Stream (Feedback)"]
            Ex_Events["📢 reup.job.events (Exchange)"]
            Q_Events["📥 reup.job.events (Queue)"]
            Ex_Events --> Q_Events
        end
    end

    subgraph Compute_Plane ["4. Compute Plane (Workers)"]
        Worker1["⚙️ Worker 1 (Whisper ASR)\nCTranslate2 / faster-whisper"]
        Worker2["⚙️ Worker 2 (Visual OCR)\nPaddleOCR / VSE"]
        Worker3["⚙️ Worker 3 (Render/Transcode)\nFFmpeg NVENC / libx264"]
        Worker4["⚙️ Worker khác\nDemucs · Diarization · Storyboard · Subtitle region"]
    end

    subgraph Storage_Layer ["5. Storage Layer"]
        LocalStorage["📁 Local Disk (storage/)"]
        MinioS3["🪣 MinIO / AWS S3 (Signed URLs)"]
    end

    %% Tương tác luồng
    SPA <-->|HTTP REST + polling tiến độ| API
    API -->|1. Dispatch Job ID| Work_Queues
    Q_Whisper --> Worker1
    Q_OCR --> Worker2
    Q_Render & Q_Transcode --> Worker3
    Q_More --> Worker4

    Worker1 & Worker2 & Worker3 & Worker4 <-->|2. Fetch Task Metadata| InternalAPI
    Worker1 & Worker2 & Worker3 & Worker4 <-->|3. Read / Write Media Files| Storage_Layer
    Worker1 & Worker2 & Worker3 & Worker4 -->|4. Publish Progress / Completed / Failed| Ex_Events
    Q_Events -->|5. Update Job & Studio State| API
```

---

## 📚 Lộ trình đọc & Danh mục tài liệu

Bộ tài liệu gồm 8 bài học đi từ nền tảng đến chuyên sâu. Muốn xem nhanh bằng hình: mở [**kien-truc-xu-ly-video-ai.html**](./kien-truc-xu-ly-video-ai.html) trên trình duyệt (ghi chú học tập: API, Worker, RabbitMQ, WebSocket).

| STT | Bài viết | Nội dung chính |
| :---: | :--- | :--- |
| **01** | [**Tại sao cần Microservices?**](./01-why-microservices.md) | Vấn đề của Monolith (OOM crash, block event loop), sự ra đời của mô hình Control Plane vs Compute Plane. |
| **02** | [**Thiết kế Kiến trúc Tổng thể**](./02-architecture-design.md) | Ranh giới trách nhiệm giữa các tầng, nguyên tắc *Main is the sole DB writer*, vai trò của Message Broker. |
| **03** | [**Cơ chế Giao tiếp & Giao thức**](./03-communication-and-protocols.md) | Luồng Job Dispatch, Internal REST API, Token Authentication (`X-Compute-Token`), Event Stream và Retry logic. |
| **04** | [**Phân tích sâu 4 loại Worker**](./04-workers-deep-dive.md) | Cơ chế hoạt động của Whisper, OCR, Render, Transcode; Prefetch, Signal handling và Graceful Drain. |
| **05** | [**Chiến lược Lưu trữ Media & Assets**](./05-storage-and-assets.md) | Local Storage vs S3/MinIO; Signed GET/PUT URLs bảo vệ dữ liệu media dung lượng lớn. |
| **06** | [**Cẩm nang Triển khai & Vận hành**](./06-deployment-and-runbook.md) | Hướng dẫn từng bước chạy trên Local CPU (Windows/Mac/Linux), Hybrid VPS GPU, và Full Docker Compose. |
| **07** | [**Cẩm nang Xử lý sự cố & FAQ**](./07-troubleshooting-and-faq.md) | Khắc phục các lỗi thường gặp (401 token, RabbitMQ timeout, OOM, thiếu thư viện CUDA) & FAQ kiến trúc. |
| **08** | [**Báo tiến độ realtime: Polling, SSE, WebSocket**](./08-realtime-progress-websocket.md) | FE đang polling thế nào, so sánh SSE/WebSocket/Socket.IO, gắn push vào `rabbit-main`, bẫy nhiều instance Main. |

---

## ⚡ Bảng tóm tắt các cổng dịch vụ (Port Reference)

| Service | Port mặc định | Giao thức | Mục đích |
| :--- | :---: | :---: | :--- |
| **FastAPI Backend** | `8000` | HTTP | Main API, Serve Frontend Dist, Internal APIs |
| **Vite Dev Server** | `5173` | HTTP | Giao diện React SPA lúc lập trình (Hot Reload) |
| **PostgreSQL** | `5432` | TCP | Database chính (chỉ Main kết nối) |
| **RabbitMQ AMQP** | `5672` | AMQP | Giao tiếp hàng đợi giữa Main API và Workers |
| **RabbitMQ Management UI** | `15672` | HTTP | Giao diện Web theo dõi Queue (`user: reup`) |
| **PO Token Provider** | `4416` | HTTP | Node.js bypass YouTube 1080p throttling |
| **MinIO API (Tùy chọn)** | `9000` | HTTP / S3 | S3-compatible Object Storage Endpoint |
| **MinIO Console (Tùy chọn)**| `9001` | HTTP | Giao diện Web quản trị MinIO Object Storage |
| **Compute Health (Tùy chọn)**| `9121` | HTTP | Worker Liveness Healthcheck Endpoint |

---

## 🎯 Mục tiêu sau khi đọc xong bộ tài liệu
1. Bạn hiểu rõ vì sao hệ thống xử lý Video / AI bắt buộc phải tách Compute Worker.
2. Bạn tự tin mở rộng, thêm các worker AI mới (vd: Voice Cloning, Video Upscaling, AI Face Tracking).
3. Bạn nắm vững cơ chế giao tiếp bất đồng bộ qua Message Queue và HTTP bảo mật.
4. Bạn có thể tự vận hành hệ thống trên môi trường máy cá nhân (CPU) hoặc cụm máy chủ phân tán (GPU).
