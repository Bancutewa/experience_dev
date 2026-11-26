# T02: BE: config + mã hoá token + gọi Graph API

> Plan: [02 §3.3](../02-lien-ket-facebook.md#33-lưu-token-an-toàn). Phụ thuộc: T00.

**Mục tiêu:** có 3 mảnh nhỏ dùng chung cho các task sau. Chưa có API, chưa có bảng.

**File:** `backend/app/core/config.py`, `backend/.env.example`, `backend/app/services/social_token_crypto.py` (mới), `backend/app/services/facebook_graph.py` (mới), `backend/tests/test_facebook_graph.py` (mới)

## Checklist

### Config (`config.py`, dưới khối Google OAuth)
- [x] Đọc `FACEBOOK_APP_ID`, `FACEBOOK_APP_SECRET`, `FACEBOOK_REDIRECT_URI`, `FACEBOOK_GRAPH_VERSION` (mặc định `v26.0`), `FACEBOOK_CONFIG_ID`
- [x] Thiếu biến → tính năng tắt: `facebook_graph.is_configured()` (không crash lúc khởi động)
- [x] Thêm khối Facebook vào `backend/.env.example`. **Không** đụng `backend/.env`
- [x] ~~`SOCIAL_TOKEN_ENCRYPTION_KEY`~~: bỏ, dùng key sinh từ `JWT_SECRET` (xem README, quyết định 2026-11-11)

### Mã hoá token (`social_token_crypto.py`)
- [x] `encrypt_token` / `decrypt_token` bằng Fernet, key = `urlsafe_b64(sha256("social-token:" + JWT_SECRET))`
- [x] Giải mã lỗi → `SocialTokenCryptoError`, message không chứa token

### Gọi Graph API (`facebook_graph.py`, dựa trên code cũ `4dddc1b7`)
- [x] Mọi call có token đều gửi `appsecret_proof = HMAC-SHA256(token, app_secret)`
- [x] `exchange_code(code, code_verifier=None)`, `exchange_long_lived(token) -> (token, expires_in)`, `get_me`, `get_pages` (đi theo cursor phân trang, không sót Page → K2), `revoke_permissions`
- [x] `FacebookGraphError(kind, code)`: `190` → `token`; `10`, `200–299` → `permission`; còn lại → `other`
- [x] Lỗi mạng raise `from None` (exception của `requests` có thể chứa URL kèm token)

## Test (`tests/test_facebook_graph.py`, 16 test)
- [x] encrypt → decrypt đúng; ciphertext không chứa token; đổi `JWT_SECRET` → lỗi
- [x] `appsecret_proof` khớp giá trị HMAC tính sẵn
- [x] `is_configured` cần đủ 4 biến
- [x] call có `appsecret_proof`; đổi code → token ngắn → token dài; `get_pages` đi 2 trang; revoke dùng DELETE
- [x] Mã lỗi 190 / 10 / 200 / 299 / 100 / 4 → đúng `kind`, message không chứa token
- [x] Lỗi mạng + body không phải JSON → `other`, không giữ exception gốc

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_facebook_graph.py
```

## Kết quả (2026-11-11)
- `test_facebook_graph.py`: **16 passed**.
- Full suite so với baseline: không regression (chi tiết lần chạy ở T03, có 3 test fail sẵn baseline bỏ sót).

## Xong khi
Test pass, không test baseline nào fail thêm.
