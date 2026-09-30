# P0: Chuẩn bị

**Mục tiêu:** có nhánh sạch và biết trước test nào đang fail sẵn, để về sau không nhầm là regression.

## Checklist

- [x] Đứng trên nhánh `feat-drag-drop-subtitles-and-rm-logo-tab`, `git status` sạch (HEAD `2f41c4f0`)
- [x] Backend: chạy full suite, ghi số fail vào bảng baseline trong README → **50 failed + 68 errors**
  - Cần `POSTGRES_TEST_URL` trỏ cổng 5433 và cài `pytest-xdist` (chi tiết trong README).
  - Test nào nghi là regression thì chạy lại riêng nó trước khi kết luận.
- [x] Frontend: `npx vitest run` → 2 fail có sẵn `src/lib/seoCrawlFiles.test.ts` (CRLF)
- [x] Frontend: `npm run build` pass
- [x] Dev server chạy được: `localhost:5173` + backend `:8000` đang nghe
- [x] Project có logo chữ cũ để kiểm tra normalize ở P5: **project 18** (chữ "Text", góc trên-trái)

**✅ Xong 2026-09-30.**

## Xong khi

Bảng baseline trong README đã điền đủ 3 dòng.
