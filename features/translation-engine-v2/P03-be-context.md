# P03: Backend: previous pairs + future context

> Spec: §10, §8.2. Phụ thuộc: P01. Độc lập với P02.

**Mục tiêu:** prompt có ngữ cảnh 2 chiều: câu trước kèm bản dịch, câu sau chỉ nguồn. Global context giữ nguyên.

**File:** `backend/app/pipeline/translator.py`, test trong `backend/tests/test_llm_2pass_translate.py`

## Checklist

### Hỏi user trước khi làm
- [ ] Future context có gửi kèm `id` không? Spec §10.3 có `id`; đề xuất **bỏ `id`** để model không dịch nhầm phần context. Ghi quyết định vào đây: ____

### Previous context (§10.2)
- [ ] Đổi `previous_5_sentences` (chuỗi đã dịch, `translator.py:163`) thành 5 cặp `{"source", "translation"}`
- [ ] Lấy 5 câu **liền trước câu đầu tiên của request theo thứ tự transcript**, không phải "batch trước". Câu chưa có bản dịch thì chỉ gửi source. Cùng quy tắc cho batch thường, sub-batch sau split, retry.

### Future context (§10.3)
- [ ] 3 câu nguồn ngay sau câu cuối của request; không có id (hoặc có, tùy quyết định ở trên)
- [ ] Prompt ghi rõ: chỉ tham khảo, không đưa vào output

### Prompt layout (§10.4)
- [ ] Thứ tự block: ROLE & RULES → TRANSLATION STYLE → GLOBAL CONTEXT → PREVIOUS CONTEXT → SEGMENTS TO TRANSLATE → FUTURE CONTEXT → OUTPUT CONTRACT
- [ ] Giữ global context (`summary`, `glossary`, `tone_and_pronouns`) và `extract_global_context()` (`translator.py:118`) như cũ

## Test (§21.8)
- [ ] Prompt có previous source + previous translation
- [ ] Prompt có future source, không nằm trong danh sách cần dịch
- [ ] Sub-batch thứ 2 sau split lấy previous từ sub-batch thứ 1 (đã dịch)
- [ ] Batch đầu tiên: không có previous; batch cuối: không có future
- [ ] Global context vẫn có trong prompt

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_llm_2pass_translate.py tests/test_translation_validator.py
```

## Xong khi
Test trên pass. Dịch thử 1 batch thật (project ở P00), đọc prompt trong log thấy đủ 3 phần context.
