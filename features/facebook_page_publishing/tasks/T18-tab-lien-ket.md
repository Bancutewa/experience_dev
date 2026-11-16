# T18: Làm lại tab "Liên kết"

> Phụ thuộc: T17. Mockup: [`../dang-facebook-lien-ket-v3.png`](../dang-facebook-lien-ket-v3.png).
> Lý do (2026-11-16): mentor chê giao diện liên kết cũ. Cửa sổ của Meta (Login for Business, chọn Page + quyền) **không sửa được**; chỉ làm đẹp phần trong app và báo trước cho người dùng.

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T18a | BE: trả `page_url` cho mỗi Page | pytest | ⬜ |
| T18b | FE: màn "Chưa liên kết" | vitest + Chrome | ⬜ |
| T18c | FE: màn "Đã liên kết" | vitest + Chrome | ⬜ (sau T18a) |

### T18a — BE: link Page
- `GET /api/integrations/facebook`: mỗi Page thêm `page_url = https://www.facebook.com/{remote_id}`. Không trả token.
- Verify: pytest có `page_url` đúng.

### T18b — FE: Chưa liên kết
- Logo Facebook, tiêu đề, 1 dòng mô tả.
- 3 bước: Đăng nhập Facebook → Chọn Page cho phép → Đồng ý quyền đăng bài.
- "Quyền sẽ xin" (khớp quyền thật trong Facebook Login config): xem danh sách Page, đăng bài và video lên Page, đọc tương tác bài đăng.
- Ghi chú: Facebook mở cửa sổ riêng để chọn Page; gỡ liên kết bất cứ lúc nào.
- Nút "Tiếp tục với Facebook" màu Facebook (thêm token màu trong `global.css`, không hardcode).
- Verify: vitest nút gọi `onConnect`; Chrome desktop + mobile.

### T18c — FE: Đã liên kết
- Đầu thẻ: "Đã liên kết với {tên}", nhãn trạng thái, nút "Liên kết lại"; **"Ngắt liên kết" chuyển vào ⋮** (giữ hộp xác nhận cũ).
- Danh sách Page: avatar, tên, "{n} bài đã đăng" (đếm từ danh sách bài, FE), nhãn trạng thái, "Mở Page" (`page_url`, tab mới).
- Ô "Sẵn sàng đăng bài" + nút "Tạo bài đăng →" (giữ `onCreatePost`).
- Giữ cảnh báo "cần liên kết lại" khi Page mất quyền.
- Verify: vitest đếm bài theo Page, menu ⋮ mở hộp xác nhận; Chrome desktop + mobile.

## Xong khi
Tab khớp mockup v3; pytest link + vitest publishing + build pass; user duyệt. Sau T18 → T14 (kiểm thử + App Review).
