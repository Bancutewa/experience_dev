# CI12: Backend: validator ngữ nghĩa + retry câu vi phạm

> Spec: §13, §26, §30.4, §30.6. Phụ thuộc: CI11 (xưng hô, ngữ cảnh), CI05 (fixed term), **D5**. Size: M.
> D4 đổi (2026-10-07): CI10, CI11 làm lại nên 3 mã lỗi trở lại phạm vi. Nếu số đo CI11 vẫn thấp (người nói sai), `ADDRESS_RULE_VIOLATION` và `CONTEXTUAL_TERM_VIOLATION` sẽ báo sai nhiều: đo tỉ lệ báo sai trước khi giữ.
> Chỉ làm khi sau CI09 còn vi phạm thuật ngữ cố định đáng kể (memory: lỗi hành vi LLM thì siết prompt trước, validator sau).

**Làm gì:** sau khi dịch, kiểm thêm 3 lỗi: `FIXED_TERM_VIOLATION`, `ADDRESS_RULE_VIOLATION`, `CONTEXTUAL_TERM_VIOLATION`. Câu vi phạm đi vào vòng retry hiện có, chỉ gửi lại câu đó.

**Đạt được gì:** tên / xưng hô sai chắc chắn (theo KB có confidence cao) được gửi lại sửa, không lọt vào bản dịch.

## Checklist

### Hỏi user trước khi làm
- [ ] **D5:** vòng 3 vẫn vi phạm thì sao? Đề xuất: giữ bản dịch cuối, log `translation.semantic_validation.failed`, **không** đưa vào `failed_segment_ids` (để một lỗi mềm không biến thành câu rỗng).
- [ ] `CONTEXTUAL_TERM_VIOLATION` cần biết bản dịch đúng ("bà chủ"), mà dạng đơn giản của CI09 không có target. Chọn:
  - (a) mention trong `segment_semantics` có thêm `target` theo từng người;
  - (b) bỏ mã này, chỉ làm FIXED + ADDRESS.

### Luật kiểm (chỉ tín hiệu mạnh, không kiểm đại từ chung chung, §13.2)
- [ ] FIXED: câu nguồn chứa **nguyên** `source_form` (nhắc một phần không tính, giữ luật 5), bản dịch không chứa `target` (không phân biệt hoa thường).
- [ ] ADDRESS: chỉ khi câu có speaker + addressee ≥ HARD, khớp một rule ≥ HARD, câu nguồn chứa `source_form` của rule, mà bản dịch không chứa `address_form`.
- [ ] CONTEXTUAL (nếu chọn (a)): mention ≥ HARD, giới tính người đó khác `unknown`, bản dịch không chứa target. Giới tính unknown → không fail (§13.3).

### Retry
- [ ] Thêm 3 mã vào `_RETRY_HINTS` (`translator.py:357`) với gợi ý cụ thể (vd phải dùng "đại tỉ" cho người nghe).
- [ ] Đi vào 3 vòng hiện có của `_translate_batch` (`:407`): chỉ gửi câu lỗi, giữ câu trước/sau + KB, không gọi `translate_one()` (§13.4).

### Log (§26)
- [ ] `translation.semantic_validation.failed`, `translation.semantic_validation.retry`, `semantic_violation_rate`.

## Test
- [ ] §30.4: KB A → B "đại tỉ"; batch 2 trả "chị gái" → `ADDRESS_RULE_VIOLATION`, chỉ câu 2 được gửi lại.
- [ ] §30.6: retry chỉ gửi id lỗi, câu trước/sau và KB vẫn có trong prompt.
- [ ] Nhắc một phần fixed term → không báo lỗi.
- [ ] Rule / speaker confidence < HARD → không kiểm.
- [ ] Giới tính unknown → không `CONTEXTUAL_TERM_VIOLATION`.
- [ ] Vòng 3 vẫn vi phạm → theo D5.

## Đo
- [ ] Số câu bị báo vi phạm trên 5 transcript.
- [ ] Đọc tay tối đa 20 câu bị báo → tỉ lệ báo sai. Trên ~20% → báo user trước khi giữ luật đó.
- [ ] Số call thêm do retry ngữ nghĩa.

## Nghiệm thu
- [ ] pytest pass.
- [ ] Tỉ lệ báo sai của từng mã được ghi lại và user chấp nhận.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_validator.py tests/test_translation_recovery.py tests/test_translation_knowledge.py
```

## Kết quả
_(chưa làm)_
