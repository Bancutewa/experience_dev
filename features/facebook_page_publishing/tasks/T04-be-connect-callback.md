# T04: BE: `connect` + `callback`

> Plan: [02 §2](../02-lien-ket-facebook.md#2-luồng), [§6 K1–K3](../02-lien-ket-facebook.md#6-cần-chốt). Phụ thuộc: T01, T03.

**Mục tiêu:** người dùng đã đăng nhập bấm liên kết → quay về `/publishing` với Page đã lưu.

**File:** router mới `backend/app/api/integrations_facebook.py` (đăng ký trong `main.py`), service trong `backend/app/services/facebook/`. Mẫu: `oauth_start` / `oauth_callback` trong `backend/app/api/auth.py` (~dòng 634, 706).

## Checklist

### `POST /api/integrations/facebook/connect` (cần JWT)
- [ ] Tạo `oauth_sessions` (`provider="facebook_link"`, `user_id`, `state` ngẫu nhiên, hết hạn 10 phút, PKCE nếu T01 xác nhận được)
- [ ] Set cookie gắn trình duyệt (dùng lại `_set_oauth_cookie`), lưu hash vào `browser_binding_hash`
- [ ] Trả `{ authorize_url }` có `client_id`, `redirect_uri`, `config_id`, `response_type=code`, `state`

### `GET /api/integrations/facebook/callback?code&state`
- [ ] Kiểm tra state: tồn tại, chưa hết hạn, chưa dùng, khớp cookie → đánh dấu `consumed_at`
- [ ] Người dùng bấm huỷ trên Facebook (`error=...`) → redirect `?facebook_error=cancelled`
- [ ] `code` → token ngắn → token dài → `/me` → `/me/accounts`
- [ ] **K1:** chưa có connection → tạo. Cùng `facebook_user_id` → cập nhật token. Khác → thu hồi quyền tài khoản cũ (lỗi thì bỏ qua, chỉ log), xoá connection cũ + Page cũ, tạo mới
- [ ] **K2:** chỉ giữ Page có `CREATE_CONTENT`. Page cũ không còn trong danh sách → `revoked`
- [ ] **K3:** Page đã thuộc user khác → bỏ qua Page đó, gom tên lại. Các Page khác vẫn lưu
- [ ] Mã hoá token trước khi lưu
- [ ] Redirect `/publishing?facebook=connected` (kèm số Page bị trùng nếu có) hoặc `?facebook_error=<mã>`
- [ ] Không ghi token ra log

## Test (mock Graph)
- [ ] Luồng thành công: tạo connection + Page, token trong DB đã mã hoá
- [ ] State sai / hết hạn / đã dùng / sai cookie → `facebook_error`
- [ ] K1: liên kết lại cùng tài khoản → cập nhật; tài khoản khác → thay thế
- [ ] K2: Page không có `CREATE_CONTENT` bị bỏ; Page biến mất → `revoked`
- [ ] K3: 1 Page trùng user khác → không ghi đè, Page khác vẫn lưu
- [ ] `connect` không có JWT → 401

## Verify
- [ ] `pytest -q tests/test_facebook_link_api.py`
- [ ] Thử thật: gọi `connect` có JWT → mở URL → đồng ý → thấy dòng trong DB

## Xong khi
Test pass + liên kết thật được với Page test.
