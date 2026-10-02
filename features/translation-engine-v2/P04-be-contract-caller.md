# P04: Backend: `translate_segments` + `on_failed`, caller cũ, output Studio

> Spec: §12.1, §19, §18.3. Phụ thuộc: P02, P03.

**Mục tiêu:** nối recovery vào `translate_segments`. Câu hết budget không làm mất cả operation: Studio nhận `failed_segment_ids`, caller khác thì báo lỗi rõ.

**File:**
- `backend/app/pipeline/translator.py` (`translate_segments`)
- `backend/app/nodes/translate/__init__.py` (`run_translate_segments`)
- `backend/app/services/studio_nodes.py` (`run_translate`)
- `backend/app/application/studio_operations.py` (nhánh translate trong `_run_node`)

## Checklist

### `translate_segments` (§19 Phase 1, §12.1)
- [x] Thêm tham số `on_failed: Callable[[list], None] | None = None`, cùng kiểu `on_context`
- [x] ID mỗi segment = `str(seg["id"])` nếu có; caller không có `id` (hoặc id trùng) thì dùng vị trí trong list _(làm ở P02)_
- [x] Chia batch như cũ (40 item / `MAX_TOKENS_PER_BATCH`), mỗi batch gọi `_translate_batch()` _(làm ở P02)_
- [x] Trả list đủ độ dài, đúng thứ tự như hiện tại; dòng failed có `text = ""` (không copy source)
- [x] Có failed + có `on_failed` → gọi `on_failed(ids)` với **id gốc** của segment (Studio: `int`; không có id: vị trí), không phải chuỗi id gửi LLM
- [x] Có failed + không có `on_failed` → raise `TranslationIncomplete(failed_ids)` _(làm ở P02)_
- [x] `on_progress` và `on_context` giữ nguyên hành vi

### Truyền `on_failed` qua các lớp
- [x] `run_translate_segments` và `studio_nodes.run_translate` nhận và truyền tiếp `on_failed`
- [x] `_run_node` (translate): truyền `on_failed` (theo cùng cách dò `inspect.signature` như `on_progress`/`on_context`), ghi `failed_segment_ids` vào dict output cạnh `global_context`. Không có câu failed thì là `[]`. Output chỉ bị kiểm size nên không cần đổi schema.

### Caller không truyền `on_failed` (sẽ raise khi có failed)
Đã đọc code, mỗi caller đều bắt exception chung, nên chỉ fail project/job, không crash:
- [x] `localization_translate.translate_project` → `_fail_project(... "translation_failed")`
- [x] `project_orchestrator.py` (`translate_for_voice`, `translate_segments`) → nằm trong khối `except Exception` của luồng render
- [x] `services/admin_nodes/translate.py` → lỗi job của admin node

## Test (§21.13)
- [x] Có `on_failed`: 1 segment hết budget → output đủ độ dài, dòng đó `text == ""`, callback nhận id gốc (`int`)
- [x] Không có `on_failed` → raise `TranslationIncomplete` _(test ở P02)_
- [x] Segment không có `id` → callback nhận vị trí
- [x] Không có câu failed → callback không được gọi
- [x] Studio: operation translate vẫn `done`, output có `failed_segment_ids == [2]`, dòng đó rỗng (`test_studio_operations.py`)
- [~] §21.12 `LLMError` ở batch 3 → operation fail `llm_failed`: recovery không bắt `LLMError` (test ở P02), và `run_operation` vốn đã bắt `LLMError` → `llm_failed`. Chưa có test riêng ở mức operation.
- [x] Test cũ mock `translate_segments` vẫn pass

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_recovery.py tests/test_studio_operations.py
cd backend && .venv/Scripts/python -m pytest -q -n auto   # so với baseline P00
```

## Kết quả (2026-10-02) ✅
- Test mới: 3 test `on_failed` trong `test_translation_recovery.py`, 1 test operation trong `test_studio_operations.py`. Nhóm liên quan: **19 passed**.
- Full suite BE: 50 failed + 54 errors (baseline 36 + 2). 68 mục mới so với baseline (`projects_api`, `s3_*`, `payment_*`, `project_analysis`), **chạy riêng: 249/249 pass**, tức nhiễu do thứ tự chạy. Không mục nào do P04.
- **Dịch thật** transcript project 30 bằng engine V2 (gọi thẳng `translate_segments` với Gemini `gemini-3.5-flash-lite`, không qua Studio nên không trừ credit):
  - 279 câu, **30 giây, 9 lần gọi LLM** (1 global context + 7 batch + 1 vòng 2), **0 câu failed**.
  - Vòng 2 chạy đúng 1 lần cho 1 câu copy-through ở batch 1 (nhiều khả năng "Let's go" → "Đi thôi").
  - Không dòng rỗng, không còn chữ Hán; "OK" → "được rồi", "我住76楼" → "Mình ở tầng 76".
  - Glossary nhất quán (Quảng Châu, Nạm bò, Bánh phở trộn…), xưng hô theo tone review ẩm thực.
  - Kết quả đầy đủ: `scratchpad/p30_result.json`.
- Chưa bấm dịch trong UI Studio: phần hiển thị `failed_segment_ids` là P05.
- File đổi: `translator.py`, `nodes/translate/__init__.py`, `services/studio_nodes.py`, `application/studio_operations.py`, `tests/test_translation_recovery.py`, `tests/test_studio_operations.py`.

**Không deploy riêng P04**, phải đi cùng P05.
