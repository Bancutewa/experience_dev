# P00: Chuẩn bị

**Mục tiêu:** có nhánh sạch và biết trước test nào đang fail sẵn, để về sau không nhầm là regression.

## Checklist

- [x] Đứng trên nhánh `fix-translate-v2`, `git status` sạch (HEAD `7694cf00`)
- [x] Backend: chạy full suite, ghi số fail vào bảng baseline trong README → **36 failed + 2 errors**, không cái nào liên quan translate
  - Cần `POSTGRES_TEST_URL` trỏ cổng 5433 (lệnh trong README).
  - Danh sách fail lưu ở `scratchpad/be-baseline-failed.txt` để so sau mỗi task.
- [x] Chạy riêng các test translate hiện có → **74 passed** (đây là nhóm sẽ bị đụng nhiều nhất):
  ```bash
  .venv/Scripts/python -m pytest -q tests/test_llm_2pass_translate.py tests/test_translate_progress.py tests/test_translate_latency_diagnostics.py tests/test_localization_service.py tests/test_llm_provider.py tests/test_studio_translate_guard.py tests/test_studio_contract.py
  ```
- [x] Frontend: `npx vitest run` → 2 fail có sẵn `src/lib/seoCrawlFiles.test.ts` (CRLF)
- [x] Frontend: `npm run build` pass
- [x] Dev server chạy được: `localhost:5173` + backend `:8000` trả 200
- [x] Project để dịch thử ở các task sau: **project 30** (279 câu, id 1–279, 7 batch, provider local là Gemini `gemini-3.5-flash-lite`)

**✅ Xong 2026-10-01.**

## Xong khi

Bảng baseline trong README đã điền đủ.
