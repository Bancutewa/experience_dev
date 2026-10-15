# TikTok download single qua TikHub — đã triển khai (cập nhật 2026-10-15)

- **Phạm vi:** **Download Single TikTok** (`analyze` + `start`). Luồng thêm video vào Project và ROI preview đi chung `download_platform_media`, nên cũng chạy qua TikHub.
- **Ngoài phạm vi:** TikTok không có liệt kê kênh trong catalog nên không có batch.
- **Commit:** `14d64f80` (nhánh `feat/aplly-tikhub-for-remove-cookies`).
- **Tài liệu liên quan:** Douyin [douyin_dowload_single.md](douyin_dowload_single.md) · quyết định từng nền tảng [xoa-luong-cookie.md](xoa-luong-cookie.md).
- Đường dẫn tính từ `tool-reup-video/backend/app/`.

---

## 1. Kiến trúc chung: `services/download/tikhub_platforms/`

Theo pattern TTS provider (`pipeline/tts_providers/`): base class + registry.

```
tikhub_platforms/
  __init__.py   @register_platform, platform_for(name)  (None khi không có TIKHUB_API_KEY)
  base.py       BaseTikHubPlatform(ABC) + TikHubUnavailableError
  douyin.py     DouyinTikHub
  tiktok.py     TikTokTikHub
```

**Mỗi nền tảng chỉ cài 3 hàm + `name` / `page_hosts`:**

| Hàm | Việc |
|---|---|
| `endpoint_for(url)` | Nhãn endpoint của URL. Dùng để chọn endpoint và ghép khoá giá |
| `request(client, url)` | Gọi SDK TikHub |
| `parse(response)` | Đọc response riêng của nền tảng, trả **dict dạng aweme** (dạng chung) hoặc `None` |

**`BaseTikHubPlatform` làm chung:**
- `cache_key` / `get_detail`: cache trong RAM, khoá `{name}:tikhub:<digest>`, TTL `platform_detail_cache_ttl(name)`.
- Map lỗi: `TikHubError` thành `TikHubUnavailableError`; 429 thành `rate_limited`.
- `pricing_key(url)`: `download.analyze.{name}.{endpoint_for(url)}`.
- `download(...)`:
  - Link không thuộc `page_hosts` là link CDN, tải thẳng.
  - Chọn link theo quality.
  - `_download_cdn`: yt-dlp tải link CDN, không cookie.
  - Dữ liệu cache hết hạn thì gọi lại 1 lần.

**Mapper dùng chung:** `domain/download/mappers/douyin.py` (`info_from_aweme`, `play_url_from_aweme`). Đọc dict dạng aweme để ra tiêu đề, thời lượng, ảnh bìa, danh sách chất lượng và link CDN.

**Chỗ gọi chỉ biết registry:**
- `services/download/analyze.py`: `platform_for(platform)` → `get_detail` → `info_from_aweme`.
- `services/download/platform_fetch.py`: `platform_for(name)` → `download(...)`.
- `application/download_billing.py` → `analyze_pricing_key`: `platform_for(detect_platform(url))` → `pricing_key(url)`.

**Thêm nền tảng mới:** 1 file trong `tikhub_platforms/` + 1 migration seed giá.

## 2. Endpoint TikTok

Code: `tikhub_platforms/tiktok.py`, class `TikTokTikHub`. Dùng **endpoint App V3**, giống cách Douyin tách 2 endpoint:

| Link | Ví dụ | Endpoint TikHub | Hàm SDK |
|---|---|---|---|
| Có ID | `https://www.tiktok.com/@user/video/7667921067926621461?is_from_webapp=1&sender_device=pc` | `GET /api/v1/tiktok/app/v3/fetch_one_video` | `client.tiktok_app_v3.fetch_one_video(aweme_id=...)` |
| Link chia sẻ rút gọn (copy từ app điện thoại) | `https://vt.tiktok.com/ZSgRJ8FfM/`, `vm.tiktok.com/...`, `tiktok.com/t/...` | `GET /api/v1/tiktok/app/v3/fetch_one_video_by_share_url` | `client.tiktok_app_v3.fetch_one_video_by_share_url(share_url=...)` |

- **Tách ID:** `tiktok_aweme_id(url)`, regex `/(?:video|photo|v)/(\d+)`, không gọi mạng.
- **`parse`:** lấy `data.aweme_detail`. **Đã là dạng aweme**, nên mapper Douyin đọc trực tiếp, không cần chuyển đổi.
- **`page_hosts = ("tiktok.com",)`:** link CDN (`tiktokcdn-us.com`, `tiktokv.us`) không thuộc `page_hosts`.
- **Lưu ý:** link `http://` thì endpoint share-url trả 400. Thực tế người dùng copy ra là `https://`, nên code không tự đổi.

### Đã test thật

| Lần gọi | Kết quả |
|---|---|
| `fetch_one_video_by_share_url("https://vt.tiktok.com/ZSgRJ8FfM/")` | 200, `data.aweme_detail` |
| `fetch_one_video(aweme_id="7667921067926621461")` | 200, **cùng các khoá** với bản share-url (cấp aweme và cấp video) |

Mapper Douyin chạy trên response này cho ra:
- Tiêu đề "FOCUS CAM | CÔNG DIỄN 1: HOÀNG DŨNG - LET ME GO…", 60.0 giây, 576×1024, ảnh bìa.
- 3 chất lượng: 1080p (13.1 MB), 720p (7.0 MB), 576p (5.6 MB), H.265 (`is_bytevc1 = 1`).

**Tải CDN** (đo 1 KB, không cookie):

| Link | Không header | Có Referer |
|---|---|---|
| `v16m.tiktokcdn-us.com` (mapper chọn link này) | ✅ 206 | ✅ 206 |
| `v45.tiktokcdn-us.com` | ✅ 206 | ✅ 206 |
| `api16-normal-useast5.tiktokv.us` | ✅ 206 | ✅ 206 |

- Không cần cookie, không cần Referer.
- Hạn link ngắn hơn bản Web: ước khoảng 7 giờ theo mã hex trong URL. Vẫn đủ dư cho analyze → start.

### Response App — trường dùng được

Đường dẫn: `data.aweme_detail`.

| Trường | Ví dụ | Dùng cho |
|---|---|---|
| `aweme_id` | `7667921067926621461` | id |
| `desc` | "FOCUS CAM \| …" | tiêu đề |
| `create_time` | `1785327003` | — |
| `video.duration` | `60033` (ms) | thời lượng |
| `video.width` / `height` | `576` / `1024` | kích thước bản mặc định |
| `video.origin_cover` / `cover` / `dynamic_cover` (`url_list`) | | ảnh bìa |
| `video.play_addr` / `play_addr_h264` / `download_addr` (`url_list`) | | link mặc định |
| **`video.bit_rate[]`** | 5 mục | **danh sách chất lượng** |
| ├ `gear_name`, `bit_rate`, `quality_type` | `adapt_lowest_1080_1` | format_id, tbr |
| ├ `is_bytevc1` | `1` | codec H.265 (mapper đọc `is_h265` hoặc `is_bytevc1`) |
| ├ `fps` | `23` | ⚠️ chữ thường; mapper đọc `FPS` nên fps hiển thị trống (không ảnh hưởng tải) |
| └ `play_addr.{width, height, data_size, url_list}` | `1080×1920`, `13107905` | kích thước, dung lượng, link CDN |

### Vì sao không dùng endpoint Web `tiktok/web/fetch_post_detail`

Bản đầu tiên (trước `14d64f80`) dùng endpoint này:
- **Chỉ nhận `itemId`.** Link rút gọn phải để server tự mở link, đi theo redirect để lấy ID.
- Response `data.itemInfo.itemStruct` kiểu **camelCase** (`bitrateInfo`, `PlayAddr.UrlList`), phải viết hàm chuyển sang dạng aweme (khoảng 50 dòng).
- CDN chỉ link **đầu tiên** của `UrlList` tải được, và **bắt buộc `Referer: https://www.tiktok.com/`**. Thiếu thì 403; các link còn lại đều 403.
- `fetch_post_detail_v2` còn bắt buộc gửi `Cookie: tt_chain_token=...`.

Bản App gọn hơn hẳn: không redirect, không chuyển đổi, không header, mọi link CDN đều dùng được.

## 3. Luồng xử lý

```
POST /analyze → extract_info_metadata
   tikhub = platform_for("tiktok") → TikTokTikHub
   aweme = tikhub.get_detail(url)       cache "tiktok:tikhub:<digest>" → miss → TikHub (mục 2) → parse → cache
   aweme None           → AppError("download_private_or_removed")
   info_from_aweme      → không có formats → AppError("download_format_unavailable")

POST /start → execute_download_job → download_platform_media
   tikhub.download(url, ...)            get_detail (từ cache) → play_url_from_aweme(quality)
                                         → _download_cdn: yt-dlp (handler TikTok: impersonate + network), không cookie
                                         → tải lỗi trên dữ liệu từ cache → invalidate → gọi lại 1 lần
```

- **Khi có key:** TikTok **không còn** dùng yt-dlp extractor TikTok, cookie hệ thống `storage/cookies/tiktok.txt`, hay Cookie Profile.
- **Không có key:** chạy luồng cũ (`generic()` = yt-dlp + cookie hệ thống).
- **TTL cache TikTok:** `platform_detail_cache_ttl("tiktok")`. Lần đọc đầu tạo một dòng `tiktok` trong bảng cài đặt proxy (mặc định 180 giây), có thể hiện ở trang admin Proxy.

## 4. Billing

| Link | Endpoint | Khoá giá | Seed (migration `0008`) |
|---|---|---|---|
| Có ID | `app/v3/fetch_one_video` | `download.analyze.tiktok.aweme_id` | `download_analyze`, `request`, 1, **0 credit** |
| Link rút gọn | `app/v3/fetch_one_video_by_share_url` | `download.analyze.tiktok.share_url` | `download_analyze`, `request`, 1, **0 credit** |

- Khoá chưa có giá hoặc bị tắt thì dùng `download.analyze`. Không có key thì cũng dùng `download.analyze`.
- Quote và claim dùng chung `analyze_pricing_key(db, url)`, giống Douyin.
- `download.media` không đổi.
- **DB local** từng có dòng `download.analyze.tiktok.item_id` (seed của bản `0008` cũ). Đã `UPDATE` đổi tên thành `...aweme_id`. Môi trường khác chạy migration lần đầu sẽ ra đúng tên.

## 5. Test

`tests/test_tikhub_platforms.py`, dùng dữ liệu TikTok mẫu viết thẳng trong file (`TIKTOK_RESPONSE`, link CDN giả):
- Link có ID gọi `fetch_one_video`; link rút gọn gọi `fetch_one_video_by_share_url`.
- Mapper ra 1080/720/576, dung lượng, H.265, link CDN theo chất lượng.
- Khoá giá `aweme_id` / `share_url`.
- `download` chọn đúng link 720p, ghi đè tiêu đề; cache hết hạn thì gọi lại 1 lần.
- Analyze TikTok đi TikHub, không chạy yt-dlp.

`tests/test_download_analyze_billing.py`: `test_quote_tiktok_uses_tiktok_keys`, `test_quote_without_tikhub_uses_download_analyze`.

## 6. Còn tồn tại

1. **Chưa test qua UI** với link TikTok thật. Mới test SDK, mapper và tải CDN bằng script.
2. **Lỗi analyze TikTok** hiện thông báo chung "Không thể tải video nguồn…" (502). `single.py` đoán mã lỗi bằng cách đọc chữ, nên mã `download_private_or_removed` bị mất.
3. Bản App **có thể** gặp chặn khu vực như Douyin App (reason 8). Chưa gặp với TikTok.
4. `fps` trong `bit_rate` bản App là chữ thường; mapper Douyin đọc `FPS`.
