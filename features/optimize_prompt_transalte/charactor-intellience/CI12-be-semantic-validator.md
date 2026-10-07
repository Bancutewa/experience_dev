# CI12: Backend: kiểm thuật ngữ cố định sau khi dịch (tuỳ chọn)

> Spec: §13.1, §13.4. Phụ thuộc: CI05. Size: S. **Chưa quyết có làm không.**
> Chỉ làm nếu thấy trên web rằng thuật ngữ cố định (tên riêng, tông môn…) vẫn bị dịch khác với hồ sơ. Lỗi hành vi của AI thì siết prompt trước, kiểm tra bằng code sau.
> Hai mã lỗi còn lại của spec (`ADDRESS_RULE_VIOLATION`, `CONTEXTUAL_TERM_VIOLATION`) đã bỏ: cần biết người nói / người được nhắc từng câu ở độ chính xác mà AI không đạt (CI01).

**Làm gì:** sau khi dịch một batch, nếu câu nguồn chứa **nguyên** một chữ gốc của thuật ngữ cố định mà bản dịch không chứa bản dịch đã chốt, đánh dấu lỗi `FIXED_TERM_VIOLATION` và đưa vào vòng thử lại hiện có (chỉ gửi lại câu đó).

**Đạt được gì:** tên riêng đã chốt (vd Hạo Nhiên Tông) không bị dịch lệch từng câu.

## Checklist
- [ ] Luật kiểm: câu nguồn chứa nguyên `source_form` (nhắc một phần không tính), bản dịch không chứa `target` (không phân biệt hoa thường).
- [ ] Thêm `FIXED_TERM_VIOLATION` vào `_RETRY_HINTS` (`translator.py`), đi vào 3 vòng hiện có của `_translate_batch`: chỉ gửi câu lỗi, giữ context và hồ sơ, không gọi `translate_one()`.
- [ ] Hỏi user: vòng 3 vẫn vi phạm thì sao? Đề xuất: giữ bản dịch cuối, chỉ ghi log, **không** đưa vào `failed_segment_ids`.
- [ ] Log `translation.semantic_validation.failed` / `retry`.

## Test
- [ ] Câu có thuật ngữ nhưng bản dịch dùng từ khác → `FIXED_TERM_VIOLATION`, chỉ câu đó được gửi lại, hồ sơ và câu trước/sau vẫn có trong prompt.
- [ ] Nhắc một phần thuật ngữ → không báo lỗi.
- [ ] Vòng 3 vẫn vi phạm → giữ bản dịch, không thành câu lỗi.

## Nghiệm thu
- [ ] pytest pass.
- [ ] Đọc tay tối đa 20 câu bị báo: tỉ lệ báo sai dưới khoảng 20%, nếu hơn thì báo user trước khi giữ luật.

## Kết quả
_(chưa làm)_
