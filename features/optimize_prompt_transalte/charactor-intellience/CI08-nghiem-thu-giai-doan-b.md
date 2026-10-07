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
- [ ] Lệch id project 52 không tệ hơn baseline. **Tệ hơn → dừng, báo user.**
- [ ] Full suite không có fail mới.
- [ ] ⏸ User chốt hướng tiếp (CI09 đã bỏ).

## Kết quả
**Đo rút gọn 2026-10-07 (user chỉ định: daitunhanxung, project 56, project 57; mỗi video 1 lần; không đo project 52). ⏸ Chưa đạt tiêu chí xưng hô; chờ user quyết.** Số đo: `do-luong/out/*_ci08_1.json`. 12 call Gemini.

| Video | Câu | Tổng (s) | Phân tích (s) | Call | Nhân vật | Cặp xưng hô | Thuật ngữ | Prompt token TB/batch | Lỗi |
|---|---|---|---|---|---|---|---|---|---|
| daitunhanxung | 107 | 11.5 | 3.8 | 2 | 3 | 2 | 2 | 3305 (baseline 2952) | 0 |
| p56 | 469 | 34.7 | 4.6 | 5 | 3 | 2 | 4 | 3557 | 0 |
| p57 | 411 | 32.1 | 5.5 | 5 | 4 | 4 | 3 | 3434 | 0 |

**Xưng hô `daitunhanxung` (14 ca): 5 đúng / 5 sai / 4 đọc tay**, baseline là 8/3–4/2–3. **Tệ hơn baseline.**

- Hai ca đúng ở baseline giờ sai: **#1 và #28 (老板) từ "Chủ quán ơi" thành "Ông chủ"**. Nguyên nhân: hồ sơ ghi 老板 là **người chồng (nam)** và đưa `老板 → ông chủ` vào *thuật ngữ cố định* (bắt buộc dùng đúng). Đây chính là lỗi mà CI09 (`contextual_terms`) định xử lý; chưa có CI09 nên 老板 bị khóa cứng thành "ông chủ".
- #9, #43 (chủ quán nữ nói với shipper) vẫn sai như baseline: hồ sơ không có cặp "chủ quán nữ ↔ shipper".
- #89 vẫn sai (tự xưng "tụi tôi"). #97 đúng lần này.
- Hồ sơ `daitunhanxung`: Chồng (老板, nam), Vợ (媳妇/老板娘, nữ), Shipper (nam); cặp xưng hô: shipper → chồng (em/anh), chồng → vợ (anh/vợ).

**p56, p57 (không có baseline để so, chỉ đọc hồ sơ):**
- p56: 3 nhân vật, tên Tô Uyên (gộp 苏渊/苏长老/苏师兄), tên tông môn Hạo Nhiên Tông, 昊天圣宗 → Hạo Thiên Thánh Tông. `藏金阁 → "Tàng Thư Các"` (dịch theo nghĩa, không phải âm Hán-Việt "Tàng Kim Các").
- p57: 4 nhân vật; tên nhân vật chính ra **"Tô Nguyên"** trong khi p56 (cùng truyện) ra "Tô Uyên" (ASR 苏渊 / 苏元). Cặp xưng hô có **lỗi chính tả "Sô các chủ"** (độ tin cậy 0.8, vào mức gợi ý).
- Cả 2 không có câu lỗi (`failed` = 0).

**Chưa đo:** lệch id (project 52), tiêu chí §31 còn lại, full suite. Test nhóm translate / studio / shorten / migration: 279 pass sau CI07.

**Kết luận tạm:** hồ sơ hoạt động đúng cơ chế (dịch 1 lần, dùng lại, 1 call phân tích 4–6 giây), nhưng chất lượng xưng hô ở `daitunhanxung` **chưa tốt hơn baseline**, chủ yếu vì lỗi giới tính 老板 bị khóa cứng qua thuật ngữ cố định.
