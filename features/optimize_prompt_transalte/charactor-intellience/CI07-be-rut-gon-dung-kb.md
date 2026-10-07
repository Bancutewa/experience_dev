# CI07: Backend: rút gọn câu lồng tiếng lấy tên / xưng hô từ KB

> Spec: §22–§23 (chỗ đang đọc `global_context`). Phụ thuộc: CI06, D2. Size: S.

**Làm gì:** `studio_shorten.load_shorten_context` (`studio_shorten.py:80`, đọc `global_context` ở `:108`) lấy summary, fixed terms, nhân vật và cặp xưng hô từ KB, đưa cho `duration_adapter` (`duration_adapter.py:95–108`).

**Đạt được gì:** rút gọn câu giữ đúng tên riêng và xưng hô như bước dịch, không phải gọi lại phân tích.

## Checklist
- [ ] `load_shorten_context`: đọc `knowledge_base` trong output dịch → load KB → đưa summary, fixed terms (`{src, target}`), nhân vật + cặp xưng hô (dùng chung hàm render của CI05) vào context.
- [ ] `duration_adapter`: guidance đọc context mới (thay key `tone_and_pronouns` / `glossary`).
- [ ] Output dịch cũ không có `knowledge_base` → theo D2 (đọc `global_context` cũ, hoặc không context).
- [ ] `translate_for_voice` (`translator.py:667`) gọi `adapt_segments` không truyền context → không đổi.

## Không làm
- Không đổi số call / billing của rút gọn (vẫn 1 call cho mọi dòng).

## Test
- [ ] `tests/test_studio_shorten.py`: output có `knowledge_base` → context có tên + cặp xưng hô.
- [ ] Output không có `knowledge_base` → hành vi theo D2.
- [ ] `tests/test_duration_adapter.py`: guidance có nhân vật + xưng hô.

## Nghiệm thu
- [ ] pytest 2 file trên pass.
- [ ] Bấm rút gọn thật trên một project đã dịch bằng KB: prompt rút gọn (log debug) có nhân vật và cặp xưng hô; câu rút gọn giữ đúng tên.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_studio_shorten.py tests/test_studio_shorten_billing.py tests/test_duration_adapter.py
```

## Kết quả
_(chưa làm)_
