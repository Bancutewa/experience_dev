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
- [ ] Chạy full suite có DB

## T3 — BE: Automation

**File:** `backend/app/application/studio_automation.py`, `studio_automation_runner.py`, `studio_operations.py`

- [ ] Cho `separate` được authorize ở bước `transcript` (khi provider là Whisper), ngoài bước `dub` như hiện tại (`validate_automation_authorization`, `AUTOMATION_STEP_FOR_NODE`)
- [ ] Ghi automation state cho `separate` theo đúng bước đang chạy: ở `transcript` thì là việc con của transcript, không nhảy sang `dub` (`record_operation_claimed`, `_advance_completed_step`, `record_operation_failed`)
- [ ] `_start_transcript`: provider Whisper và chưa có `separate` `done` → dispatch `separate`. Đã có → dispatch Whisper với `input_operation_id` = `separate` đó
- [ ] `separate` của bước transcript xong → runner dispatch Whisper với input = `separate`
- [ ] `separate` của bước transcript lỗi → runner dispatch Whisper không có input (audio gốc). Automation **không** chuyển sang `failed`
- [ ] Thiếu credit cho `separate` hoặc Whisper → `paused_insufficient_credits` ở bước `transcript` (mỗi quote tự kiểm tra như hiện tại)
- [ ] `_start_dub`: đã có `separate` `done` thì ghi id của nó vào `active_operation_ids.dub.separate`, để `_dub_sub_operations_settled` hoàn tất được khi TTS xong
- [ ] `record_manual_step_recovery`: Dub thủ công cũng nhận `separate` có sẵn
- [ ] Test: automation chạy hết Transcript → Translate → Dub với `separate` từ bước transcript, state kết thúc `completed`, chỉ có 1 `separate`
- [ ] Test: `separate` của transcript lỗi → Whisper vẫn chạy trên source, automation đi tiếp
- [ ] Test: provider OCR → bước transcript không chạy `separate`, Dub chạy `separate` như cũ

## T4 — FE: Bóc lời qua `separate`

**File:** `frontend/src/api/types.ts`, `frontend/src/pages/Studio.tsx`, `features/studio/StudioInspector.tsx`, `features/studio/mobile/MobileTranscriptSettings.tsx`, `features/studio/StudioQuoteSummary*`, `i18n/locales/{vi,en}.json`

- [ ] Cho phép `input_operation_id` trong body tạo Whisper (types)
- [ ] `needsTranscriptSeparate` = provider Whisper (không OCR) **và** `separateOperation` không `done`
- [ ] Inspector (desktop) và MobileTranscriptSettings: khi `needsTranscriptSeparate` thì xin thêm `requestStudioQuote('separate', { node: 'separate' })`, hiển thị tổng như `StudioDubConfig` (`[whisperQuote, separateQuote]`). Nút chỉ bật khi cả 2 quote sẵn sàng
- [ ] `generateTranscript` (nhánh Whisper, `Studio.tsx` khoảng dòng 1157):
  - [ ] Có `separate` `done` → tạo Whisper với `input_operation_id`
  - [ ] Chưa có → tạo `separate`, đánh dấu "đang chờ để bóc lời"
- [ ] Khi `separate` đang chờ chuyển sang `done` → tạo Whisper với `input_operation_id`. Chuyển sang `failed` → tạo Whisper không có input
- [ ] Kiểm tra quote Whisper còn hiệu lực lúc tạo Whisper (có thể đã quá hạn sau khi chờ Demucs). Hết hạn thì xin quote mới
- [ ] Trong lúc chờ `separate`, nút bóc lời hiển thị trạng thái đang chạy với chuỗi i18n riêng (ví dụ "Đang tách giọng trước khi bóc lời")
- [ ] Luồng 2b: khoá nút bóc lời Whisper khi `separateOperation` đang `queued`/`running`. OCR vẫn bấm được
- [ ] Nhánh OCR không đổi
- [ ] Không hardcode màu hoặc chuỗi, đúng rule frontend
- [ ] Test: chưa có `separate` → quote gồm whisper + separate. Bấm → tạo `separate`. `separate` done → tạo Whisper có `input_operation_id`
- [ ] Test: đã có `separate` `done` → chỉ quote whisper, tạo Whisper ngay có `input_operation_id`
- [ ] Test: `separate` failed → tạo Whisper không có `input_operation_id`
- [ ] Test: OCR → không xin quote `separate`, không tạo `separate`
- [ ] Test: `separate` đang `running` → nút Whisper bị khoá, OCR không bị khoá

## T5 — FE: Lồng tiếng dùng lại `separate`

**File:** `frontend/src/pages/Studio.tsx`, `features/studio/StudioContext.tsx`, `StudioDubConfig.tsx`, `mobile/MobileDubControls.tsx`

- [ ] `separate` do FE tạo ở T4 đã nằm trong `separateOperation` (qua `applyOperation`). Kiểm tra `generateDub` và tạo lại một câu không gọi `startSeparate()` khi nó đã `done`
- [ ] `StudioDubConfig` và `MobileDubControls`: `needsSeparate = false`, quote Dub không cộng `separate`
- [ ] Automation: `separate` do runner tạo ở bước transcript được FE nhận và hiển thị (kiểm tra luồng adoption trong `StudioContext`)
- [ ] Test: bóc lời qua `separate` → bấm lồng tiếng chỉ gọi `tts`
- [ ] Test (đã có): OCR → bấm lồng tiếng gọi `['tts', 'separate']`

## T6 — Các trường hợp biên

- [ ] Người dùng xoá `separate` trong Assets panel đúng lúc FE sắp tạo Whisper → Whisper bị từ chối (input không hợp lệ). FE báo lỗi, bấm lại thì đi luồng 1
- [ ] Render và preview mix dùng `separate` của transcript qua `separate_operation_id` bình thường (test hoặc kiểm tra tay)
- [ ] Đóng tab khi `separate` đang chạy → mở lại thấy `separate` `done`, bấm bóc lời chỉ tính phí Whisper

## T7 — Kiểm thử tổng và PR

- [ ] `./scripts/test-all.sh` pass (backend parallel, frontend tests, build)
- [ ] Kiểm tra tay trên dev:
  - [ ] Luồng 1: Whisper lần đầu → `separate` chạy trước → transcript → lồng tiếng không chạy lại `separate`
  - [ ] Luồng 2: Whisper lần 2 → không chạy `separate`, chỉ tính phí Whisper
  - [ ] Luồng 2b: `separate` của Dub đang chạy → nút bóc lời Whisper bị khoá, xong thì mở lại
  - [ ] Luồng 3: OCR → lồng tiếng chạy `separate` như cũ
  - [ ] Luồng 4: ép `separate` lỗi → Whisper vẫn ra transcript từ audio gốc, charge `separate` được release
  - [ ] Luồng 5: đóng tab khi `separate` đang chạy → mở lại bấm bóc lời chỉ tính phí Whisper
  - [ ] Automation project mới: chạy hết chain, state `completed`, chỉ có 1 `separate`
  - [ ] Ví: charge Whisper và `separate` hiển thị đúng, đúng số tiền
- [ ] So sánh chất lượng transcript audio gốc và vocal trên bộ video khó (giọng nữ trẻ, nhạc nền to, cảnh khóc/la hét)
- [ ] Branch `feat/*` từ `develop`, PR vào `develop`
