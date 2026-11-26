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

Hiện tại (2026-11-19, T25): `/publishing` là một trang calendar. Ô "n Trang đã liên kết" trên header mở modal **Quản lý liên kết** (`LinkModal` → `LinkPanel`): danh sách nick Facebook, Page của từng nick, nút Liên kết / Liên kết thêm / Gỡ Page / Huỷ liên kết. Chưa liên kết → thẻ nổi "Liên kết Facebook" góc phải dưới. Quay về từ Facebook → báo kết quả và mở modal liên kết.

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
                               1. Kiểm tra state: có, còn hạn, chưa dùng (claim_link_session)
                               2. code (+ PKCE verifier) → user token ngắn hạn
                               3. Đổi sang user token dài hạn (~60 ngày)
                               4. Kiểm đủ 3 quyền Page, thiếu → missing_permission
                               5. GET /me → id, name
                               6. GET /me/accounts → mỗi Page có page token + tasks
                               7. save_link: mã hoá + lưu token, đồng bộ Page (K1–K3)
  ← redirect /publishing?facebook=connected   (hoặc ?facebook_error=<mã>)
Báo kết quả, mở modal Quản lý liên kết
```

**Vì sao `connect` là POST trả URL, không phải link thẳng:** trang Facebook là chuyển hẳn trang (full redirect), trình duyệt không gửi kèm header `Authorization: Bearer` được. Nên FE gọi API (có JWT) để backend biết user nào, nhận URL rồi mới chuyển trang. `state` ghi lại `user_id`, callback dựa vào `state` để biết gắn token cho ai.

**Chống giả mạo callback:**
- `state` ngẫu nhiên, dùng 1 lần, hết hạn 10 phút. Lưu ở `oauth_sessions` (`provider="facebook_link"`, `user_id`, `code_verifier`). Mỗi lần bấm liên kết tạo 1 dòng mới; đánh dấu đã dùng bằng 1 câu UPDATE có điều kiện nên 2 callback cùng state chỉ 1 cái chạy.
- PKCE (`code_challenge` S256): có, Facebook Login for Business hỗ trợ.
- ~~Cookie gắn trình duyệt~~: **bỏ** (user 2026-11-16). Đánh đổi đã biết: ai mở link Facebook do người khác tạo rồi cấp quyền thì Page của họ vào tài khoản 4KStudio của người tạo link.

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

Hệ thống **không kiểm token trước**, chỉ biết khi đăng bài bị lỗi (code: `publish._fail_from_graph` → `link.mark_needs_reconnect`):

| Lúc | Xảy ra gì |
|---|---|
| Bài đang đăng bị lỗi token / quyền | Bài `failed` (`facebook_token` / `facebook_permission`), hoàn credit, email. **Chỉ Page** chuyển `needs_reconnect`, `social_connections` giữ nguyên |
| Tạo bài mới / sửa bài hẹn sang Page `needs_reconnect` | `409 page_needs_reconnect`, không tạo bài, không giữ credit |
| Bài đã hẹn trên Page đó | **Không huỷ ngay**. Đến giờ: `failed` `page_needs_reconnect` (không gọi Facebook), hoàn credit, email |
| Liên kết lại trước giờ hẹn | `save_link` cập nhật đúng dòng Page (cùng `id`): token mới, `active` → bài hẹn đăng bình thường |

Khác với gỡ Page / huỷ liên kết: hai việc đó huỷ bài hẹn ngay (`cancelled`, `page_unlinked`, hoàn credit, không email).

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
| Người dùng bấm **"Huỷ liên kết"** trong 4KStudio (mọi nick, hoặc 1 nick) | Gọi `DELETE /{fb-user-id}/permissions` để thu hồi quyền phía Facebook (bỏ qua nếu user 4KStudio khác còn dùng cùng nick), huỷ các bài hẹn giờ chưa đăng (hoàn credit), xoá dòng nick + Page. Bài đã đăng giữ lại (`social_account_id` = NULL) |
| Người dùng **gỡ 1 Page** trong 4KStudio | Huỷ bài hẹn của Page (hoàn credit), xoá dòng Page. Không thu hồi gì phía Facebook (quyền cấp theo nick); liên kết lại mà Page còn được tick thì Page quay lại và nhận lại bài cũ |
| Người dùng gỡ app trong Facebook | Facebook gọi **Deauthorize callback** → đánh dấu `revoked`, xoá token |
| Người dùng yêu cầu xoá dữ liệu trong Facebook | Facebook gọi **Data Deletion callback** (có `signed_request`, xác thực bằng App Secret) → xoá dữ liệu Facebook của người đó → trả `{url, confirmation_code}` để họ tra cứu |

Data Deletion callback là **bắt buộc** trước khi chuyển app sang Live.

---

## 5. Dữ liệu

**`social_connections`**: mỗi tài khoản mạng xã hội đã liên kết, hiện chỉ có Facebook (đổi tên từ `facebook_connections` ngày 2026-11-16, commit `c76713f0`)

| Cột | Ý nghĩa |
|---|---|
| `user_id` | Người dùng 4KStudio. **Unique (`user_id`, `platform`, `remote_user_id`)**: nhiều nick, mỗi nick 1 dòng (K1 mới, T19) |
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

**State liên kết**: dùng lại bảng `oauth_sessions`, `provider="facebook_link"`, có `user_id`, `code_verifier`, `expires_at`, `consumed_at`.

**`publish_jobs`** chép sẵn `page_name`, `page_remote_id` của Page lúc đăng, để bài vẫn hiện khi Page bị gỡ và tự gắn lại khi chính user đó liên kết lại Page (`_reattach_posts`).

---

## 6. Cần chốt

✅ Đã chốt (2026-11-11).

**K1. ~~Mỗi người dùng 4KStudio chỉ liên kết 1 tài khoản Facebook~~ → đổi 2026-11-16 (T19): liên kết được nhiều tài khoản Facebook.**
- Liên kết lại **cùng** tài khoản Facebook → **cập nhật** đúng dòng cũ (token, quyền, `active`), đồng bộ lại danh sách Page. Không tạo dòng mới.
- Liên kết tài khoản Facebook **khác** → **thêm** 1 dòng `social_connections`, tài khoản cũ giữ nguyên.
- Một Page mà 2 nick của cùng user đều quản lý chỉ có 1 dòng, chuyển sang nick liên kết sau cùng.
- 2 user 4KStudio dùng chung 1 nick được (Page khác nhau). Huỷ liên kết của một người không thu hồi quyền Facebook khi người kia còn dùng nick đó.

**K2. Lấy tất cả Page đã cấp quyền.**
- Lưu toàn bộ Page người dùng đã đồng ý trong hộp thoại Facebook **và có task `CREATE_CONTENT`**, không bắt chọn lại.
- Page có trong lần liên kết trước nhưng không còn trong lần này (người dùng bỏ tick, mất quyền admin) → đánh dấu `revoked`, xoá token, huỷ bài hẹn của Page đó (hoàn credit).

**K3. 1 Fanpage chỉ thuộc về 1 tài khoản 4KStudio.**
- Page A đã liên kết với User X, User Y liên kết Page A → **báo lỗi**: "Fanpage này đã được liên kết với một tài khoản khác trong hệ thống". Không ghi đè sở hữu.
- DB: unique (`platform`, `remote_id`) trong `social_accounts`.
- Chi tiết cần xác nhận khi code (đề xuất):
  - Một lần liên kết có nhiều Page, chỉ vài Page bị trùng → **vẫn lưu các Page còn lại**, báo tên các Page bị trùng.
  - **Mọi** Page chọn đều đã có chủ → không ghi gì (kể cả nick), báo `pages_taken` kèm email chủ Page đã che (`******abc@mail.com`).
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
- [x] FE `/publishing`: nút Liên kết / Liên kết lại / Huỷ liên kết, danh sách Page, thông báo lỗi (T25d: chuyển vào modal Quản lý liên kết)
- [x] Docs ops: `docs/ops/facebook-publishing.md`
