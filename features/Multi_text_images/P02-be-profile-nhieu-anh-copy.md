# P2: Backend: profile lưu nhiều ảnh + copy ảnh sang project

> Plan: §2.1, §5.6. Phụ thuộc: P1.

**Mục tiêu:**
1. Một profile giữ được nhiều ảnh, mỗi ảnh một key riêng, không đè nhau.
2. Project dùng profile (tạo mới **hoặc** chọn profile trong Studio) thì ảnh được **copy** thành asset của project. Sửa hoặc xoá profile không ảnh hưởng project đó.
3. ~~Project cũ đang trỏ vào key profile vẫn render được~~: **bỏ**, xem mục "Đơn giản hoá" và P3.

**File:**
- `backend/app/storage/profile_assets.py`
- `backend/app/api/studio_profiles.py`
- `backend/app/application/studio_profile_apply.py`
- `backend/app/application/studio_operations.py`
- `backend/app/api/projects_studio.py` + `backend/app/models/schemas.py` (endpoint mới, 2.6)
- `docs/api/openapi.json`

## Checklist

### 2.1 Key và URL ảnh profile (`profile_assets.py`)
- [x] Chỉ **một dạng key**: `studio-profiles/{pid}/logo_{token}`, token = `uuid4().hex[:16]` (`new_profile_logo_name`). Không dùng số thứ tự.
- [x] `profile_logo_key(pid, name)`, `profile_logo_url(pid, name)` → `/api/studio-profiles/{pid}/logo/{name}`
- [x] `parse_profile_logo_id(key)`: một regex `studio-profiles/(\d+)/(logo_[0-9a-f]{16})`, khớp thì trả id, không khớp trả `None`. Đây cũng là chốt chặn để đọc/xoá không thoát khỏi prefix.

### 2.2 Route đọc ảnh profile (`api/studio_profiles.py`)
- [x] Chỉ còn `GET /{profile_id}/logo/{name}`: kiểm tra chủ sở hữu; tên không đúng dạng `logo_{token}` → 404; media type đọc từ bytes.
- [x] **Bỏ** route cũ `GET /{profile_id}/logo`.

### 2.3 Lưu profile (`store_profile_logos`)
- [x] Chỉ xét vùng `type == "image"`. Vùng đã là ảnh của **chính profile này** → giữ nguyên; còn lại → đọc bytes từ project nguồn → ghi key mới ngẫu nhiên → gán lại `imageFile`/`imageUrl`.
- [x] **Xoá `_repoint_source_project`**: project nguồn giữ asset của chính nó.
- [x] Dọn ảnh thừa: `delete_unused_profile_logos(pid, previous, current)`, route update gọi **sau khi commit**. Lỗi xoá chỉ log.
- [x] Ảnh đọc không được → giữ tham chiếu cũ + `log.warning` (như cũ).

### 2.4 Copy ảnh khi tạo project
- [x] Helper `copy_profile_logo_to_project(db, project, key) -> (imageFile, imageUrl) | None` ở `profile_assets.py`:
  - kiểm tra profile cùng chủ với project (key là client input);
  - đọc bytes, đoán đuôi (`png`/`jpg`/`webp`);
  - ghi `logo_{token}.{ext}` vào `assets_dir` → `persist_studio_logo_image`;
  - trả `s3:asset:{id}` + `/api/projects/{pid}/assets/s3:asset:{id}`;
  - không bao giờ raise, chỉ flush (caller commit).
- [x] `studio_profile_apply.profile_logo_regions(db, project, raw)`: validate vùng, copy vùng ảnh, **bỏ** vùng ảnh copy không được; vùng chữ giữ nguyên. Dùng chung cho tạo project và endpoint 2.6.
- [x] `apply_profile_layers` dùng hàm trên, `db.commit()` rồi mới `write_logo_regions`.
- [x] Đổi tên `_owned_config` → `owned_profile_config` (endpoint 2.6 dùng lại).

### 2.5 Render (`studio_operations.py`)
- [x] Mọi logo giờ là asset của project, nên **gỡ** phần xử lý key profile ở đường render:
  - `_render_logo_input` chỉ còn `_require_s3_asset`;
  - xoá `_profile_logo_artifact` và nhánh profile trong `_local_logo_assets`;
  - xoá import `StudioProfile` / `profile_assets` không còn dùng.
- [x] Region còn trỏ vào key profile (project cũ) → render báo "Logo image không tồn tại hoặc không thuộc project." (có test).

### 2.6 (THÊM so với plan) Chọn profile trong Studio cũng copy ảnh
**Vì sao:** modal Setting Studio có nút chọn profile cho project **đang mở**. Nút này hiện gán thẳng `config.logo` (key ảnh profile) vào project (`StudioSettingsModal.tsx:261`). Sau P2, sửa profile sẽ xoá ảnh cũ (2.3), nên project đó sẽ mất ảnh.
- [x] Endpoint `POST /api/projects/{project_id}/studio/profile-logos`, body `{"profile_id": int}` (`StudioProfileLogosApply`):
  - kiểm tra project (`get_owned_project`) và profile cùng chủ (profile người khác → 404);
  - `profile_logo_regions` → commit → ghi `logo.json` → trả `{"logoRegions": [...]}`.
- [ ] **FE (P11)**: `applyProfile` gọi endpoint này rồi `updateLogoRegions(response.logoRegions)`. Đã ghi vào P11.

### 2.7 OpenAPI
- [x] `python -m scripts.export_openapi`. Đã trả lại một dòng mô tả không liên quan mà export kéo theo (endpoint voice sample preview).

## Đơn giản hoá sau quyết định bỏ P3 (user, 2026-09-30)
User chọn không tương thích với ảnh profile kiểu cũ (`studio-profiles/{id}/logo`), ưu tiên code dễ đọc. Chi tiết hệ quả ở P3. Đã bỏ:
- [x] hằng `LEGACY_LOGO_NAME`, tham số mặc định key cũ, `profile_logo_name`, `is_profile_logo_name`
- [x] route `GET /{profile_id}/logo`
- [x] nhánh đọc key profile trong `_logo_bytes` (lưu profile từ project còn trỏ key profile)
- [x] ngoại lệ "không xoá key cũ" trong `delete_unused_profile_logos`
- [x] toàn bộ phần render key profile (2.5)

## Test
- [x] `tests/test_studio_profile_logo_assets.py` (viết lại, 20 test):
  - [x] lưu profile → key `logo_{token}` của profile, URL `/logo/{name}`
  - [x] 2 ảnh → 2 object khác nhau
  - [x] vùng chữ không bị upload
  - [x] lưu lại không đổi ảnh → giữ nguyên object
  - [x] đổi 1 ảnh → object mới, object cũ bị xoá, ảnh kia giữ nguyên
  - [x] bỏ ảnh khỏi profile → object bị xoá
  - [x] project nguồn **không** bị trỏ sang key profile
  - [x] tạo project từ profile → ảnh là asset `logo_image` **của project**
  - [x] sửa rồi xoá profile → project vẫn đọc được ảnh, `_render_logo_input` ra asset của project
  - [x] ảnh copy không được bị bỏ, chữ giữ
  - [x] không copy được ảnh của profile người khác
  - [x] endpoint 2.6: copy ảnh + giữ chữ + ghi `logo.json`; profile người khác → 404
  - [x] đọc `/logo/{name}`: đúng owner 200 (`image/png`); profile lạ 404; tên `logo`, tên sai dạng → 404
  - [x] render từ chối region còn trỏ key profile (thông báo lỗi, không crash)
- [x] `tests/test_studio_profiles_api.py`: test "profile người khác" dùng key/URL mới
- [x] `tests/test_s3_durable_artifacts.py`: xoá project nguồn thì object của profile vẫn còn và vẫn copy được sang project sau

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_studio_profile_logo_assets.py tests/test_studio_profiles_api.py tests/test_direct_upload_init.py tests/test_create_project_auto_defaults.py tests/test_studio_render_compute_dispatch.py tests/test_render_logo_asset_name.py tests/test_studio_logo.py tests/test_s3_user_subtitle_logo.py tests/test_s3_asset_id_render_dispatch.py tests/test_s3_durable_artifacts.py tests/test_render_worker_process.py
```
→ **187 passed, 1 failed**. Test fail là `test_s3_asset_id_render_dispatch::test_generate_subtitle_persists_s3_asset_and_survives_local_delete`, **có sẵn trong baseline** (phụ đề, không liên quan).

Full suite BE (chạy một mình): **39 failed + 20 errors** (baseline 50 + 68). Có 18 mục "mới" so với baseline (project_activity_clock, project_analysis, s3_media_access, s3_integrity_policy, sepay_webhook), không liên quan logo. **Chạy riêng: 18/18 pass**, tức là nhiễu do thứ tự chạy.

## Xong khi ✅ (2026-09-30)
Test trên pass. Phần "tạo profile / tạo project / xoá profile" đã được test tự động. Kiểm tra bằng tay trên UI để tới P11/P12.
