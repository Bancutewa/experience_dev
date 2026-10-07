# CI10: Backend: analyzer suy ra ai nói / nói với ai / nhắc tới ai cho từng câu

> ⏭ **BỎ (user chốt D4 = (c), 2026-10-07).** Spike CI01: dữ liệu từng câu không ổn định (101 vs 10 entry giữa 2 lần), confidence luôn 0.9, chỉ đọc chữ thì sai ~50% người nói. Giữ file để tham khảo, không làm.

> Spec: §6.7, §9.9–§9.11, §10, §26, §30.1. Gộp Phase 3 (mention) + Phase 4 của spec. Phụ thuộc: CI09, **D4**. Size: L.
> D4 = (c) thì task này ⏭.

**Làm gì:** analyzer trả `segment_semantics`:
`{id: {speaker_id, speaker_confidence, addressee_ids, addressee_confidence, mentions: [{source_term, entity_id, confidence}]}}`
theo cách đã chốt ở D4 (1 call, hoặc chia đoạn); validator lọc; lưu trong KB.

**Đạt được gì:** khi đủ bằng chứng, biết câu nào ai nói, nói với ai, 老板 / 她 trong câu chỉ ai. Không đủ bằng chứng thì để trống, không đoán.

## Checklist

### Dữ liệu
- [ ] Validator: id câu phải có trong transcript; `speaker_id` / `addressee_ids` / `entity_id` phải là nhân vật có trong KB; confidence 0..1; câu không có entry là hợp lệ (§6.7, §10.4).
- [ ] Không lưu entry toàn `null` (câu unknown thì không có entry) để KB gọn.
- [ ] Tăng `ANALYSIS_VERSION`.

### Prompt / cách gọi
- [ ] Theo D4: (a) thêm vào call hiện có; (b) call riêng theo đoạn ~200 câu, kèm danh sách nhân vật, ghép lại theo id.
- [ ] Bằng chứng §10.2: tự xưng, cách người khác gọi, lượt thoại, quan hệ, hô ngữ, câu trước/sau.
- [ ] Không dựa vào 他/她 (có thể là lỗi ASR); không đủ tín hiệu thì `null` + confidence thấp (§10.4).
- [ ] Nói rõ đây là suy luận từ chữ, không phải diarization (§10.1).

### Log (§26)
- [ ] `speaker_resolution_rate`, `high_confidence_speaker_rate` trong log `analysis_completed`.

## Không làm
- Chưa đưa vào prompt dịch (CI11).
- Không dùng audio / video.

## Test
- [ ] `segment_semantics` trỏ tới nhân vật không có → entry bị bỏ (§30.1).
- [ ] Id câu không có trong transcript → bỏ.
- [ ] D4 = (b): ghép kết quả nhiều đoạn đúng theo id, đoạn lỗi không làm hỏng đoạn khác.

## Đo
- [ ] `daitunhanxung`, ~20 câu có đáp án người nói: đúng / sai / null.
- [ ] Tỉ lệ sai trong nhóm confidence ≥ 0.85 và nhóm 0.60–0.84.
- [ ] Project 52: thời gian + token thêm.

## Nghiệm thu
- [ ] pytest pass.
- [ ] Nhóm confidence ≥ 0.85 đúng ≥ X% (X chốt theo số CI01, ghi vào đây trước khi đo).
- [ ] Project 52 không bị cắt output, thời gian thêm được ghi lại.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py
```

## Kết quả
_(chưa làm)_
