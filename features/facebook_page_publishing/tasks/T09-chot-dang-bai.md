# T09: Chốt đăng bài (không code)

> Plan: [03 §4](../03-tu-dong-dang-bai.md#4-các-vấn-đề-cần-giải-quyết). Dùng kết quả phần đăng bài của T01.

## Quyết định chính thức (Chốt 2026-11-12)

- [x] **P1 (Nền tảng):** Chỉ **Facebook Page**. Instagram để giai đoạn sau.
- [x] **P2 (Định dạng):** **Người dùng chọn Đăng Reels hoặc Đăng Video thường**. Backend xử lý cả 2 endpoint (`/{page-id}/video_reels` và `/{page-id}/videos`).
  - Chọn Reels mà video không đạt chuẩn Reels (dọc 9:16, 3–90 giây theo tài liệu Meta, kiểm lại khi làm T10) → báo lỗi 400 khi tạo job. **Không** tự đổi sang video thường.
- [x] **P3 (Hẹn giờ):** **Tự làm Scheduler** (lưu lịch trong `publish_jobs`, worker đến giờ tự quét và đăng), không dùng scheduler của Meta. Làm ở T12; T10 chỉ "đăng ngay".
- [x] **P4 (Credit):** **Thu credit mỗi lần đăng**, đăng lỗi → hoàn 100%.
  - **Giá do admin chỉnh**: dùng bảng giá có sẵn (`usage_pricing`, màn Admin › Billing › Pricing), thêm `pricing_key` mới (VD `publish.facebook_page`), `unit = fixed`. Không làm màn admin mới.
  - Giữ credit khi tạo job, hoàn khi job `failed` bằng cơ chế charge/release có sẵn (`services/billing_charges.py`, `charge_release_reason.py`).
  - Chưa có giá (admin chưa tạo / đã tắt) → tạo job báo lỗi rõ ràng, không đăng miễn phí.
- [x] **P5 (Phạm vi đăng):** **1 video → 1 Page mỗi lần** (dropdown chọn 1 Page). Cần đăng nhiều Page thì mở rộng sau (backend chỉ là tạo nhiều job).
- [x] **P6 (Báo lỗi):** **Làm đơn giản trước**:
  - Trong app: danh sách bài đăng trên `/publishing` có trạng thái + lý do lỗi.
  - Email khi đăng lỗi (dùng `services/email` có sẵn), nói lý do + đã hoàn credit.
  - **Chuông thông báo để sau** (app chưa có hệ thống notification).
- [x] **Upload:** **Upload trực tiếp** từ storage của server lên Facebook API (resumable khi file lớn), không đưa URL công khai cho Facebook tự tải.

## Rủi ro còn mở
- O3: cách giải trình nội dung "reup" khi nộp App Review `pages_manage_posts` → chốt trước khi quay video nộp (T11).

---

## Xong khi
✅ P1–P6 đã có câu trả lời. T10 làm sau T08 (nghiệm thu GĐ1).
