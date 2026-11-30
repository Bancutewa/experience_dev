# Cấu hình Meta App cho Đăng bài (Facebook, Instagram, Threads) — từ đầu đến cuối

Một **Meta App** dùng cho cả 3 nền tảng của `/publishing`. Làm theo thứ tự: tạo app → Facebook → Instagram → Threads → callback gỡ app / xoá dữ liệu → env → thử → mở cho người thật. Chi tiết vận hành từng nền tảng (repo `tool-reup-video`): `docs/ops/facebook-publishing.md`, `docs/ops/instagram-publishing.md`, `docs/ops/threads-publishing.md`. Plan / nghiên cứu: [facebook_page_publishing/](facebook_page_publishing/README.md), [instagram_publishing/](instagram_publishing/README.md), [threads_publishing/](threads_publishing/README.md).

> Liên kết **không phải đăng nhập**: người dùng đã đăng nhập 4KStudio gắn Page / nick / hồ sơ vào tài khoản. Callback chỉ kiểm `state` (dùng 1 lần, 10 phút) — link liên kết gửi được cho chủ tài khoản bấm hộ (cố ý).

## Tổng quan

| Nền tảng | Use case trên Meta App | Đăng nhập | Quyền code kiểm | Token lưu | Env |
|---|---|---|---|---|---|
| Facebook Page | **Manage everything on your Page** (quyền) + Facebook Login for Business (configuration) | `facebook.com/dialog/oauth` + `config_id` | `pages_show_list`, `pages_read_engagement`, `pages_manage_posts` (+ Page có task `CREATE_CONTENT`) | Page token (không hết hạn) | `FACEBOOK_*` |
| Instagram (Professional) | Instagram API → **API setup with Unified login** | `facebook.com/dialog/oauth` + `config_id` riêng, `prompt=login` | `instagram_basic`, `instagram_content_publish` | System-user token của business portfolio (không hết hạn) | `FACEBOOK_APP_*` + `INSTAGRAM_*` |
| Threads | **Access the Threads API** | `threads.com/oauth/authorize` | `threads_basic`, `threads_content_publish`, `threads_manage_replies` | Token 60 ngày, tự refresh khi mở `/publishing` (< 30 ngày) | `THREADS_*` (app ID / secret **riêng**) |

Cả 3 dùng PKCE / `state` qua `oauth_sessions`; token mã hoá bằng key sinh từ `JWT_SECRET` (đổi `JWT_SECRET` → mọi người phải liên kết lại).

---

## Bước 0. Chuẩn bị

- **Business portfolio** (business.facebook.com) đứng tên công ty. Thiếu nó thì tab Unified login của Instagram không hiện.
- **Domain HTTPS thật** cho redirect (prod) — Instagram ("Continue with Instagram") và Threads **từ chối `localhost`**, kể cả `https://localhost`. Máy dev: tunnel (ngrok, xem Bước 7).
- **Storage công khai với Meta**: Instagram / Threads tự tải file qua link ký (`ASSET_S3_*` trỏ R2 / S3). MinIO `localhost` không được (Instagram báo `9004/2207052`).
- Trang **Privacy Policy** và **Terms** công khai (bắt buộc trước khi Live).

## Bước 1. Tạo Meta App

1. [developers.facebook.com](https://developers.facebook.com/) → **My Apps → Create App** → loại **Business** → gắn vào business portfolio ở Bước 0. Ở bước chọn use case tick **"Manage everything on your Page"**, **không** tick "Authenticate and request data from users with Facebook Login": hai use case này không đi chung, và use case đã thêm thì không gỡ được (app tạo sai thì phải tạo app mới).
2. **App settings → Basic**: ghi **App ID** → `FACEBOOK_APP_ID`, **App Secret** → `FACEBOOK_APP_SECRET`. Điền **App domains** (chỉ domain, vd `example.com`, domain tunnel khi dev), Privacy Policy URL, Terms URL, icon, category.
3. **App settings → Advanced**: bật **Require App Secret** (Graph calls của Facebook / Instagram gửi `appsecret_proof`). Ghi **API version** đang dùng → `FACEBOOK_GRAPH_VERSION` (vd `v27.0`).

## Bước 2. Facebook Page

1. **Use cases → Manage everything on your Page → Customize → Permissions and features**: các quyền ở đây là thứ configuration (bước 3) chọn được.

   | Quyền | Trạng thái | Code dùng? |
   |---|---|---|
   | `pages_show_list` | Mặc định, không gỡ được | **Có** — liệt kê Page của người liên kết |
   | `business_management` | Mặc định, không gỡ được | Không kiểm (cần khi Page thuộc business portfolio) |
   | `public_profile` | Mặc định | Không |
   | `pages_read_engagement` | Thêm (**Add**) | **Có** — đi kèm `pages_manage_posts`, đọc Page / bài |
   | `pages_manage_posts` | Thêm | **Có** — đăng video / ảnh / bài viết |
   | `pages_manage_engagement` | Tuỳ chọn | Không (bình luận) |
   | `pages_manage_metadata` | Tuỳ chọn | Không (webhook / cài đặt Page) |

   Code (`facebook/link.py`) **bắt buộc** `pages_show_list`, `pages_read_engagement`, `pages_manage_posts` và Page có task `CREATE_CONTENT`; thiếu → `?facebook_error=missing_permission`. Quyền thêm không dùng (`pages_manage_engagement`, `pages_manage_metadata`) để "Ready for testing" thì không sao, nhưng **đừng đưa vào App Review** khi chưa có tính năng dùng tới (Meta đòi video chứng minh từng quyền).
2. **Add product → Facebook Login for Business** (nếu chưa có).
3. **Facebook Login for Business → Configurations → Create configuration**:
   - Login variation: **General**.
   - Token: **User access token**, hết hạn: **Never** (Page token lấy từ đó không hết hạn).
   - Assets: **Pages**.
   - Permissions: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts` (+ `business_management` nếu muốn, code không kiểm).
   - Lưu **Configuration ID** → `FACEBOOK_CONFIG_ID`.
4. **Facebook Login for Business → Settings → Client OAuth settings → Valid OAuth Redirect URIs**: thêm `FACEBOOK_REDIRECT_URI` đúng từng ký tự:
   - Local (Vite proxy `/api`): `http://localhost:5173/api/integrations/facebook/callback` (Facebook Login for Business cho phép localhost ở Development).
   - Prod: `https://<domain>/api/integrations/facebook/callback`.

## Bước 3. Instagram (Unified Login, cùng app)

> App mới **không** còn "API setup with Instagram login" (`graph.instagram.com`) — chỉ Unified login.

1. **Add use case → Instagram API → API setup with Unified login**.
2. Configuration: **sửa ở Facebook Login for Business → Configurations** (nút "Create another configuration" trong use case tạo theo mẫu, luôn kèm Ad accounts và quyền ads / comments / messages — không dùng):
   - Token: **System-user access token**, hết hạn **Never**.
   - Assets: **chỉ Instagram accounts** (Asset required). Có Ad accounts thì hộp thoại hiện "Create a new Ad Account".
   - Permissions: **chỉ** `instagram_basic`, `instagram_content_publish`.
   - Configuration phải mang nhãn **"Instagram Login Compatible"** (xem trong use case Instagram), nếu không sẽ không có nút "Continue with Instagram".
   - **Configuration ID** → `INSTAGRAM_CONFIG_ID`.
3. **Redirect** `INSTAGRAM_REDIRECT_URI` = `https://<domain>/api/integrations/instagram/callback`, khai **đủ 3 chỗ**, đúng từng ký tự:

   | Chỗ | Thiếu thì Meta báo |
   |---|---|
   | Instagram API → API setup with Unified login → **Redirect URL** | Login URL không sinh ra |
   | App settings → Basic → **App domains** (chỉ domain) | "Can't load URL … isn't included in the app's domains" |
   | Facebook Login for Business → Settings → **Valid OAuth Redirect URIs** | "URL blocked … not white-listed" |

4. Webhooks của use case: **không cần**.
5. Nick phải là **Professional** (Business / Creator) và nằm trong business portfolio của người liên kết (Meta tự mời chuyển nick cá nhân lúc liên kết).

## Bước 4. Threads (use case riêng, app ID / secret riêng)

1. **Add use case → Access the Threads API**.
2. **Permissions and features**: `threads_basic` (bắt buộc), `threads_content_publish`, `threads_manage_replies` (chuỗi bài 1/n: mỗi phần là một reply). Không cần `threads_location_tagging`, `threads_keyword_search` (không dùng).
3. **Settings** của use case:
   - **Threads app ID** → `THREADS_APP_ID`, **Threads app secret** → `THREADS_APP_SECRET` (**khác** App ID / Secret chính).
   - **Redirect Callback URLs**: `THREADS_REDIRECT_URI` = `https://<domain>/api/integrations/threads/callback` — **chỉ HTTPS** (`http://localhost` → `1349187 Insecure Login Blocked`).
   - **Uninstall Callback URL**: `https://<domain>/api/integrations/threads/deauthorize`
   - **Delete Callback URL**: `https://<domain>/api/integrations/threads/data-deletion`
   - Callback của Threads được kiểm bằng **Threads app secret**.
4. Threads không kiểm PKCE (thử 2026-11-25) — callback dựa vào `state`.
5. Thêm quyền sau khi đã có người liên kết (vd `threads_manage_replies`) → người đó **phải liên kết lại** để token có quyền mới.

## Bước 5. Callback gỡ app / xoá dữ liệu (Facebook + Instagram)

**Facebook Login for Business → Settings** (dưới Client OAuth settings) — dùng chung cả app:

| Ô | URL | Code |
|---|---|---|
| Deauthorize → **Deauthorize callback URL** | `https://<domain>/api/integrations/facebook/deauthorize` | Kết nối Facebook → `revoked`, xoá token, giữ dòng |
| Data Deletion Requests → **Data Deletion Request URL** | `https://<domain>/api/integrations/facebook/data-deletion` | Xoá kết nối Facebook → `{url, confirmation_code}` |

- `signed_request` kiểm bằng **App Secret** chính; sai chữ ký → 400.
- Instagram dùng chung 2 URL này nhưng code mới xử lý dòng Facebook. Thử thật 2026-11-25: gỡ app khỏi business portfolio → token Instagram chết (190/458) nhưng **Meta không gọi** Deauthorize; 4KStudio biết qua lỗi token lúc đăng (cả portfolio `needs_reconnect`).
- Threads có 2 ô riêng (Bước 4).

## Bước 6. Env (`backend/.env`, không commit)

```bash
APP_PUBLIC_URL=https://<domain>            # local: http://localhost:5173
JWT_SECRET=...                             # đổi → mọi người liên kết lại

# Facebook Page
FACEBOOK_APP_ID=...
FACEBOOK_APP_SECRET=...
FACEBOOK_GRAPH_VERSION=v27.0
FACEBOOK_CONFIG_ID=...                     # Bước 2
FACEBOOK_REDIRECT_URI=https://<domain>/api/integrations/facebook/callback

# Instagram (dùng FACEBOOK_APP_ID / SECRET / GRAPH_VERSION ở trên)
INSTAGRAM_CONFIG_ID=...                    # Bước 3
INSTAGRAM_REDIRECT_URI=https://<domain>/api/integrations/instagram/callback

# Threads (app ID / secret riêng của use case Threads)
THREADS_APP_ID=...
THREADS_APP_SECRET=...
THREADS_REDIRECT_URI=https://<domain>/api/integrations/threads/callback

# Storage Meta tải được (R2 / S3 công khai qua link ký)
ASSET_S3_ENDPOINT=...
ASSET_S3_BUCKET=...
ASSET_S3_SIGNED_URL_TTL_SECONDS=3600
```

- Thiếu biến bắt buộc của nền tảng nào → nền tảng đó tắt: `POST /api/integrations/<platform>/connect` trả **503 `not_configured`**, các nền tảng khác vẫn chạy.
- Đổi env → restart API.
- Giá: admin đặt ở **Admin › Billing › Pricing**: `facebook.publish`, `instagram.publish`, `threads.publish` (1 lượt / tài khoản; chuỗi Threads tính 1 lượt) và `publish.upload` (theo MiB, dùng chung). Seed = 0.

## Bước 7. Thử ở máy dev

1. Khi quyền chưa được duyệt (chưa có Advanced Access), chỉ người có vai trò trong app mới liên kết được, dù app đang Development hay Published (xem Bước 8.1).
   - Tạo test user đang bị Meta khoá: dùng nick thật được thêm vai trò.
   - Facebook / Instagram: **App roles → Roles** → thêm admin / developer / tester.
   - Threads: **App roles → Roles → Threads Tester**; người đó chấp nhận ở threads.com → Settings → Account → **Website permissions**.
2. Facebook chạy được với `http://localhost:5173/...`. Instagram / Threads cần tunnel HTTPS:

   ```powershell
   ngrok http --url=<domain>.ngrok-free.dev 127.0.0.1:8000
   ```

   - Ghi `127.0.0.1`, không ghi `localhost` (ngrok gọi `localhost` thành IPv6 → `ERR_NGROK_8012`).
   - Domain ngrok gắn với **tài khoản** ngrok: máy mới phải `ngrok config add-authtoken <token của tài khoản giữ domain>` (sai → `ERR_NGROK_320`). Gói free chỉ 1 agent chạy cùng lúc.
   - Khai `https://<domain>.ngrok-free.dev/api/integrations/<platform>/callback` vào các ô redirect và env; `APP_PUBLIC_URL` giữ `http://localhost:5173` (callback chỉ kiểm `state` rồi đưa về localhost).
   - Tunnel mở cả API ra Internet: chỉ bật lúc test.
3. Kiểm nhanh tunnel: mở `https://<domain>/api/integrations/instagram/callback` → phải về `/publishing?instagram_error=invalid_state`.
4. Smoke: `/publishing` → Kết nối kênh → từng nền tảng → đăng 1 bài chữ / ảnh / video → lịch "Đã đăng", "Xem bài" mở đúng bài. Checklist đầy đủ ở cuối mỗi doc ops (`tool-reup-video/docs/ops/*-publishing.md`).

## Bước 8. App Review và mở cho người thật

Hồ sơ nộp chi tiết (từng ô, mô tả quyền, nội dung dán cho người duyệt): Google Doc "Nghiên cứu Xác minh Doanh nghiệp và App review", mục 4.

### 8.1 Published ≠ đã duyệt

- App tạo theo use case (như 4kstudio) **không có** nút gạt Development / Live ở thanh trên. Thay bằng **Review → Publish**: nhãn **Published** = Live, nút **Unpublish** = về Development. Chỉ app kiểu cũ mới có nút gạt.
- Publish và App Review **độc lập**: publish được trước khi nộp review. Published mà quyền chưa có Advanced Access → người ngoài vẫn không cấp được quyền đăng bài; chỉ người có vai trò (Admin / Developer / Tester, Threads Tester) dùng được.
- Review duyệt quyền nào thì quyền đó tự mở cho mọi người (app đã Published thì không cần làm gì thêm). Trạng thái duyệt xem ở **Review → App Review**.

### 8.2 Điều kiện trước khi nộp

1. **Business verification** cho business portfolio (giấy tờ công ty, domain).
2. App thuộc business portfolio **không bị hạn chế**. Portfolio bị Meta hạn chế ("We restricted your business") hiện mờ, không chọn được ở hộp thoại Facebook Login for Business → không quay được video, người duyệt cũng không liên kết được.
3. Đủ **Privacy Policy URL**, **Terms URL**, **Data Deletion Request URL** (và Delete Callback URL của Threads), icon, category. Privacy cùng domain với site, mở công khai.
4. Server chạy ổn suốt thời gian duyệt; mọi redirect / callback trỏ đúng domain đó (không dùng ngrok); không chặn IP nước ngoài.

### 8.3 Quyền xin Advanced Access (10 quyền)

| Nền tảng | Quyền |
|---|---|
| Facebook | `public_profile`, `pages_show_list`, `business_management`, `pages_manage_posts`, `pages_read_engagement` |
| Instagram | `instagram_basic`, `instagram_content_publish` |
| Threads | `threads_basic`, `threads_content_publish`, `threads_manage_replies` |

Không xin `pages_manage_engagement`, `pages_manage_metadata`, `email`… khi chưa có tính năng dùng tới.

### 8.4 Video (mỗi nền tảng 1 video, giao diện tiếng Anh, chú thích tên quyền ở từng bước)

| Video | Nội dung |
|---|---|
| Video 1 Facebook | Đăng nhập → Kết nối kênh → Continue as (`public_profile`) → chọn Page (`pages_show_list`) → portfolio (`business_management`) → màn duyệt quyền → Manage links → Đăng ngay (`pages_manage_posts`) → "Posted" + Open post (`pages_read_engagement`) |
| Video 2 Instagram | 0:49 màn duyệt 2 quyền · 1:01 `instagram_basic` · 1:21 `instagram_content_publish` · 1:32 `instagram_basic` (trạng thái / permalink) · 1:40 kết quả |
| Video 3 Threads | 0:21 màn đồng ý 3 quyền · 0:32 `threads_basic` · 0:56 `threads_manage_replies` (phần 2/2) · 1:05 `threads_content_publish` · 1:20 `threads_basic` (Posted / Open post) · 1:29 kết quả + reply 2/2 |

File đã dựng (máy dev): `C:\Users\trann\Videos\Screen Recordings\AppReview - Video 1 Facebook.mp4`, `... Video 2 Instagram.mp4`, `... Video 3 Threads.mp4`. Email gợi ý ở form đăng nhập đã được che.

### 8.5 Các ô dễ sai trong hồ sơ

- **Is Facebook Login integrated on this platform?** → **Yes**. Meta gọi mọi hộp thoại đăng nhập Facebook để lấy token là Facebook Login (không chỉ "đăng ký bằng Facebook"); 4KStudio dùng Facebook Login for Business (`config_id`).
- **Data handling**: có bên xử lý dữ liệu (processor) khi server / DB / S3 thuê cloud hoặc đi qua Cloudflare; mỗi bên khai tên pháp lý, loại dịch vụ, quốc gia xử lý. Data controller = tên pháp lý công ty, **khớp từng chữ** với tên đã xác minh doanh nghiệp; quốc gia Vietnam. Câu cung cấp dữ liệu cho cơ quan nhà nước: No. Phải khớp trang Privacy.
- **Tài khoản cho người duyệt**: 1 tài khoản 4KStudio riêng, nạp sẵn credit (đăng bài tốn credit), ghi email / mật khẩu vào ô access code (không ghi vào doc / repo).
  - Test user đang bị khoá → người duyệt dùng tài khoản thử của Meta để liên kết; video là bằng chứng chính. **Không** đưa nick Facebook thật.
  - Tuỳ chọn: nick Instagram / Threads tạo riêng (Professional, trong portfolio không bị hạn chế, tắt 2FA). Nên có cho Threads vì chưa duyệt thì chỉ Threads Tester cấp quyền được.

### 8.6 Sau khi duyệt

Domain prod khác domain nộp thì đổi mọi redirect / callback sang domain prod (cả 3 chỗ của Instagram), cập nhật env prod, restart.

## Lỗi thường gặp

| Hiện tượng | Nguyên nhân | Làm gì |
|---|---|---|
| `POST /connect` → 503 `not_configured` | Thiếu env của nền tảng đó | Bước 6, restart API |
| "URL blocked … not white-listed" | Redirect chưa có trong Valid OAuth Redirect URIs | Bước 2.4 / 3.3 |
| `?facebook_error=missing_permission` | Configuration thiếu 1 trong 3 quyền Page, hoặc người liên kết bỏ tick quyền | Bước 2.1 / 2.3, liên kết lại |
| "Can't load URL … app's domains" | Domain chưa có trong App domains / dùng localhost cho Instagram | Bước 1.2 / 3.3 |
| Hộp thoại Instagram có "Create a new Ad Account" | Configuration tạo theo mẫu (kèm Ad accounts) | Sửa ở Facebook Login for Business → Configurations, bỏ Ad accounts |
| Không có nút "Continue with Instagram" | Configuration không "Instagram Login Compatible" | Bước 3.2 |
| `1349187 Insecure Login Blocked` (Threads) | Redirect `http://` | Dùng HTTPS (tunnel) |
| Chuỗi Threads dừng ở phần 2, `code=10 Application does not have permission` | Token liên kết trước khi có `threads_manage_replies` | Liên kết lại Threads, bấm "Đăng tiếp" |
| Instagram `instagram_unreachable` (`9004/2207052`) | Meta không tải được file (storage localhost) | Bước 0: R2 / S3 công khai |
| `?<platform>_error=invalid_state` | Link liên kết quá 10 phút / đã dùng | Bấm liên kết lại |
| `ERR_NGROK_320` / `ERR_NGROK_8012` | Sai tài khoản ngrok / ngrok gọi `localhost` (IPv6) | Bước 7.2 |
| Business portfolio hiện mờ, không chọn được ở hộp thoại Facebook / Instagram | Portfolio bị Meta hạn chế ("We restricted your business"), không phải lỗi cấu hình app | Kháng nghị ở Business Support Home hoặc dùng portfolio khác không bị hạn chế (Bước 8.2) |
| App báo Published dù chưa nộp review, không có nút gạt Live | App kiểu use case dùng trang Publish thay nút gạt; Published ≠ đã duyệt | Bước 8.1, không cần Unpublish |
