# Day 7 — Inspector Style, Advanced Segments & UI Polish

> **Ngày plan:** 2026-08-08  
> **Estimate:** 8 giờ / 1 developer  
> **Wireframe UI:** `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png`  
> **Plan gốc:** `tian-context/features/localization/STUDIO_SUBTITLE_BREAKDOWN.md` (Ngày 7)  
> **Code app:** `tool-reup-video/frontend`

---

## Mục tiêu

Tiếp nối thành công của Day 5 (kéo thả timeline) và Day 6 (inline edit text), Day 7 sẽ hoàn thiện các tính năng nâng cao của Studio và đánh bóng (polish) giao diện tổng thể:

1. **Inspector Style Panel:** Bổ sung tab "Style" vào thanh công cụ để chỉnh Font, Cỡ chữ, Màu sắc, Vị trí (Position) và Hiệu ứng (Animation) của phụ đề.
2. **Advanced Segment Editing:** Hỗ trợ Thêm (Add) / Xóa (Delete) đoạn phụ đề, và chỉnh sửa thời gian (Start/End) bằng số trực tiếp.

**End-value Day 7:** Một trải nghiệm Studio hoàn chỉnh, nơi user không chỉ chỉnh được nội dung phụ đề mà còn thiết kế được phong cách hiển thị (Style) và quản lý được cấu trúc đoạn (Add/Delete).

---

## Ý tưởng sản phẩm (scope điều chỉnh)

Trong plan gốc, phần "Tương tác kéo thả (Drag) và đổi độ dài (Resize) segment" thuộc Day 7, nhưng chúng ta **đã hoàn thành** xuất sắc ở Day 5. Vì vậy, Day 7 sẽ dồn lực vào Inspector Style và hoàn thiện UI.

| Trong Day 7 | Ngoài Day 7 |
|---|---|
| Tích hợp Editor Style vào tab Subtitles | Undo/Redo |
| Form tuỳ chỉnh Font, Color, Size, Position | Lưu template Style API server |
| Chức năng Xóa (Delete) / Thêm (Add) segment | Auto-split text quá dài |
| Sửa Start/End bằng số input | Timeline multi-track video phức tạp |

---

## Kế hoạch triển khai (chi tiết task)

Tổng **~6.5h**. Làm theo thứ tự 7.1 → 7.3.

---

### 7.1 — Inspector Subtitle Style Panel — `2.5h`

**Mục đích:** Cung cấp công cụ chỉnh sửa phong cách phụ đề ngay khi user ở tab Subtitles.

**Việc:**
- Trong `StudioInspector.tsx`, khi `selectedTool === 'subtitles'`, bổ sung UI dạng form nhỏ gọn (High Density) cho các tuỳ chọn thiết kế bên cạnh nút Export ASS hiện tại:
  - Font family (Inter, Roboto, Arial...)
  - Font size (Small, Medium, Large, Custom px)
  - Color (Chữ & Viền/Nền)
  - Position (Bottom, Top, Middle)
- Lưu cấu hình Style vào state trong `StudioContext` (hoặc page state), persist `localStorage`.

---

### 7.2 — Apply Subtitle Style vào Video Overlay — `1.5h`

**Mục đích:** Kết nối data Style từ 7.1 vào giao diện hiển thị thật.

**Việc:**
- [x] Inject các thuộc tính CSS tương ứng vào thẻ overlay phụ đề trên `StudioVideoPlayer.tsx`.
- [x] Hỗ trợ render đúng vị trí (top/bottom) và màu sắc đã chọn.

---

### 7.3 — Advanced Segment Operations (Add/Delete/Time) — `2.5h`

**Mục đích:** Cung cấp quyền kiểm soát số lượng và timing chính xác bằng số.

**Việc:**
- [x] **Delete:** Nút "Thùng rác" ở cuối mỗi dòng trong `StudioSegmentsTable` (hoặc nhấn Delete khi focus row). Cập nhật `updateSegments`.
- [x] **Add:** Nút "Add segment" ở footer bảng, tạo segment rỗng ở cuối video hoặc sau segment hiện tại.
- [ ] **Numeric Time:** (Tùy chọn/P2) Nếu user click vào số Start/End trong bảng, biến thành ô input nhỏ (như Day 6 text) để nhập số chuẩn xác. Cập nhật `updateSegments`.

---

## Rủi ro & mitigation

| Rủi ro | Mitigation |
|---|---|
| Style CSS conflict với Tailwind | Dùng inline-style `style={{ color: ..., fontSize: ... }}` cho phần tử overlay |
| Add segment làm rối logic active | Đảm bảo segment mới có id unique (ví dụ `Date.now()`) và sort lại mảng theo `start` |
| Xóa active segment gây lỗi | Reset `activeSegmentId` về `null` nếu segment bị xóa |
