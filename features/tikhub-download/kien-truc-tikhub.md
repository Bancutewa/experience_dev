# Kiến trúc `tikhub_platforms` (cập nhật 2026-10-16, commit `f79e119f`)

Đường dẫn tính từ `tool-reup-video/backend/app/services/download/`. Pattern giống TTS provider: base class + registry.

```
tikhub_platforms/
  __init__.py     @register_platform, platform_for(name, url=None, db=None)
  base.py         BaseTikHubPlatform + TikHubUnavailableError
  douyin.py · tiktok.py · xiaohongshu.py
```

## Nền tảng con khai báo

| | |
|---|---|
| `name`, `page_hosts` | Tên; domain trang. Link ngoài `page_hosts` = link CDN → tải thẳng |
| `endpoint_for(url)` | Nhãn endpoint (`aweme_id`, `share_url`, `video_note`) |
| `request(client, url)` | Gọi SDK TikHub |
| `parse(response)` | → dict (aweme cho Douyin/TikTok, note cho Xiaohongshu) hoặc `None` |

## Base làm sẵn

| | |
|---|---|
| `pricing_key(url)` | `download.analyze.tikhub.{name}.{endpoint}` |
| `endpoint_enabled(url, db)` | Công tắc: dòng giá tắt/thiếu → `False` |
| `get_detail(url)` | Cache RAM → TikHub → `parse` → cache. Lỗi SDK → `TikHubUnavailableError` (không fallback yt-dlp; 429 → `rate_limited`) |
| `info(url)` | Dict kiểu yt-dlp cho analyze (`info_from_aweme`) |
| `_play(url, quality)` | (link CDN, tiêu đề) |
| `download(...)` | Link CDN → tải thẳng. Link trang → `_play` → tải; lỗi trên cache → gọi TikHub lại 1 lần. Ghi đè tiêu đề bài |
| `_download_cdn(..., ext=None)` | yt-dlp, không cookie, file `{job}_{title}_{quality}`. `ext` cho link không đuôi (tránh `.unknown_video`) |

| Nền tảng | Ghi đè thêm |
|---|---|
| Douyin, TikTok | Không |
| Xiaohongshu | `info`, `_play`, `_download_cdn` (origin → `ext="mp4"`) |

## Chỗ gọi

- `analyze.py`: `platform_for(platform, url)` → `info`. Chạy trước mọi nhánh cũ.
- `platform_fetch.py`: `platform_for(name, url)` → `download`.
- `application/download_billing.py` `analyze_pricing_key`: `platform_for(..., url, db)` → `pricing_key`, `None` → `download.analyze`.

## Công tắc theo endpoint

`platform_for` trả `None` khi không có `TIKHUB_API_KEY`, nền tảng không có reader, hoặc dòng giá của endpoint tắt/thiếu.

| Dòng giá | Luồng | Khoá giá |
|---|---|---|
| Bật | TikHub | `download.analyze.tikhub.…` |
| Tắt / thiếu | Cũ: XHS scraper proxy · Douyin `douyin_detail` → yt-dlp + cookie · TikTok yt-dlp + cookie | `download.analyze` |

- Theo endpoint: tắt hẳn Douyin/TikTok phải tắt cả `aweme_id` lẫn `share_url`.
- Luồng cũ chỉ chạy khi còn cookie/identity ([xoa-luong-cookie.md](xoa-luong-cookie.md)).

## Giá (migration `0007_seed_tikhub_analyze_pricing`, 0 credit, bật)

`download.analyze.tikhub.` + `douyin.aweme_id` · `douyin.share_url` · `tiktok.aweme_id` · `tiktok.share_url` · `xiaohongshu.video_note`

**Thêm nền tảng:** 1 file + import trong `__init__.py` + dòng giá trong migration.

Chi tiết từng nền tảng: [douyin](douyin_dowload_single.md) · [tiktok](tiktok_dowload_single.md) · [xiaohongshu](xiaohongshu_dowload_single.md).
