# PATCH Studio — quyết định và trạng thái hiện tại

Cập nhật: 2026-11-04. Tài liệu này thay thế đề xuất partial PATCH trước đó; không phải danh sách việc cần triển khai tiếp.

## Giữ nguyên request body

Dùng cùng endpoint `PATCH /api/projects/{id}/studio`.

- Sửa một câu vẫn gửi toàn mảng `transcriptSegments` hoặc `translateSegments` đã chỉnh sửa.
- Body vẫn có `base_revision`, `document` và các thông tin/cấu hình chung mà FE đang gửi.
- Schema có default cho `active_tool` và `active_asset_id`, nhưng không đồng nghĩa bỏ chúng sẽ luôn giữ được giá trị cũ.
- Manifest chỉ được cập nhật khi phần tương ứng có mặt. Document DB hiện được dựng lại từ payload, nên chưa thể tự ý bỏ tracks/inspector như một generic partial update.

Đã thống nhất không thêm endpoint sửa từng dòng, không thêm `segmentUpdates` và không triển khai generic merge để giảm kích thước request trong đợt này.

## Đã sửa

1. Backend kiểm tra `base_revision` trước ghi/xóa manifest. Revision sai trả `409`; không ghi file rồi mới báo conflict.
2. Sửa câu dịch không tạo PATCH thứ hai để lưu text vào subtitle. Autosave style vẫn riêng; override cũ được giữ nội dung khi nạp và dọn sau khi lưu bản dịch thành công.
3. PATCH thành công chỉ trả:

```json
{"status":"ok","revision":20}
```

FE nhận revision mới và cập nhật dữ liệu vừa gửi trong bộ nhớ. Không GET sau lưu thành công; GET khi F5/chuyển tab hoặc theo luồng xử lý conflict hiện có.

`tab` dùng để chọn dữ liệu GET. PATCH không còn trả mảng segments để lọc bằng tab. Không sử dụng query `fields` nữa.

## Các hành vi vẫn giữ

- Transcript lưu vào `studio/transcript.json`, không ghi text trùng vào subtitle.
- Gửi mảng là thay nguyên mảng, không tự merge theo ID.
- Guard không cho draft rỗng xóa bản dịch đã hoàn tất vẫn còn.
- `revision` là số phiên bản hiện tại, không phải lịch sử có thể khôi phục.
- DB và các file JSON chưa phải một transaction chung; việc đưa kiểm tra revision lên trước không thay đổi giới hạn này.
- PUT đổi chế độ vùng phụ đề vẫn trả document để FE nhận vùng blur mới do backend tính.

## Commit và kiểm chứng

- `7713f0a8`: revision trước ghi file và bỏ autosave text trùng.
- `fa3e824a`: response PATCH rút gọn.
- Kiểm chứng gần nhất: 73 test BE, 72 test FE liên quan pass; frontend build thành công. Test xác nhận lưu nối tiếp, giữ cấu hình cục bộ, không GET sau thành công và retry 409.

Chi tiết tổng thể: [implementation-plan.md](./implementation-plan.md).
