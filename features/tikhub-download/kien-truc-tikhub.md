# Kiến trúc `tikhub_platforms` (cập nhật 2026-10-16, commit `47a6aa95`)

Đường dẫn tính từ `tool-reup-video/backend/app/services/download/`. Pattern giống TTS provider: base class + registry.

```
tikhub_platforms/
  __init__.py     @register_platform, platform_for(name, url=None, db=None), TIKHUB_ONLY_PLATFORMS
  base.py         BaseTikHubPlatform + TikHubUnavailableError
  douyin.py · tiktok.py · xiaohongshu.py · kuaishou.py
```

## Nền tảng con khai báo

| | |
|---|---|
| `name`, `page_hosts` | Tên; domain trang. Link ngoài `page_hosts` = link CDN → tải thẳng |
| `endpoint_for(url)` | Nhãn endpoint (`aweme_id`, `share_url`, `video_note`, `photo_id`) |
| `request(client, url)` | Gọi SDK TikHub |
| `parse(response)` | → dict (aweme cho Douyin/TikTok, note cho Xiaohongshu, photo cho Kuaishou) hoặc `None` |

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
| Kuaishou | `info`, `_play` (format từ `streamManifest`, thumbnail `soundTrack`/`music`) |

## Chỗ gọi

- `analyze.py`: `platform_for(platform, url)` → `info`. Chạy trước mọi nhánh cũ.
- `platform_fetch.py`: `platform_for(name, url)` → `download`. `None` + nền tảng trong `TIKHUB_ONLY_PLATFORMS` → `AppError("download_platform_unavailable")`.
- `api/download/single.py` analyze: nền tảng trong `TIKHUB_ONLY_PLATFORMS` + `platform_for(..., url, db)` là `None` → 503 `download_platform_unavailable`, trước khi tạo analysis và claim quote.
- `application/download_billing.py` `analyze_pricing_key`: `platform_for(..., url, db)` → `pricing_key`, `None` → `download.analyze`.

## Công tắc theo endpoint

`platform_for` trả `None` khi không có `TIKHUB_API_KEY`, nền tảng không có reader, hoặc dòng giá của endpoint tắt/thiếu.

| Dòng giá | Luồng | Khoá giá |
|---|---|---|
| Bật | TikHub | `download.analyze.tikhub.…` |
| Tắt / thiếu | Cũ: XHS scraper proxy · Douyin `douyin_detail` → yt-dlp + cookie · TikTok yt-dlp + cookie | `download.analyze` |
| Tắt / thiếu, nền tảng trong `TIKHUB_ONLY_PLATFORMS` (Kuaishou) | Không có luồng cũ: 503 `download_platform_unavailable`, không chạy yt-dlp | — |

- Theo endpoint: tắt hẳn Douyin/TikTok/Kuaishou phải tắt cả 2 endpoint (`aweme_id`/`photo_id` lẫn `share_url`).
- `TIKHUB_ONLY_PLATFORMS` hiện chỉ có `kuaishou`. Task 2: thêm Douyin, TikTok để bỏ luồng cookie, fail giống nhau.
- Luồng cũ chỉ chạy khi còn cookie/identity ([xoa-luong-cookie.md](xoa-luong-cookie.md)).

## Giá (migration `0007_seed_tikhub_analyze_pricing`, 0 credit, bật)

`download.analyze.tikhub.` + `douyin.aweme_id` · `douyin.share_url` · `tiktok.aweme_id` · `tiktok.share_url` · `xiaohongshu.video_note` · `kuaishou.photo_id` · `kuaishou.share_url`

⚠️ Alembic không chạy lại `0007`: DB đã ở `0007` trước khi thêm dòng mới thì thiếu dòng đó → `platform_for` coi như tắt. Insert tay hoặc tách migration mới.

**Thêm nền tảng:** 1 file + import trong `__init__.py` + dòng giá trong migration. Nền tảng mới (chưa có trong app) còn cần: handler `pipeline/platforms/<name>.py`, danh sách `detect_platform` trong `pipeline/source.py`, catalog `services/download/platforms.py`, bỏ khỏi `COMING_SOON_PLATFORM_IDS` ở SPA.

Chi tiết từng nền tảng: [douyin](douyin/douyin_dowload_single.md) · [tiktok](tiktok/tiktok_dowload_single.md) · [xiaohongshu](xiaohongshu/xiaohongshu_dowload_single.md) · [kuaishou](kuaishou/kuaishou_dowload_single.md).
