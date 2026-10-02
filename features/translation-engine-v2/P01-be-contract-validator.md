# P01: Backend: contract `{id,text}` + strict validator

> Spec: §6, §7, §2.3. Phụ thuộc: P00.

**Mục tiêu:** có các hàm thuần (chưa nối vào luồng dịch) để dựng prompt theo ID, parse response và phân loại từng item hợp lệ hay lỗi.

**File:** `backend/app/pipeline/translator.py`, test mới `backend/tests/test_translation_validator.py`

## Checklist

### Prompt
- [x] `build_translation_messages(items, target_lang, *, global_context, previous_5_sentences, translate_style)` (đặt tên `_messages` vì trả list messages): segment cần dịch gửi dạng `{"segments": [{"id": "101", "text": "..."}]}`; `items` là list `{"id": str, "text": str}`
- [x] Prompt yêu cầu đúng `{"translations": [{"id", "text"}]}` theo các rule ở §6.2 (giữ id, không tự tạo id, không bỏ/gộp/tách câu, không dịch context). Có chữ "JSON" để DeepSeek JSON mode chạy được.
- [x] Giữ nguyên rule hiện có của system prompt: bỏ dấu `.` `,` cho TTS, `SCRIPT_RULES`, phong cách dịch, global context
- [x] Previous context tạm giữ dạng cũ (`previous_5_sentences`, list chuỗi đã dịch); P03 đổi sang cặp source + translation
- [→] Gọi LLM với `json_mode=True` ở mọi lần → **chuyển sang P02**: P01 chưa gọi LLM; lời gọi nằm trong `attempt()` của P02

### Parse (§7.1)
- [x] `parse_translation_response(text)` → list `translations` hoặc `None`; dùng lại `_extract_json_object()` (bỏ được code fence)
- [x] Top-level sai shape (không phải object, `translations` không phải list, thiếu key) → `None` = malformed
- [x] Item sai shape (không phải object, `text` không phải chuỗi) → bỏ item đó, câu tương ứng tính là **thiếu** (không làm hỏng cả response)
- [x] So id bằng `str(id)`: model trả `101` vẫn khớp `"101"` _(chưa ghi trong spec; ghi lại cho user biết)_

### Validator (§7.2, §7.3)
- [x] `validate_translation_response(parsed, items, target_lang)` → `(valid: {id: text}, bad: [item], reasons: {id: mã lỗi})`
- [x] `missing` → bad
- [x] `duplicate` → bad, **không** lấy bản cuối
- [x] `unknown` → bỏ, log warning
- [x] text rỗng/whitespace → bad
- [x] unspeakable (`is_speakable()` = False) → bad
- [x] copy-through (`text.casefold() == source.casefold()`) → bad
- [x] Item hợp lệ khác vẫn vào `valid` dù response có lỗi khác
- [x] Text bản dịch được `strip()`

### Mã lỗi (§15)
- [x] Dùng thẳng chuỗi mã lỗi trong `reasons`: `MALFORMED_JSON`, `MISSING_SEGMENTS`, `DUPLICATE_SEGMENTS`, `EMPTY_TRANSLATION`, `UNSPEAKABLE_OUTPUT`, `COPY_THROUGH`. Không tạo enum riêng (chỉ một chỗ dùng).
  - `INVALID_RESPONSE_SHAPE` gộp vào `MALFORMED_JSON` (xử lý giống nhau).
  - `UNKNOWN_SEGMENTS` chỉ log, không phải lý do lỗi của câu nào.

## Test (`tests/test_translation_validator.py`, 16 test)
- [x] exact IDs → toàn bộ valid
- [x] shuffled IDs → toàn bộ valid (không bắt thứ tự)
- [x] missing ID → đúng ID đó vào bad, câu khác giữ
- [x] duplicate ID → bad, không lấy bản cuối
- [x] unknown ID → bỏ, không tạo segment mới
- [x] **same-count wrong mapping**: expected 1 2 3, nhận 1 3 X → 2 bad, X bị bỏ
- [x] empty text, malformed JSON, wrong top-level shape (3 dạng), JSON trong code fence
- [x] id dạng số khớp id string
- [x] item sai shape → tính là thiếu
- [x] target `vi` nhận chữ Hán → unspeakable; target `zh` nhận chữ Hán → hợp lệ
- [x] copy-through
- [x] messages có contract JSON, chữ "json", luật hệ chữ, style, glossary, previous, payload `{"segments": items}`

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_validator.py
```

## Kết quả (2026-10-02) ✅
- `test_translation_validator.py`: **16 passed**.
- Nhóm test translate cũ (7 file của P00 + `test_studio_shorten.py`): **83 passed**, không đổi so với baseline. `translate_segments` chưa đổi hành vi.
- File đổi: `backend/app/pipeline/translator.py` (thêm 3 hàm, chưa có ai gọi), `backend/tests/test_translation_validator.py` (mới).

### Ghi chú cho task sau
- **Copy-through** đang là lỗi cứng. Khi dịch sang cùng ngôn ngữ, hoặc câu chỉ có tên riêng/số ("OK", "iPhone 15"), câu sẽ bị tính lỗi → cần theo dõi ở P02 (việc để mở trong README).
- **Câu chỉ có dấu câu** ("?!", "…") khi dịch sang `vi`/`en` sẽ bị tính `UNSPEAKABLE_OUTPUT` (luật `is_speakable` hiện có). Retry không sửa được → có thể rơi vào failed. Theo dõi ở P02.
