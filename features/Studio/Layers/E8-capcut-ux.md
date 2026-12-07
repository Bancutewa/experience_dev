# E8: Nâng cấp UX Timeline & Preview chuẩn CapCut Web

> Phụ thuộc: E5 (và E6 cho các phần áp dụng lên nhiều nguồn video/âm thanh).
> Mục tiêu: bổ sung các thao tác trực quan đặc trưng của CapCut Web (hít nam châm, bấm trực tiếp trên preview, sóng âm/thumbnail, chỉnh theo từng clip, chuyển cảnh cơ bản).
> Ghi lại 2026-12-07, **chưa làm**.

## T8.1 Hít nam châm (Snapping / Magnet) + đường gióng dọc
- [ ] Nút bật/tắt **Magnet (Hít nam châm)** trên toolbar timeline (mặc định bật).
- [ ] Khi kéo clip, kéo mép (trim), hoặc kéo đầu phát: tự hít vào đầu phát, mép trái/phải của clip ở các layer khác, và mốc bắt đầu/kết thúc câu thoại/dịch trong ngưỡng pixel (ví dụ `6–8px`).
- [ ] Hiện đường gióng dọc mảnh khi đang hít để user thấy rõ khớp với mốc nào.

## T8.2 Chọn & kéo trực tiếp mọi đối tượng trên Preview
- [ ] Click trực tiếp vào chữ **Transcript**, **Translate**, **Ảnh**, **Chữ**, **Làm mờ**, hoặc **Video** trên khung preview để chọn luôn layer/clip tương ứng (tự sync selection xuống timeline), không cần bấm chọn trên timeline trước.
- [ ] Kéo vị trí trên preview có đường gióng căn giữa ngang/dọc (center guides) và hít nhẹ vào tâm khung hình.

## T8.3 Waveform (sóng âm) & Filmstrip (thumbnail video)
- [ ] **Waveform**: giải mã nhanh peaks của file voiceover / audio (Web Audio API / cache theo URL) và vẽ sóng âm lên clip Lồng tiếng / Âm thanh trên timeline để dễ nhìn chỗ ngắt hơi khi cắt `Ctrl+B`.
- [ ] **Filmstrip**: vẽ dải ảnh thu nhỏ theo khung hình trên clip Video nguồn (tái sử dụng thumbnail / canvas sample theo mức zoom, lazy theo viewport).

## T8.4 Chỉnh theo từng clip (Speed / Volume / Fade)
- [ ] **Backend + Schema**: mở rộng `StudioMediaClip` thêm `speed` (giới hạn hợp lý, ví dụ `0.25x–4x`), `fadeIn`, `fadeOut` (giây); cập nhật `editor.py` áp `setpts`/`atempo` và `afade` cho từng clip.
- [ ] **Frontend**: panel thuộc tính clip Video/Âm thanh/Lồng tiếng cho chỉnh tốc độ, âm lượng, và fade in/out theo từng clip (vào undo, preview phát khớp).

## T8.5 Thao tác nhanh trên Timeline (Box select, Context menu, Transition)
- [ ] **Quét chuột chọn nhiều clip (Marquee / Box select)** trên cùng layer hoặc nhiều layer để kéo nhóm / xóa nhóm.
- [ ] **Menu chuột phải (Context menu)** trên clip: Tách tại đầu phát, Nhân bản, Sao chép, Xóa, Tắt/bật tiếng, Đặt lại transform.
- [ ] **Chuyển cảnh cơ bản (Transition)** giữa 2 clip video liền kề: Crossfade / Fade to black (schema lưu trên ranh giới clip hoặc `transitionOut`, BE nối bằng `xfade` / `acrossfade`).

## T8.6 Nâng cao (để sau khi T8.1–T8.5 ổn định)
- [ ] ⏸ **Animation in/out** cơ bản cho chữ/ảnh (Fade, Slide, Pop).
- [ ] ⏸ **Keyframe** cơ bản cho `scale` / `x` / `y` / `opacity` trên clip video (zoom mượt kiểu Ken Burns).

## T8.7 Test & Nghiệm thu
- [ ] vitest: snap logic, chọn trực tiếp trên preview, box select, context menu, undo/redo.
- [ ] pytest + FFmpeg thật: speed/fade từng clip và transition khớp độ dài + hình/tiếng.
- [ ] Nghiệm thu tay trên trình duyệt và xuất file MP4 đối chiếu với preview.

## Xong khi
Timeline có snap + waveform/filmstrip, preview click-chọn-kéo trực tiếp mọi layer, chỉnh được speed/volume/fade theo từng clip và chuyển cảnh cơ bản, file xuất khớp preview.
