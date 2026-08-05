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

- [ ] Giữ `projects`, `error`, auth `canCreateProject`; thêm loading rõ ràng nếu UI cần spinner/skeleton.
- [ ] Gom request vào `loadProjects()` để dùng khi mount và sau upload; reset error trước request và tránh setState sau unmount.
- [ ] Giữ empty state và error state, thay nội dung/spacing cho đúng shell mới.
- [ ] Thêm state tối thiểu: `query`, `statusTab`, `sourceType`, `language`, `workflowType`, `sort`, `isModalOpen`.
- [ ] Dẫn xuất `filteredProjects` từ list API ở client; không thêm query parameter/API giả.
- [ ] Sau upload thành công gọi `loadProjects()` để danh sách được cập nhật.

**Verify:** GET list thành công/lỗi/rỗng đều render đúng; modal refresh được list sau response `202`.

### 2. Header, tabs và filter bar — trong `Projects.tsx` hoặc một `ProjectFilters.tsx` nếu JSX trở nên dài

Mục đích: tái tạo khu vực điều khiển phía trên grid với mọi lựa chọn đều filter dữ liệu thật.

- [ ] `ProjectsPageHeader`: title, subtitle i18n và nút Create Project. Nút chỉ hiện khi `canCreateProject`, click mở modal thay vì redirect `/projects/new`.
- [ ] `ProjectStatusTabs`: All, In progress, Review needed, Completed; count tính từ mảng `projects`.
  - Completed: `completed` hoặc `done`.
  - Review needed: `needs_attention` hoặc status bắt đầu `awaiting`.
  - In progress: các status còn lại chưa terminal.
- [ ] `ProjectSearchInput`: lọc title, source URL và source platform; tối đa 100 item nên không cần debounce.
- [ ] `TypeFilter`: options distinct từ `source_type` API.
- [ ] `LanguageFilter`: options distinct từ `source_language` và `localization_variants[].language`.
- [ ] `WorkflowFilter`: options từ `workflow_type` API.
- [ ] `SortSelect`: chỉ cho phép `title`, `progress`, `status`; không đưa “Last updated” vào UI.
- [ ] Grid view là mặc định. Chỉ thêm grid/list toggle nếu có yêu cầu UX sau khi grid hoàn thành; không làm list view để chỉ phục vụ icon mẫu.
- [ ] Không có DateRangeFilter và UpdatedByFilter vì contract không hỗ trợ.

**Verify:** từng filter/tabs làm thay đổi grid và count từ cùng response `/api/projects`; reset/lựa chọn null không làm crash UI.

### 3. Grid và project card — `Projects.tsx` + `frontend/src/components/projects/ProjectCard.tsx`

Mục đích: thay list row cũ bằng grid responsive; `ProjectCard` nhận một `ProjectDto`, không tự gọi API ngoài thumbnail helper sẵn có.

- [ ] Thay `<ul className="project-list">` bằng `ProjectsGrid`, desktop 4 cột khi đủ bề rộng và giảm cột ở tablet/mobile.
- [ ] Dùng lại `ProjectCoverThumb`. Nếu không có `cover_output_id` hoặc request thumbnail lỗi, hiển thị video placeholder, không dùng ảnh minh hoạ/sample.
- [ ] `ProjectStatusBadge`: status thật + màu semantic thống nhất (`completed/done`, failed, review, processing); không đổi stage/status thành label không có trong API.
- [ ] `ProjectDuration`: format `duration_seconds` thành `MM:SS`; ẩn khi null/không hợp lệ.
- [ ] `ProjectTitle`: title thật, fallback i18n `untitled` kèm id khi title trống.
- [ ] `LanguageFlow`: hiển thị `source_language → target language(s)` từ `localization_variants`; chỉ source hoặc ẩn nếu thiếu data.
- [ ] `ProjectProgress`: dùng `progress` thật, clamp 0–100 trước khi vẽ; kèm `stage` thật nếu có.
- [ ] Không hiển thị “Updated 2h ago”; không có `updated_at`.
- [ ] `ProjectPrimaryAction`: non-terminal dùng nhãn Continue, completed/review dùng Open; cả hai điều hướng `/projects/:id`.
- [ ] Không thêm menu `...` và Export button đến khi action/permission API được chốt.

**Verify:** kiểm tra ít nhất project: có thumbnail, không thumbnail, completed, failed/review, duration null, language null và progress ngoài range; card luôn mở đúng detail route.

### 4. Project overview — `frontend/src/components/projects/ProjectOverviewPanel.tsx`

Mục đích: dựng cột phải của wireframe bằng aggregate từ cùng mảng projects, không thêm request hoặc data giả.

- [ ] `ActiveProjectsMetric`: count status non-terminal.
- [ ] `NeedsReviewMetric`: count `needs_attention` hoặc `awaiting*`.
- [ ] `CompletedMetric`: count `completed`/`done` trong toàn bộ list hiện tại; label không ghi “this week”.
- [ ] Click metric áp status tab tương ứng để lọc grid, hoặc không clickable nếu interaction làm UI phức tạp hơn nhu cầu.
- [ ] Không dựng RecentActivityPanel, RecentActivityItem hay View all activity cho đến khi backend có activity endpoint gồm timestamp/project/actor.

**Verify:** tổng metric thay đổi đúng khi response API thay đổi và không chứa activity/số liệu wireframe mẫu.

### 5. Upload modal — `frontend/src/components/projects/CreateProjectModal.tsx`

Mục đích: thay primary create flow bằng upload tại chỗ, gọi endpoint multipart thật.

- [ ] Render modal khi `isModalOpen`; dùng native `<dialog>` hoặc overlay React tối giản, không thêm dependency.
- [ ] Có close button, Escape/backdrop theo pattern modal hiện có (nếu có), và restore focus cho nút mở modal.
- [ ] `UploadFileInput`: native input nhận video; hiển thị tên/kích thước file sau khi chọn. Drag/drop chỉ thêm nếu native input không đáp ứng wireframe sau review.
- [ ] `WorkflowSelector`: localize/highlight, dùng giá trị backend chấp nhận.
- [ ] `RightsConfirmation`: checkbox bắt buộc; không tự gửi `rights_confirmed: true` khi người dùng chưa xác nhận.
- [ ] Submit bị disable khi không có file, chưa xác nhận quyền hoặc request đang chạy.
- [ ] Submit tạo `FormData`, gọi `createProjectFromUpload()`, hiện lỗi validation/API trong modal.
- [ ] Khi response `202` thành công: đóng modal, reset form, gọi callback `onCreated` để reload list.

**Verify:** upload video thật tạo project, lỗi API vẫn giữ modal + báo lỗi, submit liên tiếp không tạo request duplicate.

### 6. Styling, copy và accessibility — `global.css`, i18n

- [ ] Dùng Tailwind v4 cho layout, gap, responsive breakpoints, sizing và spacing.
- [ ] Dùng CSS variables hiện có (`--color-*`) và chỉ thêm semantic styles vào `global.css` khi cần hover, pseudo-element hoặc style card/modal lặp lại.
- [ ] Không thêm Tailwind/PostCSS config hoặc dependency mới.
- [ ] Bổ sung bản dịch đồng thời trong `src/i18n/locales/en.json` và `vi.json`; không hardcode copy mới trong TSX.
- [ ] Button, select, input, tab và modal có label/aria phù hợp, visible keyboard focus và tương phản dark theme.
- [ ] Kiểm tra layout ở mobile, tablet và desktop; cột overview được stack xuống dưới grid khi thiếu chỗ.

**Verify:** không có layout inline style không cần thiết; keyboard có thể mở/đóng modal và thao tác controls; hai locale không có key thiếu.

### 7. Kiểm tra cuối và nhật ký nghiệm thu

- [ ] Chạy `npm run build` tại `tool-reup-video/frontend`.
- [ ] Chạy `npm run lint` nếu không bị block bởi lỗi môi trường có sẵn.
- [ ] Smoke test với backend local: GET `/api/projects`, thumbnail JWT, filters, empty/error state, route detail.
- [ ] Smoke test upload thật: chọn file, validation, HTTP `202` và list refresh.
- [ ] Chụp màn hình desktop + mobile bằng dữ liệu local thật để duyệt visual so với wireframe.

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Header/tabs/filters | ☐ Chưa làm | |
| Grid/project card | ☐ Chưa làm | |
| Overview thật | ☐ Chưa làm | |
| Upload modal | ☐ Chưa làm | |
| Build | ☐ Chưa chạy | |
| Lint | ☐ Chưa chạy | |
| API smoke test | ☐ Chưa chạy | |
| Upload smoke test | ☐ Chưa chạy | |
