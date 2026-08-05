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

## Ngày 3 — Video Player & Subtitle Render (MVP Goal)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | Video | Custom Video Player component (transport controls, responsive layout) | 3 |
| Studio | Video | Đồng bộ thời gian video với Studio Context (`currentTime`) | 1 |
| Studio | Subtitle | Parse và load Subtitle Data từ Context vào format hiển thị | 2 |
| Studio | Subtitle | Tạo Subtitle Overlay hiển thị text lên trên Video player | 2 |
**Tổng Ngày 3: 8h** *(Tới đây: User có thể upload, mở studio, xem video có chữ chạy)*

## Ngày 4 — Export Flow & Save (Core Completion)
| Module | Feature | Task | Giờ |
|---|---|---|---|
| Studio | Backend API | Tích hợp gọi API Save Draft (nếu có update) | 2 |
| Studio | UI Studio | Nút Save & Status indicator (Saving, Saved, Unsaved) | 1 |
| Studio | Export | Modal xác nhận Export & Gọi API Render | 2 |
| Studio | Export | Polling tiến độ Render & Nút Download kết quả (MP4, ASS) | 3 |
**Tổng Ngày 4: 8h** *(Tới đây: Hoàn thiện luồng MVP tối thiểu mang lại end-value)*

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
