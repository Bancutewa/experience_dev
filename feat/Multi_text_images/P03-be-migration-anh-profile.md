# P3: Backend: script copy ảnh profile vào project cũ

> Plan: §5.6 (Tương thích ngược), chốt E. Phụ thuộc: P2 (dùng lại helper copy ở 2.4).

**Mục tiêu:** project tạo **trước** P2 đang trỏ thẳng vào key profile. Copy ảnh đó thành asset của từng project, để sửa hoặc xoá profile không còn ảnh hưởng tới chúng.

**File:** mới `backend/app/scripts/copy_profile_logos_to_projects.py`, test mới `backend/tests/test_copy_profile_logos_script.py`

Theo quy ước script bảo trì có sẵn (`app/scripts/reconcile_s3_assets.py`): chạy bằng `python -m`, **mặc định dry-run**, phải có `--apply` mới ghi.

## Checklist

### Script
- [ ] Tham số: `--project-id N` (một project) hoặc `--all-projects`; `--apply` (mặc định dry-run); `--limit`
- [ ] Duyệt project có `studio/logo.json` (`read_logo_regions`)
- [ ] Vùng `type == "image"` có `parse_profile_logo_id(imageFile) is not None`:
  - dry-run: chỉ ghi vào báo cáo;
  - `--apply`: gọi helper copy của P2 → ghi lại `imageFile`/`imageUrl` → `write_logo_regions`.
- [ ] Không đụng vùng chữ, vùng ảnh đã là asset của project, hay watermark
- [ ] **Chạy lại được nhiều lần**: vùng đã copy (không còn key profile) thì bỏ qua
- [ ] Project đã bị xoá hoặc profile không còn ảnh → ghi lỗi vào báo cáo, chạy tiếp project khác
- [ ] Báo cáo cuối: số project quét / số vùng cần copy / đã copy / lỗi (kèm id)
- [ ] Docstring đầu file ghi cách chạy, giống `reconcile_s3_assets.py`

### Test
- [ ] dry-run không ghi gì (logo.json và storage không đổi)
- [ ] `--apply`: vùng trỏ key legacy và key mới đều thành `s3:asset:{id}` của project
- [ ] chạy `--apply` lần 2 thì không copy thêm
- [ ] project có 1 vùng lỗi vẫn copy được các vùng khác

### Chạy
- [ ] Local: dry-run `--all-projects`, gửi báo cáo cho user
- [ ] ⏸ **Chờ user duyệt** rồi mới `--apply` (ghi dữ liệu thật)
- [ ] Sau khi mọi môi trường đã chạy `--apply`: việc xoá key legacy `…/logo` là **bước riêng**, hỏi user trước. Không nằm trong script này.

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_copy_profile_logos_script.py
.venv/Scripts/python -m app.scripts.copy_profile_logos_to_projects --all-projects   # dry-run
```

## Xong khi
Test pass. Dry-run local ra báo cáo đúng số project đang trỏ vào profile.
