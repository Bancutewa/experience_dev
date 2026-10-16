# Xoá luồng cookie cũ — phạm vi, phụ thuộc, thứ tự (2026-10-15)

Mục tiêu cuối: bỏ hết luồng cookie, mọi nền tảng lấy dữ liệu qua TikHub (`TIKHUB_API_KEY`).
Tài liệu này ghi **cái gì xoá được lúc nào** và **cái gì đang dùng chung**, để không xoá nhầm.

Hiện trạng: [luong-tai-hien-tai.md](luong-tai-hien-tai.md) · Douyin single: [douyin_dowload_single.md](douyin/douyin_dowload_single.md).
Đường dẫn tính từ `tool-reup-video/backend/`.

---

## 0. Đã làm (nhánh `feat/aplly-tikhub-for-remove-cookies`)

| Commit | Nội dung |
|---|---|
| `ffbe652d` | Douyin single lấy aweme qua TikHub khi có key (`fetch_douyin_aweme` → `_fetch_with_tikhub`) |
| `4b1ed20f` | Bỏ `_apply_cookies` ở bước tải CDN (`_attempt`). Đã đo: link CDN Douyin tải được không cookie, không Referer |
| `a154ccd3` | Giá analyze Douyin theo endpoint: `download.analyze.douyin.{aweme_id,share_url}` (migration `0007`) |
| (chưa commit) | Khi có key: analyze + download Douyin **không fallback yt-dlp**, báo lỗi `download_private_or_removed` / `download_format_unavailable` |

## 1. ⚠️ Lỗi phát hiện: batch Douyin tải bằng link CDN đi qua TikHub

- Batch lưu `cdn_url` của từng video lúc liệt kê kênh (`item_from_aweme` → `DownloadAnalysisItem.cdn_url`).
- Lúc tải, `execute_download_job` dùng `media_url_for_item` → **link CDN** (`douyinvod.com`, `zjcdn.com`), `platform="douyin"`.
- → `download_platform_media` → `download_douyin_single(cdn_url)` → `fetch_douyin_aweme(cdn_url)`.
- Khi có `TIKHUB_API_KEY`: `douyin_endpoint_for(cdn_url)` = `share_url` → gọi TikHub `fetch_one_video_by_share_url(share_url=<link CDN>)`.
  - TikHub lỗi → `DouyinBlockedError` → **job batch Douyin fail** (từ commit `ffbe652d`).
  - TikHub trả rỗng → trước đây rơi về yt-dlp tải thẳng CDN (chạy được); với thay đổi "không fallback" → **cũng fail**.
- Luồng cookie cũ không bị: không có aweme_id, không phải link rút gọn → trả None → yt-dlp tải thẳng link CDN.
- Hướng sửa (đơn giản): link không phải trang Douyin (không phải `douyin.com` / `iesdouyin.com` / `v.douyin.com`) thì **tải thẳng link CDN**, không lấy detail, không gọi TikHub. Link CDN không cần cookie (đã đo).
- Chưa đo TikHub trả gì với link CDN (tốn 1 request).

## 2. Xoá được ngay — chỉ phục vụ Douyin single (nhóm A)

Không phần nào khác gọi tới (đã grep `app/`, `mint_worker/`, `platform_contract/`).

| Thành phần | File | Ghi chú |
|---|---|---|
| Vòng strategy `identity` / `shared_cookie` / `user_cookie` trong `fetch_douyin_aweme` | `services/download/douyin_detail.py` | Thay bằng TikHub bắt buộc |
| `_fetch_with_cookie`, `_cookiefile_for_douyin`, `_managed_strategies`, `_safe_token`, `_traceback_only`, `_SHORT_LINK_UNRESOLVED`, `DouyinShortLinkUnresolved`, `resolve_douyin_play_url` (không ai gọi) | `douyin_detail.py` | |
| Tham số `cookies_path` của `fetch_douyin_aweme` / `resolve_douyin_play` / `download_douyin_single`, lời gọi kiểm tra `_apply_cookies({}, ...)` | `douyin_detail.py`, `platform_fetch.py`, `analyze.py` | |
| Nhánh Douyin không-key + fallback yt-dlp | `services/download/analyze.py` | |
| Fallback `generic()` cho Douyin | `services/download/platform_fetch.py` | Giữ đường tải thẳng link CDN (mục 1) |
| `fetch_aweme_detail` + `DouyinDetailOperation` | `services/identity/fetch/douyin.py`, `services/identity/operations/douyin_detail.py` | Chỉ `douyin_detail.py` gọi |

**Hệ quả:**

| Hệ quả | Mức | Xử lý |
|---|---|---|
| Mọi môi trường (local, dev VPS, prod) **bắt buộc có `TIKHUB_API_KEY`**, không có thì Douyin single báo lỗi | Báo lỗi, không crash | Thêm key vào `.env` từng môi trường trước khi deploy |
| Cài đặt admin "flow" của Douyin (`identity` / `shared_cookie`) không còn tác dụng với single | Không lỗi, chỉ vô nghĩa | Dọn ở nhóm B |
| Identity pool Douyin vẫn được mint worker tạo nhưng không ai dùng | Tốn tài nguyên | Dọn ở nhóm B |
| Test phải xoá/viết lại | — | Xem mục 4 |

## 3. CHƯA xoá được — đang dùng chung (nhóm B)

| Thành phần | Ai còn dùng | Điều kiện để xoá |
|---|---|---|
| `DouyinAPIClient`, `douyin_services/*` (ký a_bogus/X-Bogus, msToken), `load_cookies_from_netscape` | **Liệt kê kênh Douyin** (`channel/douyin.py`) | Batch Douyin chuyển sang TikHub `fetch_user_post_videos` |
| `douyin_proxy_pool`, `douyin_proxy_max_attempts`, `DOUYIN_PROXIES` / bảng `download_proxies` (Douyin) | Liệt kê kênh Douyin | Như trên |
| `batch_require_user_cookie=True` (Douyin), bắt buộc Cookie Profile ở `channel/analyze` | Batch Douyin | Như trên |
| `douyin_detail_cache_ttl()` (đọc từ cài đặt proxy admin) | **TikHub path đang dùng** làm TTL cache | Giữ, hoặc chuyển TTL sang config riêng |
| `download_semaphore` / `list_semaphore` Douyin (`services/douyin_rate_limit.py`) | Single + batch Douyin | TikHub có giới hạn riêng (10 RPS/endpoint) → xem lại khi batch xong |
| `CookieStore`, `COOKIE_REQUIRED_PLATFORMS` (mặc định `douyin,tiktok`), cron làm mới cookie bằng Playwright (`pipeline/cookies/*`, `scripts/refresh_cookies.py`, `requirements-cookies.txt`) | **TikTok** (yt-dlp + cookie hệ thống), các fallback yt-dlp | TikTok chuyển TikHub |
| `_apply_cookies` / `resolve_cookiefile_from_settings`, legacy `YT_COOKIES_FILE` / `YT_COOKIES_FROM_BROWSER` | yt-dlp của mọi nền tảng (`pipeline/downloader.py`, analyze, ROI preview `_resolve_cookies`) | Mọi nền tảng yt-dlp chuyển TikHub hoặc chấp nhận không cookie |
| Cookie Profile của user (`services/cookie_profiles.py`, `api/cookie_profiles.py`, model, FE `components/cookies/*`, chọn profile ở Single/Batch/AddSourceModal, `CookieRecoveryBanner`) | YouTube/Instagram/Facebook/X/Bilibili (tuỳ chọn), batch Douyin (bắt buộc), project source `owner_cookies_path` | Tất cả nền tảng không còn nhận cookie user |
| Identity pool, mint worker (`services/identity/*`, `mint_worker/`, `Dockerfile.mint-worker`, admin Identities/Platforms, migration `202610070000_download_identity_pool`) | Registry `identity_pool` cho **TikTok, Bilibili**; admin probe/mint | Không nền tảng nào còn dùng identity |
| `follows_admin_flow` / `resolve_cookie_profile_for_single` | Single analyze/start, ROI preview | Khi Cookie Profile bị bỏ |
| Cột `cookies_path` (`DownloadJob`, `DownloadBatch`, project source) | Mọi luồng tải | Bước cuối, cần migration xoá cột |
| Facebook | **TikHub không hỗ trợ** | Quyết định: giữ yt-dlp không cookie hay "coming soon" |

## 4. Test bị ảnh hưởng khi xoá nhóm A

| File | Việc cần làm |
|---|---|
| `tests/test_douyin_detail_identity_flow.py` (~30 test) | Xoá cả file (test vòng strategy) |
| `tests/test_identity_fetch_douyin.py` (~17 test) | Xoá cả file (cùng module identity fetch Douyin) |
| `tests/test_douyin_proxy_failover.py` | Xoá các test detail/fallback yt-dlp (`test_no_pool_calls_directly` … `test_source_download_surfaces_an_unopened_short_link`); giữ phần nào thuộc liệt kê kênh nếu có |
| `tests/test_douyin_analyze_qualities.py` | Giữ test mapper; viết lại `test_extract_info_metadata_*`, `test_fetch_douyin_aweme_resolves_short_link`, `test_download_douyin_*` theo TikHub (mock SDK) |
| `tests/test_platform_fetch.py` | Bỏ `test_douyin_without_a_detail_falls_back_to_generic` |
| `tests/test_douyin_detail_tikhub.py` | Bỏ phụ thuộc `_managed_strategies` trong `_install` |

## 5. Thứ tự đề xuất

1. Sửa lỗi mục 1 (batch Douyin tải thẳng link CDN).
2. Xoá nhóm A + test mục 4. Thêm `TIKHUB_API_KEY` vào mọi môi trường.
3. Batch/liệt kê kênh Douyin → TikHub `douyin/app/v3/fetch_user_post_videos` (hoặc web). Xoá `DouyinAPIClient`, proxy Douyin, `batch_require_user_cookie`.
4. TikTok → TikHub. Xoá `CookieStore`, cron, `COOKIE_REQUIRED_PLATFORMS`.
5. YouTube / Bilibili / Instagram / X / Xiaohongshu → TikHub (hoặc giữ yt-dlp không cookie). Facebook: quyết định riêng.
6. Bỏ Cookie Profile (BE + FE), identity pool, mint worker, admin Identities/Platforms.
7. Migration xoá cột `cookies_path` và bảng identity/cookie profile.
