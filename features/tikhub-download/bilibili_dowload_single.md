# Bilibili download single qua TikHub — PLAN (chưa triển khai, 2026-10-15)

- **Phạm vi:** **Download Single Bilibili** (`analyze` + `start`). Luồng thêm video vào Project, ROI preview và **tải từng item của batch** đi chung `download_platform_media`, nên cũng chạy qua TikHub.
- **Endpoint dùng (chốt trước mắt):** chỉ `GET /api/v1/bilibili/web/fetch_video_play_info`.
- **Ngoài phạm vi:**
  - Liệt kê kênh Bilibili (`channel/bilibili.py`, `bilibili_api.py`): giữ nguyên, vốn chạy ẩn danh, không cần cookie.
  - Bangumi / phim (`/bangumi/play/ep…`, `ss…`): không hỗ trợ (giống hiện tại).
  - Xoá luồng proxy pool Bilibili cũ (mục 8, làm sau khi chốt mọi môi trường có key).
- **Tài liệu liên quan:** kiến trúc `tikhub_platforms` [tiktok_dowload_single.md](tiktok_dowload_single.md) mục 1 · quyết định từng nền tảng [xoa-luong-cookie.md](xoa-luong-cookie.md) mục 0.
- Đường dẫn tính từ `tool-reup-video/backend/app/`.

---

## 0. Bối cảnh

**Hiện tại** (`services/download/bilibili_detail.py`):
- Bilibili **không bắt buộc cookie**. Cookie Profile chỉ là tuỳ chọn.
- Vấn đề thật là **IP**: Bilibili trả 412 / mã risk-control cho bước lấy metadata từ IP bị gắn cờ (đã thử: `yt-dlp -F` từ IP local → 412). Nên yt-dlp *extract* đi qua **proxy pool Bilibili**, còn tải file đi thẳng IP server.
- Tải ≥720p bằng IP ẩn danh hay bị **cắt giữa chừng** → `pipeline/downloader.py` có thang hạ chất lượng (`_STREAM_CUT_MARKERS`, `quality_downgrades`).

**Chuyển sang TikHub:** bỏ phụ thuộc proxy pool Bilibili, bỏ đường cookie tuỳ chọn.

**Đánh đổi đã biết:** TikHub gọi Bilibili **ẩn danh** → **tối đa 480p** (mục 2). Chấp nhận trước mắt.

## 1. Khác Douyin / TikTok ở đâu

| | Douyin / TikTok | Bilibili |
|---|---|---|
| Response | `aweme_detail` → mapper `info_from_aweme` | playurl Bilibili (`dash`), **không phải aweme** |
| Luồng media | 1 link MP4 có cả tiếng | **DASH**: video và audio **tách riêng**, phải ghép bằng ffmpeg |
| Tiêu đề / ảnh bìa | Có trong response | **Không có** (mục 4) |
| Header CDN | Không cần | **Bắt buộc `Referer` + `User-Agent`** (mục 2) |
| Nhiều phần | Không | Video nhiều P (`?p=2`) — chưa đo |

Vì vậy **không dùng được** `BaseTikHubPlatform.download` (tải 1 link qua `play_url_from_aweme`) và `info_from_aweme`.

## 2. Endpoint `web/fetch_video_play_info`

| | |
|---|---|
| Endpoint | `GET /api/v1/bilibili/web/fetch_video_play_info?url=<link video>` |
| SDK | `client.bilibili_web.fetch_video_play_info(url=...)` |
| Response | `data` = playurl Bilibili (không bọc `code`): `quality`, `timelength` (ms), `accept_quality`, `dash.video[]`, `dash.audio[]`, `support_formats[]` |

### Đã test thật

`fetch_video_play_info(url="https://www.bilibili.com/video/BV1S5uKzzE4r")` (video gốc 4K) — 200, [response_fetch_video_play_info.json](response_fetch_video_play_info.json):
- `accept_quality` = `[120, 112, 80, 64, 32, 16]` (4K → 360P) nhưng **`dash.video` chỉ có `id` 32 (854×426) và 16 (640×320)**, mỗi mức 3 codec: `avc1` / `hev1` / `av01`. Video khác (`BV1S1H96oEt5`, gốc 1080p60) cũng chỉ 32/16 → **trần 480p**.
- `dash.audio`: 30216 / 30232 / 30280 (~75–83 kbps).
- Không có `title`, `pic`, `owner` (`view_info` = `null`).
- Host CDN: `upos-sz-mirrorcosov.bilivideo.com`, `upos-hz-mirrorakam.akamaized.net` (`backupUrl` là host còn lại).
- Tải 1 KB từ máy local (đo trên `BV1S1H96oEt5`): không header → 403; chỉ `Referer` → 403; **`Referer: https://www.bilibili.com/` + `User-Agent` trình duyệt → 206**. Cả 2 host như nhau.

**Đối chiếu `web/fetch_video_playurl(bv_id, cid)`** (cùng video 4K, [response_fetch_video_playurl.json](response_fetch_video_playurl.json)): cũng **chỉ 32/16**, giống hệt `play_info` (trường `quality` = 64 nhưng không có luồng 64). Phải biết trước `cid` và response bọc thêm `data.data` → không lợi gì hơn, không dùng.

### Còn phải đo (trước khi code)

1. Link `b23.tv/…` → endpoint có tự mở link rút gọn không.
2. Link nhiều P với `?p=2` → trả đúng P2 không.
3. Tải hết 1 video 480p (video + audio, ghép) từ máy local qua luồng `process_ie_result` → không bị cắt luồng, tốc độ ổn.

## 3. Thiết kế

**Ý chính:** `BilibiliTikHub.parse` trả **info dict dạng yt-dlp** (có `formats` video/audio tách riêng). Sau đó **dùng lại nguyên luồng yt-dlp hiện có**:
- Analyze: `domain/download/single.py` vốn đọc `formats` dạng yt-dlp (có cộng dung lượng audio) → không đổi.
- Download: `pipeline/downloader.py` vốn hỗ trợ info lấy sẵn (`resolved_info` → `ydl.process_ie_result`) → giữ chọn format theo chất lượng, ghép ffmpeg, thang hạ chất lượng, `max_filesize`, tải lại 1 lần khi info cache hết hạn.

Chỉ **đổi nguồn của info** (proxy pool yt-dlp → TikHub).

### 3.1 File / hàm sẽ sửa

| File | Thay đổi |
|---|---|
| `services/download/tikhub_platforms/bilibili.py` (mới) | `BilibiliTikHub`: `name = "bilibili"`, `page_hosts = ("bilibili.com", "b23.tv")`, `endpoint_for` (luôn `"url"`), `request` (gọi `fetch_video_play_info(url=)`), `parse` (mục 4). Override `info(url)` và `download(...)` |
| `tikhub_platforms/__init__.py` | import `BilibiliTikHub` |
| `tikhub_platforms/base.py` | Thêm `info(url)` mặc định = `info_from_aweme(self.get_detail(url), url)` (Douyin/TikTok không đổi hành vi) |
| `services/download/analyze.py` | Nhánh TikHub gọi `tikhub.info(url)` thay vì `get_detail` + `info_from_aweme` tại chỗ (giữ 2 lỗi `download_private_or_removed` / `download_format_unavailable`) |
| `pipeline/downloader.py` → `_resolve_bilibili` | Có key: lấy info từ `platform_for("bilibili").get_detail(url)` (cờ `from_cache` = cache hit), invalidate qua cache TikHub. Không key: giữ `extract_bilibili_info` như cũ |
| `BilibiliTikHub.download` | Gọi `pipeline.downloader.download(url, job_id, None, output_dir, quality=…, media_format=…, progress_hook=…, max_filesize_bytes=…)` — **không cookie** |
| `domain/download/mappers/bilibili.py` | Hàm map playurl → info yt-dlp (mục 4), test thuần |
| Migration `0009` | Seed giá `download.analyze.bilibili.url` (mục 6) |
| `tests/test_tikhub_platforms.py` | Test Bilibili (mục 7) |

Không đổi: `platform_fetch.py` (đã route theo `platform_for`), `download_billing.py` (đã dùng `pricing_key`), FE.

### 3.2 Phương án đã bỏ

- **Ép Bilibili về dạng aweme** để dùng `BaseTikHubPlatform.download`: aweme không có chỗ cho audio tách riêng; phải tự viết tải 2 luồng + ghép + thang hạ chất lượng — trùng với yt-dlp.
- **Chỉ đổi nguồn trong `bilibili_detail.extract_bilibili_info`**, không đăng ký registry: billing không lấy được giá theo endpoint, lệch pattern "1 file trong `tikhub_platforms/`".

## 4. Map response → info dict yt-dlp

| info yt-dlp | Lấy từ |
|---|---|
| `id` | BV tách từ URL (thêm `_p{n}` khi có `?p=`) |
| `title` | **Không có** → dùng BV (vd. `BV1S5uKzzE4r`) |
| `thumbnail` | **Không có** → để trống |
| `duration` | `dash.duration` (giây), hoặc `timelength / 1000` |
| `webpage_url`, `extractor = "BiliBili"` | URL gốc |
| `formats[]` video | `dash.video[]`: `format_id = "{id}-{codecid}"`, `url = baseUrl`, `ext = "mp4"`, `vcodec = codecs`, `acodec = "none"`, `width` / `height`, `fps = frameRate`, `tbr = bandwidth/1000`, `filesize_approx = bandwidth × duration / 8` |
| `formats[]` audio | `dash.audio[]` (+ `dash.flac.audio`, `dash.dolby.audio` nếu có): `ext = "m4a"`, `vcodec = "none"`, `acodec = codecs`, `abr = bandwidth/1000` |
| `formats[].http_headers` | `Referer: https://www.bilibili.com/` + `User-Agent` trình duyệt (bắt buộc, mục 2) |

- Chỉ giữ các field trên trong cache, không cache nguyên response.
- Không có `dash` mà có `durl` (video cũ): map `durl[0].url` thành 1 format có cả tiếng.
- Không có `formats` → `download_format_unavailable`. Response rỗng → `None` → `download_private_or_removed`.

## 5. Dạng link

| Link | Ví dụ |
|---|---|
| Có BV | `bilibili.com/video/BV1S5uKzzE4r`, `m.bilibili.com/video/BV…`, `?p=2` |
| Có AV | `bilibili.com/video/av170001` |
| Rút gọn | `b23.tv/xxxx` (chờ đo mục 2) |

Mọi dạng đều gửi nguyên URL vào `fetch_video_play_info(url=)`. Nếu `b23.tv` không được: tự đi theo redirect (1 request tới `b23.tv`, không cần cookie) rồi gửi URL đầy đủ.

## 6. Billing

| Khoá | Seed |
|---|---|
| `download.analyze.bilibili.url` | `download_analyze`, `request`, 1, **0 credit** (như Douyin/TikTok) |

Batch: mỗi item Bilibili tải = 1 lần gọi TikHub (item Bilibili không lưu `cdn_url`).

## 7. Test

`tests/test_tikhub_platforms.py`, dữ liệu mẫu rút từ [response_fetch_video_play_info.json](response_fetch_video_play_info.json) (thay link CDN giả):
- Gọi đúng `fetch_video_play_info(url=)`; khoá giá `download.analyze.bilibili.url`.
- Mapper: ra 480p/360p + audio, `acodec`/`vcodec` đúng, `http_headers` có `Referer` + `User-Agent`, tiêu đề = BV, chỉ có `durl` vẫn ra 1 format.
- Analyze Bilibili có key: đi TikHub, **không** gọi `extract_bilibili_info` / proxy pool.
- Download: `_resolve_bilibili` lấy info từ TikHub; tải lỗi trên info cache → invalidate, gọi lại 1 lần.
- Không key: luồng proxy pool cũ vẫn chạy (test hiện có giữ nguyên).

Sau đó test qua UI 1 lần với link thật (Single + 1 batch nhỏ 2–3 video).

## 8. Xoá được khi chốt mọi môi trường có key (làm sau)

| Thành phần | File |
|---|---|
| Extract qua proxy pool, `BilibiliBlockedError`, `classify_extract_failure`, `_BLOCK_MARKERS` | `services/download/bilibili_detail.py` |
| Nhánh không key của `_resolve_bilibili` | `pipeline/downloader.py` |
| Nhánh Bilibili trong `extract_info_metadata` | `services/download/analyze.py` |
| `bilibili_proxy_pool`, `bilibili_proxy_max_attempts`, dòng `bilibili` trong `download_proxies` | `services/download/proxy_pool.py` |

**Giữ:** thang hạ chất lượng khi cắt luồng, `platform_detail_cache_ttl("bilibili")` (TTL cache TikHub dùng), toàn bộ liệt kê kênh.

## 9. Thứ tự

1. Đo nốt mục 2 ("Còn phải đo").
2. Mapper `domain/download/mappers/bilibili.py` + test thuần.
3. `BilibiliTikHub` + hook `info()` ở base + `analyze.py`.
4. `_resolve_bilibili` đọc từ TikHub + `BilibiliTikHub.download`.
5. Migration `0009` seed giá.
6. Chạy `tests/test_tikhub_platforms.py`, `test_download_analyze_billing.py`, test Bilibili hiện có (theo baseline, chạy riêng từng test fail trước khi kết luận regression).
7. Test UI. Cập nhật `xoa-luong-cookie.md` mục 0/1 và file này.
8. (Sau) xoá luồng proxy pool — mục 8.

## 10. Câu hỏi cho owner

1. Tiêu đề hiện là mã BV, không có ảnh bìa — chấp nhận, hay gọi thêm 1 endpoint lấy tiêu đề (tốn gấp đôi)?
2. Khi có key, TikHub lỗi (4xx/5xx) thì **báo lỗi luôn** (như Douyin/TikTok) hay **quay về proxy pool** (Bilibili không cần cookie nên không vi phạm mục tiêu bỏ cookie)?
