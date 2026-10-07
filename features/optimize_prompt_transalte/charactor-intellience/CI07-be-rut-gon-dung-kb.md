# CI07: Backend: rút gọn câu lồng tiếng lấy tên / xưng hô từ KB

> Spec: §22–§23 (chỗ đang đọc `global_context`). Phụ thuộc: CI06, D2. Size: S.

**Làm gì:** `studio_shorten.load_shorten_context` (`studio_shorten.py:80`, đọc `global_context` ở `:108`) lấy summary, fixed terms, nhân vật và cặp xưng hô từ KB, đưa cho `duration_adapter` (`duration_adapter.py:95–108`).

**Đạt được gì:** rút gọn câu giữ đúng tên riêng và xưng hô như bước dịch, không phải gọi lại phân tích.

## Checklist
- [x] `load_shorten_context`: đọc `knowledge_base` trong output dịch → load KB → đưa summary, fixed terms (`{src, target}`), nhân vật + cặp xưng hô (dùng chung hàm render của CI05) vào context.
- [x] `duration_adapter`: guidance đọc context mới (thay key `tone_and_pronouns` / `glossary`).
- [x] Output dịch cũ không có `knowledge_base` → theo D2 (đọc `global_context` cũ, hoặc không context).
- [x] `translate_for_voice` (`translator.py:667`) gọi `adapt_segments` không truyền context → không đổi.

## Không làm
- Không đổi số call / billing của rút gọn (vẫn 1 call cho mọi dòng).

## Test
- [x] `tests/test_studio_shorten.py`: output có `knowledge_base` → context có tên + cặp xưng hô.
- [x] Output không có `knowledge_base` → hành vi theo D2.
- [x] Guidance của `duration_adapter.shorten_segments` có nhân vật + xưng hô (test này nằm trong `tests/test_studio_shorten.py`; `test_duration_adapter.py` không đổi).

## Nghiệm thu
- [x] pytest 2 file trên pass.
- [ ] Bấm rút gọn thật trên một project đã dịch bằng KB: prompt rút gọn (log debug) có nhân vật và cặp xưng hô; câu rút gọn giữ đúng tên.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_studio_shorten.py tests/test_studio_shorten_billing.py tests/test_duration_adapter.py
```

## Kết quả
**Code + test xong 2026-10-07. ⏸ Chờ user bấm rút gọn thật trên web.** Chưa commit. 279 test (nhóm translate + studio + shorten + migration) pass, app import được.

- Sửa `backend/app/application/studio_shorten.py`: `load_shorten_context` đọc `knowledge_base` + `target_language` trong output dịch, nạp hồ sơ từ DB (`knowledge_store.load_knowledge`), đưa vào context khoá `knowledge`; bỏ đọc `global_context`.
- Sửa `backend/app/pipeline/duration_adapter.py`: đoạn hướng dẫn "Video context" dựng bằng `render_knowledge_context` (cùng hàm bước dịch dùng): tóm tắt, thuật ngữ cố định (lọc theo `source_text` của các dòng), nhân vật, cách xưng hô. Import trễ (vòng import với `translator`).
- Hồ sơ không còn trong DB (transcript đã sửa, đã xoá) hoặc output dịch cũ không có `knowledge_base` → rút gọn tiếp không có hồ sơ, không lỗi.
- Test: sửa 2 test trong `test_studio_shorten.py`, thêm 2 test (không có hồ sơ; hồ sơ đã bị xoá).
- Không đổi số call hay billing của rút gọn (vẫn 1 call cho mọi dòng).

**Cho user thử trên web:** dịch 1 project (≥ 5 câu) rồi bấm rút gọn câu lồng tiếng; câu rút gọn nên giữ đúng tên và xưng hô như bản dịch.
