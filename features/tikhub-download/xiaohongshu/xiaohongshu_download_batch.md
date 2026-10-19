# Xiaohongshu download batch qua TikHub (cập nhật 2026-10-19, chưa commit)

Kiến trúc chung: [kien-truc-tikhub.md](../kien-truc-tikhub.md). Single: [xiaohongshu_dowload_single.md](xiaohongshu_dowload_single.md). Code: `tikhub_platforms/xiaohongshu.py` (hook kênh), `tikhub_platforms/base.py` (`list_videos`, `cursor_after`).

## Endpoint

`xiaohongshu_app_v2.get_user_posted_notes(user_id=..., cursor=...)` → khoá `download.channel_analyze.tikhub.xiaohongshu.batch`.

- Chỉ có 3 param `user_id` · `share_text` · `cursor`. **Không có `count`**: mỗi trang khoảng 20 bài, không chọn được.
- `user_id` sai vẫn trả 200 và **vẫn bị tính tiền** → `parse_channel_url` chặn trước, chỉ nhận `xiaohongshu.com/user/profile/{24 hex}`.
- Link kênh: `https://www.xiaohongshu.com/user/profile/<user_id>` (query `xsec_token` bỏ qua).

## Response

Đo 2 trang thật của user `61b46d790000000010008153`: [response_batch.json](response_batch.json) (trang 1) và [response_batch_cursor.json](response_batch_cursor.json) (cursor giữa trang).

| Trường (`data.data.`) | Dùng làm |
|---|---|
| `notes[]` | Trang 1: 22 bài = 2 bài ghim (`sticky: true`) + 20 bài mới nhất. Trang sau: 20 bài, **không lặp bài ghim** |
| `notes[].type` | `video` lấy · `normal` (bài ảnh) bỏ. Kênh mẫu: 12/22 là video |
| `notes[].cursor` | Bằng `id` |
| `has_more` | bool |
| `video_info_v2.media.stream.{h264,h265,…}[]` | Đủ link như endpoint single → **không gọi chi tiết từng bài** |
| `widgets_context.origin_video_key` | Có, nhưng batch bỏ (ffprobe từng bài quá chậm) |
| `images_list[0].url` · `user.nickname` · `create_time` | Thumbnail · tên kênh · thời điểm đăng (unix giây) |

Link stream `rednotecdn.com/stream/...mp4` tĩnh, không `sign`, giống single (`sign=` chỉ có ở ảnh/phụ đề).

## Cursor

- Trang đầu không gửi. Trang sau gửi `cursor` của bài cuối trang trước, kể cả khi đó là bài ảnh.
- Cursor của **một bài giữa trang** cũng đọc tiếp đúng ngay sau bài đó (gọi thật 2026-10-19: cursor bài #12 → trang mới bắt đầu ở bài #13).
- Một lần "Phân tích": `list_videos` lặp trang đến khi đủ `max_videos`, hoặc `has_more = false`, hoặc 5 trang liền không có video.
- "Tải thêm": API trả `next_cursor`, FE gửi lại (`DownloadBatch.tsx` `handleLoadMore`) và gộp video theo `id`.
- **Cắt giữa trang** (đủ `max_videos` mà trang còn video) → `next_cursor` = cursor của video cuối đã lấy (hook `cursor_after`), `has_more = True`. Không làm vậy thì "Tải thêm" mất phần video còn lại của trang. Douyin/TikTok không ghi đè hook, vì gửi được `count` nên hiếm khi bị cắt.

## Item lưu & tải

`id` · `url` `/explore/{id}` (không có `xsec_token`) · `formats` = mọi stream · `cdn_url` = stream cao nhất · `title` (`_note_title`) · `duration` · `created_at`. Lúc tải: `media_url_for_item` chọn stream gần `quality` nhất → base `download` tải thẳng link CDN, không gọi TikHub.

## Chi phí

- 1 trang = 1 lần TikHub tính tiền (ngang giá single). Kênh mẫu: 50 video ≈ 5 trang.
- Mình thu theo video (`quantity = max_videos`) → lời.
- Kênh nhiều bài ảnh tốn nhiều trang hơn. Chặn bằng giới hạn 5 trang rỗng liên tiếp có sẵn ở base.

## Đã sửa

| File | Đổi |
|---|---|
| `tikhub_platforms/xiaohongshu.py` | `channel_endpoint = "user_notes"` (chỉ đánh dấu có liệt kê kênh; khoá giá luôn kết thúc bằng `.batch`); hook `parse_channel_url`, `request_posts`, `parse_posts`, `channel_item`, `channel_title`, `cursor_after`; tách `_stream_formats` khỏi `_formats` |
| `tikhub_platforms/base.py` | Hook `cursor_after(raw)` (mặc định `None`); `list_videos` dùng nó khi cắt giữa trang |
| `services/download/platforms.py` | `ChannelMeta` cho xiaohongshu (`/user/profile/`, cap 200, mặc định 30). `channel_list` vẫn `False`, API tự bật khi TikHub đọc được |
| `migrations/versions/0007_tikhub_download.py` | Migration TikHub duy nhất (gộp 0007/0008/0009 cũ, 2026-10-19): cột `formats_json` + dòng giá analyze + dòng giá batch `download.channel_analyze.tikhub.{douyin,tiktok,xiaohongshu,kuaishou}.batch`, item, 0 credit, bật. Xiaohongshu tắt hoặc thiếu dòng → `channel_list_unsupported` (không có luồng cũ) |
| Test | `test_tikhub_channel_list.py` +6 hàm (9 case); `test_download_platforms.py`, `test_billing_pricing.py`, `pricing_seed.py` |

FE không sửa: đọc `url_example` / `path_hints` / `channel_list` từ `/platforms`.

## Triển khai

`./scripts/migration.sh` → restart backend → admin đặt giá dòng `…xiaohongshu.batch`.

## Còn tồn tại

1. `max_videos` dừng đúng ở một **video ghim** → "Tải thêm" bỏ sót phần còn lại của trang 1. Chưa thử cursor của bài ghim, vì bài ghim nằm lệch thứ tự thời gian (comment `ponytail:` trong `cursor_after`).
2. Link kênh rút gọn `xhslink` chưa nhận (`unsupported_platform`).
3. Batch không có format origin.
4. `test_xiaohongshu_platform.py`: 3 test fail sẵn từ commit Kuaishou (Xiaohongshu không còn ở cuối catalog). Dòng `row.channel is None` sẽ fail tiếp sau khi sửa 3 test đó.
5. Kênh có ít video hơn `max_videos`: chưa kiểm tra có hoàn credit phần thiếu không.
