# P07: Backend: ghi checkpoint mỗi batch, chạy lại thì dùng tiếp

> Spec: §11.1, §11.4, §19, §17. Phụ thuộc: P06.

**Mục tiêu:** dịch dở mà bị dừng (restart hoặc lỗi provider) thì lần chạy lại chỉ dịch phần còn thiếu.

**File:** `backend/app/pipeline/translator.py`, `backend/app/application/studio_operations.py` (`_run_node` translate)

## Checklist

### Nối vào luồng dịch
- [ ] `translate_segments` nhận checkpoint đầu vào + callback lưu checkpoint (studio_operations lo phần DB, translator không đụng DB)
- [ ] **Kiểm checkpoint trước**, có thì dùng luôn `global_context` của nó, **không** gọi `extract_global_context` lại (§11.4)
- [ ] Bỏ qua các id đã có trong `translations`; id từng failed vẫn dịch lại
- [ ] Previous context lấy cả bản dịch có sẵn từ checkpoint (quy tắc P03)
- [ ] Sau mỗi batch: lưu checkpoint (`valid` + `failed` + `global_context`)
- [ ] Translate thành công hết → xoá checkpoint
- [ ] Progress bar tính cả phần lấy từ checkpoint (không tụt về 0)

### Giữ nguyên
- [ ] `recover_orphaned_operations()` (`studio_operations.py:2416`) **không đổi**: vẫn đánh failed + release charge khi restart
- [ ] Billing không đổi (§17): lần chạy lại vẫn tính đủ phí, **không** giảm theo phần đã checkpoint
- [ ] Caller ngoài Studio không dùng checkpoint

### Observability (§16)
- [ ] Log khi dùng checkpoint: số câu bỏ qua, số câu còn dịch
- [ ] Metric/log `translation.resume.used`

## Test
- [ ] §21.9: operation A xong batch 1–2 rồi "chết" → operation B cùng project/source/lang/style → batch 1–2 không gọi LLM, dịch tiếp batch 3, `extract_global_context` không được gọi
- [ ] §21.10: đổi source / target_lang / style → không dùng checkpoint cũ, dịch lại từ đầu
- [ ] §21.12: `LLMError` ở batch 3 → operation fail; chạy lại → batch 1–2 không dịch lại
- [ ] Dịch xong → checkpoint bị xoá
- [ ] Charge: operation chết được release, operation chạy lại bị tính đủ 1 lần

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_checkpoint.py tests/ -k "translat"
cd backend && .venv/Scripts/python -m pytest -q -n auto   # so với baseline
```
Thử thật: dịch project ở P00, tắt backend giữa chừng, bật lại, bấm dịch lại → log báo dùng checkpoint, chạy nhanh hơn rõ.

## Xong khi
Không test nào fail thêm so với baseline. Thử thật thấy resume. Phase 2 xong.
