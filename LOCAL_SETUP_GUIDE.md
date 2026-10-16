# Hướng Dẫn Chạy Dự Án ClipFlow AI Dưới Local (Step-by-Step)

> **Đường dẫn repo:** `c:\project\tool-cutclip\tool-reup-video`  
> **Tệp tài liệu:** `tian-context/LOCAL_SETUP_GUIDE.md`  
> **Ngày cập nhật:** 03/08/2026

---

## 🛠️ 1. Yêu Cầu Môi Trường Bắt Buộc (Prerequisites)

Trước khi bắt đầu, hãy đảm bảo máy tính của bạn đã cài đặt các công cụ sau:

1. **Python 3.10+** (Khuyến nghị **Python 3.12**).
2. **FFmpeg** & **FFprobe** đã thêm vào đường dẫn hệ thống (`PATH`):
   ```bash
   ffmpeg -version
   ffprobe -version
   ```
3. **Node.js 18+** & **npm**:
   ```bash
   node -v
   npm -v
   ```
4. **Công cụ `uv` (Khuyên dùng cho Python venv):**
   - Giúp cài đặt package Python siêu nhanh và chính xác:
   - Windows: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`
   - Linux/macOS: `curl -LsSf https://astral.sh/uv/install.sh | sh`

---

## 📥 2. Cài Đặt Chi Tiết Lần Đầu (Initial Setup)

Mở Terminal tại thư mục dự án `c:\project\tool-cutclip\tool-reup-video`.

### **Bước 2.1: Cấu hình Backend (Python Virtualenv)**

```bash
# 1. Chuyển vào thư mục backend
cd backend

# 2. Tạo môi trường ảo .venv bằng uv
uv venv .venv

# 3. Active môi trường ảo (trong Git Bash):
source .venv/Scripts/activate      # Trên Windows (Git Bash)
# source .venv/bin/activate        # Trên Linux / macOS

# 4. Cài đặt bộ thư viện PyTorch CPU trước (BẮT BUỘC để tránh lỗi TorchCodec/CUDA)
uv pip install torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu

# 5. Cài đặt toàn bộ dependencies còn lại của Backend
uv pip install -r requirements.txt -r requirements-ai.txt -r requirements-dev.txt

# 6. Tạo file cấu hình môi trường .env từ mẫu
cp .env.example .env
```

> **⚠️ LƯU Ý BẬT KEY LLM:**  
> Mở file `backend/.env` bằng VS Code / Notepad:
> - Điền `LLM_API_KEY=sk-...` (như DeepSeek, OpenAI, MiniMax API key) nếu muốn sử dụng tính năng **Highlight AI**, **Dịch thuật** và **Sinh metadata**.
> - Điền `JWT_SECRET=chuoi-ngau-nhien-do-dai-lon` để bảo mật token đăng nhập.

---

### **Bước 2.2: Cấu hình Frontend (React + Vite)**

```bash
# 1. Chuyển sang thư mục frontend
cd ../frontend

# 2. Cài đặt các gói npm
npm install
```

---

### **Bước 2.3: Cài đặt Playwright Cookie System (Tùy chọn)**

Chỉ cần thiết nếu bạn muốn tự động lấy & duy trì cookie Douyin/TikTok qua Chromium:

```bash
cd ../backend

# Cài đặt python package
uv pip install -r requirements-cookies.txt

# Tải browser Chromium bằng Playwright trong Git Bash (chú ý dùng dấu / gạch chéo tiến):
.venv/Scripts/playwright install chromium
# Hoặc chạy qua python:
python -m playwright install chromium
```

> **💡 LƯU Ý CHO GIT BASH (WINDOWS):**  
> Trong Git Bash, dấu gạch chéo ngược `\` được hiểu là ký tự escape. Do đó **LUÔN dùng dấu gạch chéo xuôi `/`** cho mọi đường dẫn:  
> ✅ Đúng: `.venv/Scripts/playwright install chromium`  
> ❌ Sai: `.venv\Scripts\playwright install chromium` (sẽ bị lỗi `command not found`)

---

## 🔑 3. Tạo Tài Khoản Admin Ban Đầu (Bắt Buộc)

Do ứng dụng hỗ trợ Multi-user và mặc định các tài khoản người dùng đăng ký mới sẽ có `project_limit = 0` (màn chờ cấp quyền), bạn **cần tạo 1 tài khoản Admin bằng CLI** trước:

Chạy lệnh sau trong thư mục `backend/` (đã active `.venv` hoặc gọi trực tiếp python của `.venv`):

```bash
cd backend

# Tạo Admin với email và password tự chọn (Password tối thiểu 8 ký tự)
python -m app.scripts.create_admin --email admin@example.com --password '12345678' --display-name 'System Ops'
```

---

## 🚀 4. Chạy Dự Án Dưới Local (Step-by-Step)

Dự án hỗ trợ 2 chế độ chạy: **Dev Mode** (dành cho phát triển/code) và **Production-like Mode**.

### 🌟 Cách 1: Chạy Dev Mode (Khuyên Dùng - 2 Terminals)

#### **Terminal 1: Khởi chạy Backend API + PO Token Provider**
Tại thư mục gốc của dự án (`c:\project\tool-cutclip\tool-reup-video`):

```bash
  cd backend
  source .venv/Scripts/activate   # Windows Git Bash (Linux/Mac: source .venv/bin/activate)
  uvicorn app.main:app --reload --port 8000
```
```bash
  cd backend
  source .venv/Scripts/activate   # Windows Git Bash (Linux/Mac: source .venv/bin/activate)
  python -m app.compute_services.main
```

quay ngược phiên bản
alembic stamp --purge 0008

*Lệnh này sẽ tự động bật PO Token Provider (giúp tải video YouTube 1080p) và khởi chạy FastAPI backend Uvicorn ở cổng **8000**.*

- Swagger API Specs: `http://localhost:8000/docs`
- Healthcheck: `http://localhost:8000/api/health`

#### **Terminal 2: Khởi chạy Frontend Vite Dev Server**
Mở một cửa sổ Terminal thứ 2 tại gốc dự án:

```bash
./scripts/dev-frontend.sh
# Hoặc: cd frontend && npm run dev
```
*Vite dev server sẽ chạy ở cổng **5173** và tự động proxy `/api` sang cổng 8000.*

👉 **Mở trình duyệt truy cập ứng dụng:** `http://localhost:5173`

---

### 📦 Cách 2: Chạy Single Process / Production-like (1 Terminal)

Nếu bạn chỉ muốn chạy duy nhất 1 trang web trên cổng 8000:

```bash
# 1. Build trang Frontend React thành file tĩnh
cd frontend
npm run build

# 2. Khởi chạy duy nhất Backend (Backend sẽ tự phục vụ các file dist)
cd ..
./start.sh
```

👉 **Mở trình duyệt truy cập ứng dụng:** `http://localhost:8000`

---

## 👤 5. Đăng Nhập & Cấp Quota Sử Dụng Cho Người Dùng

1. Truy cập giao diện tại `http://localhost:5173` (hoặc `:8000`).
2. Đăng nhập bằng tài khoản **Admin** vừa tạo ở **Bước 3** (`admin@example.com` / `AdminPassword123`).
3. Truy cập màn hình Admin: `http://localhost:5173/admin`.
4. Tại tab **Users**:
   - Khi có user mới tự đăng ký qua trang `/register`, hạn mức project của họ sẽ là `0`.
   - Admin bấm vào icon **Sửa** (Edit), chỉnh **Project limit** thành số lượng mong muốn (ví dụ: `10` hoặc `50`).
5. Đăng nhập bằng tài khoản User vừa được cấp quota để bắt đầu tạo Project Cắt Highlight / Bản Địa Hóa Video.

---

## ❓ 6. Xử Lý Sự Cố Thường Gặp (Troubleshooting)

| Lỗi gặp phải | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| **`bash: .venvScriptsplaywright: command not found`** | Dùng dấu `\` trong Git Bash làm mất ký tự gạch chéo. | Đổi tất cả dấu `\` thành `/`: `.venv/Scripts/playwright install chromium` hoặc `python -m playwright install chromium`. |
| **Lỗi `TorchCodec is required` hoặc `libnvrtc.so`** | Cài nhầm bản PyTorch CUDA từ PyPI thay vì bản CPU. | Chạy lại: `uv pip install torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu` |
| **Tải video YouTube chỉ được độ phân giải 360p** | PO Token Provider chưa bật. | Chạy qua script `./start.sh` (script này tự bật Node.js PO Token service tại `127.0.0.1:4416`). |
| **User đăng nhập xong bị dừng ở màn `/waiting`** | Tài khoản có `project_limit = 0`. | Đăng nhập Admin vào `/admin` $\rightarrow$ Users $\rightarrow$ Cấp `Project limit > 0`. |
| **FFmpeg not found / command error** | Máy chưa thêm FFmpeg vào biến môi trường `PATH`. | Tải FFmpeg binary, giải nén và thêm thư mục `bin` vào `PATH` hệ thống. |
