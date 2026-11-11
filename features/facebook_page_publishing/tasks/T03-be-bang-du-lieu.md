# T03: BE: model + migration

> Plan: [02 §5](../02-lien-ket-facebook.md#5-dữ-liệu). Phụ thuộc: T02.

**Mục tiêu:** tạo 2 bảng lưu liên kết và Page lâu dài, áp đặt ràng buộc K1 và K3 ngay ở tầng Database.

---

### 💡 Lưu ý cốt lõi: Phân định bảng tạm thời vs Bảng lâu dài
- **`oauth_sessions` (có sẵn):** Chỉ là "vé giữ xe" tạm thời chứa `state` ngẫu nhiên trong 10 phút để đối soát bảo mật khi user bấm liên kết. Bảng này bị cronjob dọn sạch sau 24h nên **tuyệt đối không lưu token vào đây**.
- **`facebook_connections` (mới):** Lưu nick Facebook cá nhân của user (1 user ↔ 1 nick, **K1**), chứa User token dài hạn (~60 ngày).
- **`social_accounts` (mới):** Lưu các Page đích để đăng video. Một connection có thể có nhiều Page. Đặt **UNIQUE (`platform`, `remote_id`)** để 1 Page không bị 2 user cùng liên kết (**K3**), chứa Page token (`Expires: Never`) đã mã hóa dùng cho GĐ2.

---

**File:** `backend/app/models/` (file mới, VD `social.py`), `backend/migrations/versions/` (migration mới), test

## Checklist

### `facebook_connections`
- [ ] `user_id` (FK users, **unique** → K1), `facebook_user_id`, `name`
- [ ] `user_token_encrypted`, `user_token_expires_at`, `granted_scopes`
- [ ] `status` (`active` / `needs_reconnect` / `revoked`), `connected_at`, `updated_at`

### `social_accounts`
- [ ] `user_id`, `connection_id` (FK, xoá connection thì xoá theo)
- [ ] `platform` (`facebook_page`), `remote_id`, `name`, `avatar_url`
- [ ] `access_token_encrypted`, `status`, `created_at`, `updated_at`
- [ ] **Unique (`platform`, `remote_id`)** → K3

### State liên kết
- [ ] Chốt: dùng lại `oauth_sessions` (`backend/app/models/oauth.py`) với `provider = "facebook_link"` → **không đổi schema**. Nếu T01 thấy cần thêm cột thì ghi lại ở đây.

### Migration
- [ ] 1 migration tạo 2 bảng, có `downgrade`
- [ ] Import model vào chỗ alembic đang gom metadata

## Test
- [ ] 2 connection cùng `user_id` → lỗi unique
- [ ] 2 social_account cùng `(platform, remote_id)` → lỗi unique
- [ ] Xoá connection → social_accounts của nó bị xoá

## Verify
```bash
cd backend && .venv/Scripts/python -m alembic upgrade head && .venv/Scripts/python -m alembic downgrade -1 && .venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m pytest -q tests/test_social_models.py
```

## Xong khi
Upgrade/downgrade chạy sạch, test pass.
