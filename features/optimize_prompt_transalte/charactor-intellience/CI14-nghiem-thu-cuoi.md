# CI14: Nghiệm thu cuối, dừng cho user review

> Spec: §31. Phụ thuộc: các task còn lại. Size: S.

**Làm gì:** chạy full suite, đối chiếu tiêu chí của spec §31 với những gì đã làm, tổng hợp việc còn mở.

## Tiêu chí §31 còn trong phạm vi

- [ ] 4. Thử lại (retry) không mất hồ sơ nhân vật / xưng hô
- [ ] 5. Chạy lại cùng transcript không phân tích lại
- [ ] 6. Sửa transcript làm hồ sơ hết hiệu lực
- [ ] 7. Đổi style không bắt phân tích lại
- [ ] 8. Video 1 batch dùng được dữ liệu nhân vật
- [ ] 10. Contract `{id, text}` giữ nguyên (nay có thêm `speaker` tuỳ chọn)
- [ ] 11. Thử lại từng phần giữ nguyên
- [ ] 12. Chạy tiếp từ checkpoint vẫn chạy
- [ ] 13. LLM không nằm trong DB transaction
- [ ] 14. Không có kiểu cập nhật đè cả row

## Ngoài phạm vi (đã bỏ, ghi để biết)

- 1, 2, 3: xưng hô nhất quán theo cặp, 老板 theo giới tính (cần `contextual_terms`, đã bỏ CI09); chưa đạt, xem `do-luong/` và CI08.
- 9: suy luận người nói có độ tin cậy (đã đổi thành `speaker` trong bước dịch, AI không báo độ tin cậy).
- 15: dữ liệu để map nhân vật sang giọng: mới có id nhân vật trong `speaker`, chưa có giọng theo nhân vật.

## Nghiệm thu
- [ ] Full suite `-n auto`, so `do-luong/be-baseline-failed.txt`: không có fail mới.
- [ ] Danh sách việc còn mở chuyển vào README.
- [ ] ⏸ Dừng, user xem diff và commit.

## Kết quả
_(chưa làm)_
