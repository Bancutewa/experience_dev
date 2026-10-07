# CI14: Nghiệm thu cuối, dừng cho user review

> Spec: §31. Phụ thuộc: tất cả task chưa ⏭. Size: S.

**Làm gì:** chạy lại toàn bộ bộ đo và full suite, đánh dấu 15 tiêu chí §31, tổng hợp những gì còn mở.

**Đạt được gì:** một chỗ nhìn được feature đã đạt gì, còn thiếu gì, trước khi user commit / mở PR.

## Checklist

### Tiêu chí §31
- [ ] 1. Cùng cặp nhân vật không đổi xưng hô giữa các batch khi có rule confidence cao
- [ ] 2. 老板 không bị khóa "ông chủ" khi người được nhắc là nữ
- [ ] 3. Giới tính unknown thì không ép dạng có giới tính
- [ ] 4. Retry không mất context nhân vật / xưng hô
- [ ] 5. Chạy lại cùng transcript không phân tích lại
- [ ] 6. Sửa transcript làm KB hết hiệu lực
- [ ] 7. Đổi style không bắt phân tích lại
- [ ] 8. Video 1 batch dùng được dữ liệu nhân vật
- [ ] ~~9. Suy luận người nói có confidence và cho phép unknown~~ (bỏ, D4 = c)
- [ ] 10. Contract `{id, text}` giữ nguyên
- [ ] 11. Retry từng phần giữ nguyên
- [ ] 12. Checkpoint recovery vẫn chạy
- [ ] 13. LLM không nằm trong DB transaction
- [ ] 14. Không có kiểu cập nhật đè cả row
- [ ] 15. Dữ liệu đủ để sau này map `character_id → voice_profile_id`

### Đo cuối
| Chỉ số | Baseline (CI00) | CI08 | Cuối |
|---|---|---|---|
| Xưng hô đúng / tổng (`daitunhanxung`) | | | |
| Lệch id NONE / LOCAL / CHAIN (52) | | | |
| Thời gian dịch project 52 | | | |
| Số call LLM / lần dịch project 52 | | | |

### Test
- [ ] Full suite `-n auto` so `be-baseline-failed.txt`.

### Tổng hợp
- [ ] Danh sách file đã đổi (để user đọc diff).
- [ ] Việc còn mở, chuyển vào README.

## Nghiệm thu
- [ ] Mỗi tiêu chí §31 có đạt / không đạt / bỏ kèm lý do.
- [ ] Bảng đo điền đủ.
- [ ] ⏸ Dừng, user review diff và tự commit.

## Kết quả
_(chưa làm)_
