# P2: Backend: profile lưu nhiều ảnh + copy ảnh sang project mới

> Plan: §2.1, §5.6. Phụ thuộc: P1.

**Mục tiêu:**
1. Một profile giữ được nhiều ảnh, mỗi ảnh một key riêng, không đè nhau.
2. Tạo project từ profile thì ảnh được **copy** thành asset của project. Sửa hoặc xoá profile không ảnh hưởng project đó.
3. Project cũ đang trỏ vào key profile vẫn render được (tới khi P3 chạy xong).

**File:**
- `backend/app/storage/profile_assets.py`
- `backend/app/api/studio_profiles.py`
- `backend/app/application/studio_profile_apply.py`
- `backend/app/application/ancillary_persistence.py`
- `backend/app/application/studio_operations.py`

## Checklist

### 2.1 Key và URL ảnh profile (`profile_assets.py`)
- [ ] Key mới cho từng ảnh: `studio-profiles/{pid}/logo_{token}`, token là hex ngẫu nhiên (vd `uuid4().hex[:16]`). Không dùng số thứ tự.
- [ ] Giữ hằng key cũ `studio-profiles/{pid}/logo` (legacy), **không xoá** ở phase này.
- [ ] `profile_logo_url(pid, name)` → `/api/studio-profiles/{pid}/logo/{name}`. Key cũ vẫn là `/api/studio-profiles/{pid}/logo`.
- [ ] `parse_profile_logo_id` nhận cả 2 dạng:
  - `studio-profiles/{pid}/logo`
  - `studio-profiles/{pid}/logo_{token}` (token chỉ gồm `[0-9a-f]`)
  - dạng khác trả `None` như cũ.
- [ ] Thêm hàm trả về tên object (`logo` hoặc `logo_{token}`) từ key, dùng cho route và tên file stage.

### 2.2 Route đọc ảnh profile (`api/studio_profiles.py:223`)
- [ ] Thêm `GET /{profile_id}/logo/{name}`:
  - `name` phải khớp `logo_[0-9a-f]+`, không thì 404;
  - kiểm tra chủ sở hữu giống route cũ;
  - media type đọc từ bytes (`logo_media_type`).
- [ ] Giữ route cũ `GET /{profile_id}/logo`.

### 2.3 Lưu profile (`store_profile_logos`, `profile_assets.py:146`)
- [ ] Với mỗi vùng ảnh:
  - `imageFile` đã nằm dưới `studio-profiles/{pid}/` của **chính profile này** → giữ nguyên;
  - còn lại → `_logo_bytes` → ghi vào key mới ngẫu nhiên → gán lại `imageFile` / `imageUrl`.
- [ ] Chỉ xét vùng `type == "image"`. Type giờ cố định, nên bỏ lý do "vùng đang hiện chữ vẫn giữ ảnh" ở `_regions_with_image`.
- [ ] **Xoá `_repoint_source_project`** và lời gọi nó. Project nguồn giữ asset của chính nó.
- [ ] Dọn object thừa lúc **cập nhật** profile: key ảnh có trong config cũ mà không còn trong config mới → `storage.delete(key)`.
  - Storage không có hàm liệt kê, nên phải so config cũ với mới. Config cũ đọc từ row trước khi ghi đè.
  - **Không xoá key legacy `…/logo`.**
- [ ] Ảnh đọc không được → giữ tham chiếu cũ + `log.warning` (như hiện tại).

### 2.4 Copy ảnh khi tạo project (`apply_profile_layers`, `studio_profile_apply.py:67`, đoạn logo `:115-126`)
- [ ] Viết helper dùng chung (P3 dùng lại), vd `copy_profile_logo_to_project(db, project_id, reference) -> (image_file, image_url) | None`:
  - [ ] đọc bytes từ storage theo key profile (cả key mới lẫn legacy);
  - [ ] đoán đuôi file từ bytes (`logo_media_type`), vì key không có đuôi;
  - [ ] ghi file tạm `logo_{token}.{ext}` vào `assets_dir` của project;
  - [ ] `persist_studio_logo_image(db, project_id, identity=token, image_path=…, extension=…, local_reference=…)`;
  - [ ] trả về `s3:asset:{id}` và `/api/projects/{pid}/assets/s3:asset:{id}`.
- [ ] Trong `apply_profile_layers`: vùng ảnh có key profile → gọi helper → ghi lại `imageFile`/`imageUrl`, giữ `imageName`, `x/y/scale/opacity/...`.
- [ ] Helper trả `None` (lỗi đọc/ghi) → bỏ vùng đó + `log.warning`, **không raise** (không làm hỏng việc tạo project).
- [ ] Vùng chữ copy thẳng như cũ.
- [ ] Asset row phải được **commit**: `persist_studio_logo_image` chỉ flush (xem comment ở endpoint upload `projects_studio.py:735`).

### 2.5 Render project cũ còn trỏ vào profile (`studio_operations.py`)
- [ ] `_render_logo_input` (`:594`): truyền nguyên key cho `_profile_logo_artifact`, không chỉ `profile_id`.
- [ ] `_profile_logo_artifact` (`:775`):
  - tải đúng key của vùng (không còn cố định `profile_logo_key(pid)`);
  - đặt tên file tạm theo key (`profile_{pid}_{name}`), không dùng chung `profile_{pid}`;
  - giữ check `profile.user_id == project.user_id`.
- [ ] `_local_logo_assets` (`:796`): tên file stage phải là duy nhất theo key. `logo_asset_name` của key legacy luôn ra `logo`. Key mới ra `logo_{token}`, đã duy nhất.

## Test
- [ ] `tests/test_studio_profile_logo_assets.py`:
  - [ ] lưu profile 2 ảnh → 2 key khác nhau, đều có object
  - [ ] lưu lại mà không đổi ảnh → key giữ nguyên, không ghi lại object
  - [ ] đổi 1 ảnh → key mới, key cũ của ảnh đó bị xoá, ảnh kia không đổi
  - [ ] key legacy `…/logo` không bao giờ bị xoá
  - [ ] project nguồn **không** bị repoint sang key profile
- [ ] `tests/test_studio_profiles_api.py`:
  - [ ] `GET /logo/{name}` đúng owner 200, sai owner 404, tên lạ 404
  - [ ] route cũ `GET /logo` vẫn chạy
- [ ] Test apply (file test apply profile hiện có, hoặc thêm vào `test_studio_profiles_api.py`):
  - [ ] project mới nhận `imageFile = s3:asset:{id}` của **chính project**
  - [ ] `purge_profile_assets(pid)` xong → dispatch render của project đó vẫn resolve được ảnh
  - [ ] copy lỗi → vùng bị bỏ, project vẫn tạo được
- [ ] `tests/test_studio_render_compute_dispatch.py`: project cũ trỏ key legacy vẫn dispatch được

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_studio_profile_logo_assets.py tests/test_studio_profiles_api.py tests/test_studio_render_compute_dispatch.py tests/test_render_logo_asset_name.py
```

## Xong khi
Test trên pass. Tạo profile 2 ảnh trên local → tạo project → xoá profile → project vẫn render ra đủ 2 ảnh.
