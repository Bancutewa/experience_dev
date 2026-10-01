# P3: Backend: script copy ảnh profile vào project cũ — ❌ KHÔNG LÀM

> Quyết định của user 2026-09-30: **bỏ migration, bỏ luôn tương thích với key ảnh profile kiểu cũ.** Ưu tiên code đơn giản, dễ đọc.

## Vì sao không cần
- Project không hoạt động quá **24h** bị tự xoá (`PROJECT_RETENTION_HOURS=24`, `core/config.py`). Project cũ trỏ vào ảnh profile chỉ còn sống tối đa khoảng 24h sau khi deploy.
- Hỏng thì **không crash app**, người dùng tự sửa bằng cách upload lại ảnh.

## Hệ quả đã chấp nhận
| Đối tượng | Hệ quả | Cách người dùng sửa |
|---|---|---|
| Profile lưu trước thay đổi, có ảnh (key `studio-profiles/{id}/logo`) | Xem trước ảnh trong modal ra 404. Tạo project hoặc chọn profile trong Studio thì vùng ảnh bị bỏ (logo chữ vẫn có). | Upload lại ảnh vào project rồi lưu lại profile |
| Project còn sống, đang trỏ vào key profile cũ | Studio không hiện ảnh. Render báo lỗi "Logo image không tồn tại hoặc không thuộc project." (không ra video, không crash). | Xoá vùng ảnh đó hoặc upload lại ảnh |
| Object `studio-profiles/{id}/logo` trên storage | Không ai dùng, chỉ bị xoá khi xoá profile | — |

## Đã làm khi bỏ
- [x] Xoá `backend/app/scripts/copy_profile_logos_to_projects.py` và `backend/tests/test_copy_profile_logos_script.py`
- [x] Bỏ phần tương thích trong P2 (xem P2 "Đơn giản hoá sau quyết định bỏ P3")
