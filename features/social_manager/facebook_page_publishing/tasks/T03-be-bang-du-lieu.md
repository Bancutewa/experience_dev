# T03: BE: model + migration

> Plan: [02 §5](../02-lien-ket-facebook.md#5-dữ-liệu). Phụ thuộc: T02.

> **Cập nhật:** bảng `facebook_connections` đã đổi tên thành `social_connections` ngày 2026-11-16, commit `c76713f0`: thêm cột `platform` (`facebook`), `facebook_user_id` → `remote_user_id`, unique `user_id` → (`user_id`, `platform`). Migration của nhánh đã gộp thành `202611110000_facebook_page_publishing.py`.

**Mục tiêu:** tạo 2 bảng lưu liên kết và Page lâu dài, áp đặt ràng buộc K1 và K3 ngay ở tầng Database.

---

### 💡 Lưu ý cốt lõi: Phân định bảng tạm thời vs Bảng lâu dài
- **`oauth_sessions` (có sẵn):** Chỉ là "vé giữ xe" tạm thời chứa `state` ngẫu nhiên trong 10 phút để đối soát bảo mật khi user bấm liên kết. Bảng này bị cronjob dọn sạch sau 24h nên **tuyệt đối không lưu token vào đây**.
- **`facebook_connections` (mới):** Lưu nick Facebook cá nhân của user (1 user ↔ 1 nick, **K1**), chứa User token dài hạn (~60 ngày).
- **`social_accounts` (mới):** Lưu các Page đích để đăng video. Một connection có thể có nhiều Page. Đặt **UNIQUE (`platform`, `remote_id`)** để 1 Page không bị 2 user cùng liên kết (**K3**), chứa Page token (`Expires: Never`) đã mã hóa dùng cho GĐ2.

---

**File:** `backend/app/models/social.py` (mới), `backend/app/models/registry.py` (thêm `social`), `backend/migrations/versions/202611110000_facebook_page_links.py` (mới), `backend/tests/test_social_models.py` (mới), `backend/tests/test_download_identity_model.py` (sửa số head ghi cứng)

## Checklist

### `facebook_connections`
- [x] `user_id` (FK users, xoá user thì xoá theo, **unique** → K1), `facebook_user_id` (index), `name`
- [x] `user_token_encrypted` (nullable: deauthorize xoá token nhưng giữ dòng), `user_token_expires_at`, `granted_scopes` (JSON list)
- [x] `status` (`active` / `needs_reconnect` / `revoked`), `connected_at`, `updated_at`

### `social_accounts`
- [x] `user_id`, `connection_id` (FK, xoá connection/user thì xoá theo)
- [x] `platform` (`facebook_page`), `remote_id`, `name`, `avatar_url`
- [x] `access_token_encrypted` (nullable), `status`, `created_at`, `updated_at`
- [x] **Unique (`platform`, `remote_id`)** → K3

### State liên kết
- [x] Dùng lại `oauth_sessions` với `provider = "facebook_link"` → **không đổi schema**

### Migration
- [x] 1 migration tạo 2 bảng, có `downgrade` (revision `202611110000`, revises `202610290300`)
- [x] Thêm `social` vào `app/models/registry.py`
- [x] Sửa `test_alembic_has_one_head` sang head mới (test ghi cứng head, migration nào cũng phải sửa)
- [x] Chạy migration trên **DB dev** (user chạy, head `202611110000`)

## Test (`tests/test_social_models.py`, 4 test)
- [x] Giá trị mặc định (`active`, `[]`, thời gian)
- [x] 2 connection cùng `user_id` → lỗi unique
- [x] 2 social_account cùng `(platform, remote_id)` → lỗi unique
- [x] Xoá connection → social_accounts của nó bị xoá

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_social_models.py tests/test_alembic_migrations.py tests/test_download_identity_model.py
```
`test_alembic_migrations` chạy `alembic upgrade head` thật trên schema tạm rồi so với model, nên thay cho bước upgrade/downgrade tay.

## Kết quả (2026-11-11) ✅
- `test_social_models` + `test_alembic_migrations` + `test_facebook_graph`: **33 passed**. `test_download_identity_model`: **4 passed**.
- Full suite: 48 failed + 30 errors (baseline 40 + 1). Chạy lại tuần tự các file có lỗi mới: 314 passed, còn 3 fail (`test_source_promote::test_publish_failure_...`, `test_studio_operations_api::test_create_translate_automation_plan_...`, `test_xiaohongshu_proxy::test_admin_lists_the_xiaohongshu_pool`). **Bỏ code T03 ra vẫn fail** → có sẵn, baseline bỏ sót do chạy song song. Còn lại là nhiễu do thứ tự chạy `-n auto`.

## Xong khi
Test pass, không regression, DB dev đã migrate.
