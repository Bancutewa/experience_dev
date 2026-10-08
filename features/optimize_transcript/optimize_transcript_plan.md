claude --resume dbd32a8b-fa0d-480b-8795-36aa3dcc4bb7
# Optimize transcript — Plan

> Ngày lập: 2026-10-08 · Cập nhật: 2026-10-08 (đổi sang "FE chờ") · Repo: `tool-reup-video` · Research: `optimize_transcript_research.md`

## Mục tiêu

1. Whisper bóc đúng chữ: bỏ các tham số chống lặp đang làm sai chữ (他 → 她, 占便宜 → 占偏意...).
2. Whisper nghe giọng sạch: chạy `separate` (Demucs) trước, rồi đưa file vocal vào Whisper.
3. Dùng lại kết quả `separate` cho bước lồng tiếng. Đã tách rồi thì không chạy lại.

## Luồng đích

| # | Tình huống | Hành vi |
|---|---|---|
| 1 | Bấm bóc lời bằng Whisper lần đầu, chưa có `separate` | Báo giá = Whisper + Separate. FE tạo `separate` → chờ `done` → tạo Whisper với `input_operation_id` = `separate` → Whisper bóc trên vocal. Lồng tiếng dùng lại `separate`, không chạy lại |
| 2 | Bấm Whisper khi đã có `separate` `done` | Báo giá chỉ có Whisper. FE tạo Whisper ngay với `input_operation_id` = `separate` đó |
| 2b | `separate` đang `queued`/`running` (do Dub bắn, ví dụ bóc lời lại trong lúc đang lồng tiếng) | FE khoá nút bóc lời Whisper cho tới khi `separate` xong. OCR không bị khoá |
| 3 | Bóc lời bằng OCR | Không đụng. Lồng tiếng chạy `separate` như hiện tại |
| 4 | `separate` lỗi | FE tạo Whisper **không** có `input_operation_id` → Whisper chạy trên audio gốc. Charge `separate` được release như hiện tại |
| 5 | Đóng tab khi `separate` đang chạy | `separate` vẫn chạy xong và bị trừ tiền. Whisper chưa được tạo nên không bị trừ. Mở lại bấm bóc lời → rơi vào luồng 2 |

## Quyết định đã chốt

- **Hai node riêng, giống Dub (`tts` + `separate`):** mỗi operation có quote và charge của riêng nó. Không thêm field mới vào request.
- **FE chờ:** FE tạo `separate`, theo dõi tới khi xong rồi mới tạo Whisper. BE không có cơ chế "node chờ input đang chạy". `_dependency` vẫn chỉ nhận input `done` như mọi node khác.
- **Billing:** chưa có `separate` thì FE hiển thị tổng quote Whisper + Separate (như `StudioDubConfig`). Đã có thì chỉ báo giá Whisper.
- **Whisper không có `input_operation_id`** thì chạy trên audio gốc như hiện tại (cách A). Tab cũ, test cũ và luồng `separate` lỗi đều đi đường này.
- **Fallback:** `separate` lỗi thì Whisper chạy trên audio gốc.
- **`separate` đang chạy:** chỉ chặn ở FE (khoá nút Whisper). BE không thêm check riêng.
- **Thời gian:** lần bóc đầu lâu hơn đúng bằng thời gian chạy Demucs. Chấp nhận.

## Thiết kế tóm tắt

- **BE (manual):** Whisper (không OCR) nhận `input_operation_id` tuỳ chọn. Nếu có, nó phải là một `separate` `done` của project, có đủ stem (`_dependency` + `_render_stem_refs`). Dispatch Whisper với asset `audio_vocals` thay cho source.
- **FE:** nút bóc lời điều phối 2 bước: `startBillableStudioOperation('separate')` → chờ `done` → `startBillableStudioOperation('whisper', { input_operation_id })`.
- **Automation:** bước `transcript` gồm 2 việc con `separate` → `whisper`, giống bước `dub` có `tts` + `separate`. Runner nối 2 việc bằng callback khi operation xong (cơ chế có sẵn).

## Thứ tự làm

`T1` (xong) → `T2` → `T3` → `T4` → `T5` → `T6` → `T7`

Backend trước, UI sau (contract đổi ở T2).

---

## T1 — Sửa tham số Whisper

Độc lập với phần còn lại, merge riêng được.

**File:** `backend/app/core/whisper_presets.py`, `backend/tests/test_transcriber_word_timestamps.py`, `backend/tests/whisper_tuning/run.py`

- [x] Bỏ `no_repeat_ngram_size` và `repetition_penalty` khỏi `WHISPER_TRANSCRIBE_DEFAULTS`
- [x] Đổi `temperature` thành `[0.0, 0.2, 0.4, 0.6, 0.8, 1.0]`
- [x] Thêm comment ngắn giải thích lý do bỏ (lặp từ trong hội thoại là bình thường) và vai trò của temperature fallback
- [x] Cập nhật expected kwargs trong `test_transcriber_word_timestamps.py`
- [x] Cập nhật preset trong `tests/whisper_tuning/run.py` cho khớp (thêm `KWARGS_5` = production và chọn làm mặc định, giữ nguyên `KWARGS_1..4`)
- [x] `python -m pytest -q tests/test_transcriber_word_timestamps.py` pass
- [ ] Chạy full suite có DB (`python -m pytest -q -n auto`)
- [ ] Kiểm tra lại trên Project 27 và video pha lê: 0 chữ hỏng, 他/她 đúng
- [ ] Kiểm tra clip chỉ có nhạc: không lặp vô hạn

> Chạy test có DB trên máy local: Postgres trong Docker ở cổng **5433**, đặt `POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test`.

## T2 — BE: Whisper nhận `separate` làm input

**File:** `backend/app/models/schemas.py`, `backend/app/application/studio_operations.py`, `backend/tests/test_studio_operation_schemas.py`, `backend/tests/test_studio_transcript_separate.py`

- [x] Gỡ `separate_quote_id` (field, validator, test) của bản trước
- [x] Schema: Whisper được nhận `input_operation_id`. OCR (`provider = visual_ocr`) và `separate` vẫn bị từ chối
- [x] `_validate_create`: nếu Whisper có `input_operation_id` thì kiểm tra qua `_dependency(..., {"separate"})` và `_render_stem_refs`. Input sai, chưa `done` hoặc thiếu stem → `studio_operation_invalid` trước khi tính phí
- [x] `_dispatch_whisper`: có input thì dùng asset `audio_vocals` của `separate`, không có thì dùng source như cũ (hàm `_whisper_input_asset_id`)
- [x] Test schema: Whisper nhận `input_operation_id`. OCR + `input_operation_id` → 422
- [x] Test: Whisper với `separate` `done` → job Whisper có `input_asset_id` = vocals
- [x] Test: Whisper không có input → job Whisper dùng source (giữ hành vi cũ)
- [x] Test: input là `separate` chưa `done`, node khác `separate`, project khác hoặc thiếu stem → bị từ chối, không có row và không có charge
- [x] Test liên quan pass: `test_studio_transcript_separate`, `test_studio_operation_schemas`, `test_studio_whisper_compute_dispatch`, `test_studio_ocr_compute_dispatch` (86 passed)
- [x] Chạy full suite có DB. `-n auto` trên máy local bị lỗi kết nối DB do quá nhiều worker; chạy riêng thì pass. Nhóm studio/billing/compute/automation/whisper/separate/ocr/render (`-n 4`): 1403 passed, 2 fail không liên quan (CRLF trên Windows ở test subtitle, 1 test OCR cache flaky khi chạy song song)

## T3 — BE: Automation

1. Bước bóc lời: chạy separate trước, rồi Whisper đọc file vocal. Nếu separate lỗi thì Whisper đọc audio gốc, automation vẫn chạy tiếp. Bóc lời bằng OCR thì không chạy separate.
2. Bước lồng tiếng: dùng lại separate đã chạy ở bước bóc lời, không chạy lại. Trước đây nếu không sửa thì bước này sẽ treo mãi.
3. State: separate chạy ở bước bóc lời được tính là việc của bước bóc lời, không làm state nhảy sang bước lồng tiếng.
4. Billing: charge của separate ở bước bóc lời mang nhãn riêng automation_step: "separate".

**File:** `backend/app/application/studio_automation.py`, `studio_automation_runner.py`, `studio_operations.py`

- [x] Cho `separate` được authorize ở bước `transcript` (khi provider là Whisper), ngoài bước `dub` như hiện tại (hàm `automation_step_for(project, node)`: `separate` thuộc `transcript` khi `current_step == "transcript"`, còn lại thuộc `dub`)
- [x] Ghi automation state cho `separate` theo đúng bước đang chạy: ở `transcript` thì là việc con của transcript, không nhảy sang `dub`
- [x] Charge/quote của `separate` ở bước transcript mang nhãn riêng `automation_step: "separate"` (ở bước Dub vẫn là `"dub"`)
- [x] `_start_transcript`: provider Whisper và chưa có `separate` `done` → dispatch `separate`. Đã có → dispatch Whisper với `input_operation_id` = `separate` đó
- [x] `separate` của bước transcript xong → mở lại bước transcript (`_reopen_transcript`) → runner dispatch Whisper với input = `separate`
- [x] `separate` của bước transcript lỗi trên worker → runner dispatch Whisper không có input (audio gốc). Automation **không** chuyển sang `failed`. Dispatch lỗi trước khi tới worker (không có `compute_job_id`) thì vẫn `failed` như cũ
- [x] Thiếu credit cho `separate` hoặc Whisper → `paused_insufficient_credits` ở bước `transcript` (quote và `create_operation` tra bước qua `automation_step_for`). Chưa có test riêng
- [x] `_start_dub`: đã có `separate` `done` thì ghi id của nó vào `active_operation_ids.dub.separate`, để `_dub_sub_operations_settled` hoàn tất được khi TTS xong
- [x] `record_manual_step_recovery`: `separate` chạy tay ở bước transcript không tự hoàn tất bước transcript (chờ Whisper)
- [ ] ~~`record_manual_step_recovery`: Dub thủ công cũng nhận `separate` có sẵn~~ — không sửa: Dub thủ công khi automation bị kẹt ở `dub` vẫn cần bấm Resume, lúc đó `_start_dub` sẽ nhận `separate` có sẵn
- [x] Test: transcript chạy `separate` rồi Whisper đọc vocal, charge mang nhãn `"separate"`
- [x] Test: `separate` của transcript lỗi → Whisper chạy trên source, automation đi tiếp
- [x] Test: Dub dùng lại `separate` của transcript, chỉ có 1 `separate`, state kết thúc `completed`
- [ ] Test: provider OCR → bước transcript không chạy `separate` (chưa viết)
- [x] Sửa test cũ cho khớp hành vi mới: `test_studio_automation_dispatch_serialized` (việc đầu tiên của transcript giờ là `separate`), `test_resume_from_paused...` (thêm `separate` có sẵn)
- [x] Nhóm test automation/billing/separate/whisper/studio_operations/compute/render/ocr (`-n 4`): 1159 passed, 1 fail đã biết (CRLF), 1 error kết nối DB do máy local

## T4 — FE: Bóc lời qua `separate`

**File:** `frontend/src/api/types.ts`, `frontend/src/pages/Studio.tsx`, `features/studio/StudioInspector.tsx`, `features/studio/mobile/MobileTranscriptSettings.tsx`, `features/studio/StudioQuoteSummary*`, `i18n/locales/{vi,en}.json`

- [x] ~~Cho phép `input_operation_id` trong body tạo Whisper (types)~~ — không cần sửa, `StudioOperationCreateBody` đã có field này
- [x] `needsTranscriptSeparate` = provider Whisper (không OCR) **và** `separateOperation` không `done`
- [x] Inspector (desktop) và MobileTranscriptSettings: khi `needsTranscriptSeparate` thì xin thêm quote `separate` (kèm làm mới khi sắp hết hạn), hiển thị tổng bằng `StudioCompositeQuoteSummary` như `StudioDubConfig`. Nút chỉ bật khi cả 2 quote sẵn sàng (cả CTA mobile trong `MobileTranscriptPanel`)
- [x] Hộp xác nhận "Bóc lời lại" (`Studio.tsx`, desktop + mobile) cũng tính tổng 2 quote
- [x] `startTranscript` (nhánh Whisper, `Studio.tsx`):
  - [x] Có `separate` `done` → tạo Whisper với `input_operation_id`
  - [x] Chưa có → tạo `separate`, lưu id vào `transcriptSeparateId` ("đang chờ để bóc lời")
- [x] Khi `separate` đang chờ chuyển sang `done` → tạo Whisper với `input_operation_id`. Chuyển sang `failed` → tạo Whisper không có input
- [x] Quote Whisper lúc tạo Whisper sau `separate`: luôn xin quote mới (`requestStudioQuote` rồi `startStudioOperation`), vì Demucs có thể chạy quá thời hạn 5 phút của quote
- [ ] ~~Trong lúc chờ `separate`, nút bóc lời hiển thị chuỗi i18n riêng~~ — bỏ theo thống nhất: nút hiển thị "Đang bóc lời…", thanh hoạt động tự hiển thị "Đang tách nhạc & giọng gốc"
- [x] Luồng 2b: khoá nút bóc lời Whisper khi `separateOperation` đang `queued`/`running`. OCR vẫn bấm được
- [x] Nhánh OCR không đổi
- [x] Không hardcode màu hoặc chuỗi (thêm `studio.billing.component.whisper` vào vi/en)
- [x] Test (`Studio.mobileTranscript.test.tsx`, khối "separate before Whisper"): chưa có `separate` → CTA tổng 84 credit, bấm → tạo `separate`, `separate` done → tạo Whisper có `input_operation_id` với quote mới
- [x] Test: đã có `separate` `done` → chỉ tính Whisper (42 credit), Whisper có `input_operation_id`
- [x] Test: `separate` failed → tạo Whisper với `input_operation_id: null`
- [x] Test: OCR → không cần quote `separate`
- [x] Test: `separate` đang `running` → nút Whisper bị khoá, chuyển sang OCR thì bấm được
- [x] Sửa test cũ: `Studio.regenerateConfirmation.test.tsx` và `Studio.mobileTranscript.test.tsx` cho có sẵn `separate` `done` (các test này kiểm tra luồng chỉ có Whisper)
- [x] Toàn bộ test FE: 1881 passed, 2 fail không liên quan (`seoCrawlFiles.test.ts`, CRLF trên Windows). `npm run build` thành công

## T5 — FE: Lồng tiếng dùng lại `separate`

**File:** `frontend/src/pages/Studio.tsx`, `features/studio/StudioContext.tsx`, `StudioDubConfig.tsx`, `mobile/MobileDubControls.tsx`

- [x] `separate` do FE tạo ở T4 đã nằm trong `separateOperation` (qua `applyOperation`). `generateDub` và tạo lại một câu đã bỏ qua `startSeparate()` khi nó `done` (code sẵn có, không cần sửa)
- [x] `StudioDubConfig` và `MobileDubControls`: `needsSeparate = false` khi `separate` `done`, quote Dub không cộng `separate` (code sẵn có, không cần sửa)
- [x] Automation: `separate` do runner tạo ở bước transcript được FE nhận khi tab đang mở (nằm trong `active_operation_ids.transcript` lúc chạy, `pollOperation` theo tới khi xong) và khi mở lại trang (`refreshOperations`)
- [ ] Lỗ hổng: tab chạy nền (trình duyệt giảm tần suất timer) có thể bỏ lỡ `separate` nếu nó chạy xong giữa 2 lần heartbeat. Bấm lồng tiếng trong cùng phiên lúc đó sẽ tạo thêm 1 `separate`. Chưa sửa, chờ quyết định
- [x] Test (đã có, `Studio.ttsGenerate.test.tsx` "reuses an already done separation"): `separate` `done` → bấm lồng tiếng chỉ gọi `tts`
- [x] Test (đã có, `Studio.ttsGenerate.test.tsx` "starts separation only after successful TTS authorization"): chưa có `separate` (OCR) → gọi `['tts', 'separate']`
- [x] Test mới (`StudioDubConfig.test.tsx`): `separate` `done` → chỉ xin quote `tts`

## T6 — Các trường hợp biên

> Bỏ qua theo quyết định 2026-10-08, không làm.

- [ ] Người dùng xoá `separate` trong Assets panel đúng lúc FE sắp tạo Whisper → Whisper bị từ chối (input không hợp lệ). FE báo lỗi, bấm lại thì đi luồng 1
- [ ] Render và preview mix dùng `separate` của transcript qua `separate_operation_id` bình thường (test hoặc kiểm tra tay)
- [ ] Đóng tab khi `separate` đang chạy → mở lại thấy `separate` `done`, bấm bóc lời chỉ tính phí Whisper

## T7 — Kiểm thử tổng và PR

- [x] `./scripts/test-all.sh -n 4` (máy local không chịu được `-n auto`):
  - FE build: pass
  - FE tests: 1883 passed, 2 fail đã biết (`seoCrawlFiles`, CRLF trên Windows)
  - BE tests: 6013 passed; 68 fail/error. Chạy lại tuần tự thì 13 pass (lỗi do chạy song song). 55 còn lại cũng fail y hệt trên commit gốc `12e20008` (worker, asset cache, file trên Windows), không liên quan feature
- [x] Thêm test mock luồng OCR (`test_automation_ocr_transcript_runs_no_separate`): automation bóc lời bằng OCR không tạo `separate`
- [x] Kiểm tra tay trên dev (2026-10-08, Chrome, video `1.mp4` 28s và `2.mp4` 22s):
  - [x] Luồng 1 (project 66): báo giá 5005 = Whisper 5 + Separate 5000 → `separate` chạy trước → Whisper tự chạy với `input_operation_id` = `separate` → 13 câu transcript
  - [x] Luồng 2 (project 66): nút "Tạo lại · 5 credit", hộp xác nhận cũng 5 credit → Whisper mới dùng lại `separate` cũ, không tạo `separate` mới
  - [x] T5 (project 66): dịch → lồng tiếng chỉ tạo `tts`, báo giá không cộng `separate`. Sau lồng tiếng bộ trộn nạp 3 track (nhạc nền, vocal, giọng lồng)
  - [x] Luồng 2b (project 67): tải lại trang khi `separate` đang chạy → nút bóc lời `disabled=true` (nhãn vẫn hiện 5004 vì `separate` chưa xong)
  - [x] Luồng 5 (project 67): sau khi tải lại, `separate` xong nhưng Whisper không tự chạy → nút "Tạo · 4 credit" → Whisper dùng lại `separate` có sẵn
  - [x] Luồng 3 (OCR): chỉ kiểm tra bằng test mock (BE + FE), không chạy OCR thật theo yêu cầu
  - [x] Luồng 4 (`separate` lỗi): chỉ kiểm tra bằng test (BE T3 + FE T4), không ép lỗi thật
  - [x] Automation (project 68, tắt bước làm mờ phụ đề, lồng tiếng Cơ bản): `separate` (bước transcript) → Whisper đọc vocal → dịch → lồng tiếng → `completed`, chỉ có 1 `separate`, `dub.separate` = `separate` của bước transcript
  - [x] Ví: `separate` 5000 credit (giá DB dev `audio.separate` v2 có `minimum_credits = 5000`), Whisper 5/4 credit mỗi lần chạy; automation gắn nhãn `automation_step: "separate"` cho `separate` ở bước transcript
- [x] So sánh chất lượng transcript (2 video người dùng gửi, đối chiếu phụ đề cứng): sau Demucs sửa nhiều lỗi hơn làm sai, thời gian câu khớp hơn
- [ ] Branch `feat/*` từ `develop`, PR vào `develop` (chờ người dùng quyết định)
