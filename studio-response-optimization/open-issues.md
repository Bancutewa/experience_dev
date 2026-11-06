# Việc còn mở

Mỗi mục: hiện tượng → nguyên nhân (đã đọc code) → ảnh hưởng → hướng sửa. Số đo lấy từ project 18 (153 câu, 2026-11-06). Thứ tự đề xuất ở `README.md`.

| # | Việc | Loại | Mức |
|---|---|---|---|
| 1 | Thêm/xóa câu, mọi sửa dub PATCH cả mảng | Dung lượng request | **Xong** (`af0183e8`, `4d0a2354`, `ac94cb8d`) |
| 1b | Xóa câu có giọng: giọng vẫn còn trong voiceover | Lỗi chức năng | **Xong** (`ac94cb8d`) |
| 1c | Field thừa trong response GET dịch | Dung lượng response | **Xong** phần dub + `document`; còn `speaker`/`status` của câu (để riêng) |
| 2 | Chỉnh tốc độ rồi tạo lại giọng không giữ tốc độ | Lỗi chức năng | Một phần: "Tạo giọng đọc / Cập nhật lồng tiếng" đã giữ tốc độ (`ac94cb8d`); còn nút "+"/"−" không đối xứng, nút tạo giọng từng câu chưa điều tra |
| 3 | Output TTS chở cả manifest (có `text`) | Dung lượng response | Trung bình |
| 4 | Request TTS gửi cả danh sách dub | Dung lượng request | Trung bình |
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
  - Ghi nhận: dòng mới hiện chữ "Đã đổi bản dịch — cần tạo lại giọng" (hơi sai nghĩa với câu mới); nút "+"/"−" tốc độ không đối xứng (1.000 → 1.347 → 1.097) — xem #2.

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

## 2. Chỉnh tốc độ rồi tạo lại giọng không giữ tốc độ

**Hiện tượng** (người dùng báo): nhập tốc độ ở ô input của câu → hiện nút tạo lại giọng → bấm xong nút không mất, tốc độ không như đã chỉnh.

**Đã biết**:
- `revoiceSegments` (`Studio.tsx`) bỏ `speedRatio` khi câu nằm trong `needsRevoiceIds` (text đổi) — có chủ đích: tốc độ cũ là của audio cũ.
- "Tạo giọng đọc" cả bài (`generateDub`, `Studio.tsx:1634`) dựng lại dub bằng `createDubSegments` → bỏ `speedRatio` của mọi câu, kể cả câu không đổi text.
- Ở chế độ một giọng, nút "Tạo lại giọng N câu" trên banner cũng gọi `generateDub` (xem #4), nên cũng mất tốc độ.

**Chưa điều tra**: luồng `changeDialogueDubSpeed` → PATCH `dubSegments` → nút tạo lại giọng 1 câu (`generateTargetDubs`) → worker có tôn trọng `speedRatio` gửi lên không. Cần tái hiện trước, rồi mới plan.

---

## 3. Output TTS chở cả manifest (có `text`)

**Hiện tượng**: poll cuối của TTS nặng 96.3 KB. F5 tải danh sách operations cũng mang khối này.

**Nguyên nhân** (`backend/app/api/project_presenters.py:219`, `studio_operation_json`): với TTS đã xong, `output` bị thay bằng **toàn bộ** `tts_manifest` — 153 dòng, mỗi dòng có `text`, `window`, `slot_*`, `lead_in`… (≈56 KB). Hàm này dùng chung cho:
- poll `GET /studio/operations/{id}` — ở đây BE thêm `dubSegments` (đợt 2) → cùng dữ liệu dub đi 2 lần;
- `GET /studio/operations` (danh sách, mỗi F5 và `refreshOperations`).

Hệ quả phụ: `dub.text` vẫn tới FE qua đường này, trái với ý "text dub ở lại server" của đợt 2.

**FE còn đọc `output.segments` ở 3 chỗ** (vì vậy chưa bỏ được ngay):

| Chỗ | Dùng gì | Có trong `dubSegments`? |
|---|---|---|
| `dubSetChangedSinceGen` (`Studio.tsx:593`) | `id` | Có |
| `dubPreviewSegments` (`Studio.tsx:785`) | `id`, `file`, `raw_duration`, `duration` | Có (`rawDuration`) |
| Gợi ý rút gọn tự động (`Studio.tsx:1958` → `rushedManifestLines`, `autoShorten.ts:81`) | `text`, `raw_duration`, `window` / `slot_duration` + `lead_in` | Thiếu `text`, `window` |

**Hướng sửa**: 2 chỗ đầu đổi sang `dubSegments`. Chỗ thứ 3 lấy `text` từ câu dịch (ngay sau TTS, text câu = text vừa đọc) và thêm `window` vào metadata dub. Sau đó `studio_operation_json` bỏ `segments`. Tiết kiệm ≈56 KB mỗi lần TTS xong và mỗi F5.

---

## 4. Request TTS gửi cả danh sách dub

**Hiện tượng**:

| Thao tác | Body POST | Ghi chú |
|---|---|---|
| Banner "Tạo lại giọng 1 câu" (một giọng) | 26.8 KB, 153 dub **có** `text`, `target_segment_ids: []` | Chạy lại cả bài |
| Rút gọn AI 1 câu | 44.9 KB, cả danh sách dub, 1 target | |
| Render | 45.1 KB, 153 dub không `text` | |

Mỗi lần còn có thêm 1 request báo giá mang cùng danh sách. BE lưu lại vào `input_json` của operation (TTS 54.8 KB, render 36.2 KB trong DB).

**Nguyên nhân**:
- Banner một giọng gọi `generateDub` (`Studio.tsx:1634`, chọn ở `:1803` `revoiceTargeted = cast multi && …`): dựng lại toàn bộ dub từ text hiện tại, có chủ đích — worker dùng lại clip đã cache, chỉ đọc và tính tiền câu đổi text, và câu mới thêm cũng được đọc.
- `generateTargetDubs` (`Studio.tsx:1733`): gửi cả danh sách + `target_segment_ids` vì `run_tts` (`studio_operations.py:2493`) dựng `voiceover` từ **mọi** dub.

**Hướng sửa**: FE chỉ gửi dub mục tiêu (+ `target_segment_ids`); BE tự đọc các dub còn lại từ `tts_manifest.json` (FE đã `flushDubSegments()` trước khi gửi, nên manifest là bản mới nhất). Lưu ý nhiều giọng: giọng của câu không chọn hiện do FE gắn (`withLineVoices` → `usedVoice`), BE phải tự làm được việc này. Cùng tinh thần với #1 ("chỉ gửi phần đổi") → nên plan chung.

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
