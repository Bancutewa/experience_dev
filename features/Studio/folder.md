# Studio — Folder (gom video vào thư mục)

> **Ngày:** 2026-09-03
> **Phạm vi:** thêm khái niệm "Folder" để người dùng gom nhiều video/project vào 1 thư mục cho dễ quản lý ở trang Studio (`/projects`).
> **Không bao gồm:** thư mục lồng nhau, kéo–thả, chia sẻ folder, màu/icon folder (xem §7 Cắt bỏ).

## Tiến độ

| Task | Trạng thái | Commit |
|---|---|---|
| BE-097 — Folder model + `projects.folder_id` + migration | ✅ done | `8decd55` |
| BE-098 — Folder CRUD API + use-cases + tests | ✅ done | `b590291` |
| BE-099 — Gán folder lúc create + PATCH + expose `folder_id` | ✅ done | `df464a6` |
| FE-049 — Folder API client + types | ✅ done | `324b0b5` |
| FE-050 — Duyệt kiểu Drive trên `/projects` (folder + video + breadcrumb) | ✅ done | `e3edb1c` |
| FE-051 — Chuyển video vào thư mục + chọn thư mục lúc tạo | ✅ done | `e3edb1c` |
| FE-052 — Kéo–thả card video vào tile thư mục (+ visual khi kéo) | ✅ done | `e3edb1c` |
| FE-053 — Nút ⋯ trên card: đổi tên / chuyển thư mục ▸ / xoá | ✅ done | `e3edb1c` |

> Ghi chú: FE từng thử 1 lần theo phương án "dropdown filter", đã **revert toàn bộ**. Bản hiện tại là phương án **Drive-like** (§5/§6).

### Đã làm FE (chờ review, chưa commit)

- [x] `api/types.ts`: `FolderDto`, `FolderCreateBody`, `FolderPatchBody`, `ProjectDto.folder_id`, `ProjectCreateBody.folder_id`, `ProjectTitlePatchBody` → `ProjectPatchBody`
- [x] `api/folders.ts` *(mới)*: `listFolders / createFolder / renameFolder / deleteFolder`
- [x] `api/projects.ts`: `patchProject` nới body + `moveProjectToFolder(id, folderId|null)`
- [x] `pages/Projects.tsx`: viết lại — `?folder=<id>` (useSearchParams) + breadcrumb `Studio › <folder>` + section **Thư mục** (chỉ ở gốc) + section **Video** lọc theo `currentFolderId`; deep-link + back + `?folder` stale → về gốc; "Thư mục mới" inline; search/type/sort giữ nguyên
- [x] `components/projects/FolderTile.tsx` *(mới)*: tile thư mục (icon SVG, đổi tên inline, đếm video, `ActionMenu` Đổi tên/Xoá) + `NewFolderTile` (ô nhập inline)
- [x] **Nút ⋯ trên card (FE-053)**: `ProjectCardMenu.tsx` *(mới)* ở footer cạnh "Mở Studio" — gộp **Đổi tên video** / **Chuyển vào thư mục ▸** (submenu list folder, hover hoặc click cho touch) / **Xoá video**. Bỏ nút xoá rời + `ActionMenu` trên ảnh bìa. `EditableTitle` thêm chế độ controlled (`editing`/`onEditingChange`/`hideTrigger`) để menu bật rename.
- [x] **Kéo–thả (FE-052)**: card video `draggable` (kéo bằng vùng thumbnail, dim + `scale` khi kéo) → thả lên `FolderTile` hoặc breadcrumb "Studio" (bỏ khỏi thư mục). Khi đang kéo: mọi tile viền primary nét đứt, tile đang hover → ring đậm + `bg-primary/5` + `scale`. Bỏ guard `types.includes` (gây cursor 🚫) — luôn `preventDefault` trong `onDragEnter/Over`. Native HTML5 DnD; menu ⋯ là fallback touch.
- [x] `components/projects/AddSourceModal.tsx`: prop `prefillFolderId`; load folders; `AppSelect` "Thư mục (tuỳ chọn)"; `folder_id` vào URL create + upload form
- [x] `pages/CreateProject.tsx`: `<select>` thư mục + `folder_id` vào cả 2 nhánh create
- [x] i18n `projects.folders.*` (vi + en)
- [x] `npm run build` xanh; `oxlint` sạch (file mới); `vitest` 350 pass (2 fail sẵn có ở `seoCrawlFiles.test.ts` — không liên quan)

### Đã xong (backend, chi tiết)

- [x] Bảng `folders` (id, user_id, name, created_at, updated_at) + `projects.folder_id` nullable + index `ix_projects_folder_id`
- [x] Migration idempotent trong `core/db.py` (DB mới lẫn DB cũ), không Alembic
- [x] `GET/POST/PATCH/DELETE /api/folders` owner-scoped, cross-user → 404
- [x] Xoá folder → project bên trong `folder_id = NULL`, project không bị xoá
- [x] `application/folders.py`: `list_folders` (kèm `project_count`), `create/rename/delete_folder`, `project_count`, `assert_owned_folder`
- [x] `FolderCreate` / `FolderPatch` schema (strip + nonempty + ≤100 → 422)
- [x] `ProjectCreate.folder_id` + `ProjectPatch` (title & folder_id optional, `model_fields_set`)
- [x] `POST /api/projects` + `/api/projects/upload` nhận `folder_id`; validate owner (create lệch owner → 400 `folder_not_found`)
- [x] `PATCH /api/projects/{id}` gán/gỡ folder; lệch owner → 404; `folder_id: null` = gỡ; không gửi = giữ nguyên
- [x] `project_json` trả `folder_id`
- [x] Tests: `test_folders_api.py` (5) + `test_projects_api.py` (+5); sweep 138 passed; `import app.main` OK

### Còn lại (frontend)

- [ ] FE-049 · FE-050 · FE-051 (xem §6)

## 1. Quyết định thiết kế (chốt trước khi code)

| # | Vấn đề | Chốt MVP | Lý do |
|---|---|---|---|
| 1 | Lồng thư mục | **Phẳng**, không subfolder | Đủ cho "gom video"; nested là YAGNI |
| 2 | 1 project ở nhiều folder? | **Không** — mỗi project có `folder_id` (0 hoặc 1) | Mô hình "chuyển vào thư mục", 1 cột nullable |
| 3 | Xoá folder | Project trong đó **về `folder_id = NULL`**, KHÔNG xoá project | Chống mất dữ liệu |
| 4 | Gán folder lúc tạo project | **Có** — `AddSourceModal` có chọn folder (tuỳ chọn); **vẫn** cho move sau từ card | Đúng thời điểm tự nhiên để phân loại; luồng tạo đã thread sẵn `title`/`quality`/`preset` nên chi phí thấp |
| 5 | Mô hình duyệt | **Kiểu Google Drive nhưng CHỈ 1 LỚP FOLDER — folder KHÔNG chứa folder con.** `/projects` = "gốc" hiển thị **list thư mục + list video chưa có folder**. Bấm 1 thư mục → vào trong, chỉ hiện video của thư mục đó (không có thư mục con bên trong). Mỗi video ở đúng 1 chỗ: ngoài gốc hoặc trong 1 folder. | Đúng yêu cầu; quen thuộc; không cần rail/sidebar |
| 6 | Điều hướng thư mục | **Search param `?folder=<id>`** + **breadcrumb** đúng 2 mức: `Studio / <Tên thư mục>` (không bao giờ sâu hơn vì không lồng). Dùng `useSearchParams` (đã có), không thêm route. Back/forward + share link chạy đúng (deep-link). | 1 nguồn sự thật cho vị trí; back của browser hoạt động |
| 7 | Lọc / sắp xếp / tìm | Query toàn bộ list (đang cap 100) rồi **lọc ở client** theo `folder_id` hiện tại + search + type + sort | Không thêm param/branch backend cho tập nhỏ |
| 8 | Quản lý thư mục | Inline ở view gốc: nút **"Thư mục mới"** (ô nhập inline) · đổi tên inline trên tile (`EditableTitle`) · xoá trên tile (confirm). **Bỏ modal `FolderManager`.** | Đúng cảm giác Drive, ít component hơn |

Ownership: mọi thứ scope theo `user_id` như `Project`. Route folder dùng `require_project_access` + check `folder.user_id == user.id` (404 nếu lệch, không leak).

## 2. Data model

### Bảng mới `folders`

```text
id           INTEGER PK
user_id      INTEGER  FK users.id, index, NOT NULL
name         VARCHAR  NOT NULL            (strip, 1..100 ký tự)
created_at   DATETIME
updated_at   DATETIME  onupdate
```

Không cần `position`/`sort_order` ở v1 (sắp theo `name` hoặc `id`). Thêm khi user cần sắp tay.

### `projects` — thêm 1 cột

```text
folder_id    INTEGER  FK folders.id, nullable, index
```

Nullable = "chưa vào folder nào". Xoá folder → set các row về NULL (làm trong use-case, SQLite không enforce FK ở đây — theo đúng cách `download_jobs.project_id` đã thêm).

## 3. Migration (theo `backend/app/core/db.py`, không dùng Alembic)

`Base.metadata.create_all` tự tạo bảng `folders` cho DB mới. Với DB cũ, trong `migrate_schema()`:

1. Thêm `_folder.Folder.__table__` vào list `Base.metadata.create_all(bind=target_engine, tables=[...])` (khối BE-201/…).
2. `_add_missing_columns(target_engine, "projects", {"folder_id": "INTEGER"})`.
3. Tạo index idempotent: `CREATE INDEX IF NOT EXISTS ix_projects_folder_id ON projects (folder_id)` (giống block `ix_projects_user_id`).
4. Import `from app.models import folder as _folder` trong `migrate_schema()` và thêm `folder` vào tuple import của `init_db()`.

Verify: chạy `pytest -q` trên DB sạch + 1 test migrate trên DB có sẵn cột cũ (tái dùng pattern `test_project_models.py`).

## 4. Backend — danh sách file sửa

| File | Thay đổi |
|---|---|
| **`backend/app/models/folder.py`** *(mới)* | `class Folder(Base)` — cột như §2, `_utcnow` copy từ `project.py`. Optional `relationship("Project")` — không bắt buộc, có thể bỏ để tránh cascade nhầm. |
| `backend/app/models/project.py` | Thêm `folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True, index=True)` vào `Project`. Không thêm relationship (giữ nhẹ). |
| `backend/app/models/__init__.py` | Export `Folder`, thêm vào `__all__`. |
| `backend/app/core/db.py` | Migration §3 (import + create_all tables + add column + index). |
| `backend/app/models/schemas.py` | `FolderCreate {name}`, `FolderPatch {name}` (validator strip/nonempty/≤100, `extra="forbid"` — theo mẫu `ProjectTitlePatch`). `ProjectPatch {title: str\|None = None, folder_id: int\|None = None}` thay/cạnh `ProjectTitlePatch` — dùng `model_fields_set` để phân biệt "không gửi" vs "gửi null". Thêm `folder_id: int \| None = None` vào `ProjectCreate`. |
| `backend/app/application/create_project.py` | `create_from_url` + `create_from_upload`: thêm param `folder_id: int \| None = None`, validate qua `folders_uc.assert_owned_folder(db, folder_id, user_id)` (bỏ qua nếu `None`), set `folder_id=folder_id` trong `Project(...)`. Hai wrapper `create_from_url_payload` / `create_from_upload_form` truyền `folder_id` xuống. |
| `backend/app/api/projects.py` (`upload_project`) | Thêm `folder_id: int \| None = Form(None)` và truyền vào `create_from_upload_form`. |
| **`backend/app/application/folders.py`** *(mới)* | Use-case: `list_folders(db, user_id)` (kèm `project_count`), `create_folder(db, user_id, name)`, `rename_folder(db, folder, name)`, `delete_folder(db, folder)` (set `Project.folder_id = NULL` where `folder_id == folder.id`, rồi delete), `assign_project_folder(db, project, folder_id, user_id)` (validate folder thuộc user; `None` = gỡ khỏi folder), `assert_owned_folder(db, folder_id, user_id)` (helper dùng chung cho luồng create + assign; `None` → no-op, folder lệch user → 404). |
| **`backend/app/api/folders.py`** *(mới)* | Router `prefix="/api"`, tag `folders`. `GET /api/folders`, `POST /api/folders` (201), `PATCH /api/folders/{id}`, `DELETE /api/folders/{id}` (204). Dependency `get_owned_folder` giống `get_owned_project`. |
| `backend/app/api/projects.py` | `patch_project_title` → nhận `ProjectPatch`: nếu `title` set thì đổi tên (reuse `titles_uc`), nếu `folder_id` trong `model_fields_set` thì gọi `folders_uc.assign_project_folder`. Trả `project_json`. |
| `backend/app/api/project_presenters.py` | `project_json`: thêm `"folder_id": project.folder_id`. |
| `backend/app/main.py` | `from app.api import folders as folders_api` + `app.include_router(folders_api.router)`. |

### API contract

```http
GET /api/folders
→ [{ "id": 1, "name": "Quảng cáo hè", "project_count": 4,
     "created_at": "…Z", "updated_at": "…Z" }]

POST /api/folders            { "name": "Tên folder" }           → 201 folder
PATCH /api/folders/{id}      { "name": "Tên mới" }              → folder
DELETE /api/folders/{id}                                        → 204  (project về folder_id=null)

POST /api/projects           { …, "folder_id": 1 }              → 202 project_json  (tạo kèm folder, folder_id optional)
POST /api/projects/upload    form: … + folder_id=1             → 202 project_json
PATCH /api/projects/{id}     { "folder_id": 1 }                 → project_json  (gán)
PATCH /api/projects/{id}     { "folder_id": null }              → project_json  (gỡ)
PATCH /api/projects/{id}     { "title": "…" }                   → project_json  (đổi tên, như cũ)
```

Lỗi: `folder_id` trỏ tới folder người khác / không tồn tại → 404 (không leak), áp dụng cho cả create lẫn PATCH. `name` rỗng → 422.

## 5. Frontend — thiết kế "Drive-like" cho `/projects`

**Phạm vi UI: chỉ trang Studio tổng (`/projects`).** Không đụng `StudioPage` (`/projects/:id/studio`),
`ProjectDetail`, không thêm route (chỉ dùng search param `?folder=<id>`).

### Cấu trúc màn hình

```
GỐC  /projects
┌───────────────────────────────────────────────────────────┐
│ Studio                                     [Thư mục mới] [Tạo video] │
│ [tìm video]        [loại ▾]        [sắp xếp ▾]             │
│                                                           │
│ Thư mục                                                   │
│ ┌────────┐ ┌────────┐ ┌────────┐ ┌─[+ ô nhập inline]─┐    │
│ │📁 Hè   │ │📁 Thu  │ │📁 Ads  │ │ tên thư mục…  ✓ ✕ │    │
│ │ 4 video│ │ 0 video│ │ 12     │ └───────────────────┘    │
│ └────────┘ └────────┘ └────────┘                          │
│                                                           │
│ Video (chưa vào thư mục)                                  │
│ ┌─ ProjectCard ─┐ ┌─ ProjectCard ─┐ ┌─ ProjectCard ─┐    │
│ └───────────────┘ └───────────────┘ └───────────────┘    │
└───────────────────────────────────────────────────────────┘

TRONG THƯ MỤC  /projects?folder=3
┌───────────────────────────────────────────────────────────┐
│ Studio  ›  Hè                                    [Tạo video] │  ← breadcrumb, "Studio" bấm về gốc
│ [tìm video]                       [sắp xếp ▾]             │
│                                                           │
│ ┌─ ProjectCard ─┐ ┌─ ProjectCard ─┐    (folder_id === 3) │
│ └───────────────┘ └───────────────┘                       │
│ (rỗng) "Thư mục này chưa có video."                       │
└───────────────────────────────────────────────────────────┘
```

Quy tắc:
- **Không có thư mục lồng nhau.** Chỉ 1 lớp folder; folder không chứa folder con.
- `currentFolderId = Number(searchParams.get('folder')) || null`. `null` = gốc.
- Gốc: hiện **section Thư mục** (tiles) + **section Video** với `project.folder_id == null`.
- Trong thư mục: **không** hiện section Thư mục; chỉ có Video = `project.folder_id === currentFolderId`.
- `?folder=<id>` không khớp folder nào (sau khi load) → `navigate('/projects', {replace:true})` (link cũ).
- "Tạo video" khi đang trong thư mục → truyền `prefillFolderId={currentFolderId}` cho `AddSourceModal`.

### File

| File | Thay đổi |
|---|---|
| `frontend/src/api/types.ts` | `FolderDto {id, name, project_count, created_at, updated_at}`, `FolderCreateBody {name}`, `FolderPatchBody {name}`. Thêm `folder_id?: number \| null` vào `ProjectDto` **và** `ProjectCreateBody`. `ProjectTitlePatchBody` → `ProjectPatchBody { title?: string; folder_id?: number \| null }`. |
| **`frontend/src/api/folders.ts`** *(mới)* | `listFolders`, `createFolder`, `renameFolder`, `deleteFolder` — mẫu `api/projects.ts`. |
| `frontend/src/api/projects.ts` | `patchProject` nới body; helper `moveProjectToFolder(id, folderId \| null)`. |
| `frontend/src/pages/Projects.tsx` | Đọc `?folder` qua `useSearchParams`. Load folders + projects song song. Render breadcrumb + section Thư mục (chỉ ở gốc) + section Video (lọc theo `currentFolderId`). Search/sort/type filter giữ nguyên, áp trên tập đã lọc theo folder. Enter folder = `setSearchParams({folder: String(id)})`; về gốc = `setSearchParams({})`. Xử lý `?folder` stale. |
| **`frontend/src/components/projects/FolderTile.tsx`** *(mới)* | Tile 1 thư mục: icon 📁 (SVG, màu `--color-primary`), tên (đổi tên inline bằng `EditableTitle`), `{count} video`, `ActionMenu` (Đổi tên / Xoá). Click tile (ngoài vùng menu/title) → `onOpen(id)`. Prop: `folder`, `onOpen`, `onChanged`. |
| **`frontend/src/components/projects/NewFolderTile.tsx`** *(mới, hoặc gộp vào Projects.tsx)* | Ô nhập inline khi bấm "Thư mục mới": input + ✓/✕ → `createFolder` → `onCreated`. |
| `frontend/src/components/projects/ProjectCard.tsx` | Nhận `folders: FolderDto[]`. Thêm `ActionMenu` "…" ở góc card: **Chuyển vào** → mỗi folder 1 item + "Bỏ khỏi thư mục"; (giữ nút Xoá hiện có, hoặc dồn vào menu). Gọi `moveProjectToFolder` → `onUpdated`. |
| `frontend/src/components/projects/AddSourceModal.tsx` | Fetch `listFolders()` khi mở; `AppSelect` "Thư mục (tuỳ chọn)" mặc định `— Không —`, pre-select `prefillFolderId`. Đưa `folder_id` vào body URL create + form upload. Prop mới `prefillFolderId?: number \| null`. |
| `frontend/src/pages/CreateProject.tsx` | Thêm `<select>` "Thư mục (tuỳ chọn)" (form tạo riêng của trang này) + truyền `folder_id` vào cả 2 nhánh create. |
| `frontend/src/i18n/locales/vi.json` + `en.json` | Nhánh `projects.folders`: `sectionFolders` ("Thư mục"), `sectionVideos` ("Video"), `newFolder` ("Thư mục mới"), `namePlaceholder`, `videoCount` ("{{count}} video"), `openFolder` ("Mở thư mục {{name}}"), `rename`, `delete`, `deleteConfirm` ("Xoá thư mục \"{{name}}\"? Video bên trong sẽ về mục chưa phân loại."), `move` ("Chuyển vào thư mục"), `removeFromFolder` ("Bỏ khỏi thư mục"), `breadcrumbRoot` ("Studio"), `emptyInFolder` ("Thư mục này chưa có video."), `pickOnCreate` ("Thư mục (tuỳ chọn)"), `noFolder` ("— Không —"), `createFailed`, `loadFailed`. |

Không sửa `App.tsx`. Không dùng emoji làm icon — folder icon là SVG (Heroicons/Lucide style, `stroke="currentColor"`).

## 6. Task breakdown

6 task, chạy tuần tự theo `Depends on`. Backend-before-UI: BE-097→099 xong & contract chốt mới bắt FE. Đánh số tiếp: BE-097+ (cao nhất hiện tại BE-096), FE-049+ (cao nhất FE-048). Branch `feat/<scope>-<nnn>-<slug>` từ `develop`.

---

### BE-097 — Folder model + cột `projects.folder_id` + migration

- **Feature:** studio-folder · **Scope:** Backend (models + db) · **Depends on:** — · **Status:** review
- **Goal:** DB có bảng `folders` và `projects.folder_id` (nullable), migrate sạch trên cả DB mới lẫn DB cũ. Chưa có API.

**Files**
- `backend/app/models/folder.py` *(mới)* — `class Folder(Base)`: `id`, `user_id` (FK `users.id`, index, NOT NULL), `name` (String, NOT NULL), `created_at`, `updated_at` (onupdate); copy `_utcnow` từ `project.py`. Không đặt relationship 2 chiều.
- `backend/app/models/project.py` — thêm `folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True, index=True)`.
- `backend/app/models/__init__.py` — import + `__all__` thêm `"Folder"`.
- `backend/app/core/db.py` — `init_db()` tuple import thêm `folder`; `migrate_schema()`: thêm `_folder.Folder.__table__` vào `Base.metadata.create_all(tables=[…])`, `_add_missing_columns(target_engine, "projects", {"folder_id": "INTEGER"})`, index idempotent `ix_projects_folder_id`.

**Acceptance**
- [ ] `Folder.__table__` tạo được; `projects.folder_id` tồn tại sau `init_db()`.
- [ ] Trên DB đã có sẵn (không có cột) → `migrate_schema()` chạy không lỗi, thêm cột + index.
- [ ] Không cột thừa, không đổi cột khác của `projects`.

**Validate**
```bash
cd backend && source .venv/bin/activate
pytest -q tests/test_project_models.py
python -c "from app.core.db import init_db; init_db()"   # smoke DB mới
```

---

### BE-098 — Folder CRUD API + use-cases

- **Feature:** studio-folder · **Scope:** Backend (API + application) · **Depends on:** **BE-097** · **Status:** review
- **Goal:** Owner-scoped CRUD cho folder. Xoá folder → project bên trong về `folder_id = NULL`, không xoá project.

**Files**
- `backend/app/models/schemas.py` — `FolderCreate {name}`, `FolderPatch {name}`: validator strip / nonempty / ≤100, `model_config = {"extra": "forbid"}` (mẫu `ProjectTitlePatch`).
- `backend/app/application/folders.py` *(mới)* — `list_folders(db, user_id)` (kèm `project_count` bằng 1 group-by, tránh N+1), `create_folder`, `rename_folder`, `delete_folder` (`UPDATE projects SET folder_id=NULL WHERE folder_id=:id` rồi `db.delete`), `assert_owned_folder(db, folder_id, user_id)` (None → no-op; lệch/không có → `AppError`/404).
- `backend/app/api/folders.py` *(mới)* — router `prefix="/api"`, tag `folders`; `get_owned_folder` dependency (mẫu `get_owned_project`). `GET /api/folders`, `POST /api/folders` (201), `PATCH /api/folders/{id}`, `DELETE /api/folders/{id}` (204).
- `backend/app/main.py` — import + `app.include_router(folders_api.router)`.

**Acceptance**
- [ ] CRUD đủ 4 verb; response khớp §4 contract (`project_count` đúng).
- [ ] User A gọi PATCH/DELETE/GET folder của user B → 404, không leak tồn tại.
- [ ] `DELETE` folder có 2 project → 204, 2 project vẫn còn, `folder_id` NULL.
- [ ] `POST`/`PATCH` name rỗng hoặc chỉ khoảng trắng → 422.

**Validate**
```bash
cd backend && source .venv/bin/activate
pytest -q tests/test_folders_api.py
```
Test mới `backend/tests/test_folders_api.py`: các case ở Acceptance.

---

### BE-099 — Gán folder cho project (create + PATCH) + expose `folder_id`

- **Feature:** studio-folder · **Scope:** Backend (API + application) · **Depends on:** **BE-098** · **Status:** review
- **Goal:** Tạo project có thể kèm `folder_id`; `PATCH /api/projects/{id}` gán/gỡ folder; `project_json` trả `folder_id`.
- **Note khi impl:** `ProjectTitlePatch` → đổi tên thành `ProjectPatch` (title optional + folder_id optional, `extra=forbid`, phân biệt qua `model_fields_set`). Folder lệch owner: **PATCH → 404**, **create → 400** `{code: folder_not_found}` (đi qua handler `AppError` sẵn có của `POST /api/projects`, đồng nhất với các lỗi validate body khác).

**Files**
- `backend/app/models/schemas.py` — `ProjectCreate`: thêm `folder_id: int | None = None`. Thêm `ProjectPatch {title: str | None = None, folder_id: int | None = None}` (dùng cạnh hoặc thay `ProjectTitlePatch`); phân biệt "không gửi" vs "gửi null" bằng `model_fields_set`.
- `backend/app/application/create_project.py` — `create_from_url` + `create_from_upload`: thêm param `folder_id: int | None = None`, gọi `folders_uc.assert_owned_folder(db, folder_id, user_id)` trước khi tạo, set `folder_id=folder_id` trong `Project(...)`. Wrapper `create_from_url_payload` / `create_from_upload_form` truyền xuống.
- `backend/app/api/projects.py` — `create_project` truyền `payload.folder_id`; `upload_project` thêm `folder_id: int | None = Form(None)`; `patch_project_title` → nhận `ProjectPatch`: `title` set → `titles_uc.update_project_title`; `folder_id` trong `model_fields_set` → `folders_uc.assign_project_folder`. Trả `project_json`.
- `backend/app/api/project_presenters.py` — `project_json`: thêm `"folder_id": project.folder_id`.

**Acceptance**
- [ ] `GET /api/projects` và `GET /api/projects/{id}` mỗi item có `folder_id`.
- [ ] `PATCH {folder_id: N}` hợp lệ → gán; `PATCH {folder_id: null}` → gỡ; `PATCH {title}` vẫn đổi tên như cũ.
- [ ] `POST /api/projects` và `/upload` với `folder_id` hợp lệ → project nằm trong folder.
- [ ] `folder_id` trỏ folder user khác / không tồn tại → 404 ở **cả** create lẫn PATCH; project không được tạo/không đổi.
- [ ] Không gửi `folder_id` → project giữ nguyên folder hiện tại.

**Validate**
```bash
cd backend && source .venv/bin/activate
pytest -q tests/test_projects_api.py
```
Bổ sung `backend/tests/test_projects_api.py`: các case ở Acceptance.

---

### FE-049 — Folder API client + types

- **Feature:** studio-folder · **Scope:** Frontend (`frontend/`) · **Depends on:** **BE-099** (contract chốt) · **Status:** draft
- **Goal:** Lớp gọi API + type cho folder, chưa render UI.

**Files**
- `frontend/src/api/types.ts` — `FolderDto {id, name, project_count, created_at, updated_at}`, `FolderCreateBody {name}`, `FolderPatchBody {name}`; `ProjectDto` + `ProjectCreateBody` thêm `folder_id?: number | null`; `ProjectTitlePatchBody` → `ProjectPatchBody { title?: string; folder_id?: number | null }`.
- `frontend/src/api/folders.ts` *(mới)* — `listFolders`, `createFolder`, `renameFolder`, `deleteFolder`.
- `frontend/src/api/projects.ts` — `patchProject` nới body; helper `moveProjectToFolder(id, folderId: number | null)`.

**Acceptance**
- [ ] `npm run build` (typecheck) xanh.
- [ ] Không đổi hành vi runtime (chưa nơi nào gọi hàm mới).

**Validate**
```bash
cd frontend && npm run build
```

---

### FE-050 — Duyệt kiểu Drive trên `/projects` (folder + video + breadcrumb)

- **Feature:** studio-folder · **Scope:** Frontend (`frontend/`) · **Depends on:** **FE-049** · **Status:** draft
- **Goal:** `/projects` = gốc (list thư mục + video chưa có folder). `?folder=<id>` = trong thư mục (breadcrumb + chỉ video của folder). Tạo/đổi tên/xoá thư mục inline ở gốc.

**Files**
- `frontend/src/pages/Projects.tsx` —
  - `const [params, setParams] = useSearchParams()`; `currentFolderId = Number(params.get('folder')) || null`.
  - Load `listFolders()` + `listProjects()` song song; effect: nếu `currentFolderId` không có trong `folders` (sau load) → `setParams({}, {replace:true})`.
  - **Breadcrumb** (chỉ khi trong folder): `Studio ›  {folder.name}`, "Studio" là `<button>` → `setParams({})`.
  - **Section Thư mục** (chỉ ở gốc): grid `FolderTile` + nút "Thư mục mới" bật ô nhập inline (`createFolder` → reload folders).
  - **Section Video**: `filteredProjects` = projects lọc `folder_id === currentFolderId` (gốc: `== null`) → rồi search + type + sort như hiện tại. Empty: gốc dùng `projects.empty`/`emptyFiltered`; trong folder dùng `projects.folders.emptyInFolder`.
  - Truyền `folders` xuống mỗi `ProjectCard`; `prefillFolderId={currentFolderId}` cho `AddSourceModal`.
- `frontend/src/components/projects/FolderTile.tsx` *(mới)* — icon SVG folder (`--color-primary`), tên (`EditableTitle` → `renameFolder`), `t('projects.folders.videoCount',{count})`, `ActionMenu` (Đổi tên trigger edit / Xoá + `window.confirm`). Vùng ngoài menu/title bấm → `onOpen(folder.id)`. Hover: `border-primary/30` + shadow, `transition 150–200ms`, `cursor-pointer`.
- `frontend/src/i18n/locales/vi.json` + `en.json` — nhánh `projects.folders` (xem §5).

**Acceptance**
- [ ] Gốc: thấy tiles thư mục + chỉ video `folder_id == null`. Số "{n} video" trên tile khớp.
- [ ] Bấm tile → URL `?folder=<id>`, breadcrumb hiện, chỉ video của folder đó; back của browser về gốc.
- [ ] Mở `/projects?folder=<id>` trực tiếp (deep-link) hoạt động; `?folder=<id sai>` → về gốc.
- [ ] "Thư mục mới" → tạo → tile xuất hiện ngay; đổi tên / xoá tile phản ánh ngay; xoá folder đang mở → về gốc.
- [ ] Search + sort + type áp đúng trong phạm vi folder hiện tại.
- [ ] Không emoji icon; `cursor-pointer` + hover transition; focus ring giữ; `prefers-reduced-motion` không animate. `npm run build` xanh, vi đủ key.

**Validate**
```bash
cd frontend && npm run build
# smoke: tạo 2 folder ở gốc; tạo video (gán tay/API) vào 1 folder;
#        bấm vào/ra, deep-link ?folder=, back button, xoá folder đang mở
```

---

### FE-051 — Chuyển video vào thư mục + chọn thư mục lúc tạo

- **Feature:** studio-folder · **Scope:** Frontend (`frontend/`) · **Depends on:** **FE-050** · **Status:** draft
- **Goal:** Từ card chuyển 1 video sang thư mục khác / bỏ khỏi thư mục; chọn thư mục khi tạo video (modal + trang `/projects/new`).

**Files**
- `frontend/src/components/projects/ProjectCard.tsx` — prop `folders: FolderDto[]`. `ActionMenu` "…" ở góc: items = `folders.map(f => "Chuyển vào: " + f.name)` + `"Bỏ khỏi thư mục"` (ẩn nếu `project.folder_id == null`) + `"Xoá video"`. Chọn → `moveProjectToFolder(project.id, id|null)` → `onUpdated`. (Nếu số folder lớn khiến menu dài → fallback `AppSelect` "Thư mục".)
- `frontend/src/components/projects/AddSourceModal.tsx` — prop `prefillFolderId?: number | null`; fetch `listFolders()` khi mở; `AppSelect` "Thư mục (tuỳ chọn)" (`— Không —` + list), default = `prefillFolderId`. Thêm `folder_id` vào body URL create + `form.append('folder_id', …)` upload.
- `frontend/src/pages/CreateProject.tsx` — `listFolders()` on mount; `<select>` "Thư mục (tuỳ chọn)" cạnh ô tên; truyền `folder_id` vào cả nhánh URL create lẫn upload form.
- `frontend/src/api/projects.ts` — `createProjectFromUpload`: không đổi chữ ký; caller tự `form.append('folder_id', …)`.
- `frontend/src/i18n/locales/vi.json` + `en.json` — đã thêm ở FE-050 (`move`, `removeFromFolder`, `pickOnCreate`, `noFolder`).

**Acceptance**
- [ ] Card menu: chuyển video sang folder khác → biến mất khỏi view hiện tại (nếu đang ở gốc/khác folder), số đếm tile cập nhật sau reload folders.
- [ ] "Bỏ khỏi thư mục" khi đang trong folder → video rời list; ở gốc nó xuất hiện lại ở section Video.
- [ ] Tạo video có chọn thư mục (modal & `/projects/new`) → vào đúng thư mục; bỏ trống → ở gốc.
- [ ] Tạo video khi đang đứng trong 1 thư mục → mặc định chọn sẵn thư mục đó.
- [ ] `npm run build` xanh; vi đủ key.

**Validate**
```bash
cd frontend && npm run build
# smoke: chuyển video giữa 2 folder + bỏ khỏi folder; tạo video ở gốc và trong folder
```

## 7. Cắt bỏ ở v1 (thêm khi có nhu cầu thật)

- Subfolder / cây thư mục — **không hỗ trợ folder lồng nhau**, chỉ 1 lớp.
- **Kéo–thả trên touch** — HTML5 DnD không chạy trên mobile; touch dùng `ActionMenu` "Chuyển vào".
- Chọn nhiều video chuyển hàng loạt; toggle grid/list; màu/icon/mô tả thư mục; sắp xếp tay (`position`).
- Filter `folder_id` phía backend (chỉ cần khi list vượt cap 100).
- Breadcrumb nhiều cấp (luôn chỉ `Studio › <folder>` vì không lồng).

## 8. Tổng kết boundary

```text
/api/folders            = CRUD thư mục, owner-scoped
/api/projects           = POST/upload nhận folder_id (optional) lúc tạo
/api/projects/{id}      = PATCH sẵn có nhận folder_id để gán/gỡ sau
/projects (SPA)         = duyệt kiểu Drive: ?folder=<id> + breadcrumb; folder & video inline; không route mới
```

Không tạo `ProjectDto` mới, không endpoint điều hướng, không cascade xoá project khi xoá folder.
