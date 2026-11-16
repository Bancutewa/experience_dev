# T17: Làm lại tab "Lịch sử"

> Phụ thuộc: T16 (cơ chế điền sẵn form). Mockup: [`../dang-facebook-lich-su-v3.png`](../dang-facebook-lich-su-v3.png).
> Tham khảo Buffer tab Sent (2026-11-16): chia theo ngày, giờ bên trái, thẻ có ảnh video bên phải, "Go to post", ⋮.

## Đã chốt (user 2026-11-16)

- [x] **Q3 Số liệu** (lượt xem, cảm xúc…): **task riêng T17d, làm sau**; T17a–c không hiện số liệu.
- [x] **Q4 Mục "Chi tiết bài đăng"** trong ⋮: **bỏ**, chỉ giữ Sao chép link + Nhân bản.
- [x] **Không tag / chuyên mục** (xem T16): thẻ không có chip tag, không lọc theo tag.

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T17a | FE: danh sách theo ngày + thẻ bài | vitest + Chrome | ⬜ |
| T17b | FE: bộ lọc trạng thái / Page | vitest | ⬜ |
| T17c | FE: nút theo trạng thái | vitest + Chrome | ⬜ |
| T17d | Nghiên cứu + làm số liệu bài đăng | docs + pytest | ⏸ làm sau |

### T17a — Danh sách + thẻ
- Chia theo ngày (dùng lại `byDay` / `dayLabel` của `ScheduleTab`, chuyển vào `publishingShared` nếu cần dùng chung).
- Cột trái: giờ + "Hẹn giờ" / "Đăng ngay" (có `scheduled_at` hay không).
- Thẻ: avatar + tên Page, nhãn trạng thái, caption 2 dòng, ảnh bìa project bên phải (cùng cách lấy ảnh như `ScheduleTab`).
- Mobile: ảnh lên trên hoặc thu nhỏ, không cuộn ngang.
- Verify: vitest thứ tự ngày / giờ; Chrome desktop + mobile.

### T17b — Bộ lọc
- Trạng thái: Tất cả | Đã đăng | Đang đăng (`uploading` + `processing`) | Lỗi. Bài `cancelled`: chỉ hiện ở "Tất cả".
- Page: select. Lọc phía FE (API trả 50 bài gần nhất, giữ nguyên).
- Verify: vitest từng bộ lọc.

### T17c — Nút theo trạng thái
- **Đã đăng:** "Mở bài viết" (permalink) + ⋮: Sao chép link, Nhân bản.
- **Đang tải lên / xử lý:** giữ thanh tiến độ T13c.
- **Lỗi:** lý do (giữ `jobErrors` hiện có) + "Đã hoàn credit" +
  - **Thử lại**: tạo bài mới y hệt (báo giá mới) — không thêm API.
  - **Sửa & đăng lại**: sang tab Tạo bài, form điền sẵn (cơ chế T16e).
- **Nhân bản**: như "Sửa & đăng lại".
- Verify: vitest Thử lại gọi `createBillingQuote` + `createPublishJob` đúng dữ liệu; Sửa & đăng lại chuyển tab + điền sẵn.

### T17d — Số liệu (làm sau)
- Bước 1 (không code): đọc docs v27 Video / Page insights, thử Graph API Explorer với 1 video đã đăng; ghi kết quả vào file này.
- Bước 2: API riêng lấy số liệu cho bài đã đăng, có cache; FE hiện hàng số liệu.

## Xong khi
Tab khớp mockup v3 (trừ số liệu nếu T17d làm sau); vitest publishing + build pass; user duyệt.
