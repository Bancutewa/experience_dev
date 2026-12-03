# E5: Cắt ghép clip video

> Plan: §3.5. Phụ thuộc: E3, E4.
> Mục tiêu: cắt video gốc thành nhiều clip, kéo thả, xóa đoạn giữa, zoom/xoay/vị trí/crop/độ mờ từng clip, file xuất đúng.
> Tham khảo OpenReel: `packages/core/src/editing/clip-fragments.ts` (`prepareClipSplit`, `createClipFragment`), `apps/desktop/src/main/project-manager/ffmpeg-args.ts` (`buildConsolidateArgs`).

## Backend trước

### T5.1 Render nối clip
- [ ] Layer Video nguồn nhiều clip: mỗi clip `-ss in -t (out − in)`, `setpts=PTS-STARTPTS` / `asetpts`, nối `concat`. Tận dụng `_segment_plan` / `_transform_in_parts` trong `editor.py`.
- [ ] ⏸ **Cần chốt:** khoảng trống giữa hai clip (do kéo thả tạo ra) thì xuất ra gì.
- [ ] Kết quả nối đi tiếp vào pipeline E4 (blur, phụ đề, ảnh, chữ, canvas).

### T5.2 Transform từng clip
- [ ] scale, x/y, rotation, opacity, crop theo `transform` của clip.

### T5.3 Test
- [ ] pytest: cắt 2 đoạn, xóa giữa, khoảng trống, transform. Render thật so độ dài và hình.

## Frontend

### T5.4 Tách clip (Ctrl+B)
- [ ] Tách clip tại đầu phát: clip trái giữ id, clip phải id mới, `in` phải = `in` cũ + độ lệch.
- [ ] Nút "Tách" trên toolbar, vào undo.

### T5.5 Sao chép / dán / nhân bản / xóa
- [ ] Ctrl+C / Ctrl+V / Ctrl+D / Delete.
- [ ] Xóa clip trong layer video: các clip sau **cùng layer** dồn lên. Layer khác giữ nguyên.

### T5.6 Kéo thả
- [ ] Cùng layer, thả chồng: nhảy sát mép trước/sau clip bị chồng (phía gần hơn), không đủ chỗ thì quay về.
- [ ] Thả vào layer khác: được trùng thời gian với layer khác, trong layer đích vẫn không chồng.
- [ ] Thả lên vùng trống phía trên: tạo layer mới cùng loại.
- [ ] So chồng theo `start` → `start + (out − in)`.
- [ ] Kéo mép trái/phải để cắt đầu/cuối clip (đổi `in`/`out`).

### T5.7 Chọn nhiều segment
- [ ] Chọn nhiều câu Transcript/Dịch/Dub rồi kéo cả cụm (để tự khớp lại sau khi xóa đoạn video).

### T5.8 Thuộc tính clip
- [ ] Modal Video: zoom/scale, vị trí, xoay, độ mờ, crop từng clip.
- [ ] Kéo/zoom trực tiếp trên preview (tay cầm như mockup).
- [ ] Preview phát đúng theo clip (nhảy `in`/`out` khi qua ranh giới clip).

### T5.9 Nghiệm thu
- [ ] vitest + Chrome: tách, xóa dồn, kéo thả 3 trường hợp, undo/redo từng thao tác.
- [ ] Xuất file thật, so với preview.

## Xong khi
Cắt / ghép / zoom trên UI và file xuất ra khớp nhau.
