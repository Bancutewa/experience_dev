# T13: Làm lại giao diện `/publishing`

> Phụ thuộc: T12 (đủ chức năng cốt lõi: đăng ngay + hẹn giờ). Thứ tự user chốt 2026-11-12: làm chức năng cốt lõi → làm lại giao diện → test xong mới quay video, nộp App Review (T14).
>
> Phần "Brief cho người thiết kế" bên dưới viết để đưa cho AI / người chuyên thiết kế. Nó mô tả **đúng code đang chạy** (commit `dc18f54f`, 2026-11-13). Giao diện mới phải giữ nguyên API và hành vi, chỉ đổi cách trình bày.

## Checklist

- [x] User chốt hướng giao diện (2026-11-13: v2, xem "Quyết định")
- [x] Làm lại theo hướng đã chốt, giữ nguyên API của T10–T12
- [x] vitest + kiểm tra Chrome (desktop + mobile)
- [x] User duyệt giao diện (2026-11-13: "oke đã ổn")

## Xong khi
Giao diện mới được user duyệt, test pass.

## Quyết định (user chốt 2026-11-13)

Mock: `../T13-tab-dang-bai-len-lich-v2.png`, `../T13-tabs-quan-ly-va-lich-su-v2.png` (v2 được chọn). v1 (`../T13-giao-dien-desktop-mobile-v1.png`) không dùng. `../T13-studio-dang-facebook-v2.png` thuộc task T13b.

- **Bố cục:** trang `/publishing` có 3 tab: **Quản lý liên kết** · **Đăng bài & lên lịch** · **Lịch sử đăng bài**. Mobile giữ cùng 3 tab.
- **V1 – Đăng ngay xong:** (a) tự chuyển sang tab Lịch sử để thấy "Đang tải lên / Facebook đang xử lý".
- **V2 – Cột "Bài đăng" ở Lịch sử:** (a) caption cắt ngắn (~30–40 ký tự) + nhãn loại bài (Reels / Video thường).
- **V3 – Sửa bài hẹn:** (a) mở modal (desktop) / bottom sheet (mobile); sửa xong đóng lại, thấy ngay danh sách bài hẹn.
- **V4 – Lối vào từ Studio:** (a) tách thành task riêng **T13b**, làm sau T13.
- Giữ nguyên API T10–T12, không sửa backend.
- Khung app (sidebar, thanh credit, bottom nav) giữ như hiện tại; sidebar/header trong mock chỉ là hình minh hoạ.

## Kế hoạch code (user duyệt 2026-11-13: "bắt đầu code")

1. **Tách file** trong `frontend/src/features/publishing/`:
   - `PublishingPage.tsx`: tiêu đề + 3 tab (`HorizontalTabs`), tab lưu ở `?tab=link|post|history`; tải liên kết, danh sách bài, danh sách project 1 lần ở đây; polling 5 s như cũ.
   - `LinkTab.tsx`: khối liên kết + danh sách Page (chuyển từ `PublishingPage` hiện tại) + thẻ giới thiệu "Đăng video tự động, đúng giờ" + dòng "Huỷ liên kết sẽ huỷ các bài đang hẹn…".
   - `PostForm.tsx`: form 3 bước (Chọn video · Nội dung · Thời điểm), dùng chung cho tạo bài và sửa bài. Video chọn bằng thẻ có ảnh bìa + thời lượng project (`cover_url`, `duration_seconds`), bản render chọn bằng select. Ngày và giờ tách 2 ô, ghi múi giờ máy.
   - `ScheduleTab.tsx`: desktop = form tạo bài bên trái + "Bài đang hẹn" bên phải; mobile = nút "+ Tạo bài đăng" mở form toàn màn hình (`FullScreenSheet`, nút đăng dính dưới) + danh sách bài hẹn. Bài hẹn xếp theo ngày, có ảnh bìa project, Sửa (modal / bottom sheet) và Huỷ bài (`ConfirmDialog`).
   - `HistoryTab.tsx`: lọc theo Fanpage và trạng thái (lọc trên trình duyệt trong 50 bài); desktop dạng bảng, mobile dạng thẻ; dòng lỗi có lý do + nút "Liên kết lại" khi lỗi token/quyền.
2. **Hành vi:** Đăng ngay xong → chuyển tab Lịch sử (V1). Hẹn giờ xong → ở lại tab 2, bài mới hiện trong "Bài đang hẹn".
3. **i18n** vi/en cho chữ mới; bỏ key không còn dùng.
4. **Test:** viết lại `PublishingPage.test.tsx`, `PublishPanel.test.tsx` theo file mới (giữ đủ ca T11/T12: tạo, hẹn giờ, lỗi Reels, sửa, huỷ, polling, page_unlinked) + ca mới (đổi tab, chuyển tab sau khi đăng, lọc lịch sử). `tsc` + vitest.
5. **Kiểm tra Chrome:** desktop + mobile (390 px), đăng thật 1 bài Reels lên OnlyYasuo.

## Đã làm (2026-11-13)

- `frontend/src/features/publishing/`: `PublishPanel.tsx` (+ test) bỏ, thay bằng:
  - `PublishingPage.tsx`: 3 tab (`?tab=link|post|history`), mặc định `post` khi đã liên kết, `link` khi chưa; về từ Facebook → tab `link`. Tải liên kết, bài, project 1 lần; polling 5 s như cũ. Mobile dùng nhãn tab ngắn (Liên kết / Đăng & hẹn giờ / Lịch sử) để 3 tab vừa 390 px.
  - `LinkTab.tsx`, `PostForm.tsx` (dùng chung tạo + sửa), `ScheduleTab.tsx`, `HistoryTab.tsx`, `publishingShared.ts`.
  - Chọn video bằng thẻ có ảnh bìa + thời lượng; ngày và giờ tách 2 ô + "Giờ trên thiết bị · GMT+7"; xem trước bố cục dùng ảnh bìa project.
  - Sửa bài hẹn: `BottomSheet` (giữa màn hình trên desktop, từ dưới lên trên mobile). Mobile tạo bài: `FullScreenSheet`, nút đăng dính đáy.
  - Lịch sử: bảng (desktop) / thẻ (mobile), lọc Fanpage + trạng thái trên trình duyệt, dòng lỗi có nút "Liên kết lại" khi lỗi token / quyền / Page cần liên kết lại.
- i18n vi/en: thêm `publishing.tabs.*` và chữ mới; bỏ key không dùng (`post.project`, `scheduleAt`, `editing`, `cancelEdit`, `jobsTitle`). Tiêu đề trang đổi thành "Đăng bài & lên lịch".
- Không đổi backend.

### Vòng 2: thư viện chọn video + 3 lỗi (user yêu cầu 2026-11-13)

Mock: `../T13-chon-video-thu-vien-desktop-mobile-v3.png`.

- **Thư viện chọn video** (`VideoPicker.tsx`): form chỉ hiện 1 thẻ video đang chọn (ảnh bìa lớn, tên 2 dòng, tích xanh, "Đổi video") hoặc ô "Chọn video từ dự án"; dưới thẻ là select "Phiên bản video". Bấm mở modal (desktop, lưới 3 cột, thời lượng đè góc ảnh) / sheet từ đáy (mobile, dạng hàng + nút chọn tròn); có tìm theo tên project, nút "Tải video từ máy", chân "Đã chọn 1 video" + Huỷ + "Dùng video này".
- **Không làm bộ lọc "Đã có bản render / Tất cả":** `/api/projects` không có thông tin render; lọc được thì phải gọi `listStudioOperations` cho từng project (tới 100 request) hoặc đổi backend. Cần user quyết nếu muốn.
- **Lỗi gửi nhầm render cũ khi đổi project:** đổi project → `video = null`, select hiện "Đang tải…", nút Đăng khoá đến khi tải xong render của project mới.
- **Mất bài đang soạn khi chuyển tab:** 3 tabpanel luôn mounted, ẩn bằng `hidden`.
- **Lỗi mạng hiện như danh sách trống:** `jobsFailed` / `projectsFailed` + `LoadError.tsx` (thông báo + "Thử lại"), không gán `[]`.

## Kết quả

- vitest `features/publishing`: 2 file, 39 test pass (`PublishingPage.test.tsx` 21, `PublishTabs.test.tsx` 18). `tsc -b` pass. Toàn bộ FE: chỉ còn 5 lỗi có từ trước (download thumbnail, MobileShell logout, robots/sitemap ×2, DownloadSingle VIP).
- Chrome desktop: đăng ngay Reels project 29 ("T13 test giao diện mới") → tự sang tab Lịch sử, `Đang tải lên` → `Đã đăng`. Hẹn 1 bài 15/11 → hiện trong "Bài đang hẹn" → Sửa caption trong modal → Huỷ bài → Lịch sử hiện `Đã huỷ`.
- Chrome mobile 390 px (iframe): 3 tab, form toàn màn hình, lịch sử dạng thẻ, tab liên kết đều hiển thị đúng.
- Vòng 2: 45 test pass (thêm: tìm trong thư viện, khoá nút khi đang tải render, lỗi tải project / bài, nháp còn sau khi đổi tab), `tsc -b` pass, FE vẫn chỉ 5 lỗi cũ. Chrome desktop: thư viện, chọn video, thẻ video, nháp còn sau khi đổi tab đều đúng. Mobile vòng 2 chưa xem bằng Chrome (extension khác chặn công cụ).
- Sửa khi test: thanh nút dính đáy trong sheet để lộ nội dung bên dưới → chỉnh lại; id ô nhập trùng khi form tạo và form sửa cùng mở → dùng `useId`.

---

# Brief cho người thiết kế

## 1. Chức năng này là gì

4KStudio là web app (SaaS, tiếng Việt + tiếng Anh) để creator tải video, dịch, phụ đề, lồng tiếng, render lại trong "Studio". Trang **`/publishing` ("Đăng bài & lên lịch")** cho người dùng:

1. **Liên kết Facebook** (đăng nhập Facebook, chọn các Fanpage cho phép 4KStudio đăng).
2. **Đăng video lên Fanpage** dưới dạng **Reels** hoặc **video thường**, từ video đã có trong 4KStudio (bản render Studio, hoặc file tải từ máy lên).
3. **Đăng ngay** hoặc **hẹn giờ** (5 phút – 30 ngày tới), **sửa / huỷ** bài đã hẹn.
4. **Xem danh sách bài**: trạng thái, link bài trên Facebook, lý do lỗi.

Toàn bộ việc gửi video lên Facebook chạy trên server. Người dùng bấm đăng xong là có thể đóng tab; danh sách bài tự cập nhật khi quay lại.

Người dùng: creator làm nội dung "reup" / dịch video, thường có 1 – vài Fanpage. Dùng cả desktop và điện thoại.

## 2. Luồng người dùng

### 2.1 Liên kết Facebook
```
Chưa liên kết ──[Liên kết Facebook]──▶ trang Facebook (chọn Page, cấp quyền) ──▶ quay lại /publishing
                                                                                    ├─ thành công: toast "Đã liên kết", hiện danh sách Page
                                                                                    ├─ lỗi: banner lỗi (huỷ, thiếu quyền, Page đã thuộc người khác…)
                                                                                    └─ có Page bị bỏ qua vì user khác đã liên kết: banner cảnh báo "n Page…"
Đã liên kết ── [Liên kết lại] (thêm/bớt Page, sửa quyền) · [Huỷ liên kết] (hỏi xác nhận)
```
- Mỗi Page có ảnh đại diện, tên, trạng thái: **Hoạt động** / **Cần liên kết lại** / **Đã thu hồi**.
- Có Page "Cần liên kết lại" → hiện dòng nhắc và nút "Liên kết lại" thành nút chính.
- Huỷ liên kết: mọi bài **đang hẹn giờ** trên các Page đó bị huỷ tự động và hoàn credit.

### 2.2 Tạo bài (đăng ngay hoặc hẹn giờ)
Các trường, theo thứ tự hiện tại:

| Trường | Kiểu hiện tại | Ghi chú |
|---|---|---|
| Project | select + nút **"Tải video từ máy"** | Nút mở modal upload có sẵn của app (`AddSourceModal`), upload xong tự chọn project mới. |
| Video | select (chỉ hiện khi đã chọn project) | "Bản render mới nhất", "Bản render cũ hơn (n)", "Video gốc của project". Mặc định: bản render mới nhất, không có thì video gốc. |
| Fanpage | select | Chỉ các Page **Hoạt động**. |
| Kiểu đăng | radio **Reels** / **Video thường** | Reels kèm mô tả chuẩn: dọc 9:16, 3–90 giây, tối thiểu 540×960, 24–60 fps. |
| Tiêu đề | input, chỉ khi Video thường | Tối đa 255 ký tự, không bắt buộc. |
| Nội dung bài đăng | textarea | Tối đa 5000 ký tự. |
| Thời điểm đăng | radio **Đăng ngay** / **Hẹn giờ** | Hẹn giờ: ô `datetime-local` theo giờ máy, mặc định +10 phút, min +5 phút, max +30 ngày. Có dòng gợi ý giới hạn + "credit giữ ngay khi hẹn". |
| Nút | **Đăng ngay** / **Hẹn giờ đăng** / **Lưu thay đổi** (khi sửa) | Cạnh nút: "Mỗi lần đăng: n credit". |

Sau khi bấm:
- Thành công → toast ("Đã bắt đầu đăng…" / "Đã hẹn giờ đăng…"), form xoá trắng, bài mới lên đầu danh sách.
- Lỗi → khung lỗi đỏ trên nút. Lỗi Reels sai chuẩn liệt kê từng vấn đề (tỉ lệ khung hình, độ phân giải, thời lượng, fps).

### 2.3 Sửa / huỷ bài hẹn giờ
- Bài **Đã hẹn giờ** trong danh sách có 2 nút: **Sửa**, **Huỷ bài**.
- **Sửa**: đổ dữ liệu bài vào chính form ở trên, cuộn lên form, hiện banner vàng "Đang sửa bài hẹn lúc …" + nút "Thôi sửa". Radio "Đăng ngay" bị khoá. Sửa được mọi trường.
- **Huỷ bài**: hộp xác nhận ("Bài hẹn lúc … sẽ không được đăng. Credit đã giữ sẽ được hoàn lại.").

### 2.4 Danh sách bài
Mỗi dòng: `Tên Page · Reels/Video thường` + huy hiệu trạng thái, nội dung (1 dòng, cắt bớt), thời gian, link "Xem bài trên Facebook" (khi đã đăng), lý do lỗi (khi lỗi/huỷ do mất Page). 50 bài mới nhất, không phân trang, không lọc.

Danh sách tự làm mới mỗi 5 giây khi có bài đang tải lên / đang xử lý / sắp tới giờ (≤ 60 giây).

## 3. Trạng thái của một bài

```
Đăng ngay:  uploading ─▶ processing ─▶ published
                   └──────────┴──────▶ failed
Hẹn giờ:    scheduled ─(tới giờ)─▶ uploading ─▶ …
                └─(người dùng huỷ / Page bị gỡ)─▶ cancelled
```

| status | Nhãn VI | Badge hiện tại | Ý nghĩa cho người dùng |
|---|---|---|---|
| `scheduled` | Đã hẹn giờ | wait (vàng) | Chờ tới giờ. Sửa / huỷ được. |
| `uploading` | Đang tải lên | wait | Server đang gửi video sang Facebook. |
| `processing` | Facebook đang xử lý | wait | Facebook đang xử lý (thường < 1–2 phút, tối đa 30 phút). |
| `published` | Đã đăng | ok (xanh) | Có link bài. |
| `failed` | Lỗi | err (đỏ) | Có lý do; credit đã hoàn; có email báo. |
| `cancelled` | Đã huỷ | (xám) | Người dùng huỷ, hoặc Page bị gỡ (có lý do). Credit đã hoàn. |

Lý do lỗi (`error_code` → câu hiển thị) ở `publishing.post.jobErrors.*` trong i18n: token/quyền Facebook hỏng (cần liên kết lại), bị giới hạn, mất mạng, Facebook từ chối (bản quyền…), quá 30 phút, Page cần liên kết lại, Page đã gỡ, video đã bị xoá, server khởi động lại giữa chừng, lỗi hệ thống.

## 4. Các trạng thái màn hình cần thiết kế

1. Đang tải (kiểm tra liên kết).
2. Lỗi tải trang (có nút Thử lại).
3. Chưa liên kết Facebook (CTA "Liên kết Facebook").
4. Đã liên kết nhưng 0 Page / không Page nào Hoạt động.
5. Có Page cần liên kết lại.
6. Form tạo bài: chưa chọn project · đã chọn · Reels · Video thường · Hẹn giờ · đang gửi · lỗi (có / không có danh sách vấn đề Reels).
7. Form ở chế độ sửa bài hẹn.
8. Danh sách bài: đang tải · trống · có đủ 6 trạng thái.
9. Hộp xác nhận: huỷ liên kết, huỷ bài hẹn.
10. Modal upload video từ máy (component có sẵn, không thiết kế lại).
11. Mobile (≤ 640px): app có bottom nav + sheet "Thêm"; trang này đang là 1 cột, `max-w-3xl`.

## 5. Dữ liệu sẵn có (không cần đổi backend)

- **Page** (`FacebookPageDto`): `id`, `name`, `avatar_url`, `status`.
- **Project** (`ProjectListItemDto`): `id`, `title`, `duration_seconds`, `cover_url` (ảnh bìa, có thể null), `source_platform`, `status`… → đủ để làm danh sách project có ảnh bìa + thời lượng thay cho select.
- **Bản render** (`StudioOperationDto`): `id`, trạng thái; **không có** ảnh thumbnail, thời lượng hay ngày render riêng.
- **Bài** (`PublishJobDto`): `id`, `page_name`, `social_account_id`, `project_id`, `render_operation_id`, `post_type`, `title`, `caption`, `status`, `permalink`, `error_code`, `error_message`, `scheduled_at`, `created_at`, `published_at`.
  - **Không có**: ảnh thumbnail của bài, % upload, lượt xem / tương tác. Muốn hiện thì phải thêm backend → ghi riêng, không làm trong T13 nếu chưa chốt.
- Giá 1 lần đăng: từ báo giá `facebook_publish` (hiện 0 credit).

## 6. API (giữ nguyên)

| Việc | Route |
|---|---|
| Xem liên kết + Page | `GET /api/integrations/facebook` |
| Bắt đầu liên kết | `POST /api/integrations/facebook/connect` → `authorize_url` |
| Huỷ liên kết | `DELETE /api/integrations/facebook` |
| Báo giá | `POST /api/billing/quote` `{operation_type: "facebook_publish"}` |
| Tạo bài | `POST /api/publishing/jobs` (`scheduled_at` tuỳ chọn, ISO UTC) |
| Sửa bài hẹn | `PATCH /api/publishing/jobs/{id}` |
| Huỷ bài hẹn | `POST /api/publishing/jobs/{id}/cancel` |
| Danh sách bài | `GET /api/publishing/jobs` |
| Project / bản render | `GET /api/projects`, `listStudioOperations(projectId)` |

Chi tiết: `tool-reup-video/docs/api/openapi.json`; luồng server: `luong-dang-bai-facebook.html` (cùng thư mục feature).

## 7. File code giao diện

| File | Vai trò |
|---|---|
| `frontend/src/features/publishing/PublishingPage.tsx` (240 dòng) | Trang: tiêu đề, banner lỗi/cảnh báo từ callback Facebook, khối liên kết + danh sách Page, render `PublishPanel` với các Page Hoạt động. |
| `frontend/src/features/publishing/PublishPanel.tsx` (587 dòng) | Form tạo/sửa bài + danh sách bài + hộp huỷ + modal upload. Toàn bộ state ở đây. |
| `frontend/src/features/publishing/*.test.tsx` | Test vitest (tìm phần tử theo label/role và chữ i18n — đổi bố cục nhớ giữ label rõ ràng). |
| `frontend/src/api/facebookIntegration.ts` | Hàm gọi API + type DTO. |
| `frontend/src/i18n/locales/vi.json`, `en.json` | Chữ: `publishing.facebook.*` (liên kết) và `publishing.post.*` (đăng bài). |
| `frontend/src/App.tsx` (route `publishing`) | Route lazy. |
| `frontend/src/components/navigation/` (`appNavigation.tsx`, `AppSidebarNav.tsx`, `MobileMoreSheet.tsx`, `mobileNav.ts`) | Mục "Đăng bài & lên lịch" trên sidebar và sheet "Thêm" mobile. |
| `frontend/src/components/ui/` | Component có sẵn nên dùng: `ConfirmDialog`, `Toast`, `AppSelect`, `BottomSheet`, `FullScreenSheet`, `HorizontalTabs`, `ActionMenu`, `MobilePage`, `MobilePageHeader`, `StickyPrimaryAction`. |
| `frontend/src/components/projects/AddSourceModal.tsx` | Modal upload video từ máy (dùng lại, không sửa). |
| `frontend/src/styles/global.css` | Design token và class chung. |

## 8. Ràng buộc thiết kế của dự án

- React + Vite + TypeScript + Tailwind. Font Inter.
- **Không hardcode màu**: chỉ dùng token `--color-*` (`primary`, `accent`, `bg`, `bg-secondary`, `surface`, `surface-hover`, `surface-soft`, `border`, `border-subtle`, `text`, `text-muted`, `text-secondary`, `success`, `warning`, `danger`, `info`, `input-bg`, `focus-ring`…) hoặc class Tailwind theo theme. Có chế độ sáng / tối.
- Dùng class sẵn có: `.panel`, `.panel-body`, `.btn`, `.btn-primary`, `.btn-ghost`, `.btn-sm`, `.btn-danger`, `.btn-soft`, `.badge ok|wait|err`, `.form-error`, `.form-warning`.
- Không `style={{}}` cho layout/spacing.
- Mọi chữ qua i18n (vi + en).
- Phong cách app hiện tại: nền sáng, panel trắng bo góc, màu chính xanh đậm, accent xanh chanh (xem ảnh chụp khi brief).

## 9. Điểm yếu của giao diện hiện tại (gợi ý cho người thiết kế)

- Mọi thứ xếp dọc trong 1 cột hẹp: khối liên kết → form dài → danh sách. Danh sách bài phải cuộn xuống dưới form mới thấy.
- Chọn project / video bằng select chữ, không thấy ảnh bìa hay thời lượng, khó biết đúng video.
- Không xem trước bài sẽ trông thế nào (Reels dọc vs video ngang, caption).
- Chưa biết trước video có hợp chuẩn Reels không, phải bấm đăng mới báo lỗi.
- Không có lịch / dòng thời gian cho bài hẹn giờ; danh sách trộn lẫn bài hẹn, bài đã đăng, bài lỗi.
- Sửa bài hẹn dùng lại form phía trên → phải cuộn lên, dễ lạc.
- Không lọc theo Page / trạng thái.

## 10. Câu hỏi cần người thiết kế đề xuất, user chốt

1. Bố cục desktop: 2 cột (form trái, danh sách/lịch phải)? Hay tab "Tạo bài / Đã hẹn / Đã đăng"?
2. Chọn video: lưới thẻ project có ảnh bìa + thời lượng, chọn bản render trong thẻ?
3. Có khung xem trước (Reels dọc / video ngang + caption) không?
4. Bài hẹn giờ: danh sách theo ngày, hay dạng lịch tuần/tháng?
5. Sửa bài hẹn: sheet / modal riêng thay vì dùng lại form trên trang?
6. Mobile: form thành full-screen sheet với nút đăng dính dưới (`StickyPrimaryAction`)?
7. Khối liên kết Facebook: thu gọn thành 1 dòng khi đã liên kết?
8. Cái nào cần thêm dữ liệu từ backend (thumbnail render, kiểm tra Reels trước khi bấm…) → làm trong T13 hay để sau?
