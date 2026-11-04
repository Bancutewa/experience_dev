# Tối ưu dữ liệu Studio — trạng thái triển khai

Cập nhật: 2026-11-04. Các thay đổi code bên dưới đã commit trong repo `tool-reup-video`.

## 1. GET chọn dữ liệu theo tab

FE gửi tên tab, backend quyết định các mảng cần trả. Đã thay query `fields` bằng `tab`.

| Request | Mảng segments trả về |
| --- | --- |
| `GET /api/projects/8/studio?tab=transcript` | `transcriptSegments` |
| `GET /api/projects/8/studio?tab=translate` | `translateSegments`, `dubSegments` |
| Tab khác hoặc không truyền `tab` | Giữ response đầy đủ |

`translate` là giao diện Dịch & lồng tiếng, nên cần cả mảng dịch và dub.

Các trường chung như project/revision, style, overrides, blur, logo và metadata giữ cách trả hiện có. Backend không tự tạo style fallback; FE dùng default hiện có khi chưa có style lưu.

Với `tab=transcript`:

- Có lời thoại: trả `transcriptSegments` chứa nội dung.
- Chưa có lời thoại: trả `transcriptSegments: []`.
- Không trả key `translateSegments` và `dubSegments`; FE giữ nguyên state của hai mảng này.

FE tải lại khi chuyển tab, không thêm cache hoặc bộ máy tải dữ liệu mới. Giữ hành vi tự mở tab Dịch qua metadata bản dịch hiện có.

Commit: `8a730f91` — `refactor(studio): select response data by tab`.

## 2. Kiểm tra revision trước khi ghi file

`save_draft` đọc revision hiện tại và đối chiếu `base_revision` trước mọi lệnh ghi/xóa manifest. Request sai revision trả `409`, không thay đổi các file hoặc document DB trong lần kiểm tra đó.

`revision` chỉ là số phiên bản hiện tại để phát hiện ghi đè dữ liệu cũ, không lưu lịch sử để khôi phục. Thay đổi này không tạo transaction chung giữa filesystem và database.

## 3. Bỏ PATCH lưu text dịch trùng vào subtitle

Trước đây, sửa một câu dịch kích hoạt PATCH bản dịch và PATCH subtitle chứa cùng text trong `translatedOverrides`.

Hiện tại:

- Sửa text lưu qua `translateSegments`; override thay đổi trong bộ nhớ không kích hoạt autosave subtitle.
- Autosave subtitle chỉ gửi style khi style thay đổi.
- Override đã lưu từ trước được đưa vào state bản dịch khi nạp, để lần lưu kế tiếp giữ các bản sửa cũ.
- Sau khi lưu bản dịch thành công, backend xóa map override cũ trong subtitle và giữ style. Dịch lại/import bản dịch cũng xóa override cũ để không che text mới.
- Các field/hàm override tương thích vẫn tồn tại; chưa xóa toàn bộ cơ chế override khỏi codebase.
- Transcript vẫn có luồng lưu riêng vào `transcript.json`, không lưu text trùng qua subtitle.

Commit cho mục 2–3: `7713f0a8` — `fix(studio): validate revision before writes and remove duplicate text autosave`.

## 4. PATCH chỉ trả kết quả lưu

```http
PATCH /api/projects/8/studio
```

Response thành công, ví dụ:

```json
{"status":"ok","revision":20}
```

Backend không gọi hàm tổng hợp document sau PATCH. FE giữ dữ liệu đang hiển thị, cập nhật thông tin vừa gửi trong bộ nhớ và revision được backend xác nhận.

Không GET lại sau PATCH thành công. Khi gặp `409`, FE vẫn GET revision mới và retry theo luồng hiện có. F5/chuyển tab vẫn tải qua GET.

PUT đổi chế độ vùng phụ đề vẫn trả document như trước vì cần nhận vùng blur do backend tính lại. Body PATCH và cách lưu dữ liệu không đổi trong mục tối ưu response này.

Commit: `fa3e824a` — `perf(studio): return only status and revision after draft saves`.

## 5. Những phần đã thống nhất giữ nguyên

- Sửa một câu vẫn gửi cả mảng segments tương ứng.
- Body vẫn kèm tracks, inspector và các cấu hình chung theo luồng hiện tại để tránh mất cấu hình khi backend lưu.
- Không thêm endpoint sửa từng câu, kiểu body cập nhật theo ID hoặc generic partial merge.
- Không gộp text dub với bản dịch: text dub còn dùng để nhận biết audio cần tạo lại.

Chi tiết quyết định: [patch-input-plan.md](./patch-input-plan.md). Tổng hợp vấn đề: [studio-data-issues.md](./studio-data-issues.md).

## File code chính

| File trong repo tool-reup-video | Thay đổi |
| --- | --- |
| `backend/app/api/projects_studio.py` | Chọn response GET theo tab; PATCH trả status/revision. |
| `backend/app/api/project_presenters.py` | Sao chép document trước khi lọc, tránh sửa trực tiếp JSON model. |
| `backend/app/application/studio_document.py` | Kiểm tra revision trước ghi file; dọn override cũ sau khi lưu bản dịch. |
| `backend/app/application/studio_operations.py` | Dọn override cũ sau dịch/import bản dịch. |
| `frontend/src/api/studio.ts`, `frontend/src/api/types.ts` | GET nhận tab; khai báo kết quả PATCH rút gọn. |
| `frontend/src/features/studio/StudioContext.tsx` | Tải theo tab, giữ mảng vắng mặt, autosave style riêng và cập nhật bản lưu cục bộ từ kết quả PATCH. |

## Kiểm chứng đã chạy

| Mốc | Kết quả |
| --- | --- |
| Chuyển sang tab | 44 test BE, 67 test FE pass; build FE qua. |
| Revision và bỏ lưu text trùng | 76 test BE, 120 test FE liên quan pass; build FE qua. |
| Response PATCH rút gọn | 73 test BE, 72 test FE liên quan pass; build FE qua. |

Ở mốc cuối, test bao gồm receipt không gọi hàm tổng hợp document, lưu nối tiếp dùng revision mới, giữ inspector giữa các lần lưu, không GET sau thành công và retry 409.
