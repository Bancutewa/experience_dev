# P11: Nghiệm thu toàn bộ

> Spec: §23. Phụ thuộc: P00–P09, gồm P05b.

**Mục tiêu:** kiểm tra cả tính năng bằng test tự động và dịch thật, ghi kết quả, rồi **dừng để user review diff và tự commit**.

## Checklist

### Test tự động (so với baseline P00)
- [ ] BE `python -m pytest -q -n auto`: không có fail mới (test nghi ngờ thì chạy lại riêng)
- [ ] FE `npx vitest run`: không có fail mới
- [ ] FE `npm run build` pass

### Acceptance criteria (spec §23)
- [ ] 1. Thiếu 1 câu trong batch 40 → biết đúng ID, chỉ retry câu đó
- [ ] 2. Duplicate/unknown ID → ID trùng retry, ID lạ bỏ, item hợp lệ khác vẫn giữ
- [ ] 3. Câu hợp lệ không bị dịch lại chỉ vì câu khác lỗi
- [ ] 4. Mọi lần gọi đều JSON object contract
- [ ] 5. Retry có giới hạn, không lặp vô hạn, không retry cả batch khi chỉ một phần lỗi
- [ ] 6. Không còn fallback `translate_one()` toàn batch; size 1 dùng cùng contract; hết budget → `failed_segment_ids`
- [ ] 7. Batch malformed: vòng 2 gửi lại cả nhóm, vòng 3 gửi từng câu, tối đa 42 call cho batch 40
- [ ] 8. Previous context có source + translation
- [ ] 9. Future context có source, không bị dịch nhầm
- [ ] 10. Global context giữ nguyên
- [ ] 11. Crash giữa chừng → chạy lại không dịch lại batch đã checkpoint
- [ ] 12. Partial failure: không mất câu thành công, có `failed_segment_ids`
- [ ] 13. Có regression test cho missing, duplicate, unknown, same-count wrong mapping, retry 3 vòng, resume

### Dịch thật (project ở P00)
- [ ] zh → vi: chất lượng không tệ hơn trước (so vài đoạn với bản dịch cũ)
- [ ] Tên riêng/xưng hô nhất quán cả video
- [ ] Log: số call, số câu vào vòng 2/vòng 3 trong mức hợp lý; không có `translate_one`
- [ ] Tắt backend giữa chừng rồi chạy lại → dùng checkpoint
- [ ] Giả lập 1 câu failed → cảnh báo, "Thử lại N câu" hoạt động, lồng tiếng chặn đúng khi còn dòng rỗng
- [ ] Automation (P05b): còn câu chưa dịch thì dừng ở bước lồng tiếng, báo "Còn N câu chưa có bản dịch…", không tạo giọng cho các câu còn lại
- [ ] Luồng localize cũ (không phải Studio) vẫn dịch được; có failed thì project fail với `translation_failed`
- [ ] Nút "dịch lại 1 câu" trong translation review (luồng localize) vẫn chạy (`translate_one`)

### Đóng lại
- [ ] Ghi bảng "Nghiệm thu" vào cuối spec, kèm test fail có sẵn không liên quan
- [ ] Ghi chú deploy: P04 + P05 cùng lúc; P06 có migration
- [ ] Cập nhật trạng thái trong README
- [ ] ⏸ Dừng. User đọc diff và tự commit.
