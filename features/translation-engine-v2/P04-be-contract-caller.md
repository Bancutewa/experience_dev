# P04: Backend: `translate_segments` + `on_failed`, caller cũ, output Studio

> Spec: §12.1, §19, §18.3. Phụ thuộc: P02, P03.

**Mục tiêu:** nối recovery vào `translate_segments`. Câu hết budget không làm mất cả operation: Studio nhận `failed_segment_ids`, caller khác thì báo lỗi rõ.

**File:**
- `backend/app/pipeline/translator.py` (`translate_segments`, dòng 303)
- `backend/app/nodes/translate/__init__.py` (`run_translate_segments`, dòng 45)
- `backend/app/services/studio_nodes.py` (`run_translate`, dòng 31)
- `backend/app/application/studio_operations.py` (nhánh translate trong `_run_node`, dòng 1718-1800)

## Checklist

### `translate_segments` (§19 Phase 1, §12.1)
- [ ] Thêm tham số `on_failed: Callable[[list[str]], None] | None = None`, cùng kiểu `on_context`
- [ ] ID mỗi segment = `str(seg["id"])` nếu có; caller không có `id` thì dùng vị trí trong list
- [ ] Chia batch như cũ (40 item / `MAX_TOKENS_PER_BATCH`, `translator.py:333-351`), mỗi batch gọi `translate_batch_with_recovery()`
- [ ] Trả list đủ độ dài, đúng thứ tự như hiện tại; dòng failed có `text = ""` (không copy source)
- [ ] Có failed + có `on_failed` → gọi `on_failed(failed_ids)`
- [ ] Có failed + không có `on_failed` → raise `TranslationIncomplete(failed_ids)`
- [ ] `on_progress` và `on_context` giữ nguyên hành vi

### Truyền `on_failed` qua các lớp
- [ ] `run_translate_segments` và `studio_nodes.run_translate` nhận và truyền tiếp `on_failed`
- [ ] `_run_node` (translate): truyền `on_failed`, ghi `failed_segment_ids` vào dict output (cạnh `global_context`, dòng 1794-1800). Output chỉ bị kiểm size (`validate_studio_operation_json`) nên thêm field không cần đổi schema.

### Caller không truyền `on_failed` (sẽ raise khi có failed)
Xác nhận mỗi caller báo lỗi rõ, không crash lạ:
- [ ] `localization_translate.translate_project` (`localization_translate.py:75`) → `_fail_project(... "translation_failed")`
- [ ] `project_orchestrator.py:219` (`translate_for_voice`) và `:388` (`translate_segments`)
- [ ] `services/admin_nodes/translate.py:31`

## Test (§21.13)
- [ ] Có `on_failed`: 1 segment hết budget → output đủ độ dài, dòng đó `text == ""`, callback nhận đúng id
- [ ] Không có `on_failed` → raise `TranslationIncomplete`
- [ ] Segment không có `id` → vẫn dịch đúng theo vị trí
- [ ] Studio: output operation translate có `failed_segment_ids`
- [ ] §21.12: `LLMError` ở batch 3 → operation fail `llm_failed`, không gọi thêm
- [ ] Test cũ mock `translate_segments` vẫn pass (`test_localization_pipeline.py`, `test_project_render.py`, `test_studio_contract.py`, …)

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/ -k "translat"
cd backend && .venv/Scripts/python -m pytest -q -n auto   # so với baseline P00
```
Dịch thật project ở P00 trong Studio: kết quả đủ câu, đọc tự nhiên, log không có `translate_one`.

## Xong khi
Không test nào fail thêm so với baseline. **Không deploy riêng P04**, phải đi cùng P05.
