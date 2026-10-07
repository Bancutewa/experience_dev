# CI09: Backend: thuật ngữ tùy ngữ cảnh (老板, 老师, 姐姐, 师父…)

> Spec: §4.1, §6.6 (dạng đơn giản), §9.3, §9.5, §9.8, §12.3, §30.1, §30.3. Phụ thuộc: CI08. Size: M.

**Làm gì:** analyzer trả thêm `contextual_terms` (`source_forms`, `type`, `meaning`), validator nhận, mỗi batch nhận các term có mặt trong batch kèm luật §12.3.

**Đạt được gì:** term phụ thuộc người được nhắc không còn bị khóa một bản dịch. Model chọn ông chủ / bà chủ / sếp theo danh sách nhân vật; không rõ thì dùng cách trung tính, không đoán giới tính.

## Checklist

### Dữ liệu
- [ ] Dạng đơn giản theo §6.6: `{source_forms, type, meaning}` (vd `gender_sensitive_role`, `owner_or_boss`). **Không** làm rule engine `rendering_rules`.
- [ ] Validator CI02 mở rộng: term có trong cả `contextual_terms` và `fixed_terms` → bỏ khỏi `fixed_terms` (§30.1).
- [ ] Tăng `ANALYSIS_VERSION` → `"character-intelligence-v2"` (KB cũ tự hết hiệu lực).

### Prompt analyzer
- [ ] §9.3, §9.5, §9.8: term phụ thuộc giới tính / vai trò / ngữ cảnh vào `contextual_terms`; không map role-title trung tính thành dạng có giới tính khi chưa biết người được nhắc.

### Prompt dịch
- [ ] Mục Contextual terms: term + meaning, lọc theo `source_forms` có trong batch.
- [ ] Luật §12.3: không áp bản dịch cố định; chọn theo người được nhắc (giới tính, vai trò trong danh sách nhân vật); không rõ người → cách trung tính hợp ngữ cảnh.

## Không làm
- Chưa gán "老板 trong câu này chỉ ai" từng câu (CI10). Ở task này model tự chọn dựa trên danh sách nhân vật trong prompt; nhân vật chưa rõ giới tính thì dùng cách trung tính.
- Chưa validator (CI12).

## Test
- [ ] §30.3 ở mức prompt: 老板 có trong prompt với meaning, không có target cố định.
- [ ] Term trùng fixed / contextual → chỉ còn ở contextual.
- [ ] Đổi `ANALYSIS_VERSION` → cache miss (test CI06).

## Đo
- [ ] `daitunhanxung` #1, #27 (老板) ở cả 2 lần dịch.
- [ ] Project có 老板 là nam (tìm trong 44 / 46 / 52) → vẫn "ông chủ".
- [ ] Câu không rõ người được nhắc → không ép "ông" / "bà".

## Nghiệm thu
- [ ] pytest pass.
- [ ] `daitunhanxung` #1, #27 ra "chị chủ" / "bà chủ" ở 2/2 lần.
- [ ] Không có ca 老板 nam bị đổi thành "bà chủ".

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py tests/test_llm_2pass_translate.py
```

## Kết quả
_(chưa làm)_
