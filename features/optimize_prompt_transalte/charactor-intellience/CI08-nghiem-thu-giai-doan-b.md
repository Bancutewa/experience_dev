# CI08: Nghiệm thu giai đoạn B (nền KB), dừng chờ user

> Spec: §31. Phụ thuộc: CI02–CI07. Size: S. **Cổng dừng ⏸.**

**Làm gì:** đo lại bằng bộ đo CI00 với code giai đoạn B, chạy full suite, đánh dấu tiêu chí §31 nào đã đạt.

**Đạt được gì:** biết KB có làm xưng hô tốt hơn và có làm lệch id nặng hơn không, **trước khi** làm phần khó (từng câu, validator). Không đạt thì dừng ở đây, không làm tiếp.

## Checklist

### Đo (5 transcript × 2 lần, qua luồng Studio thật)
| Chỉ số | Baseline (CI00) | Giai đoạn B |
|---|---|---|
| Xưng hô đúng / tổng (`daitunhanxung`) | | |
| Lệch id NONE / LOCAL / CHAIN (project 52) | | |
| Video 1 batch có nhân vật trong prompt | không | |
| Thời gian phân tích (giây) | | |
| Tổng thời gian dịch (giây) | | |
| Prompt token trung bình / batch | | |

- [ ] Dịch lại liên tiếp 2 lần cùng project → lần 2 không phân tích lại.
- [ ] Đổi style → không phân tích lại (D1 = a).

### Test
- [ ] Full suite `-n auto`, so `be-baseline-failed.txt`.

### Tiêu chí §31 đạt ở giai đoạn này
- [ ] 4. Retry không mất context nhân vật / xưng hô
- [ ] 5. Chạy lại cùng transcript không phân tích lại
- [ ] 6. Sửa transcript làm KB hết hiệu lực
- [ ] 7. Đổi style không bắt phân tích lại
- [ ] 8. Video 1 batch dùng được dữ liệu nhân vật
- [ ] 10–12. Contract `{id, text}`, retry từng phần, checkpoint vẫn chạy
- [ ] 13. LLM không nằm trong DB transaction
- [ ] 14. Không có kiểu cập nhật đè cả row

## Nghiệm thu
- [ ] Bảng trên điền đủ.
- [ ] Xưng hô `daitunhanxung` không tệ hơn baseline.
- [ ] Lệch id project 52 không tệ hơn baseline. **Tệ hơn → dừng, báo user, không làm CI09.**
- [ ] Full suite không có fail mới.
- [ ] ⏸ User chốt: làm tiếp CI09 hay dừng ở đây.

## Kết quả
_(chưa làm)_
