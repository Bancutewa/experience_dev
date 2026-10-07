# CI01: Spike: chạy thử analyzer đủ trường trên 5 transcript

> Spec: §8.2–§8.3, §9, §10, §17. Phụ thuộc: CI00. Size: M. **Chỉ script nháp, không sửa code repo.**

**Làm gì:** viết `do-luong/spike_analyzer.py` gửi transcript (kèm id) cho model hiện tại, yêu cầu trả KB đúng output contract §8.3 (characters, relationships, address_rules, fixed_terms, contextual_terms, segment_semantics), rồi đo.

**Đạt được gì:** biết trước khi xây bảng và luồng:
- model hiện tại có trả nổi KB đủ trường không, nặng bao nhiêu (token, thời gian), nhất là project 52 (1014 câu);
- đúng tới đâu (giới tính, cặp xưng hô, ai nói câu nào);
- điểm confidence model tự chấm có tách được câu đúng / sai không (ngưỡng 0.85 / 0.60 có ý nghĩa không).

## Checklist

### Script
- [x] Input `{"target_language": "vi", "segments": [{"id", "text"}]}` (§8.2).
- [x] Prompt tiếng Anh theo 15 nguyên tắc §9; gọi `get_localization_backend().chat(..., json_mode=True, temperature=0)` như `extract_global_context`.
- [x] Lưu raw output + số đo vào `do-luong/spike_out/<tên>_<lần>.json`.

### Chạy
- [x] 5 transcript × 2 lần.
- [ ] ~~Nếu project 52 bị cắt output / JSON hỏng / quá chậm: thử **biến thể B**:
  - call 1: KB toàn cục (không có `segment_semantics`);
  - call 2: `segment_semantics` theo từng đoạn ~200 câu, kèm danh sách nhân vật của call 1.~~ (không chạy: D4 = c)

### Đo (ghi vào `do-luong/spike.md`)
- [x] JSON hợp lệ? output có bị cắt không?
- [x] Input/output token, thời gian mỗi call.
- [x] Số nhân vật, số cặp xưng hô, số fixed / contextual term.
- [x] Ổn định giữa 2 lần: cùng nhân vật, cùng giới tính, cùng cách xưng hô?
- [x] `daitunhanxung`:
  - chủ quán nữ, chồng nam, shipper nam?
  - 老板 có nằm trong `fixed_terms` không (không được)?
  - có cặp shipper → chủ quán và chủ quán → shipper?
  - 她 trong #49–54 có được gán cho shipper không?
- [x] `segment_semantics` trên các câu có đáp án (`xung_ho_cases.json` + tự gán người nói cho ~20 câu theo bài nghiên cứu): đúng / sai / null.
- [x] Tỉ lệ sai trong nhóm confidence ≥ 0.85 so với nhóm 0.60–0.84.

## Không làm
- Không thêm file vào repo `tool-reup-video`.
- Không dịch bằng KB (chỉ đo bước phân tích).

## Nghiệm thu
- [x] `do-luong/spike.md` có bảng số 5 transcript × 2 lần (và biến thể B nếu đã thử).
- [x] Có kết luận rõ: confidence của model có dùng làm ngưỡng được không.
- [x] User chốt **D4 = (c)** (2026-10-07), đã ghi vào README:
  - (a) 1 call đủ trường;
  - (b) 2 bước: KB toàn cục + `segment_semantics` theo đoạn;
  - (c) bỏ `segment_semantics` (dừng sau CI09; CI10, CI11 ⏭; CI12 chỉ còn `FIXED_TERM_VIOLATION`).
- [x] `git status` repo `tool-reup-video` sạch.

## Verify
```bash
cd backend && .venv/Scripts/python ../../tian-context/features/optimize_prompt_transalte/charactor-intellience/do-luong/spike_analyzer.py daitunhanxung
```

## Kết quả
**Xong phần đo 2026-10-07. ✅ D4 chốt (c) 2026-10-07.** Chi tiết: [`do-luong/spike.md`](do-luong/spike.md). Không sửa code repo.

- 11 call Gemini (1 thử + 5 transcript × 2 lần), tất cả `finish_reason: stop`. 1/10 JSON hỏng (p52 lần 2). **Không chạy biến thể B** (xin phép user trước).
- `segment_semantics` không ổn định: daitunhanxung 101 entry lần 1, 10 entry lần 2; 4 transcript còn lại 0–3 entry.
- Confidence không dùng được làm ngưỡng: 101/101 entry cùng 0.9; giới tính chủ quán sai (male 0.9, thật là nữ) và lỗi lan ra mọi câu: speaker đúng 6/11, addressee đúng 4/11.
- Nhân vật + gộp biến thể ASR + fixed term (p46, p48, p52) tốt hơn dự đoán.
- Đề xuất D4: **(c)** bỏ `segment_semantics` ở wave này; nếu muốn dữ liệu từng câu thì cần nguồn ngoài chữ (video, hoặc người dùng sửa nhân vật).
