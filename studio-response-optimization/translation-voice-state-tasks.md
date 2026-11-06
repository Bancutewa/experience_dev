# Tasks — Gộp câu dịch và giọng đọc trong response Studio

Plan: `translation-voice-state-plan.md`. Thứ tự: BE trước, FE sau (contract đổi). Mỗi task một PR/commit được.

## Quy tắc khi code

Mỗi task chạy với skill `/karpathy-guidelines` và `/ponytail`:

- Chỉ sửa đúng phần task yêu cầu; không refactor, không "cải thiện" code bên cạnh.
- Cách đơn giản nhất chạy được; không thêm abstraction, config, xử lý lỗi cho trường hợp không xảy ra.
- Code tường minh, dễ review:
  - tên biến/hàm đầy đủ nghĩa (`needs_revoice_ids`, `translate_segment_by_id`), không viết tắt khó hiểu (`ts`, `dm`, `nrv`);
  - không nhồi logic vào một dòng; tách bước rõ ràng khi điều kiện phức tạp;
  - comment chỉ để giải thích *vì sao*, không lặp lại code làm gì.
- Theo style code hiện có của file đang sửa.
- Xong task: test của task pass, checklist tick đủ, diff chỉ gồm thay đổi liên quan.

Lệnh test:
- BE (máy local: DB test ở Postgres Docker cổng 5433, file tạm của pytest lưu ở `C:\project\test`):
  ```bash
  cd backend
  export POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test"
  .venv/Scripts/python.exe -m pytest -q tests/<file>.py -p no:cacheprovider --basetemp=C:/project/test/pytest
  ```
  Full: thay `tests/<file>.py` bằng `-n auto`.
- FE (máy local chạy Node 26: phải tắt `localStorage` của Node, nếu không mọi test báo `localStorage` undefined):
  ```bash
  cd frontend
  NODE_OPTIONS=--no-experimental-webstorage npx vitest run <file>
  npm run build
  ```

---

## BE-1. Hàm tính `needsRevoiceIds`

Files: `backend/app/application/studio_document.py`

- [x] Thêm `needs_revoice_ids(db, project_id) -> list[str]`:
  - text câu = `translatedOverrides[id] ?? translate.text`;
  - ghép dub theo `source_segment_id` (fallback `dub_<id>`), lấy dub đầu tiên;
  - trả ID câu có dub `status == "ready"`, có `file`, và `trim(text) != trim(dub.text)`.
- [x] Không có manifest / không có translate → `[]`.

Test (`tests/test_studio_needs_revoice.py`, mới):
- [x] text giống → `[]`; khác → `[id]`; khác chỉ khoảng trắng đầu/cuối → `[]`.
- [x] dub `draft` / không `file` → không có trong danh sách.
- [x] override khác dub.text → có; override bằng dub.text → không.
- [x] fallback ID `dub_<id>` khi thiếu `source_segment_id`.

## BE-2. GET trả mảng gộp

Files: `backend/app/api/projects_studio.py` (`_studio_document_response`)

- [x] Khi response có `translateSegments`: mỗi câu thêm `dub` (metadata từ `_to_frontend_segment`, bỏ `text`, `sourceSegmentId`) hoặc `null`; `text` đã gộp override.
- [x] Bỏ `dubSegments` khỏi response; thêm `needsRevoiceIds` (BE-1).
- [x] Dub không khớp câu nào → bỏ; nhiều dub một câu → lấy dub đầu.
- [x] Giữ nguyên các field khác (`dubVoice`, `dubLanguage`, `dubProvider`, `dubVoiceover`, …).

Test (`tests/test_studio_api.py`):
- [x] `?tab=translate`: không có key `dubSegments`; mỗi câu có `dub` không chứa `text`.
- [x] Câu chưa có dub → `dub: null`.
- [x] `dub.start/end` lấy từ manifest, không bị ghi bằng start/end câu.
- [x] `needsRevoiceIds` đúng với dữ liệu fixture.
- [x] Sửa các test hiện có đang assert `dubSegments` (`test_studio_tab_filters_only_segment_arrays`, `test_studio_selected_empty_arrays_are_present`).

## BE-3. PATCH `segmentUpdates`

Files: `backend/app/models/schemas.py` (`StudioDraftPatch`), `backend/app/application/studio_document.py` (`save_draft`), `backend/app/api/projects_studio.py` (`patch_studio_document`)

- [x] Schema: `document` optional; thêm `segment_updates: list[StudioTranslateSegment] | None` (alias `segmentUpdates`). Phải gửi đúng một trong hai (thiếu cả hai hoặc gửi cả hai → 422).
- [x] `save_draft`: kiểm revision như cũ; có `segmentUpdates` → cập nhật câu theo ID trong `translate.json` (giữ câu khác, giữ `source_operation_id`/`target_language`), ghi qua `write_translate_segments`.
- [x] ID không tồn tại → 400, không ghi gì.
- [x] Request chỉ có `segmentUpdates` → không gán lại `document_json`; vẫn `revision += 1`.
- [x] Response: `{"status": "ok", "revision": <mới>, "needsRevoiceIds": [...]}`. PATCH kiểu cũ giữ nguyên `{status, revision}`: sau FE-3 nó chỉ còn dùng cho thêm/xóa/tách câu, các thao tác không làm câu có audio đổi text.

Test (`tests/test_studio_api.py`):
- [x] Sửa 1 câu: chỉ câu đó đổi trong `translate.json`, câu khác giữ nguyên.
- [x] `tracks`/`inspector`/`dubCast` trong `document_json` giữ nguyên sau PATCH `segmentUpdates`.
- [x] `tts_manifest.json` không đổi.
- [x] Sai `base_revision` → 409, không ghi.
- [x] ID lạ → 400, không ghi.
- [x] `abc → abd → abc`: `needsRevoiceIds` lần lượt `[id]` rồi `[]`.
- [x] Revision tăng 1.

## BE-4. PATCH `dubSegments` giữ text cũ

Files: `backend/app/models/schemas.py` (`StudioDubSegment.text` optional), `studio_document.py` (`write_dub_segments`)

- [x] `text` optional.
- [x] Dub đã có trong manifest → luôn giữ `text` cũ (bỏ qua text gửi lên).
- [x] Dub mới: dùng text gửi lên; thiếu text → 400.

Test (`tests/test_studio_api.py` hoặc file dub hiện có):
- [x] PATCH dub đổi tốc độ, không gửi text → manifest giữ text cũ, `speed_ratio` đổi.
- [x] PATCH dub gửi text khác → manifest vẫn text cũ.
- [x] Dub mới có text → ghi; dub mới thiếu text → 400.

## BE-5. Request TTS lấy text câu không chọn từ manifest

Files: `backend/app/application/studio_operations.py` (`_dub_segments` / `_parse_dub_segments`, nhánh `node == "tts"`)

- [x] Dub gửi lên không có `text` → lấy text đang lưu trong manifest; có `text` → dùng text gửi lên. Không có text cả hai nơi (dub mới) → 400. Một chỗ duy nhất: `_dub_segments` (create, validate, báo giá đều đi qua).
- [x] Không có `target_segment_ids` (tạo toàn bộ): giữ như cũ.
- [x] Kiểm `voice_hash` gate và quote vẫn chạy đúng với text đã điền.

Test (`tests/test_studio_tts_dub_text.py`, mới):
- [x] Câu khác gửi không có text → mang text manifest.
- [x] Dub không có text và manifest cũng không có → bị từ chối.
- [x] Test quote/billing TTS hiện có vẫn pass.

## BE-6. Operation TTS `done` trả `needsRevoiceIds`

Files: `backend/app/api/projects_studio.py` (`get_studio_operation`) hoặc `studio_operation_json`

- [x] `node == "tts"` và `status == "done"` → `output.needsRevoiceIds` (BE-1). Đặt trong `output` vì `StudioOperationResponse` dùng chung 10 chỗ; chỉ endpoint GET một operation (FE poll) có field này.
- [x] Node khác / chưa xong → không thêm.

Test (`tests/test_studio_operations_api.py`):
- [x] TTS done → có `needsRevoiceIds` khớp manifest mới.
- [x] TTS running / translate done → không có key.

---

## FE-1. Đọc response gộp vào state

Files: `frontend/src/api/types.ts`, `frontend/src/features/studio/StudioContext.tsx` (`syncStudioDocumentData`)

- [x] Type: `StudioTranslateSegmentDto.dub?: StudioDubMeta | null`; `needsRevoiceIds?: string[]`; `StudioDubSegment.text` optional.
- [x] Dựng `dubSegments` state từ `translateSegments[].dub` (gắn `sourceSegmentId = segment.id`), sắp theo `start`.
- [x] Lưu `needsRevoiceIds` vào context.
- [x] `validateDubSegments` không bắt buộc `text`.

Test (`StudioContext.*.test.tsx` mới hoặc mở rộng):
- [x] Response gộp → `dubSegments` state đúng số lượng, id, start/end của dub.
- [x] `needsRevoiceIds` có trong context.

## FE-2. Dùng `needsRevoiceIds` thay so sánh text

Files: `frontend/src/features/studio/dialogueRows.ts`, `frontend/src/pages/Studio.tsx` (`revoiceSegments`, `generateTargetDubs`)

- [x] `needsRevoice = status === 'ready' && (needsRevoiceIds.has(id) || languageChanged || voiceChanged)`. Giữ nguyên status, `voiceChanged`, `languageChanged`, `fitsSlot`.
- [x] `revoiceSegments`: bỏ `speedRatio`/`rawDuration` khi câu thuộc `needsRevoiceIds` (thay `nextText.trim() === d.text.trim()`).
- [x] Request TTS tạo lại: chỉ gửi `text` cho câu được chọn.

Test (`dialogueRows.test.ts`, test Studio liên quan):
- [x] ID trong `needsRevoiceIds` → `needsRevoice: true`; không có → `false` (kể cả dub không có text).
- [x] `languageChanged` / `voiceChanged` vẫn bật cảnh báo như cũ.
- [x] Câu thuộc `needsRevoiceIds` gửi TTS không có `speedRatio`; câu không thuộc giữ `speedRatio`.

## FE-3. PATCH chỉ câu đã sửa

Files: `frontend/src/api/` (client patch), `StudioContext.tsx` (`updateTranslatedSegment`, persist), `Studio.tsx` (`onUpdateText`, `onUpdateRowTiming`, `commitShortenedLines`)

- [x] Gom ID câu đã đổi (text hoặc start/end); autosave gửi `segmentUpdates` chỉ gồm các câu đó.
- [x] Thành công: cập nhật `revision`, thay `needsRevoiceIds`; không GET.
- [x] Thất bại: báo lỗi, giữ câu trong danh sách chờ lưu. 409: giữ cơ chế hiện có (GET rồi gửi lại).
- [x] Rút ngắn: giữ thứ tự tạo operation trước; lưu bằng một PATCH `segmentUpdates` gồm các câu rút ngắn.
- [x] Thêm/xóa/tách câu: giữ PATCH toàn mảng như cũ.

Test (`StudioContext.translatePersist.test.tsx`, `StudioContext.translateFlush.test.tsx`, `Studio.autoShorten.test.tsx`):
- [x] Sửa 1 câu → body chỉ có `segmentUpdates` 1 phần tử, không có `translateSegments`.
- [x] Sửa 2 câu trong cùng debounce → 1 request 2 phần tử.
- [x] Sau PATCH thành công không gọi `getStudioDocument`.
- [x] Rút ngắn 3 câu → 1 PATCH 3 phần tử, sau khi operation được tạo; operation bị từ chối → không PATCH.

## FE-4. TTS xong cập nhật từ output, không GET

Files: `StudioContext.tsx` (`pollOperation`), `Studio.tsx` (đồng bộ kết quả TTS)

- [x] `pollOperation`: node `tts` done → không gọi `reloadStudioDocument`; node khác giữ nguyên.
- [x] Cập nhật metadata dub từ `operation.output.segments` (đoạn đồng bộ hiện có), bỏ việc copy `text` vào dub.
- [x] Thay `needsRevoiceIds` từ `operation.output.needsRevoiceIds`.
- [x] Đồng bộ sau TTS chỉ cập nhật state, không PATCH `dubSegments` (BE đã ghi `studio/tts_manifest.json` lúc TTS xong). Câu có trong kết quả run mà dub list chưa có thì thêm vào.

Test:
- [x] TTS done → không gọi `getStudioDocument`; dub có `file`/`rawDuration` mới; `needsRevoiceIds` cập nhật.
- [x] Đồng bộ sau TTS: không chép text, không PATCH (`alreadySaved`), thêm dub còn thiếu.
- [x] Translate/whisper done → vẫn GET.

## FE-5. Không GET khi đổi tab

Files: `StudioContext.tsx` (effect theo `selectedTool`)

- [x] Đã tải dữ liệu của tab (phân biệt `undefined` = chưa tải với `[]`) → không GET.
- [x] Chưa tải → GET như cũ. Đổi project → reset cờ đã tải.
- [x] Operation xong (trừ TTS), automation nhận bước đã xong, import asset, `refreshOperations` → xóa cờ đã tải, để lần đổi tab sau lấy bản mới.

Test (`StudioContext.autoOpenTool.test.tsx` hoặc file mới):
- [x] translate → subtitles → translate: chỉ 1 lần GET translate.
- [x] Đổi project: GET lại.
- [x] Whisper xong rồi đổi tab → GET lại (không hiện transcript cũ).

## Dọn code: FE hiển thị đúng thứ BE trả

- [x] BE: TTS xong, `GET /studio/operations/{id}` trả thêm `output.dubSegments` (dạng như GET, không text).
- [x] FE `pollOperation`: gán thẳng `output.dubSegments` vào state, không PATCH. Bỏ option `alreadySaved`.
- [x] Xóa đoạn hydrate manifest sau TTS trong `Studio.tsx` (~130 dòng) và test của nó.
- [x] Xóa `dubSourceId` trong `dialogueRows.ts` (BE đã gắn dub với câu qua `sourceSegmentId`).
- Giữ `splitTranslateLines`: PATCH dub, request TTS, báo giá đều cần danh sách dub riêng.

Test: `test_studio_operations_api.py` (`dubSegments` trong output TTS xong), `StudioContext.ttsDone.test.tsx` (dub từ output, không GET, không PATCH).

---

## Làm sau (chưa làm, quay lại khi xong các task trên)

- [ ] Thêm/xóa/tách câu chỉ gửi câu thay đổi, không PATCH cả mảng `translateSegments`/`dubSegments`.
- [ ] Xóa `translatedOverrides` → plan và task riêng: `translated-overrides-removal-plan.md`, `translated-overrides-removal-tasks.md`.
- [ ] Chỉnh tốc độ 1 câu rồi tạo lại giọng: người dùng báo chưa chỉnh được (kiểm tra lại từ UI `changeDialogueDubSpeed` → PATCH `dubSegments` → `generateTargetDubs`). Thêm: "Tạo giọng đọc" cả bài (`generateDub` dựng lại dub bằng `createDubSegments`) đang bỏ `speedRatio` đã chỉnh, kể cả câu không đổi text.

## Kiểm tra tay (sau khi xong hết)

- [ ] F5 tab Dịch & Lồng tiếng: phụ đề, audio, timeline hiển thị đúng; Network chỉ 1 GET studio. - done
- [ ] Sửa 1 câu: Network chỉ 1 PATCH chứa câu đó, không GET; câu hiện cảnh báo tạo lại giọng. - done
- [ ] Sửa về text cũ: cảnh báo mất. F5: kết quả giữ nguyên. - done
- [ ] Tạo lại 1 câu: câu khác không bị tạo lại (không tốn credit); cảnh báo mất; không GET studio; audio mới phát được. - done
- [ ] Chỉnh tốc độ 1 câu rồi tạo lại (không sửa text): giữ tốc độ đã chỉnh. - chưa được. tôi test thủ chỉnh ở ô input nhập tốc độ của câu lồng tiếng thì khi tăng tốc độ lên thì mới có nút tạo lại giọng. nhưng bấm xong nó không mất đi mà vẫn giữ nguôn
- [ ] Rút ngắn nhiều câu: 1 PATCH; không đủ credit → không lưu text. -chưa test, lát chạy test thử
- [ ] Nhiều giọng: đổi giọng nhân vật → vẫn báo cần tạo lại.-chưa test, lát bật /chrome len test thử. tôi mong muốn là không ảnh hưởng luồng gì đến phần lồng tiếng đa giọng này. vì nó outscope hiện tại
- [ ] Kéo clip giọng trên timeline: lưu được, text dub trong manifest không đổi.-done
- [ ] Đổi tab qua lại: không GET thêm. Đổi project: không lẫn dữ liệu.-done
- [ ] Render/export vẫn chạy. -- không chạy được
- [ ] `./scripts/test-all.sh` pass.
