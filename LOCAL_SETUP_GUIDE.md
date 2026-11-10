# Hướng Dẫn Chạy Dự Án ClipFlow AI (4KStudio) Dưới Local (Step-by-Step)

> **Đường dẫn repo:** `c:\project\tool-cutclip\tool-reup-video`  
> **Tệp tài liệu:** `tian-context/LOCAL_SETUP_GUIDE.md`  
> **Cập nhật mới nhất:** Tháng 11/2026 (Đồng bộ với `docs/dev/setup.md` và kiến trúc Compute-Plane mới)

---

## 🏛️ 1. Tổng Quan Kiến Trúc Khi Chạy Local

Hệ thống hoạt động theo mô hình tách rời Control-Plane và Compute-Plane:
* **Backend API & Web Server** (`FastAPI / Uvicorn`): Chạy trực tiếp trên máy host (`:8000`) để hot-reload và debug.
* **Frontend SPA** (`React + Vite`): Chạy trực tiếp trên máy host (`:5173`), proxy API sang `:8000`.
* **Hạ tầng cơ sở (Docker Containers)**:
  * **PostgreSQL 17**: CSDL chính (cổng `5433`).
  * **MinIO**: Giả lập S3 Object Storage lưu trữ video, audio, assets (cổng `9000` / Console `9001`).
  * **RabbitMQ**: Message broker điều phối tác vụ cho Worker (cổng `5672` / Management `15672`).
  * **POT Provider**: Cung cấp PO Token giúp tải YouTube 1080p+ không bị chặn (cổng `4416`).
* **Compute Workers** (`Whisper, Demucs, Render, OCR, Diarization`): Chạy đa tiến trình nhận việc từ RabbitMQ, không chạy chung luồng với API chính để tránh nghẽn server.

---

## 🛠️ 2. Yêu Cầu Môi Trường (Prerequisites)

1. **Docker Desktop**: Đã bật và hoạt động tốt (khuyến nghị chế độ WSL2 backend).
2. **Python**: **Bắt buộc dùng Python 3.11 hoặc Python 3.12**  
   *(⚠️ Tuyệt đối không dùng Python 3.15+ vì PyTorch, TorchCodec và các thư viện AI chưa có bản build ABI tương thích).*
3. **Công cụ `uv` (Quản lý Python Virtualenv & Package siêu tốc)**:
   * Cài đặt trên Windows PowerShell:
     ```powershell
     powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   * Cấu hình `$PATH` trong Git Bash (nếu gõ `uv` báo `command not found`):
     ```bash
     echo 'export PATH="$PATH:/c/Users/trann/AppData/Local/Python/pythoncore-3.15-64/Scripts"' >> ~/.bashrc
     source ~/.bashrc
     ```
4. **FFmpeg & FFprobe (Bản Full Gyan.dev có libass + NVENC)**:
   * Cài đặt tự động bằng Windows Package Manager:
     ```bash
     winget install --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
     ```
   * Nạp đường dẫn FFmpeg vào Git Bash:
     ```bash
     echo 'export PATH="$PATH:/c/Users/trann/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin"' >> ~/.bashrc
     source ~/.bashrc
     ```
   * Kiểm tra: `ffmpeg -version` (xác nhận có `--enable-libass` và `--enable-nvenc`).
5. **Node.js 20+ & npm**:
   ```bash
   node -v
   npm -v
   ```

---

## 🐳 3. Khởi Động Hạ Tầng Docker (Postgres, MinIO, RabbitMQ, POT)

Đứng tại thư mục gốc của dự án (`c:\project\tool-cutclip\tool-reup-video`):

### **Bước 3.1: Xử lý Image MinIO (Fix lỗi Docker Hub pull access denied)**
Gần đây MinIO đã gỡ image cộng đồng khỏi Docker Hub. Hãy kéo bản chính thức từ Chainguard và gắn tag:
```bash
docker pull cgr.dev/chainguard/minio:latest
docker tag cgr.dev/chainguard/minio:latest minio/minio:latest
```

### **Bước 3.2: Khởi chạy toàn bộ hạ tầng bằng Docker Compose**
```bash
docker compose --profile minio up -d postgres rabbitmq minio pot-provider
```
Kiểm tra xem các container đã chạy ổn định chưa:
```bash
docker compose --profile minio ps
```

### **Bước 3.3: Khởi tạo Bucket lưu trữ trên MinIO (Chỉ làm 1 lần đầu)**
Tạo bucket `reup-video` khớp với cấu hình trong `backend/.env`:
```bash
docker compose exec minio mc alias set local http://localhost:9000 minioadmin minioadmin
docker compose exec minio mc mb local/reup-video
```
*(Giao diện quản lý file MinIO: `http://localhost:9001` | User: `minioadmin` / Pass: `minioadmin`)*

---

## 🐍 4. Cấu Hình Backend & Database

### **Bước 4.1: Khởi tạo môi trường ảo Python 3.12**
```bash
cd backend

# 1. Tạo venv chỉ định Python 3.12 (uv sẽ tự tải Python 3.12 nếu máy chưa có)
uv venv .venv --python 3.12

# 2. Kích hoạt venv (Git Bash trên Windows)
source .venv/Scripts/activate
```

### **Bước 4.2: Cài đặt Dependencies**

#### Lựa chọn A: Cài đặt bản CPU (Mặc định nhẹ nhàng)
```bash
# Cài đặt PyTorch CPU trước
uv pip install torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu

# Cài đặt toàn bộ dependencies còn lại
uv pip install -r requirements.txt -r requirements-ai.txt -r requirements-dev.txt -r requirements-ocr.txt
```

#### Lựa chọn B: Cài đặt bản GPU (Cho NVIDIA RTX 3060 / CUDA 12.x)
```bash
# Cài đặt PyTorch CUDA 12.4
uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124 --reinstall

# Cài đặt toàn bộ dependencies
uv pip install -r requirements.txt -r requirements-ai.txt -r requirements-dev.txt -r requirements-ocr.txt
```

### **Bước 4.3: Cấu hình file `backend/.env`**
Tạo file `backend/.env` (hoặc sao chép từ `.env.example`). Đảm bảo các thông số sau chính xác:

```ini
# === CSDL PostgreSQL (Cổng 5433) ===
DATABASE_URL=postgresql+psycopg://clipflow:clipflow-dev-change-me@127.0.0.1:5433/clipflow

# === MinIO S3 Local ===
ASSET_STORAGE_BACKEND=s3
ASSET_S3_ENDPOINT=http://localhost:9000
ASSET_S3_BUCKET=reup-video
ASSET_S3_ACCESS_KEY=minioadmin
ASSET_S3_SECRET_KEY=minioadmin
ASSET_S3_REGION=auto
ASSET_S3_ADDRESSING_STYLE=path

# === RabbitMQ & Worker Plane ===
RABBITMQ_URL=amqp://reup:reup-dev-change-me@localhost:5672/
COMPUTE_SERVICE_TOKEN=work-flow
COMPUTE_MAIN_URL=http://127.0.0.1:8000
COMPUTE_SERVICES=whisper,render,transcode,demucs,ocr

# === Thiết bị xử lý (CPU hoặc CUDA) ===
# Nếu dùng CPU:
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
DEMUCS_DEVICE=cpu
VISUAL_OCR_DEVICE=cpu

# Nếu dùng GPU (NVIDIA RTX):
# WHISPER_DEVICE=cuda
# WHISPER_COMPUTE_TYPE=float16
# DEMUCS_DEVICE=cuda
# DECODE_DEVICE=cuda
# VISUAL_OCR_DEVICE=gpu

# === Phân tích giọng (nút "Phân tích giọng" ở Lồng tiếng → Nhiều giọng → Thiết lập) ===
# Mặc định false → nút bị ẩn. Cần thêm worker diarization (Bước 4.5).
STUDIO_SPEAKER_INTELLIGENCE_ENABLED=true
SPEAKER_DEVICE=auto

# === LLM API Key (DeepSeek / Gemini / OpenAI) ===
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-...
JWT_SECRET=clipflow-dev-jwt-secret-change-me
```

### **Bước 4.4: Chạy Migration khởi tạo CSDL PostgreSQL**
Do app chạy chế độ strict Alembic Head (không tự sinh bảng lúc runtime), bạn **bắt buộc** phải chạy lệnh này:
```bash
alembic upgrade head
```

### **Bước 4.5: Venv riêng cho worker Phân tích giọng (diarization) — tùy chọn**
Worker `diarization` (CAM++ / FunASR) dùng venv **riêng** `backend/.venv-speaker` (torch CUDA 13.0), không cài chung `.venv` (CUDA 12.x). Yêu cầu driver NVIDIA ≥ 580 (RTX 3060 driver 610.88 chạy tốt).

File `requirements-speaker-gpu.lock` được sinh cho Linux — cài thẳng trên Windows sẽ lỗi
`nvidia-cufile==... has no wheels with a matching platform tag (win_amd64)`. Bỏ các gói chỉ có trên Linux (wheel torch cu130 trên Windows đã kèm sẵn CUDA):

```bash
cd backend
uv venv .venv-speaker --python 3.12
grep -vE "^(nvidia-|triton|cuda-|uvloop)" requirements-speaker-gpu.lock > /tmp/speaker-win.lock
uv pip install --python .venv-speaker --no-deps --torch-backend cu130 -r /tmp/speaker-win.lock

# Kiểm tra (phải in True + tên GPU)
.venv-speaker/Scripts/python -c "import torch,funasr;print(torch.__version__,torch.cuda.is_available(),torch.cuda.get_device_name(0))"
```

* Lần chạy job đầu tiên worker tự tải model CAM++ từ ModelScope (`~/.cache/modelscope`) và model giới tính giọng từ Hugging Face — không cần token.
* Thực đo: video 8 phút / 133 câu → 9 nhóm giọng trong ~26 giây trên RTX 3060. Không trừ credit.
* Chi tiết: `docs/dev/speaker-worker.md`.

---

## 🔑 5. Tạo Tài Khoản Admin Ban Đầu

Tài khoản người dùng đăng ký mới sẽ có quota dự án là `0` (trạng thái chờ duyệt). Bạn cần tạo tài khoản Admin trước bằng lệnh CLI:

```bash
cd backend
source .venv/Scripts/activate

python -m app.scripts.create_admin --email admin@example.com --password '12345678' --display-name 'System Ops'
```

---

## 🌐 6. Cài Đặt Frontend (React + Vite)

```bash
cd ../frontend
npm install
```

---

## 🚀 7. Khởi Chạy Dự Án Hằng Ngày (3 Terminals)

Mỗi ngày khi làm việc, bạn mở 3 tab Terminal tại thư mục `c:\project\tool-cutclip\tool-reup-video`:

### **Terminal 1: Khởi chạy Backend API**
```bash
cd backend
source .venv/Scripts/activate
uvicorn app.main:app --reload --port 8000
```
```powershell
cd backend
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```
* **API Documentation:** `http://localhost:8000/docs`
* **Health Check:** `http://localhost:8000/api/health`

### **Terminal 2: Khởi chạy Compute Workers (Xử lý Whisper, Demucs, Render, OCR, Diarization)**
```bash
cd /c/project/tool-cutclip/tool-reup-video
./scripts/start-all-workers.sh whisper render demucs ocr diarization
```
*(Script này sẽ gom toàn bộ tiến trình con vào chung 1 màn hình với nhãn `[whisper]`, `[render]`, `[demucs]`, `[diarization]`... Nhấn `Ctrl + C` để dừng tất cả an toàn).*
*`diarization` cần `backend/.venv-speaker` (Bước 4.5). Chưa cài thì bỏ `diarization` khỏi lệnh — các worker khác vẫn chạy bình thường.*

### **Terminal 3: Khởi chạy Frontend Vite**
```bash
cd frontend
npm run dev
```
👉 **Mở trình duyệt truy cập:** `http://localhost:5173`  
* Đăng nhập bằng tài khoản Admin: `admin@example.com` / `12345678`.
* Truy cập trang Admin: `http://localhost:5173/admin` để cấp quota sử dụng cho người dùng khác.

---

## ⚡ 8. Cấu Hình Tăng Tốc Bằng GPU NVIDIA (RTX 3060)

Nếu máy bạn có GPU NVIDIA, hãy chuyển đổi các cấu hình sau để tăng tốc từ 5x - 10x:

| Thành phần | CPU (Mặc định) | GPU NVIDIA CUDA (Tăng tốc) | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Whisper** | `WHISPER_DEVICE=cpu`<br>`WHISPER_COMPUTE_TYPE=int8` | `WHISPER_DEVICE=cuda`<br>`WHISPER_COMPUTE_TYPE=float16` | Thư viện `ctranslate2` tự động ăn GPU, không cần cài thêm package. |
| **Demucs** | `DEMUCS_DEVICE=cpu` | `DEMUCS_DEVICE=cuda` | Yêu cầu PyTorch CUDA: `uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124 --reinstall` |
| **Render / Transcode** | Mặc định CPU libx264 | Thêm `DECODE_DEVICE=cuda` vào `.env` | FFmpeg Gyan.dev sẽ gọi phần cứng NVENC trên RTX 3060. |
| **OCR (Paddle)** | `VISUAL_OCR_DEVICE=cpu` | `VISUAL_OCR_DEVICE=gpu` | Yêu cầu gỡ bản CPU: `uv pip uninstall paddlepaddle` và cài `uv pip install paddlepaddle-gpu -i https://www.paddlepaddle.org.cn/packages/stable/cu126/` |

---

## ❓ 9. Bảng Xử Lý Sự Cố Thường Gặp (Troubleshooting)

| Lỗi gặp phải | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| **`pull access denied for minio/minio`** | Docker Hub đã gỡ image MinIO community. | Kéo từ Chainguard rồi tag lại: `docker pull cgr.dev/chainguard/minio:latest && docker tag cgr.dev/chainguard/minio:latest minio/minio:latest`. |
| **`torchcodec has no wheels with cp315`** | Tạo venv bằng Python 3.15 quá mới, hệ sinh thái AI chưa hỗ trợ. | Xóa venv và tạo lại với Python 3.12: `rm -rf .venv && uv venv .venv --python 3.12`. |
| **`bash: uv: command not found`** | Thư mục Scripts của Python chưa nằm trong biến môi trường `$PATH`. | Thêm vào `~/.bashrc`: `echo 'export PATH="$PATH:/c/Users/trann/AppData/Local/Python/pythoncore-3.15-64/Scripts"' >> ~/.bashrc && source ~/.bashrc`. |
| **`Couldn't find ffmpeg or avconv`** | FFmpeg chưa được cài hoặc chưa có trong PATH của terminal. | Cài bản full: `winget install --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements`, sau đó nạp PATH vào `~/.bashrc`. |
| **`NameError: name 'TranscriptSegment' is not defined`** | Khi chạy `create_admin.py`, ORM chưa nạp registry các model liên kết. | Script `create_admin.py` đã được cập nhật gọi `load_all_models()`. Chạy lại lệnh tạo admin. |
| **`PostgreSQL is not reachable (OperationalError)`** | Docker Postgres chưa bật hoặc sai cổng. | Kiểm tra Docker: `docker compose ps`. Cổng trong `backend/.env` phải khớp với `.env` gốc (mặc định cổng `5433`). |
| **App dừng không khởi động, báo Alembic revision** | CSDL chưa chạy các bản cập nhật bảng mới nhất. | Chạy lệnh: `alembic upgrade head`. |
| **Tác vụ Whisper/Render/Demucs treo vô tận** | Chưa bật RabbitMQ hoặc chưa khởi chạy Worker. | Đảm bảo Docker RabbitMQ đang chạy và Terminal 2 đang chạy `./scripts/start-all-workers.sh`. |
| **Không thấy nút "Phân tích giọng"** | `STUDIO_SPEAKER_INTELLIGENCE_ENABLED` chưa bật (mặc định `false`). | Thêm `STUDIO_SPEAKER_INTELLIGENCE_ENABLED=true` vào `backend/.env`, restart backend, tải lại trang. Kiểm tra: `/api/health` trả `"speaker_intelligence_enabled": true`. |
| **Bấm "Phân tích giọng" xong treo ở "Đang chờ"** | Chưa chạy worker `diarization`. | Chạy `./scripts/start-all-workers.sh diarization` (cần `.venv-speaker`, Bước 4.5). |
| **`ERROR: .venv-speaker missing`** | Chưa tạo venv riêng cho diarization. | Làm Bước 4.5. |
| **`nvidia-cufile ... has no wheels ... win_amd64`** | Cài thẳng `requirements-speaker-gpu.lock` (lock Linux) trên Windows. | Lọc bỏ `nvidia-*`, `cuda-*`, `triton`, `uvloop` rồi cài lại (Bước 4.5). |
| **Video YouTube chỉ tải được ~360p** | Thiếu dịch vụ PO Token Provider. | Đảm bảo container `pot-provider` đang chạy trong Docker (`docker compose ps`). |
