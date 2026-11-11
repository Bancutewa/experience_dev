# T02: BE: config + mã hoá token + gọi Graph API

> Plan: [02 §3.3](../02-lien-ket-facebook.md#33-lưu-token-an-toàn). Phụ thuộc: T00.

**Mục tiêu:** có 3 mảnh nhỏ dùng chung cho các task sau. Chưa có API, chưa có bảng.

**File:** `backend/app/core/config.py`, file mới cho crypto + graph (VD `backend/app/services/facebook/`), test trong `backend/tests/`

## Checklist

### Config (`config.py`, cạnh `google_client_id` ~dòng 580)
- [ ] Đọc `FACEBOOK_APP_ID`, `FACEBOOK_APP_SECRET`, `FACEBOOK_REDIRECT_URI`, `FACEBOOK_GRAPH_VERSION` (mặc định `v26.0`), `FACEBOOK_CONFIG_ID`, `SOCIAL_TOKEN_ENCRYPTION_KEY`
- [ ] Thiếu biến → tính năng tắt (không làm crash app lúc khởi động)
- [ ] Thêm biến vào `.env.example` (nếu repo có). **Không** commit `backend/.env`
- [ ] Sinh `SOCIAL_TOKEN_ENCRYPTION_KEY` cho `.env` local bằng `Fernet.generate_key()`

### Mã hoá token
- [ ] `encrypt_token(str) -> str`, `decrypt_token(str) -> str` bằng Fernet (`cryptography` đã có trong lock)
- [ ] Không log token, không đưa token vào message exception

### Gọi Graph API (tham khảo `git show 4dddc1b7:backend/app/services/oauth/providers/facebook.py`)
- [ ] Hàm gọi Graph kèm `appsecret_proof = HMAC-SHA256(token, app_secret)`
- [ ] Các hàm: đổi `code` → token ngắn, đổi sang token dài, `GET /me?fields=id,name`, `GET /me/accounts?fields=id,name,picture,access_token,tasks`, `DELETE /{id}/permissions`
- [ ] Map lỗi: mã `190` → token hỏng; `200`, `10` → thiếu quyền; còn lại → lỗi chung. Một exception class có field `kind` là đủ.

## Test
- [ ] encrypt → decrypt ra đúng chuỗi; sai key → lỗi
- [ ] `appsecret_proof` khớp giá trị tính tay
- [ ] Graph trả lỗi 190 / 200 / khác → đúng `kind` (mock HTTP)

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_facebook_graph.py
```

## Xong khi
Test pass, không test baseline nào fail thêm.
