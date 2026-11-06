# Việc còn mở

Mỗi mục: hiện tượng → nguyên nhân (đã đọc code) → ảnh hưởng → hướng sửa. Số đo lấy từ project 18 (153 câu, 2026-11-06). Thứ tự đề xuất ở `README.md`.

| # | Việc | Loại | Mức |
|---|---|---|---|
| 1 | Thêm/xóa câu, mọi sửa dub PATCH cả mảng | Dung lượng request | **Xong** (`af0183e8`, `4d0a2354`, `ac94cb8d`) |
| 1b | Xóa câu có giọng: giọng vẫn còn trong voiceover | Lỗi chức năng | **Xong** (`ac94cb8d`) |
| 1c | Field thừa trong response GET dịch | Dung lượng response | **Xong** phần dub + `document`; còn `speaker`/`status` của câu (để riêng) |
| 2 | Chỉnh tốc độ rồi tạo lại giọng không giữ tốc độ | Không phải lỗi (debounce ô tốc độ) | Đóng. Kèm theo đã sửa "Tạo giọng đọc / Cập nhật lồng tiếng" giữ tốc độ (`ac94cb8d`) |
| 3 | Output TTS chở cả manifest (có `text`) | Dung lượng response | **Xong** (`3f05940b`, nhánh `refactor/studio-tts-partial-dubs`, chưa push) |
| 4 | Request TTS / rút gọn / render gửi cả danh sách dub | Dung lượng request | **Xong** (`3f05940b`); còn test tay render, câu mới, xóa câu, rút gọn AI |
| 5 | `translation-context` gọi 2 lần | Không phải lỗi (chỉ bản dev) | Không sửa |
| 6 | Lỗi "chưa chọn chế độ dịch" bị ẩn | Lỗi UX | Nhỏ, nên sửa sớm |
| 7 | Chưa test tay | Kiểm chứng | — |

---

## 1. Thêm/xóa câu (và mọi sửa dub) PATCH cả mảng — xong

**Hiện tượng**: thêm 1 câu → PATCH `translateSegments` 154 câu (24.6 KB) + PATCH `dubSegments` 154 dub (45.0 KB). Xóa tương tự. Đổi tốc độ / kéo clip giọng → PATCH cả mảng dub (~45 KB).

**Nguyên nhân**: (1) BE trả 400 khi `segmentUpdates` có id chưa tồn tại, và không có field để xóa. (2) FE: `changedTranslateLines` trả `null` khi số câu đổi → gửi cả mảng; hàm lưu dub luôn gửi cả mảng.

**Plan (đã chốt — làm giống phần sửa, không đổi kiến trúc)**

```json
{ "base_revision": 82, "segmentUpdates": [câu mới hoặc câu sửa], "deletedSegmentIds": ["id"] }
{ "base_revision": 83, "dubUpdates": [dub mới hoặc dub sửa], "deletedDubIds": ["dub_id"] }
```

- Vẫn 2 PATCH riêng (câu, dub) như hôm nay; mỗi request có `base_revision` của nó.
- Một request chỉ một loại: `document`, hoặc nhóm câu (`segmentUpdates` / `deletedSegmentIds`), hoặc nhóm dub (`dubUpdates` / `deletedDubIds`).
- BE: id đã có → thay; id chưa có → thêm; `deleted…Ids` → bỏ; rồi gọi hàm ghi hiện có (tự sắp theo `start`; dub cũ giữ `text`; dub mới thiếu `text` → 400). Xóa id không tồn tại, hoặc vừa sửa vừa xóa cùng id → 400. Không đụng `document_json`, revision +1. Response có `needsRevoiceIds`.
- Guard cũ giữ nguyên: câu dịch rỗng hết mà đã có translate xong → không xóa `translate.json`.
- FE: `changedTranslateLines` trả câu mới/đổi + id bị xóa thay vì `null`; hàm lưu dub làm giống vậy. Các chỗ gọi trong `Studio.tsx` không đổi.
- Ngoài phạm vi: transcript, dọn đường `document` cũ.

**Tasks**
- [x] BE: schema 3 field mới + validator; `save_draft` áp thay đổi cho câu và dub; test. (`af0183e8`)
- [x] FE: câu + dub gửi thay đổi; test; build. Sửa lỗi làm tròn: dub chưa đụng bị gửi lại lần đầu. (`4d0a2354`)

**Bước 2 (đã chốt): thêm/xóa câu không đụng dub ở FE — mỗi thao tác 1 PATCH**

Vì sao: dub nháp khi thêm câu chỉ để dòng có chỗ gắn cảnh báo/nút tạo giọng. BE đã trả `needsRevoiceIds`, worker đã tự dùng lại audio cũ và chỉ đọc câu mới/đổi text (`generateDub` dựng dub từ câu dịch, id `dub_<idCâu>`). Thao tác người dùng không đổi; banner vẫn có.

- [x] BE `needs_revoice_ids`: câu chưa có dub, trong project đã có dub có audio → cần tạo giọng. Xóa câu (`deletedSegmentIds`) → xóa luôn dub của câu đó trong manifest. Test.
- [x] FE: `addTranslatedSegments` bỏ tạo dub nháp; xóa câu bỏ lọc dub (BE xóa); dòng không có dub mà id nằm trong `needsRevoiceIds` vẫn hiện cảnh báo + nút (id `dub_<idCâu>`), banner đếm cả dòng đó. Test; build.
- [x] Test tay (Chrome, project 18, 2026-11-06):
  - Thêm câu → 1 PATCH 196 B (`segmentUpdates`), response `needsRevoiceIds` có câu mới, banner hiện; F5 vẫn hiện.
  - Nút tạo giọng của dòng mới: báo giá chỉ tính 8 ký tự (câu mới), TTS xong dub `ready`, banner tắt. (Phát hiện + sửa: 2 chỗ dựng báo giá theo dòng — desktop/mobile — chưa có dub của câu mới → `dubsWithTargetText`.)
  - Xóa câu đã có giọng → 1 PATCH (`deletedSegmentIds`), không PATCH dub; GET + `tts_manifest.json` không còn câu/dub đó.
  - Đổi tốc độ lần đầu sau khi tải trang → 1 PATCH ~390 B, `dubUpdates` 1 phần tử.
  - Chưa test: kéo clip giọng trên timeline (cùng hàm lưu dub).
  - Ghi nhận: dòng mới hiện chữ "Đã đổi bản dịch — cần tạo lại giọng" (hơi sai nghĩa với câu mới); nút "+"/"−" tốc độ tưởng không đối xứng (1.000 → 1.347 → 1.097) — không phải lỗi, xem #2.

---

## 1b. Xóa câu có giọng: giọng vẫn còn trong voiceover — xong

**Hiện tượng**: xóa một câu đã có giọng → text mất nhưng `voiceover.wav` vẫn còn giọng câu đó (preview phát file tổng vì `DUB_AUDIO_LAYER_ENABLED = false`). Banner "Cập nhật lồng tiếng" hiện, nhưng F5 thì mất. Render bị chặn: *"Dub đã thay đổi sau lần Generate TTS"* (`_render_voiceover_ref`, so `voice_hash`). Có từ trước (đường xóa cũ cũng vậy).

**Nguyên nhân**: banner dựa vào `dubSetChangedSinceGen` (FE so id dub với output TTS trong bộ nhớ). Khi xóa, `write_dub_segments` ghi đè cả bản sao manifest của operation (`studio/<op_id>/tts_manifest.json`) — chính bản output TTS đọc lại sau F5 → hết khác biệt.

**Plan (đã chốt)**
- BE `voiceover_needs_rebuild(db, project_id)`: `compute_voice_hash(dub trong tts_manifest.json) != output_json.voice_hash` của lần tạo giọng gần nhất (đúng phép so của render; `output_json` không bị ghi đè). Chưa có hash → `false`.
- Trả `voiceoverNeedsRebuild` ở GET tab dịch, response PATCH (câu, dub), output TTS xong.
- FE: banner "Cập nhật lồng tiếng" + modal xuất dùng cờ này thay `dubSetChangedSinceGen` → còn sau F5, chỉ tắt khi dựng lại xong.
- Sửa luôn #2 phần "Tạo giọng đọc / Cập nhật lồng tiếng" (`generateDub`): dựng danh sách từ dub đang có, **giữ `speedRatio`/`start`** của câu giữ audio; chỉ bỏ tốc độ cũ ở câu sẽ đọc lại (`row.dub.needsRevoice`: đổi text / ngôn ngữ / giọng); câu chưa có dub thì tạo mới. Báo giá banner dùng cùng danh sách.
- Lưu ý: chỉ 0 credit khi không có câu đổi text; câu trong `needsRevoiceIds` vẫn được đọc + tính tiền như hôm nay.

**Tasks**
- [x] BE: hàm + 3 chỗ trả cờ; test (xóa dub / đổi tốc độ → true; vừa tạo giọng → false; chưa có giọng → false).
- [x] FE: state cờ từ GET/PATCH/TTS xong; banner + modal dùng cờ (thay `dubSetChangedSinceGen`); `generateDub` + báo giá banner dùng `fullRunDubs` (giữ tốc độ); test; build.
- [x] Test tay (Chrome, project 18): sau khi xóa câu có giọng + đổi tốc độ, F5 → GET `voiceoverNeedsRebuild: true`, banner "Cập nhật lồng tiếng" vẫn hiện. Bấm → báo giá 0 ký tự / 0 credit, dub câu #1 giữ `speedRatio` 1.097. Xong → cờ `false`, banner tắt, F5 vẫn tắt; voiceover mới (153 dub) không còn dub câu đã xóa.
  - Chưa test: render sau khi dựng lại; nghe preview bằng tai.

---

## 1c. Dọn field thừa trong response GET dịch — xong (trừ `speaker`/`status` của câu)

Đối chiếu `GET ?tab=translate` (project 15, 67 câu, 60.9 KB) với code FE: field nào FE không đọc thì bỏ.

- `dub.id` = luôn `dub_<idCâu>` (FE `createDubSegments`, BE automation, worker giữ id; tách clip tạo id khác nhưng đang tắt `TIMELINE_SPLIT_ENABLED`) → FE tự ghép.
- `dub.slot_start`, `slot_end`, `slot_duration`, `fits_slot`, `duration`: FE tự tính `slotEnd`/`fitsSlot` (`dialogueRows`), dùng `rawDuration`; `autoShorten` đọc các field này từ output TTS (`output.segments`), không từ GET.
- `document.dubSourceOperationId`, `dubSourceTranslateOperationId` (chỉ chép vào `ttsResult.source_*`, không ai đọc), `transcriptSourceOperationId` (chỉ gán `appliedWhisperIdRef`, không ai đọc), `translateSourceTranscriptOperationId` (chép vào `translatedResult`, không ai đọc).
- Giữ: `dub.start/end/status/speedRatio/rawDuration/file/leadIn`; `translateSourceOperationId` (tự mở tab Dịch); câu `speaker/status/review` (xuất file, nhãn kiểm tra); `tracks` để việc dọn `document`.

**Tasks**
- [x] BE: xóa 5 field slot/`duration` tại nguồn (`_to_frontend_segment`); GET bỏ `dub.id` (output TTS vẫn giữ `id` vì không lồng trong câu); bỏ 4 field `document`. Test.
- [x] FE: `splitTranslateLines` tự ghép `id = dub_<idCâu>`; xóa `appliedWhisperIdRef`, `ttsResult.source_*`, `source_transcript_operation_id` và field trong kiểu dữ liệu. Test; build.
- [ ] Test tay: F5, sửa/thêm/xóa câu, đổi tốc độ, tạo giọng 1 câu → chạy như cũ; đo lại cỡ GET.
- [ ] Để riêng: `speaker`, `status` của câu dịch — không ai ghi, FE không đọc (chỉ normalizer gán `""`); bỏ cần sửa normalizer/kiểu FE và bỏ key khi đọc `translate.json` cũ (schema `extra: forbid`). `review` cần giữ.

---

## 2. Chỉnh tốc độ rồi tạo lại giọng không giữ tốc độ — không phải lỗi

**Hiện tượng** (người dùng báo): nhập tốc độ ở ô input → bấm tạo lại giọng → tốc độ không như đã chỉnh.

**Kết luận (người dùng xác nhận 2026-11-06)**: ô tốc độ có debounce — bấm trước khi giá trị kịp lưu nên tưởng mất. Nút "+"/"−" cũng đúng: mỗi lần ±0.25 trên `speedRatio` (`StudioDialoguePanel.tsx:779/803`); dãy 1.000 → 1.347 → 1.097 ghi được là do giá trị thật lúc đầu là 1.097 (1.097 + 0.25 = 1.347), ô hiện giá trị cũ.

Đã sửa kèm (không liên quan debounce): "Tạo giọng đọc / Cập nhật lồng tiếng" bỏ tốc độ của mọi câu → giờ giữ tốc độ câu không đọc lại (`ac94cb8d`, xem #1b).

---

## 3. Output TTS chở cả manifest (có `text`) — xong

Mô tả dưới đây là hiện trạng **trước khi sửa**; cách sửa + kết quả ở "Plan #3 + #4".

**Khi nào**: mọi response có operation TTS đã `done`:
- `GET /studio/operations` (danh sách) — mỗi F5 / vào Studio. Khi TTS mới xong, BE xóa các operation TTS cũ (`studio_operations.py` ~2731), nên danh sách chỉ có **1** TTS `done`.
- Poll cuối `GET /studio/operations/{id}` khi TTS vừa xong.

**Hiện trạng** (`backend/app/api/project_presenters.py:219`, `studio_operation_json`): TTS `done` → `output` = **toàn bộ** `tts_manifest.json` (`language`, `provider`, `voice`, `segments` 153 dòng, mỗi dòng có `text`, `window`, `slot_*`, `lead_in`, `duration`, `fits_slot`…) ≈56 KB. Poll cuối (`projects_studio.py:477`) ghép thêm `dubSegments` (cùng danh sách, bỏ `text`) → dữ liệu dub đi 2 lần, ≈96 KB. Hệ quả phụ: `dub.text` vẫn tới FE qua đường này.

**FE còn đọc `output.segments` ở 2 chỗ** (`dubSetChangedSinceGen` đã bỏ ở 1b):

| Chỗ | Dùng gì | Thay bằng |
|---|---|---|
| `dubPreviewSegments` (`Studio.tsx:766`) | `id`, `file`, `raw_duration` | `dubSegments` — đã có `file`, `rawDuration` |
| Gợi ý rút gọn tự động (`Studio.tsx:1911` → `rushedManifestLines`, `autoShorten.ts:81`) | `text`, `raw_duration`, `speed_ratio`, `fits_slot`, `window` | `output.dubSegments` của poll + text câu dịch (theo `sourceSegmentId`); `window` thêm vào dub; `fits` tự tính `rawDuration / speedRatio <= window + 0.05` (đúng công thức worker, `studio_nodes.py`) |

Còn lại FE đọc từ `output`: `voice`, `provider`, `language` (`dialogueRows.ts:192`, `StudioDubConfig`, `MobileDubControls`) → phải giữ. `mapWhisperTranscript` đọc `output.segments` nhưng chỉ cho whisper.

`window` (= slot + lead-in + thời gian mượn câu sau) chỉ worker tính được → BE phải trả, FE không tự tính.

**Kiểm chứng (DevTools → Network)**: F5 → request `studio/operations` → Response, tìm `"node":"tts"` → `output.segments` 153 phần tử có `text`. Tạo giọng 1 câu → poll cuối `operations/<id>` có cả `segments` lẫn `dubSegments`. Sau khi sửa: `output` của TTS chỉ còn `language/provider/voice` (+ `dubSegments`… ở poll).

---

## 4. Request TTS / rút gọn / render gửi cả danh sách dub — xong

Mô tả dưới đây là hiện trạng **trước khi sửa**.

**Khi nào** — mỗi thao tác gửi 2 lần (POST `billing/quote` + POST `studio/operations`), trừ render (quote render không mang dub):

| Thao tác | Code | Gửi | Cỡ (project 18) |
|---|---|---|---|
| Banner "Tạo lại giọng N câu", một giọng | `generateDub` (`Studio.tsx:1588`), chọn ở `:1756` | 153 dub **có `text`**, `target_segment_ids: []` | 26.8 KB |
| "Tạo giọng đọc" / "Cập nhật lồng tiếng" | `generateDub` | như trên | ~27 KB |
| Tạo giọng 1 câu; banner nhiều giọng | `generateTargetDubs` (`:1686`) | 153 dub + `target_segment_ids` | ~45 KB |
| Rút gọn AI 1 câu / nhiều câu | `:2172`, `:1975` | cả danh sách, câu mục tiêu mang text mới, bỏ `speedRatio` | 44.9 KB |
| Render | `:2289` | `dubSegments` cả danh sách | 45.1 KB |

**Vì sao FE gửi cả danh sách**: worker dựng `voiceover` từ **mọi** dub; FE còn chỉnh dub ngay trong danh sách gửi đi — text mới + bỏ tốc độ cho câu đọc lại (`fullRunDubs`, `revoiceSegments`), câu mới thêm (chưa có dub), giọng từng câu (`withLineVoices`: một giọng → xóa `voice`; nhiều giọng → câu mục tiêu lấy giọng nhân vật, câu khác giữ `voice` cũ hoặc giọng của lần chạy trước).

**BE đã có sẵn**: `_dub_segments` (`studio_operations.py:1294`) — không gửi `dubSegments` → đọc manifest; dub gửi thiếu `text` → lấy text đã lưu (`_with_stored_dub_text`). Quote (`resolve_studio_billing`) và tạo operation đi chung hàm này → quote và lần chạy luôn khớp. FE luôn `flushDubSegments()` trước khi gửi (kể cả render, `:2255`) → manifest là bản mới nhất.

**Không giảm được**: `input_json` trong DB — BE ghi danh sách đã gộp vào `options["dubSegments"]` (`:1910`) vì worker cần đủ. Chỉ request nhỏ lại.

**Kiểm chứng (Network, bật Preserve log, lọc `operations|quote`)**: một giọng, sửa text 1 câu có giọng → bấm banner → Payload `options.dubSegments` 153 phần tử có `text`, `target_segment_ids: []`. Nút tạo giọng 1 dòng → vẫn 153 phần tử, `target_segment_ids` 1 id. Render → `dubSegments` 153 phần tử. DB: `select id, node, length(input_json::text)/1024 kb from studio_operations where project_id=18 order by created_at desc limit 10;`

---

## Plan #3 + #4 — đã làm (`3f05940b`)

Nguyên tắc chung với #1: FE chỉ gửi phần khác với server; BE gộp vào bản đang lưu. Không đổi thao tác người dùng, không đổi worker.

**Đợt A — #3, response (rủi ro thấp)**
- BE: `_to_frontend_segment` thêm `window` khi manifest có. `studio_operation_json`: TTS `done` → bỏ `segments` (giữ `language/provider/voice`; fallback `output_json` cũng bỏ `segments`).
- FE: `dubPreviewSegments` đọc `dubSegments` (bỏ `manifestById`). Rút gọn tự động: hàm mới nhận `output.dubSegments` + câu dịch → `RushedLine[]` (thay `rushedManifestLines`).
- Test: BE response TTS không còn `segments`/`text`; FE test hàm rushed mới (vượt 1.5x, không vừa slot, thiếu `window` → bỏ qua). Build.
- Test tay: F5 đo cỡ danh sách operations; tạo giọng cả bài có câu bị đọc nhanh → popup rút gọn vẫn hiện; preview giọng phát đúng.

**Đợt B — render (rủi ro thấp)**
- FE: bỏ `dubSegments` khỏi options render. BE đã đọc manifest khi không có.
- Test: BE render không `dubSegments` → qua gate `voice_hash`; dub sửa sau TTS → vẫn bị chặn. Test tay: render 1 lần.

**Đợt C — TTS + rút gọn chỉ gửi dub thay đổi**
- Hợp đồng: `options.dubSegments` = chỉ dub **khác bản lưu** (câu đổi text / đọc lại / đổi giọng / mới thêm / text rút gọn). BE: lấy manifest → thay theo id, thêm id mới (thiếu `text` → 400 như cũ) → sắp theo `start` → áp luật giọng như `withLineVoices` (đọc `dubCast.mode` trong document: một giọng → bỏ `voice`; nhiều giọng → dub không gửi giữ `voice` của nó, thiếu thì lấy `voice` của TTS gần nhất). Gửi cả danh sách như cũ vẫn chạy (gộp đè toàn bộ = như hôm nay).
- FE: `fullRunDubs` / `revoiceSegments` / 2 chỗ rút gọn / `dubQuoteSegments` / params `useRevoiceRetry` lọc ra phần khác (so với `dubSegments` đã lưu: text, `speedRatio`, `voice`, chưa có).
- Test then chốt: BE — với cùng dữ liệu, danh sách gộp từ phần khác **bằng** danh sách đầy đủ FE gửi hôm nay (một giọng, nhiều giọng, câu mới, đổi ngôn ngữ → gửi tất cả); quote cùng số ký tự. FE — hàm lọc phần khác.
- Test tay: mỗi dòng trong bảng trên → payload < 1 KB với 1 câu; báo giá như trước; giọng/tốc độ câu không đụng giữ nguyên; nhiều giọng đổi giọng 1 nhân vật.

Ngoài phạm vi: thu nhỏ `input_json` trong DB.

**Đã làm khác plan / phát sinh**
- `StudioDubSegment` (BE schema, `extra: forbid`) thêm `window` — FE gửi lại dub khi PATCH/TTS, thiếu field là 400. Chỉ đọc, `write_dub_segments` không ghi lại (manifest mất `window` sau PATCH dub đầu tiên; rút gọn tự động chỉ chạy ngay sau TTS nên không ảnh hưởng).
- FE full run gửi dub khi: khác bản lưu (bỏ qua `text`), **hoặc** dòng nằm trong `revoicedLineIds` ∪ `needsRevoiceIds` (dub draft đổi text không có cờ `needsRevoice` ở dòng). Hàm `fullRunChanges`.
- Lượt tạo giọng theo câu / rút gọn: chỉ gửi dub mục tiêu (lọc theo id).
- Danh sách gửi có thể rỗng (chỉ dựng lại voiceover) → bỏ điều kiện `quoteSegments.length === 0` ở `StudioDubConfig` / `MobileDubControls` (`canGenerate` đã chặn trường hợp không có câu).
- Báo giá theo dòng (desktop `StudioDialoguePanel`, mobile `MobileDialogueSegmentList`) dựng riêng → `dubsWithTargetText` đổi thành `targetDubWithText`, trả 1 dub. Lộ ra khi test Chrome.
- 10 file test Studio: mock `useStudio` thêm `needsRevoiceIds: []` (Studio đọc field này khi render).
- Automation (`studio_automation_runner`) vẫn gửi cả danh sách; BE gộp → dub đã lưu mà không có trong danh sách sẽ được giữ (trước: bị bỏ). Project tự động chạy lần đầu không có dub lưu nên không đổi.

**Tasks**
- [x] Đợt A: BE bỏ `segments`, thêm `window`; FE preview đọc `dubSegments`, `rushedDubLines` thay `rushedManifestLines`. Test.
- [x] Đợt B: render không gửi `dubSegments`. Test BE (`test_render_without_a_dub_list_reads_the_stored_one`).
- [x] Đợt C: BE `_with_stored_dubs`; FE `fullRunChanges`, lọc mục tiêu, `targetDubWithText`. Test BE `test_studio_tts_partial_dubs.py` (gộp = danh sách đầy đủ, một/nhiều giọng). FE 888/888, build. BE các file studio/render/TTS/billing: 830 qua, 2 đỏ có sẵn.
- [x] Test tay Chrome (Edge, project 18, 2026-11-06):
  - F5: `GET studio/operations` 2.5 KB cả danh sách, output TTS chỉ `language/provider/voice` (trước ~56 KB).
  - Một giọng, sửa câu 2 → banner: quote + POST 1 dub, 0.34–0.39 KB (trước 26.8 KB), quote đúng 22 ký tự. Poll cuối 33.9 KB (trước 96 KB), 153 dub không `text`; câu 2 audio mới, các câu khác giữ tốc độ; banner tắt.
  - Nút tạo giọng 1 dòng: POST 1 dub + `target_segment_ids` 1 id, 0.44 KB; quote theo dòng 0.41 KB (sau khi sửa, trước 33 KB).
- [x] Test tay nhiều giọng (Edge, project 18):
  - Gán #2 → A (Quang Vinh), #3 → B (Ngọc Ánh); banner "Tạo lại giọng 2 câu": quote + POST 2 dub, 0.85 KB, 65 ký tự. Sau chạy: #2/#3 đúng giọng, 151 câu còn lại ghi giọng lần chạy (BE tự gán); banner tắt.
  - Đổi giọng A → Duy Khánh: chỉ #2 bị đánh dấu; gửi 1 dub, 0.50 KB. Sau chạy: #2 giọng mới, #3 giữ giọng B, 151 câu giữ giọng cũ.
  - "Tạo lại lồng tiếng" không đổi gì → `dubSegments: []`, quote 0.
  - Phát hiện + sửa: lần đầu bật nhiều giọng, quote cả bài gửi 153 dub (41.8 KB, kết quả vẫn đúng 65 ký tự) vì dub chưa có `voice`. `fullRunChanges` so giọng theo luật BE (`dub.voice` hoặc giọng lần chạy) → 2 dub, 0.61 KB.
  - Project 18 đang để chế độ nhiều giọng (#2, #3 có nhân vật).
- [ ] Test tay còn lại: render (không `dubSegments`; đổi tốc độ rồi render → bị chặn); thêm câu mới → tạo giọng; xóa câu có giọng → "Cập nhật lồng tiếng" gửi `[]`, voiceover không còn câu đó; rút gọn AI 1 câu; popup rút gọn tự động sau khi tạo giọng cả bài có câu > 1.5x.
- [x] `_with_stored_dubs` lấy giọng lần chạy qua `current_dub_manifest` (manifest project, thiếu thì bản trong thư mục operation — cùng đường với `read_dub_segments`). Test `test_stored_dubs_take_the_run_voice_from_the_operation_copy_when_the_project_copy_is_gone`.

---

## 5. `translation-context` gọi 2 lần — không cần sửa

**Hiện tượng**: mỗi lần vào tab Dịch có 2 `GET /studio/translation-context` (1.7 KB) cùng giây.

**Nguyên nhân**: `TranslationContextButton` (`features/studio/TranslationContextButton.tsx`) gọi API trong `useEffect` khi mount. `frontend/src/main.tsx` bọc app trong `<StrictMode>` → ở bản dev React mount–unmount–mount để dò lỗi effect, nên effect chạy 2 lần. Giao diện mobile là nhánh `return` riêng, không render cùng desktop.

**Kết luận**: bản build production gọi 1 lần mỗi khi vào tab (nút mount lại khi đổi tab). 1.7 KB, chấp nhận được.

---

## 6. Lỗi "chưa chọn chế độ dịch" bị ẩn

**Hiện tượng**: project tạo với "Tự động tạo transcript và dịch". Xóa trắng 1 câu → banner "Dịch lỗi — Dịch lại 1 câu" → bấm, báo giá hiện bình thường → xác nhận → POST trả `translate_mode_required` ("Hãy chọn chế độ dịch…"). Người dùng không thấy gì ở chỗ vừa bấm.

**Nguyên nhân**:
1. Automation bỏ qua kiểm tra chế độ dịch (`_validate_create`, `studio_operations.py:1364`: `authorization_source != "automation_plan"`) → project tự động **không lưu `translateMode`**. Mọi lần dịch tay về sau đều bị chặn tới khi chọn chế độ.
2. Báo giá không kiểm chế độ → nút xác nhận vẫn bật.
3. Lỗi có được lưu (`createStudioOperation` → `operationErrors.translate`) và hiển thị ở khung đỏ cuối phần cấu hình dịch (`StudioInspector.tsx:588`) — nhưng phần này ở đầu panel, có thanh cuộn riêng, xa banner. `useTranslateRetry` (`useTranslateRetry.ts:77`) nuốt lỗi bằng `.catch(() => undefined)`.
4. Cùng lúc, nút chính đổi thành "Thử lại" (`translateFailed` bật vì `operationErrors.translate`) — bấm nó sẽ dịch lại **toàn bộ**, không phải 1 câu. Dễ gây hiểu nhầm và tốn credit.

**Hướng sửa (cần chốt)**:
- (a) Gốc: automation lưu chế độ dịch nó đã dùng vào document → project tự động không còn thiếu chế độ. Cần kiểm automation dịch bằng chế độ nào.
- (b) Banner dịch lại câu trống: khi chưa có chế độ thì báo "chọn chế độ dịch" thay vì cho bấm.
- Đề xuất làm (a); (b) chỉ cần nếu còn đường khác tạo ra project thiếu chế độ.

---

## 7. Chưa test tay

- "Dịch lại" toàn bộ sau khi bỏ override.
- Nhiều giọng: đổi giọng nhân vật → vẫn báo cần tạo lại; luồng lồng tiếng đa giọng không bị ảnh hưởng.
- Rút gọn nhiều câu: 1 PATCH; không đủ credit → không lưu text.
- `./scripts/test-all.sh`.
- Số GET khi F5 ở lần test 2026-11-06 không đo được (tool Chrome mất dấu sau reload); lần đo trước là 1 GET.
