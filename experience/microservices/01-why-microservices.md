# 01. Tại sao cần Microservices? (Vấn đề Monolith & Giải pháp Compute Plane)

Trong các ứng dụng web truyền thống (CRUD app), kiến trúc **Monolith** (tất cả code gom vào một ứng dụng duy nhất) thường là sự lựa chọn tốt nhất vì dễ viết, dễ deploy và không tốn chi phí quản lý mạng.

Tuy nhiên, khi bước vào thế giới **Xử lý Media & AI (Video Processing, Speech-to-Text, Computer Vision OCR, FFmpeg Encoding)**, Monolith nhanh chóng trở thành một **cơn ác mộng**.

Bài viết này phân tích sâu những giới hạn chết người của Monolith và lý do vì sao dự án ClipFlow AI bắt buộc phải phân tách thành mô hình **Control Plane vs Compute Plane**.

---

## 1. Những "cơn ác mộng" khi chạy Monolith xử lý Video & AI

### 🔴 Vấn đề 1: Resource Contention & OOM (Out Of Memory) Crash
- Một tác vụ bóc lời bằng Whisper (Model `large-v3` hoặc `medium`) có thể ngốn từ **2GB đến 6GB RAM/VRAM**.
- Một tác vụ tách nhạc nền bằng Demucs (`htdemucs`) ngốn thêm **2GB - 4GB RAM**.
- Khi nhiều người dùng cùng lúc bấm "Bóc lời" và "Render", RAM của máy chủ bị đẩy lên 100%. Hệ điều hành (hoặc Docker) sẽ kích hoạt **OOM Killer** để tắt process.
- **Hậu quả trong Monolith:** Vì FastAPI và Worker nằm chung 1 process/container, OOM Killer sẽ **giết luôn cả Web Server**. Toàn bộ người dùng đang duyệt web bị sập ngay lập tức (Lỗi `502 Bad Gateway`).

### 🔴 Vấn đề 2: Chặn Event Loop (Event Loop Blocking) & Thread Starvation
- FastAPI được xây dựng trên nền tảng `asyncio`.
- Các thư viện AI như PyTorch, CTranslate2, PaddleOCR hay tiến trình con `subprocess.run(ffmpeg)` là các tác vụ **CPU-bound / GPU-bound cực nặng**.
- Khi một tác vụ nặng chiếm trọn CPU, các luồng xử lý I/O (như API đăng nhập, lấy danh sách project, cập nhật tiến độ) bị bỏ đói (Thread Starvation).
- **Hậu quả:** Giao diện web bị đơ, spinner quay vô tận, người dùng tưởng hệ thống bị treo.

### 🔴 Vấn đề 3: Sự bất đối xứng về tài nguyên (Resource Asymmetry)
- **API Web (FastAPI):** Là tác vụ **I/O-bound** (đọc ghi database, nhận request HTTP, trả JSON). Nó chỉ cần CPU yếu (1-2 Core) và rất ít RAM (200MB - 500MB). Không cần GPU.
- **Compute Tasks (Whisper / OCR / Render):** Là tác vụ **Compute-bound**. Chúng đòi hỏi GPU khủng (NVIDIA RTX, CUDA) hoặc nhiều Core CPU, RAM lớn.
- **Sự lãng phí:** Nếu để Monolith, bạn phải thuê một con VPS GPU đắt tiền (50$ - 150$/tháng) chỉ để chạy một server web nhỏ! Ngược lại, nếu chạy VPS giá rẻ (5$/tháng) thì không thể chạy nổi Whisper/OCR.

### 🔴 Vấn đề 4: Ác mộng Dependency & Kích thước Image (Docker Bloat)
- Nếu gộp chung: Image Docker của bạn phải chứa:
  - Node.js + Chromium Playwright (để quản lý cookie).
  - PyTorch + Torchaudio + TorchCodec.
  - PaddlePaddle + CUDA Runtime (12.x / 13.x).
  - FFmpeg + Libass + CTranslate2.
- **Kích thước Image lên tới 15GB - 20GB!** Mỗi lần sửa 1 dòng code frontend hay API, bạn phải chờ build và deploy một image khổng lồ, thời gian CI/CD kéo dài cả tiếng đồng hồ.

---

## 2. Giải pháp: Phân tách Control Plane & Compute Plane

Thay vì xem toàn bộ hệ thống là "Web Server", dự án phân tách rõ ràng thành 2 thế giới độc lập:

```mermaid
graph TD
    subgraph Control_Plane ["CONTROL PLANE (BỘ NÃO ĐIỀU HÀNH)"]
        direction TB
        CP_Desc["- Nhẹ, ổn định, chạy 24/7 trên VPS thường\n- Quản lý Database PostgreSQL, User JWT, Quota\n- Điều phối công việc, không trực tiếp xử lý nặng\n- Rơi vào trạng thái I/O-bound"]
    end

    subgraph Broker ["MESSAGE BROKER (CẦU NỐI ĐỒNG BỘ)"]
        MB_Desc["- RabbitMQ lưu trữ hàng đợi tin cậy (Durable Queues)\n- Tách rời hoàn toàn Main API khỏi Workers"]
    end

    subgraph Compute_Plane ["COMPUTE PLANE (CÔNG NHÂN XỬ LÝ)"]
        direction TB
        Worker_Desc["- Nặng, stateless, có thể co giãn (Auto-scaling)\n- Chỉ chạy khi có việc, có thể thuê theo giờ trên RunPod/Vast.ai\n- Chuyên dụng cho CPU/GPU nặng (Whisper, OCR, FFmpeg)\n- Rơi vào trạng thái Compute-bound"]
    end

    Control_Plane -->|Bắn Job ID| Broker
    Broker -->|Nhận Job ID| Compute_Plane
    Compute_Plane -->|Bắn Tiến độ / Kết quả| Broker
    Broker -->|Cập nhật State| Control_Plane
```

---

## 3. Bảng so sánh chi tiết: Monolith vs Compute Plane

| Tiêu chí | Mô hình cũ (Monolith) | Mô hình mới (Compute Plane) |
| :--- | :--- | :--- |
| **Độ ổn định (Reliability)** | Worker crash (OOM) làm **sập toàn bộ API web**. | Worker crash thì Main API vẫn chạy bình thường, job được requeue tự động. |
| **Khả năng mở rộng (Scalability)** | Không thể scale ngang vì model AI nằm chung process với API. | Main API giữ nguyên 1 node, Compute Worker có thể scale lên **5, 10, 50 GPU** tùy tải. |
| **Chi phí hạ tầng (Cost)** | Phải nuôi VPS GPU đắt tiền liên tục 24/7. | Main chạy trên VPS 5$/tháng; Worker GPU chỉ bật khi có nhiều video cần xử lý. |
| **Bảo trì & Build (CI/CD)** | Image 15GB, build mất 30-45 phút. | Image Main tách riêng (~1.5GB); Image Worker đóng gói riêng theo từng loại (`Dockerfile.worker`, `Dockerfile.worker-cpu`, `Dockerfile.worker-ocr-gpu`). |
| **Môi trường phát triển (Dev Local)** | Máy không có GPU không chạy nổi dự án. | Máy không GPU vẫn chạy được Main + Worker CPU (`WHISPER_DEVICE=cpu`) cực kỳ mượt mà. |

---

## 4. Ranh giới cốt lõi (Core Principles)

Để kiến trúc này hoạt động hoàn hảo, hệ thống tuân thủ 3 nguyên tắc bất di bất dịch:

1. 🔒 **Main is the sole DB writer:** Duy nhất Main API được quyền kết nối và ghi vào PostgreSQL. Worker **không có `DATABASE_URL`**, chỉ đọc/ghi qua Internal API của Main (máy GPU thuê ngoài không cầm credential DB).
2. 📦 **Stateless Workers:** Worker không lưu trạng thái lâu dài. Mọi thông tin cần thiết đều được lấy qua API nội bộ của Main khi bắt đầu nhận Job.
3. 📨 **Zero-Payload AMQP:** Tin nhắn bắn qua RabbitMQ chỉ chứa định danh ID ngắn gọn: `{ "job_id": "cjob_..." }`. Không truyền file video hay binary qua RabbitMQ để tránh nghẽn băng thông hàng đợi.

---

> ➡️ **Tiếp theo:** Đọc bài [**02. Thiết kế Kiến trúc Tổng thể**](./02-architecture-design.md) để tìm hiểu chi tiết cấu trúc các module và cách phân chia layer trong code.
