# P03: Backend: previous pairs + future context

> Spec: §10, §8.2. Phụ thuộc: P01. Độc lập với P02.

**Mục tiêu:** prompt có ngữ cảnh 2 chiều: câu trước kèm bản dịch, câu sau chỉ có nguồn. Global context giữ nguyên.

**File:** `backend/app/pipeline/translator.py`, test trong `backend/tests/test_translation_recovery.py`, `backend/tests/test_translation_validator.py`

## Checklist

### Quyết định
- [x] Future context **không** gửi kèm `id` (user chốt 2026-10-02). Chỉ câu cần dịch mới có `id`; context chỉ là chữ để tham khảo. Đã sửa spec §10.3.

### Previous context (§10.2)
- [x] Bỏ `previous_5_sentences` (list chuỗi đã dịch), thay bằng cặp `{"source", "translation"}`
- [x] Lấy 5 câu **liền trước câu đầu tiên của request theo thứ tự transcript**, không phải "batch trước". Câu chưa có bản dịch thì chỉ gửi `{"source"}`. Cùng quy tắc cho batch thường và các vòng retry (vòng 2, vòng 3).
- [x] `_translate_batch` nhận thêm `transcript` (toàn bộ câu theo thứ tự) và `done` (bản dịch đã có); câu dịch xong ở vòng trước được dùng làm previous cho vòng sau

### Future context (§10.3)
- [x] 3 câu nguồn ngay sau câu cuối của request, không có `id`
- [x] Prompt ghi rõ: chỉ tham khảo, không dịch

### Prompt layout (§10.4)
- [x] System: ROLE & RULES → PHONG CÁCH DỊCH → GLOBAL CONTEXT → PREVIOUS CONTEXT → FUTURE CONTEXT. User: câu cần dịch `{"segments": [...]}`. (Future context nằm trong system thay vì sau segments như §10.4, để message user chỉ chứa đúng JSON cần dịch.)
- [x] Giữ global context (`summary`, `glossary`, `tone_and_pronouns`) và `extract_global_context()` như cũ
- [x] Hằng `PREVIOUS_CONTEXT_SIZE = 5`, `FUTURE_CONTEXT_SIZE = 3`

## Test (§21.8)
- [x] Prompt có previous source + previous translation, future source; câu context không nằm trong danh sách cần dịch
- [x] Batch đầu tiên: không có previous; batch cuối: không có future
- [x] Vòng 3 gửi lẻ 1 câu ở giữa batch → previous lấy các câu liền trước kèm bản dịch vừa có ở vòng 1
- [x] Câu previous chưa có bản dịch → chỉ gửi source
- [x] Global context vẫn có trong prompt (test cũ `test_translate_segments_uses_context_and_previous_five_sentences` vẫn pass)

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_recovery.py tests/test_translation_validator.py tests/test_llm_2pass_translate.py
```

## Kết quả (2026-10-02) ✅
- Nhóm translate + localize (16 file): **171 passed** (thêm 4 test context).
- Dựng prompt thật từ transcript project 30 (batch câu 41–80, không gọi LLM): previous = 5 cặp câu 36–40 kèm bản dịch, future = 3 câu nguồn 81–83 không id, chỉ câu 41–80 có id. System ~1.460 ký tự, user ~1.330 ký tự.
- File đổi: `backend/app/pipeline/translator.py`, `backend/tests/test_translation_recovery.py`, `backend/tests/test_translation_validator.py`.
