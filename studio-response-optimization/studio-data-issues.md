# Các vấn đề dữ liệu Studio và kết quả xử lý

Cập nhật: 2026-11-04.

| Vấn đề | Trạng thái hiện tại |
| --- | --- |
| GET trả cả ba mảng dù chỉ mở một tab | Đã sửa: `tab=transcript` trả mảng lời thoại; `tab=translate` trả mảng dịch và dub. Dữ liệu chung giữ nguyên. |
| Sửa bản dịch tạo hai PATCH, lưu text trùng vào subtitle | Đã sửa: chỉ autosave text qua bản dịch; subtitle chỉ autosave style. Override trong bộ nhớ và hỗ trợ dữ liệu cũ vẫn còn. |
| Revision được kiểm tra sau khi ghi file | Đã sửa: kiểm tra trước mọi lệnh ghi/xóa manifest; sai revision trả 409. |
| PATCH trả lại toàn document | Đã sửa: chỉ trả `status` và `revision`; FE không GET lại sau lưu thành công. |
| Sửa một câu vẫn gửi nguyên mảng segments | Đã thống nhất giữ nguyên để tránh thêm logic cập nhật theo ID. |
| Body kèm tracks/inspector dù không sửa chúng | Giữ nguyên; backend hiện cần cấu hình chung khi dựng document để lưu. Chưa triển khai generic partial PATCH. |

Không gộp text dub và translate: khi sửa bản dịch, text dub cũ được dùng để phát hiện audio cần tạo lại. Hai giá trị có thể khác nhau có chủ đích.

## Cách lưu

Các file theo project nằm tại `<STORAGE_DIR>/projects/<project_id>/studio/`:

- `transcript.json`: mảng lời thoại gốc.
- `translate.json`: mảng bản dịch.
- `tts_manifest.json`: segment dub và thông tin audio.
- `subtitle.json`: style; map override từ dữ liệu cũ được dọn sau khi lưu bản dịch thành công.

GET tổng hợp JSON trong bộ nhớ rồi trả qua HTTP; PATCH hiện trả kết quả lưu rút gọn. `response_studio.json` và các file request/response lưu trong workspace là bản ghi riêng, không phải file endpoint tạo để gửi FE.

## Các commit code hoàn tất

- `8a730f91`: chọn dữ liệu GET bằng tab.
- `7713f0a8`: kiểm tra revision trước ghi file và bỏ PATCH text trùng.
- `fa3e824a`: response PATCH chỉ còn status/revision.

Xem [trạng thái triển khai](./implementation-plan.md) và [quyết định về PATCH](./patch-input-plan.md).
