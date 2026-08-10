# Day 1 — Projects page và Upload modal

## Mục tiêu

Dựng lại phần nội dung trang `/projects` theo `docs/design-wireframe/projects-list.png`: vùng lọc, grid project card, project overview và upload modal. Giao diện chỉ dùng dữ liệu API thật; không đưa title, thumbnail, thời gian cập nhật, credits hay activity mẫu vào UI.

## Phạm vi và nguyên tắc

- App code: `tool-reup-video/frontend`; không sửa backend trong Day 1.
- Dùng React, Tailwind CSS v4, CSS variables và semantic classes đang có. Không thêm thư viện UI/modal/icon.
- Tái sử dụng route, auth và API client hiện có; không thay toàn bộ design system hoặc sửa shared shell ngoài trang Projects.
- Không làm phần wireframe không thuộc nội dung Projects hoặc chưa có dữ liệu thật: sidebar, topbar, storage, credits/top-up, notifications, global search, recent activity, “updated …”, date range và updated-by filter.

## Contract đã xác nhận

| Nhu cầu UI | Dữ liệu/luồng thật |
|---|---|
| Danh sách project | `GET /api/projects` qua `listProjects()`; tối đa 100 project của user hiện tại. |
| Card | `ProjectDto`: `id`, `title`, `cover_output_id`, `status`, `stage`, `progress`, `duration_seconds`, `source_type`, `source_platform`, `workflow_type`, `source_language`, `localization_variants`. |
| Thumbnail | `ProjectCoverThumb` + `fetchMediaObjectUrl(outputThumbnailUrl(id))`; bắt buộc giữ blob/JWT flow hiện có. |
| Tạo project | `POST /api/projects/upload` qua `createProjectFromUpload(FormData)`; fields bắt buộc: `video`, `workflow_type`, `rights_confirmed`; response `202` có body project. |
| Điều hướng | Route thật `/projects/:id`; action card chỉ mở route này. |

**Khoảng trống backend:** `ProjectDto` không có `updated_at`, actor, activity log, credits hoặc storage. Vì vậy không có `Last updated`, recent activity, credits/top-up, storage meter, date range/updated-by filtering trong lần này.

## Kế hoạch triển khai

### 1. Tổ chức data/state trang Projects — `frontend/src/pages/Projects.tsx`

Mục đích: đây là component điều phối duy nhất cho list project, filters, overview và modal; không tách state thành các abstraction không cần thiết.

- [x] Giữ `projects`, `error`, auth `canCreateProject` và thêm `loading`.
- [x] Gom request vào `loadProjects()` để dùng khi mount và sau upload; reset error trước request và tránh setState sau unmount.
- [x] Giữ empty state và error state hiện có.
- [x] Chưa thêm filter/modal state khi chưa có controls tương ứng; sẽ tạo cùng toolbar/modal ở chặng kế tiếp để tránh state chết.
- [x] Giữ list API nguyên trạng ở chặng này; filter/sort client-side sẽ thêm cùng UI controls.
- [x] Sau upload thành công cập nhật danh sách qua callback state và polling project đang download (thay cho gọi trực tiếp `loadProjects()`).

**Verify:** GET list thành công/lỗi/rỗng đều render đúng; `loadProjects()` sẵn sàng được gọi lại từ upload callback ở chặng 5.

### 2. Header, tabs và filter bar — trong `Projects.tsx` hoặc một `ProjectFilters.tsx` nếu JSX trở nên dài

Mục đích: tái tạo khu vực điều khiển phía trên grid với mọi lựa chọn đều filter dữ liệu thật.

- [x] `ProjectsPageHeader`: giữ title/subtitle i18n và nút Create Project hiện có; modal replacement để chặng 5.
- [x] `ProjectStatusTabs`: All, In progress, Review needed, Completed; count tính từ mảng `projects`.
  - Completed: `completed` hoặc `done`.
  - Review needed: `needs_attention` hoặc status bắt đầu `awaiting`.
  - In progress: các status còn lại chưa terminal.
- [x] `ProjectSearchInput`: lọc title, source URL và source platform; tối đa 100 item nên không cần debounce.
- [x] `TypeFilter`: options distinct từ `source_type` API.
- [x] `LanguageFilter`: options distinct từ `source_language` và `localization_variants[].language`.
- [x] `WorkflowFilter`: options từ `workflow_type` API.
- [x] `SortSelect`: chỉ cho phép `title`, `progress`, `status`; không đưa “Last updated” vào UI.
- [x] Grid view giữ mặc định; chưa thêm list toggle vì chưa cần cho data/state chặng này.
- [x] Không có DateRangeFilter và UpdatedByFilter vì contract không hỗ trợ.

**Verify:** từng filter/tabs làm thay đổi grid và count từ cùng response `/api/projects`; reset/lựa chọn null không làm crash UI.

### 3. Grid và project card — `Projects.tsx` + `frontend/src/components/projects/ProjectCard.tsx`

Mục đích: thay list row cũ bằng grid responsive; `ProjectCard` nhận một `ProjectDto`, không tự gọi API ngoài thumbnail helper sẵn có.

- [x] Thay `<ul className="project-list">` bằng grid responsive, desktop 4 cột khi đủ bề rộng.
- [x] Tách `ProjectCard` và dùng lại thumbnail helper JWT; thiếu/lỗi thumbnail hiển thị placeholder.
- [x] Hiển thị status thật với màu semantic (`completed/done`, failed, review, processing).
- [x] Format `duration_seconds` thành `MM:SS`; ẩn khi null/không hợp lệ.
- [x] Hiển thị title thật, fallback i18n `untitled` kèm id khi title trống.
- [x] Hiển thị `source_language → target language(s)` từ `localization_variants`.
- [x] Hiển thị progress thật, clamp 0–100 và stage thật nếu có.
- [x] Không hiển thị “Updated 2h ago” vì API không có `updated_at`.
- [x] Primary action Continue/Open điều hướng `/projects/:id`.
- [x] Thêm nút `⋯` cạnh Continue/Open như affordance trực quan; disabled có tooltip vì chưa có action API tương ứng.

**Verify:** kiểm tra ít nhất project: có thumbnail, không thumbnail, completed, failed/review, duration null, language null và progress ngoài range; card luôn mở đúng detail route.

### 4. Project overview — `frontend/src/components/projects/ProjectOverviewPanel.tsx`

Mục đích: dựng cột phải của wireframe bằng aggregate từ cùng mảng projects, không thêm request hoặc data giả.

- [x] `ActiveProjectsMetric`: count status non-terminal.
- [x] `NeedsReviewMetric`: count `needs_attention` hoặc `awaiting*`.
- [x] `CompletedMetric`: count `completed`/`done` trong toàn bộ list hiện tại; label không ghi “this week”.
- [x] Click metric áp status tab tương ứng để lọc grid.
- [x] Dựng RecentActivityPanel bằng mock presentational data; không gọi API giả và gắn nhãn Preview.
- [x] Nếu cần dựng template cho khu vực chưa có API, được dùng mock API chỉ cho presentational state; control mock/chưa hỗ trợ phải disabled và hiện `cursor-not-allowed` khi hover. Nút View all activity được khóa đúng quy tắc.

**Verify:** [x] Metrics aggregate từ response API; Recent activity dùng mock rõ ràng, không trộn vào dữ liệu project thật.

### 5. Upload modal — `frontend/src/components/projects/CreateProjectModal.tsx`

Mục đích: thay primary create flow bằng upload tại chỗ, gọi endpoint multipart thật.

- [x] Render modal bằng overlay React tối giản, không thêm dependency.
- [x] Có close button, Escape/backdrop, restore focus; URL download vẫn cho phép đóng khi chạy nền.
- [x] Native input nhận video, hiển thị tên/kích thước và hỗ trợ drag/drop.
- [x] Workflow selector: không áp dụng theo plan upload-only mới; backend vẫn tương thích nếu client cũ gửi workflow.
- [x] Rights confirmation là bắt buộc và submit chỉ gửi sau khi người dùng xác nhận.
- [x] Submit bị disable khi thiếu source, thiếu rights hoặc request đang chạy.
- [x] Submit tạo `FormData`, gọi `createProjectFromUpload()`, có progress và hiển thị lỗi API.
- [x] Sau thành công cập nhật project list; modal hiển thị thành công và người dùng tự đóng.

**Verify:** upload video thật tạo project, lỗi API vẫn giữ modal + báo lỗi, submit liên tiếp không tạo request duplicate.

### 6. Styling, copy và accessibility — `global.css`, i18n

- [x] Dùng Tailwind v4 cho layout, gap, responsive breakpoints, sizing và spacing.
- [x] Dùng CSS variables/semantic classes hiện có; không thêm design system mới.
- [x] Không thêm Tailwind/PostCSS config hoặc dependency mới.
- [ ] Bổ sung đủ bản dịch cho copy mới; còn một số copy progress/manual đang hardcode trong TSX.
- [x] Button, select, input, tab và modal có label/aria, keyboard focus và dark-theme contrast.
- [ ] Chưa có browser automation để xác minh đầy đủ mobile/tablet/desktop; layout responsive đã dùng breakpoint hiện có.

**Verify:** không có layout inline style không cần thiết; keyboard có thể mở/đóng modal và thao tác controls; hai locale không có key thiếu.

## Checklist review 2026-08-05

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|
| Frontend build | [x] Hoàn tất | `frontend`: `npm.cmd run build` pass |
| Frontend lint | [x] Hoàn tất | `frontend`: `npm.cmd run lint` pass; chỉ còn warning có sẵn ở module khác |
| Backend compile | [x] Hoàn tất | `backend`: `python -m compileall -q app` pass |
| Backend API health smoke test | [x] Hoàn tất | `GET http://127.0.0.1:8000/api/health` trả `200` |
| API smoke test Projects | [ ] Chưa xác minh đầy đủ | Cần auth/session để kiểm tra GET projects, thumbnail JWT và route detail end-to-end |
| Upload file smoke test | [ ] Chưa chạy tự động | Đã kiểm tra thủ công qua backend logs; cần browser/session thật |
| URL download smoke test | [ ] Chưa chạy tự động | Cần URL thật và xác minh DownloadJob queued/downloading/completed |
| Backend pytest | [ ] Bị chặn môi trường | `pydantic_core` lỗi `DLL load failed ... Access is denied` |
| Visual review desktop/mobile | [ ] Chưa xác minh tự động | Môi trường hiện tại không có browser automation/screenshot runner |
| Modal workflow selector | [x] Đã thay đổi theo plan mới | Workflow không còn bắt buộc; upload không workflow tạo manual project |
| URL download progress | [x] Đã triển khai | Project gắn `DownloadJob`, frontend poll status và project list cập nhật progress |
| Recent activity mock | [x] Giữ theo Day 1 contract | Chưa có API thật nên giữ presentational mock |

### 7. Kiểm tra cuối và nhật ký nghiệm thu

- [x] Chạy `npm run build` tại `tool-reup-video/frontend`.
- [x] Chạy `npm run lint`; pass với warning có sẵn.
- [ ] Smoke test với backend local: GET `/api/projects`, thumbnail JWT, filters, empty/error state, route detail.
- [ ] Smoke test upload thật: chọn file, validation, HTTP `202` và list refresh.
- [ ] Chụp màn hình desktop + mobile bằng dữ liệu local thật để duyệt visual so với wireframe.

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Data/state `Projects.tsx` | ☑ Hoàn tất | `loadProjects`, loading/error, lifecycle guard; build pass |
| Header/tabs/filters | ☑ Hoàn tất | Search, status tabs, 3 filters, sort; build pass |
| Grid/project card | ☑ Hoàn tất | `ProjectCard`, thumbnail, status, duration, language, progress, action |
| Overview thật | ☐ Chưa làm | |
| Upload modal | ☐ Chưa làm | |
| Build | ☑ Pass | `npm.cmd run build` |
| Lint | ☑ Pass có warning có sẵn | `npm.cmd run lint`; warnings không phát sinh từ Projects.tsx/ProjectCard |
| API smoke test | ☐ Chưa chạy | |
| Upload smoke test | ☐ Chưa chạy | |
