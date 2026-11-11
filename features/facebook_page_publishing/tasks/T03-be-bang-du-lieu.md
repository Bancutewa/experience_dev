# T03: BE: model + migration

> Plan: [02 §5](../02-lien-ket-facebook.md#5-dữ-liệu). Phụ thuộc: T02.

**Mục tiêu:** có 2 bảng lưu liên kết và Page, ràng buộc K1 và K3 nằm ở DB.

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
