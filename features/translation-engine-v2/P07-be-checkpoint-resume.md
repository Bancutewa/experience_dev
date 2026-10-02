# P07: Backend: ghi checkpoint mỗi batch, chạy lại thì dùng tiếp

> Spec: §11.1, §11.4, §19, §17. Phụ thuộc: P06.

**Mục tiêu:** dịch dở mà bị dừng (restart hoặc lỗi provider) thì lần chạy lại chỉ dịch phần còn thiếu.

**File:** `backend/app/pipeline/translator.py`, `backend/app/nodes/translate/__init__.py`, `backend/app/services/studio_nodes.py`, `backend/app/application/studio_operations.py` (`_run_node` translate)

## Checklist

### Nối vào luồng dịch
- [x] `translate_segments` nhận `checkpoint` (`{"global_context", "translations"}`) + callback `on_checkpoint(state)`. Translator không đụng DB, `studio_operations` lo phần DB. 2 tham số đi qua `run_translate_segments` / `studio_nodes.run_translate` như `on_failed`
- [x] Có checkpoint thì dùng luôn `global_context` của nó, **không** gọi `extract_global_context` lại (§11.4); vẫn gọi `on_context` để output operation có context
- [x] Bỏ qua các id đã có trong `translations`; id từng failed vẫn dịch lại
- [x] Previous context lấy cả bản dịch có sẵn từ checkpoint (quy tắc P03)
- [x] `on_checkpoint` được gọi sau bước context và sau mỗi batch với **toàn bộ** `translations` đã có + `failed_segment_ids` + `global_context` (cột `translations` bị ghi đè nguyên cột, xem review P06)
- [x] `on_checkpoint` lỗi thì chỉ log warning, không làm hỏng lần dịch (mất checkpoint chỉ tốn dịch lại)
- [x] Translate xong → xoá checkpoint (ngay sau khi `run_translate` trả về)
- [x] Progress tính theo số câu đã xong / tổng câu, kể cả phần lấy từ checkpoint → chạy tiếp bắt đầu từ chỗ cũ, không tụt về 0

### Phía Studio (`_run_node`)
- [x] Khoá checkpoint tính từ đúng `source_segments` truyền vào dịch + `target_lang` + `effective_style` (hàm hash của P06)
- [x] Load / lưu / xoá checkpoint bằng **session riêng, ngắn** (`_bound_session_factory`), không dùng `db` của operation; `project_id` lấy ra trước khi gọi LLM
- [x] Chỉ dùng checkpoint khi `run_translate` có tham số `checkpoint` + `on_checkpoint` (dò `inspect.signature` như `on_progress`), nên fake trong test cũ không bị ảnh hưởng

### Giữ nguyên
- [x] `recover_orphaned_operations()` **không đổi**: vẫn đánh failed + release charge khi restart
- [x] Billing không đổi (§17): lần chạy lại vẫn tính đủ phí
- [x] Caller ngoài Studio (localize, orchestrator, admin node) không truyền checkpoint

### Observability (§16)
- [x] Log `translation.resume.used skipped=N remaining=M` khi dùng checkpoint

## Test
- [x] Translator: resume chỉ gửi phần còn thiếu, không trích lại context, `on_context` nhận context cũ, previous lấy bản dịch cũ, progress bắt đầu 0.5 (3/6 câu) và kết thúc 1.0
- [x] Translator: `on_checkpoint` nhận trạng thái đầy đủ sau context + sau mỗi batch (4 lần cho 3 batch)
- [x] Translator: câu failed lần trước được dịch lại khi resume
- [x] §21.9 + §21.12 (Studio): operation A lưu checkpoint rồi `LLMError` → A `failed`, checkpoint còn; operation B (mới) nhận đúng checkpoint, `done`, checkpoint bị xoá
- [x] §21.10 (Studio): checkpoint của style khác không được dùng
- [~] Charge: không đổi code billing; đường release khi `failed` / settle khi `done` đã có test sẵn

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_recovery.py tests/test_studio_operations.py tests/test_translation_checkpoint.py
cd backend && .venv/Scripts/python -m pytest -q -n auto   # so với baseline
```

## Kết quả (2026-10-02) ✅
- Nhóm translate + studio (12 file): **191 passed**.
- Full suite: 27 failed + 83 errors; các mục mới so với baseline (`projects_api`, `s3_*`, `roi_preview`, `project_pause`…) **chạy riêng 466/467 pass**; mục còn lại `test_source_promote::test_publish_failure…` chạy lẻ pass (đã từng fail ngẫu nhiên ở lần chạy P02, phần publish RabbitMQ). Không mục nào do P07.
- **Thử thật** (Gemini, transcript project 30, gọi thẳng engine, không trừ credit — `scratchpad/real_resume_p30.py`):
  - Lần 1 "chết" sau 3 batch → checkpoint 120 câu.
  - Lần 2 resume: log `translation.resume.used skipped=120 remaining=159`, **0 lần trích context**, 4 batch còn lại, **279/279** câu có bản dịch.
  - Tổng 8 lần gọi LLM = đúng bằng một lần dịch liền mạch (1 context + 7 batch): resume không tốn thêm call nào.
- **Thử thật qua UI Studio** (project 30, Gemini, 2026-10-02):
  1. Bấm "Dịch lại" → "Tạo lại". Checkpoint lưu sau mỗi batch (0 → 40 → 80 câu).
  2. **Kill cứng worker uvicorn** khi operation đang ở 55%, checkpoint 160 câu. API chết.
  3. `touch app/main.py` → uvicorn bật worker mới sau 3s. `recover_orphaned_operations` đánh operation cũ `failed / server_restarted`; **checkpoint vẫn còn 160 câu**.
  4. Tải lại Studio, bấm "Thử lại" → thanh tiến độ **bắt đầu ngay ở 51%** (160/279), operation mới `done` sau vài giây.
  5. Kết quả: 279/279 câu có bản dịch, câu 160/161 nối liền mạch, checkpoint đã xoá.
  6. Tiền: operation chết → charge `released`, operation chạy lại → `settled` (giá translate local đang 0 credit nên cả hai là 0). Không có giao dịch ví nào phát sinh trong lúc test.
  - Draft project 30 giờ là bản dịch mới (không khôi phục bản cũ, vì dịch thành công đã xoá operation cũ mà draft cũ trỏ tới). Bản cũ: `scratchpad/p30_translate.before_p07ui.json`.

Phase 2 (P06–P07) xong.
