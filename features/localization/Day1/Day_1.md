# Day 1: Dashboard List & Upload Modal

## Mục tiêu (Goal)
Làm lại giao diện trang Danh sách Project (`Projects.tsx`) từ dạng List đơn giản (hiện tại) sang dạng Grid Cards bám sát bản thiết kế (`projects-list.png`).
Thay thế quy trình "Tạo project mới" (hiện tại đang redirect sang `/projects/new`) bằng một Upload Modal tĩnh bật lên trực tiếp tại trang list.

## 1. Cấu trúc dữ liệu API hiện tại
Backend đã trả về đủ dữ liệu qua `GET /api/projects`. Format `ProjectDto` (xem tại `project_presenters.py`):
- `id`, `title`
- `cover_output_id`: Dùng lấy thumbnail ảnh.
- `status` (completed, failed, needs_attention, paused...)
- `progress` (0 - 100)
- `duration_seconds` (thời lượng video)
- `source_language` và `localization_variants`: Xác định luồng ngôn ngữ (VD: EN → VI).
- `updated_at`: (Nếu chưa có ở JSON, sẽ fallback hoặc dùng dummy tạm tới khi có, hiện tại `Project` model không expose ngày giờ update, tôi sẽ kiểm tra lại model hoặc chỉ ẩn nó đi).

**API upload (`POST /api/projects/upload`)**:
- Nhận `multipart/form-data` gồm `video` (file), `workflow_type` ("localize" / "highlight"), `rights_confirmed` (boolean).

## 2. Các thay đổi chi tiết (File Breakdown)

### 2.1 File `frontend/src/pages/Projects.tsx`
- **Xóa thẻ List cũ (`<ul className="project-list">`)**.
- **Xây dựng Grid layout mới (`<div className="projects-grid">`)**:
  - Giao diện Card bám sát template:
    - Vùng ảnh thumbnail (Top): Dùng component `ProjectCoverThumb` có sẵn nhưng thêm class overlay duration ở góc dưới bên phải.
    - Title + Status badge.
    - Row hiển thị tiến trình: Thanh Progress bar mỏng + text phần trăm (Ví dụ: 76%).
    - Row cập nhật cuối cùng: Icon clock + "Updated 2h ago".
    - Row Actions: Nút "Continue" hoặc "Open" tùy theo trạng thái, và dấu ba chấm (`...`).
- **Thêm State cho Modal**:
  - `const [isModalOpen, setIsModalOpen] = useState(false)`
  - Đổi sự kiện nút "Create Project" (hoặc "Tạo project") từ thẻ `<Link to="/projects/new">` thành `<button onClick={() => setIsModalOpen(true)}>`.

### 2.2 Tạo component mới `frontend/src/components/CreateProjectModal.tsx`
`C:\project\tool-cutclip\tool-reup-video-context\docs\design-wireframe\create-project-modal.png`
- Dialog Modal overlay đen mờ toàn màn hình.
- Khung Modal "Add source to project".
- UI chia làm 2 tabs (hoặc chỉ phần Upload File tuỳ MVP):
  - **Upload file**: Vùng kéo thả file video (Kích hoạt `input type="file"`). Hiển thị tiến độ chọn file.
  - Sau khi chọn file, nhấn nút Submit (Add Source).
- Tích hợp hàm API `createProjectFromUpload` từ `api/projects.ts`.
- Gửi lên form bao gồm `rights_confirmed: true`, `workflow_type: "localize"`.
- Đợi API chạy xong -> Đóng modal, refresh lại danh sách `Projects.tsx`.

### 2.3 File CSS `frontend/src/styles/global.css` (hoặc `projects.css`)
- Khai báo CSS Grid cho `.projects-grid`: `display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px;`.
- Định dạng `.project-card`: `border-radius: 12px`, nền sẫm `#151B28`, hover effect bóng mờ viền.
- Định dạng progress bar: Nền mờ, lõi màu xanh teal (`#00E5FF`).

## 3. Các bước thực thi dự kiến
1. Tạo component `CreateProjectModal.tsx` với UI kéo thả file đơn giản.
2. Tích hợp `CreateProjectModal` vào `Projects.tsx`. Nối luồng call API `createProjectFromUpload`. Chạy thử đảm bảo up file thành công và refresh list.
3. Chuyển sang chỉnh CSS UI Grid Card cho `Projects.tsx`. Lấy mock design template đắp vào, bind data thực từ API lên Card.
4. Căn chỉnh hiển thị thẻ badge status, format lại chuỗi thời gian video (duration_seconds -> `MM:SS`).

---
*(Hãy review plan này, nếu bạn đồng ý tôi sẽ tiến hành tạo/sửa từng file như đã nêu ở mục 2 và 3)*

## 4. Review sau khi đọc code thật (2026-08-05)

- Wireframe `projects-list.png` là toàn bộ shell (sidebar, top bar, overview/activity) và grid 4 cột; phạm vi Day 1 hiện tại nên giữ shell/layout đang có, tập trung chuyển danh sách project thành grid card responsive. Không thêm sidebar/overview/activity mới nếu chưa có yêu cầu riêng.
- `GET /api/projects` đã có thật và trả `ProjectDto` qua `project_json()`. Có: `title`, `cover_output_id`, `status`, `stage`, `progress`, `duration_seconds`, `source_language`, `localization_variants`, `workflow_type`... Không có `updated_at`; không được tạo mock/fallback thời gian. Card sẽ ẩn dòng “Updated …” hoặc chỉ hiển thị dữ liệu có thật.
- `ProjectCoverThumb`, `fetchMediaObjectUrl()` và `outputThumbnailUrl()` đã tồn tại; tái sử dụng để thumbnail đi qua JWT, không tạo cơ chế fetch mới.
- `POST /api/projects/upload` nhận `video`, `workflow_type`, `rights_confirmed`, cùng các field tùy chọn (`diarization_enabled`, `preset`, `title`...). Endpoint trả `202` và body project; dùng `createProjectFromUpload()` hiện có, sau thành công đóng modal và gọi lại `listProjects()`.
- Không cần sửa backend/API type cho Day 1. `ProjectDto` hiện chưa có `updated_at`; nếu wireframe bắt buộc trường này thì phải tạo task backend riêng, không dùng dummy.
- Nút card có thể điều hướng tới route project hiện có (`/projects/:id`); chỉ dùng “Continue/Open” làm nhãn UI, không giả lập action mới. Menu `...` để ngoài MVP nếu chưa có API/action tương ứng.

## 5. Plan đã hiệu chỉnh để duyệt

1. **Audit contract & existing UI (0.5h):** chốt mapping từ `ProjectDto` sang card; xác định status class, duration `MM:SS`, language từ `source_language` và `localization_variants`; xác nhận route detail và quyền `canCreateProject`.
2. **Projects grid (2.5h):** sửa `Projects.tsx` từ `<ul>` sang responsive grid; giữ loading/error/empty state và thumbnail component; bind 100% dữ liệu API, không mock; card gồm thumbnail + duration (nếu có), title, status, language flow, progress, action link.
3. **Upload modal MVP (2.5h):** tạo `CreateProjectModal.tsx` tối giản với native file input/drop zone, rights confirmation, workflow selector (localize/highlight), submit/error/loading; gọi `createProjectFromUpload()` thật; đóng modal và refresh list khi thành công. Không redirect sang `/projects/new` từ nút chính.
4. **Styling (1.5h):** dùng Tailwind CSS v4 đã được cấu hình qua `@tailwindcss/vite` cho grid, spacing và responsive (1–4 cột); giữ CSS variables/dark theme hiện có. Chỉ bổ sung semantic component styles trong `global.css` khi cần (`.projects-grid`, `.project-card`, modal/badge), không thêm dependency hoặc thay toàn bộ design system.
5. **Verification (1h):** chạy typecheck/build hiện có; với backend đang chạy, kiểm tra GET list, thumbnail có/không có, empty/error, upload 202 và refresh; ghi rõ giới hạn nếu không thể chạy API cục bộ.

### Acceptance criteria

- Trang list hiển thị grid card giống cấu trúc wireframe, responsive, không còn list row cũ.
- Dữ liệu card và thumbnail đến từ API thật; không có mock `updated_at`/thumbnail/title.
- Upload bằng modal gọi đúng `POST /api/projects/upload`, hiển thị lỗi API, và refresh list sau thành công.
- Không phá vỡ auth, empty/error state, route detail hiện có; `npm` build/typecheck pass.

Chỉ bắt đầu sửa code sau khi plan này được duyệt.

## 6. Checklist theo dõi triển khai

### A. Chuẩn bị và xác nhận phạm vi

- [ ] Xác nhận branch/app code cần sửa là `tool-reup-video/frontend`.
- [ ] Đọc `AGENTS.md`, `product/current-scope.md`, `board/progress.md` và task FE liên quan trước khi code.
- [ ] Xác nhận không sửa backend vì các endpoint cần thiết đã tồn tại.
- [ ] Xác nhận không dùng mock data, không tạo `updated_at` giả.
- [ ] Chốt phạm vi UI Day 1: grid project + upload modal; không triển khai sidebar/overview/activity mới.

### B. API và kiểu dữ liệu

- [ ] Kiểm tra `ProjectDto` mapping: `id`, `title`, `cover_output_id`, `status`, `stage`, `progress`, `duration_seconds`, `source_language`, `localization_variants`, `workflow_type`.
- [ ] Tái sử dụng `listProjects()` cho GET `/api/projects`.
- [ ] Tái sử dụng `createProjectFromUpload()` cho POST `/api/projects/upload`.
- [ ] Gửi `video` bắt buộc bằng `FormData`.
- [ ] Gửi `workflow_type` (`localize` hoặc `highlight`).
- [ ] Gửi `rights_confirmed` và chỉ hiển thị upload thành công khi API trả kết quả hợp lệ.
- [ ] Xử lý trạng thái `202`, loading và lỗi API trong modal.

### C. Chuyển Project list thành grid

- [ ] Sửa `frontend/src/pages/Projects.tsx`.
- [ ] Giữ nguyên auth guard `canCreateProject`.
- [ ] Giữ nguyên loading/error/empty state hiện có.
- [ ] Thay `<ul className="project-list">` bằng grid card.
- [ ] Dùng `ProjectCoverThumb` hiện có, không tạo thumbnail fetch mới.
- [ ] Hiển thị placeholder khi project không có `cover_output_id` hoặc thumbnail lỗi.
- [ ] Hiển thị title thật từ API; fallback chỉ dùng bản dịch “untitled” theo id, không hardcode mock title.
- [ ] Hiển thị status badge theo các status backend thực tế.
- [ ] Hiển thị progress bar và phần trăm từ `progress`.
- [ ] Format `duration_seconds` thành `MM:SS` nếu có; ẩn nếu null.
- [ ] Hiển thị language flow từ `source_language` → `localization_variants` nếu dữ liệu có.
- [ ] Điều hướng card/action tới route project detail hiện có.
- [ ] Không thêm action menu nếu chưa có API/action backend tương ứng.

### D. Upload modal

- [ ] Tạo `frontend/src/components/CreateProjectModal.tsx`.
- [ ] Dùng native `<dialog>` hoặc overlay React tối giản, không thêm thư viện modal.
- [ ] Có nút đóng và đóng khi submit thành công.
- [ ] Có native file input cho video.
- [ ] Hỗ trợ chọn file bằng click; drag-and-drop chỉ thêm nếu không làm tăng đáng kể complexity.
- [ ] Hiển thị tên file/kích thước sau khi chọn.
- [ ] Có lựa chọn workflow `localize`/`highlight` với giá trị mặc định phù hợp.
- [ ] Có checkbox xác nhận quyền sử dụng (`rights_confirmed`).
- [ ] Disable submit khi thiếu file, chưa xác nhận quyền hoặc đang submit.
- [ ] Hiển thị lỗi validation/API ngay trong modal.
- [ ] Sau upload thành công gọi callback refresh danh sách project.

### E. Tích hợp modal vào trang list

- [ ] Thêm state `isModalOpen` trong `Projects.tsx`.
- [ ] Đổi nút Create Project từ `<Link to="/projects/new">` thành button mở modal.
- [ ] Giữ link `/projects/new` ở nơi khác nếu route cũ còn được dùng bởi flow khác.
- [ ] Truyền callback `onCreated` hoặc `onSuccess` để reload `listProjects()`.
- [ ] Đảm bảo modal chỉ hiển thị khi `canCreateProject` là true.

### F. Styling theo chuẩn dự án

- [ ] Dùng Tailwind v4 utilities cho grid, gap, responsive columns, spacing và layout.
- [ ] Tái sử dụng CSS variables trong `global.css` (`--color-*`).
- [ ] Chỉ thêm semantic classes trong `global.css` khi style lặp lại hoặc cần pseudo-state.
- [ ] Không thêm Tailwind config/PostCSS config mới nếu cấu hình hiện tại đã đủ.
- [ ] Không dùng inline style cho layout; chỉ cho giá trị động như progress width nếu cần.
- [ ] Giữ dark shell, border, radius, teal/purple accent hiện có.
- [ ] Kiểm tra card responsive từ mobile đến desktop.
- [ ] Bổ sung focus-visible và label/aria cho modal, file input, nút hành động.

### G. Kiểm thử và nghiệm thu

- [ ] Chạy `npm run build` trong `tool-reup-video/frontend`.
- [ ] Chạy lint hiện có nếu không bị lỗi môi trường.
- [ ] Với backend local chạy thật, kiểm tra GET `/api/projects`.
- [ ] Kiểm tra danh sách rỗng và lỗi GET.
- [ ] Kiểm tra project có thumbnail và không có thumbnail.
- [ ] Kiểm tra status/progress/duration/language null hoặc không hợp lệ không làm crash UI.
- [ ] Kiểm tra upload file thật tới `/api/projects/upload`.
- [ ] Kiểm tra lỗi upload và retry không tạo duplicate submit ngoài ý muốn.
- [ ] Kiểm tra danh sách tự refresh sau upload thành công.
- [ ] Kiểm tra route detail/card action không bị phá vỡ.
- [ ] Ghi lại kết quả build, lint và smoke test vào phần nghiệm thu bên dưới.

### H. Nhật ký nghiệm thu

| Hạng mục | Kết quả | Ghi chú |
|---|---|---|
| `npm run build` | ☐ Chưa chạy | |
| Lint | ☐ Chưa chạy | |
| GET `/api/projects` | ☐ Chưa kiểm tra | |
| Thumbnail JWT | ☐ Chưa kiểm tra | |
| Upload file thật | ☐ Chưa kiểm tra | |
| Refresh sau upload | ☐ Chưa kiểm tra | |
| Responsive grid | ☐ Chưa kiểm tra | |
