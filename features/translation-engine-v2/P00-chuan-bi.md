# P00: Chuẩn bị

**Mục tiêu:** có nhánh sạch và biết trước test nào đang fail sẵn, để về sau không nhầm là regression.

## Checklist

- [ ] Đứng trên nhánh `fix-translate-v2`, `git status` sạch (HEAD `7694cf00`)
- [ ] Backend: chạy full suite, ghi số fail vào bảng baseline trong README
  - Cần `POSTGRES_TEST_URL` trỏ cổng 5433 (lệnh trong README).
  - Lưu danh sách fail vào `scratchpad/be-baseline-failed.txt` để so sau mỗi task.
- [ ] Chạy riêng các test translate hiện có, ghi kết quả (đây là nhóm sẽ bị đụng nhiều nhất):
  ```bash
  .venv/Scripts/python -m pytest -q tests/test_llm_2pass_translate.py tests/test_translate_progress.py tests/test_translate_latency_diagnostics.py tests/test_localization_service.py tests/test_llm_provider.py tests/test_studio_translate_guard.py tests/test_studio_contract.py
  ```
- [ ] Frontend: `npx vitest run`, ghi số fail có sẵn
- [ ] Frontend: `npm run build` pass
- [ ] Có 1 project Studio có transcript ~200+ câu (≥ 5 batch) để thử dịch thật ở các task sau, ghi lại project id: ____

## Xong khi

Bảng baseline trong README đã điền đủ 3 dòng.
