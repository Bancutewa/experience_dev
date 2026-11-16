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
| T17a | FE: danh sách theo ngày + thẻ bài | vitest + Chrome | ✅ |
| T17b | FE: bộ lọc trạng thái / Page | vitest | ✅ |
| T17c | FE: nút theo trạng thái | vitest + Chrome | ✅ |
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

## Đã làm (2026-11-16)
- `HistoryTab.tsx` viết lại: bỏ bảng, mọi cỡ màn hình dùng thẻ; chia theo ngày (mới nhất trước, theo `published_at` → `scheduled_at` → `created_at`); `byDay` / `dayLabel` chuyển vào `publishingShared` (thêm "Hôm qua"), `ScheduleTab` dùng chung.
- Cột giờ + "Hẹn giờ" / "Đăng ngay" (mobile: nằm trên thẻ). Thẻ: avatar Page (từ Page đã liên kết), tên, nhãn trạng thái, caption 2 dòng, ảnh bìa project bên phải.
- Lọc: Tất cả | Đã đăng | Đang đăng (`uploading` + `processing`) | Lỗi; bài huỷ / bài hẹn chỉ ở "Tất cả". Fanpage: select, **gộp theo tên Page** (user 2026-11-16: liên kết lại làm bài cũ mất `social_account_id`, cùng Page hiện 2 lần). Thêm "Múi giờ: GMT+7".
- Nút: Đã đăng → "Mở bài viết" + ⋮ (Sao chép link, Nhân bản). Lỗi → lý do (giữ `jobErrors`, đã có câu "Credit đã được hoàn" nên không thêm dòng riêng) + Thử lại (báo giá mới + tạo job, đăng ngay) + Sửa & đăng lại. Huỷ / hẹn giờ → ⋮ Nhân bản. Thiếu project hoặc Page (đã xoá / gỡ liên kết) → ẩn Thử lại / Sửa / Nhân bản.
- Sửa & đăng lại / Nhân bản: `PublishingPage` giữ `copyRequest` → chuyển tab Tạo bài, `ScheduleTab` điền sẵn form (cơ chế T16e). Thử lại xong → tải lại danh sách + toast như Đăng ngay.
- i18n: bỏ `columns`, `filters.allStatuses`; "Xem bài trên Facebook" → "Mở bài viết".
- Test: 6 test HistoryTab mới / viết lại + 1 test ScheduleTab nhận `copyRequest`; vitest publishing 69 pass, build pass. Chrome desktop: danh sách, lọc Lỗi, ⋮ → Nhân bản sang form đúng; Chrome mobile (khung 390px): lọc 1 dòng, giờ trên thẻ. Chưa bấm Thử lại thật (sẽ đăng thật); 2 bài lỗi trong DB dev là bài cũ không còn Page/project nên không có nút.

## Sửa thêm: bài cũ mất Page sau khi liên kết lại (user 2026-11-16)
- Nguyên nhân: huỷ liên kết xoá `social_accounts` (bài đăng `SET NULL`), liên kết lại tạo Page mã mới; bài không lưu mã Page Facebook nên không nối lại được.
- Sửa (backend): migration `202611160200` thêm `publish_jobs.page_remote_id`; tạo / sửa bài ghi `remote_id`; `link.save_link` gắn lại bài của **cùng user** có `page_remote_id` trùng và đang mất Page. Bài cũ trong DB dev (đã mất mã) được nối theo tên Page với Page hiện tại của cùng user, chỉ khi đúng 1 Page trùng tên (user chọn (a)).
- Test: liên kết lại → bài cũ có lại Page; user khác liên kết Page đó → không nhận bài; tạo bài lưu `page_remote_id`. pytest Facebook 217 pass. DB dev: 21/21 bài gắn lại OnlyYasuo.
- Bộ lọc Fanpage vẫn gộp theo tên (không cần đổi).

## Xong khi
Tab khớp mockup v3 (trừ số liệu nếu T17d làm sau); vitest publishing + build pass; user duyệt.
