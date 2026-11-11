# T08: Docs ops + nghiệm thu GĐ1

> Phụ thuộc: T04–T07.

## Checklist

### Docs
- [ ] `docs/ops/facebook-publishing.md` (mẫu: `docs/ops/google-oauth.md`): biến env, cách sinh key mã hoá, cài Meta App (link về 01), URL callback cần điền
- [ ] Export lại `docs/api/openapi.json` (`python -m scripts.export_openapi`), bỏ thay đổi không liên quan
- [ ] Tick checklist [02 §8](../02-lien-ket-facebook.md#8-checklist-phần-2)

### Nghiệm thu (bằng tài khoản Tester trong app)
- [ ] Liên kết mới → thấy đủ Page có quyền đăng
- [ ] Liên kết lại cùng tài khoản → không nhân đôi Page
- [ ] Liên kết tài khoản Facebook khác → cái cũ bị thay
- [ ] 2 user 4KStudio cùng liên kết 1 Page → user thứ 2 bị báo lỗi
- [ ] Huỷ liên kết → DB sạch, Facebook không còn hiện app
- [ ] DB không có token dạng rõ; log không có token
- [ ] Full suite BE + FE so với baseline: không fail thêm

## Xong khi
Mọi mục ✅, dừng cho user review + commit.
