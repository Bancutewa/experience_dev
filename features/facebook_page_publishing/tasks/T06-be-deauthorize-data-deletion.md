# T06: BE: Deauthorize + Data Deletion callback

> Plan: [02 §4](../02-lien-ket-facebook.md#4-huỷ-liên-kết--xoá-dữ-liệu). Phụ thuộc: T03. **Bắt buộc trước khi Live.**

**File:**
- `backend/app/services/facebook_graph.py`: `parse_signed_request` (giao thức Facebook, không đụng DB)
- `backend/app/services/facebook_link.py`: `deauthorize`, `delete_facebook_data`
- `backend/app/api/integrations_facebook.py`: 3 route
- `backend/tests/test_facebook_callbacks.py` (mới, 17 test)

## Quyết định (2026-11-12)
- **Không lưu `confirmation_code` vào bảng.** Xoá chạy ngay trong callback, nên khi Facebook nhận code thì đã xoá xong. Trang status trả `deleted` cho mọi code. Code được ghi log (`facebook data deletion done confirmation_code=...`) để tra khi cần.
- `remote_user_id` (ID Facebook) không unique (2 user 4KStudio có thể liên kết cùng 1 nick FB) → xử lý **mọi** connection khớp.
- Thiếu `FACEBOOK_APP_SECRET` → từ chối mọi `signed_request` (khoá rỗng thì ai cũng ký giả được).

## Checklist
- [x] `parse_signed_request`: tách `sig.payload`, base64url decode, so HMAC-SHA256 với App Secret (`compare_digest`), `algorithm` phải `HMAC-SHA256`. Sai → `None` → route trả 400 `invalid_signed_request`
- [x] `POST /api/integrations/facebook/deauthorize` (form `signed_request`): connection → `revoked`, xoá user token; Page → `revoked`, xoá Page token. **Giữ dòng** (user thấy "cần liên kết lại")
- [x] `POST /api/integrations/facebook/data-deletion`: xoá connection (Page xoá theo cascade) → `{ url, confirmation_code }`
- [x] `GET /api/integrations/facebook/data-deletion/status?code=` → `{ confirmation_code, status: "deleted" }`
- [x] Không cần JWT; user không tồn tại vẫn trả giống hệt (không lộ có tài khoản hay không)

## Test (`tests/test_facebook_callbacks.py`, 17 test)
- [x] `signed_request` đúng → parse; rỗng / sai format / sai chữ ký / sai `algorithm` / payload bị tráo / thiếu secret → `None`
- [x] Deauthorize: đúng → revoked + xoá token, giữ dòng; sai chữ ký / thiếu body → 400, không đổi gì
- [x] Data deletion: xoá mọi link của nick FB đó, user khác giữ nguyên; URL status đúng; user không tồn tại vẫn 200 + code; sai chữ ký → 400
- [x] Trang status trả `deleted`

## Verify
- [x] `pytest -q tests/test_facebook_callbacks.py tests/test_facebook_link_api.py tests/test_facebook_graph.py tests/test_api_import_boundaries.py tests/test_oauth.py` → 110 passed, 2 fail có sẵn trong `test_oauth.py` (baseline)
- [ ] Điền 2 URL vào Meta App khi có domain prod ([01 §5.1](../01-cai-dat-meta-app.md#51-settings)). Local không test thật được vì Facebook cần URL public.

## Xong khi
Test pass. Điền URL khi deploy (T08 nhắc lại).
