# T10: BE: `publish_jobs` + đăng ngay

> Plan: [03 Vấn đề 3](../03-tu-dong-dang-bai.md#vấn-đề-3-tải-video-lên-facebook). Quyết định: [T09](T09-chot-dang-bai.md). Phụ thuộc: T08, T09.
> Chỉ **đăng ngay**. Hẹn giờ ở T12, FE ở T11.
> Trạng thái (2026-11-12): **xong**: code + test (mock Graph) + đăng thật Reels và video thường. Chưa commit.

## 1. Đọc từ code (cái gì dùng lại)

| Cần | Có sẵn | File |
|---|---|---|
| Video đã render | `StudioOperation` `node="render"`, `status="done"`, `artifact_path="s3:asset:{id}"` | `models/studio.py`, `api/projects_studio.py` |
| File từ máy (U1) | `Asset` loại `source` của Studio project | `SqlAssetRepository.find_source` |
| Lấy file ra đĩa tạm | `materialized_media(...)` (tự xoá khi xong) | `application/media_access.py` |
| Kiểm tra video | `probe_media(path_or_presigned_url)` (ffprobe) | `pipeline/source.py` |
| Billing key | quote → `reserve_from_quote` → `settle` / `release`. Mẫu gần nhất: ROI preview (1 lần = 1 `request`) | `application/roi_preview_billing.py`, `api/billing.py` |
| Thêm giá | migration seed vào `usage_pricing`, admin sửa ở Admin › Billing › Pricing | `migrations/versions/202610220100_seed_storyboard_pricing.py` |
| Thread nền + khởi động lại | `start_batch_background`, `recover_orphaned_batches`, `recover_orphaned_roi_preview_charges` (gọi trong `lifespan`) | `services/download/batch.py`, `main.py` |
| Token | `decrypt_token`, `mark_needs_reconnect` | `services/social_token_crypto.py`, `services/facebook/link.py` |
| Graph client | `_request`, `_with_token` (`appsecret_proof`), `_error_kind` | `services/facebook/graph.py` |
| Email | `send_mail` + template trong `services/email/templates.py`; locale lấy từ request (như `auth.py`) | `services/email/` |

## 2. Dữ liệu

**Billing key** (migration seed, theo mẫu storyboard): `pricing_key="facebook.publish"`, `operation_type="facebook_publish"`, `unit="request"`, `unit_size=1`. Giá ban đầu: **Q1**.

**Bảng `publish_jobs`** (migration mới, sau `202611110000`):

| Cột | Ghi chú |
|---|---|
| `id` | |
| `user_id` | FK users, CASCADE |
| `social_account_id` | FK social_accounts, **SET NULL** (huỷ liên kết vẫn giữ lịch sử) |
| `page_name` | chụp lại tên Page lúc đăng, để lịch sử vẫn đọc được khi đã huỷ liên kết |
| `project_id`, `asset_id` | FK SET NULL. Video đem đăng |
| `post_type` | `reel` / `video` (P2) |
| `title`, `caption` | |
| `locale` | `vi` / `en`, dùng cho email lỗi |
| `status` | `uploading` → `processing` → `published` / `failed` |
| `remote_video_id`, `remote_permalink` | từ Facebook |
| `error_code`, `error_message` | lý do lỗi (P6) |
| `created_at`, `updated_at`, `published_at` | |

`scheduled_at` để T12 thêm.

## 3. API

**Quote:** `POST /api/billing/quote` thêm `operation_type="facebook_publish"` → `(facebook_publish, facebook.publish, 1, {})`. Thêm như ROI preview trong `api/billing.py`.

**`POST /api/publishing/jobs`** (JWT):
```
{ project_id, render_operation_id?, social_account_id, post_type, title?, caption, quote_id, locale }
```
- `render_operation_id` có → video render đó; không có → file nguồn của project (U1).

Kiểm tra theo thứ tự (lỗi ở bước nào cũng không giữ credit):
1. Project của user, operation render `done` thuộc project → không thì 404.
2. Page thuộc user → không thì 403. Page không `active` → 409 `page_needs_reconnect`.
3. `post_type=reel`: ffprobe qua presigned URL (như `direct_upload`). Sai chuẩn → **400** `reels_spec_invalid` + danh sách điểm sai. Chuẩn lấy ở T09 P2: 9:16, ≥540×960, 3–90 giây, 24–60 fps. Phải thêm `r_frame_rate` vào `probe_media` (chỉ thêm field, không đổi hành vi cũ).
4. Tạo job → claim quote (idempotency `facebook_publish:job:{id}`). Lỗi credit → xoá job, trả lỗi y như ROI preview (402 / 409 / 400).
5. Mở thread → trả **201** + job.

**`GET /api/publishing/jobs`**: job của user, mới nhất trước, 50 dòng: Page, kiểu, trạng thái, link, lý do lỗi.

## 4. Thread đăng (`services/facebook/publish.py`)

```
materialized_media(asset) → file tạm
reel : video_reels start → rupload (offset 0, cả file) → video_reels finish (PUBLISHED, description)
video: graph-video /{page-id}/videos start → transfer từng phần (Facebook chia, 1 MB) → finish (chỉ Page token)
status=processing → hỏi GET /{video-id}?fields=status,permalink_url mỗi Q2 giây
xong   → published + permalink → settle credit
lỗi    → failed + error_code/message → release credit → email
```
- Đứt mạng giữa lúc gửi byte → hỏi offset rồi gửi tiếp (như 03 §3.2), số lần thử: **Q3**.
- Lỗi `token` / `permission` → `mark_needs_reconnect`, không thử lại.
- Thêm `kind="rate"` cho mã `4`, `17`, `32`, `613` → thử lại theo **Q3**.
- Facebook từ chối (bản quyền / vi phạm, `processing_phase.error`) → `failed`, lưu lý do, không thử lại.
- Token chỉ giải mã trong thread, không log, không trả về.
- Khởi động lại (`lifespan`): job `uploading` / `processing` → **Q4**.

**Graph client** (`services/facebook/graph.py`) thêm hàm cho từng bước trên. Gửi byte dùng timeout dài hơn 15 giây hiện tại. `rupload.facebook.com` có cần `appsecret_proof` không thì xác định khi test thật.

## 5. Đã chốt (2026-11-12)

- **Q1:** seed `credits_per_unit = 0` (cột NOT NULL nên không để trống được); admin đặt giá.
- **Q2:** hỏi trạng thái mỗi 10 giây, tối đa 30 phút → `facebook_timeout`.
- **Q3:** lỗi mạng / rate limit thử lại 3 lần, chờ 30 / 60 / 120 giây.
- **Q4 (b):** khởi động lại → job có `remote_video_id` thì hỏi Facebook 1 lần; đã đăng → `published` + trừ credit; còn lại → `failed` (`interrupted`) + hoàn.
- **Q5:** không tự đếm 30 Reels/24h; Facebook báo lỗi → `failed` + hoàn.
- **Q6:** 9:16 cho lệch dưới 2 %.

## 6. File đã sửa / thêm

Sau khi gom code Facebook về một chỗ (2026-11-12):

- Thêm:
  - `migrations/versions/202611120000_publish_jobs.py` (bảng + seed giá)
  - `models/publishing.py`
  - `services/facebook/publish.py` (đăng bài + billing key; trước là `services/facebook_publish.py` + `application/facebook_publish_billing.py`)
- Chuyển:
  - `services/facebook_graph.py` → `services/facebook/graph.py` (thêm hàm đăng)
  - `services/facebook_link.py` → `services/facebook/link.py`
  - Route `/api/publishing/jobs` vào `api/integrations_facebook.py` (`publishing_router`; trước là `api/publishing.py`). URL không đổi.
- Sửa:
  - `api/billing.py` (operation mới)
  - `pipeline/source.py` (thêm `r_frame_rate`)
  - `services/email/templates.py`
  - `models/registry.py`, `tests/pricing_seed.py`
  - `main.py` (router + recover)
  - `docs/api/openapi.json`

## 7. Test

- [x] Tạo job:
  - project / render của người khác → 404
  - Page của người khác → 403
  - Page `needs_reconnect` → 409
  - Reels sai chuẩn → 400
  - thiếu quote / không đủ credit → giống ROI preview
  - thành công → 201 + đã giữ credit
- [x] Thread (mock Graph):
  - reel ok
  - video ok
  - lỗi 190 → `needs_reconnect` + hoàn
  - rate limit → thử lại rồi ok / hết lượt
  - bị từ chối → failed + hoàn + email
  - đứt giữa chừng → gửi tiếp từ offset
- [x] Khởi động lại theo Q4
- [x] Không có token trong log / response

Kết quả: `test_facebook_publish.py` 33 pass, `test_facebook_graph.py` 24 pass (thêm 4 test cho hàm đăng), các file billing / migration / email / startup / Facebook liên quan pass. Chạy cả bộ: 10 lỗi còn lại đều lỗi sẵn trên HEAD (đã đối chứng), không liên quan T10. Migration đã chạy trên DB dev.

- [x] Đăng thật video thường (project 28, 852×480, 2 phút 41 giây) lên OnlyYasuo qua app: job 2 `published`, credit `settled`, ~70 giây từ lúc tạo tới lúc đăng.
  - Lần đầu (job 1) lỗi `390` / `1363030` ở bước công bố với cách Resumable Upload API + `fbuploader_video_file_chunk` → đổi sang upload chia phần `/{page-id}/videos` (xem [03 §3.2](../03-tu-dong-dang-bai.md#32-gửi-lên-facebook-theo-tài-liệu-meta-api-v270)). Job 1 `failed`, credit `released` đúng như thiết kế.
  - Reels project 27 (720×1280 nhưng dài 6 phút 2 giây) → API trả 400 `reels_spec_invalid` `["duration"]` đúng như P2.
- [x] Đăng thật Reels qua app, **nguồn file từ máy (U1)**: cắt 60 giây đầu của `27.mp4` (720×1280, 30 fps) → upload bằng luồng `POST /api/uploads` có sẵn → project 29 (`manual`, thu `source_intake` 1 credit theo giá hiện có) → job 3 `published` (~60 giây), credit `settled`.
  - `rupload.facebook.com` nhận request có kèm `appsecret_proof` (code đang gửi). Chưa thử không gửi, nên chưa biết có bắt buộc hay không; giữ nguyên.

### Sửa sau khi user test (2026-11-12)
- Video thường 287,8 MB (project 30, job 5): upload ~5 phút (275 khúc 1 MB), `finish` OK, nhưng lần hỏi trạng thái đầu tiên Facebook trả mã `100` "Object … does not exist" → job bị đánh `failed` oan, **Facebook vẫn đăng bài**. Sửa: trong lúc polling, mã `100` = chưa xong, hỏi tiếp tới giới hạn 30 phút; lỗi khác giữ nguyên. Job 5 để nguyên `failed` trong DB.
- Thêm log từng bước (không token): bắt đầu + dung lượng, mỗi 10% đã gửi (video thường), "upload done, publishing", trạng thái mỗi lần polling, kết quả.
- Đo tốc độ trên máy dev: chia khúc 1 MB ~0,9 MB/s (287,8 MB ≈ 5 phút); giữ kết nối ~1,1 MB/s (≈ 4 phút); gửi cả file 1 request (cách Reels) ~2,4 MB/s (≈ 2 phút).
- **1 MB không phải quy định của Meta.** Facebook chỉ gợi ý khúc 1 MB (`end_offset`) nhưng nhận khúc to hơn và dời `start_offset` theo. Đo: 1 MB ≈ 1 MB/s, 16 MB ≈ 7 MB/s, 64 MB ≈ 12,5 MB/s. Gửi cả file một lần bằng `source`: 29,9 MB OK (4,6 MB/s) nhưng 287,8 MB bị **413**. → Video thường gửi khúc **64 MB** (`PAGE_VIDEO_CHUNK_BYTES`).
- Chạy lại qua app (job 6, 287,8 MB): upload ~26 giây (trước: ~5 phút), Facebook xử lý thêm ~80 giây → `published`.

## Xong khi
Test pass + đăng thật 1 Reels và 1 video thường lên Page test.
