# T05: BE: danh sách Page + huỷ liên kết

> Plan: [02 §4](../02-lien-ket-facebook.md#4-huỷ-liên-kết--xoá-dữ-liệu). Phụ thuộc: T04.

**File:** `backend/app/api/integrations_facebook.py` (+2 route), `backend/app/services/facebook_link.py` (+`get_link`, `disconnect`, `mark_needs_reconnect`), `backend/tests/test_facebook_link_api.py` (+10 test)

## Checklist

### `GET /api/integrations/facebook` (cần JWT)
- [x] Trả `{ connected, name, status, pages: [{id, name, avatar_url, status}] }`, Page sắp theo tên. `id` là id nội bộ `social_accounts` (T10 dùng để chọn Page đăng)
- [x] **Không** trả token
- [x] Chưa liên kết → `{ connected: false, name: null, status: null, pages: [] }`
- [x] Page `revoked` / `needs_reconnect` vẫn trả về kèm `status` để FE hiển thị

### `DELETE /api/integrations/facebook` (cần JWT)
- [x] Gọi `DELETE /{fb-user-id}/permissions` (lỗi → vẫn xoá phía mình, chỉ log), dùng lại `_revoke_quietly` của T04
- [x] Xoá connection, Page xoá theo cascade → Page được "nhả" cho user khác (K3)
- [x] Chưa liên kết → vẫn 204 (idempotent)
- [ ] Huỷ bài hẹn giờ: **chưa có bảng** → để lại, làm ở T12

### Đánh dấu `needs_reconnect`
- [x] `mark_needs_reconnect(db, account, exc)`: lỗi Graph `kind` = `token` / `permission` → Page `needs_reconnect`, trả `True`; lỗi khác không đổi. T10 sẽ gọi khi đăng bài lỗi.
- Chỉ đánh dấu **Page** (T10 đăng bằng Page token). Connection không đổi trạng thái; user token chỉ dùng lúc liên kết/huỷ.

## Test (+10 trong `tests/test_facebook_link_api.py`)
- [x] Không JWT → 401 (GET, DELETE)
- [x] GET khi chưa / đã liên kết; response không có token, đúng 4 field mỗi Page
- [x] DELETE thu hồi + xoá sạch, Page được user khác liên kết lại; Facebook lỗi vẫn xoá; chưa liên kết → 204
- [x] User A không thấy / xoá được của user B
- [x] `mark_needs_reconnect`: token / permission → đánh dấu, other → không

## Verify
- [x] `pytest -q tests/test_facebook_link_api.py tests/test_facebook_graph.py tests/test_api_import_boundaries.py tests/test_oauth.py` → 93 passed, 2 fail có sẵn trong `test_oauth.py` (baseline)

## Xong khi
Test pass.
