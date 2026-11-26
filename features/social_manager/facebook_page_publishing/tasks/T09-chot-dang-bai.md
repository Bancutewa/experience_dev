# T09: Chốt đăng bài (không code)

> Plan: [03 §4](../03-tu-dong-dang-bai.md#4-các-vấn-đề-cần-giải-quyết). Dùng kết quả phần đăng bài của T01.

## Quyết định chính thức (Chốt 2026-11-12)

- [x] **P1 (Nền tảng):** Chỉ **Facebook Page**. Instagram để giai đoạn sau.
- [x] **P2 (Định dạng):** **Người dùng chọn Đăng Reels hoặc Đăng Video thường**. Backend xử lý cả 2 endpoint (`/{page-id}/video_reels` và `/{page-id}/videos`).
  - Chọn Reels mà video không đạt chuẩn Reels → **400** khi tạo bài đăng.
  - Chuẩn Reels theo [Reels Publishing API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing): tỉ lệ 9:16, tối thiểu 540×960 (nên 1080×1920), dài 3–90 giây, 24–60 fps.
- [x] **P3 (Hẹn giờ):** **Tự làm Scheduler** (lưu lịch trong `publish_jobs`, đến giờ tự chạy job đăng), không dùng scheduler của Meta. Làm ở T12; T10 chỉ "đăng ngay".
- [x] **P4 (Credit):** thêm 1 billing key cho đăng bài, giữ / trừ / hoàn **y như các thao tác khác đang dùng billing key**. Giá do admin đặt; admin để miễn phí thì là miễn phí. Không thêm luật riêng.
- [x] **P5 (Phạm vi đăng):** **1 video → 1 Page mỗi lần** (dropdown chọn 1 Page). Cần đăng nhiều Page thì mở rộng sau (backend chỉ là tạo nhiều job).
- [x] **P6 (Báo lỗi):** **Làm đơn giản trước**:
  - Trong app: danh sách bài đăng trên `/publishing` có trạng thái + lý do lỗi.
  - Email khi đăng lỗi (dùng `services/email` có sẵn), nói lý do + đã hoàn credit.
  - **Chuông thông báo để sau** (app chưa có hệ thống notification).
- [x] **Upload:** **Upload trực tiếp** từ storage của server lên Facebook API (resumable khi file lớn), không đưa URL công khai cho Facebook tự tải.
- [x] **Nguồn video:** cả 2: video đã render **và** file chọn từ máy. Chi tiết: [03 Vấn đề 3](../03-tu-dong-dang-bai.md#vấn-đề-3-tải-video-lên-facebook).
- [x] **U1:** file từ máy dùng nguyên luồng upload có sẵn (thành Studio project, thu `source_intake` như cũ), không viết luồng upload mới.
- [x] **U2:** job đăng chạy bằng **thread nền trong Main** (theo mẫu `services/download/batch.py`), không dùng worker RabbitMQ.

## Rủi ro còn mở
- O3: cách giải trình nội dung "reup" khi nộp App Review `pages_manage_posts` → chốt trước khi quay video nộp (T14).

---

## Xong khi
✅ P1–P6, U1, U2 đã có câu trả lời. T10 làm sau T08 (nghiệm thu GĐ1).
