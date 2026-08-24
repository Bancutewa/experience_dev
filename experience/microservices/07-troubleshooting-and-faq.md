# 07. Cẩm nang Xử lý sự cố & FAQ (Troubleshooting & FAQ)

Tài liệu này tổng hợp toàn bộ các lỗi thực tế hay gặp trong quá trình vận hành hệ thống Microservices ClipFlow AI và hướng dẫn xử lý triệt để.

---

## 🛠️ Danh mục lỗi & Cách khắc phục nhanh

### 1. Lỗi `HTTP 401 (COMPUTE_SERVICE_TOKEN)`
- **Hiện tượng:** Khi chạy worker (`start-whisper-process.sh` hoặc `python -m app.compute_services.main`), log báo lỗi:
  ```text
  ERROR:__main__:compute auth preflight failed: HTTP 401 (COMPUTE_SERVICE_TOKEN)
  ```
- **Nguyên nhân:**
  1. Giá trị `COMPUTE_SERVICE_TOKEN` trên Worker không khớp với Main API.
  2. Bạn vừa sửa file `backend/.env` nhưng **chưa restart Main API (`uvicorn`)**. Uvicorn chỉ tự reload file `.py`, không tự nạp lại biến môi trường `.env`.
- **Cách khắc phục:**
  1. Mở Terminal đang chạy `uvicorn`, bấm `Ctrl + C` và chạy lại: `uvicorn app.main:app --reload --port 8000`.
  2. Kiểm tra lại giá trị `COMPUTE_SERVICE_TOKEN` ở cả 2 bên phải giống hệt nhau.

---

### 2. Lỗi `RABBITMQ_URL empty; rabbit-main not started`
- **Hiện tượng:** Khởi động Main API thấy log:
  ```text
  app.core.rabbit INFO RABBITMQ_URL empty; rabbit-main not started
  ```
- **Nguyên nhân:** Biến `RABBITMQ_URL` trong `backend/.env` đang bị bỏ trống hoặc bị comment dấu `#`.
- **Cách khắc phục:**
  1. Đảm bảo container RabbitMQ đang chạy: `docker compose up -d rabbitmq`.
  2. Điền đúng URL vào `backend/.env`:
     ```env
     RABBITMQ_URL=amqp://reup:reup-dev-change-me@localhost:5672/
     ```
  3. Khởi động lại Main API.

---

### 3. Tác vụ bị treo ở trạng thái `queued` hoặc `running` mãi không xong
- **Hiện tượng:** Bấm bóc lời Whisper hoặc Render trên web nhưng thanh tiến trình cứ đứng yên ở 0% hoặc vòng xoay vô tận.
- **Nguyên nhân:**
  1. Chưa có Worker nào được bật để nhận queue tương ứng (ví dụ: chạy render nhưng Worker chỉ bật `COMPUTE_SERVICES=whisper`).
  2. Worker bị crash ngầm do tràn bộ nhớ (OOM).
- **Cách khắc phục:**
  1. Mở giao diện RabbitMQ tại `http://localhost:15672` (user `reup` / pass `reup-dev-change-me`) -> vào tab **Queues** xem tin nhắn có bị ứ đọng không.
  2. Đảm bảo biến `COMPUTE_SERVICES` trong `.env` có đủ tên queue cần chạy:
     ```env
     COMPUTE_SERVICES=whisper,render,transcode,ocr
     ```
  3. Bật Worker: `python -m app.compute_services.main`.

---

### 4. Lỗi `TorchCodec is required` hoặc `libnvrtc.so missing` (Tách âm Demucs)
- **Hiện tượng:** Khi chạy tách lời/nhạc (Demucs), log báo lỗi thiếu thư viện `torchcodec` hoặc đòi thư viện CUDA trên máy CPU.
- **Nguyên nhân:** Lệnh `pip install` vô tình cài đặt bản `torchcodec` dành cho GPU thay vì CPU.
- **Cách khắc phục:**
  Cài đặt lại đúng phiên bản CPU từ index chính thức của PyTorch:
  ```bash
  cd backend
  uv pip install torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu
  ```

---

### 5. Lỗi đăng ký User xong không tạo được Project (Lỗi `quota_zero` / Màn hình `/waiting`)
- **Hiện tượng:** User mới đăng ký tài khoản xong bị đưa vào trang chờ `/waiting` và API báo lỗi `403 quota_zero`.
- **Nguyên nhân:** Đây là tính năng bảo vệ tài nguyên (Quota Gate) trong hệ thống multi-user. Mặc định mọi user mới tạo đều có `project_limit = 0`.
- **Cách khắc phục:**
  1. Đăng nhập bằng tài khoản Admin.
  2. Truy cập trang Quản trị: `http://localhost:5173/admin` -> tab **Users**.
  3. Tìm user đó và nâng **Project Limit** (ví dụ: `5` hoặc `10`).

---

## ❓ Câu hỏi thường gặp (FAQ)

### Q1: Tôi có thể chạy nhiều Worker cùng lúc trên nhiều máy tính khác nhau không?
👉 **Hoàn toàn được!** Đây chính là sức mạnh lớn nhất của kiến trúc này.
- Bạn có thể bật 1 Worker trên máy cá nhân, 2 Worker trên VPS GPU 1, 3 Worker trên VPS GPU 2.
- Tất cả các Worker chỉ cần cùng trỏ về địa chỉ `RABBITMQ_URL` và `COMPUTE_MAIN_URL` của server Main. RabbitMQ sẽ tự động chia đều việc theo cơ chế **Round-Robin** hoặc **Prefetch** (máy nào rảnh thì nhận việc trước).

### Q2: Tại sao dự án dùng RabbitMQ thuần (Pika) mà không dùng Celery hay Redis?
👉 **Lý do kỹ thuật cốt lõi:**
1. **Kiểm soát tuyệt đối Publisher Confirms:** Pika cho phép kiểm soát chính xác khi nào một message đã được lưu bền vững vào đĩa của Broker (`confirm=True`).
2. **Loại bỏ phụ thuộc cồng kềnh:** Celery mang theo nhiều cấu trúc phức tạp, khó can thiệp sâu vào luồng Graceful Drain (SIGINT/SIGTERM) khi cần hoàn thành nốt video render kéo dài 30 phút.
3. **Tiết kiệm RAM:** Client RabbitMQ thuần tiêu tốn rất ít RAM (<10MB) so với Celery runtime.

### Q3: Tốc độ xử lý giữa CPU và GPU chênh lệch như thế nào?
- **Whisper (Bóc lời video 5 phút):**
  - Chạy CPU (Int8 CTranslate2): Mất khoảng **15 - 30 giây**.
  - Chạy GPU (NVIDIA RTX 3060/4090): Mất khoảng **3 - 8 giây**.
- **Render Video (1080p 60fps kèm Blur & Subtitle):**
  - Chạy CPU (`libx264`): Mất khoảng **2 - 4 phút** (CPU load 100%).
  - Chạy GPU (`h264_nvenc`): Mất khoảng **20 - 40 giây**.

### Q4: Nếu muốn thêm một AI Worker mới (như AI Face Tracking / AI Voice Cloning) thì cần làm gì?
Các bước mở rộng rất dễ dàng:
1. Đặt tên service mới trong `backend/app/compute_services/const/` (ví dụ: `VOICE_CLONE = "voice_clone"`).
2. Tạo queue mới `reup.voice_clone` trong `backend/app/const/rabbit.py`.
3. Tạo thư mục handler `backend/app/compute_services/voice_clone/run.py`.
4. Đăng ký subscriber trong `backend/app/compute_services/main.py`.
👉 **Xong!** Không hề ảnh hưởng hay làm gián đoạn các worker đang chạy khác.

---

🎉 **Chúc mừng bạn đã làm chủ toàn bộ kiến trúc Microservices / Compute Plane của ClipFlow AI!**
