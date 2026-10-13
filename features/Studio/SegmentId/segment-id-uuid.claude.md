# Segment id → uuid (transcript / translate / dub)

> Trạng thái: **plan đã chốt (§6, §7)**. BE-A xong (`0c867f8d`), FE-A xong (`733ee581`), BE-B xong (`7378e203`). Còn smoke tay.
> Repo code: `tool-reup-video`. Ngày: 2026-10-13.

## 1. Kết luận ngắn

- Id của các dòng (segment) hiện **không được lưu ở nguồn**. Output của Whisper và Translate không có field `id`. Khi đọc, FE và BE tự gán `id = vị trí + 1`. Vì vậy id hiện tại thực chất là **số thứ tự**, chỉ được "đóng băng" khi FE lưu nháp lần đầu.
- Hệ quả là id **bị cấp lại** ở 3 chỗ: chạy lại Whisper/Translate, tách dòng (`maxId + 1`), và các fallback `idx + 1`. Mỗi lần cấp lại, id cũ của dòng đã xóa có thể trùng với một dòng mới. Đây là lý do commit `33a8217` phải thêm `text` vào key tra clip.
- Đề xuất:
  - Cấp **uuid một lần, ở nguồn** (lúc Main ghi `transcript.json`, và FE khi thêm/tách dòng).
  - Translate và dub **kế thừa** id đó, không tự sinh id.
  - Sau đó `_previous_clips` chỉ cần key theo `id`.
- Về bản chất đây chỉ là **đổi chỗ đọc id từ `int` sang `string`** (danh sách chỗ ở §5). Không migrate dữ liệu cũ: id số cũ được đọc thành chuỗi (`1` → `"1"`), project cũ vẫn chạy như trước.
- **DB không cần migration schema**: không có cột nào kiểu int chứa id dòng Studio. Mọi chỗ lưu id đều nằm trong JSON (§4).

## 2. Hiện trạng: id nằm ở đâu, ai đặt

Dữ liệu mẫu: `storage/projects/89/studio/`.

| Lớp | File / nơi lưu | Dạng id hiện tại | Ai đặt id |
|---|---|---|---|
| Transcript (Whisper / visual OCR / import) | `studio/transcript.json`, `studio/op_*/transcript_output.json` | **Không có field id** (`{start,end,text}`) | Không ai. Khi đọc thì FE gán `index+1` (`studioSegmentStore.ts:40,56,88`) |
| Transcript nháp sau khi sửa | `studio/transcript.json` (ghi qua `write_transcript_segments`) | `int` (`StudioTranscriptSegment.id: int ge=0`, `schemas.py:463`) | FE: id cũ, `Date.now()` khi thêm dòng, `maxId+1` khi tách |
| Translate | `studio/translate.json`, `studio/op_*/translate_output.json` | **Không có id** nếu transcript không có. Translator chép id nguồn nếu có (`translator.py:483`) | Kế thừa transcript. Thiếu thì FE gán `idx+1` (`StudioContext.tsx:210`) |
| Translate nháp | `studio/translate.json` | `int` (`StudioTranslateSegment.id`, `schemas.py:487`) | FE |
| Dub | `studio_documents.document_json.dubSegments`, `tts_manifest.json`, `studio_operations.input_json/output_json` | `id: "dub_<n>"` (str), `sourceSegmentId: int` | FE `createDubSegments` (`dub_${segment.id}`), BE automation `f"dub_{int(raw_id)}"` (`studio_automation_runner.py:318-328`) |
| Clip TTS | `studio/op_*/segments/segment_000N.wav` + `tts_manifest.json` | Tên file theo **vị trí**; manifest có `id`, `source_segment_id` | `run_tts` |
| Override phụ đề | `studio/subtitle.json → translatedOverrides` | key = id (str) | FE |
| Dòng đang chọn | `document_json.selected_segment_id` | `int ge=0` (`schemas.py:636`) | FE |

Ví dụ thật (project 89):

```jsonc
// transcript.json — không có id
{"start": 0.0, "end": 1.98, "text": "谁能想到我竟然才花了这个价"}
// tts_manifest.json — id suy ra từ vị trí
{"id": "dub_1", "source_segment_id": 1, "file": "segment_0001.wav", ...}
```

## 3. Những chỗ id bị cấp lại / suy từ vị trí

| # | Chỗ | Hậu quả |
|---|---|---|
| 1 | Main ghi `transcript.json` từ output Whisper mà không có id (`studio_operations.py:1861`, `:2416`) | Mọi id = vị trí cho tới khi FE lưu nháp lần đầu |
| 2 | Chạy lại Whisper/Translate chỉ xóa op whisper/translate cũ (`studio_operations.py:1871`, `:1915`), **không xóa op TTS cũ** | Id 1..N cấp lại trùng `dub_1..N` trong `op_*` TTS cũ. Nếu key chỉ có id thì dòng mới lấy nhầm giọng cũ |
| 3 | Tách dòng: `newId = maxId + 1` (`Studio.tsx:1510`) | Xóa dòng có id lớn nhất rồi tách một dòng khác thì dòng mới nhận lại id của dòng đã xóa |
| 4 | Fallback `idx + 1` khi thiếu id (`studioSegmentStore.ts`, `StudioContext.tsx:210`, `studio_automation_runner.py:319`) | Id phụ thuộc thứ tự |
| 5 | `dialogueRows.ts:47-50`: `sourceSegmentId > 0`, `Number(String(segment.id).replace('dub_', ''))` | Giả định id là số. uuid ra `NaN`, dòng mất giọng. Phải sửa |
| 5b | `StudioTimelineEditor.tsx:561`, `:667`, `timelineAdapters.ts:215`: `Number(action.id)` | uuid ra `NaN`, click chọn phụ đề trên timeline không chọn được. Phải sửa |
| 6 | Tên file clip `segment_000N.wav` theo vị trí | Không phải lỗi nếu mọi lookup đi qua manifest bằng id (đã làm ở `33a8217`). Giữ nguyên |

Chỗ **đã ổn**: xóa dòng không đánh lại số (`Studio.tsx:2724`); thêm dòng dùng `Date.now()`; backend lưu nháp giữ nguyên id (`studio_document.py:339`).

## 4. DB: có lưu id dòng không

Đã query DB local (`clipflow`, cổng 5433).

| Bảng.cột | Nội dung liên quan id | Cần làm |
|---|---|---|
| `studio_documents.document_json` | `dubSegments[].id` (`dub_N`), `dubSegments[].sourceSegmentId` (int), `selected_segment_id` (int) | Đổi kiểu trong schema Pydantic. JSON không cần migration |
| `studio_operations.input_json` | `dubSegments[]`, `target_segment_ids[]` (str) | Không đổi. Chỉ là bản chụp của từng lần chạy |
| `studio_operations.output_json` | manifest TTS `segments[].id / source_segment_id` | Không đổi |
| `credit_quotes.metadata_json` | `target_segment_ids[]`, `reused_segment_count`, `billed_segment_count` | **Liên quan tiền**: chỉ so sánh tập id (string) nên logic không đổi. Phải có test giữ nguyên số tiền |
| `translation_checkpoints.translations / failed_segment_ids` | `{id: text}` | Dữ liệu tạm cho resume. Key là id str |
| `transcript_segments`, `localization_segments` | Cột int `source_segment_id` | Bảng legacy (localization cũ), **0 dòng**, không dùng. Không động vào |

→ **Không có Alembic migration.** Việc đổi kiểu nằm ở Pydantic (BE) và TypeScript (FE).

## 5. Thay đổi cần làm: đọc id từ `int` sang `string`

Không migrate dữ liệu. Id số cũ được đọc thành chuỗi (`1` → `"1"`), nên project cũ giữ nguyên id `"1".."N"` / `dub_1..N`; clip, manifest, render vẫn khớp. Chỉ dòng mới / lần chạy mới mới dùng uuid.

### 5.1 Backend

| Chỗ | Hiện tại | Đổi thành |
|---|---|---|
| `schemas.py:463` `StudioTranscriptSegment.id` | `int ge=0` | `str` |
| `schemas.py:487` `StudioTranslateSegment.id` | `int ge=0` | `str` |
| `schemas.py:384` `StudioDubSegment.source_segment_id` | `int ge=0` | `str` |
| `schemas.py:636` `StudioDocumentBody.selected_segment_id` | `int \| None ge=0` | `str \| None` |
| 4 field id trên | — | `coerce_numbers_to_str=True` đặt **ở từng field** (sẵn trong Pydantic 2.13; ban đầu định đặt ở `model_config`, xem ghi chú BE-A). Đây là chỗ duy nhất có thể "lỗi": `tts_manifest.json` cũ có `"source_segment_id": 1`, backend tự đọc lại qua `read_dub_segments` → `_parse_dub_segments` (`studio_operations.py:731`). Không có dòng này thì Pydantic từ chối số (đã thử: `Input should be a valid string`) |
| `studio_automation_runner.py:319` | `int(raw_id)`, fallback `index + 1` | `str(raw_id)`; giữ fallback cho file không có id |
| Ghi transcript sau Whisper / visual OCR: `compute_services/infra/studio_map.py:126-141` | Ghi nguyên output vào `transcript_output.json` và `transcript.json`, không có id | Gán `id = uuid4().hex` cho từng dòng **trước khi ghi cả hai file**. Lý do ghi cả op output: translate có nhánh đọc thẳng op output (`studio_operations.py:1546`) |
| Ghi transcript khi import JSON: `studio_operations.py:2405-2416` (`import_asset`) | Như trên | Như trên, gán trước khi ghi artifact ở `:2411` |
| `studio_nodes.py:111`, `:469` `_previous_clips` | Key `(id, text)` | Key `id` |

Không sửa nhánh ghi `transcript.json` trong `run_operation` (`studio_operations.py:1861`): Whisper không bao giờ chạy tới đó, vì `_run_node` raise `whisper_requires_compute_worker` (`:1529`).

Translate không cần sửa: translator giữ `id` của transcript qua `dict(seg, text=...)` (`translator.py:546`). Đầu vào translate là `transcript.json` (`:1543-1544`) hoặc op output (`:1546`); sau khi gán uuid ở trên thì cả hai đều có id.

`duration_adapter.py:58` `int(item["id"])` là luồng cũ (`project_orchestrator` → `translate_for_voice`), id ở đó là index nội bộ, không bị ảnh hưởng.

### 5.2 Frontend

| Chỗ | Hiện tại | Đổi thành |
|---|---|---|
| `api/types.ts` `TranscriptSegmentDto.id`, `StudioTranslateSegmentDto.id`, `StudioDubSegment.sourceSegmentId`; `studioSegmentStore.ts` `StudioSegment.id` | `number` | `string` |
| `studioUtils.ts:191-192` `translatedTextAt` và các chỗ `Record<number, string>` (`translatedOverrides`) | key `number` | key `string` |
| `studioSegmentStore.ts:40`, `:56`, `:88`; `StudioContext.tsx:210` | `typeof id === 'number' ? id : index + 1` | `String(id)` nếu có; giữ fallback `String(index + 1)` cho file không có id |
| `dialogueRows.ts:47-50` `dubSourceId` | `sourceSegmentId > 0`, `Number(id.replace('dub_',''))` | Trả `String(sourceSegmentId)`; fallback bỏ tiền tố `dub_` mà không parse số |
| `StudioTimelineEditor.tsx:561`, `:667`; `timelineAdapters.ts:215` | `Number(action.id)` | Dùng nguyên chuỗi |
| `Studio.tsx:1510` tách dòng | `maxId + 1` | `crypto.randomUUID()` |
| `Studio.tsx` khoảng 16 chỗ thêm dòng | `id: Date.now()` | `crypto.randomUUID()` |

Dub id giữ dạng `dub_<id>` (`createDubSegments`), không đổi tiền tố.

### 5.3 Ghi nhận, không phải lỗi

- **LLM:** translator (`translator.py:192-205`) và tính năng rút gọn câu (`duration_adapter.shorten_segments`, `:86`, `:116`) gửi id vào prompt. Với uuid vẫn chạy, chỉ tốn thêm token mỗi dòng (cả context trước/sau). Nếu muốn tiết kiệm: gửi alias ngắn `"1".."n"` cho từng lần gọi rồi map ngược. **Tùy chọn**, chưa tính vào task.
- **Sửa chữ mà không lồng lại:** khi key chỉ còn `id`, dòng đã sửa chữ nhưng không nằm trong danh sách lồng lại sẽ dùng clip cũ (giọng câu cũ). Đã có banner `needsRevoice` báo người dùng; đây là hành vi chủ ý.
- **Project cũ:** vẫn còn nguy cơ trùng id ở §3 (id số), cho tới khi chạy lại Whisper thì chuyển sang uuid.

### 5.4 Quyết định: id dùng chung, không tách mỗi bảng một id (chốt 2026-10-13)

- Transcript cấp uuid. Translate kế thừa đúng id đó. Dub dùng `dub_<id>` kèm `sourceSegmentId`. Đây là kiểu dùng chung khóa chính cho quan hệ 1-1.
- Lý do: translate và dub được **dựng lại** mỗi lần chạy (translator sinh lại toàn bộ dòng; `createDubSegments` dựng lại dub từ bản dịch). Id suy ra từ nguồn thì giữ ổn định qua các lần dựng lại, nên `_previous_clips` tra theo id vẫn khớp.

Phương án đã cân nhắc và **không chọn**: mỗi bảng một id riêng, kèm khóa ngoại (`translate.sourceSegmentId` → transcript, `dub.sourceSegmentId` → translate).

| | Id dùng chung (chọn) | Mỗi bảng một id + khóa ngoại |
|---|---|---|
| Dựng lại tầng con | Id tự ổn định | Mỗi bước dựng lại phải tra id cũ để dùng lại: translator, dịch lại dòng lỗi, `createDubSegments`, automation runner (ít nhất 4 chỗ). Không làm thì id đổi liên tục, mất clip cũ, tốn credit lồng lại |
| Chỗ nối phải sửa | Không | `translatedTextAt`, `translatedOverrides`, `dialogueRows`, `StudioContext`, `autoShorten`, `dialogueIssues`, mobile, `Studio.tsx`; BE `studio_operations.py` (dịch lại dòng lỗi, **tính tiền dịch**, ghép bản nháp), `studio_document.py`, automation runner |
| Project cũ | Đọc id số thành chuỗi | Thêm fallback `sourceSegmentId = id` |
| Khối lượng | S + M + S | Khoảng L (khoảng 15 file, chạm vào tiền) |
| Lợi ích | Giải xong lỗi dùng nhầm clip | Thêm: dòng dịch được tách hoặc thêm vẫn nhớ dòng transcript gốc. Nhưng `original_text` đã được chép vào dòng dịch nên hiển thị không cần mối nối này. Trường hợp một dòng nguồn thành hai dòng dịch, dịch lại thì ghi vào dòng nào, vẫn **không giải được** |

Khi nào xem lại: có tính năng cần truy nguồn của dòng dịch đã tách (ví dụ dịch lại một dòng đã tách). Lúc đó chỉ thêm `sourceSegmentId` cho translate.

## 6. Plan chi tiết (đã chốt 2026-10-13)

Làm trên branch hiện tại, theo thứ tự BE-A → FE-A → BE-B. Mỗi task xong thì chạy phần kiểm tra của task đó rồi mới sang task sau. Không tự commit.

| ID | Mục tiêu | Phụ thuộc | Size |
|---|---|---|---|
| BE-A | Backend nhận và trả id dòng dạng chuỗi; transcript mới có uuid | — | S |
| FE-A | Frontend coi id dòng là chuỗi; dòng thêm/tách mới có uuid | BE-A | M |
| BE-B | `_previous_clips` tra clip cũ chỉ theo `id` | BE-A, FE-A | S |

### BE-A — Id dòng dạng chuỗi ở backend, uuid ở nguồn

**Mục tiêu:** schema Studio nhận id chuỗi (vẫn đọc được id số cũ), và mọi transcript mới ghi ra đều có `id` uuid.

**Làm:**
- `backend/app/models/schemas.py`:
  - `StudioTranscriptSegment.id` (`:463`) và `StudioTranslateSegment.id` (`:487`): `int = Field(ge=0)` → `str = Field(min_length=1, max_length=128)`.
  - `StudioDubSegment.source_segment_id` (`:384`): `int ge=0` → `str`, giữ alias `sourceSegmentId`.
  - `StudioDocumentBody.selected_segment_id` (`:636`): `int | None ge=0` → `str | None`.
  - Thêm `coerce_numbers_to_str=True` vào `Field(...)` của 4 field trên.
- `backend/app/compute_services/infra/studio_map.py:126-141`: trước `write_json(... transcript_output.json ...)`, gán `seg["id"] = uuid4().hex` cho từng dòng trong `output["segments"]`.
- `backend/app/application/studio_operations.py` `import_asset` (`:2405-2416`): gán như trên vào `payload["segments"]` trước khi ghi artifact (`:2411`), chỉ với `node == "whisper"`.
- `backend/app/application/studio_automation_runner.py:319`: `int(raw_id)` → `str(raw_id)`; fallback giữ là `str(index + 1)`. `sourceSegmentId` truyền chuỗi.

**Không làm:** nhánh `run_operation` `:1861` (không chạy tới được với Whisper); `duration_adapter.py:58` (luồng cũ); alias id cho LLM.

**Kết quả (2026-10-13, commit `0c867f8d`), lệch so với plan:**
- `coerce_numbers_to_str` đặt ở từng `Field` thay vì `model_config`. Lý do: đặt ở `model_config` của `StudioDocumentBody` thì mọi field chuỗi khác (operation id, ngôn ngữ…) cũng bị ép số → chuỗi. Đặt ở field thì chỉ field id bị ảnh hưởng.
- **Sửa thêm `studio_document.py:92` `_to_frontend_segment`, plan bỏ sót.** Code cũ `source if isinstance(source, int) else 0` biến mọi `sourceSegmentId` dạng chuỗi thành `0`, làm dub mất liên kết với dòng dịch. Đổi thành `str(source)`. Hàm này đọc `tts_manifest.json` trả lên FE (`read_dub_segments`).
- Test: sửa 6 assert id số / output Whisper không có id (`test_studio_api.py`, `test_studio_whisper_compute_dispatch.py`); thêm assert uuid cho import (`test_studio_asset_import.py`) và `("dub_1", "1")` cho automation (`test_studio_automation.py`). 33 file test liên quan pass. `test_s3_asset_id_render_dispatch::test_generate_subtitle_persists_s3_asset_and_survives_local_delete` fail do file `.ass` ghi `\r\n` trên Windows, không liên quan.
- Ghi chú cho FE-A: sau BE-A, `sourceSegmentId` backend trả lên luôn là chuỗi (kể cả project cũ: `"1"`; dòng thiếu nguồn: `"0"`).

**Tiêu chí đạt:**
- [x] `StudioTranscriptSegment(id=5, ...)` cho ra `id == "5"`; `StudioDubSegment(sourceSegmentId=1, ...)` cho ra `"1"`.
- [x] Hoàn tất một Whisper qua mapper: mọi dòng trong `studio/transcript.json` và `studio/op_*/transcript_output.json` có `id` là chuỗi 32 ký tự hex, không trùng nhau.
- [x] Import transcript JSON: kết quả như trên.
- [x] Automation runner dựng dub từ translate có `id: "dub_<id>"`, `sourceSegmentId` là chuỗi.
- [x] Quote TTS và quote dịch có `target_segment_ids` và số dòng tính tiền không đổi so với trước (cùng input).

**Kiểm tra:**
```bash
cd backend
python -m pytest -q tests/test_studio_operation_schemas.py tests/test_studio_operations.py tests/test_studio_api.py \
  tests/test_studio_operations_api.py tests/test_studio_asset_import.py tests/test_studio_whisper_compute_dispatch.py \
  tests/test_compute_event_consumer.py tests/test_studio_automation.py tests/test_s3_studio_translate.py \
  tests/test_studio_translate_guard.py tests/test_billing_quote_api.py
python -m pytest -q -n auto   # so với baseline ~50F+68E; test nào mới hỏng thì chạy lại riêng
```
Test đang assert id là số (ví dụ `== 1`) sẽ đổi sang chuỗi. Chỉ sửa đúng các assert đó, không sửa test khác.

### FE-A — Id dòng dạng chuỗi ở frontend

**Mục tiêu:** FE coi mọi id dòng là chuỗi; không còn chỗ nào parse id thành số; dòng mới dùng `crypto.randomUUID()`.

**Làm:**
- Type:
  - `frontend/src/api/types.ts`: `TranscriptSegmentDto.id`, `StudioTranslateSegmentDto.id`, `StudioDubSegment.sourceSegmentId` → `string`.
  - `studioSegmentStore.ts`: `StudioSegment.id` → `string`.
  - `studioUtils.ts:191-192` `translatedTextAt` và các `Record<number, string>` của `translatedOverrides` → key `string`.
- Đọc id:
  - `studioSegmentStore.ts:40`, `:56`, `:88`: `String(id)` nếu có, fallback `String(index + 1)`.
  - `StudioContext.tsx:210`: `String(...)` cho cả chuỗi fallback.
  - `dialogueRows.ts:47-50` `dubSourceId`: trả `String(segment.sourceSegmentId)` nếu có; fallback bỏ tiền tố `dub_`, không parse số. Map `dubBySourceId` key chuỗi.
  - `StudioTimelineEditor.tsx:561`, `:667` và `timelineAdapters.ts:215`: bỏ `Number(action.id)`, dùng nguyên chuỗi; `studioId` kiểm tra `typeof === "string"`.
- Sinh id:
  - `Studio.tsx:1510-1515` tách dòng: bỏ `maxId + 1`, dùng `crypto.randomUUID()`.
  - Các `id: Date.now()` khi thêm dòng trong `Studio.tsx` (`:2651-2880`, `:3426-3673`, khoảng 16 chỗ) → `crypto.randomUUID()`.
- Còn lại là chỗ nào `tsc` báo lỗi type do đổi `number → string` (props `onSelectSegment`, `activeSegmentId`, `selectedSubId`, …) thì đổi type theo, không đổi logic.

**Không làm:** id blur/logo/gif; id dub khi tách dub (`Studio.tsx:1479`, đã là chuỗi); giao diện.

**Kết quả (2026-10-13, commit `733ee581`), lệch so với plan:**
- **Sửa thêm `parseTranslatedOverrides` (`StudioContext.tsx`), plan bỏ sót.** Hàm này chỉ giữ key là số nguyên (`Number.isInteger`). Không sửa thì mọi override phụ đề của dòng có id uuid bị bỏ mất khi load lại, không báo gì.
- `sourceSegmentId` được ép `String()` **một lần ở `syncStudioDocumentData`** (chỗ dub từ backend vào state), không ép ở từng nơi dùng. Lý do: khi không có `tts_manifest.json`, backend trả nguyên `document_json.dubSegments` cũ, vẫn là số.
- **Giữ `TranscriptSegmentDto.id: number`**: đây là khóa chính của bảng legacy `transcript_segments`, còn dùng ở màn khác. Chỉ ép `String()` lúc map sang Studio (`mapTranscriptSegments`).
- `onAddSegment` giữ `-1` làm giá trị "thêm vào đầu danh sách": type `afterId?: string | -1`, logic không đổi.
- `dubSourceId`: coi rỗng hoặc `"0"` là thiếu nguồn (backend trả `"0"` cho dòng thiếu nguồn), fallback bỏ tiền tố `dub_`.
- Test: chỉ đổi fixture và assert id số sang chuỗi. Fixture giả lập dữ liệu backend cũ vẫn giữ id số để test đường đọc dữ liệu cũ.
- Kiểm tra: `npm run build` pass; vitest `features/studio` + `pages` + `components` 1567/1567 pass. Vitest toàn bộ còn 3 fail ở `seoCrawlFiles.test.ts`, `AffiliateMyReferrals.test.tsx` (ngoài Studio, không đụng tới, chưa xác minh có fail sẵn hay không).
- Lưu ý: `crypto.randomUUID()` chỉ chạy trong secure context (https hoặc `localhost`). Mở bản dev qua IP LAN bằng http thì thêm/tách dòng sẽ lỗi.

**Tiêu chí đạt:**
- [x] `npm run build` không lỗi type.
- [x] Không còn `Number(` / `typeof … === 'number'` áp lên id dòng trong `features/studio` và `pages/Studio.tsx`.
- [ ] Project cũ (89): mở Studio, các dòng dịch đều có giọng (không dòng nào mất dub); chọn phụ đề trên timeline chọn đúng dòng.
- [ ] Project mới: thêm dòng và tách dòng tạo id uuid; lưu nháp không lỗi 422.

**Kiểm tra:**
```bash
cd frontend
npm run build
npx vitest run src/features/studio
```

### BE-B — `_previous_clips` chỉ key theo id

**Mục tiêu:** lồng lại một dòng thì các dòng khác lấy clip cũ theo `id`, không cần `text`.

**Làm:**
- `backend/app/services/studio_nodes.py`:
  - `_previous_clips` (`:90-114`): kiểu trả về `dict[str, Path]`, key `str(item.get("id"))`; sửa docstring bỏ câu về text.
  - `run_tts` (`:469`): `previous_clips.get(seg_id)`.
- `backend/tests/test_studio_operations.py`: test của `33a8217` đang đổi `text` dòng `d3` để chứng minh text chặn dùng lại. Giữ test, sửa kỳ vọng cho đúng hành vi mới nếu cần. Thêm 1 test: dòng có id mới (uuid) không lấy clip của dòng đã xóa.

**Tiêu chí đạt:**
- [x] `test_tts_revoicing_one_line_after_a_delete_keeps_the_others_voices` và `test_tts_voicing_only_an_inserted_line_keeps_the_others_voices` pass.
- [x] Test mới: xóa dòng X, thêm dòng Y với id mới, lồng lại Y → không dòng nào mang clip của X.

**Kết quả (2026-10-13, commit `7378e203`):**
- `_previous_clips` trả `dict[str, Path]` key theo id; `run_tts` tra `previous_clips.get(seg_id)`. Docstring đổi lý do: id là uuid, không cấp lại nên id đủ.
- 2 test của `33a8217` giữ nguyên, vẫn pass (test xóa dòng lồng lại đúng dòng `d3` đã sửa chữ nên không phụ thuộc text).
- Thêm `test_tts_reuses_clips_by_id_alone`: xóa dòng `b`, thêm dòng mới id uuid, sửa chữ dòng `c` mà không lồng lại, chỉ lồng dòng mới → dòng mới có clip mới, `c` giữ clip cũ, không dòng nào mang clip của `b`. Với key `(id, text)` cũ, test này fail vì `c` thiếu audio.
- Kiểm tra: `tests/test_studio_operations.py -k tts` 38 pass; toàn bộ test có dùng `run_tts` 151 pass.

**Kiểm tra:**
```bash
cd backend
python -m pytest -q tests/test_studio_operations.py -k "tts"
```

### Smoke cuối (sau cả 3 task)

Cần **Main (API)** chạy code mới: nếu Main chạy `uvicorn --reload` thì đã tự nạp, nếu không thì restart Main. Không cần restart compute worker: cả 3 commit đều chạy trong Main (consumer sự kiện compute gọi `studio_map.py` khởi động trong `main.py`; `run_tts` chạy trong `_run_node`). Cần dịch thật (tốn ASR + LLM + TTS).

1. **Project cũ (89):** mở Studio → lồng lại 1 dòng → render. Không lỗi; giọng các dòng khác giữ nguyên.
2. **Project mới:** Whisper → dịch → lồng tiếng → xóa 1 dòng giữa → tách 1 dòng → lồng lại 1 dòng → render.
   - Giọng các dòng còn lại giữ nguyên.
   - Quote TTS tính đúng số dòng.
   - Click phụ đề trên timeline chọn đúng dòng.
   - `transcript.json`, `translate.json`, `tts_manifest.json` có id uuid, translate và transcript cùng id.

## 7. Ngoài phạm vi (đã chốt 2026-10-13)

- Tên file clip `segment_000N.wav` (theo vị trí), giữ nguyên.
- Số thứ tự SRT gửi Vibi (`line = index+1`), là số trong từng lần chạy, không phải id.
- Bảng legacy `transcript_segments` / `localization_segments` và các module localization cũ.
- Id của blur/logo/gif region (đã là string).
- Dọn op TTS cũ khi chạy lại Whisper. Đây là việc riêng; khi id là uuid thì không còn gây trùng.
