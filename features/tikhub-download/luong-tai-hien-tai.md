claude --resume dbb30a1a-6b55-49bc-82ec-4d4631b6b63c
# Luồng tải video theo nền tảng — hiện trạng (2026-10-14)

Tài liệu nghiên cứu cho task: *"đổi download batch những nền tảng yêu cầu cookies sang TikHub; nền tảng không cần cookies thì giữ; cần cookies thì để coming soon → bỏ hết những thứ liên quan đến cookies"*.

Chỉ mô tả code hiện có trong `tool-reup-video`, chưa đề xuất thiết kế. Đường dẫn tính từ `tool-reup-video/backend/app/` nếu không ghi khác.

---

## 1. Tổng quan

```
                     ┌──────────── Download Single ────────────┐
URL video ──► POST /api/download/analyze ──► POST /api/download/start ──► thread execute_download_job
                                                                              │
                     ┌──────────── Download Batch ─────────────┐              ▼
URL kênh  ──► POST /api/download/channel/analyze ──► POST /api/download/batch/start
                (liệt kê video, lưu analysis_item)        │
                                                          ▼
                                     thread run_download_batch ──► execute_download_job (từng item)
                                                                              │
                                                                              ▼
                                                     download_platform_media (platform_fetch.py)
                                                       ├─ xiaohongshu → extractor riêng
                                                       ├─ douyin      → aweme detail (API ký) → fallback yt-dlp
                                                       └─ còn lại     → yt-dlp (pipeline/downloader.py)
```

- Mọi lần tải đều chạy trong **thread nền ở process Main** (`start_download_background`, `start_batch_background`), không qua compute worker hay RabbitMQ.
- Project "Thêm video từ URL" (`pipeline/source.py`) dùng chung `download_platform_media`, nên đổi chỗ này thì luồng nguồn video của project cũng đổi theo.
- Danh mục nền tảng gồm 8 cái, theo thứ tự hiển thị: douyin, tiktok, youtube, bilibili, facebook, x, instagram, xiaohongshu. Nguồn: `services/download/platforms.py` (`PLATFORM_ORDER`, `_CATALOG`).

## 2. Các endpoint (`api/download/`)

| Endpoint | File | Việc làm |
|---|---|---|
| `GET /platforms` | `channel.py` | Trả danh mục nền tảng: `single` / `channel_list` / `batch_queue` / `batch_require_user_cookie` |
| `POST /analyze` | `single.py:190` | Lấy metadata một video, không tải. Trừ credit theo quote `OP_ANALYZE` |
| `POST /start` | `single.py:394` | Tạo `DownloadJob` từ `analysis_id`/`analysis_item_id` rồi chạy thread |
| `POST /channel/analyze` | `channel.py:99` | Liệt kê video của kênh. Mỗi video thành một `DownloadAnalysisItem` |
| `POST /batch/start` | `batch.py:189` | Tạo `DownloadBatch` và các item. Một thread chạy lần lượt từng item |
| `GET /batch/{id}`, `POST /batch/{id}/cancel` | `batch.py` | Xem trạng thái / huỷ batch |
| `/{id}/status`, `/file`, `/poster`, `/thumbnail`, `/media-access` | `single.py`, `media.py` | Theo dõi job, phục vụ file |

Ràng buộc chung: `start` và `batch/start` **bắt buộc** có `analysis_id` hoặc `analysis_item_id`. Không cho truyền URL hay CDN trực tiếp (lỗi `cdn_url_rejected`).

## 3. Luồng Single

### 3.1 Analyze (`single.py:190`)
1. `detect_platform(url)` dò hostname qua registry `pipeline/platforms/*`. Không khớp thì trả `unsupported_platform`.
2. `resolve_cookie_profile_for_single(...)` (`services/download/cookies.py:132`):
   - Douyin đi theo **admin flow** (`follows_admin_flow`), nên **không dùng** cookie user.
   - Nền tảng khác: dùng profile user chọn. Nếu user không chọn thì **tự lấy** profile verified mới nhất của user cho đúng nền tảng (`_auto_pick_profile`).
3. Xiaohongshu: chuẩn hoá link rút gọn trước (`normalize_xiaohongshu_url`).
4. Claim quote → `extract_info_metadata(...)` (`services/download/analyze.py`):
   - **xiaohongshu**: `extract_xiaohongshu_info`, đọc trang note bản mobile, không dùng yt-dlp.
   - **douyin**: `fetch_douyin_aweme` (API ký) → `info_from_aweme`. Lỗi không phải chặn thì fallback yt-dlp.
   - **bilibili**: yt-dlp đi qua proxy pool Bilibili, cache lại cho bước download.
   - **còn lại**: `yt_dlp.extract_info(download=False)` kèm cookie lấy từ `resolve_cookiefile_from_settings`.
5. Lỗi:
   - Hoàn credit, xoá analysis.
   - `cookies_required` / `download_private_or_removed`:
     - Douyin trả 502 với thông báo chung (owner chốt 2026-10-09).
     - Các nền tảng khác (trừ XHS) trả **200 kèm "private hint"**, gợi ý user chọn Cookie Profile.

### 3.2 Start (`single.py:394`) → Execute (`services/download/execute.py:297`)
1. Kiểm tra quyền, đích lưu (library / project / folder), job trùng (`find_reusable_job`).
2. Resolve cookie như bước analyze, rồi ghi `job.cookies_path`.
3. Claim quote media → `start_download_background(job.id)` tạo daemon thread.
4. `execute_download_job`:
   - Nếu job tạo từ `analysis_item` thì `source_url = media_url_for_item(item)`: dùng **`cdn_url`** khi channel list đã lưu, không có thì dùng URL trang.
   - Douyin: lấy semaphore tải, **tối đa 2 job cùng lúc**. Hết chỗ thì fail `download_rate_limited`.
   - `download_platform_media(...)`, xem mục 5.
   - Xong thì `persist_download_media` (S3/local) → settle credit → thumbnail.

## 4. Luồng Batch (theo kênh)

### 4.1 Channel analyze (`api/download/channel.py:99`)
1. `detect_platform` → kiểm tra catalog `channel_list`. Không hỗ trợ thì trả `channel_list_unsupported`; FE đã có code này để hiện "coming soon".
2. Lấy adapter (`services/download/platforms.py:405`, `_CHANNEL_ADAPTERS`) → `parse_channel_url`.
3. Chọn cookie:
   - **`batch_require_user_cookie=True`**, hiện **chỉ Douyin**: bắt buộc `cookie_profile_id` của user. Không có thì trả 400 `cookies_required`, không fallback.
   - Các nền tảng khác: dùng profile user (chọn tay hoặc tự lấy). Không có thì dùng **cookie hệ thống / legacy** (`resolve_cookiefile_from_settings`). Không có nữa thì chạy không cookie.
4. Douyin: lấy semaphore list, **tối đa 1 request cùng lúc**.
5. Claim quote `OP_CHANNEL_ANALYZE` (số lượng = `max_videos`) → `adapter.list_videos(url, max_videos, cursor, cookiefile, cookie_source)`.
6. Tra trùng (`lookup_dedupe_map`) → `persist_channel_analysis`, mỗi video một `DownloadAnalysisItem` (có thể kèm `cdn_url`) → settle theo số video thực tế.
7. Response có `cookie_source` (`profile` / `system` / `none`) để FE hiển thị.

### 4.2 Batch start (`api/download/batch.py:189`)
1. Kiểm tra từng item. Một item lỗi thì từ chối cả batch. Claim quote media cho từng item.
2. **Resolve cookie một lần** theo nền tảng của item đầu tiên, bằng `resolve_cookie_profile_for_download`.
   - Lưu ý: batch **không** dùng `_for_single`, nên Douyin trong batch **vẫn dùng cookie user** (tự lấy được thì dùng) và **bỏ qua admin flow identity**.
3. Lưu `DownloadBatch.cookies_path` → `start_batch_background`.

### 4.3 Worker (`services/download/batch.py`)
- Một thread cho mỗi batch. Từng item tạo `DownloadJob`, rồi gọi `execute_download_job` như luồng Single.
- Chỉ **youtube, bilibili** được chạy song song (`_PARALLEL_PLATFORMS`, theo `download_batch_concurrency`). Douyin, TikTok và các nền tảng khác chạy tuần tự.
- Có huỷ (`request_batch_cancel`) và khôi phục batch mồ côi khi khởi động lại (`recover_orphaned_batches`).

## 5. Cách lấy video theo từng nền tảng

`services/download/platform_fetch.py` → `download_platform_media`:

| Nền tảng | Analyze (metadata) | Download | Liệt kê kênh (adapter) | Cookie đang dùng |
|---|---|---|---|---|
| **Douyin** | `fetch_douyin_aweme`: API ký (`DouyinAPIClient`, a_bogus) theo **admin flow** → fallback yt-dlp | `download_douyin_single` (CDN theo bit_rate) → trả None thì yt-dlp | `channel/douyin.py`: `DouyinAPIClient.get_user_post` ký, có proxy pool | **Single**: identity pool / shared cookie hệ thống (không dùng cookie user). **Batch**: **bắt buộc** Cookie Profile user |
| **TikTok** | yt-dlp + impersonate (curl_cffi) | yt-dlp + impersonate | ❌ không có | Cookie user (tuỳ chọn) → **cookie hệ thống** (vì nằm trong `COOKIE_REQUIRED_PLATFORMS`) |
| **YouTube** | yt-dlp + PO token provider | yt-dlp | `channel/youtube.py`: yt-dlp `extract_flat` | Cookie user hoặc legacy `YT_COOKIES_*` (tuỳ chọn) |
| **Bilibili** | yt-dlp qua **proxy pool Bilibili**, có cache | yt-dlp dùng lại info đã lấy | `channel/bilibili.py` + `bilibili_api.py`: dynamic feed / API trực tiếp | Cookie user (tuỳ chọn) |
| **Facebook** | yt-dlp | yt-dlp | `channel/facebook.py`: curl_cffi + GraphQL (Reels / Videos) | Tuỳ chọn. Trang public chạy được không cookie |
| **X** | yt-dlp | yt-dlp | ❌ | Tuỳ chọn (post public không cần) |
| **Instagram** | yt-dlp | yt-dlp | `channel/instagram.py`: curl_cffi (`clips/user`, `web_profile_info`) | Tuỳ chọn. Trang 1 public chạy được không cookie; **các trang sau thường cần login** |
| **Xiaohongshu** | `extract_xiaohongshu_info` (trang note mobile) | `download_xiaohongshu_single` | ❌ | **Không dùng cookie**, chỉ có proxy pool |

Bilibili và Xiaohongshu đi qua proxy pool. Douyin dùng thêm `DOUYIN_PROXIES` (`services/download/proxy_pool.py`).

## 6. Hệ thống cookie hiện có

### 6.1 Thứ tự ưu tiên khi resolve (`pipeline/cookies/resolve.py`)
1. **Cookie user**: file Netscape của Cookie Profile (`job.cookies_path`).
2. **Cookie hệ thống** `CookieStore[platform]` (`storage/cookies/`). Chỉ áp dụng cho nền tảng trong `COOKIE_REQUIRED_PLATFORMS`, **mặc định `douyin,tiktok`** (`core/config.py:263`).
3. **Legacy env**: `YT_COOKIES_FILE` / `YT_COOKIES_FROM_BROWSER`.
4. Không cookie.

### 6.2 Registry năng lực (`services/platforms/capabilities.py`)

| platform | user_cookie | shared_cookie | identity | proxy_pool | identity_pool |
|---|---|---|---|---|---|
| youtube | ✓ | | | | |
| tiktok | ✓ | ✓ | | | ✓ |
| douyin | ✓ | ✓ | ✓ | ✓ | ✓ |
| bilibili | ✓ | | | ✓ | ✓ |
| facebook | ✓ | | | | |
| x | ✓ | | | | |
| instagram | ✓ | | | | |
| xiaohongshu | | | | ✓ | |
| other | ✓ | | | | |

### 6.3 Admin flow / Identity pool (chỉ Douyin dùng trong luồng tải)
- `services/identity/flow.py`: admin đặt thứ tự strategy cho mỗi nền tảng, gồm `identity` (pool cookie khách) và `shared_cookie` (cookie hệ thống). Mặc định là `("shared_cookie",)`.
- `fetch_douyin_aweme` thử lần lượt từng strategy. Strategy cuối cùng cũng không phục vụ được thì báo `DouyinBlockedError`.
- Cookie khách do **mint worker** tạo (`mint_worker/`, CloakBrowser), quản lý ở admin **Identities**. TikTok và Bilibili có identity pool, nhưng luồng tải chưa dùng strategy `identity` cho hai nền tảng này.

### 6.4 Mọi nơi đang có cookie (phạm vi nếu "bỏ hết cookies")

**Backend**
- `services/download/cookies.py`, `pipeline/cookies/*`: resolve, store, cron làm mới cookie bằng Playwright, Netscape.
- `services/cookie_profiles.py`, `api/cookie_profiles.py`, `models/cookie_profile.py`: Cookie Manager của user.
- `services/identity/*`, `models/download_identity*.py`, `api/admin/identities.py`, `api/admin/platforms.py`: identity pool, ký request, probe, mint.
- `mint_worker/`, `Dockerfile.mint-worker`, `docker-compose.mint-worker.yml`.
- `scripts/refresh_cookies.py`, `scripts/cookie-cron.sh`, `requirements-cookies.txt`.
- Các cột `cookies_path` trên `DownloadJob`, `DownloadBatch` và project source.

**Frontend**
- `pages/DownloadBatch.tsx`: chọn Cookie Profile, `batch_require_user_cookie`, `CookieRecoveryBanner`.
- `pages/DownloadSingle.tsx`, `components/projects/AddSourceModal.tsx`: chọn profile.
- `components/cookies/*`, `api/cookieProfiles.ts`: Cookie Manager.
- Admin: Identities, Platforms.

## 7. Ghi chú liên quan tới task TikHub

- "Nền tảng cần cookies" trong code hiện có **ba mức**:
  1. **Bắt buộc cookie user cho batch**: chỉ Douyin (`batch_require_user_cookie`).
  2. **Cookie hệ thống bật mặc định**: Douyin, TikTok (`COOKIE_REQUIRED_PLATFORMS`).
  3. **Cookie tuỳ chọn** (public chạy được không cookie): YouTube, Bilibili, Facebook, X, Instagram. Riêng Instagram, các trang sau của liệt kê posts thường cần login.
  4. Xiaohongshu không dùng cookie.
- Trong batch, chỉ 5 nền tảng có liệt kê kênh: Douyin, YouTube, Bilibili, Facebook, Instagram. TikTok, X, Xiaohongshu đang trả `channel_list_unsupported`, FE đã hiện được "coming soon".
- TikHub **không hỗ trợ Facebook**. Các nền tảng còn lại đều có endpoint lấy chi tiết video và danh sách bài của user (xem docs TikHub qua MCP `tikhub-docs`).
- Nếu chuyển Douyin sang TikHub, phần sau thành thừa ở luồng tải Douyin:
  - Admin flow, identity pool, mint worker.
  - Semaphore list/download của Douyin: TikHub có giới hạn riêng 10 RPS mỗi endpoint.
  - Proxy pool `DOUYIN_PROXIES`.
- Batch tải item bằng `cdn_url` lưu từ lúc liệt kê. Link CDN TikHub trả về **có hạn dùng** (docs Douyin ghi rõ), nên item bị tải muộn có thể phải gọi lại API chi tiết.
- `download_platform_media` dùng chung cho Single, Batch và nguồn video Project. Sửa ở đây sẽ ảnh hưởng cả ba luồng.
