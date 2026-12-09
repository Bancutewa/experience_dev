# E7: Timeline lite / nâng cao + gộp render về một luồng

> Plan: §4 (GĐ 7). Phụ thuộc: E4 (và nên sau E5/E6 để timeline nâng cao đã ổn định).
> Mục tiêu: người dùng phổ thông thấy timeline đơn giản, ai cần thì bật edit nâng cao; render chỉ còn một luồng theo layer.
> Ghi lại 2026-12-04. Đã triển khai local ngày 2026-12-08; chưa phát hành production.

## A. Timeline lite / nâng cao (FE)

**Ý tưởng (user, 2026-12-04):** timeline có 1 nút bật/tắt "Edit nâng cao".
- **Mặc định: lite**, giống timeline cũ: chỉ có video và phụ đề, ít chức năng, đỡ rối.
- **Nâng cao:** timeline nhiều layer như hiện tại (E1–E3).
- **2 component riêng, nhận chung data.** Bản lite chỉ hiển thị ít chức năng hơn, không phải một bộ dữ liệu khác.

**Hướng làm đề xuất:**
- Tách khung chung: toolbar (play, zoom, Fit, tốc độ, lật, khung hình), thước thời gian, đầu phát, cuộn.
- `StudioTimelineLite` và `StudioTimelineAdvanced` (= `StudioTimelineEditor.tsx` hiện tại) dựng trên khung đó, nhận cùng props / `timelineHandlers` trong `Studio.tsx`.
- Dữ liệu vẫn là `tracks` + câu thoại trong `StudioContext`, undo/redo dùng chung. Nút chuyển chỉ đổi cách hiển thị.
- Lite: 1 hàng video + 1 hàng phụ đề (layer chính: Dịch, chưa có thì Transcript). Không header layer, không đổi thứ tự / khóa / xóa layer.
- Dùng lại `timeline/` (`ClipItem`, `TrackLane`, `timelineGeometry`).

### T7.1 Chốt trước khi làm
- [x] Layer bị ẩn vẫn preview/render theo `tracks`; tooltip của nút nâng cao cho biết số layer khác.
- [x] Lưu lựa chọn ở localStorage (`studio.timeline.mode`), mặc định lite.
- [x] Lite chỉ hiện tổng quan video nguồn và phụ đề chính; sửa phụ đề bằng kéo/trim/tách/xóa, undo/redo dùng chung. Sửa clip video và nhiều layer ở nâng cao.
- [x] Phụ đề chính: ưu tiên Dịch khi có dữ liệu, nếu chưa có thì Transcript; giữ nguyên trạng thái bật/tắt layer.
- [x] Mobile giữ nguyên giao diện và hành vi hiện tại.

### T7.2 Tách khung timeline chung
- [x] Toolbar, thước, đầu phát, cuộn và logic chỉnh sửa dùng chung trong `StudioTimelineFrame`; hai component lite/nâng cao nhận cùng dữ liệu và handlers.

### T7.3 Timeline lite
- [x] Component lite theo các điểm đã chốt ở T7.1.
- [x] Nút chuyển lite / nâng cao trên timeline, mặc định lite. Chữ qua `t()`, không màu cứng.

### T7.4 Test
- [x] vitest: chuyển qua lại giữ nguyên dữ liệu, undo/redo chung, lite không hiện header layer; hàng phụ đề chính và highlight theo đầu phát.
- [x] Chrome: hiển thị hai hàng lite, chuyển nâng cao thấy đủ layer, reload giữ lựa chọn, không ghi lại tracks khi chuyển chế độ.

## B. Gộp render về một luồng (BE + worker)

**Yêu cầu (user, 2026-12-04):** bỏ hẳn luồng render cũ. **Không giữ file / nhánh render mới song song** mà sửa thẳng vào render cũ: đây là thay đổi cách render, không phải vá thêm.

Hiện trạng sau E4 (2 luồng, chọn theo `options.layer_ass`):
- `application/studio_render_layers.py` (file riêng) + nhánh `layers is None` trong `studio_operations._create_render_job`.
- Worker `render/run.py`: nhánh có / không có `config.overlays`; vẫn nhận `text_overlay_ass`.
- `editor._transform_pass`: nhánh `overlays` và nhánh cũ `subtitle_path` → `text_overlay_path` → logo.
- Schema render vẫn nhận `text_overlay_ass`.

### T7.5 Một luồng render
- [x] Gộp planner vào `studio_operations.py`, dùng tại `_create_render_job`, xóa `studio_render_layers.py`.
- [x] Main chỉ lập kế hoạch theo tracks; worker chỉ nhận overlays; editor chỉ vẽ một stack overlays. Các project cũ chưa lưu tracks dùng cơ chế tạo layer mặc định sẵn có.
- [x] Chuyển localization và project orchestrator sang overlays (phụ đề/logo) trước khi xóa các tham số renderer cũ.
- [x] Bỏ `text_overlay_ass` khỏi schema; `layer_ass` bắt buộc, cho phép `{}` khi không có script cần vẽ.
- [x] Giữ chức năng tạo/tải `.ass`; bỏ input Asset `subtitle` khỏi job render. Operation phụ đề vẫn là dependency của luồng Studio hiện tại.
- [ ] Điều kiện phát hành: FE/Main/worker phải cập nhật đồng bộ; reload tab SPA cũ, restart worker và xử lý hết job theo contract cũ trước khi rollout. Chưa thực hiện production deploy trong task này.
- [x] Cập nhật test sang contract mới; thêm kiểm tra từ chối contract cũ và watermark qua overlay stack bằng FFmpeg thật.

## Xong khi
Mặc định thấy timeline lite, bật nâng cao thấy đủ layer, cùng một dữ liệu; render chỉ còn một luồng theo layer, không còn file / nhánh render song song.

## Kiểm chứng local (2026-12-08)
- Backend: 453 test liên quan đạt, gồm render layer, nhiều nguồn, cắt/ghép, watermark bằng FFmpeg thật, dispatch/S3 và các caller dùng chung.
- Frontend: 104 test timeline/helper và 200 test trang Studio đạt (bao gồm 123 test mobile).
- Chrome E2E: lite/nâng cao, reload giữ lựa chọn, không ghi tracks khi chuyển chế độ; đã xem ảnh kiểm tra bố cục hai hàng.
- TypeScript, lint các component timeline và build production đạt.
- Ba test lỗi có sẵn được tái hiện trên HEAD trước E7, không sửa trong task này: provider TTS mặc định, CRLF/LF của snapshot ASS trên Windows, style dịch `natural` cũ. Loại riêng ba test này khỏi lượt regression backend cuối.
