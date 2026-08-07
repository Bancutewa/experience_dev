# Studio Subtitle — Breakdown

> **Cập nhật:** 2026-08-04
> **Code repo:** `../tool-reup-video` (branch `develop`)
> **Templates:** `../tool-reup-video-context/docs/design-wireframe/`
> **Estimate base:** 8 giờ/ngày, 1 developer
> **Thư viện chốt:** `@xzdarcy/react-timeline-editor` + native `<video>`

---

## Ngày 0 — Backend Audit (Đã hoàn thành)
- Smoke test Swagger, ghi nhận các endpoint pass/fail.
- Xác định được API flow (Login → Create → Review → Render → Download).

## Ngày 1 — Dashboard & Upload (Core Entry)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Project | Dashboard | Sửa layout lưới thẻ Project List (hiển thị thumbnail, trạng thái, progress) | 4 |
| Project | Upload | Sửa lại Upload Video Modal (gọi API upload/URL, không chuyển trang) | 4 |
**Tổng Ngày 1: 8h**

## Ngày 2 — Studio UI & State Setup
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | UI Studio | Setup Router (`/projects/:id/studio`) và cài thư viện cơ bản | 2 |
| Studio | UI Studio | Code khung giao diện tĩnh (Header, Tool rail trái, Panel phải) | 2 |
| Studio | UI Studio | Config Studio Context (Quản lý state player, tool đang chọn) | 2 |
| Studio | UI Studio | Setup DTO và gọi API `getProject` truyền vào Context | 2 |
**Tổng Ngày 2: 8h**

## Ngày 2.5 — Studio API: lưu manual draft (MVP)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | Data model | Thêm `StudioDocument` 1-1 với `Project`, lưu document JSON + `revision` + timestamps; đăng ký qua `Base.metadata` và migration nhẹ hiện có | 1.5 |
| Studio | API | Thêm `GET /api/projects/{project_id}/studio` và `PATCH /api/projects/{project_id}/studio`; reuse `get_owned_project`, không tạo owner check/service mới | 1.5 |
| Studio | Validation | Giới hạn schema payload, loại bỏ playback/UI transient state, kiểm tra `base_revision` và trả `409` khi conflict | 0.5 |
| Studio | Verification | Test owner boundary, empty document, PATCH tăng revision, invalid payload và revision conflict | 0.5 |
| **Tổng Ngày 2.5** |  |  | **4h** |

**Phạm vi dừng:** chỉ persist Studio document cần khôi phục sau refresh. Không thêm `StudioOperation`, generic node API, autosave, collaboration hoặc server-side undo/redo.

**Tái sử dụng backend:** `get_owned_project`, SQLAlchemy `Base`, `init_db()/migrate_schema()`, JSON column và pattern application service/presenter hiện có. Không dùng `Project.assets` và không dùng legacy `/api/jobs` cho Studio.

**Điều kiện nghiệm thu:** mở Studio không tạo job; project khác user trả `404`; project chưa có document trả empty document; PATCH không ghi đè revision mới hơn; API test và backend compile pass.

## Ghi chú bổ sung — Load dữ liệu thật vào Studio

Hiện tại không cần thêm Project API mới để load dữ liệu thật vào Studio.
`GET /api/projects/{id}` đã trả đủ phần lớn dữ liệu read-only.

| Nhóm | Dữ liệu thật | Hiển thị trong Studio |
|---|---|---|
| Project | `title`, `source_type`, `source_url`, `source_platform` | Tên project, nguồn video |
| Trạng thái | `status`, `stage`, `progress`, `error_code`, `error_message` | Badge trạng thái, progress, lỗi |
| Video | `source_media_url`, `duration_seconds` | Video player thật, thời lượng |
| Transcript | `transcript_segments[]`: `id`, `position`, `start_seconds`, `end_seconds`, `text`, `speaker` | Bảng transcript, timeline segment, seek theo segment |
| Localization | `localization_variants[]` | Danh sách ngôn ngữ, trạng thái subtitle/voice |
| Subtitle/translations | Segment có `text`, `subtitle_text`, `spoken_text`, timing fields | Subtitle track hoặc bảng bản dịch |
| Voice/timing | `voice_status`, `voice_duration`, `tempo`, `planned_start/end`, `timing_status` | Tình trạng voice và timing nếu project đã chạy localization |
| Highlights | `highlights[]`: thời gian, title, score, selected | Highlight markers hoặc clip list |
| Outputs | `outputs[]`: language, audio mode, status, progress, title | Danh sách output/render đã có |
| Audio | `background_audio_url` nếu đã tách audio | Preview background audio |

### Ranh giới hiển thị

- Reuse `GET /api/projects/{id}` và source-media endpoint hiện có.
- Hiển thị dữ liệu thật; nếu field không có thì hiển thị empty state.
- Không tạo mock transcript, confidence, file size, asset file hoặc workflow status.
- Không trộn transcript gốc với localization variant; hiển thị variant/ngôn ngữ riêng.
- Không cần mở rộng `ProjectDto` chỉ để phục vụ Studio read-only.
- `localStorage` hoặc Studio draft API chỉ dành cho state chỉnh sửa, không làm nguồn dữ liệu project.

Đây là scope bổ sung sau Day 2, phù hợp triển khai trước timeline/editing. Khi triển khai cần loại bỏ fallback mock trong `studioSegmentStore.ts` và các giá trị hardcode trong Studio UI.

## Ngày 3 — Video Player & Subtitle Render (MVP Goal)
| Module | Feature | Task | Giờ | Status |
|---|---|---|---:|---|
| Studio | Video | Custom Video Player component (transport controls, responsive layout) | 3 | **Done (MVP)** — `StudioVideoPlayer` (native `<video>`; sẵn sàng thay bằng lib sau) |
| Studio | Video | Đồng bộ thời gian video với Studio Context (`currentTime`) | 1 | **Done** |
| Studio | Subtitle | Parse và load Subtitle Data từ Context vào format hiển thị | 2 | **Done** |
| Studio | Subtitle | Tạo Subtitle Overlay hiển thị text lên trên Video player | 2 | **Done** |
**Tổng Ngày 3: 8h** *(Tới đây: User có thể upload, mở studio, xem video có chữ chạy)* — **MVP đạt** (2026-08-07).

## Ngày 4 — Export Flow & Save (Core Completion)
| Module | Feature | Task | Giờ | Status |
|---|---|---|---:|---|
| Studio | Backend API | Tích hợp UI gọi `PATCH /api/projects/{id}/studio` và xử lý saved/conflict state | 2 | **Deferred** — backend draft có; Save UI chưa (chấp nhận đủ end-value qua Export) |
| Studio | UI Studio | Nút Save & Status indicator (Saving, Saved, Unsaved) | 1 | **Deferred** (Save still disabled) |
| Studio | Export | Modal xác nhận Export & Gọi API Render | 2 | **Done** — `StudioExportModal` + Studio render operation |
| Studio | Export | Polling tiến độ Render & Nút Download kết quả (MP4, ASS) | 3 | **Done** (+ JSON ×2, ZIP) |
**Tổng Ngày 4: 8h** *(Tới đây: Hoàn thiện luồng MVP tối thiểu mang lại end-value)* — **Export path closed** (2026-08-07); Save draft UI optional later.

## Ngày 5 — Timeline Integration (Secondary)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | Timeline | Tích hợp `react-timeline-editor` (layout ruler, video track) | 3 |
| Studio | Timeline | Đồng bộ Playhead giữa Timeline và Video Player | 2 |
| Studio | Timeline | Render các khối Subtitle lên Timeline track | 3                                                                                                                                                         
**Tổng Ngày 5: 8h**

## Ngày 6 — Subtitle Table & Text Edit (Secondary)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | Subtitle | Dựng UI Segments Table (cột thời gian, text gốc, text dịch) | 3 |
| Studio | Subtitle | Click dòng table → Seek video & highlight timeline | 2 |
| Studio | Subtitle | Chức năng Edit Text Inline (Sửa phụ đề) & update state | 3 |
**Tổng Ngày 6: 8h**

## Ngày 7 — Timeline Interactions & Polish (Secondary)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | Timeline | Tương tác kéo thả (Drag) và đổi độ dài (Resize) segment trên Timeline | 3 |
| Studio | Subtitle | Panel Inspector bên phải (form sửa chi tiết text & timing) | 2 |
| Project | Dashboard | Hoàn thiện các phần UI phụ (Sửa Sidebar dark theme, Top bar) | 3 |
**Tổng Ngày 7: 8h**
