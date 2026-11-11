# T05: BE: danh sách Page + huỷ liên kết

> Plan: [02 §4](../02-lien-ket-facebook.md#4-huỷ-liên-kết--xoá-dữ-liệu). Phụ thuộc: T04.

**File:** cùng router T04.

## Checklist

### `GET /api/integrations/facebook` (cần JWT)
- [ ] Trả `{ connected, name, status, pages: [{id, name, avatar_url, status}] }`
- [ ] **Không** trả token
- [ ] Chưa liên kết → `{ connected: false, pages: [] }`

### `DELETE /api/integrations/facebook` (cần JWT)
- [ ] Gọi `DELETE /{fb-user-id}/permissions` (lỗi → vẫn xoá phía mình, chỉ log)
- [ ] Xoá connection + Page (Page được "nhả" cho user khác theo K3)
- [ ] Huỷ bài hẹn giờ: **chưa có bảng** → để lại, làm ở T12

### Đánh dấu `needs_reconnect`
- [ ] Hàm dùng chung: Graph trả lỗi token/quyền → set `status = needs_reconnect` cho connection/Page (T10 sẽ gọi)

## Test
- [ ] GET khi chưa / đã liên kết; response không có token
- [ ] DELETE xoá sạch; Facebook lỗi vẫn xoá
- [ ] User A không thấy/xoá được của user B

## Verify
`pytest -q tests/test_facebook_link_api.py`

## Xong khi
Test pass.
