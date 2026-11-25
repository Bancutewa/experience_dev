# Nghiệm thu: Instagram liên kết + đăng bài (chưa làm Deauthorize / Data deletion)

> Ngày: 2026-11-25 · Repo `tool-reup-video`, branch `feat/instagram-page-publishing`
> PR: https://github.com/zenith-nova-ltd/4kstudio/pull/316 → `social-manager`
> Doc vận hành: `tool-reup-video/docs/ops/instagram-publishing.md`

## Commit

| Commit | Nội dung |
|---|---|
| `89cb1034` | Refactor `services/facebook` → `services/publishing/` (registry theo nền tảng) |
| `1b8c708e` | Liên kết Instagram (Unified Login) + UI |
| `75e05b54` | Màn "Trước khi liên kết Instagram" còn 2 bước |
| `8ee6f3dc` | Đăng ảnh, carousel, Reel lên Instagram |
| `097ea157` | Form chặn video project > 300 MB trước khi đăng (`size_bytes` từ quote upload) |
| `b2593e90` | Gộp migration Instagram vào `202611110000_social_manager.py` |
| `284eefa1` | Doc ops: chỗ khai Deauthorize URL, tunnel local, kết quả test Deauthorize |

## Đã xong

### Liên kết
- [x] Instagram API → **API setup with Unified login**, cùng Meta App `4kstudio-demo` (`INSTAGRAM_CONFIG_ID`, `INSTAGRAM_REDIRECT_URI`), code + PKCE, `prompt=login`.
- [x] Token = system-user token của business portfolio, không hết hạn (không cần refresh).
- [x] K1–K3 giống Facebook: 1 kết nối = 1 portfolio; lưu mọi nick được chia sẻ; 1 nick chỉ thuộc 1 user 4KStudio.
- [x] Huỷ liên kết / gỡ nick: huỷ bài hẹn + hoàn credit, giữ lịch sử; liên kết lại gắn lại bài cũ.
- [x] Mã lỗi trên `/publishing`: `cancelled`, `invalid_state`, `missing_permission`, `no_accounts`, `accounts_taken`, `failed`.
- [x] **Test thật** 2026-11-23 qua ngrok HTTPS.

### Đăng bài
- [x] 1 ảnh, carousel 2–10 ảnh, 1 video → Reel (`share_to_feed=true`). Không đăng được bài chỉ chữ.
- [x] Đăng ngay, hẹn giờ, sửa, đăng ngay bài hẹn, huỷ, thử lại, chạy tiếp khi restart, huỷ khi gỡ liên kết.
- [x] Meta tự tải file từ link ký R2 → poll container (ngay, rồi 15 s, tối đa 20 phút) → `media_publish` → `permalink`. Không đăng trùng sau restart / mất phản hồi.
- [x] Lỗi token (190) → cả portfolio `needs_reconnect`.
- [x] **Test thật** 2026-11-25: ảnh, carousel 3 ảnh, Reel 5 s; bài `#140` đăng thành công.

### Giới hạn (FE + BE 422)
| Dạng | Giới hạn |
|---|---|
| Ảnh | JPEG (form tự đổi PNG/WebP), ≤ 8 MiB, tỉ lệ 4:5 → 1.91:1 |
| Carousel | 2–10 ảnh |
| Video → Reel | MP4/MOV, ≤ 300 MB, 3 giây – 15 phút |
| Caption | ≤ 2200 ký tự, ≤ 30 hashtag, ≤ 20 mention |

- [x] Video từ máy: form chặn ngay khi chọn file; BE kiểm lại khi tạo bài.
- [x] Video từ project: form chặn ngay khi chọn (quote upload trả `size_bytes`); BE kiểm trước khi copy và tính phí.

### Billing
- [x] Giá riêng `instagram.publish` (seed 0, admin đặt); file dùng chung `facebook.upload`; 1 bài chọn cả FB lẫn IG thì file upload + tính phí 1 lần.

### Test tự động
- [x] BE: `test_instagram_link_api.py`, `test_instagram_graph.py`, `test_instagram_publish.py`, `test_facebook_publish.py`, `test_billing_pricing.py`, `test_alembic_migrations.py`, `test_download_identity_model.py`.
- [x] FE: `vitest src/features/publishing` 165/165, `tsc -b`, `oxlint`.

## Chưa làm

### Deauthorize / Data deletion (lý do tên file)
- Meta App dùng chung → 2 callback về URL của Facebook (`/api/integrations/facebook/deauthorize`, `/data-deletion`, khai ở **Facebook Login for Business → Settings**); code chỉ xử lý dòng `platform=facebook`.
- **Test thật 2026-11-25:** gỡ app ở Business Settings → Integrations → Connected apps → token portfolio chết ngay (Graph 190 / 458 "The user has not authorized application"), nhưng Meta **không gọi** Deauthorize callback (ngrok 0 request). 4KStudio biết khi đăng bài nhận lỗi token → cả portfolio `needs_reconnect`.
- Chưa thử: gỡ app ở cài đặt cá nhân Facebook / Instagram; gửi Data Deletion Request.

### Khác
- [ ] App Review: Advanced Access `instagram_basic`, `instagram_content_publish` (trước khi người ngoài app dùng).
- [ ] Smoke tay đầy đủ (checklist cuối doc ops).
- [ ] Giao diện "Customize for each network" kiểu Buffer (tạm dừng).
- [ ] Story, carousel trộn video, first comment, collaborators (để sau).

## Lưu ý khi merge
- Migration gộp vào `202611110000_social_manager.py` (revision giữ `202611110000`). DB đã chạy `202611110000` từ trước PR này **không** có `publish_jobs.platform` / `instagram.publish` → thêm tay hoặc tạo lại. DB ở `202611250000` cũ → `alembic stamp --purge 202611110000`.
