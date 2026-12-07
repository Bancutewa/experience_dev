# E5: Cắt ghép clip video

> Plan: §3.5. Phụ thuộc: E3, E4.
> Mục tiêu: cắt video gốc thành nhiều clip, kéo thả, xóa đoạn giữa, zoom/xoay/vị trí/crop/độ mờ từng clip, file xuất đúng.
> Tham khảo OpenReel: `packages/core/src/editing/clip-fragments.ts` (`prepareClipSplit`, `createClipFragment`), `apps/desktop/src/main/project-manager/ffmpeg-args.ts` (`buildConsolidateArgs`).

## Backend trước

### T5.1 Render nối clip
- [x] Layer Video nguồn nhiều clip: mỗi clip `-ss in -t (out − in)`, `setpts=PTS-STARTPTS` / `asetpts`, nối `concat`. Tận dụng `_segment_plan` / `_transform_in_parts` trong `editor.py`.
- [x] ~~⏸ Cần chốt: khoảng trống giữa hai clip thì xuất ra gì.~~ → Chốt 2026-12-04 (plan §5 mục 20): layer Video nguồn **luôn dính liền**, không có khoảng trống.
- [x] Kết quả nối đi tiếp vào pipeline E4 (blur, phụ đề, ảnh, chữ, canvas).

**Kết quả T5.1** (sửa thẳng vào luồng render hiện có, không thêm file render)
- Main: `studio_render_layers.plan_render_layers` thêm `source_clips` = clip của layer video dưới cùng (`src: source`), xếp theo `start`, chỉ giữ `in` / `out` / `transform`. `studio_operations._create_render_job` gửi `job.config.clips`.
- Worker `render/run.py`: `studio_clip_edit(config.clips, độ dài nguồn)` → danh sách cắt, hoặc `None` nếu là cả video nguyên vẹn (1 clip `in` ≈ 0, `out` ≈ hết video, không transform; lệch tối đa 0,05s) hoặc layer không có clip (project tạo layer khi chưa biết độ dài) → render như trước. Có cắt thì tiến độ tính theo tổng độ dài clip.
- `editor._transform_pass(clips=…)`: mỗi clip 1 input `-ss in -t (out − in)` + `setpts=PTS-STARTPTS`, nối `concat`, rồi mọi bước cũ (blur, canvas, phụ đề, ảnh, chữ) chạy trên video đã nối. Tiếng gốc và 2 stem nền / vocals (đều theo giờ video gốc) được cắt bằng `atrim` + `apad` cho đủ dài từng clip rồi `concat`; giọng lồng và nhạc đã theo timeline nên giữ nguyên.
- Render chia phần (`RENDER_PARALLEL_PARTS`, blur nhiều nhóm): với video đã cắt, điểm chia được dời về ranh giới clip gần nhất (`_clip_cuts`) thay cho `_snap_cuts` theo khung nguồn; mỗi phần tự seek các clip của nó, timestamp bắt đầu từ đầu phần. Không có ranh giới nào thì render 1 lượt.
- Layer luôn dính liền nên không có đoạn trống; BE bỏ qua `start`, chỉ dùng thứ tự.

### T5.2 Transform từng clip
- [x] scale, x/y, rotation, opacity, crop theo `transform` của clip.

**Kết quả T5.2**
- Quy ước (dùng chung FE preview): cả khung hình được phóng `scale`, góc trên-trái đặt ở (`x`·W, `y`·H); `crop` (tỉ lệ của khung nguồn) là phần được hiện; `rotation` (độ, chiều kim đồng hồ) xoay quanh tâm phần được hiện; `opacity` để lộ nền đen phía sau. Zoom giữa khung: `scale` s, `x = y = (1 − s)/2`.
- ffmpeg (`_clip_transform_filter`): `format=rgba` → `crop` → `scale` → `colorchannelmixer=aa` → `rotate(c=none)`, rồi `overlay` lên chính khung đó đã tô đen (`drawbox`), cùng kích thước nên `concat` được. Clip không transform đi thẳng, không tốn thêm bước.

### T5.3 Test
- [x] pytest: cắt 2 đoạn, xóa giữa, khoảng trống, transform. Render thật so độ dài và hình.

**Kết quả T5.3**
- `backend/tests/test_studio_render_clips.py` (mới, 20 case, pass): `studio_clip_edit` (nguyên video / không clip / cắt / clip vượt cuối / crop full), `plan_render_layers` (thứ tự theo `start`, chỉ lấy layer video dưới cùng), dispatch (`config.clips`), worker (truyền clips; video nguyên không truyền), graph (seek từng clip + concat, cắt tiếng gốc và stem mà không cắt giọng lồng, filter transform, chia phần đúng ranh giới clip), **ffmpeg thật**: xóa đoạn giữa (độ dài hình + tiếng 4s, màu đúng), đổi thứ tự clip, clip thu nhỏ nằm trên nền đen, render chia phần khớp 1 lượt.
- "Khoảng trống": không còn trường hợp này (layer luôn dính liền).
- Thử tay thêm trên video 70s có đồng hồ: 4 clip (có zoom 1.4, xoay + mờ + crop) + blur → 1438 khung = 57,5s, khung từng clip đúng giây nguồn; chia 3 phần so với 1 lượt PSNR ~49 dB (chỉ khác do encoder khởi động lại).
- pytest nhóm `editor or render or studio_tracks or blur`: 487 pass, 1 fail + 1 error đều có trong baseline.

## Frontend

### T5.4 Tách clip (Ctrl+B)
- [x] Tách clip tại đầu phát: clip trái giữ id, clip phải id mới, `in` phải = `in` cũ + độ lệch.
- [x] Nút "Tách" trên toolbar, vào undo.

**Kết quả T5.4:** `studioClips.ts` `splitSourceClip` / `splitOverlayClip`. Ctrl+B hoặc nút kéo (icon) trên thanh timeline: nếu đang chọn clip ảnh/chữ/blur và đầu phát nằm trong nó thì tách clip đó, không thì tách clip video nguồn dưới đầu phát. Clip mỗi phần ≥ 0,1s. Một lần tách = một `editTracks` = một bước undo.

### T5.5 Sao chép / dán / nhân bản / xóa
- [x] Ctrl+C / Ctrl+V / Ctrl+D / Delete.
- [x] Xóa clip trong layer video: các clip sau **cùng layer** dồn lên. Layer khác giữ nguyên.

**Kết quả T5.5:** Có cả nút icon trên thanh timeline (Tách / Xóa / Sao chép / Dán / Nhân đôi, tooltip ghi phím tắt — user yêu cầu 2026-12-04) và bảng phím tắt đã cập nhật.
- Clip video nguồn: Ctrl+V chèn sau clip dưới đầu phát, Ctrl+D chèn ngay sau clip gốc, các clip sau dồn xuống. Cập nhật theo user 2026-12-07: được xóa cả clip cuối; `clipsEdited: true` phân biệt nguồn đã xóa hết với layer cũ chưa biết độ dài.
- Clip ảnh/chữ/blur: Ctrl+V đặt tại đầu phát, Ctrl+D đặt ngay sau clip gốc, vào layer đang chọn cùng loại (không thì layer gốc), chỗ chồng thì nhảy sát mép như kéo thả.
- ⚠️ Cần user xem lại (em tự đặt): khi dán/nhân đôi mà layer đích **không còn chỗ** thì tạo **layer mới cùng loại** thay vì bỏ qua.

### T5.6 Kéo thả
- [x] Cùng layer, thả chồng: nhảy sát mép trước/sau clip bị chồng (phía gần hơn), không đủ chỗ thì quay về.
- [x] Thả vào layer khác: được trùng thời gian với layer khác, trong layer đích vẫn không chồng.
- [x] Thả lên vùng trống phía trên: tạo layer mới cùng loại.
- [x] So chồng theo `start` → `start + (out − in)`.
- [x] Kéo mép trái/phải để cắt đầu/cuối clip (đổi `in`/`out`).

**Kết quả T5.6:**
- Layer Video nguồn (luôn dính nhau, plan §5 mục 20): kéo giữa = đổi thứ tự (`dropIndex`: kéo sang trái xét mép trái, sang phải xét mép phải, so với giữa các clip khác; rồi `moveSourceClip`); kéo mép = `trimSourceClip` (không vượt 0 → độ dài file), clip sau kéo theo. Không kéo dọc sang layer khác (user chốt để E6; khi làm thì chỗ trống dồn lại). Luật "nhảy sát mép / không chỗ thì quay về" chỉ áp cho layer ảnh/chữ/blur.
- Clip ảnh/chữ/blur: kéo tự do (cả dọc), thả: cùng layer → `placeInRow` (clip vốn đã chồng trong layer gộp cũ không chặn nhau); layer khác cùng loại → chuyển sang, vẫn không chồng; vùng trên các hàng (thước thời gian sáng lên "Thả vào đây để tạo layer mới") → layer mới; khác loại / không chỗ → quay về.
- Mỗi lần thả = một bước undo, autosave E3.

### T5.7 Chọn nhiều segment
- [x] Chọn nhiều câu Transcript/Dịch/Dub rồi kéo cả cụm (để tự khớp lại sau khi xóa đoạn video).

**Kết quả T5.7:** Ctrl/Shift+Click chọn nhiều câu ở layer Transcript và Dịch (có thể lẫn cả hai), kéo một câu thì cả cụm đi cùng, bị chặn bởi câu không chọn kề bên và 0 → hết timeline. Hai danh sách ghi cùng `coalesceKey` → một bước undo. Layer Dub hiện chỉ là **một** clip file voiceover ghép (không có từng câu trên timeline), nên kéo dub theo câu chưa áp dụng — chạy lại lồng tiếng sau khi khớp Dịch.

### T5.8 Thuộc tính clip
- [x] Modal Video: zoom/scale, vị trí, xoay, độ mờ, crop từng clip.
- [x] Kéo/zoom trực tiếp trên preview (tay cầm như mockup).
- [x] Preview phát đúng theo clip (nhảy `in`/`out` khi qua ranh giới clip).

**Kết quả T5.8:**
- Panel layer Video (`LayerVideoBody` + `StudioClipTransformForm`): Tỷ lệ (slider + %), vị trí X/Y (%, tâm), xoay, độ hiển thị, cắt viền 4 cạnh, Đặt lại. Áp cho clip đang chọn (hoặc clip duy nhất).
- Preview (`StudioClipTransformBox`): khung nét đứt + 8 tay cầm khi tạm dừng; kéo trong khung = di chuyển, tay cầm = zoom quanh tâm. Đổi liên tục trong 1s gộp một bước undo.
- Hình học CSS (`clipTransformCss`) giống hệt filter ffmpeg T5.2 (scale từ góc trên-trái, crop, xoay quanh tâm phần hiện, nền đen).
- Phát: `studioClipPlayback.ts` — mỗi `<video>` giữ danh sách clip, thời gian timeline ↔ nguồn; tới cuối clip thì nhảy `in` clip sau. Cập nhật 2026-12-07: timeline chạy đến cuối layer dài nhất; khi video đã hết hoặc bị xóa thì hình chuyển đen, đồng hồ và lồng tiếng tiếp tục chạy. Đồng hồ, thanh tua, phụ đề, voiceover theo timeline; stem nền/giọng theo nguồn và dừng khi hết nguồn; premix tắt khi đã cắt nguồn hoặc voiceover.

### T5.9 Nghiệm thu
- [x] vitest + Chrome: tách, xóa dồn, kéo thả 3 trường hợp, undo/redo từng thao tác.
- [x] Xuất file thật, so với preview.

<!-- codex-e5-acceptance -->
**Kết quả kiểm tra tiếp bằng Codex (2026-12-04, chưa hoàn tất):**
- Build lại thành công, TypeScript sạch. Vitest toàn bộ: 2.898 pass, 13 fail / 275 file; các lỗi ở seoCrawlFiles (2), LegalDocument (2), publicA11y (9), khớp baseline bàn giao. themeTokens, cleanupGuard và nhóm E5 pass trong lần chạy toàn bộ.
- Render/transcode worker đã khởi động lại và subscribe reup.render,reup.transcode bằng code mới.
- Render smoke thực tế bằng run_render trên tracks project 1 tại lúc kiểm tra: 79.877→161.4 (zoom 150%, x=y=-0.25) rồi 0→39.755, có blur và tiếng nguồn; chưa đưa phụ đề/dub/ảnh vào bản smoke và chưa kiểm tra luồng xuất đầy đủ từ UI.
- MP4 smoke: 852×480, 30 fps, video 121.299674s, audio 121.278231s, tổng clip kỳ vọng 121.278s. Đã xem khung trước/sau chỗ nối; khung đen sát cuối clip đầu có trong nguồn.
- Edge: lượt tiếp theo project 1 đã chỉ còn một clip dài 81.523s. Để kiểm tra playback, tách tại 19.94s, giữ clip đầu zoom 150% và đặt lại clip sau về 100%. Phát từ 17.89s đi qua chỗ nối đến 20.00s, nút vẫn là Tạm dừng, không nhảy về 0.
- Công cụ Computer Use lại dừng vì không xác định chắc chắn URL. Chưa undo được hai thao tác thử trên project 1 (tách clip và đặt lại transform clip sau). Chưa nghiệm thu kéo overlay giữa layer/tạo layer mới và xuất từ UI; README E5 vẫn chưa đánh dấu hoàn tất.
- Pytest toàn bộ đã kết thúc ngày 2026-12-04, đọc kết quả cuối ngày 2026-12-06: **8.278 pass, 48 fail, 50 skip, 2 error**, thời gian 31 phút 18 giây. Nhóm test_studio_render_clips không xuất hiện trong danh sách lỗi. Chưa đối chiếu toàn bộ 48 fail với baseline nên chưa kết luận mọi lỗi đều có sẵn.
- Các lỗi cần lưu ý: Bilibili lỗi import is_video_preview; ASR gặp lỗi kết nối/socket PostgreSQL; test_compute_progress_stage gặp lỗi giải mã cp1252; test_s3_asset_id_render_dispatch lệch CRLF/LF; test_studio_operations_api dùng style natural không hợp lệ; test_studio_operation_schemas kỳ vọng provider edge nhưng nhận google_economy. Chưa sửa các lỗi ngoài phạm vi nghiệm thu E5.
- Thử kết nối lại ngày 2026-12-06: không có cửa sổ native khả dụng; công cụ báo Computer Use đã bị dừng bằng phím Escape vật lý. Đã dừng điều khiển UI theo yêu cầu. Playback qua chỗ nối có bằng chứng ở lượt trước, nhưng kéo overlay, xuất đầy đủ từ UI và việc hoàn tác trạng thái thử vẫn chưa hoàn tất. T5.9 / E5 tiếp tục để chưa hoàn tất; không commit, không push.

## Đã chốt khi làm E5 (2026-12-04)
- Layer Video nguồn luôn dính liền (plan §3.5, §5 mục 20): kéo trong layer = đổi thứ tự; kéo mép / xóa thì clip sau dồn theo.
- Transcript / dịch chạy sau khi đã cắt video: giữ nguyên (thời gian theo video gốc), user tự kéo; không cảnh báo, không chặn.
- Clip của layer Video nguồn **chưa** được kéo sang layer video khác / tạo layer video mới: để E6 (khi có render video đè). Kéo sang layer khác / tạo layer mới ở E5 áp cho clip ảnh, chữ, làm mờ.

## Xong khi
Cắt / ghép / zoom trên UI và file xuất ra khớp nhau.

## Sửa theo phản hồi user 1–7 (2026-12-07)

Các quy tắc dưới đây thay thế mô tả cũ ở các mục T5.4–T5.8 khi có khác biệt.

1. Layer chỉ có âm thanh (Lồng tiếng/Âm thanh) chỉ hiển thị nút tắt tiếng, bỏ nút con mắt vì hai nút cho cùng kết quả nghe. Với bản lưu cũ có enabled=false, bấm bật tiếng sẽ bật lại layer đó.
2. Cho phép xóa clip Video nguồn cuối cùng. Timeline lấy điểm cuối lớn nhất của các layer/câu còn lại; hết hình video thì nền đen, lồng tiếng vẫn chạy, có thể pause, seek và phát lại. Render dùng cùng thời lượng và thêm nền đen/âm thanh im lặng khi cần, không làm mất phần lồng tiếng sau video.
3. Theo làm rõ của user: kéo VỊ TRÍ HIỂN THỊ chữ trên preview độc lập giữa Transcript (ngôn ngữ gốc) và Translate (Dịch). Chọn layer tương ứng trên timeline rồi kéo chữ lên/xuống khi tạm dừng. Lưu style riêng từng layer; cố định style mặc định của layer còn lại trước lần kéo đầu để không bị kéo theo. Preview và xuất ASS đọc cùng vị trí riêng. Layer bị khóa không kéo được. Bản sửa trước đó về kéo thời gian độc lập vẫn giữ nguyên.
4. Khi dịch thành công, backend tắt enabled của layer transcript (ngôn ngữ gốc), kể cả khi layer Dịch đã tồn tại. Không xóa hoặc ẩn row timeline; Dịch và Lồng tiếng giữ nguyên. Người dùng bật lại ngôn ngữ gốc bằng con mắt; reload không tự tắt lại nếu không có lần dịch mới.
5. Ẩn ba icon Sao chép/Dán/Nhân đôi khỏi toolbar. Các phím tắt Ctrl+C/V/D giữ nguyên theo yêu cầu chỉ ẩn icon.
6. Chọn phần tử mới thấy nút Cắt; nút chỉ dùng được khi đầu phát ở trong phần tử. Ctrl+B và nút Cắt chỉ tác động phần tử đang chọn, không tự cắt Video nguồn thay thế. Hỗ trợ clip Video, ảnh/chữ/blur, câu Lời thoại/Dịch và lát cắt file voiceover. Cắt câu giữ nội dung ở cả hai phần để tiếp tục chỉnh. File voiceover được mô tả bằng dub.clips (in/out/start), preview và render cùng đọc dữ liệu này; không cắt lại hoặc tạo lại file giọng gốc. Tua bằng thước giữ phần tử đang chọn.
7. Ảnh/chữ/blur đã hỗ trợ chuyển giữa các layer cùng loại và thả lên trên để tạo layer mới trong E5. Đã làm vùng trên timeline cao hơn và luôn hiện nhãn hướng dẫn để dễ thả. Video nguồn kéo sang layer Video khác vẫn để E6 theo quyết định trước; E5 chỉ đổi thứ tự trong layer nguồn. File lồng tiếng cắt/xóa/kéo/trim trong layer Lồng tiếng hiện có.

Kiểm tra: nhóm E5/layer backend 97 pass (có FFmpeg thật, không skip); nhóm editor/render/studio_tracks/blur mở rộng 491 pass, 1 fail CRLF/LF và 1 collection error Bilibili đều có trong kết quả trước. Build đã thành công. Vitest toàn bộ: 2.906 pass, 13 fail trong ba file baseline seoCrawlFiles/LegalDocument/publicA11y; lần kiểm tra cuối tập trung vào thao tác clip và audio preview: 99 pass. Nhóm audio-only có test play/pause mà không gọi play() video đã xóa. Chưa chạy lại nghiệm thu tay trên Edge trong lượt sửa này. Render/transcode worker đã restart với code mới và đang subscribe reup.render,reup.transcode. Chưa commit, chưa push; chưa đánh dấu T5.9/E5 hoàn tất nghiệm thu tay.

### Nghiệm thu chốt E5 (2026-12-07)
- Đã kiểm tra lại sửa mục 3 (kéo vị trí hiển thị chữ Transcript / Translate độc lập trên preview + giữ đúng vị trí khi xuất ASS): `studioLayerAss.ts` (`patchSubtitleLayerStyle`) + `Studio.tsx`, 10/10 test pass.
- Đã vá thêm 3 bug phát hiện khi review code trước khi đóng E5:
  1. `schemas.py`: mở `STUDIO_MEDIA_SRC_PATTERN` cho phép `"voiceover"` để `PATCH /studio` lưu được `dub.clips` không bị 422.
  2. `editor.py`: khi `voiceover_clips == []` (user xóa sạch clip lồng tiếng), bỏ hẳn `voiceover_path` để không trộn nguyên file voiceover gốc vào bản xuất.
  3. `StudioTimelineEditor.tsx`: giữ nhóm multi-select khác hàng khi kéo từ hàng thứ 2, và làm tròn thời gian (`roundTime`) khi cắt/kéo/trim clip `dub`.
- Kiểm tra sau khi vá:
  - Frontend: `tsc --noEmit` sạch, `vite build` thành công (1.09s), 5 file test Studio tập trung **78/78 pass** (gồm test mới kéo nhóm khác hàng).
  - Backend: `test_studio_render_clips.py` + `test_studio_tracks.py` **61/61 pass** (gồm FFmpeg thật và 2 test mới cho `dub.clips` + `voiceover_clips=[]`).
- **Chưa commit, chưa push** (theo quy ước README: user review diff rồi tự commit; nhớ restart backend API & render worker để nhận bản vá `schemas.py` và `editor.py`).
Kiểm tra bổ sung mục 3: 38 test pass (studioLayerAss, StudioVideoPlayer.canvas, StudioContext.tracks), có kiểm tra hai chiều kéo và vị trí khi xuất ASS/lưu dữ liệu. Chưa nghiệm thu tay lại trên Edge.
