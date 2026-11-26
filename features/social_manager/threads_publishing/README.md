# Threads: Liên kết + Tự động đăng bài (nghiên cứu)

> Cập nhật: 2026-11-25 · Chưa code. Mẫu: Facebook + Instagram (`services/publishing/` registry, cùng `/publishing`).
> Nguồn: Threads API docs của Meta (link ở cuối). Chỗ 🔍 = docs không nói rõ, phải kiểm trên App Dashboard / test thật.

## 1. Khác Instagram ở đâu

| | Instagram (đã làm) | Threads |
|---|---|---|
| Host | `graph.facebook.com` | `graph.threads.com` (hoặc `.net`), `/v1.0/` |
| Đăng nhập | Hộp thoại `facebook.com/dialog/oauth` + `config_id` | `https://threads.com/oauth/authorize` (`client_id`, `redirect_uri`, `scope`, `response_type=code`, `state`) |
| App ID / secret | App ID chung | **Threads app ID + Threads app secret riêng** (trong cùng app, khác App ID chính) |
| Token | System-user, không hết hạn | Ngắn hạn 1 giờ → đổi dài hạn **60 ngày** (`th_exchange_token`) → **phải refresh** (`th_refresh_token`, token ≥ 24 giờ và chưa hết hạn). Quyền cấp hết sau 90 ngày, refresh chỉ gia hạn cho profile public |
| Tài khoản | Nick Professional trong business portfolio | Threads profile 🔍 (docs không nói cần Professional) |
| Bài chỉ chữ | Không | **Có** (`media_type=TEXT`, ≤ 500 ký tự, emoji tính theo byte UTF-8) |
| Ảnh | JPEG ≤ 8 MiB, 4:5 → 1.91:1 | **JPEG hoặc PNG** ≤ 8 MB, tỉ lệ tới 10:1, rộng ≥ 320 |
| Video | MP4/MOV ≤ 300 MB, 3 s – 15 phút | MP4/MOV **≤ 1 GB**, **> 0 s – 5 phút**, tỉ lệ 0.01:1 → 10:1 |
| Carousel | 2–10 ảnh | **2–20 mục, trộn ảnh + video được** |
| Link | Không bấm được | Bài chữ: `link_attachment`, tối đa 5 link |
| Tag | ≤ 30 hashtag | 1 `topic_tag` / bài (1–50 ký tự, không `.` `&`) |
| Giới hạn | 100 bài / 24 giờ | **250 bài / 24 giờ** (`threads_publishing_limit`) |
| Upload | Meta tải từ link ký | Giống: chỉ URL công khai, không có resumable |
| Deauthorize / Data deletion | Dùng chung URL Facebook, Meta không gọi khi gỡ khỏi portfolio | **Ô riêng** trong use case Threads → Settings; payload 🔍 (trang chung của Meta: `signed_request`, `user_id` = app-scoped ID) |

## 2. Luồng (theo docs)

**Liên kết**
1. `threads.com/oauth/authorize?client_id=<THREADS_APP_ID>&redirect_uri=...&scope=threads_basic,threads_content_publish&response_type=code&state=...`
2. Callback có `code` (hạn 1 giờ, dùng 1 lần; bỏ đuôi `#_`).
3. `POST graph.threads.com/oauth/access_token` (`client_id`, `client_secret`, `grant_type=authorization_code`, `redirect_uri`, `code`) → `access_token` (1 giờ) + `user_id`.
4. `GET graph.threads.com/access_token?grant_type=th_exchange_token&client_secret=...&access_token=...` → token 60 ngày.
5. `GET /me?fields=id,username,name,threads_profile_picture_url` → lưu.
6. Refresh định kỳ: `GET graph.threads.com/refresh_access_token?grant_type=th_refresh_token&access_token=...`.

**Đăng bài**
1. `POST /{threads-user-id}/threads`: `media_type` = `TEXT` / `IMAGE` / `VIDEO` (+ `text`, `image_url`, `video_url`). Carousel: từng mục `is_carousel_item=true` → cha `media_type=CAROUSEL`, `children=...`.
2. Chờ: docs khuyên ~30 s; hỏi `GET /{container}?fields=status,error_message` (`IN_PROGRESS` / `FINISHED` / `PUBLISHED` / `ERROR` / `EXPIRED` sau 24 giờ), 1 lần / phút tối đa 5 phút.
3. `POST /{threads-user-id}/threads_publish` (`creation_id`) → media id → `GET /{media}?fields=permalink`.
4. Lỗi container: `FAILED_DOWNLOADING_VIDEO`, `FAILED_PROCESSING_VIDEO`, `INVALID_DURATION`, `INVALID_ASPEC_RATIO`, ... ; link quá 5: `THREADS_API__LINK_LIMIT_EXCEEDED`.

## 3. Dùng lại được gì
- Registry `services/publishing/`: thêm folder `threads/` (`graph.py`, `link.py`, `publisher.py`), `platform=threads_account`.
- Luồng container gần như Instagram (`upload_session_id` = container id, poll, không đăng trùng khi restart).
- Upload R2 + link ký, hẹn giờ, billing, lịch, form, preview có sẵn.
- State OAuth (`link_state.py`, `oauth_sessions`).

## 4. Phần mới phải làm
- **Refresh token 60 ngày** (Facebook / Instagram chưa có): refresh ngay trong `GET /api/integrations/threads`, không có cron (xem T7).
- Env mới: `THREADS_APP_ID`, `THREADS_APP_SECRET`, `THREADS_REDIRECT_URI`.
- Bài chỉ chữ, PNG, carousel trộn video, video tới 1 GB / 5 phút, `topic_tag`, `link_attachment`: luật kiểm riêng ở form + BE.
- Deauthorize / Data deletion có URL riêng cho Threads → làm được ngay cùng lúc (nếu payload đúng như trang chung).

## 5. Cần chốt / kiểm (đề xuất, chưa quyết)
- ✅ **T1.** 2026-11-25: đã thêm use case "Access the Threads API" vào app `4kstudio-demo`. Threads app ID `1651264020035127` (secret riêng). Settings có: Redirect Callback URLs, **Uninstall Callback URL** (= deauthorize), **Delete Callback URL**, User Token Generator cho tester.
- ✅ **T2.** 2026-11-25, thử bằng [tools/threads_oauth_test.py](tools/threads_oauth_test.py): `http://localhost` bị chặn (`1349187 Insecure Login Blocked`) → **bắt buộc HTTPS** (dev dùng ngrok). Gửi `code_challenge` S256 nhưng đổi code **không** kèm `code_verifier` vẫn OK → **Meta không kiểm PKCE** (bảo vệ chỉ bằng `state`). Đổi code trả `token_type=bearer`, `user_id` (Threads user id), token ngắn hạn.
- ✅ **T3.** 2026-11-25: nick test `tranngoctien100304` đã là Threads Tester của app (User Token Generator chỉ tạo token cho profile public).
- **T4.** Luật liên kết: 1 kết nối = 1 Threads profile; 1 profile chỉ thuộc 1 user 4KStudio (như K3)?
- **T5.** Giá: key riêng `threads.publish` (seed 0), file dùng chung `facebook.upload` như Instagram?
- **T6.** Lần đầu hỗ trợ những dạng nào: chữ, 1 ảnh, 1 video, carousel ảnh? Carousel trộn video, `topic_tag`, `link_attachment` để sau?
- ✅ **T7.** Chốt 2026-11-25: **refresh khi người dùng vào trang `/publishing`, ngay trong `GET /api/integrations/threads`, không cron, không endpoint mới**.
  1. FE gọi `GET /api/integrations/threads` như Instagram, không đổi gì.
  2. Backend: kết nối Threads nào của user có `social_connections.user_token_expires_at` còn **dưới 30 ngày** → gọi `GET graph.threads.com/refresh_access_token?grant_type=th_refresh_token&access_token=<token>` → lưu token mới (mã hoá) + `user_token_expires_at = now + expires_in`. Dùng cột có sẵn, không thêm cột.
  3. Refresh lỗi → `needs_reconnect` (giống lỗi token hiện có); response trả luôn trạng thái đó.
  4. `expires_at` chỉ trả về nếu FE cần hiển thị (chưa chốt).
  - Vì sao 30 ngày: bài hẹn tối đa 30 ngày (`SCHEDULE_MAX`) và hẹn bài thì phải mở trang → token luôn còn hạn tới khi bài chạy; token còn < 30 ngày thì đã > 24 giờ tuổi nên luôn refresh được.
  - Chấp nhận: không mở trang > 60 ngày (và không có bài hẹn) → token hết hạn → "Cần liên kết lại". Profile private: quyền hết sau 90 ngày dù refresh (theo docs, chưa thử) → cũng "Cần liên kết lại".
- **T8.** Thử tay trước bằng Graph API Explorer / curl với 1 Threads tester (như T01 của Facebook).

## 5b. Đăng bài — plan (2026-11-25, chưa code)

> Liên kết đã xong: commit `460e65f1` trên `feat/threads-publishing`. Đăng bài đi đúng khuôn `InstagramPublisher` (container → chờ → publish).

### Luồng (theo docs)
```
job (uploading) ─ POST /{threads-user-id}/threads ───────────────► container
   media_type=TEXT  (text)                         ← bài chỉ chữ
   media_type=IMAGE (image_url = link ký R2, text)
   media_type=VIDEO (video_url = link ký R2, text)
   carousel: mỗi ảnh is_carousel_item=true → chờ FINISHED → media_type=CAROUSEL, children=..., text
 → upload_session_id = container id, job → processing
 → GET /{container}?fields=status,error_message   (IN_PROGRESS / FINISHED / ERROR / EXPIRED / PUBLISHED)
 → POST /{threads-user-id}/threads_publish creation_id=container → media id (remote_video_id)
 → GET /{media}?fields=permalink
```
Restart / mất phản hồi: giống Instagram — container `PUBLISHED` mà chưa có media id → **không publish lại**, tìm bài trong `GET /me/threads?fields=id,text,timestamp,permalink` theo text + giờ.

### Giới hạn (docs) → check ở FE + BE (422)
| | Threads |
|---|---|
| Chữ | ≤ 500 ký tự 🔍 (docs: emoji tính theo byte UTF-8 → thử bằng `tools/threads_post_test.py`) |
| Ảnh | JPEG / PNG, ≤ 8 MB, tỉ lệ ≤ 10:1, rộng ≥ 320 px |
| Carousel | 2–20 mục |
| Video | MP4 / MOV, ≤ 1 GB, ≤ 5 phút |
| Bài / 24 giờ | 250 (`threads_publishing_limit`) |

### Task (đề xuất)
| ID | Việc | Cỡ |
|---|---|---|
| P1 ✅ `3667faea` | BE `threads/graph.py`: tạo container (TEXT / IMAGE / VIDEO / mục carousel / CAROUSEL), status, publish, permalink, bài gần đây; phân loại lỗi (190 token, 10/200–299 quyền, rate, lỗi container `FAILED_DOWNLOADING_VIDEO` / `INVALID_*` …) | M |
| P2 ✅ `0e90bb42` | BE `threads/publisher.py` (`ThreadsPublisher`, `platform=threads_account`, `shared_token=False`): `check`, `run`, chạy tiếp khi restart, không đăng trùng; giá `threads.publish` **thêm vào `202611110000_social_manager.py`** (không file migration mới); billing API nhận `threads_publish` | M |
| P3 ✅ `b9cbeb01` | FE: form nhận hồ sơ Threads (bỏ chặn ở `PublishingPage`), luật Threads (`threadsRules`), bài chỉ chữ được khi chỉ chọn Threads / Facebook, preview Threads, lịch (icon, màu), báo giá theo nền tảng, chữ lỗi job `threads_*` | M |
| P4 | Thử thật (⬜ chờ user) + doc ops `docs/ops/threads-publishing.md` (✅ `fa4255a9`) | S |

### Cần chốt
- ✅ **T5.** (2026-11-25) Key riêng `threads.publish` (seed 0, admin đặt); file dùng chung **`publish.upload`** (đổi tên từ `facebook.upload` / op `facebook_upload` → `publish_upload` cho mọi nền tảng).
- ✅ **T6.** (2026-11-25) Lần này: chữ, 1 ảnh, carousel 2–20 ảnh, 1 video. Để sau: carousel trộn video, `link_attachment`, `topic_tag`, reply control.
- ✅ **T9.** (2026-11-25) Nhịp Instagram: hỏi ngay, rồi 15 s, tối đa 20 phút.
- **T8.** Thử tay trước bằng `tools/threads_post_test.py` (chữ có emoji, 1 ảnh PNG, 1 video) để chốt cách đếm 500 ký tự và thời gian xử lý thật.

## 6. Thủ tục Meta
- Dev: mời Threads profile làm **Threads Tester** (App roles → Roles), người đó chấp nhận ở threads.com → Settings → Account → Website permissions. Chưa có Advanced Access `threads_content_publish` thì chỉ đăng được cho tester.
- Mở cho người thật: App Review `threads_basic`, `threads_content_publish`; app phải có Privacy policy URL + Data deletion URL.

## Nguồn
- https://developers.facebook.com/docs/threads
- https://developers.facebook.com/docs/threads/get-started
- https://developers.facebook.com/docs/threads/get-started/get-access-tokens-and-permissions
- https://developers.facebook.com/documentation/threads/get-started/long-lived-tokens
- https://developers.facebook.com/docs/threads/posts
- https://developers.facebook.com/docs/threads/overview
- https://developers.facebook.com/docs/threads/troubleshooting
- https://developers.facebook.com/documentation/development/create-an-app/threads-use-case
- https://developers.facebook.com/documentation/threads/threads-profiles
- https://developers.facebook.com/documentation/development/create-an-app/app-dashboard/data-deletion-callback


## Trạng thái 2026-11-25 (nhánh `feat/threads-publishing`, chưa push)

`460e65f1` liên kết · `ba20193e` đổi `facebook.upload` → `publish.upload` · `3667faea` P1 · `0e90bb42` P2 + Uninstall / Delete callback · `b9cbeb01` P3 · `fa4255a9` doc ops.

Còn: thử thật (liên kết, đăng chữ / ảnh / carousel / video, hẹn giờ), T8 (cách đếm 500 ký tự), payload thật của Uninstall / Delete callback, khai 2 URL callback trong Threads Settings, App Review, push + PR. Server đã deploy `social-manager`: chạy tay `update usage_pricing set pricing_key='publish.upload', operation_type='publish_upload' where pricing_key='facebook.upload'` và thêm dòng `threads.publish`.
