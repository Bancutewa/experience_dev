# Xiaohongshu download single qua TikHub (cập nhật 2026-10-16, commit `f79e119f`)

Kiến trúc chung + công tắc: [kien-truc-tikhub.md](../kien-truc-tikhub.md). Code: `tikhub_platforms/xiaohongshu.py`.

## Endpoint

`xiaohongshu_app_v2.get_video_note_detail(note_id=...)` — id lấy bằng `extract_xiaohongshu_note_id`. Một endpoint → khoá `download.analyze.tikhub.xiaohongshu.video_note`.

## Response

| Trường | Dùng làm |
|---|---|
| `data.data[]` | Mảng có cả bài gợi ý → chọn note `id == params.note_id` |
| `type` ≠ `video` | Báo `media_type_unsupported` |
| `title` (rỗng → dòng đầu `desc`) | Tiêu đề |
| `share_info.image` | Thumbnail |
| `video_info_v2.media.stream.{h264,h265,h266,av1}[]` | Formats (snake_case: `master_url`, `backup_urls`, `width`, `height`, `size`…) |
| `widgets_context` → `origin_video_key` | Origin `sns-video-bd.xhscdn.com/{key}` |

CDN `rednotecdn.com/stream/...mp4`: tĩnh, không cookie/Referer.

## Chất lượng ("trả gì hiển thị nấy")

h264-720 · h265-720 · h265-1080 (chỉ khi bài có 1080, `stream_type` 301) · origin (codec tuỳ bài, có thể 4K/GB, đo bằng ffprobe 8 giây).

## Ghi đè so với base

- `info`: formats từ stream + origin, thumbnail, `webpage_url` `/explore/{id}?xsec_token=…`.
- `_play`: `pick_xiaohongshu_format`.
- `_download_cdn`: link không đuôi (origin) → `ext="mp4"`.

Helper dùng lại từ scraper `services/download/xiaohongshu.py`.

## Tắt dòng giá

Về scraper cũ (httpx UA mobile qua proxy, không cookie), tính `download.analyze`.

## Test

- `test_tikhub_platforms.py`: 7 test `xiaohongshu` (chọn note, không có note, formats, bài ảnh, chọn stream theo chất lượng, đuôi origin, analyze không đọc trang note).
- `test_download_analyze_billing.py::test_disabled_tikhub_endpoint_takes_the_platform_own_path`.
- Thật: `6aa8cbdc…`, `6aaa1d6b…` có 1080; `6aa98236…` chỉ 720 + origin. Tải origin ra `.mp4` h264 1080×1920.

## Còn tồn tại

1. `pipeline/source.py` (project chạy) vẫn dùng scraper.
2. ffprobe origin đôi khi quá 8 giây → mất format origin lần đó.
3. ~~Batch Xiaohongshu chưa qua TikHub.~~ Đã làm: [xiaohongshu_download_batch.md](xiaohongshu_download_batch.md).
