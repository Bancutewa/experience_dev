# T00: Chuẩn bị

**Mục tiêu:** nhánh sạch, biết trước test nào fail sẵn để không nhầm là regression.

## Checklist

- [x] Đứng trên `feat/facebook-page-publishing`, HEAD `a636a5b5`. `git status` **không sạch**: 3 file vá Windows có sẵn (xem README), để nguyên
- [x] BE: chạy full suite → **40 failed + 1 error**, danh sách lưu ở [`be-baseline-failed.txt`](be-baseline-failed.txt)
  ```bash
  POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider --basetemp=<scratchpad>/pt
  ```
- [x] FE: `npx vitest run` (kèm `NODE_OPTIONS=--no-experimental-webstorage`) → 5 fail có sẵn
- [x] FE: `npm run build` pass
- [x] DB dev ở head `202610290300`. Migration đăng nhập Facebook `202611100000` không còn file `.py` (chỉ sót `.pyc` trong `__pycache__`, alembic không đọc)
- [x] Dev server chạy: FE `:5173`, BE `:8000`

**✅ Xong 2026-11-11.**

## Xong khi
Bảng baseline trong README điền đủ 3 dòng.
