# T15: Bỏ đăng Reels, mọi video đi `/videos`

> User chốt 2026-11-16. Xong, commit `69a13ea5`.

## Vì sao

- Meta (06/2025, áp dụng 09/2025): mọi video mới trên Facebook là reel, tab Video đổi thành tab Reels ([About Meta](https://about.fb.com/news/2025/06/making-it-easier-create-videos-facebook/)).
- Đăng thật 2026-11-16: video 196 s đăng qua `/{page-id}/videos` có link `facebook.com/reel/...`.
- `/video_reels` chỉ thêm giới hạn: 3–90 s, 9:16, ≥ 540×960, 30 bài / 24 h ([Reels Publishing](https://developers.facebook.com/docs/video-api/guides/reels-publishing)).
- Còn develop, chưa có bài hẹn giờ thật → không cần chuyển dữ liệu cũ.

## Đã làm

- `graph.py`: xoá `reels_start/upload/finish` (+ `_send_file`, `_oauth_header`).
- `publish.py`: xoá kiểm tra chuẩn Reels (`reels_problems`, `reels_spec_invalid`), nhánh Reel, `_upload_with_resume`.
- **Bỏ hẳn `post_type`** (user chốt): khỏi API tạo/sửa/trả về, model, và migration `202611160000_drop_publish_jobs_post_type.py` xoá cột.
- FE: bỏ chọn "Reels / Video thường", ô Tiêu đề luôn hiện + gợi ý "hiện ở tab Reels"; bỏ nhãn loại bài ở Lên lịch / Lịch sử; i18n vi/en.
- Docs: `docs/ops/facebook-publishing.md`, `docs/api/openapi.json` (sửa tay phần `post_type`, file đang cũ hơn code).

## Kết quả

- pytest Facebook 108 pass, alembic 13 pass; vitest publishing 47 pass, i18n 7 pass; `npm run build` pass.
- DB test dựng bằng `create_all` → đã `ALTER TABLE pytest_*.publish_jobs DROP COLUMN post_type` tay.
- **DB dev phải chạy migration** trước khi đăng bài.

## Nghiên cứu kèm (Graph API v27.0, 2026-11-16)

| Loại bài | API |
|---|---|
| Chữ / chữ + link | `POST /{page-id}/feed` (`message`, `link`) |
| Ảnh | `POST /{page-id}/photos` |
| Video | `POST graph-video.facebook.com/{page-id}/videos` |

- Upload video: hướng dẫn v27 dùng Resumable Upload (`/{app-id}/uploads` với **User token** → `fbuploader_video_file_chunk`). App giữ cách chia phần `upload_phase` start/transfer/finish — vẫn có trong reference v27, đang chạy ổn.
- Facebook nén lại video (đo 2026-11-16, gửi 2160×3840 / 16 Mbps): bản cao nhất 1080×1920 VP9 ~4,4 Mbps, audio 59 kbps.
- App chưa có bài chỉ chữ / ảnh — làm task riêng nếu cần.
