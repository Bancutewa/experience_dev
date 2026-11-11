# T00: Chuẩn bị

**Mục tiêu:** nhánh sạch, biết trước test nào fail sẵn để không nhầm là regression.

## Checklist

- [ ] Đứng trên `feat/facebook-page-publishing`, `git status` sạch, ghi HEAD
- [ ] BE: chạy full suite, ghi số fail vào bảng baseline trong README, lưu danh sách fail ra scratchpad
  ```bash
  POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider
  ```
- [ ] FE: `npx vitest run` (kèm `NODE_OPTIONS=--no-experimental-webstorage`)
- [ ] FE: `npm run build`
- [ ] DB dev đang ở head migration (`alembic current`), không còn dấu vết migration đăng nhập Facebook `202611100000`
- [ ] Dev server chạy được: FE `:5173`, BE `:8000`

## Xong khi
Bảng baseline trong README điền đủ 3 dòng.
