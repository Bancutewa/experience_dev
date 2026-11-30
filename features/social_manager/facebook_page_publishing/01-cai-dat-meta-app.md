# Phần 1: Cài đặt Meta App

[Tổng quan](README.md) · [Phần 2: Liên kết →](02-lien-ket-facebook.md)

## 1. Vì sao phải tạo app mới?

App đang có (ID `1430398…`) được tạo với use case **"Authenticate and request data from users with Facebook Login"**. Theo docs Meta:

- Use case này **không tương thích** với use case **"Manage everything on your Page"** → app cũ sẽ không hiện tuỳ chọn thêm use case Page.
- Use case đã thêm vào app thì **không gỡ ra được**.

→ **Tạo một Meta App mới chỉ dành cho đăng bài lên Page.** App cũ để nguyên ở chế độ Development hoặc xoá đi, không ảnh hưởng gì vì code đăng nhập đã bỏ.

---

## 2. Chuẩn bị

- [ ] Tài khoản Facebook của bạn có quyền admin trên **ít nhất 1 Facebook Page để test** (chưa có thì tạo 1 Page mới, để chế độ ẩn/không công khai cũng được).
- [ ] (Nên có) **Business portfolio** trên [business.facebook.com](https://business.facebook.com). Use case Page có thể yêu cầu gắn business portfolio khi tạo app 🔍. Sau này xác minh doanh nghiệp cũng làm trên portfolio này (O1).

---

## 3. Tạo app

1. Vào [developers.facebook.com/apps](https://developers.facebook.com/apps) → **Create app**.
2. **App details**: tên app (VD `4KStudio Publishing`), email liên hệ.
3. **Use cases**: tick **"Manage everything on your Page"**. Không tick thêm use case Facebook Login.
4. **Business**: chọn business portfolio nếu có (hoặc "I don't want to connect a business portfolio yet" nếu được phép 🔍).
5. Xem lại → **Create app**.

Meta có thể tự thêm **Facebook Login for Business** và **Webhooks** vào app. Đây là bình thường: Facebook Login for Business là cơ chế để người dùng cấp quyền Page cho app.

---

## 4. Cấu hình quyền (Permissions)

1. Menu trái **Dashboard** → **Customize the Manage everything on your Page use case**.
2. Quyền mặc định, không gỡ được: `business_management`, `pages_show_list`, `public_profile`.
3. Bấm **Add** cho các quyền sau:

| Quyền | Để làm gì |
|---|---|
| `pages_read_engagement` | Đọc thông tin Page; bắt buộc đi kèm `pages_manage_posts` |
| `pages_manage_posts` | Đăng video / Reels lên Page |
| `pages_show_list` | (đã có) Lấy danh sách Page người dùng quản lý |
| `business_management` | (đã có) Cần khi Page thuộc business portfolio |

Không cần `email`, không cần `publish_video` (quyền này dành cho live video) 🔍.

---

## 5. Cấu hình Facebook Login for Business

### 5.1. Settings

Menu trái **Facebook Login for Business** → **Settings**:

| Mục | Giá trị |
|---|---|
| Client OAuth login | **Yes** |
| Web OAuth login | **Yes** |
| Enforce HTTPS | **Yes** |
| Use Strict Mode for redirect URIs | **Yes** |
| **Valid OAuth Redirect URIs** | `http://localhost:5173/api/integrations/facebook/callback` (local) và `https://<domain-prod>/api/integrations/facebook/callback` (prod) |
| Deauthorize callback URL | `https://<domain-prod>/api/integrations/facebook/deauthorize` (điền khi deploy) |
| Data Deletion Request URL | `https://<domain-prod>/api/integrations/facebook/data-deletion` (điền khi deploy) |

> Đường dẫn `/api/integrations/facebook/...` là **đề xuất**, sẽ chốt khi code phần 2. Nếu đổi thì sửa lại ở đây.
> Ở chế độ Development, Meta tự cho phép redirect `localhost` nên không thêm cũng chạy được. Vẫn nên thêm để giống prod.

Bấm **Check URI** để kiểm tra rồi **Save changes**.

### 5.2. Configurations (tạo cấu hình xin quyền)

Facebook Login for Business **không truyền `scope`** trên URL như login thường. Thay vào đó, bạn tạo một **configuration** chứa danh sách quyền, rồi app truyền `config_id` 🔍.

1. **Facebook Login for Business** → **Configurations** → **Create configuration**.
2. Tên: `4KStudio - Page publishing`.
3. **Login variation**: General (đăng nhập thông thường).
4. **Access token**: **User access token**. Thời hạn: chọn **Never** nếu có, không thì 60 ngày 🔍.
   - Không chọn System-user access token: cái đó bắt người dùng đăng nhập qua business portfolio, không hợp với khách lẻ.
5. **Assets**: **Pages**.
6. **Permissions**: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`.
7. Tạo xong → copy **Configuration ID**. 

---

## 6. Basic settings + bảo mật

**App settings → Basic:**
- Copy **App ID** và **App Secret** (bấm Show).
- **App domains**: `localhost` (dev), domain prod khi deploy.
- **Privacy Policy URL**, **Terms of Service URL**, **App icon** (512–1024px), **Category**: bắt buộc khi chuyển Live / nộp duyệt. Chưa có thì để sau.

**App settings → Advanced:**
- **Require App Secret** = **Yes**. Backend sẽ gửi `appsecret_proof` mỗi lần gọi Graph API, nên token bị lộ một mình cũng không dùng được.

---

## 7. Thêm người test

Meta đang tắt tạo test user ("The ability to create test users is disabled temporarily"), nên:

1. **App roles → Roles** → **Add People** → chọn vai trò **Tester** (hoặc Developer).
2. Người được mời phải vào [developers.facebook.com/requests](https://developers.facebook.com/requests) để **chấp nhận**.
3. Người đó cần là admin của một Page test.

Khi app còn ở Development, **chỉ người có vai trò trong app** liên kết và đăng bài được.

---

## 8. Cập nhật `backend/.env`

Giữ nguyên tên biến đang có, chỉ **thay giá trị** bằng của app mới:

| Biến | Thay đổi |
|---|---|
| `FACEBOOK_APP_ID` | App ID của **app mới** |
| `FACEBOOK_APP_SECRET` | App Secret của **app mới** |
| `FACEBOOK_REDIRECT_URI` | Đổi thành `http://localhost:5173/api/integrations/facebook/callback` (giá trị cũ `/api/auth/oauth-callback` là của đăng nhập, không dùng nữa) |
| `FACEBOOK_GRAPH_VERSION` | Giữ `v26.0` |
| `FACEBOOK_CONFIG_ID` | **Biến mới**: Configuration ID ở bước 5.2. Sẽ thêm vào config khi code |

> Code đăng nhập đã bỏ, nên hiện tại backend chưa đọc các biến này. Chúng sẽ được dùng lại khi code phần 2.
> Không commit `backend/.env`.

---

## 9. Trước khi mở cho người dùng thật (Live)

Làm sau, nhưng nên bắt đầu sớm vì mất vài tuần:

1. **Become a Tech Provider**: bắt buộc vì 4KStudio truy cập Page của người khác (không phải Page của chính công ty). Dashboard → **Become a Tech Provider** → **Yes, I'm a Tech Provider**.
2. **Business verification**: xác minh business portfolio (giấy phép kinh doanh, domain, SĐT). Xem O1.
3. **Ready to test**: thử từng use case (bấm **Ready to test**). Meta yêu cầu trước khi nộp duyệt.
4. **App Review** (**Review → App Review**): xin **Advanced Access** cho `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`. Mỗi quyền cần mô tả + **video quay màn hình** đủ luồng: đăng nhập 4KStudio → liên kết Facebook → chọn Page → đăng video → bài hiện trên Page.
5. **Publish** app (chuyển Live). Cần: icon, Privacy Policy URL, Data Deletion URL/callback.

> Cập nhật 2026-11-30: danh sách quyền đầy đủ (cả Instagram, Threads), video, hồ sơ và việc Published ≠ đã duyệt: [meta-app-setup.md Bước 8](../meta-app-setup.md#bước-8-app-review-và-mở-cho-người-thật).

## Nguồn

- [Customize a Meta app with the Manage everything on your Page use case](https://developers.facebook.com/documentation/pages-api/create-an-app)
- [Create an app](https://developers.facebook.com/documentation/development/create-an-app)
- [Use cases ↔ permissions](https://developers.facebook.com/documentation/development/create-an-app/use-cases-permission-mapping)
