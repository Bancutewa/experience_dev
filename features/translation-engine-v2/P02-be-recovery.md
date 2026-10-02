# P02: Backend: retry 3 vòng, bỏ fallback cũ

> Spec: §8, §9.2, §20, §8.3 Case C. Phụ thuộc: P01.

**Mục tiêu:** một hàm `_translate_batch(items)` là đường dịch duy nhất. Hàm này chỉ retry đúng câu lỗi theo 3 vòng cố định, số call đoán trước được. Bỏ hẳn luồng cũ "retry cả batch × 3 → `translate_one()` toàn batch".

**File:** `backend/app/pipeline/translator.py`, test mới `backend/tests/test_translation_recovery.py`

## Luồng (chốt 2026-10-02)

```
Vòng 1: gửi cả batch                      → giữ câu đúng
Vòng 2: gửi lại đúng nhóm câu lỗi (1 request) → giữ câu đúng
Vòng 3: câu nào vẫn lỗi → gửi riêng từng câu
→ vẫn lỗi: vào failed_segment_ids
```

- Câu đúng **không bao giờ** bị gửi lại.
- JSON hỏng (malformed) thì cả nhóm là câu lỗi, nên vòng 2 tự gửi lại cả nhóm. Không cần nhánh riêng.
- **Không** đệ quy, **không** thang chia 40 → 20 → 10 → 5 → 1, **không** ngưỡng 5 câu.
- Số call tối đa = `2 + số câu còn lỗi sau vòng 2`; batch 40 hỏng hoàn toàn tốn 42 call.
- Giữ tên `_translate_batch` và thay ruột bên trong (chốt 2026-10-02): hàm nội bộ, tên vẫn đúng việc, diff nhỏ.

## Checklist

### Hàm recovery (§20)
- [x] `_translate_batch(items, target_lang, *, global_context, previous_5_sentences, translate_style)` → `(valid: {id: text}, failed: [id])`, đúng pseudo ở §20
- [x] Hàm con `attempt(round_no, group, reasons)`: 1 lần gọi LLM qua `build_translation_messages` → `parse_translation_response` → `validate_translation_response` (P01); malformed → `valid = {}`, `bad = group`
- [x] Gọi LLM với `json_mode=True` ở **mọi** lần, giữ `max_tokens=65536` _(chuyển từ P01)_
- [x] Vòng 2 chỉ chạy khi vòng 1 có câu lỗi; request chỉ chứa câu lỗi
- [x] Vòng 3 gửi từng câu còn lỗi, mỗi câu 1 request, vẫn đủ global/previous context (future context là việc của P03)
- [x] Lần retry (vòng 2, 3) gửi kèm lý do lỗi lần trước, **gộp theo lý do**: `bị thiếu: id 5, 12; bản dịch rỗng: id 3`. Vòng 3 dùng lý do của vòng 2. JSON hỏng thì chỉ 1 dòng, không lặp 40 lần. (Thay cho `last_error_msg` cũ.)
- [x] Log mỗi lần gọi: `translate round=N size=.. valid=.. bad=[mã lỗi]`; warning `translation.batch.round2_all_failed` khi vòng 2 không cứu được câu nào (§9.2, §16); warning khi câu vào failed

### Lỗi provider (§8.3 Case C)
- [x] **Không** bắt `LLMError` trong recovery: để nó bay lên, operation fail như hiện tại. Không retry thêm (SDK đã tự retry 2 lần).

### Bỏ code cũ (§8.4)
- [x] Bỏ vòng `attempts = 3` + fallback `[translate_one(t) ...]` trong `_translate_batch()`
- [x] Bỏ `_repair_unspeakable()`: unspeakable là lỗi của validator, đi qua 3 vòng
- [x] Bỏ `_extract_json_array()`: không còn chỗ dùng
- [x] **Giữ** `translate_one()`: `translation_review.py:43` đang dùng
- [x] **Giữ** `is_speakable()`: `studio_shorten.py:162` đang dùng
- [x] Grep xác nhận batch path không còn gọi `translate_one`

### Nối vào `translate_segments` (cần làm luôn để luồng dịch chạy được)
- [x] Gắn id cho từng segment: `str(seg["id"])`; thiếu id hoặc id trùng (input ngoài Studio) thì dùng vị trí `0, 1, 2…`
- [x] Câu nguồn rỗng/khoảng trắng không gửi LLM, kết quả `""` (như `translate_one`). Nếu không làm vậy, câu rỗng sẽ bị tính `EMPTY_TRANSLATION` → failed.
- [x] Chia batch như cũ (40 câu / `MAX_TOKENS_PER_BATCH`), previous context vẫn là 5 câu đã dịch gần nhất (P03 đổi)
- [x] Trả list đủ độ dài, đúng thứ tự; `on_progress`, `on_context` giữ nguyên
- [x] **Tạm thời**: còn câu failed → raise `TranslationIncomplete(failed_ids)` (operation fail, không âm thầm trả câu rỗng). P04 thêm `on_failed` để Studio giữ được câu đã dịch.

## Test (`tests/test_translation_recovery.py`, 14 test)
- [x] Không lỗi → đúng 1 call, `json_mode=True`, `max_tokens=65536`
- [x] §21.2 missing: 4 câu, thiếu id 1 → vòng 2 chỉ gửi id 1, có hint "bị thiếu: id 1"
- [x] §21.6a: vòng 1 lỗi 12/40 → vòng 2 gửi đúng 12 câu → 2 call
- [x] §21.6b: vòng 1 malformed → vòng 2 gửi lại 40 câu → 2 call, đủ 40 ID
- [x] §21.6c: mọi request ≥ 2 câu malformed, request 1 câu đúng → 42 call, đủ 40 ID
- [x] Một câu lỗi cả 3 vòng → vào `failed`, không có vòng 4
- [x] §21.7 partial invalid: 38 valid + 1 rỗng + 1 copy-through → vòng 2 gửi đúng 2 câu
- [x] `LLMError` ở vòng 1 → raise ra ngoài, không gọi thêm
- [x] §21.14 unspeakable → retry kèm hint, `translate_one` không được gọi
- [x] Hint JSON hỏng chỉ 1 dòng, không lặp theo từng id
- [x] `translate_segments`: dùng id của segment, giữ thứ tự; thiếu/trùng id → dùng vị trí; bỏ qua câu nguồn rỗng; còn failed → raise `TranslationIncomplete`

### Test cũ đã sửa theo contract mới
Chỉ đổi fake LLM từ JSON array sang `{"translations": [{id, text}]}`, ý nghĩa test giữ nguyên:
- [x] `tests/test_llm_2pass_translate.py` (5 test)
- [x] `tests/test_translate_latency_diagnostics.py` (5 test)
- [x] `tests/test_translate_progress.py` (fake `_translate_batch` trả `(valid, failed)`)
- [x] `tests/test_xr003_full_localize_pipeline.py` (fake DeepSeek của luồng localize; phát hiện khi chạy full suite)

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_recovery.py tests/test_translation_validator.py tests/test_llm_2pass_translate.py tests/test_translate_progress.py tests/test_translate_latency_diagnostics.py tests/test_localization_service.py tests/test_xr003_full_localize_pipeline.py
```

## Kết quả (2026-10-02) ✅
- Nhóm translate + localize (16 file): **167 passed**.
- Full suite BE: 46 failed + 28 errors (baseline 36 + 2). Có 37 mục mới so với baseline:
  - 6 mục `test_xr003_full_localize_pipeline` là do P02 (fake còn trả array), **đã sửa**, chạy lại pass.
  - 31 mục còn lại (`s3_reconciliation`, `s3_media_access`, `project_activity_clock`, `payment_*`, `source_promote`, `download_media_billing`, `billing_service`, `project_analysis`) **chạy riêng: 214/214 pass**, tức nhiễu do thứ tự chạy, không liên quan translate.
- File đổi: `backend/app/pipeline/translator.py`, `backend/tests/test_translation_recovery.py` (mới), 4 file test cũ ở trên.
- Chưa dịch thật trên project 30 (để P04, khi Studio đã nhận được `failed_segment_ids`).

### Ghi chú cho task sau
- Đến hết P03, nếu có câu failed thì **cả operation fail** (`TranslationIncomplete`, Studio báo `node_failed`). P04 sửa.
- Rủi ro copy-through và câu chỉ có dấu câu (ghi ở P01) vẫn còn: giờ chúng đi hết 3 vòng rồi vào failed. Cần xem khi dịch thật ở P04.
