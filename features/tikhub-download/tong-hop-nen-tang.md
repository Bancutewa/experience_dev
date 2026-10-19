# Tổng hợp TikHub theo nền tảng (2026-10-19, commit `8d0ff0a6`)

Chi tiết: [kien-truc-tikhub.md](kien-truc-tikhub.md) · [douyin](douyin/douyin_dowload_single.md) · [tiktok](tiktok/tiktok_dowload_single.md) · [xiaohongshu](xiaohongshu/xiaohongshu_dowload_single.md) ([batch](xiaohongshu/xiaohongshu_download_batch.md)) · [kuaishou](kuaishou/kuaishou_dowload_single.md).

Giá lấy từ `GET /api/v1/tikhub/user/get_endpoint_info?endpoint=<path>`. API này public, không cần key, không tốn tiền. Mọi endpoint bên dưới: USD/request, giới hạn 10 req/s, `self-operated`.

## API và giá TikHub

| Nền tảng | Tải đơn | $/req | Batch (liệt kê kênh) | $/trang | Bài/trang |
|---|---|---|---|---|---|
| Douyin | `douyin/web/fetch_one_video` (link có id) · `…/fetch_one_video_by_share_url` (`v.douyin.com`) | 0.001 | `douyin/app/v3/fetch_user_post_videos` (`sec_uid`) | 0.001 | Gửi `count` = số còn thiếu, TikHub trả ≤ `count` (mẫu: 7) |
| TikTok | `tiktok/app/v3/fetch_one_video` · `…/fetch_one_video_by_share_url` | 0.001 | `tiktok/app/v3/fetch_user_post_videos_v3` (`unique_id`) | 0.001 | Theo `count` (mẫu: 20) |
| Xiaohongshu | `xiaohongshu/app_v2/get_video_note_detail` (`note_id`) | **0.01** | `xiaohongshu/app_v2/get_user_posted_notes` (`user_id`) | **0.01** | ~20, gồm cả bài ảnh (mẫu: 12 video/22 bài) |
| Kuaishou | `kuaishou/app/fetch_one_video` (eID) · `…/fetch_one_video_by_url` (`v.kuaishou.com`) | 0.001 | `kuaishou/app/fetch_user_post_v2` (`user_id` số) | **0.01** | 20 |

## Chi phí một lần dùng

- **Tải đơn:** 1 request lúc analyze. Lúc start dùng lại cache detail nên thường không tốn thêm; cache hết hạn thì +1.
- **Batch:** số trang × giá trang. Tải từng video trong batch tốn 0, vì link CDN đã lưu sẵn lúc liệt kê.

| | Douyin | TikTok | Xiaohongshu | Kuaishou |
|---|---|---|---|---|
| Tải đơn | $0.001 | $0.001 | $0.01 | $0.001 |
| Batch 20 video | ≥ $0.001 | $0.001 | ~$0.02 | $0.01 |
| Batch 100 video | ≥ $0.005 (trang nhỏ → nhiều trang) | $0.005 | ~$0.09 (~9 trang) | $0.05 |

Mình thu theo khoá riêng: analyze `download.analyze.tikhub.<nt>.<endpoint>` (1 lần), batch `download.channel_analyze.tikhub.<nt>.batch` (theo **video**, `quantity = max_videos`), tải `download.media`. Dòng giá tắt hoặc thiếu = tắt TikHub cho endpoint đó.

## Xử lý riêng

### Douyin
- Tải đơn dùng **Web**, không dùng App: App trả `reason 8` (chặn bản quyền), Web trả đủ.
- Batch: link `/user/{sec_uid}`. TikHub tắt → quay về luồng cookie cũ (Douyin không nằm trong `TIKHUB_ONLY`).
- CDN `zjcdn.com` không cần cookie/Referer. Link `bit_rate` sống ~24 giờ (suy ra từ URL).

### TikTok
- Dùng **App V3**. Web cần Referer/cookie và trả camelCase.
- Batch: `tiktok.com/@username` dùng thẳng `unique_id`, không phải đổi sang `sec_uid`. Video ghim bị lặp → base bỏ trùng theo id.
- CDN không cần cookie. Link sống ~7 giờ (tải đơn) / ~24 giờ (list). TikHub tắt: tải đơn về yt-dlp + cookie, batch `channel_list_unsupported`.

### Xiaohongshu
- Tải đơn: `data.data` có cả bài gợi ý → chọn bài theo `note_id`. Bài ảnh → `media_type_unsupported`. Thumbnail lấy `share_info.image`. Format origin phải ffprobe 8 giây, quá 8 giây thì mất origin lần đó.
- Batch: chỉ nhận `xiaohongshu.com/user/profile/{24 hex}`. Phải kiểm tra trước khi gọi, vì `user_id` sai vẫn bị tính tiền. Chỉ lấy `type == "video"`; format lấy từ `stream` (không có origin).
- Cắt giữa trang thì `cursor_after` trả cursor của video cuối đã lấy (cursor = note id, đã kiểm chứng thật). Bài ghim thì giữ cursor của trang.
- CDN `rednotecdn.com` tĩnh, không ký. TikHub tắt: tải đơn về scraper, batch `channel_list_unsupported`.

### Kuaishou
- Tải đơn: link `/short-video/{eid}` hoặc `v.kuaishou.com`. Nằm trong `TIKHUB_ONLY`: TikHub tắt → 503 `download_platform_unavailable`, không có yt-dlp.
- Format: bỏ trùng theo URL, xếp theo kích thước (không tin `qualityType`). Toàn HEVC → transcode sang H.264.
- Thumbnail lấy `soundTrack`/`music`, vì ảnh bìa `.kpg` không đọc được.
- Batch: **nhập id trần** (`355602687`), vì endpoint chỉ nhận id số mà link profile chỉ chứa eID. Mọi chuỗi toàn chữ số đều được hiểu là Kuaishou (`detect_channel_platform`, `matchDownloadPlatform`).
- Phân trang `pcursor` tới `no_more`. Item lấy eID từ `share_info`.
- Link CDN `kwaicdn.com` có hạn: link 3 ngày tuổi trả 403.

## Chung

- FE: số video batch chọn theo mốc 20 / 40 / 60 / 100 / 200 (trang TikHub 20 bài), nên batch dừng đúng ranh giới trang.
- Test thật 2026-10-19: tải đơn cả 4 nền tảng chạy được, mỗi nền tảng 1 request. Batch Kuaishou 30 video = 2 request.

## Còn tồn tại

1. Kuaishou: trang có bài ảnh (bị bỏ) thì trang sau vẫn có thể bị cắt → "Tải thêm" sót video.
2. Hạn link CDN Kuaishou chưa đo chính xác. Batch bấm start muộn có thể lỗi 403.
3. Xiaohongshu: origin hay mất khi ffprobe quá 8 giây. Batch không có origin.
4. Douyin/TikTok App có thể bị chặn vì bản quyền (`reason 8`): chưa gặp với list.
5. `test_alembic_has_one_head` hardcode head `202610070000`, đã fail từ `develop`.
