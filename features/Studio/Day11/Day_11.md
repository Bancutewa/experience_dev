# Day 11 — Studio Dub và mixer ba kênh

> Cập nhật 2026-08-12 theo contract Tasks 11.15–11.18: Generate giữ raw clip; timing/speed chỉ được áp khi Render.

## Mục tiêu phần mở rộng

1. Khi Generate/Regenerate Dub, TTS và Demucs chạy đồng thời. Nếu stems đã hoàn thành và còn hợp lệ thì tái sử dụng, không chạy lại Demucs.
2. Backend cung cấp raw WAV từng câu, `no_vocals.wav`, `vocals.wav`; master `voiceover.wav` được dựng mới từ cấu hình hiện tại khi render.
3. Frontend mute audio source video và phát ba full track đồng bộ; ba slider thay đổi gain ngay trong browser, không gọi backend.
4. Export tạo fresh ASS rồi render một lượt với ba gain `voice_volume`, `bgm_volume`, `vocals_volume`.

## Giả định và mặc định

- Source media không bị thay thế bên trong cùng một Studio project; vì vậy một separation operation hoàn thành có thể tái sử dụng.
- UI hiển thị 0–100%, API dùng số tuyến tính 0.0–1.0. Mặc định: AI Voice 100%, BGM 100%, Original Vocals 0%.
- “Realtime” nghĩa là không có network round-trip khi kéo slider. Media element được sửa drift khi lệch video quá 150ms; sample-accurate Web Audio không thuộc MVP.
- Nếu Demucs thất bại, giữ kết quả TTS và cho retry separation riêng; không giả lập BGM/vocals từ audio source đã trộn.

## Contract chính thức từ Task 11.15

```text
Generate Dub
  -> provider sinh raw segments/*.wav, không trim/đổi speed
  -> tts_manifest.json + Studio operation output
  -> frontend merge file/rawDuration/speedRatio vào StudioDocument
  -> người dùng chỉnh start/end/speedRatio (không cần Generate lại)
  -> Render chụp snapshot StudioDocument
  -> backend ghép snapshot với file đáng tin cậy từ TTS manifest
  -> custom_dub_manifest.json
  -> xử lý từng raw WAV + silence -> render-operation/voiceover.wav
  -> mix voiceover + no_vocals + vocals + fresh ASS + source video
```

Chỉ thay đổi `text` làm raw clip cũ thành `stale` và bắt buộc Generate lại. `start`, `end`, `speedRatio` là tham số hậu xử lý nên được lưu rồi áp dụng tại render.

## Contract mới

### Separate operation

```json
{
  "node": "separate",
  "options": {}
}
```

Operation không nhận `input_operation_id`, dùng source media owner-scoped của project và lưu:

```text
storage/projects/{projectId}/studio/{operationId}/no_vocals.wav
storage/projects/{projectId}/studio/{operationId}/vocals.wav
```

`output`:

```json
{
  "background_file": "no_vocals.wav",
  "vocals_file": "vocals.wav"
}
```

Hai file được tải qua artifact endpoint hiện có với query `file`, dùng allowlist tên file cố định và kiểm tra project ownership.

### Audio mixer state

Không thêm DB column. Lưu config export trong `StudioDocument.document.inspector.audioMix`:

```json
{
  "voice": 1.0,
  "bgm": 1.0,
  "vocals": 0.0
}
```

### Render operation

```json
{
  "node": "render",
  "input_operation_id": "<fresh-subtitle-operation-id>",
  "options": {
    "voice_operation_id": "<done-tts-operation-id>",
    "separate_operation_id": "<done-separate-operation-id>",
    "voice_volume": 1.0,
    "bgm_volume": 0.8,
    "vocals_volume": 0.0
  }
}
```

Backend validate cả ba operation cùng project, đúng node, trạng thái `done`, artifact tồn tại và volume nằm trong 0.0–1.0. `options: {}` vẫn render subtitle-only để giữ tương thích.

Frontend không đính kèm segment path trong render payload. Backend chụp `dubSegments` từ `StudioDocument`, đối chiếu `id` và `text` với TTS manifest, chỉ lấy `file`/`raw_duration` từ operation cùng project rồi lưu snapshot bất biến vào `custom_dub_manifest.json`.

FFmpeg áp `volume` riêng cho ba input, `amix=normalize=0`, sau đó dùng loudness normalization hiện có và burn fresh ASS trong cùng một render.

## Luồng triển khai

1. **11.10 — Studio Separate:** thêm node, adapter Demucs, hai artifact và API owner-scoped.
2. **11.11 — Three-track Render:** mở rộng schema/dependency validation và `render_transform` với vocals input + ba gain.
3. **11.12 — Parallel Studio State:** polling theo operation ID; Generate Dub tạo TTS và ensure/reuse Separate song song.
4. **11.13 — Browser Mixer + Export:** tải ba Blob URL, đồng bộ play/pause/seek/drift, lưu sliders và gửi config vào render.
5. **11.14 — Regression/QA:** backend focused tests, frontend build/lint, `git diff --check`, sau đó QA với media thật khi có fixture phù hợp.

## Files cần sửa

- Backend: `models/schemas.py`, `application/studio_operations.py`, `services/studio_nodes.py`, `api/projects_studio.py`, `nodes/render/__init__.py`, `pipeline/editor.py`, Studio tests.
- Frontend: `api/types.ts`, `api/studio.ts`, `StudioContext.tsx`, `StudioContextValue.ts`, `Studio.tsx`, `StudioVideoPlayer.tsx`, `StudioDubPanel.tsx`.

## Acceptance criteria

- TTS và Separate có thể chạy/poll đồng thời mà operation này không hủy timer operation kia.
- Regenerate TTS tái sử dụng separation đã hoàn thành.
- Reload Studio khôi phục ba gain và operation gần nhất.
- Slider không phát sinh request backend; play/pause/seek giữ ba full track đồng bộ.
- Render từ fresh ASS và đúng TTS/Separate snapshot; cross-project hoặc sai node bị từ chối.
- MP4 đầu ra chứa subtitle đã sửa và ba nguồn audio theo gain đã gửi.

## Hành vi sản phẩm đã chốt

1. Trong tab **Dub**, bấm **Add Dub**.
2. Frontend lưu `dubSegments`; backend chụp bản sao bất biến của layer này lúc tạo TTS operation.
3. Khi xong, backend trả manifest cho từng đoạn Dub cùng audio artifact; frontend thêm layer **Voice Dub** dưới layer Subtitle trên timeline. Mỗi block ban đầu khớp block Subtitle cùng `sourceSegmentId`.
4. Tab Dub có Dub table để sửa text, Start, End và Speed. Kéo/resize Voice Dub chỉ đổi `dubSegments`, không đổi Subtitle. Sửa text làm row `stale`; sửa timing/speed vẫn dùng raw WAV hiện tại.

## Không dùng API admin trực tiếp

Không gọi `GET/POST /api/admin/tools/localization-nodes/...` từ Studio. Đây là admin lab, không có project ownership, Studio history hay artifact theo project. Studio thêm node `tts` vào `StudioOperation` và dùng lại logic chuẩn `app.nodes.tts` / `process_dubbing`.

## Contract đề xuất

### Dub layer — dữ liệu được lưu

Lưu trong `StudioDocument.document_json` (không cần DB table mới):

```json
{
  "dubSegments": [
    {
      "id": "dub_1",
      "sourceSegmentId": 1,
      "text": "Xin chào thế giới",
      "start": 2.0,
      "end": 3.0,
      "status": "ready",
      "file": "segment_0001.wav",
      "rawDuration": 0.92,
      "speedRatio": 0.92
    }
  ]
}
```

`Add Dub` chỉ tạo layer nếu chưa có. Nếu layer đã được người dùng chỉnh, nút **Replace Dub from subtitles** phải yêu cầu xác nhận; không được ghi đè âm thầm. Layer được lưu trong `StudioDocument.document_json.tracks`, vì API Studio document/revision đã có sẵn.

### TTS operation — output

`POST /api/projects/{projectId}/studio/operations`

```json
{
  "node": "tts",
  "input_operation_id": "<whisper-or-translate-operation-id>",
  "options": { "language": "vi", "provider": "edge", "voice": null }
}
```

Khi tạo operation, backend đọc Dub layer đã lưu và copy nó vào `StudioOperation.input_json` cùng options. Đây là snapshot bất biến, không cần tạo thêm snapshot operation hay cho client gửi segments lần nữa.

Artifact project-owned: `voiceover.wav` và `tts_manifest.json`:

```json
{
  "segments": [
    {
      "id": "dub_1",
      "source_segment_id": 1,
      "text": "Xin chào thế giới",
      "start": 2.0,
      "end": 3.0,
      "file": "segment_0001.wav",
      "duration": 0.92,
      "raw_duration": 0.92,
      "speed_ratio": 0.92,
      "fits_slot": true
    }
  ]
}
```

## Frontend

- **Dub tab:** Add Dub, provider/voice/language, Generate/Regenerate, trạng thái polling và Dub table.
- **Dub table:** dùng lại pattern Subtitle table: double-click Start/End, Enter hoặc blur để lưu, Escape hủy; kiểm tra số hữu hạn, `start >= 0`, `end >= start`, precision 0.01 giây.
- **Timeline:** `timelineAdapters.ts` tạo hai `TimelineRow`: `subtitle-track` từ `segments`, `voice-track` từ `dubSegments`. Voice track có màu/effect riêng, trạng thái `ready|stale|failed`, và click để seek video.
- **Sửa timing:** Subtitle gọi `updateSegments`; Voice Dub gọi `updateDubSegments` và lưu Studio document. Hai layer không còn di chuyển cùng nhau sau khi Add Dub.
- **Audio state:** frontend tải raw audio theo từng row qua endpoint owner-scoped, hiển thị filename và preview bằng `HTMLAudioElement.playbackRate`; preview tổng schedule các raw clips theo timing hiện tại cùng BGM/vocals stems.

## Backend và render

1. Mở rộng `StudioOperationNode`, schema, presenter, `studio_operations.py` và `studio_nodes.py` với node `tts` owner-scoped.
2. TTS chụp Dub layer rồi dùng lõi synthesis hiện có, nhưng giữ từng provider WAV nguyên bản; không trim hoặc auto-rate raw clip.
3. Trước render, frontend lưu Dub state và tạo fresh ASS. Backend dựng master WAV mới từ snapshot custom, sau đó truyền master cùng hai stem vào three-track `render_transform`.

## `atempo_fit` và `should_videorate`

- `atempo_fit` trong request admin hiện **không được `TtsNode` đọc**. Runner luôn dùng `voice_autorate=True`, nên audio auto-fit luôn bật, bất kể giá trị field này.
- Auto-fit chỉ đổi tốc độ audio để vừa slot; không đổi video.
- `should_videorate=true` mới gọi `process_dubbing_with_video` và làm chậm video theo từng clip. Không đưa vào Studio MVP: video đổi thời lượng sẽ làm sai timebase của cả hai layer.

## Chia đầu việc triển khai

Kế hoạch được chia đúng theo bốn phần trình bày:

1. **Backend: Studio Operation `tts`** — Tasks 11.1–11.3: contract, Dub snapshot, TTS artifacts.
2. **Frontend: `dubSegments` & Tab Dub** — Tasks 11.4–11.5: state/API, Add Dub, Dub table và regenerate.
3. **Frontend: Voice Track Timeline** — Tasks 11.6–11.7: layer thứ hai và kéo/resize độc lập.
4. **Render Video kèm Voiceover** — Tasks 11.8–11.9: audio mode, render, automated tests và QA.

Checklist chi tiết, files, estimate và điều kiện hoàn thành: xem [TASKS.md](./TASKS.md).

## Files dự kiến

- Backend: `models/schemas.py`, `application/studio_operations.py`, `services/studio_nodes.py`, `api/projects_studio.py`, `api/project_presenters.py`, Studio operation tests.
- Frontend: `api/types.ts`, `api/studio.ts`, `StudioContext.tsx`, `StudioContextValue.ts`, `Studio.tsx`, `StudioInspector.tsx` hoặc `StudioDubPanel.tsx`, `StudioTimelineEditor.tsx`, `timelineAdapters.ts`.

## Kiểm chứng

1. Add Dub tạo one-to-one Dub rows khớp Subtitle rows; TTS chỉ chạy với dependency cùng project và snapshot được chụp tại thời điểm tạo operation.
2. Kéo/sửa Dub timing không làm Subtitle đổi và không bắt Generate lại; sửa text mới chuyển row sang `stale`.
3. Đổi tab khi TTS chạy vẫn nhận kết quả không cần F5.
4. Render MP4 dùng fresh ASS và `voiceover.wav` vừa dựng từ `custom_dub_manifest.json` của chính render operation.

## Chưa làm

Waveform trimming, per-line regenerate, undo/history, và video slow-down. Chúng không cần thiết để có Dub table + voice layer chỉnh sửa được và sẽ làm tăng đáng kể contract/render complexity.

## Áp dụng ponytail và karpathy-guidelines

- **Ponytail:** dùng Studio document, Studio operation, polling và timeline library hiện có; không thêm bảng DB, worker/queue mới, snapshot operation phụ hoặc API audio từng row.
- **Karpathy:** mỗi task chỉ chạm các file thuộc flow Dub, có điều kiện Done when và test ownership/timing/render tương ứng.

---

## Tóm tắt các đầu việc triển khai (Trình bày ngắn gọn)

### 1. Backend: Tích hợp Studio Operation `tts`
* **Lý do làm**: Tái sử dụng lõi TTS có sẵn (`app.nodes.tts`), chuyển dữ liệu lưu trữ từ Admin Lab về phạm vi dự án Studio (lưu `voiceover.wav`, `tts_manifest.json` và âm thanh từng đoạn).
* **Kết quả đạt được**: Có API lồng tiếng chuẩn theo dự án, không phụ thuộc Admin, cung cấp đủ dữ liệu audio phân đoạn cho Frontend.

### 2. Frontend: Quản lý trạng thái `dubSegments` & Giao diện Tab Dub
* **Lý do làm**: Cho phép người dùng bấm **Add Dub** để tạo layer lồng tiếng riêng, hiển thị bảng sửa text/thời gian từng đoạn Dub và xử lý nút Generate/Regenerate.
* **Kết quả đạt được**: Người dùng chỉnh sửa được nội dung và mốc thời gian giọng đọc độc lập với phụ đề gốc.

### 3. Frontend: Hiển thị Hàng lồng tiếng (Voice Track) trên Timeline
* **Lý do làm**: Bổ sung hàng `voice-track` thứ hai trên Timeline Studio song song với `subtitle-track`.
* **Kết quả đạt được**: Trực quan hóa các khối giọng nói, hỗ trợ kéo/thay đổi thời lượng khối Dub độc lập và hiển thị rõ trạng thái audio (`ready` / `stale`).

### 4. Tích hợp Render Video kèm Voiceover
* **Lý do làm**: Dùng `voice_operation_id` để lấy raw clips, dựng fresh master WAV theo JSON timing/speed rồi trộn với hai stem và fresh ASS.
* **Kết quả đạt được**: Mỗi render có manifest và master voice riêng, không ghi đè hay tái sử dụng nhầm bản đã căn chỉnh cũ.
