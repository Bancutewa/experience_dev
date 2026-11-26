# T04: BE: `connect` + `callback`

> Plan: [02 §2](../02-lien-ket-facebook.md#2-luồng), [§6 K1–K3](../02-lien-ket-facebook.md#6-cần-chốt). Phụ thuộc: T01, T03.

**Mục tiêu:** người dùng đã đăng nhập bấm liên kết → quay về `/publishing` với Page đã lưu.

**File:**
- `backend/app/api/integrations_facebook.py` (mới): router mỏng, đăng ký trong `main.py`
- `backend/app/services/facebook_link.py` (mới): state, đổi token, luật K1–K3
- `backend/app/services/facebook_graph.py`: thêm `get_granted_permissions` (`/me/permissions`)
- `backend/app/api/auth.py`: chặn state không phải provider đăng nhập (1 dòng)
- Test: `tests/test_facebook_link_api.py` (mới), `tests/test_facebook_graph.py` (+1)

## Quyết định (2026-11-11)
- Thiếu quyền `pages_show_list` / `pages_read_engagement` / `pages_manage_posts` → báo `missing_permission`, **không lưu gì**.
- PKCE: luôn gửi `code_challenge` + `code_verifier`. Nếu thử thật Facebook báo lỗi thì bỏ.
- Callback Google (`/api/auth/oauth-callback`) từ chối session có `provider` không phải provider đăng nhập → state `facebook_link` (có `user_id`) không bao giờ cấp vé đăng nhập.
- Cookie riêng `fb_link_browser`, path `/api/integrations/facebook` (tách khỏi cookie Google).

## Checklist

### `POST /api/integrations/facebook/connect` (cần JWT)
- [x] Chưa cấu hình → 503 `not_configured`
- [x] Dọn `oauth_sessions` cũ, tạo dòng `provider="facebook_link"`, `user_id`, `state`, PKCE verifier, hết hạn 10 phút
- [x] Set cookie `fb_link_browser` (HttpOnly, SameSite=Lax), lưu hash vào `browser_binding_hash`
- [x] Trả `{ authorize_url }`: `client_id`, `redirect_uri`, `config_id`, `response_type=code`, `state`, `code_challenge` (S256)

### `GET /api/integrations/facebook/callback`
- [x] `error=access_denied` → `?facebook_error=cancelled`; lỗi khác → `failed`
- [x] State: đúng provider, còn hạn, chưa dùng, khớp cookie → đánh dấu dùng **trước** khi gọi Facebook (update có điều kiện, chống 2 callback cùng lúc). Sai → `invalid_state`
- [x] `code` → token ngắn → token dài → `/me/permissions` (thiếu quyền → `missing_permission`) → `/me` → `/me/accounts`
- [x] **K1:** chưa có → tạo; cùng tài khoản → cập nhật; khác → thu hồi tài khoản cũ (lỗi bỏ qua, chỉ log), xoá cũ + Page cũ, tạo mới
- [x] **K2:** chỉ lưu Page có `CREATE_CONTENT`; Page cũ không còn → `revoked`, xoá token
- [x] **K3:** Page của user khác → bỏ qua, đếm. Page khác vẫn lưu. Trùng lúc commit (race) → `failed`
- [x] Mã hoá token trước khi lưu
- [x] Redirect `{APP_PUBLIC_URL}/publishing?facebook=connected[&conflicts=n]` hoặc `?facebook_error=<mã>`, xoá cookie
- [x] Log chỉ ghi `kind`/`code` lỗi Graph, không ghi token

**Mã lỗi gửi về SPA (T07 dùng):** `cancelled`, `invalid_state`, `missing_permission`, `pages_taken` (kèm `owner` = email chủ Page đã che), `failed`.

### Bổ sung 2026-11-12 (sau thử thật K3, user chốt cách C)
- [x] Mọi Page đăng được đều thuộc user khác → `pages_taken`. Kiểm **trước** mọi thao tác ghi / thu hồi: không tạo connection rỗng, giữ liên kết cũ của user
- [x] `owner` = `mask_email`: `******` + 3 ký tự cuối + `@domain`. Email đầy đủ không rời server
- [x] `_revoke_quietly` bỏ qua khi còn connection khác cùng `remote_user_id` (ID Facebook) (huỷ liên kết / K1 thay nick không làm hỏng liên kết của user khác dùng chung nick)
- [x] Test +8: `pages_taken` qua API, giữ liên kết cũ, không có Page đăng được ≠ `pages_taken`, `mask_email` (4 case), huỷ liên kết nick dùng chung. BE 118 passed + 2 fail baseline `test_oauth.py`

## Test (`tests/test_facebook_link_api.py`, 21 test, mock Graph)
- [x] `connect`: không JWT → 401; chưa cấu hình → 503; URL đủ tham số, cookie đúng path, session đúng provider/user
- [x] Luồng thành công: connection + Page lưu đúng, token mã hoá, Page không có `CREATE_CONTENT` bị bỏ, session đã dùng
- [x] State dùng lần 2 / thiếu cookie / sai cookie / hết hạn / state Google → `invalid_state`, không gọi Facebook
- [x] State `facebook_link` gửi vào callback Google → `oauth_failed` (không cấp vé đăng nhập)
- [x] Huỷ / lỗi Facebook, thiếu quyền (không lưu gì), lỗi Graph → `failed`
- [x] K1 cùng tài khoản (giữ id, đổi token), K1 khác tài khoản (thu hồi + thay), K2 revoked, K3 bỏ qua Page trùng + `conflicts=1`

## Verify
- [x] `pytest -q tests/test_facebook_link_api.py tests/test_facebook_graph.py tests/test_oauth.py tests/test_api_import_boundaries.py` → 83 passed, 2 fail có sẵn trong `test_oauth.py` (baseline)
- [x] Thử thật (2026-11-12): liên kết được, lưu đúng Page đã chọn; luồng PKCE được Facebook chấp nhận

### Thử thật (chưa có UI, gọi bằng Console)
1. Đăng nhập 4KStudio ở `http://localhost:5173`, mở DevTools → Console:
   ```js
   const r = await fetch('/api/integrations/facebook/connect', {method: 'POST', headers: {Authorization: 'Bearer ' + localStorage.getItem('clipflow_access_token')}});
   location.href = (await r.json()).authorize_url;
   ```
2. Đồng ý trên Facebook → về `/publishing?facebook=connected` (trang vẫn là "sắp ra mắt", chỉ xem URL).
3. Kiểm tra DB: `SELECT * FROM social_connections; SELECT id, remote_id, name, status FROM social_accounts;`
4. Nếu về `?facebook_error=failed` → xem log backend dòng `facebook link failed: ... code=...` (nghi PKCE trước).

## Xong khi
Test pass + liên kết thật được với Page test.
