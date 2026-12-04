# E3: UI layer (FE)

> Plan: §1, §2.2, §2.3, §3.6. Phụ thuộc: E1, E2.
> Mục tiêu: timeline hiển thị theo `tracks`, mỗi layer bật/tắt/khóa được, bấm vào mở modal đúng loại, mọi thay đổi tự lưu DB.
> Giao diện: [`mockups/`](mockups/): giữ tab trên cùng và cột nav bên trái, modal hiện bên phải đè lên video.

**File chính:** `api/types.ts`, `StudioContext.tsx`, `StudioContextValue.ts`, timeline của E1.

## T3.1 Dữ liệu
- [x] Type `StudioTrack` / clip trong `api/types.ts` khớp schema E2.
- [x] Context giữ `tracks`, hàm sửa layer/clip đi qua `history` của E1.

**Kết quả T3.1**
- `api/types.ts`: `StudioTrack` (union theo `type`: video/audio/transcript/translate/dub/image/text/blur) + clip, khớp schema E2. `api/studio.ts`: PATCH `{base_revision, tracks}`, có tùy chọn `keepalive`.
- `StudioContext.tsx` / `StudioContextValue.ts`: state `tracks`, `updateTrack`, `moveTrack`, `deleteTrack`, `flushTracks`, `reloadTracks`. Mọi thay đổi đi qua history E1 (`list: 'tracks'`; `coalesceKey` gộp các lần sửa liên tiếp trong 1s, `studioEditHistory.ts`). `blurRegions`/`logoRegions` giờ suy ra từ `tracks` (`studioTracks.ts`: `fileRegions`, `regionsIntoTracks`).
- Test: `studioTracks.test.ts`, `studioEditHistory.test.ts` (coalesce): pass.

## T3.2 Tự lưu
- [x] Sửa xong ~1s thì PATCH `tracks` kèm `base_revision`; mỗi lúc chỉ 1 PATCH, có thay đổi mới thì gửi tiếp sau.
- [x] Đóng tab: gửi nốt phần chưa lưu.
- [x] 409: tải document mới, áp lại phần chưa lưu, PATCH lại; giữ lịch sử undo.
- [x] Operation transcript / dịch / TTS xong: tải lại `tracks` để thấy layer BE vừa tạo (giữ phần chưa lưu như khi gặp 409).

**Kết quả T3.2**
- `StudioContext.tsx`: `TRACKS_PERSIST_DEBOUNCE_MS = 1000`, chuỗi `enqueuePersist` (mỗi lúc 1 PATCH, sửa mới gửi sau với revision mới). `pagehide`/unmount gửi nốt bằng `keepalive`.
- 409: GET document → `mergeTracks(base, local, server)` (gộp 3 bên, clip gộp theo id) → PATCH lại (tối đa 3 lần), giữ undo.
- TTS / transcript / dịch xong: `reloadTracks` (cũng gộp phần chưa lưu). `StudioSettingsModal` gọi `reloadTracks` sau khi BE chép logo hồ sơ.
- BE: bỏ luật chuyển tiếp E2 (`studio_document.py`, `_document_tracks` không còn gộp regions); `tests/test_studio_tracks.py` đổi test tương ứng.
- Test: `StudioContext.tracks.test.tsx` (debounce 1 PATCH, PATCH nối tiếp, 409 rebase giữ undo, đổi thứ tự/xóa undo được), `StudioContext.ttsDone.test.tsx`, `StudioContext.blurFlush.test.tsx`: pass.

## T3.3 Timeline theo layer
- [x] Mỗi phần tử `tracks` = 1 hàng, xếp theo `order` (order lớn ở trên).
- [x] Hàng Transcript/Dịch/Dub lấy câu từ file như cũ (thay 2 hàng cũ của E1).
- [x] Hàng ảnh/chữ/blur/video/audio vẽ clip theo `start` → `start + (out − in)` (video/audio) hoặc `startTime` → `endTime` (ảnh/chữ/blur).
- [x] Layer của project cũ có thể chứa clip chồng thời gian (E2 gộp mỗi loại 1 layer): vẽ được, không lỗi.

**Kết quả T3.3**
- `StudioTimelineEditor.tsx` viết lại: mỗi track 1 hàng, order lớn ở trên (`tracksTopFirst`). Hàng Transcript/Dịch lấy câu từ file, hàng Dub từ `dubSegments`, hàng ảnh/chữ/blur theo `clipRange`, video/audio chỉ đọc. Clip chồng thời gian của project cũ vẫn vẽ; luật không chồng chỉ áp khi kéo.
- `ClipItem.tsx` (`kind`, `readOnly`), `TrackLane.tsx` (`off`), CSS trong `global.css` chỉ dùng token.
- GET tải cả 2 danh sách thoại trong 1 lần (bỏ param `tab`) vì timeline hiện cả 2 hàng.
- Test: `StudioTimelineEditor.test.tsx` 15 test (thứ tự hàng, clip chồng, kéo, undo, chặn clip kế bên, kéo clip blur, layer khóa…): pass.

## T3.4 Track header
- [x] Nút bật/tắt (ẩn khỏi preview), khóa (không kéo/sửa), tắt tiếng (layer có audio).
- [x] Kéo header để đổi thứ tự layer. Tất cả vào undo.

**Kết quả T3.4**
- `timeline/TrackHeader.tsx` (mới): mắt (ẩn/hiện), khóa, loa (chỉ layer có tiếng), tên (`layerLabel.ts`, đánh số khi trùng loại), kéo header để đổi thứ tự (HTML5 drag). Tất cả qua `updateTrack`/`moveTrack` nên vào undo.
- Test: `StudioTimelineEditor.test.tsx` (bấm nút header, layer tắt bị làm mờ, thả header → `onMoveTrack`), `StudioContext.tracks.test.tsx` (undo đổi thứ tự/xóa): pass.

## T3.5 Modal theo loại layer
- [x] Bấm layer/clip → panel bên phải, đè lên video.
- [x] Dùng lại component: Video (`StudioCanvasControl`, `StudioSpeedControl`, `StudioAudioMixer`), Transcript/Dịch (`StudioSubtitleStyleForm`), Dub (`StudioDubConfig`, `StudioVoicePicker`), Ảnh (`StudioImagePanel`), Chữ (`StudioTextPanel`), Làm mờ (`StudioBlurPanel`).

**Kết quả T3.5**
- `StudioLayerPanel.tsx` (mới): panel bên phải đè lên video, Esc/X để đóng, nút "Xóa layer" cho layer người dùng tạo (ảnh/chữ/làm mờ).
- `StudioLayerBodies.tsx` (mới): Video (`StudioCanvasOptions`, `StudioSpeedControl`, `StudioAudioMixer`), Transcript/Dịch (`StudioSubtitleStyleForm` + ô sửa câu đang chọn; layer chính đồng bộ `subtitleStyle`, layer kia lưu `style` riêng). Dub dùng lại `StudioDubConfig`. Ảnh/Chữ/Làm mờ dùng lại panel cũ với prop `trackId` (chỉ hiện clip của layer đó).
- `pages/Studio.tsx`: bấm header/clip → chọn layer, mở panel theo loại.
- Test: `StudioImagePanel.test.tsx`, `StudioTextPanel.test.tsx` (lọc theo `trackId`), 13 test page `Studio.*.test.tsx` cập nhật mock: pass.

## T3.6 Nút thêm layer trong tab
- [x] **Giữ 3 tab** `blur`, `image`, `text` (chốt 2026-12-04).
- [x] Mỗi tab có nút bấm thêm layer mới của loại đó (mỗi lần 1 layer), thay cho nút "+".
- [x] Tab đọc / ghi qua `tracks` (không gửi `blurRegions` / `logoRegions` nữa), để bỏ được luật chuyển tiếp của E2 (plan §5 mục 15).

**Kết quả T3.6**
- Giữ 3 tab Làm mờ / Ảnh / Chữ. Nút "Thêm layer làm mờ / ảnh / chữ" (`studio.layers.addBlur|addImage|addText`) thay nút "+", mỗi lần thêm 1 layer mới ở trên cùng.
- Tab đọc/ghi qua `tracks`; không còn gửi `blurRegions`/`logoRegions`.
- Test: `StudioImagePanel.test.tsx`, `StudioTextPanel.test.tsx`, `StudioContext.logoRegions.test.tsx`, `StudioContext.subtitleRegionMode.test.tsx`: pass.

## T3.7 Preview theo layer
- [x] Layer tắt không hiện trên preview.
- [x] Ảnh/chữ đè theo `order`. Phụ đề: hiện chữ của Transcript và/hoặc Dịch, mỗi layer kiểu chữ + vị trí riêng.
- [x] Làm mờ chỉ áp lên video gốc.

**Kết quả T3.7**
- `Studio.tsx` + `StudioVideoPlayer.tsx`: layer tắt bị lọc khỏi preview (`shownRegions`; `withHiddenRegions` giữ phần bị ẩn khi sửa). Ảnh/chữ xếp z theo thứ tự layer (z 10–19, mỗi nhóm chữ 1 `StudioTextLayer`). Tắt layer video → ẩn video; tắt hoặc tắt tiếng video → câm âm gốc; tắt hoặc tắt tiếng Dub → câm giọng.
- Phụ đề: layer chính (Dịch, nếu không có thì Transcript) kéo được, theo `subtitleStyle`; layer thoại kia (nếu bật) hiện thêm với style riêng, chưa có style riêng thì đẩy lên 12%.
- Làm mờ vẫn chỉ áp lên video (z dưới phụ đề/ảnh).
- Chrome: tắt Ảnh → mất khỏi preview, tải lại vẫn giữ; bật Lời thoại → 2 dòng phụ đề; blur không làm mờ phụ đề.
- Lưu ý: layer thoại phụ khi chọn preset (có style riêng) nằm ở vị trí mặc định giống layer chính nên bị che; người dùng kéo ra được. Chưa thêm luật nào cho việc này.

## T3.8 Nghiệm thu (gộp cả T1.7 của E1)
- [x] **T1.7 của E1**: chạy đủ checklist 17 tính năng timeline cũ (`E1-timeline-undo.md` T1.0) + undo/redo nhiều lần liên tiếp, trên Chrome (Claude in Chrome). Tick luôn T1.7 trong `E1-timeline-undo.md`.
- [x] vitest + Chrome: bật/tắt, khóa, đổi thứ tự, thêm/xóa layer, sửa trong modal, tải lại trang vẫn giữ.
- [x] Test 409: một tab dịch xong (BE thêm layer) trong khi tab khác đang sửa.
- [x] Mọi chữ mới qua `t()`, không màu cứng, không inline layout style.

**Kết quả T3.8**
- T1.7 trên Chrome (Claude in Chrome, `localhost:5173/projects/1/studio`): đủ checklist 17 mục. Gồm phát/dừng, đầu phát chạy theo video + tự cuộn, nút tách đang tắt, lật, khung hình, tốc độ, đồng hồ, zoom −/+/Fit (2.4x có thanh cuộn ngang), bấm thước để tua, bấm/bấm đúp để chọn + tua, kéo clip Dịch và kéo mép (dừng ở clip kế bên), layer khóa không kéo được. Undo/redo liên tiếp: Ctrl+Z ×3 → Ctrl+Y ×3 → Ctrl+Z ×3 về đúng trạng thái gốc.
- Chrome: bật/tắt, khóa, đổi thứ tự (kéo header), thêm "Làm mờ 2", xóa layer, chọn preset trong modal; tải lại trang vẫn đúng.
- 409: mô phỏng bằng 2 tab (tab B ẩn Lời thoại, tab A tắt tiếng video). Network: PATCH 409 → GET 200 → PATCH 200; tải lại tab B thấy đủ 2 thay đổi. Trường hợp "BE thêm layer" có unit test (`StudioContext.tracks.test.tsx`, `studioTracks.test.ts`). **Chưa chạy dịch thật ở tab thứ 2** (tốn credit).
- Chữ mới qua `t()` (`studio.layers.*`, vi/en); CSS chỉ dùng token; inline style chỉ cho giá trị động (z-index). `themeTokens.test.ts` cập nhật.
- `tsc` 0 lỗi; vitest **2833 pass / 13 fail**, đúng baseline (`LegalDocument` 2, `seoCrawlFiles` 2, `publicA11y` 9); `npm run build` pass; pytest nhóm studio (`test_studio_tracks`, `test_studio_api`, `test_project_activity_clock`) **113 pass**.
- Không commit.

## T3.9 Sửa sau review (734bec3c..HEAD)
- [x] 1. Kéo/resize clip trên layer cũ (E2 gộp, có clip chồng nhau): chỉ chặn chồng với clip lúc bắt đầu kéo chưa chồng clip đang kéo.
- [x] 2. Vùng auto mới chỉ vào layer chứa toàn clip `auto-subtitle-*`; layer gộp có cả clip user thì không tính, BE tạo layer mới.
- [x] 3. `persistTracks` hết 3 lần 409 thì báo lỗi và lên lịch lưu lại.
- [x] 4. Rời trang: body nhỏ vẫn gửi keepalive; body > ~60 KiB thì `beforeunload` để trình duyệt hỏi trước.
- [x] 5. `reloadTracks` dùng nguyên document `latest`, tracks vẫn qua `rebaseTracks`.
- [x] 6. `_apply_blur`: "user tắt mọi vùng" xét theo `enabled` của clip trong tracks, không theo `blur.json`.
- [x] 7. (review lần 2) Lỗi 2 chưa có tác dụng: id auto lặp lại (`auto-subtitle-0..n`) nên `home` đưa vùng mới về layer gộp của user. Vùng auto chỉ về `home` khi layer đó toàn clip auto.
- [x] 8. (review lần 2) `reloadTracks` chỉ gán `latest` khi `latest.revision >= revision hiện tại` (không lùi revision).

**Kết quả T3.9**
- 1: `timeline/timelineGeometry.ts` thêm `blockers()`: bỏ qua clip đã chồng clip đang kéo lúc bắt đầu kéo, dùng cho cả kéo và kéo mép. Test `timelineGeometry.test.ts` (layer gộp có 1 clip phủ hết video).
- 2: `studio_tracks.regions_into_tracks`: `own_layer` chỉ là layer có clip và mọi clip có prefix. Test `test_a_merged_layer_with_user_and_auto_regions_is_not_the_auto_layer`.
- 3: `StudioContext.persistTracks`: sau 3 lần 409 mà vẫn còn thay đổi chưa lưu thì `scheduleTracksSave()` rồi throw `studio.errors.layersSaveConflict` (vi/en); `scheduleTracksSave` đưa lỗi vào `operationError`. Test "409 three times…".
- 4: `StudioContext`: `pendingBody()` + `fitsKeepalive()` (`KEEPALIVE_BODY_LIMIT` 60 KiB). `pagehide` chỉ gửi keepalive khi vừa; `beforeunload` chặn khi còn thay đổi và body quá lớn; rời Studio trong app (unmount) gửi request thường. Test "leaving the page…" (800 vùng blur).
- 5: `reloadTracks`: `studioDocumentRef.current = latest`. Test "reloading the layers takes the whole latest draft…" (lần lưu document sau giữ `dubCast` của server, `base_revision` mới).
- 6: `subtitle_region_apply._apply_blur` đọc clip blur từ `current_tracks`. Test `test_a_hidden_layer_does_not_switch_the_new_auto_regions_off`, `test_every_region_switched_off_keeps_the_new_auto_regions_off`; sửa `test_change_mode_keeps_the_blur_switch_off` để tắt clip qua layer (không ghi thẳng `blur.json`).
- 7: `regions_into_tracks`: `server_layers` = layer có clip và toàn clip prefix; vùng auto có `home` ngoài các layer đó thì bỏ `home`, đi qua `own_layer` hoặc tạo layer mới. Test `test_auto_ids_repeating_in_a_merged_layer_still_go_to_their_own_layer` (layer gộp `blur_1` + `auto-subtitle-0..1` → layer user chỉ còn `blur_1`, auto sang `trk_blur_2`).
- 8: `reloadTracks` so revision trước khi gán. Test "reloading the layers never takes the draft back to an older revision".
- Test mới fail trên code cũ, pass trên code mới (đã chạy cả hai).
- `tsc` + `npm run build` pass; vitest **2847 pass / 14 fail**: 13 đúng baseline (`LegalDocument` 2, `seoCrawlFiles` 2, `publicA11y` 9) + `StudioVideoPlayer.audioMix` 1 test chập chờn khi chạy cả bộ (chạy riêng 3 lần đều 32/32 pass; file này không đổi).
- pytest các file `test_*studio*` + `test_subtitle_region*`: **1372 pass / 4 fail**; 4 test fail giống hệt trên code chưa sửa (baseline): `test_ai_studio_architecture::test_only_the_registry_maps_the_motion_handler`, `test_ai_studio_tool_media_migration::test_upgrade_downgrade_reupgrade`, `test_studio_operation_schemas::test_studio_operation_create_normalizes_tts_options`, `test_studio_operations_api::test_create_translate_automation_plan_matches_target_and_style`.
- Không commit.

## Xong khi
Sửa layer nào cũng lưu DB, tải lại trang vẫn đúng, preview khớp trạng thái layer.
