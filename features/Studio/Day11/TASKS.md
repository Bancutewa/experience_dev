# Day 11 — Task Cards: Studio Dub / Voice Track

Chi tiết kiến trúc, contract và QA: xem [Day_11.md](./Day_11.md).

---

## Phần 1 — Backend: Studio Operation `tts`

### Task 11.1 — Mở rộng Studio operation contract
**Estimate:** 1.0h · **P0**  
**Files:** `backend/app/models/schemas.py`, `backend/app/api/project_presenters.py`, `frontend/src/api/types.ts`

- [x] Thêm `tts` vào allowlist/type của Studio operation.
- [x] Thêm options hợp lệ: `language`, `provider`, `voice`; Studio không nhận `trim_silence` để raw provider WAV không bị sửa.
- [x] Giữ response Studio operation hiện có; `output` chỉ chứa manifest nhỏ, `artifact` là URL của `voiceover.wav`.
- [x] Không thêm hoặc không chấp nhận `should_videorate` trong Studio MVP.

**Done when:** Frontend tạo được payload `node: "tts"`; API validate đúng options và từ chối option/video flow ngoài MVP.

### Task 11.2 — Lưu Dub layer theo project
**Estimate:** 1.5h · **P0**  
**Files:** `backend/app/application/studio_document.py`, `backend/app/api/projects_studio.py`, `backend/app/models/schemas.py`

- [x] Định nghĩa `dubSegments` trong `StudioDocument.document_json`: `id`, `sourceSegmentId`, `text`, `start`, `end`, `status` và metadata raw tùy chọn `file`, `rawDuration`, `speedRatio`.
- [x] Backend giữ `GET/PATCH /studio` và revision hiện có, không tạo endpoint hay DB table mới.
- [x] Backend validate: `text` không rỗng, `start >= 0`, `end >= start`, số hữu hạn, precision 0.01s.
- [x] Frontend load/save và validate trước khi gửi thuộc Task 11.4, vì Task 11.2 chưa thêm Studio UI/state.
- [x] Không tạo DB table mới; tái sử dụng Studio document đã có.

**Done when:** Dub layer tồn tại độc lập với Subtitle, reload Studio vẫn lấy lại đúng dữ liệu và revision conflict không làm ghi đè âm thầm.

### Task 11.3 — Chạy TTS và lưu artifact project-owned
**Estimate:** 3.0h · **P0**  
**Files:** `backend/app/application/studio_operations.py`, `backend/app/services/studio_nodes.py`, `backend/app/nodes/tts/__init__.py`

- [x] Tạo operation `tts` owner-scoped với dependency Whisper/Translate hoàn thành của đúng project.
- [x] Khi tạo operation, đọc Dub layer đã lưu rồi copy một immutable snapshot vào `input_json`; không tạo snapshot operation phụ và không nhận segments từ client.
- [x] Dùng `app.nodes.tts.run_process_dubbing`, không gọi `app.services.admin_nodes.tts`.
- [x] Lưu `voiceover.wav`, `tts_manifest.json` trong `storage/projects/{id}/studio/{operationId}/`.
- [x] Manifest lưu `id`, `source_segment_id`, text/snapshot timing, `duration`, `speed_ratio`, `fits_slot`.
- [x] Trả lỗi rõ ràng nếu Dub layer không tồn tại/không hợp lệ hoặc dependency không cùng project/chưa hoàn thành.

**Done when:** Một TTS operation hoàn tất tạo được track WAV và manifest chỉ trong thư mục project sở hữu.

---

## Phần 2 — Frontend: `dubSegments` và Tab Dub

### Task 11.4 — State, API và Add Dub
**Estimate:** 2.0h · **P0**  
**Files:** `frontend/src/api/studio.ts`, `frontend/src/api/types.ts`, `frontend/src/features/studio/StudioContext.tsx`, `StudioContextValue.ts`, `pages/Studio.tsx`

- [x] Thêm `DubSegment` type, `dubSegments`, `updateDubSegments`, `ttsOperation`, TTS result/error vào Studio context.
- [x] Load/save `dubSegments` qua Studio document API hiện có.
- [x] **Add Dub** copy text đã chọn (translated nếu có) và timing từ Subtitle vào Dub layer one-to-one.
- [x] Nếu Dub layer đã chỉnh sửa, yêu cầu xác nhận trước khi **Replace Dub from subtitles**.
- [x] TTS polling tái sử dụng polling Studio operation hiện có; đổi tab không dừng polling.
- [x] Regenerate tạo operation mới; frontend luôn poll operation **mới nhất** và auto-replace kết quả khi done.

**Done when:** Add Dub tạo layer một lần, reload không mất layer và không ghi đè Dub người dùng đã sửa.

### Task 11.5 — Dub panel và Dub table
**Estimate:** 2.5h · **P0**  
**Files:** `frontend/src/features/studio/StudioInspector.tsx` hoặc `StudioDubPanel.tsx`, `StudioSegmentsTable.tsx` pattern, `pages/Studio.tsx`

- [x] Hiển thị Add Dub, provider, voice, language, Generate/Regenerate và trạng thái queued/running/done/failed.
- [x] Thêm Dub table gồm text, start, end, duration, fit status và trạng thái `draft|ready|stale|failed`.
- [x] Reuse pattern sửa Start/End của Subtitle: double-click, Enter/blur lưu, Escape hủy.
- [x] Sửa text chuyển row sang `stale`; sửa timing/speed giữ raw audio hợp lệ và chỉ thay cấu hình render.
- [x] Hiển thị rõ row `stale`, filename raw và nút preview riêng từng row qua endpoint owner-scoped.

**Done when:** Người dùng có thể tạo, xem, sửa và regenerate danh sách Dub mà không tác động Subtitle.

---

## Phần 3 — Frontend: Voice Track trên Timeline

### Task 11.6 — Thêm `voice-track` thứ hai
**Estimate:** 2.5h · **P0**  
**Files:** `frontend/src/features/studio/timelineAdapters.ts`, `StudioTimelineEditor.tsx`, `pages/Studio.tsx`, `styles/global.css`

- [x] Thêm `VOICE_TRACK_ID`, Voice effect và adapter map `dubSegments` → `TimelineRow`.
- [x] Render Subtitle và Voice Dub cùng một editor, Voice nằm dưới Subtitle.
- [x] Voice block có màu riêng, label text, fit/status indicator và click để seek video.
- [x] Giữ các hành vi zoom, playhead, seek, min duration hiện có cho cả hai hàng.

**Done when:** Timeline hiển thị 2 layer rõ ràng; Voice block ban đầu khớp Subtitle block tương ứng.

### Task 11.7 — Kéo/resize Dub độc lập
**Estimate:** 1.5h · **P0**  
**Files:** `frontend/src/features/studio/timelineAdapters.ts`, `StudioTimelineEditor.tsx`, `StudioContext.tsx`

- [x] Phân biệt action thuộc `subtitle-track` và `voice-track` trong `onChange`.
- [x] Kéo/resize Subtitle chỉ gọi `updateSegments`.
- [x] Kéo/resize Voice chỉ gọi `updateDubSegments`, tính lại `speedRatio` và không làm raw audio `stale`.
- [x] Không cho resize/move vượt video duration; giữ guard min duration hiện có.

**Done when:** Di chuyển một Voice block không làm vị trí/độ dài Subtitle tương ứng thay đổi.

---

## Phần 4 — Render Video kèm Voiceover

### Task 11.8 — Render voiceover và audio mode (được thay thế)
**Estimate:** 2.5h · **P0**  
**Files:** `backend/app/models/schemas.py`, `backend/app/application/studio_operations.py`, `backend/app/services/studio_nodes.py`, `frontend/src/pages/Studio.tsx`, `StudioExportModal.tsx`

> Không triển khai contract `duck | replace` này. Yêu cầu mới dùng three-track mixer tại Tasks 11.10–11.14.

- [ ] Thêm render options `voice_operation_id` và `audio_mode: duck | replace`.
- [ ] Validate voice operation done, đúng project và Dub layer hiện tại không stale so với snapshot trong operation.
- [ ] Truyền `voiceover.wav` vào `render_transform(..., voiceover_path=..., duck=..., strip_source_audio=...)`.
- [ ] Export UI cho phép chọn Subtitle-only hoặc Voiceover, duck/replace; chặn render khi snapshot/audio stale.
- [ ] Giữ contract: luôn tạo ASS snapshot mới trước render.

**Done when:** MP4 export dùng đúng Subtitle snapshot và voiceover của Dub snapshot đã chọn; duck/replace hoạt động đúng.

### Task 11.9 — Test và QA end-to-end
**Estimate:** 2.0h · **P0**  
**Files:** `backend/tests/test_studio_operations.py`, `backend/tests/test_studio_operations_api.py`, frontend test hiện có hoặc manual QA checklist

- [ ] Test ownership: không dùng Dub snapshot/TTS artifact của project khác.
- [ ] Test validation: invalid timing, missing snapshot, `should_videorate`, stale TTS đều bị chặn đúng chỗ.
- [ ] Test artifact: manifest + track + per-segment audio được lưu đúng project path.
- [ ] Manual QA: Transcript/Translate → Add Dub → TTS → đổi tab khi polling → edit table/timeline → Regenerate → Export duck và replace.
- [ ] Kiểm tra MP4 có text đã sửa và voiceover khớp snapshot cuối.

**Done when:** Test liên quan pass; luồng end-to-end không cần F5 và không làm Subtitle/Dub timing lẫn nhau.

---

## Phần 5 — Demucs và mixer ba kênh

### Task 11.10 — Studio Operation `separate`
**Estimate:** 2.5h · **P0**

- [x] Thêm `separate` vào backend/frontend operation types; không nhận `input_operation_id` hay options tùy ý.
- [x] Tái sử dụng `app.nodes.separate.run_separate_background`; lưu `no_vocals.wav` và `vocals.wav` trong operation directory.
- [x] Trả manifest nhỏ và phục vụ hai stem qua artifact endpoint với allowlist + ownership check.
- [x] Test schema, dependency, artifact, missing vocals và project isolation.

**Done when:** một operation owner-scoped tạo và phục vụ được cả hai stem mà không dùng Admin Lab hay DB table mới.

### Task 11.11 — Render ba audio track
**Estimate:** 3.0h · **P0**

- [x] Thêm render options: `voice_operation_id`, `separate_operation_id`, `voice_volume`, `bgm_volume`, `vocals_volume`.
- [x] Validate dependency cùng project, đúng node, `done`, path thuộc project và gain 0.0–1.0.
- [x] Mở rộng `render_transform` để áp gain riêng rồi `amix` AI Voice + BGM + Original Vocals.
- [x] Giữ `options: {}` cho subtitle-only và giữ fresh ASS là primary dependency.
- [x] Test command/adapter và integration MP4 hiện có.

**Done when:** render tạo MP4 một lượt từ fresh ASS và ba artifact, đồng thời từ chối ID/path/gain không hợp lệ.

### Task 11.12 — Polling song song và reuse separation
**Estimate:** 2.0h · **P0**

- [x] Thay timer đơn bằng timer map theo operation ID.
- [x] Context quản lý `separateOperation`, result/error và restore từ history.
- [x] Generate Dub chạy TTS cùng `ensureSeparateOperation`; dùng lại job running/done, chỉ retry khi thiếu/failed.
- [x] Không để đổi tab, refresh history hoặc operation hoàn tất xóa polling của operation khác.

**Done when:** TTS và Demucs cập nhật độc lập, cả hai hoàn tất trên UI không cần F5.

### Task 11.13 — Preview, sliders và Export
**Estimate:** 3.5h · **P0**

- [x] Tải full `voiceover.wav`, `no_vocals.wav`, `vocals.wav` bằng authenticated Blob URL.
- [x] Mute source video khi stems sẵn sàng; đồng bộ ba audio element ở play/pause/seek/ended và sửa drift >150ms.
- [x] Thêm ba slider trong Dub panel; lưu `inspector.audioMix`, mặc định 100/100/0.
- [x] Export gửi operation IDs + ba gain sau khi tạo fresh ASS.
- [x] Chặn mixed export khi TTS stale hoặc separation chưa xong; giữ subtitle-only tương thích.

**Done when:** kéo slider nghe thay đổi ngay trong browser và MP4 export dùng đúng mixer state sau reload.

### Task 11.14 — Verification
**Estimate:** 1.5h · **P0**

- [x] Backend Studio/separation/render focused tests pass.
- [x] Frontend build, lint và test script hiện có pass; chỉ ghi nhận warning pre-existing.
- [x] `git diff --check` sạch sau từng commit.
- [ ] QA media thật: Generate Dub → TTS + Demucs → kéo ba slider → seek → fresh ASS → export → nghe/nhìn MP4.

**Done when:** automated checks pass và không có regression trong subtitle-only export.

---

## Phần 6 — Non-Destructive Voice Dub & Interactive Speed Rate

### Task 11.15 — Backend: Raw TTS Output & Custom Dub Alignment Runner
**Estimate:** 2.0h · **P0**  
**Files:** `backend/app/services/studio_nodes.py`, `backend/app/services/tts_services/pipeline.py`, `backend/app/application/studio_operations.py`

- [x] Studio TTS operation lưu từng file `.wav` provider trả về trong `segments/`; không trim silence, không Rubberband và không áp speed vào các file này.
- [x] `tts_manifest.json` lưu `file`, `duration`/`raw_duration`, `start`, `end`, `speed_ratio` gợi ý (`raw_duration / slot_duration`) và `fits_slot`.
- [x] Thêm helper `run_build_custom_voiceover(dub_custom_segments, output_dir)` tại `studio_nodes.py`:
  - Nhận snapshot JSON (`id`, `file`, `start`, `end`, `raw_duration`, `speed_ratio`).
  - Chỉ đọc `file` đã được backend lấy từ manifest của TTS operation cùng project; không tin path do client gửi.
  - Áp speed-up hoặc slow-down cho dải `0.25x`–`3.0x` bằng Rubberband/FFmpeg có sẵn.
  - Chèn silence padding và ghép nối thành master `voiceover.wav` duy nhất.

**Done when:** TTS operation sinh ra file WAV gốc nguyên bản; runner mới nhận JSON cấu hình tùy chỉnh để tua Rubberband và ghép ra master `voiceover.wav` chuẩn xác.

### Task 11.16 — Frontend: Dub Table Interactive Speed Input & Bi-directional Math
**Estimate:** 2.5h · **P0**  
**Files:** `frontend/src/features/studio/StudioDubPanel.tsx`, `frontend/src/features/studio/StudioSegmentsTable.tsx`

- [x] Thêm ô number input / stepper cho `speed_ratio` tại Dub table (dải `0.25x`–`3.0x`, bước `0.01`, giữ 3 chữ số thập phân để không làm mất giá trị như `0.454`).
- [x] Khi TTS hoàn tất, merge manifest vào `dubSegments` và lưu `file`, `rawDuration`, `speedRatio`, `status: ready` trong `StudioDocument`; Dub table hiển thị đúng filename của từng row.
- [x] Xử lý toán 1 chiều (Dub Table → Timeline): Khi thay đổi `speed_ratio`, tự động tính toán `end_time` mới:
  $$\text{display\_duration} = \frac{\text{raw\_duration}}{\text{speed\_ratio}}$$
  $$\text{end\_time} = \text{start\_time} + \text{display\_duration}$$
- [x] Cập nhật độ dài block trên Timeline ngay lập tức.
- [x] Cho phép xem thử Preview câu dub tức thì bằng HTML5 Audio `audio.playbackRate = speed_ratio`.
- [x] Preview tổng phát raw clips theo `start/end/speedRatio` hiện tại song song với BGM/vocals stems; không phát lại master WAV cũ của lần Generate.
- [x] Chỉnh `start`, `end` hoặc `speed_ratio` không làm raw audio `stale`; chỉ sửa `text` mới yêu cầu Generate lại.

**Done when:** Bấm tăng/giảm tốc độ ở Dub table làm co dãn khối audio trên Timeline tương ứng và nghe preview được ngay.

### Task 11.17 — Frontend: Timeline Resizing & Realtime Speed Sync
**Estimate:** 2.0h · **P0**  
**Files:** `frontend/src/features/studio/timelineAdapters.ts`, `frontend/src/features/studio/StudioTimelineEditor.tsx`

- [x] Xử lý toán chiều ngược lại (Timeline → Dub Table): Khi nắm kéo mút phải của Voice block trên Timeline làm thay đổi `end_time`:
  $$\text{display\_duration} = \text{end\_time} - \text{start\_time}$$
  $$\text{speed\_ratio} = \frac{\text{raw\_duration}}{\text{display\_duration}}$$
- [x] Cập nhật con số `speed_ratio` nhảy số realtime trên ô input ở Dub table.
- [x] Lưu state danh sách `customDubSegments` đã tinh chỉnh vào `StudioDocument`.

**Done when:** Nắm kéo block Voice trên Timeline tự động cập nhật tỉ lệ `speed_ratio` ở Dub table và lưu vào Studio state.

### Task 11.18 — Integration: Render Custom Dub Pipeline End-to-End
**Estimate:** 2.0h · **P0**  
**Files:** `backend/app/application/studio_operations.py`, `frontend/src/features/studio/StudioExportModal.tsx`

- [x] Khi bấm **Render**, frontend lưu `StudioDocument` trước; payload chỉ gửi operation IDs và gains, không gửi path/file tùy ý.
- [x] Lúc tạo render operation, backend chụp snapshot `dubSegments`, đối chiếu `id` + `text` với manifest của TTS operation, rồi lấy `file`/`raw_duration` từ manifest đáng tin cậy.
- [x] Worker lưu snapshot đầy đủ thành `custom_dub_manifest.json`, gọi `run_build_custom_voiceover()` và tạo master `voiceover.wav` mới trong thư mục render operation.
- [x] Trộn master `voiceover.wav` + BGM (`no_vocals.wav`) + vocals (`vocals.wav`) + `.ass` subtitle + video gốc $\rightarrow$ file MP4 hoàn chỉnh.
- [x] Automated backend tests và frontend production build pass cho contract custom render.
- [ ] Kiểm tra sản phẩm MP4 xuất ra khớp chính xác vị trí thời gian và tốc độ giọng nói đã chỉnh trên Frontend.

**Done when:** Xuất video MP4 thành công với giọng lồng tiếng khớp chuẩn theo đúng thông số speed/timing tùy chỉnh trên UI.
