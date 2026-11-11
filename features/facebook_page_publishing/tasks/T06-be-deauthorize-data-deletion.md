# T06: BE: Deauthorize + Data Deletion callback

> Plan: [02 §4](../02-lien-ket-facebook.md#4-huỷ-liên-kết--xoá-dữ-liệu). Phụ thuộc: T03. **Bắt buộc trước khi Live.**

**File:** cùng router T04.

## Checklist

- [ ] Hàm parse `signed_request`: tách `sig.payload`, base64url decode, so HMAC-SHA256 với App Secret, sai → 400
- [ ] `POST /api/integrations/facebook/deauthorize`: tìm connection theo `facebook_user_id` → `revoked`, xoá token, Page → `revoked`
- [ ] `POST /api/integrations/facebook/data-deletion`: xoá connection + Page của `facebook_user_id` → trả `{ url, confirmation_code }`
- [ ] `url` trỏ trang tra cứu đơn giản (`GET .../data-deletion/status?code=`) trả "đã xoá". Nếu cần lưu code vào bảng thì ghi lại ở đây
- [ ] Endpoint không cần JWT (Facebook gọi), không lộ user có tồn tại hay không

## Test
- [ ] `signed_request` đúng → xử lý; sai chữ ký → 400
- [ ] Không tìm thấy user → vẫn trả 200 + code

## Verify
`pytest -q tests/test_facebook_callbacks.py`

## Xong khi
Test pass. Điền 2 URL vào Meta App khi có domain prod ([01 §5.1](../01-cai-dat-meta-app.md#51-settings)).
