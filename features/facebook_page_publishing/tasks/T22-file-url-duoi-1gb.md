# T22: Video dưới 1 GiB đăng bằng `file_url`

> Yêu cầu user 2026-11-17. Phụ thuộc: T21. Đảo quyết định "bỏ `file_url`" của [T20](T20-stream-r2-len-facebook.md) cho video < 1 GiB.

## Đã chốt (user 2026-11-17)
- `size < 1 GiB` → `file_url` (link ký của kho). `≥ 1 GiB` → upload chia phần như T20/T21.
- Không fallback, không thử lại: `file_url` lỗi → `failed` + hoàn credit.
- Không có % → FE không hiện %. Ngưỡng là hằng số trong code (`FILE_URL_MAX_BYTES`), không thêm biến env. Không test `file_url` qua app trong dev (MinIO `localhost`, không mở tunnel).
- Main khởi động lại giữa lúc request `file_url` đang mở → **không bao giờ gửi lại** (Facebook vẫn tự tải và đăng). Đã có mã video → hỏi trạng thái; chưa có → tra `GET /{page}/videos` nhiều lần tới khi thấy (user 2026-11-18). Không dùng webhook (cần endpoint public).

## Thử trước khi code (2026-11-17, Page OnlyYasuo, `published=false`)
| Thử | Kết quả |
|---|---|
| `file_url` = archive.org `big_buck_bunny_720p_surround.mp4` (61,9 MB, 596 s) | `200 {"id"}` sau **8,0 s**, lúc đó `uploading_phase=complete` (request chờ Facebook tải xong). `processing_progress` = 0 suốt, `ready` sau 58 s, `length=596.48` |
| `file_url` link 404 | `400` sau 0,9 s: code `389`, subcode `1363057`, "Unable to fetch video file from URL.", `is_transient: false` |
| `GET /{page}/videos?fields=id,description,created_time` | Trả video đã công bố, mới nhất trước. Video `published=false` không có trong danh sách. `created_time` = lúc Facebook nhận request đầu (khớp `publish_jobs.created_at` của bài đăng ngay tới từng giây: job 27, 30, 31) |

## Đã làm
- `graph.py`: `page_video_from_url` (1 `POST`, timeout đọc 600 s), `page_recent_videos` (25 video mới nhất).
- `publish.py`:
  - `_upload_and_publish`: `< FILE_URL_MAX_BYTES` → `_publish_from_url`: `presign_get(storage_key, ASSET_S3_SIGNED_URL_TTL_SECONDS)` → `page_video_from_url` (không `_retry`) → lưu `remote_video_id`; `progress` để `null`.
  - `recover_interrupted_jobs`: job `uploading` không có session (= `file_url`): đã có `remote_video_id` (tắt giữa 2 commit) → `processing`; chưa có → vẫn `processing`, `remote_video_id=null`. Không gọi Facebook lúc khởi động.
  - `run_job` nhánh `processing` không có mã video → `_wait_for_posted_video`: mỗi `POLL_SECONDS` (10 s), tối đa `POLL_LIMIT_SECONDS` (30 phút), gọi `_find_posted_video`: cùng caption, `created_time ≥ created_at` (bỏ phần lẻ giây; luôn đúng cả với bài hẹn giờ vì Facebook không thể tạo video trước khi job tồn tại), chưa là `remote_video_id` của job nào. Lỗi tra = chưa thấy. Thấy → lưu `remote_video_id`, hỏi trạng thái như thường. Hết hạn → `failed` `facebook_timeout` + hoàn credit.
- FE `HistoryTab.tsx`: `uploading` + `progress=null` → thanh chạy không %, chữ "Đang gửi video lên Facebook."
- Test: pytest (`file_url` gửi đúng link ký, không `start`/`transfer`, `progress=null`; lỗi → `failed` + hoàn, gọi 1 lần; restart không gọi Facebook, không gửi lại; tra nhiều lần (lỗi tra → tra tiếp) tới khi thấy, bỏ qua caption khác / video cũ hơn job / video của job khác; không thấy → `facebook_timeout` + hoàn; đã có mã video → chỉ hỏi trạng thái), graph (POST `file_url`, lỗi 389 giữ message, list videos), vitest (thanh không %). Fixture `graph` đặt ngưỡng 0 để test cũ vẫn đi luồng chia phần.
- Tài liệu: `docs/ops/facebook-publishing.md`.

## Còn hở (không xử lý riêng)
- Main tắt trước khi kịp gửi request `file_url` → Facebook không có gì → 30 phút sau `failed` + hoàn, không tự đăng lại.
- Facebook đăng muộn hơn 30 phút sau lúc tra → job đã `failed` + hoàn nhưng video vẫn lên (giống `facebook_timeout` hiện có).
- Người dùng tự đăng (ngoài 4KStudio) video cùng caption lên Page sau khi tạo job → có thể nhận nhầm video đó.

## Xong khi
pytest + vitest pass; đăng thật `file_url` trên môi trường có R2 (dev không chạy được). User duyệt.
