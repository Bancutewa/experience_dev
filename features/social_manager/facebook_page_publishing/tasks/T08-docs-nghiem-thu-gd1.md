# T08: Docs ops + nghiệm thu GĐ1

> Phụ thuộc: T04–T07.

## Checklist

### Docs
- [x] `docs/ops/facebook-publishing.md` (mẫu `docs/ops/google-oauth.md`): Meta App, env, mã hoá token bằng `JWT_SECRET`, URI, luồng + 7 route, luật K1–K3 + nick dùng chung, mã lỗi, lỗi thường gặp, bảo mật, smoke tay. Thêm link vào `docs/README.md`
- [x] `docs/api/openapi.json`: export đầy đủ đổi ~5.900 dòng vì file đã cũ so với code → **chỉ ghép** 6 path `/api/integrations/facebook*` + 2 schema body (`+304` dòng, không xoá gì)
- [x] Tick checklist [02 §8](../02-lien-ket-facebook.md#8-checklist-phần-2)

### Nghiệm thu (2026-11-12, tài khoản thật, app Development)
- [x] Liên kết mới → thấy đúng Page đã chọn có quyền đăng (T04/T07)
- [x] Liên kết lại cùng nick → không nhân đôi: connection id 6 và Page id 6 giữ nguyên, `updated_at` đổi
- [ ] Liên kết nick Facebook khác → cái cũ bị thay (K1): **chưa thử thật**, cần nick FB thứ 2 làm Tester. Có test tự động (`test_k1_other_account_replaces_old_and_revokes_it`)
- [x] 2 user 4KStudio cùng 1 Page → user thứ 2 bị báo `pages_taken` kèm email chủ đã che, vẫn chưa liên kết (T07, cách C)
- [x] Huỷ liên kết → DB sạch; lần liên kết sau Facebook hỏi quyền từ đầu (không còn "previously linked"). Nick dùng chung thì **không** thu hồi (đúng thiết kế)
- [x] DB không có token dạng rõ: mọi token bắt đầu `gAAAA` (Fernet), không chứa `EAA`. Log: chỉ 4 chỗ ghi log trong code Facebook, không chỗ nào ghi token (chỉ `kind`/`code`, confirmation code). Log chỉ ra console uvicorn; access log có `code`/`state` của callback (mã dùng 1 lần, giống luồng Google)
- [x] Full suite so với baseline: xem Kết quả

## Kết quả
- FE `vitest run`: **5 failed / 2104 passed**, đúng 5 fail baseline (Windows). `npm run build` pass
- BE `pytest -n auto`: 44 failed + 4 errors / 6554 passed. So với baseline có 9 cái lạ → chạy lại tuần tự 8 file đó: còn 4 fail = 2 `test_oauth.py` (baseline T04) + `test_studio_operations_api::test_create_translate_automation_plan_...` (có sẵn, ghi ở T03) + `test_alembic_migrations::test_second_upgrade_head...` do Windows hết port ("Address already in use"); chạy riêng `test_alembic_migrations.py` → **13 passed**. **Không có regression do GĐ1**

## Còn lại sau GĐ1
- K1 thử thật với nick Facebook thứ 2
- Mobile `/publishing` kiểm bằng DevTools (T07)
- Điền Deauthorize / Data Deletion URL khi có domain prod (T06)

## Xong khi
Mọi mục ✅ (trừ phần ghi rõ ở "Còn lại"), dừng cho user review + commit.
