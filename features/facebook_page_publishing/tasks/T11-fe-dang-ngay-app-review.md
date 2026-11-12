# T11: FE đăng ngay + nộp App Review

> Phụ thuộc: T10. Quyết định: [T09](T09-chot-dang-bai.md).
> Trạng thái (2026-11-12): **phần FE xong** (code + test + đăng thật qua Chrome). Còn: quay video, nộp App Review (user: làm xong xuôi rồi mới quay).

## Checklist

- [x] Trên `/publishing`: chọn video đã render **hoặc** chọn file từ máy (dùng luồng upload có sẵn, U1), chọn **1 Page** (dropdown, P5), chọn **Reels / Video thường** (P2), caption → **Đăng ngay**
- [x] Lỗi 400 Reels sai chuẩn → hiện lý do
- [x] Danh sách bài đã đăng: trạng thái, link bài, lý do lỗi (P6)
- [x] Khi đăng được bài: chuyển `publishing` khỏi nhóm "Sắp tới" (quyết định T07)
- [x] vitest + Chrome đăng thật
- [ ] Quay video màn hình đủ luồng: đăng nhập 4KStudio → liên kết → chọn Page → đăng → bài hiện trên Page
- [ ] Nộp App Review xin Advanced Access 4 quyền ([01 §9](../01-cai-dat-meta-app.md#9-trước-khi-mở-cho-người-dùng-thật-live)). Cần O1, O3, Privacy Policy, Data Deletion URL (T06) xong trước

## Đã làm

**Form "Đăng video"** (`features/publishing/PublishPanel.tsx`, hiện dưới khối liên kết khi đã liên kết Facebook):
- **Project:** dropdown project của user + nút **"Tải video từ máy"** mở đúng modal "Thêm nguồn" có sẵn (`AddSourceModal`, thu `source_intake` như cũ). Upload xong tự chọn project mới.
- **Video:** các bản render Studio đã xong của project (mới nhất trước, mặc định bản mới nhất) + "Video gốc của project". Không có render → mặc định video gốc.
- **Fanpage:** chỉ Page đang `active`. Không có Page nào `active` → báo bấm "Liên kết lại".
- **Kiểu đăng:** Reels (kèm chuẩn 9:16, 3–90 giây, ≥ 540×960, 24–60 fps) / Video thường (thêm ô tiêu đề).
- **Đăng ngay:** xin báo giá `facebook_publish` → không đủ credit thì báo, không gọi API → `POST /api/publishing/jobs`. Giá mỗi lần đăng hiện cạnh nút (lấy từ báo giá).
- Lỗi: `reels_spec_invalid` hiện từng điểm sai; `video_not_found`, `page_forbidden`, `page_needs_reconnect`, `insufficient_credits` có câu riêng; còn lại hiện message của API.

**Danh sách "Bài đăng":** 50 bài mới nhất: Page, kiểu, caption, thời gian, badge trạng thái, link "Xem bài trên Facebook", lý do lỗi (câu theo `error_code` + câu gốc của Facebook) và "Credit đã được hoàn". Tự tải lại mỗi 5 giây khi còn bài `uploading` / `processing`.

**Điều hướng:**
- Sidebar: "Đăng bài & lên lịch" chuyển lên nhóm chính, sau "Studio". Nhóm "Sắp tới" còn 4 mục.
- Mobile: mục này nằm trong sheet "More" (trước đây ở "Sắp tới").
- Thẻ "Sắp tới" ở trang chủ marketing (`FUTURE_CAPABILITIES`) **giữ nguyên**: T11 không nói tới, chờ user quyết.

**File:** `features/publishing/PublishPanel.tsx` (+ test), `PublishingPage.tsx`, `api/facebookIntegration.ts`, `api/billing.ts` (loại báo giá `facebook_publish`), `components/navigation/appNavigation.tsx`, `mobileNav.ts` (+ test), i18n `publishing.post.*` (vi/en), mô tả trang bỏ chữ "đang phát triển".

## Kết quả

- `npx tsc -b --noEmit` pass. `PublishPanel.test.tsx` 9 test + `PublishingPage.test.tsx` + test điều hướng pass.
- Chạy cả bộ FE: 5 lỗi, đều là lỗi sẵn trên Windows (download thumbnail, MobileShell logout, 2 robots/sitemap CRLF, DownloadSingle VIP), không liên quan T11.
- Chrome (System Ops, 2026-11-12):
  - Project 27 (dài 6 phút) + Reels → hiện "Video chưa đạt chuẩn Reels: Thời lượng phải từ 3 đến 90 giây."
  - Project 29 (Reels 60 giây, video gốc) → toast "Đã bắt đầu đăng", danh sách tự chuyển "Đang tải lên" → "Facebook đang xử lý" → "Đã đăng" (~70 giây) với link https://www.facebook.com/reel/3432042016976295/

## Xong khi
Đăng thật được từ UI, đã nộp App Review.
