# E4: Render theo layer (BE)

> Plan: §3.4 (4, 5). Phụ thuộc: E2. Làm song song với E3 được.
> Mục tiêu: file xuất ra khớp trạng thái layer. **Chưa** xử lý cắt clip (E5) và file chèn thêm (E6).

**File chính:** `backend/app/pipeline/editor.py` (`transform()`), worker render, `application/studio_operations.py` (operation `subtitle`, export gate / báo giá).

## Luồng render sau E4
```
FE bấm Xuất ─ flushTracks() (lưu layer đang chờ) ─ snapshot .ass (operation subtitle, như cũ)
   └ buildLayerAss(): 1 file ASS cho mỗi layer Transcript / Dịch / Chữ đang bật
POST operation render { options: { canvas, layer_ass: { <trackId>: <ASS> }, [voice…] } }
BE _create_render_job ─ current_tracks() (snapshot trong DB; project cũ → tracks mặc định E2)
   └ plan_render_layers(): bỏ layer tắt → blur_regions, logo_regions, overlays (dưới → trên)
        source tắt / tắt tiếng → strip_source_audio (+ bỏ 2 stem) · source tắt → hide_video
        Dub tắt / tắt tiếng → không gắn voiceover
Worker run.py ─ ghi mỗi ASS ra file, KHÔNG đốt input `subtitle`
editor._transform_pass ─ blur → (hide_video) → canvas → overlays theo thứ tự → watermark free trên cùng
```

## T4.1 Đọc tracks khi render
- [x] Render nhận `tracks` (snapshot lúc bấm xuất); project chưa có tracks thì dùng tracks mặc định của E2.

**Kết quả T4.1**
- **Ai dựng ASS:** FE. Phụ đề do `buildAssFromStudioState` dựng (`Studio.tsx` `createSubtitleSnapshot`), upload thành operation `subtitle` rồi render lấy làm input `subtitle`; chữ chèn do `buildTextOverlayAss` dựng, gửi kèm `options.text_overlay_ass` (P10). BE chỉ dựng blur / ảnh / âm thanh. → T4.3 phải sửa cả FE; đã làm BE (contract) trước, FE sau.
- **Contract mới:** render nhận `options.layer_ass`: object `{ id layer: script ASS }` (tối đa 50 key, key 1–64 ký tự, value phải chứa `[Script Info]`; tổng `options` vẫn ≤ 2 MiB). Có `layer_ass` = render theo layer; không có (client cũ) = render như trước.
- Snapshot: FE `flushTracks()` trước khi tạo render, BE đọc `studio_tracks.current_tracks()` lúc dispatch (project chưa lưu layer → `build_default_tracks`).
- File: `models/schemas.py` (`_validate_layer_ass`), `application/studio_render_layers.py` (mới, `plan_render_layers`), `application/studio_operations.py` (`_create_render_job`).

## T4.2 Bỏ layer tắt
- [x] Transcript/Dịch tắt: không đốt chữ. Dub tắt hoặc tắt tiếng: không trộn. Ảnh/chữ/blur tắt: bỏ qua.
- [x] Video nguồn tắt tiếng: bỏ tiếng gốc.

**Kết quả T4.2**
- BE chỉ lấy ASS của layer đang bật (script của layer tắt / layer không tồn tại bị bỏ qua); ảnh / blur chỉ lấy clip đang bật của layer đang bật.
- Dub tắt hoặc tắt tiếng: không gắn `voiceover` / stem (FE cũng không gửi `voice_operation_id`).
- Video nguồn tắt tiếng hoặc tắt: `strip_source_audio` + bỏ stem nền và vocals (đều là tiếng gốc), giống preview (bgm = vocals = 0). Video nguồn **tắt**: hình video thành nền đen (`hide_video`, `drawbox` đen trước canvas), lớp đè vẫn vẽ — theo luật "layer tắt bị loại khỏi bản xuất" và preview (ẩn video).
- File: `studio_render_layers.py`, `studio_operations.py`, `compute_services/render/run.py`, `pipeline/editor.py`, `nodes/render/__init__.py`.

## T4.3 Phụ đề theo layer
- [x] Mỗi layer Transcript/Dịch đang bật = 1 dòng phụ đề với kiểu chữ riêng (thay `subtitle_style` chung).
- [x] Bật cả hai = song ngữ, hai dòng không đè nhau.

**Kết quả T4.3**
- FE mới `features/studio/studioLayerAss.ts`: `buildLayerAss()` dựng 1 ASS cho mỗi layer Transcript / Dịch / Chữ đang bật (bỏ layer không có gì để vẽ). `subtitleLayerStyle()` là luật kiểu chữ dùng chung cho preview và bản xuất: layer chính (Dịch, không có thì Transcript) dùng `subtitleStyle` của project; layer kia dùng `style` riêng đè lên, chưa có thì đẩy lên 12% (`SECOND_SUBTITLE_OFFSET`) để hai dòng không đè nhau. `Studio.tsx` (`extraSubtitles`) dùng lại hàm này nên preview và file xuất cùng một luật.
- `Studio.tsx` `renderSubtitleVideo` gửi `layer_ass`, bỏ `text_overlay_ass`. Snapshot `.ass` (operation `subtitle`) vẫn tạo như cũ (bản dịch nếu có, không thì transcript) vì render vẫn cần input này và nó là file .ass tải về; worker không đốt nó khi render theo layer.

## T4.4 Thứ tự đè
- [x] Ảnh, chữ, phụ đề đè theo `order` thay vì thứ tự cố định.
- [x] Làm mờ chỉ áp lên video gốc (làm trước các lớp đè), không phụ thuộc `order`.

**Kết quả T4.4**
- `job.config.overlays`: danh sách từ dưới lên, `{type: "ass", script}` (Transcript / Dịch / Chữ) hoặc `{type: "logos", indices}` (layer ảnh, vị trí trong `logo_regions`). `editor._transform_pass(overlays=…)` đốt / dán lần lượt; `_append_logo_regions(indices=…)` dùng nhãn theo vị trí nên gọi nhiều lần không trùng. Region không thuộc layer nào (watermark tài khoản free) dán trên cùng.
- Blur vẫn làm ngay sau lật, trước canvas và mọi lớp đè, không xét `order`.
- ~~⚠️ Preview luôn vẽ phụ đề dưới ảnh/chữ, còn file xuất theo `order`.~~ Đã sửa ở T4.7.

## T4.5 Export gate / báo giá
- [x] "Sẵn sàng xuất" chỉ xét layer đang bật (tắt Dub thì không bắt buộc TTS xong).

**Kết quả T4.5**
- `Studio.tsx`: `translateNeeded` = layer Dịch có và đang bật; `dubNeeded` = có lồng tiếng và layer Dub đang bật, không tắt tiếng. Chỉ khi cần mới chặn xuất (`needTranslate`, `dubNotReady`…). Input phụ đề của render: bản dịch nếu xong, không thì transcript (`renderSubtitleOperation`).
- Ảnh thiếu file chỉ chặn khi ảnh đó được xuất (layer bật, clip bật).
- Báo giá render (`render.default`) tính theo thời lượng, không phụ thuộc layer → không đổi.
- ⚠️ Hệ quả: project chưa dịch (không có layer Dịch) giờ xuất được với phụ đề transcript; trước E4 nút xuất bị chặn đến khi dịch xong.

## T4.6 Test
- [x] pytest: tắt từng loại layer, song ngữ, đổi thứ tự, blur không làm mờ chữ/ảnh.
- [x] Render thật 1 project, so preview với file xuất.

**Kết quả T4.6**
- `backend/tests/test_studio_render_layers.py` (mới, 39 case, pass): `plan_render_layers` (thứ tự đè, đổi thứ tự, tắt từng loại layer, clip tắt, song ngữ, blur không thành lớp đè, Dub tắt/tắt tiếng, video tắt tiếng/tắt), schema `layer_ass` đúng/sai, dispatch (config job, project chưa lưu layer dùng tracks mặc định, watermark free trên cùng, trộn âm theo layer, client cũ không có `layer_ass`), worker (ghi từng ASS, không đốt input `subtitle`), graph ffmpeg (đè từ dưới lên, region ngoài layer trên cùng, blur trước mọi lớp đè, `hide_video`).
- FE: `studioLayerAss.test.ts` (mới, 8 test); `Studio.mobileExport.test.tsx` (gửi `layer_ass`, layer tắt không có script, không còn `text_overlay_ass`); `Studio.mobileSubtitle.test.tsx` (layer Dịch bật mà chưa dịch → chặn xuất; tắt Dịch → xuất được).
- ffmpeg thật trên video tổng hợp (graph mới): đổi thứ tự ảnh/chữ thì lớp trên đổi; blur không làm mờ phụ đề; `hide_video` ra nền đen; `strip_source_audio` ra file không tiếng.
- Render thật project 1 qua UI (Claude in Chrome, worker render chạy lại với code mới), so khung 00:03.13 preview ↔ file xuất:
  - A: bật Lời thoại + Dịch (song ngữ), Dub tắt, thêm ảnh và chữ đè lên nhau (chữ trên). Job `overlays` = transcript, dịch, ảnh, chữ. Khung xuất khớp preview: 2 dòng không đè, chữ trên ảnh, blur chỉ dưới phụ đề.
  - B: tắt Dịch, kéo Ảnh lên trên Chữ, tắt tiếng Video nguồn. Job = transcript, chữ, ảnh; `strip_source_audio`. Khung xuất khớp preview (chỉ dòng transcript, ảnh che chữ); file xuất không có tiếng (0 byte audio khi phát).
  - Project 1 chưa lồng tiếng nên trường hợp tắt Dub chỉ có pytest. Sau khi thử đã trả layer project 1 về như cũ (ảnh `s3:asset:30` vẫn còn trong asset).
- Cả bộ:
  - pytest baseline 46 failed + 3 errors / 8221 passed → sau E4 39 failed + 2 errors / 8267 passed. 3 id không có trong baseline: 2 pass khi chạy lại riêng; `test_audio_separator::test_studio_stop_via_run_registry_raises_project_stopped_not_generic_error` fail cả trên code chưa sửa (git stash) → không có fail mới do E4.
  - vitest baseline 14 fail / 2847 pass → sau E4 13 fail / 2856 pass (13 fail cũ: `LegalDocument` 2, `seoCrawlFiles` 2, `publicA11y` 9). `tsc` 0 lỗi, `npm run build` pass.
- Không commit.

## T4.7 Preview đè theo `order` như bản xuất
- [x] Phụ đề của từng layer Transcript / Dịch, ảnh và chữ trên preview đè theo `order`, giống bản xuất. Làm mờ vẫn chỉ áp lên video gốc.
- [x] Test: kéo layer Dịch lên trên layer ảnh thì preview vẽ phụ đề trên ảnh.
- [x] So preview với 1 bản render thật trên Chrome.

**Kết quả T4.7** (user chốt "có sửa đi", 2026-12-04)
- FE `studioTracks.ts` `overlayStack(tracks)`: hạng từ dưới lên của các layer Transcript / Dịch / Ảnh / Chữ đang bật, theo `order` (cùng thứ tự BE đốt), kèm hạng của từng clip ảnh / chữ. Video, Làm mờ, Dub không có hạng.
- `StudioVideoPlayer`: prop mới `subtitleRank` (phụ đề chính), `rank` trong `extraSubtitles`, `logoRanks` (theo id region). z = 10 + hạng (tối đa 19, vẫn dưới khung kéo z-20). Không truyền thì giữ cách cũ (phụ đề dưới mọi ảnh/chữ). Làm mờ (z 5–7) không đổi.
- `Studio.tsx` tính `previewStack` khi đã có layer, truyền cho cả player desktop và mobile.
- Test (`StudioVideoPlayer.logos.test.tsx`, +3): thứ tự mặc định thì phụ đề dưới ảnh; kéo Dịch lên trên ảnh thì phụ đề Dịch trên ảnh, Transcript vẫn dưới; `overlayStack` bỏ layer tắt và video / blur / dub.
- Chrome, project 1, khung 00:03.13: Transcript (order 2) → Ảnh to che vùng phụ đề (3) → Dịch (6). Preview: z Transcript 10, ảnh 11, Dịch 12 → thấy dòng Dịch trên ảnh, dòng Transcript bị ảnh che. Render thật (`op_a8b4d5c2…`, job `overlays` = transcript, logos, dịch): khung xuất giống vậy. Sau đó trả layer project 1 về như cũ.
- ⚠️ Lệch có từ trước, không thuộc T4.7: ảnh tràn khỏi khung (y 0.55, scale 0.9) thì bản xuất đẩy ảnh vào trong khung (`editor` kẹp tọa độ), preview để ảnh tràn và bị cắt. Thứ tự đè hai bên vẫn khớp.
- Nếu có hơn 10 layer được vẽ thì các layer trên cùng bị dồn chung z 19 (cách tính cũ cũng giới hạn như vậy).
- vitest 13 fail / 2859 pass (trước T4.7: 13 / 2856; 13 fail cũ giữ nguyên: `LegalDocument` 2, `seoCrawlFiles` 2, `publicA11y` 9). `tsc` 0 lỗi, `npm run build` pass. Không commit.

## Xong khi
Tắt/bật/đổi thứ tự trên UI thì file xuất thay đổi tương ứng.
