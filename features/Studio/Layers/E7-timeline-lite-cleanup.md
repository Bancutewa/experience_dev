# E7: Timeline lite / nâng cao + gộp render về một luồng

> Plan: §4 (GĐ 7). Phụ thuộc: E4 (và nên sau E5/E6 để timeline nâng cao đã ổn định).
> Mục tiêu: người dùng phổ thông thấy timeline đơn giản, ai cần thì bật edit nâng cao; render chỉ còn một luồng theo layer.
> Ghi lại 2026-12-04, **chưa làm**.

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
- [ ] ⏸ Layer bị ẩn khỏi timeline lite (ảnh, chữ, làm mờ, Transcript khi song ngữ) vẫn được render. Có báo cho người dùng không (ví dụ "có N layer khác")?
- [ ] ⏸ Lưu lựa chọn lite / nâng cao ở đâu: trình duyệt (localStorage), tài khoản, hay project (`document_json`)?
- [ ] ⏸ Lite có cho sửa câu thoại (kéo, kéo mép, tách) + undo như hiện tại, hay chỉ xem và tua?
- [ ] ⏸ Mobile dùng lite luôn hay giữ giao diện riêng?

### T7.2 Tách khung timeline chung
- [ ] Toolbar, thước, đầu phát, cuộn thành component chung; timeline nâng cao dùng lại, không đổi hành vi (test E1/E3 vẫn pass).

### T7.3 Timeline lite
- [ ] Component lite theo các điểm đã chốt ở T7.1.
- [ ] Nút chuyển lite / nâng cao trên timeline, mặc định lite. Chữ qua `t()`, không màu cứng.

### T7.4 Test
- [ ] vitest: chuyển qua lại giữ nguyên dữ liệu, undo/redo chung, lite không hiện header layer.
- [ ] Chrome: thao tác cơ bản trên lite, chuyển sang nâng cao thấy đủ layer.

## B. Gộp render về một luồng (BE + worker)

**Yêu cầu (user, 2026-12-04):** bỏ hẳn luồng render cũ. **Không giữ file / nhánh render mới song song** mà sửa thẳng vào render cũ: đây là thay đổi cách render, không phải vá thêm.

Hiện trạng sau E4 (2 luồng, chọn theo `options.layer_ass`):
- `application/studio_render_layers.py` (file riêng) + nhánh `layers is None` trong `studio_operations._create_render_job`.
- Worker `render/run.py`: nhánh có / không có `config.overlays`; vẫn nhận `text_overlay_ass`.
- `editor._transform_pass`: nhánh `overlays` và nhánh cũ `subtitle_path` → `text_overlay_path` → logo.
- Schema render vẫn nhận `text_overlay_ass`.

### T7.5 Một luồng render
- [ ] Gộp logic của `studio_render_layers.py` vào code render hiện có (`_create_render_job`), xóa file riêng.
- [ ] Bỏ nhánh render cũ ở Main, worker và `editor` (đọc `blur.json`/`logo.json`, `text_overlay_ass`, đốt input `subtitle`). Mọi render đọc `tracks`.
- [ ] Bỏ `text_overlay_ass` khỏi schema render; `layer_ass` thành phần bắt buộc của contract.
- [ ] ⏸ Input `subtitle` (snapshot `.ass`): còn cần cho render không, hay chỉ giữ làm file .ass tải về.
- [ ] Chỉ làm khi bản FE gửi `layer_ass` đã chạy production đủ lâu (không còn tab SPA cũ).
- [ ] Sửa / xóa test của luồng cũ (`test_editor_text_overlay.py`, phần `text_overlay_ass` trong `test_studio_render_compute_dispatch.py`, `test_render_worker_process.py`).

## Xong khi
Mặc định thấy timeline lite, bật nâng cao thấy đủ layer, cùng một dữ liệu; render chỉ còn một luồng theo layer, không còn file / nhánh render song song.
