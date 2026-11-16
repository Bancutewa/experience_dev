# T18: Làm lại tab "Liên kết"

> Phụ thuộc: T17. Mockup: [`../dang-facebook-lien-ket-v4.png`](../dang-facebook-lien-ket-v4.png) (v3 bỏ: user chê xấu, 2026-11-16).
> Lý do: mentor chê giao diện liên kết cũ. Cửa sổ của Meta (Login for Business, chọn Page + quyền) **không sửa được**; chỉ làm phần trong app.
> Tham khảo Buffer (user gửi 2026-11-16): hộp thoại gọn (tiêu đề, 1 câu, hàng avatar, 1–2 nút) và hộp "Connect a New Channel" (lưới ô nền tảng).

## Đã chốt (user 2026-11-16)
- Gọn như Buffer: bỏ 3 bước, bỏ "Quyền sẽ xin", bỏ ô "Sẵn sàng đăng bài" riêng.
- Chưa liên kết: hộp thoại **chọn nền tảng** (lưới ô), hiện chỉ có ô Facebook (Fanpage). Thêm nền tảng sau = thêm ô.
- Hộp thoại **không tự mở**: bấm "+ Kết nối kênh" mới mở. "Liên kết lại" (đã liên kết) đi thẳng sang Facebook.
- Backend trả cả `page_url` và `published_count` (đếm FE từ 50 bài gần nhất sẽ thiếu).

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T18a | BE: `page_url` + `published_count` cho mỗi Page | pytest | ✅ chờ duyệt |
| T18b | FE: chưa liên kết = nền trống + hộp chọn nền tảng | vitest + Chrome | ✅ chờ duyệt (chưa xem Chrome) |
| T18c | FE: đã liên kết = 1 thẻ | vitest + Chrome | ✅ `8c4ba16a` |
| T18d | BE+FE: gỡ từng Page | pytest + vitest + Chrome | ✅ BE `01885d1f` · FE |

### T18a — BE
- `GET /api/integrations/facebook`: mỗi Page thêm
  - `page_url = https://www.facebook.com/{remote_id}`;
  - `published_count` = số `publish_jobs` của Page đó có `status = 'published'` (1 câu `COUNT ... GROUP BY`).
- Không trả token. Cập nhật `openapi.json` (chỉ phần đổi).
- Verify: pytest `page_url` đúng, đếm đúng theo Page, chỉ bài đã đăng, không lộ token.
- **Đã làm (2026-11-16):** `link.get_link` thêm 2 trường (1 câu `COUNT ... GROUP BY social_account_id`). Route trả `dict` không có schema nên `openapi.json` không đổi; ghi vào `docs/ops/facebook-publishing.md`. Test sửa 1 + thêm 1 (đếm theo Page, bỏ bài lỗi / hẹn / huỷ, bỏ bài user khác); pytest Facebook 218 pass. DB dev: OnlyYasuo 17 bài, OnlyZed 0.

### T18b — FE: Chưa liên kết
- Nền tab: "Chưa liên kết kênh nào." + nút "+ Kết nối kênh".
- Hộp thoại "Kết nối kênh mới" (nút ×, Esc đóng): lưới ô nền tảng; ô Facebook (logo, "Facebook", "Fanpage") → `onConnect`. Ghi chú: "Facebook sẽ mở cửa sổ để bạn chọn Page và cấp quyền."
- Màu Facebook: token trong `global.css`, không hardcode.
- Verify: vitest mở / đóng hộp, ô Facebook gọi `onConnect`; Chrome desktop + mobile.
- **Đã làm (2026-11-16):** `ConnectChannelDialog.tsx` (modal desktop / bottom sheet mobile, theo `VideoPicker`; ×, Esc, bấm nền để đóng; danh sách `PLATFORMS` chỉ có Facebook). Icon dùng `PlatformIcon` (SVG màu thương hiệu có sẵn) nên **không cần** token màu Facebook. `LinkTab` chưa liên kết: "Chưa liên kết kênh nào." + "Kết nối kênh". Bỏ key i18n `notConnected`, `connect`. Test: sửa 4 + thêm 1 (×/Esc đóng, không gọi Facebook); vitest publishing + App 112 pass, build pass. Chưa xem Chrome: tài khoản dev đang liên kết.

### T18c — FE: Đã liên kết
- 1 thẻ: logo + "Facebook", nhãn trạng thái, ⋮ → "Ngắt liên kết" (giữ hộp xác nhận cũ).
- Dòng phụ: "Đã liên kết với {tên} · {n} Fanpage".
- Danh sách Page: avatar có huy hiệu Facebook, tên, "{published_count} bài đã đăng", nhãn nếu Page không hoạt động, "Mở Page" (`page_url`, tab mới).
- Cuối thẻ: "Liên kết lại" (chữ) + "Tạo bài đăng" (giữ `onCreatePost`).
- Giữ cảnh báo "cần liên kết lại" khi Page mất quyền.
- Verify: vitest số bài, link Mở Page, ⋮ mở hộp xác nhận; Chrome desktop + mobile.
- **Đã làm (2026-11-16):** `LinkTab` đã liên kết viết lại thành 1 thẻ (rộng tối đa `max-w-2xl`): logo + "Facebook" + nhãn trạng thái + ⋮ (`RowMenu`) "Huỷ liên kết"; dòng "Đã liên kết với {tên} · {n} Fanpage"; mỗi Page: avatar có huy hiệu Facebook, tên, "{n} bài đã đăng", nhãn chỉ khi Page không hoạt động, "Mở Page". Cuối thẻ: "Liên kết lại" + "Tạo bài đăng". **Bỏ** banner "Đăng video tự động, đúng giờ" (3 bước + nút) và dòng ghi chú cuối; câu "bài đang hẹn bị huỷ + hoàn credit" chuyển vào hộp xác nhận huỷ liên kết. `FacebookPageDto` thêm `page_url`, `published_count`. Bỏ key i18n `introTitle`, `introText`, `introSteps`, `linkTitle`, `linkHint`, `disconnectNote`. Test: viết lại test đã liên kết + test huỷ qua ⋮; vitest publishing + App 112 pass, build pass. Chrome desktop + mobile (390px) đúng mockup v4.

### T18d — Gỡ từng Page (user 2026-11-16)
- Nghiên cứu (docs Meta + Buffer, 2026-11-16): Meta chỉ thu hồi **theo nick** (`DELETE /{user-id}/permissions`) hoặc **theo quyền** (`/permissions/{tên}`), không có thu hồi theo Page. Buffer "Disconnect Channel" chỉ xoá kênh (và dữ liệu kênh) trong Buffer. → Gỡ Page = 4KStudio ngừng dùng Page; liên kết lại mà Page còn được tick trên Facebook thì Page quay lại.
- BE: `DELETE /api/integrations/facebook/pages/{id}` → `link.remove_page`: huỷ bài hẹn của Page (hoàn credit), xoá Page (giải phóng K3), **giữ** bài đã đăng (khác Buffer: Buffer xoá luôn). Page user khác → 404 `page_not_found`.
- **Đã làm BE (2026-11-16):** 3 test (gỡ 1 Page giữ Page khác + kết nối + không gọi thu hồi + bài cũ gắn lại khi liên kết lại; Page user khác 404; bài hẹn bị huỷ + hoàn credit). pytest Facebook 221 pass. `openapi.json` + ops doc.
- **Đã làm FE (2026-11-16):** `removeFacebookPage` (`api/facebookIntegration.ts`); mỗi dòng Page có ⋮ ("Thao tác với {tên}") → "Gỡ Page"; `PublishingPage` hiện hộp xác nhận "Gỡ {tên} khỏi 4KStudio?" (bài hẹn bị huỷ + hoàn credit, bài đã đăng còn trong Lịch sử, liên kết lại có thể đưa Page về), xong → toast "Đã gỡ Page" + tải lại liên kết và danh sách bài. 1 test mới; vitest publishing + App 113 pass, typecheck + build pass. Chrome: ⋮ → Gỡ Page → hộp xác nhận đúng (bấm Hủy, không gỡ thật).
- Thêm (T18c, theo user): bỏ `max-w-2xl`, thẻ phủ hết khung.

## Xong khi
Tab khớp mockup v4; pytest link + vitest publishing + build pass; user duyệt. Sau T18 → T14 (kiểm thử + App Review).
