# P01: Backend: contract `{id,text}` + strict validator

> Spec: §6, §7, §2.3. Phụ thuộc: P00.

**Mục tiêu:** có các hàm thuần (chưa nối vào luồng dịch) để dựng prompt theo ID, parse response và phân loại từng item hợp lệ hay lỗi.

**File:** `backend/app/pipeline/translator.py`, test mới `backend/tests/test_translation_validator.py`

## Checklist

### Prompt + gọi LLM
- [ ] `build_translation_prompt(items, ...)`: segment cần dịch gửi dạng `[{"id": "101", "text": "..."}]`, id là `str(segment.id)`
- [ ] Prompt yêu cầu đúng `{"translations": [{"id", "text"}]}` theo các rule ở §6.2 (giữ id, không bỏ/gộp/tách item, không dịch context)
- [ ] Giữ nguyên rule hiện có trong system prompt (`translator.py:173-189`): bỏ dấu `.` `,` cho TTS, `SCRIPT_RULES`, phong cách dịch, global context
- [ ] Gọi LLM với `json_mode=True` ở **mọi** lần (hiện chỉ lần đầu: `json_mode=(attempt == 0)`, `translator.py:206`)

### Parse (§7.1)
- [ ] `parse_translation_response(text)`: dùng lại `_extract_json_object()` (`translator.py:54`); sai shape (không phải object, `translations` không phải list, item không phải object, `text` không phải string) → coi là malformed
- [ ] So id bằng `str(id)`: model trả `101` vẫn khớp `"101"` _(chưa ghi trong spec; ghi lại cho user biết)_

### Validator (§7.2, §7.3)
- [ ] `validate_translation_response(parsed, items)` → `(valid: {id: text}, bad: [item], reasons: {id: lý do})`
- [ ] `missing_ids` → bad
- [ ] `duplicate_ids` → bad, **không** lấy bản cuối
- [ ] `unknown_ids` → bỏ, log
- [ ] text rỗng/whitespace → bad
- [ ] unspeakable (`is_speakable()` = False, `translator.py:112`) → bad
- [ ] copy-through (`text.casefold() == source.casefold()`) → bad
- [ ] Item hợp lệ khác vẫn vào `valid` dù response có lỗi khác

### Error code (§15)
- [ ] Hằng/enum cho lý do lỗi: `MALFORMED_JSON`, `INVALID_RESPONSE_SHAPE`, `MISSING_SEGMENTS`, `DUPLICATE_SEGMENTS`, `UNKNOWN_SEGMENTS`, `EMPTY_TRANSLATION`, `COPY_THROUGH`, `UNSPEAKABLE_OUTPUT`

## Test (`tests/test_translation_validator.py`, theo §21.1, §21.3–§21.5)
- [ ] exact IDs → toàn bộ valid
- [ ] shuffled IDs → toàn bộ valid (không bắt thứ tự)
- [ ] missing ID → đúng ID đó vào bad
- [ ] duplicate ID `{"translations": [{"id":"B"},{"id":"B"}]}` → B bad
- [ ] unknown ID → bỏ, không tạo segment mới
- [ ] **same-count wrong mapping**: expected A B C, nhận A C X → B bad, X bị bỏ (regression test quan trọng nhất)
- [ ] empty text, malformed JSON, wrong top-level shape
- [ ] id dạng số khớp id string
- [ ] target `vi` nhận toàn chữ Hán → unspeakable

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_validator.py
```

## Xong khi
Test trên pass. Chưa đổi hành vi `translate_segments`, nên các test translate cũ vẫn pass như baseline.
