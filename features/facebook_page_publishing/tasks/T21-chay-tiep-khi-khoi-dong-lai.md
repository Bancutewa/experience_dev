# T21: Đăng dở mà tắt server thì bật lại chạy tiếp

> Yêu cầu user 2026-11-17. Phụ thuộc: T20 (đọc từng đoạn từ kho). Thay Q4 (b) của [T10](T10-be-dang-ngay.md) cho job còn đang chạy.

## Đã chốt (user 2026-11-17)
- Sau `start`, lưu `upload_session_id` + offset vào DB. Khởi động lại: job `uploading` có session → gửi tiếp từ offset đã lưu, không `start` lại.
- Job `uploading` chưa có session (tắt trước khi Facebook trả lời `start`) → **chạy lại từ đầu** (Facebook chưa có gì).
- Job `processing` (đã finish, Facebook đang xử lý) → **chạy lại vòng hỏi trạng thái** (10 s, tối đa 30 phút) thay vì hỏi 1 lần rồi `failed`.
- Lỗi khi chạy tiếp (phiên hết hạn…) → đường lỗi Facebook sẵn có (`_fail_from_graph`): `failed` + hoàn credit. Không thêm nhánh riêng.
- Main chạy 1 process uvicorn (`Dockerfile`), như giả định của recovery hiện có.

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T21a | Thử phiên upload của Facebook (script, `published=false`) | log script | ✅ |
| T21b | BE: lưu session + offset, khởi động lại thì chạy tiếp | pytest | ✅ `ff109ad6` (migration gộp vào `202611110000`: `38f9c15f`) |
| T21c | Tài liệu + thử thật: tắt Main giữa lúc upload, bật lại | đăng thật | ✅ job 31 |

### T21a: Thử phiên upload (2026-11-17)

Script nguyên mẫu (không sửa app): Page OnlyYasuo, asset 228 (88.890.075 byte) đọc từ MinIO bằng `read_range`, đoạn 8 MB, finish `published=false`. Ghi nguyên câu trả lời JSON của Facebook (`FacebookGraphError` bỏ mất `error_subcode` / `error_data`).

| Câu hỏi | Kết quả |
|---|---|
| Q2: gửi lại đoạn Facebook đã nhận (offset trong DB chậm hơn thật) | `transfer [0, 8 MB)` khi Facebook đã ở `8388608` → **`200`, `{"start_offset": "8388608", "end_offset": "9388608"}`**. Không lỗi, Facebook trả offset đúng hiện tại. |
| Q3: hỏi phiên đang ở offset nào | **Không có.** `GET /{upload_session_id}` → `400` code `100` subcode `33`. `GET /{video_id}?fields=status` chỉ có `uploading_phase.status=in_progress`, không có số byte. |
| Q1: phiên còn dùng sau bao lâu không gửi gì | Gửi tiếp được sau **5 phút** và **~23 phút** (dừng thử ở đó, user 2026-11-17). |
| Video cuối có hỏng không (sau lần gửi lại ở Q2) | **Không.** finish `success`, `video_status=ready`, `length=253.351` (đúng 4:13). |

Kết luận: offset BE tự lưu là nguồn duy nhất. Lưu chậm hơn thật (tắt server sau khi Facebook nhận mà chưa kịp commit) không sao, vì Facebook trả lại offset đúng.

### T21b: BE
- Migration (gộp vào `202611110000`, user 2026-11-17: nhánh chưa vào `develop`; DB dev `stamp --purge 202611110000`): `publish_jobs` thêm `upload_session_id` (String, null), `upload_offset` (BigInteger, null). DB dev đã `migration.sh run`.
- `_upload_and_publish`: sau `start` lưu `remote_video_id` + `upload_session_id` + `upload_offset`; sau mỗi `transfer` lưu `upload_offset` = `start_offset` Facebook trả (1 commit / 64 MB). Job đã có session → bỏ `start`, `end = min(offset + 1, size)` để gửi tiếp (offset = size thì chỉ còn `finish`). `progress` không về 0.
- `run_job`: nhận cả `processing` → bỏ upload, hỏi trạng thái như thường. Kiểm video bị xoá chỉ khi còn `uploading`.
- `recover_interrupted_jobs`: mọi job `uploading` / `processing` → `start_job_background` lại; Page mất quyền / video bị xoá do `run_job` xử lý như cũ. Không còn sinh `error_code=interrupted`.
- `main.py`: recovery chạy **trước** `start_publish_scheduler`. Lượt đầu của scheduler chạy ngay lúc khởi động; để sau thì job vừa được scheduler nhận sẽ bị recovery mở thread thứ hai.
- Test (`test_facebook_publish.py`, thay 2 test Q4 b): lưu session + offset; restart mở lại mọi job active, credit vẫn giữ; chạy tiếp từ offset không gọi `start`, gửi đúng `[4, 10)`; offset = size chỉ `finish`; `processing` hỏi tiếp tới `published`; phiên hết hạn → `failed` `facebook_other` + hoàn.
- Còn khe nhỏ, không xử lý riêng: Facebook đã nhận `finish` nhưng Main tắt trước khi lưu `processing` → bật lại gọi `finish` lần nữa; nếu Facebook báo lỗi thì `failed` + hoàn credit dù video vẫn được đăng.

### T21c: Tài liệu + thử thật
- Đăng thật 2026-11-17 (user tắt / bật Main):
  - Job 30 (88,9 MB): tắt ở 20 % và 60 % → chạy tiếp từ **0** vì cả 2 lần đều trong đoạn đầu 64 MiB (offset chỉ lưu khi Facebook trả lời trọn 1 đoạn; % trong log đếm byte đã đẩy vào kết nối, chưa phải byte Facebook xác nhận). User chốt giữ 64 MiB.
  - Job 31: tắt ở 90 % → `resuming upload at 67.1/88.9 MB`, không `start` lại, gửi đoạn cuối → `published`, cùng `upload_session_id`.
- `tool-reup-video/docs/ops/facebook-publishing.md` (mục khởi động lại), `03-tu-dong-dang-bai.md` §3.3, file này + `README.md`.
- Thử thật: đăng video 397 MB (project 34), tắt Main giữa lúc upload, bật lại → job chạy tiếp tới `published`, % không về 0.
