# Douyin download single qua TikHub — đã triển khai (cập nhật 2026-10-15)

- **Phạm vi:** **Download Single Douyin** (`analyze` + `start`).
  - Luồng **thêm video vào Project** và **ROI preview** đi chung `download_platform_media`, nên cũng chạy qua TikHub.
  - Batch Douyin: chỉ phần **tải từng video** đi qua đây (tải thẳng link CDN). **Liệt kê kênh** vẫn dùng cookie.
- **SDK:** `tikhub` (`tikhub>=2.2,<3` trong `backend/requirements.txt`).
- **Ngoài phạm vi:**
  - Liệt kê kênh Douyin.
  - Xoá code cookie cũ (xem [xoa-luong-cookie.md](xoa-luong-cookie.md)).
- **Tài liệu liên quan:**
  - Kiến trúc chung + TikTok: [tiktok_dowload_single.md](tiktok_dowload_single.md).
  - Hiện trạng trước khi đổi: [luong-tai-hien-tai.md](luong-tai-hien-tai.md).
- Đường dẫn tính từ `tool-reup-video/backend/app/`.

## Commit (nhánh `feat/aplly-tikhub-for-remove-cookies`)

| Commit | Nội dung |
|---|---|
| `ffbe652d` | Lấy aweme Douyin qua TikHub khi có `TIKHUB_API_KEY` |
| `4b1ed20f` | Bỏ cookie ở bước tải file CDN |
| `a154ccd3` | Giá analyze Douyin theo endpoint TikHub (migration `0007`) |
| `ccc8a43d` | Khi có key: không quay về yt-dlp, báo lỗi rõ |
| `14d64f80` | Chuyển phần TikHub sang module `services/download/tikhub_platforms/` (Douyin thành `DouyinTikHub`), thêm TikTok, sửa lỗi batch CDN |

---

## 1. Bật / tắt

`core/config.py`:

```python
self.tikhub_api_key = os.getenv("TIKHUB_API_KEY", "").strip()
```

`platform_for("douyin")` (`services/download/tikhub_platforms/__init__.py:26`):
- **Có key:** trả `DouyinTikHub`. Analyze, download và billing đều đi **chỉ qua TikHub**.
- **Không có key:** trả `None`, chạy luồng cookie cũ trong `services/download/douyin_detail.py` (identity → shared_cookie → yt-dlp). Luồng này chưa xoá.

## 2. Endpoint dùng

Code: `services/download/tikhub_platforms/douyin.py`, class `DouyinTikHub`.

Dùng **endpoint Web** của TikHub. Chọn endpoint theo **dạng link** người dùng dán:

| Link | Ví dụ | Endpoint TikHub | Hàm SDK |
|---|---|---|---|
| Có sẵn `aweme_id` | `douyin.com/video/<id>`, `iesdouyin.com/share/video/<id>`, `...?modal_id=<id>` | `GET /api/v1/douyin/web/fetch_one_video` | `client.douyin_web.fetch_one_video(aweme_id=...)` |
| Link chia sẻ rút gọn | `https://v.douyin.com/rPDuJEntwQ8/` | `GET /api/v1/douyin/web/fetch_one_video_by_share_url` | `client.douyin_web.fetch_one_video_by_share_url(share_url=...)` |

- **Tách ID:** `aweme_id_from_url(url)` (`douyin.py:20`). Dùng regex `douyin.com/video/(\d+)` (qua `extract_video_id`), `/video/(\d+)`, `modal_id=(\d+)`. Không gọi mạng.
  - `douyin_detail.py` (luồng cũ) cũng import hàm này.
- **Chọn endpoint:**
  - `endpoint_for(url)` trả `"aweme_id"` / `"share_url"`. Billing dùng chính hàm này (mục 5).
  - `request(client, url)` gọi endpoint tương ứng.
- **Không hỗ trợ** dán dãy số `aweme_id` trần: `detect_platform` trả `None`, analyze báo `unsupported_platform`.

### Vì sao không dùng endpoint App

Endpoint App `douyin/app/v3/fetch_one_video_by_share_url` trả rỗng với video bị chặn khu vực vì bản quyền. Ví dụ video `7682668322202176804`, clip *Tom & Jerry*:

```json
"data": { "aweme_details": null, "filter_list": [{"aweme_id": "7682668322202176804", "reason": 8}] }
```

- Endpoint Web trả về đủ `aweme_detail` cho cùng video đó, và chất lượng cao hơn (theo docs: "画质比APP接口高").
- `app/v3/fetch_one_video_v3` (ghi "No copyright restrictions") cũng lấy được video này. **Không dùng.**
- ⚠️ **Lưu ý bản quyền:** endpoint Web trả cả video mà bản App bị chặn vì bản quyền khu vực. **Chưa báo owner.**
- ⚠️ **Tính tiền:** docs ghi video đã xoá hoặc bị giới hạn vẫn trả HTTP 200 kèm `filter_detail` và **vẫn tính tiền**.

### Response → dạng chung

- `parse(response)` (`douyin.py:43`) lấy `data.aweme_detail`. Đây là **aweme gốc của Douyin**, đúng dạng chung mà mapper đọc.
- **Mapper dùng chung:** `domain/download/mappers/douyin.py`. Tiktok cũng dùng.
  - `info_from_aweme`: tiêu đề, thời lượng, ảnh bìa, danh sách chất lượng.
  - `play_url_from_aweme`: link CDN theo chất lượng.

Đã đối chiếu trên response thật. Các trường mapper đọc đều có:

| Nhóm | Trường |
|---|---|
| Thông tin | `aweme_id`, `desc`, `duration`, `create_time` |
| Kích thước | `video.width`, `video.height`, `video.duration` |
| Link phát | `video.play_addr` / `play_addr_h264` / `play_addr_265` / `download_addr` (`url_list`) |
| Chất lượng | `video.bit_rate[]`: `gear_name`, `bit_rate`, `FPS`, `is_h265`, `play_addr.width/height/data_size/url_list` |
| Ảnh bìa | `video.dynamic_cover` / `origin_cover` / `cover` |

- `share_info.share_title` không có ở bản Web. Mapper lấy tiêu đề từ `desc` nên không ảnh hưởng.
- Bản Web trả nhiều mục `bit_rate` hơn: video thử có 20 mục so với 5 của bản App, gồm cả H.264 và H.265.

## 3. Luồng xử lý

```
POST /analyze ─► analyze_download_url
   ├─ billing: analyze_pricing_key(db, url) → claim quote                      (mục 5)
   └─ extract_info_metadata (services/download/analyze.py:41)
        tikhub = platform_for("douyin")  → DouyinTikHub
        ├─ aweme = tikhub.get_detail(url)            (tikhub_platforms/base.py:72)
        │     ├─ detail_cache.get("douyin:tikhub:<digest url>") → có thì trả luôn
        │     ├─ TikHub(api_key) → request() → endpoint theo mục 2
        │     ├─ TikHubError → TikHubUnavailableError(reason; 429 → "rate_limited")
        │     ├─ parse() None (bị lọc / đã xoá) → None
        │     └─ có → detail_cache.put(TTL platform_detail_cache_ttl("douyin")) → aweme
        ├─ aweme None                         → AppError("download_private_or_removed")
        ├─ info_from_aweme → không có formats → AppError("download_format_unavailable")
        └─ return info

POST /start ─► start_download → thread execute_download_job
   └─ download_platform_media (services/download/platform_fetch.py:39)
        tikhub = platform_for("douyin")
        └─ tikhub.download(url, ...)                  (tikhub_platforms/base.py:110)
              ├─ link không thuộc page_hosts (douyin.com, iesdouyin.com) → link CDN batch → tải thẳng
              ├─ get_detail(url) (thường lấy từ cache, không gọi TikHub) → play_url_from_aweme(quality)
              ├─ không có play_url → AppError("download_private_or_removed")
              ├─ _download_cdn: yt-dlp tải link CDN (handler Douyin: Referer/Origin + impersonate, KHÔNG cookie)
              ├─ tải lỗi trên dữ liệu từ cache → invalidate → gọi TikHub lại 1 lần
              └─ meta.title = desc của video
```

### Cache

- Dùng `detail_cache` (RAM) chung với luồng cũ, khoá khác nhau:
  - TikHub: `douyin:tikhub:<digest>` (`BaseTikHubPlatform.cache_key`).
  - Luồng cookie cũ: `douyin:{identity|shared_cookie|user_cookie}:<digest>`. Mỗi chỗ gọi tự truyền `platform="douyin"`; mặc định `platform=""`.
- TTL: `platform_detail_cache_ttl("douyin")`, từ cài đặt admin, mặc định 180 giây, đặt 0 là tắt.
- Bình thường mỗi video tốn **1 request TikHub**: analyze gọi, start lấy lại từ cache. Đã kiểm chứng với project 98.
- Start gọi TikHub thêm 1 lần khi cache hết hạn, hoặc khi tải lỗi trên dữ liệu từ cache (link CDN hết hạn).
- Link rút gọn và link dài của cùng một video là **hai mục cache khác nhau**, vì khoá tính theo chuỗi URL.

### Tải file CDN không cần cookie

- `_download_cdn` (`base.py:170`) không gọi `_apply_cookies`.
- Đã đo: lấy 1 KB đầu từ `v5-dy-ov-experiment.zjcdn.com` và `v3-dy-o.zjcdn.com`. Không cookie, không Referer → `206 video/mp4`.
- Link CDN là link có chữ ký: mã ký và hạn dùng nằm sẵn trong URL.

### Không quay về yt-dlp

| Tình huống | Analyze | Start (job) |
|---|---|---|
| `TikHubError` (mạng, 4xx/5xx) | `TikHubUnavailableError` → 502 (429 → `download_rate_limited`) | Job fail |
| TikHub 200 nhưng không có `aweme_detail` (bị lọc, đã xoá) | `download_private_or_removed` | `download_private_or_removed` |
| Có aweme nhưng không có format (bài ảnh) | `download_format_unavailable` | — |

- **Analyze:** với Douyin, mọi lỗi `cookies_required` / `download_private_or_removed` đều hiện thông báo chung "Hệ thống đang gặp lỗi khi xử lý liên kết này…". Đây là quyết định owner 2026-10-09, `api/download/single.py:300`.
- **Start:** job fail, hiện thông báo theo mã lỗi, **hoàn credit**.

## 4. Thay đổi theo file

| File | Thay đổi |
|---|---|
| `core/config.py`, `backend/.env.example` | `TIKHUB_API_KEY` |
| `services/download/tikhub_platforms/__init__.py` | Registry `@register_platform`, `platform_for(name)` |
| `services/download/tikhub_platforms/base.py` | `BaseTikHubPlatform`: cache, map lỗi, `pricing_key`, `download`, `_download_cdn`, `is_page_url` |
| `services/download/tikhub_platforms/douyin.py` | `DouyinTikHub`, `aweme_id_from_url` |
| `services/download/analyze.py` | Nhánh `platform_for(...)`, không fallback, báo `AppError` |
| `services/download/platform_fetch.py` | Nhánh `platform_for(...)` → `tikhub.download(...)` |
| `services/download/detail_cache.py` | Tham số `platform` cho khoá cache (mặc định `""`) |
| `services/download/douyin_detail.py` | Chỉ còn luồng cookie cũ; khoá cache ghi rõ `platform="douyin"`; bỏ `_apply_cookies` trong `_attempt` |
| `application/download_billing.py` | `analyze_pricing_key` dùng registry |
| `api/download/single.py` | Claim analyze dùng `analyze_pricing_key(db, url)` |
| `migrations/versions/0007_seed_douyin_analyze_pricing.py` | Seed 2 dòng giá Douyin |

## 5. Billing

### Khoá giá analyze

`BaseTikHubPlatform.pricing_key(url)` = `download.analyze.{name}.{endpoint_for(url)}`:

| Link | Khoá giá | Seed (migration `0007`) |
|---|---|---|
| Douyin có `aweme_id` | `download.analyze.douyin.aweme_id` | `download_analyze`, `request`, 1, **0 credit** |
| Douyin link rút gọn | `download.analyze.douyin.share_url` | `download_analyze`, `request`, 1, **0 credit** |
| Không có key / nền tảng không qua TikHub | `download.analyze` (như cũ) | — |

`analyze_pricing_key(db, url)` (`application/download_billing.py:114`):
1. `platform_for(detect_platform(url))`. Trả `None` (không có key, hoặc nền tảng không qua TikHub, hoặc không có `db`) thì dùng `download.analyze`.
2. Lấy `tikhub.pricing_key(url)`.
3. `get_active_pricing(khoá)` báo `PricingNotFoundError` / `PricingDisabledError` → **dùng `download.analyze`**. Nhờ vậy:
   - Môi trường chưa chạy migration vẫn chạy được.
   - Admin tắt dòng Douyin cũng không chặn analyze.

### Quote và claim phải dùng cùng khoá

- **Quote** (`POST /api/billing/quote`, `operation_type=download_analyze`):
  - `resolve_download_quote` → `analyze_pricing_key(db, url)` (`download_billing.py:166`).
  - Số lượng = 1.
- **Claim** (`POST /api/download/analyze`):
  - `claim_download_quote(pricing_key=analyze_pricing_key(db, url))`.
  - Dùng **đúng URL người dùng gõ**, giống lúc quote.
  - `reserve_from_quote` kiểm tra `pricing_key` của quote phải khớp.
- **Lỗi khi analyze:** `release_download_charge` hoàn credit.

### Không đổi

- **`download.media`:** một khoá chung, tính theo phút. Lần gọi TikHub thứ 2 ở bước start (khi cache hết hạn) **không thu thêm credit**.
- **`download.channel_analyze`:** không đổi.
- **Project thêm video bằng URL:** tính theo dung lượng (`source.storage`).

### Admin

Trang Billing hiện các dòng `download.analyze.douyin.*` sau khi chạy migration. Đặt giá qua `PUT /api/admin/billing/pricing/{pricing_key}`.

## 6. Test

| File | Nội dung |
|---|---|
| `tests/test_tikhub_platforms.py` | Registry; Douyin `/video/`, `modal_id=`, link rút gọn → đúng endpoint; dữ liệu được cache; bị lọc → None; `TikHubError` → `TikHubUnavailableError`; khoá giá; tải CDN; link CDN batch bỏ qua TikHub; không có detail → `download_private_or_removed`; cache hết hạn → gọi lại 1 lần; analyze khi bật TikHub không chạy yt-dlp |
| `tests/test_platform_fetch.py` | Có key: Douyin / TikTok gọi `platform.download`, không đụng luồng cũ |
| `tests/test_download_analyze_billing.py` | Khoá giá Douyin / TikTok khi có key; không key → `download.analyze`; khoá bị tắt → `download.analyze`; analyze Douyin giá 3 credit trừ đúng 3 |
| `tests/test_billing_pricing.py`, `tests/pricing_seed.py` | Seed `0007`, `0008` |

**Kết quả** nhóm test liên quan (cần `POSTGRES_TEST_URL` cổng 5433): **490 passed, 2 failed**. Hai test fail là lỗi có từ trước, không liên quan:
- `test_douyin_proxy_failover::test_source_download_surfaces_an_unopened_short_link`: test gọi hàm theo chữ ký cũ.
- `test_source::test_probe_media_timeout_is_invalid_upload`: `WinError 193` trên Windows.

**Test thật:**
- **Project 98:** link `https://v.douyin.com/rPDuJEntwQ8/`, 720p. 1 request TikHub, tải khoảng 26 MB, upload S3 ok.
- **Download Single:** user đã test, thành công.

## 7. Còn tồn tại

1. **Chưa xoá luồng cookie cũ** (`douyin_detail.py`, nhóm A trong `xoa-luong-cookie.md`). Không có key thì code cũ vẫn chạy.
2. **Liệt kê kênh / batch Douyin** vẫn dùng `DouyinAPIClient` + Cookie Profile.
3. **Bản quyền:** endpoint Web trả cả video bị chặn khu vực. Chờ owner quyết.
4. **Domain:**
   - Base URL mặc định của SDK là `https://api.tikhub.io`.
   - Server đặt tại Trung Quốc đại lục phải dùng `https://api.tikhub.dev`, qua tham số `base_url`. Code hiện chưa cấu hình được.
5. **Lỗi analyze:** `single.py` đoán mã lỗi bằng cách đọc chữ trong thông báo (`classify_download_error`), nên mã cụ thể của `AppError` bị mất. Với Douyin không sao, vì owner đã chốt thông báo chung.

## 8. Triển khai

- Thêm `TIKHUB_API_KEY=...` vào `backend/.env` của từng môi trường.
- Restart backend.
- Chạy migration (`./scripts/migration.sh` / `alembic upgrade head`) để có các dòng giá `0007` / `0008`.
