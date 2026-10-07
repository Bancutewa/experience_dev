# CI11: Backend: mỗi batch nhận người nói / người nghe của từng câu

> ⏭ **BỎ (user chốt D4 = (c), 2026-10-07).** Spike CI01: dữ liệu từng câu không ổn định (101 vs 10 entry giữa 2 lần), confidence luôn 0.9, chỉ đọc chữ thì sai ~50% người nói. Giữ file để tham khảo, không làm.

> Spec: §11.2 (`segment_semantics`), §12.2–§12.3, §24, §29.2, §30.5. Phụ thuộc: CI10. Size: M. **Cổng dừng ⏸.**
> D4 = (c) thì task này ⏭.

**Làm gì:** mỗi batch nhận speaker / addressee / mentions của đúng các id trong batch (≥ 0.85 là bắt buộc, 0.60–0.84 là gợi ý, dưới thì bỏ). Nhân vật và cặp xưng hô lọc theo người có mặt trong batch.

**Đạt được gì:** model biết câu này ai nói với ai, thay vì tự đoán; prompt chỉ còn nhân vật liên quan.

## Checklist

### Hỏi / đo trước khi chốt cách gửi
- [ ] Gắn vào từng item (`{"id", "text", "speaker", "to"}`, như hướng 3.1 của bài nghiên cứu) hay để một mục riêng theo id? Đo lệch id project 52 với cả hai, chọn cách **không** làm lệch id nặng hơn. Contract response `{id, text}` không đổi.

### Lọc
- [ ] Nhân vật / cặp xưng hô: chỉ người xuất hiện trong `segment_semantics` của batch + câu trước/sau, hoặc có tên trong chữ (thay cho "gửi đủ" ở CI05).
- [ ] Câu không có entry → không gửi gì, dịch như cũ.

### Segment cho TTS sau này (§24)
- [ ] Hỏi user: ghi `speaker_character_id`, `speaker_confidence` vào segment output không? `StudioTranslateSegment` (`schemas.py:486`) có `extra: "forbid"` và đã có field `speaker` (chuỗi). Thêm field nghĩa là sửa schema và kiểm FE gửi draft lại có giữ field không. Để sau Phase 5 cũng được.

## Không làm
- Chưa validator (CI12).

## Test
- [ ] §30.5: speaker ≥ 0.85 → có trong prompt dạng bắt buộc; 0.7 → gợi ý; 0.5 → không có; câu unknown vẫn dịch được.
- [ ] Chỉ id trong batch được gửi semantics.
- [ ] Nhân vật không liên quan tới batch không có trong prompt.
- [ ] Contract response không đổi (test validator cũ pass).

## Đo
| Chỉ số | CI08 | CI11 |
|---|---|---|
| Xưng hô đúng / tổng (`daitunhanxung`, nhất là #8, #15, #44, #47, #77, #82/#89) | | |
| Lệch id NONE / LOCAL / CHAIN (52) | | |
| Prompt token trung bình / batch | | |

## Nghiệm thu
- [ ] pytest pass.
- [ ] Xưng hô `daitunhanxung` tốt hơn CI08.
- [ ] Lệch id project 52 không tệ hơn CI08.
- [ ] ⏸ User chốt có làm validator (CI12) không, dựa trên số câu còn sai xưng hô.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py tests/test_llm_2pass_translate.py tests/test_translation_validator.py
```

## Kết quả
_(chưa làm)_
