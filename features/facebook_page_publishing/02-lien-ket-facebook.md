# Phần 2: Liên kết Facebook

[← Phần 1: Meta App](01-cai-dat-meta-app.md) · [Tổng quan](README.md) · [Phần 3: Đăng bài →](03-tu-dong-dang-bai.md)

## 1. Mục tiêu

Người dùng **đã đăng nhập 4KStudio** (email hoặc Google) vào trang **Đăng bài** (`/publishing`) → bấm **"Liên kết Facebook"** → Facebook hỏi quyền quản lý Page → đồng ý → quay về 4KStudio, thấy danh sách Page đã liên kết, sẵn sàng đăng bài.

Liên kết **không phải đăng nhập**:

| | Đăng nhập (đã bỏ) | Liên kết (làm) |
|---|---|---|
| Ai bấm | Khách chưa có phiên | Người dùng **đã đăng nhập** |
| Kết quả | Tạo/tìm user, cấp JWT | Gắn token Page vào `user_id` hiện tại |
| Cần email Facebook | Có | **Không** |
| Email trùng, tặng credit, referral | Phải xử lý | **Không liên quan** |
| Quyền xin | `public_profile`, `email` | Quyền Page (xem [01 §4](01-cai-dat-meta-app.md#4-cấu-hình-quyền-permissions)) |

Hiện tại `/publishing` chỉ là trang "sắp ra mắt" (`frontend/src/features/futurePreview/futureCapabilities.ts`). Backend chưa có gì.

---

## 2. Luồng

```
FE /publishing                 Backend                              Facebook
──────────────                 ───────                              ────────
Bấm "Liên kết Facebook"
  POST /api/integrations/facebook/connect   (kèm JWT)
                               Tạo state (gắn user_id, hết hạn 10 phút)
                               ← trả authorize_url
  window.location = authorize_url  ───────────────────────────────→  Hộp thoại xin quyền
                                                                     (chọn Page, đồng ý)
                               GET /api/integrations/facebook/callback?code&state  ←──
                               1. Kiểm tra state: còn hạn, chưa dùng, khớp cookie trình duyệt
                               2. code → user token ngắn hạn
                               3. Đổi sang user token dài hạn (~60 ngày)
                               4. GET /me?fields=id,name
                               5. GET /me/accounts → mỗi Page có page token
                               6. Mã hoá + lưu token, lưu danh sách Page
  ← redirect /publishing?facebook=connected   (hoặc ?facebook_error=<mã>)
Hiện danh sách Page
```

**Vì sao `connect` là POST trả URL, không phải link thẳng:** trang Facebook là chuyển hẳn trang (full redirect), trình duyệt không gửi kèm header `Authorization: Bearer` được. Nên FE gọi API (có JWT) để backend biết user nào, nhận URL rồi mới chuyển trang. `state` ghi lại `user_id`, callback dựa vào `state` để biết gắn token cho ai.

**Chống giả mạo callback:**
- `state` ngẫu nhiên, dùng 1 lần, hết hạn 10 phút.
- Thêm cookie gắn trình duyệt (giống cookie `oauth_browser` của Google login) để kẻ xấu không gửi link callback của họ cho nạn nhân bấm.
- PKCE nếu Facebook Login for Business hỗ trợ 🔍.

URL hộp thoại (Facebook Login for Business dùng `config_id` thay cho `scope` 🔍):
```
https://www.facebook.com/{FACEBOOK_GRAPH_VERSION}/dialog/oauth
  ?client_id={FACEBOOK_APP_ID}
  &redirect_uri={FACEBOOK_REDIRECT_URI}
  &config_id={FACEBOOK_CONFIG_ID}
  &response_type=code
  &state=...
```

---

## 3. Token

### 3.1. Các loại token

| Token | Lấy từ | Hạn | Dùng để |
|---|---|---|---|
| User token ngắn hạn | Đổi `code` ở `/oauth/access_token` | 1–2 giờ | Đổi sang dài hạn ngay, không lưu |
| User token dài hạn | `/oauth/access_token?grant_type=fb_exchange_token` | ~60 ngày | Lấy lại danh sách Page khi cần |
| **Page token** | `/me/accounts` (gọi bằng user token dài hạn) | **Never** (vô thời hạn theo config `Never`) | **Đăng bài** |

### 3.2. Page token vẫn bị vô hiệu khi

- Người dùng đổi mật khẩu Facebook.
- Người dùng gỡ app / thu hồi quyền trong cài đặt Facebook.
- Người dùng không còn là admin/editor của Page.
- Facebook reset vì lý do bảo mật.

→ Gọi Graph API bị lỗi token (mã `190`) hoặc thiếu quyền (mã `200`, `10`) → đánh dấu `needs_reconnect` → UI hiện nút **"Liên kết lại"**.

### 3.3. Lưu token an toàn

- **Mã hoá** token trước khi lưu DB (Fernet của thư viện `cryptography`). Key sinh từ `JWT_SECRET` (không thêm env mới, xem [tasks/README](tasks/README.md#quyết-định-đã-chốt)). Helper: `services/social_token_crypto.py`.
- **Không bao giờ** ghi token ra log, không trả token về FE.
- Mỗi lần gọi Graph API gửi kèm `appsecret_proof` = HMAC-SHA256(token, App Secret) (bật "Require App Secret" ở [01 §6](01-cai-dat-meta-app.md#6-basic-settings--bảo-mật)).

### 3.4. Chỉ giữ Page đăng được

`/me/accounts?fields=id,name,picture,access_token,tasks` trả về `tasks` của người dùng trên từng Page. Chỉ giữ Page có task **`CREATE_CONTENT`** 🔍. Page chỉ có quyền xem thì bỏ qua.

---

## 4. Huỷ liên kết + xoá dữ liệu

| Trường hợp | Xử lý |
|---|---|
| Người dùng bấm **"Huỷ liên kết"** trong 4KStudio | Gọi `DELETE /{fb-user-id}/permissions` để thu hồi quyền phía Facebook, xoá token khỏi DB, huỷ các bài hẹn giờ chưa đăng |
| Người dùng gỡ app trong Facebook | Facebook gọi **Deauthorize callback** → đánh dấu `revoked`, xoá token |
| Người dùng yêu cầu xoá dữ liệu trong Facebook | Facebook gọi **Data Deletion callback** (có `signed_request`, xác thực bằng App Secret) → xoá dữ liệu Facebook của người đó → trả `{url, confirmation_code}` để họ tra cứu |

Data Deletion callback là **bắt buộc** trước khi chuyển app sang Live.

---

## 5. Dữ liệu

**`social_connections`**: mỗi tài khoản mạng xã hội đã liên kết, hiện chỉ có Facebook (đổi tên từ `facebook_connections` ngày 2026-11-16, commit `c76713f0`)

| Cột | Ý nghĩa |
|---|---|
| `user_id` | Người dùng 4KStudio. **Unique (`user_id`, `platform`)**: mỗi nền tảng 1 tài khoản (K1) |
| `platform` | `facebook` (sau này thêm nền tảng khác, ví dụ TikTok, dùng chung bảng) |
| `remote_user_id` | ID tài khoản trên nền tảng. Facebook: app-scoped, khác nhau giữa các Meta App |
| `name` | Tên Facebook, để hiện "Đã liên kết với …" |
| `user_token_encrypted`, `user_token_expires_at` | User token dài hạn đã mã hoá |
| `granted_scopes` | Quyền thực tế người dùng cấp (họ có thể bỏ tick bớt) |
| `status` | `active` / `needs_reconnect` / `revoked` |
| `connected_at`, `updated_at` | |

**`social_accounts`**: các đích đăng bài (Page). Phần 3 tham chiếu bảng này.

| Cột | Ý nghĩa |
|---|---|
| `user_id`, `connection_id` | Thuộc ai, từ lần liên kết nào |
| `platform` | `facebook_page` (sau này có thể thêm `instagram`) |
| `remote_id`, `name`, `avatar_url` | ID, tên, ảnh Page. **Unique (`platform`, `remote_id`)** (K3) |
| `access_token_encrypted` | Page token đã mã hoá |
| `status` | `active` / `needs_reconnect` / `revoked` |

**State liên kết**: dùng lại bảng `oauth_sessions` (thêm cột `purpose`, `user_id`) hoặc tạo bảng nhỏ riêng. Chốt khi code.

---

## 6. Cần chốt

✅ Đã chốt (2026-11-11).

**K1. Mỗi người dùng 4KStudio chỉ liên kết 1 tài khoản Facebook.**
- Liên kết lại **cùng** tài khoản Facebook → cập nhật token, đồng bộ lại danh sách Page.
- Liên kết tài khoản Facebook **khác** → backend thay thế: thu hồi quyền của tài khoản cũ phía Facebook, xoá token + Page cũ, gắn liên kết mới.
- Bài hẹn giờ trên Page cũ không còn trong liên kết mới → huỷ, báo người dùng (làm ở phần 3).

**K2. Lấy tất cả Page đã cấp quyền.**
- Lưu toàn bộ Page người dùng đã đồng ý trong hộp thoại Facebook **và có task `CREATE_CONTENT`**, không bắt chọn lại.
- Page có trong lần liên kết trước nhưng không còn trong lần này (người dùng bỏ tick, mất quyền admin) → đánh dấu `revoked`.

**K3. 1 Fanpage chỉ thuộc về 1 tài khoản 4KStudio.**
- Page A đã liên kết với User X, User Y liên kết Page A → **báo lỗi**: "Fanpage này đã được liên kết với một tài khoản khác trong hệ thống". Không ghi đè sở hữu.
- DB: unique (`platform`, `remote_id`) trong `social_accounts`.
- Chi tiết cần xác nhận khi code (đề xuất):
  - Một lần liên kết có nhiều Page, chỉ vài Page bị trùng → **vẫn lưu các Page còn lại**, báo tên các Page bị trùng.
  - Page chỉ được "nhả" khi User X huỷ liên kết / gỡ app / xoá dữ liệu (xoá dòng). Page của X đang `needs_reconnect` vẫn thuộc X.
- Lý do: tránh 2 người cùng đặt lịch đăng chồng chéo lên 1 Fanpage.

---

## 7. Code cũ có thể tham khảo

Code đăng nhập Facebook đã bỏ (commit `4dddc1b7`, chỉ còn trong `git reflog` khoảng 90 ngày). Xem lại khi cần:

```bash
git show 4dddc1b7:backend/app/services/oauth/providers/facebook.py   # appsecret_proof, gọi Graph, xử lý lỗi
git show 4dddc1b7:backend/app/services/oauth/session.py              # state, PKCE, cookie gắn trình duyệt
```

Luồng đăng nhập Google hiện có (`backend/app/api/auth.py`, `backend/app/services/oauth.py`, `backend/app/models/oauth.py`) là mẫu tốt cho state + cookie + callback.

---

## 8. Checklist phần 2

- [x] Tạo Meta App mới theo [01](01-cai-dat-meta-app.md) (**4kstudio-demo**), cập nhật `backend/.env`
- [x] Chốt K1–K3
- [x] Thử nghiệm tay luồng token ([04](04-thu-nghiem-va-lo-trinh.md#1-thử-nghiệm-tay-trước-khi-code))
- [x] Config: `FACEBOOK_*`, `FACEBOOK_CONFIG_ID` (mã hoá dùng `JWT_SECRET`)
- [x] Helper mã hoá token
- [x] Migration: `social_connections` (trước là `facebook_connections`), `social_accounts`, state liên kết
- [x] API: `connect`, `callback`, `GET` danh sách Page, `DELETE` huỷ liên kết
- [x] Deauthorize + Data Deletion callback (điền URL khi deploy)
- [x] FE `/publishing`: nút Liên kết / Liên kết lại / Huỷ liên kết, danh sách Page, thông báo lỗi
- [x] Docs ops: `docs/ops/facebook-publishing.md`
