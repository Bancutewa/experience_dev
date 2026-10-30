# 06. Cẩm nang Triển khai & Vận hành (Deployment & Runbook)

Tài liệu này cung cấp hướng dẫn từng bước (Step-by-Step) để triển khai và vận hành hệ thống ClipFlow AI trên 3 mô hình thực tế.

---

## 🏗️ Mô hình 1: Local Development (Chạy trên máy cá nhân / CPU)

Đây là mô hình tiêu chuẩn khi lập trình, phát triển tính năng và debug hàng ngày trên Windows, macOS hoặc Linux.

```mermaid
flowchart LR
    subgraph Host_Machine ["Máy tính cá nhân (Windows / Mac)"]
        DockerRMQ["🐳 Docker: RabbitMQ (:5672)"]
        Terminal1["🖥️ Term 1: FastAPI Uvicorn (:8000)"]
        Terminal2["🖥️ Term 2: Compute Worker CPU"]
        Terminal3["🖥️ Term 3: Frontend Vite (:5173)"]
        
        Terminal1 <--> DockerRMQ
        Terminal2 <--> DockerRMQ
        Terminal2 <--> Terminal1
        Terminal3 <--> Terminal1
    end
```

### Các bước thực hiện:

#### Bước 1: Khởi động RabbitMQ bằng Docker
Tại thư mục gốc dự án:
```bash
docker compose up -d rabbitmq
```

#### Bước 2: Cấu hình `backend/.env`
Đảm bảo file `backend/.env` có các biến sau:
```env
# Kết nối RabbitMQ local
RABBITMQ_URL=amqp://reup:reup-dev-change-me@localhost:5672/

# Token xác thực nội bộ giữa Main và Worker
COMPUTE_SERVICE_TOKEN=clipflow-dev-secret-token
COMPUTE_MAIN_URL=http://127.0.0.1:8000

# Bật tất cả các Worker xử lý trên máy
COMPUTE_SERVICES=whisper,render,transcode,ocr

# Ép chạy chế độ CPU
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
VISUAL_OCR_DEVICE=cpu
DEMUCS_DEVICE=cpu

# Khóa JWT Auth
JWT_SECRET=clipflow-dev-jwt-secret-change-me
```

#### Bước 3: Khởi động 3 Terminal

- **Terminal 1 — Main API:**
  ```bash
  cd backend
  source .venv/Scripts/activate   # Windows Git Bash (Linux/Mac: source .venv/bin/activate)
  uvicorn app.main:app --reload --port 8000
  ```

- **Terminal 2 — Compute Worker CPU:**
  ```bash
  cd backend
  source .venv/Scripts/activate
  python -m app.compute_services.main
  ```
  *(Log sẽ in: `compute worker start worker_id=... services=whisper,render,transcode,ocr queues=...`)*

- **Terminal 3 — Frontend SPA:**
  ```bash
  cd frontend
  npm run dev
  ```
  *(Truy cập trình duyệt: `http://localhost:5173`)*

#### Bước 4: Tạo tài khoản Admin (Làm 1 lần đầu)
```bash
cd backend
python -m app.scripts.create_admin --email admin@example.com --password AdminPassword123 --claim-orphans
```

---

## 🚀 Mô hình 2: Mô hình Hybrid (Main trên VPS thường + Worker trên VPS GPU)

Mô hình này tối ưu chi phí nhất khi đưa lên môi trường thực tế:
- **Main VPS (Control Plane):** Thuê VPS 5$/tháng (2 Core, 4GB RAM) cài API, PostgreSQL và RabbitMQ.
- **GPU VPS (Compute Plane):** Thuê VPS có GPU NVIDIA (như RTX 3090, 4090, A4000) trên RunPod / Vast.ai / Hetzner để xử lý tác vụ nặng.

```mermaid
flowchart LR
    subgraph Main_VPS ["Main VPS (Control Plane)"]
        API["FastAPI + PostgreSQL (:8000)"]
        RabbitMQ["RabbitMQ Broker (:5672)"]
    end

    subgraph GPU_VPS ["GPU VPS (Compute Plane)"]
        GPUWorker["Docker Worker (GPU CUDA + NVENC)"]
    end

    API <--> RabbitMQ
    GPUWorker -->|1. Consume Queues (:5672)| RabbitMQ
    GPUWorker -->|2. Internal API & Assets (:8000)| API
    GPUWorker -->|3. Publish Events (:5672)| RabbitMQ
```

### Các bước triển khai:

#### 1. Trên Main VPS:
1. Tạo file `.env.docker` từ template `.env.docker.example` và đặt `JWT_SECRET` mạnh.
2. Mở cổng `5672` (hoặc thiết lập mạng riêng VPN như Tailscale giữa 2 VPS).
3. Chạy Main Stack:
   ```bash
   docker compose up -d --build
   ```

#### 2. Trên GPU VPS:
1. Cài đặt Driver NVIDIA & **NVIDIA Container Toolkit**:
   ```bash
   sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
   sudo nvidia-ctk runtime configure --runtime=docker
   sudo systemctl restart docker
   ```
2. Clone mã nguồn và cấu hình `.env.worker`:
   ```env
   # Chọn Dockerfile GPU chính (Whisper + Render + Transcode)
   WORKER_DOCKERFILE=Dockerfile.worker
   WORKER_IMAGE=tool-reup-worker:dev
   COMPUTE_SERVICES=whisper,render,transcode

   # Trỏ về địa chỉ IP của Main VPS
   COMPUTE_MAIN_URL=http://<IP_CUA_MAIN_VPS>:8000
   RABBITMQ_URL=amqp://reup:mat-khau-that@<IP_CUA_MAIN_VPS>:5672/
   COMPUTE_SERVICE_TOKEN=token-bi-mat-giong-tren-main

   # Bật chế độ GPU
   WHISPER_DEVICE=cuda
   WHISPER_COMPUTE_TYPE=float16
   ```
3. Khởi động Worker:
   ```bash
   docker compose --env-file .env.worker -f docker-compose.worker.yml up -d --build
   ```
4. Kiểm tra log:
   ```bash
   docker compose -f docker-compose.worker.yml logs -f worker
   ```

---

## 📋 Bảng tra cứu biến môi trường (Environment Cheat Sheet)

### A. Biến môi trường trên Main API (`backend/.env` hoặc `.env.docker`)
| Tên biến | Giá trị mẫu | Ý nghĩa |
| :--- | :--- | :--- |
| `RABBITMQ_URL` | `amqp://reup:pass@localhost:5672/` | URL kết nối broker AMQP |
| `COMPUTE_SERVICE_TOKEN` | `chuoi-ngau-nhien-dai` | Khóa bí mật bắt buộc để Worker xác thực |
| `JWT_SECRET` | `chuoi-jwt-secret-dai` | Khóa ký token người dùng |
| `ASSET_STORAGE_BACKEND` | `local` hoặc `s3` | Chọn vị trí lưu trữ file media |
| `LLM_PROVIDER` | `deepseek` hoặc `gemini` | Nhà cung cấp AI dịch thuật |
| `TTS_PROVIDER` | `edge` hoặc `elevenlabs` | Nhà cung cấp AI giọng đọc |

### B. Biến môi trường trên Worker (`.env.worker`)
| Tên biến | Giá trị mẫu | Ý nghĩa |
| :--- | :--- | :--- |
| `COMPUTE_SERVICES` | `whisper,render,transcode` | Danh sách queue worker sẽ lắng nghe |
| `COMPUTE_MAIN_URL` | `http://10.0.0.10:8000` | URL gọi ngược về Main API |
| `COMPUTE_SERVICE_TOKEN` | `chuoi-ngau-nhien-dai` | Phải **trùng 100%** với token trên Main |
| `WHISPER_DEVICE` | `cpu` hoặc `cuda` | Thiết bị chạy model ASR |
| `WHISPER_COMPUTE_TYPE` | `int8` (CPU) / `float16` (GPU) | Kiểu lượng tử hóa model |

> ⚠️ **Quy tắc bảo mật:** Trong file `.env.worker` **TUYỆT ĐỐI KHÔNG ĐƯỢC CÓ** các key nhạy cảm của Main: `DATABASE_URL`, `JWT_SECRET`, `ASSET_S3_ACCESS_KEY`, `ASSET_S3_SECRET_KEY` hay `ADMIN_PASSWORD`.

---

> ➡️ **Tiếp theo:** Đọc bài [**07. Cẩm nang Xử lý sự cố & FAQ**](./07-troubleshooting-and-faq.md) để biết cách bắt bệnh khi gặp lỗi thực tế.
