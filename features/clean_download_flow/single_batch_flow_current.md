# Luồng Download hiện tại — Single + Kênh + Batch

> Viết 2026-10-23 theo code nhánh `refactor/clean-analyze-dowload-flow` ở commit `eb8477e5` (PR [#248](https://github.com/zenith-nova-ltd/4kstudio/pull/248), 21 commit, 80 file).
> Đường dẫn tính từ `backend/app/`. Số dòng là số dòng lúc viết.
> File này thay cho `analyze_download_flow_explained.md` (file đó còn nhắc `analyze.py`, `download_single.py`, `channel_reader_for`, adapter kênh — giờ đều đã bỏ).

## Mục lục

1. [Bức tranh tổng](#1-bức-tranh-tổng)
2. [Khái niệm](#2-khái-niệm)
3. [File nào làm gì](#3-file-nào-làm-gì)
4. [Single — Phân tích](#4-single--phân-tích-post-apidownloadanalyze)
5. [Single — Tải](#5-single--tải-post-apidownloadstart)
6. [Worker tải một job `execute_download_job`](#6-worker-tải-một-job-execute_download_job)
7. [Nguồn Project + ROI preview](#7-nguồn-project--roi-preview)
8. [Kênh — Phân tích](#8-kênh--phân-tích-post-apidownloadchannelanalyze)
9. [Batch — Bắt đầu](#9-batch--bắt-đầu-post-apidownloadbatchstart)
10. [Batch — Worker](#10-batch--worker-run_download_batch)
11. [Batch — Xem, Huỷ, Khởi động lại server](#11-batch--xem-huỷ-khởi-động-lại-server)
12. [`GET /platforms`](#12-get-apidownloadplatforms)
13. [Ba flow: TikHub / Proxy / Direct](#13-ba-flow-tikhub--proxy--direct)
14. [Bộ máy tải chung `pipeline/downloader.py`](#14-bộ-máy-tải-chung-pipelinedownloaderpy)
15. [Tiền: giữ / chốt / trả ở từng luồng](#15-tiền-giữ--chốt--trả-ở-từng-luồng)
16. [Lỗi: đi từ dưới lên + bảng mã HTTP](#16-lỗi-đi-từ-dưới-lên--bảng-mã-http)
17. [Bảng tra nền tảng × flow](#17-bảng-tra-nền-tảng--flow)
18. [PR #248 đã đổi gì](#18-pr-248-đã-đổi-gì)
19. [Chỗ còn lệch / cần lưu ý](#19-chỗ-còn-lệch--cần-lưu-ý)

---

## 1. Bức tranh tổng

```
                         ┌───────────────── SINGLE ─────────────────┐   ┌──────────────── KÊNH + BATCH ────────────────┐
FE                       [Phân tích]              [Tải]                 [Phân tích kênh]          [Tải batch]
                         POST /analyze            POST /start            POST /channel/analyze     POST /batch/start
                              │                        │                        │                         │
Router (1 dòng)          api/download/single.py   api/download/single.py api/download/channel.py   api/download/batch.py
                              │                        │                        │                         │
Service                  single.analyze_single    single.start_single    batch.analyze_channel     batch.start_batch
                              │                        │                        │                         │
                              │                  start_download_background      │                 start_batch_background
                              │                   (thread / 1 job)              │                   (thread / 1 batch)
                              │                        │                        │                         │
                              │                        ▼                        │                 run_download_batch
                              │              execute.execute_download_job ◀─────┼──────── mỗi item 1 DownloadJob
                              │                        │                        │
Chọn platform            handlers.analyze        handlers.download       handlers.parse_channel_url
(handlers/__init__.py)   └ pick_flow             └ pick_flow             handlers.list_channel
                                                                         └ pick_channel_flow
                              │                        │                        │
Handler / nền tảng       handlers/<p>.analyze    handlers/<p>.download   handlers/<p>.parse_channel_url / list_channel
(match flow)                  │                        │                        │
                              ▼                        ▼                        ▼
Flow                     tikhub_platforms/  ·  proxy_platforms/  ·  direct.py        tikhub_platforms/  ·  channel/<p>.py
                                                       │
                                                       ▼
                                           pipeline/downloader.py (yt-dlp tải file thật, IP server)
```

Nguồn **Project** (`pipeline/source.py`) và **ROI preview** (`api/roi_preview.py`) không có analyze/start; chúng gọi thẳng `handlers.download` (mục 7).

### Các endpoint Download

| Method | Path | Router | Làm gì |
|---|---|---|---|
| POST | `/api/download/analyze` | `api/download/single.py:127` | → `single.analyze_single` |
| POST | `/api/download/start` | `api/download/single.py:140` | → `single.start_single` |
| GET | `/api/download/thumbnail?analysis_id=` | `api/download/single.py:149` | Ảnh bìa PNG của analysis single, không tốn credit |
| GET | `/api/download/folders` | `api/download/single.py:191` | Danh sách thư mục con trong thư viện |
| GET | `/api/download/retention` | `api/download/single.py:224` | Số giờ file được giữ trên server |
| GET | `/api/download/recent` | `api/download/single.py:233` | Job gần đây của user |
| GET | `/api/download/{id}/status` | `api/download/single.py:250` | Tiến độ 1 job |
| POST | `/api/download/{id}/complete` | `api/download/single.py:263` | Client tự tải xong báo về → job completed + chốt tiền |
| DELETE | `/api/download/{id}` | `api/download/single.py:302` | Huỷ job đang chạy (trả tiền) hoặc xoá bản ghi + file |
| GET | `/api/download/platforms` | `api/download/channel.py:26` | Danh mục nền tảng + capability (mục 12) |
| POST | `/api/download/channel/analyze` | `api/download/channel.py:64` | → `batch.analyze_channel` |
| POST | `/api/download/batch/start` | `api/download/batch.py:119` | → `batch.start_batch` |
| GET | `/api/download/batch/{id}` | `api/download/batch.py:135` | Tiến độ batch + từng item |
| POST | `/api/download/batch/{id}/cancel` | `api/download/batch.py:153` | Huỷ batch |
| — | `api/download/media.py` | | Phục vụ file đã tải (không đổi trong PR) |
| POST | `/api/billing/quote` | `api/billing.py:208` | FE hỏi giá trước mỗi bước (`resolve_download_quote`) |

Thứ tự router (`api/download/__init__.py`): `channel` → `batch` → `single` → `media`, để path tĩnh (`/channel/...`, `/batch/...`) khớp trước path có tham số (`/{download_id}`).

---

## 2. Khái niệm

| Khái niệm | Nghĩa | Ở đâu |
|---|---|---|
| **Platform** | `douyin`, `tiktok`, `youtube`, `bilibili`, `facebook`, `x`, `instagram`, `xiaohongshu`, `kuaishou` | `domain/download/constants.py` (`StrEnum`) |
| **DownloadFlow** | Cách lấy video: `tikhub` (API TikHub), `proxy` (trang nền tảng qua proxy pool), `direct` (yt-dlp từ IP server) | `domain/download/constants.py` (`StrEnum`) |
| **kind** | `single` (analyze + tải 1 link) hoặc `batch` (liệt kê kênh) | `download_sources.py` `SINGLE`, `BATCH` |
| **`pick_flow(platform, db)`** | Flow admin chọn cho single | `download_sources.py:63` |
| **`pick_channel_flow(platform, db)`** | Flow admin chọn cho liệt kê kênh; `None` = nền tảng không liệt kê kênh | `download_sources.py:68` |
| **handler** | 1 file / nền tảng trong `handlers/`, `match flow` gọi đúng flow | `services/download/handlers/` |
| **info** | dict kiểu yt-dlp (`title`, `duration`, `formats`…) — kết quả analyze single | các flow trả về |
| **ChannelListResult** | Kết quả liệt kê kênh: `platform, channel_id, channel_title, videos[], count, has_more, next_cursor` | `domain/download/channel.py` |
| **ChannelListError** | Lỗi liệt kê kênh có `code` + `message` | `domain/download/channel.py` |
| **AppError** | Lỗi nghiệp vụ: `code` + `user_message` | `domain/errors.py:149` |
| **DownloadAnalysis** | Row lưu kết quả analyze (single, hoặc cha của kênh). TTL 24 giờ (`ANALYSIS_TTL`) | `models/download_analysis.py` |
| **DownloadAnalysisItem** | 1 video trong kết quả kênh: `source_url` (link trang), `cdn_url`, `formats_json`, `platform`… | `models/download_analysis.py` |
| **DownloadJob** | 1 lần tải 1 video (single, hoặc 1 item batch) | `models/download_job.py` |
| **DownloadBatch / DownloadBatchItem** | 1 batch và từng mục của nó | `models/download_batch.py` |
| **DownloadOptions** | 6 tham số 1 lần tải: `output_dir, quality, media_format, progress_hook, max_filesize_bytes, run_in_subprocess` | `services/download/options.py` |

### 2.1 `DOWNLOAD_METHODS` — nguồn sự thật của flow

`services/download/download_sources.py:25`. Tuple = các flow admin được chọn, **phần tử đầu là mặc định**, tuple rỗng = không có kind đó.

| Nền tảng | SINGLE | BATCH (kênh) |
|---|---|---|
| Douyin | `tikhub` | `tikhub` |
| TikTok | `tikhub` | `tikhub` |
| YouTube | `direct` | `direct` |
| Bilibili | `proxy` | `direct` |
| Facebook | `direct` | `direct` |
| X | `direct` | — (không liệt kê kênh) |
| Instagram | `tikhub`, `direct` | `tikhub`, `direct` |
| Xiaohongshu | `tikhub`, `proxy` | `tikhub` |
| Kuaishou | `tikhub` | `tikhub` |

`NOTES = {(instagram, batch, direct): "first_page"}`: admin thấy ghi chú "chỉ trang đầu" (chưa đăng nhập, profile Instagram chỉ ra 12 bài đầu).

### 2.2 `pick_flow` / `pick_channel_flow` chạy thế nào

Cả hai gọi `_picked(platform, kind, db)` (`download_sources.py:73`):

```
_picked(platform, kind, db)
  ├─ methods = DOWNLOAD_METHODS[platform][kind]
  ├─ < 2 lựa chọn → trả methods[0] (hoặc None nếu rỗng), KHÔNG đọc DB
  ├─ ≥ 2 lựa chọn → đọc row DownloadSource(platform, kind)
  │     db=None → tự mở SessionLocal() rồi đóng (worker chạy trong thread không có session)
  └─ _pick(methods, row.method): row còn hợp lệ → dùng; không → mặc định
```

Admin đổi flow ở **Download > Nguồn tải**: `list_sources(db)` / `set_source(db, platform, kind, method)` (method không thuộc `DOWNLOAD_METHODS` → `InvalidSourceError`). Đổi flow **không** đổi giá (giá theo nền tảng).

### 2.3 Nhận diện nền tảng

| Hàm | Dùng ở | Ghi chú |
|---|---|---|
| `app.nodes.download.detect_platform` = `pipeline/source.py:141` | single analyze, `resolve_owned_start`, batch worker, nguồn Project | Chỉ trả 1 trong 9 nền tảng, còn lại `None` |
| `pipeline/downloader.detect_platform` | trong downloader (chọn cookie YouTube) | registry `pipeline/platforms` |
| `platforms.detect_channel_platform` (`services/download/platforms.py`) | channel analyze, pricing kênh | Thêm: chữ không phải link (快手号 / eid / id số) → Kuaishou |

---

## 3. File nào làm gì

```
api/download/
  __init__.py        gộp 4 router, prefix /api/download
  single.py          /analyze /start /thumbnail /folders /retention /recent /{id}/status /{id}/complete DELETE /{id}
  channel.py         /platforms  /channel/analyze
  batch.py           /batch/start  /batch/{id}  /batch/{id}/cancel  (+ _batch_to_response dùng chung)
  media.py           phục vụ file

services/download/
  single.py          analyze_single, start_single, detach_batch_items, _require_owned_project_for_download
  batch.py           analyze_channel (kênh) · start_batch (bắt đầu batch) · run_download_batch + recover_orphaned_batches (worker)
  execute.py         execute_download_job (worker 1 job), start_download_background, folder_key, output_dir, cancel
  handlers/
    __init__.py      analyze / download / parse_channel_url / list_channel  — match platform
    <p>.py           9 file: analyze, download, (parse_channel_url, list_channel nếu có kênh) — match flow
  download_sources.py  DOWNLOAD_METHODS, pick_flow, pick_channel_flow, list_sources, set_source
  platforms.py       catalog 9 nền tảng (label, hostname_hints, capabilities single/batch_queue, ChannelMeta), detect_channel_platform
  direct.py          flow Direct: analyze (yt-dlp extract_info), download (downloader.download)
  tikhub_platforms/  flow TikHub: __init__ (analyze, download, parse_channel_url, list_channel, _reader), base.py, 1 file/nền tảng
  proxy_platforms/   flow Proxy: bilibili.py, xiaohongshu.py
  channel/           liệt kê kênh không qua TikHub: youtube, bilibili(+_api,_cursor), facebook, instagram, douyin (chỉ parse URL), common
  analysis.py        allocate/persist analysis, load_owned_*, resolve_owned_start, media_url_for_item
  options.py         DownloadOptions
  reuse.py           find_reusable_job (bấm Tải lại → trả job cũ)
  liveness.py        Heartbeat, is_job_active (job còn sống: updated_at < 180 giây)
  recovery.py        recover_orphaned_download_jobs (job single mồ côi khi khởi động)
  dedupe.py          extract_video_id, lookup_dedupe_map (video kênh đã tải chưa)
  detail_cache.py    cache chi tiết video (TikHub, Bilibili proxy, XHS proxy dùng chung)
  proxy_pool.py      DbProxyPool theo nền tảng, TTL cache
  youtube_cookie.py  cookie hệ thống YouTube admin upload
  (thumbnail, media_names, filenames, retention, artifact_cleanup, proxy_store, proxy_probe — không đổi luồng)

services/douyin_rate_limit.py   semaphore tối đa 2 job Douyin cùng lúc
application/download_billing.py  quote / claim / settle / release cho analyze, kênh, media
pipeline/source.py               nguồn Project: ingest_url, _download_source, detect_platform
pipeline/downloader.py           yt-dlp tải file thật
pipeline/download_cli.py         chạy downloader trong subprocess (kill được khi Dừng project)
domain/download/constants.py     Platform, DownloadFlow
domain/download/mappers/xiaohongshu.py  mapper note XHS → info (chuyển từ proxy_platforms vào domain)
domain/errors.py                 MESSAGES, ACCESS_BLOCKED_CODES, AppError, classify_download_error
```

---

## 4. Single — Phân tích (`POST /api/download/analyze`)

### 4.1 Trước đó: FE hỏi giá

`POST /api/billing/quote {operation_type: "download_analyze", url}` → `resolve_download_quote` → `(download_analyze, "download.analyze.<platform>", 1.0, {url})`. Trả `quote_id`. Giá theo nền tảng (`analyze_pricing_key`), không theo flow.

### 4.2 Sơ đồ

```
POST /api/download/analyze {url, quote_id}
│
├─ api/download/single.py:127  analyze_download_url → return analyze_single(db, user, payload)
│
└─ services/download/single.py:100  analyze_single
      ├─ 1. url.strip(); rỗng → 400 unsupported_platform "URL không hợp lệ."
      ├─ 2. platform = detect_platform(url); None → 400 unsupported_platform (kèm danh sách nền tảng)
      ├─ 3. check_free_quota(OP_ANALYZE); commit             (tài khoản free hết lượt → 403 free_quota_exhausted)
      ├─ 4. require_quote_id()                               (thiếu → 400 quote_required)
      ├─ 5. row = allocate_analysis(type=single); commit      (row trước, vì khoản giữ tiền khoá theo analysis_id)
      ├─ 6. claim_download_quote(..., quantity=1)            GIỮ TIỀN
      │       lỗi → xoá row, raise_download_billing_http      (402 / 409 / 403 / 400)
      ├─ 7. info = handlers.analyze(platform, url, db)
      │       ├─ flow = pick_flow(platform, db)
      │       └─ match platform → handlers/<p>.analyze(url, flow) → match flow → tikhub / proxy / direct
      │     lỗi AppError → log; release_download_charge; xoá row; commit
      │       ├─ code ∈ ACCESS_BLOCKED_CODES {cookies_required, download_private_or_removed}
      │       │     → 200 "private hint" (_private_hint_response)
      │       └─ khác → _analyze_failed(err):
      │             code ∈ _ANALYZE_STATUS → giữ code, status riêng
      │             còn lại → 502 download_failed (message của handler)
      ├─ 8. response = _build_response(info, url, platform, access_type="public")
      ├─ 9. persist_single_analysis(existing=row); commit
      ├─ 10. settle_download_charge(analysis_id)             TRỪ TIỀN THẬT
      └─ 11. response.analysis_id = row.id → FE
```

`_ANALYZE_STATUS` (`single.py:74`): `download_rate_limited` 429 · `xiaohongshu_media_type_unsupported` 422 · `xiaohongshu_resolve_failed` 502. Code khác → `download_failed`.

### 4.3 Handler analyze theo nền tảng

| Handler | `analyze(url, flow)` | Đổi lỗi |
|---|---|---|
| douyin | TIKHUB → `tikhub_platforms.analyze` | `classify_download_error`; ACCESS_BLOCKED → `download_failed` + câu chung (owner 2026-10-09: Douyin không có private hint) |
| tiktok, kuaishou | TIKHUB → `tikhub_platforms.analyze` | `classify_download_error` |
| youtube, facebook, x | DIRECT → `direct.analyze(url, PLATFORM)` | `classify_download_error` |
| instagram | TIKHUB → tikhub · DIRECT → direct | `classify_download_error` |
| bilibili | PROXY → `bilibili_proxy.extract_bilibili_info(url, EXTRACT_OPTS)` (có cache để lần tải dùng lại) | `classify_download_error` |
| xiaohongshu | TIKHUB → tikhub · PROXY → `xhs_proxy.extract_xiaohongshu_info(url)` | `handle_xiaohongshu_failure` trước, không khớp → `classify_download_error`; ACCESS_BLOCKED → `download_failed` (XHS không có private hint); thành công cũng ghi 1 dòng log `xhs_request operation=analyze` |

Flow không khớp `case` → `ValueError("<p> has no <flow> flow")` → bị đổi thành `download_failed`.

---

## 5. Single — Tải (`POST /api/download/start`)

### 5.1 Trước đó: FE hỏi giá media

`POST /api/billing/quote {operation_type: "download_media", analysis_id | analysis_item_id}` → `_resolve_media_quote`: số phút = `duration_seconds / 60` (đơn vị `operation` → 1; không biết duration → 10 phút, đánh dấu `duration_estimated`). Pricing key `download.media`.

### 5.2 Sơ đồ

```
POST /api/download/start {analysis_id | analysis_item_id, quote_id, quality, format, destination, project_id?, folder_key?, rights_confirmed}
│
├─ api/download/single.py:140  start_download → return start_single(db, user, payload)
│
└─ services/download/single.py:219  start_single
      ├─ rights_confirmed = false → 400 rights_required
      ├─ không có analysis_id lẫn analysis_item_id → 400 cdn_url_rejected
      ├─ resolved = resolve_owned_start(...)          analysis phải của user, ready, chưa hết TTL
      │     hết hạn → AnalysisExpiredError → billing HTTP;  None → 404 not_found
      ├─ quote_id = require_quote_id(OP_MEDIA)
      ├─ resolved.platform rỗng → 400 unsupported_platform
      ├─ destination (schema chỉ nhận library | project | folder):
      │     project → cần project_id (400 project_id_required) + _require_owned_project_for_download (404)
      │     folder  → normalize_folder_key + resolve_folder_output_dir (400 folder_key_required / invalid_folder_key)
      ├─ reusable = find_reusable_job(user, source_url, quality, format, destination, project_id, folder_key)
      │     có job đang chạy (heartbeat < 180 giây) hoặc đã xong mà file còn → trả job đó
      │     (quote không claim, tự hết hạn; job cũ chưa rights_confirmed → bật lên)
      ├─ _op, _key, quantity, _meta = resolve_download_quote(OP_MEDIA, ...)   (LookupError → 404)
      ├─ job = DownloadJob(status=queued, source_url=page_url, platform, title, thumbnail, external_video_id, analysis_id, analysis_item_id, rights…)
      ├─ flush → claim_media_quote(key="download_media:{job.id}")   GIỮ TIỀN media
      │     lỗi → detach_batch_items, xoá job, billing HTTP
      ├─ commit
      └─ start_download_background(job.id)    → threading.Thread(daemon) → execute_download_job(job.id)
            lỗi khởi động → job failed "download_dispatch_failed" + release_media_charge + 503
→ StartDownloadResponse(id, url, status, progress, destination, project_id, folder_key, created_at)
```

`start_single` nhận cả `analysis_item_id` (tải 1 video lẻ từ kết quả kênh). Khi đó job có `analysis_item_id`, và worker tải link CDN đã lưu (mục 6).

---

## 6. Worker tải một job `execute_download_job`

`services/download/execute.py:293`. Dùng cho **cả job single lẫn job của item batch**.

```
execute_download_job(job_id)                         (trong thread)
├─ đọc job; không có / status != queued → bỏ
├─ đã bị huỷ (request_cancel) → failed "Download đã bị hủy." + release_job_media_charge
├─ job.status = downloading, stage = downloading, commit
├─ source_url = job.source_url
│    job có analysis_item_id → source_url = media_url_for_item(item, job.quality)
│       = link CDN của format gần quality nhất (nếu kênh lưu formats) › item.cdn_url › link trang
├─ output_dir = resolve_output_dir(job)
│    project → storage/projects/{id}/downloads ; folder → downloads/folders/{key} ; library → downloads_dir
├─ Douyin: download_semaphore.acquire(blocking=False); hết chỗ → failed download_rate_limited + trả tiền
├─ Heartbeat(job_id).start()                          (cập nhật updated_at mỗi 30 giây khi yt-dlp im lặng)
├─ result = handlers.download(platform, source_url, job_id,
│                 DownloadOptions(output_dir, quality, media_format, progress_hook))
│       └─ flow = pick_flow(platform)  →  handlers/<p>.download(url, job_id, flow, options)
├─ thành công:
│    ├─ đã bị recovery/người khác kết thúc (_already_finished) → bỏ kết quả
│    ├─ đã huỷ → xoá file, failed, trả tiền
│    ├─ file_ref = persist_download_media(db, job, path)   (project: upload S3 + verify; library/folder: giữ path)
│    ├─ đọc lại job: đã kết thúc ở nơi khác / đã huỷ → _cleanup_post_upload_orphan, (huỷ: failed + trả tiền)
│    ├─ job.status = completed, file_path, size, vcodec, title, duration, thumbnail (chỉ khi trống)
│    ├─ settle_job_media_charge(actual_duration_seconds=job.duration_seconds)   TRỪ TIỀN THẬT theo duration đo được
│    └─ try_materialize_original_thumbnail()
├─ DownloadCancelled (progress hook thấy cờ huỷ) → failed "Download đã bị hủy." + trả tiền
├─ Exception khác → AppError (giữ nguyên nếu đã là AppError, không thì classify_download_error)
│    → failed (error_code, error_message) + release_job_media_charge
└─ finally: heartbeat.stop, clear_cancelled, nhả semaphore Douyin
```

`settle_job_media_charge` / `release_job_media_charge` tìm khoản giữ tiền bằng `charge_key_for_job`: job nằm trong batch → `download_batch_item:{item.id}`, không → `download_media:{job.id}`.

### 6.1 Handler download theo nền tảng

| Handler | `download(url, job_id, flow, options)` |
|---|---|
| douyin, tiktok, kuaishou | TIKHUB → `tikhub_platforms.download(PLATFORM, url, job_id, options)` |
| youtube, facebook, x | DIRECT → `direct.download(url, job_id, options)` |
| instagram | TIKHUB → tikhub · DIRECT → direct |
| bilibili | PROXY → `bilibili_proxy.download_bilibili(url, job_id, output_dir=…, quality, media_format, progress_hook, max_filesize_bytes, run_in_subprocess)` |
| xiaohongshu | TIKHUB → tikhub · PROXY → `xhs_proxy.download_xiaohongshu_single(...)`; thêm tham số `operation` (`download` / `source`) cho log |

Handler download (trừ XHS) **không đổi lỗi**: lỗi bay lên `execute.py` (hoặc `pipeline/source.py`), ở đó mới `classify_download_error`.

XHS download bắt `_DOWNLOAD_FAILURES` (`AppError, XiaohongshuExtractError, XiaohongshuUrlError, httpx.HTTPError, DownloadError`):
- `AppError` có code ngoài `_REREAD_CODES` (`download_format_unavailable, download_failed, download_rate_limited`) → để nguyên (quá dung lượng, cookie… là kết quả cuối).
- Còn lại → `handle_xiaohongshu_failure` đọc lại trang để biết lỗi gì → `AppError`; không xác định được → raise lỗi gốc.
- Thành công → log `xhs_request operation=<download|source>`.

`handlers.download` (`handlers/__init__.py:49`) có `case _ → AppError("unsupported_source")` vì nguồn Project có thể đưa `platform=None`.

---

## 7. Nguồn Project + ROI preview

```
Tạo project bằng link                                     ROI preview (api/roi_preview.py:255)
application/create_project.py → ingest_url                     │
pipeline/project_ingest.py    → source.ingest_url              │
nodes/download.run_ingest_url → ingest_url                     │
            │                                                  │
pipeline/source.py:318  ingest_url(url, project_id, files, max_file_bytes, max_duration_seconds, quality, …)
  ├─ platform = detect_platform(url); None → AppError unsupported_source
  ├─ cache bật: cache_key = source_cache.make_cache_key(url, quality)
  │     hit → kiểm size, materialize (hardlink/copy) vào project, probe duration → xong
  │     hit nhưng file bị retention xoá → tải như miss
  └─ _download_source(url, project_id, output_dir, max_file_bytes, quality, progress_hook)  ◀── ROI preview gọi thẳng hàm này (project_id=0)
        ├─ pid = run_registry.current_project_id(); có → raise_if_stopped(pid)
        ├─ run_in_subprocess(download_url, info=None) = _subprocess_download → python -m app.pipeline.download_cli
        │        (--info-file khi caller đã có info, vd Bilibili) → kill được khi bấm Dừng
        └─ handlers.download(detect_platform(url), url, project_id,
               DownloadOptions(output_dir, quality, progress_hook, max_filesize_bytes=max_file_bytes,
                               run_in_subprocess=None nếu không có run đang chạy),
               operation="source")
  ├─ lỗi: ProjectPaused / AppError → để nguyên; khác → classify_download_error
  ├─ ensure_source_size, _probe_media_facts, kiểm duration; không có vcodec → AppError invalid_upload (xoá file)
  └─ source_cache.put(...)
```

Khác Download page:
- Không có analysis/billing ở bước này (billing nguồn Project và ROI preview tính ở chỗ khác).
- `job_id` truyền xuống là `project_id` (dùng đặt tên file).
- `media_format=None` → yt-dlp giữ thang format riêng; TikHub/XHS tự dùng `mp4`.
- `run_in_subprocess` chỉ `direct.download`, `download_bilibili`, `download_xiaohongshu_single` dùng; TikHub vẫn tải trong process (chỉ có bước kiểm Dừng).

---

## 8. Kênh — Phân tích (`POST /api/download/channel/analyze`)

### 8.1 Trước đó: FE hỏi giá

`POST /api/billing/quote {operation_type: "download_channel_analyze", url, max_videos}` → `(download_channel_analyze, "download.channel_analyze.<platform>", clamp_max_videos(max_videos), {url, max_videos})`. `clamp_max_videos`: mặc định 30, kẹp 1..200.

### 8.2 Sơ đồ

```
POST /api/download/channel/analyze {url, max_videos?, cursor?, quote_id}
│
├─ api/download/channel.py:64  analyze_channel_url → return analyze_channel(db, user, payload)
│
└─ services/download/batch.py:138  analyze_channel
      ├─ 1. url.strip(); rỗng → 400 invalid_channel_url
      ├─ 2. platform = detect_channel_platform(url); None → 400 unsupported_platform
      ├─ 3. check_free_quota(OP_CHANNEL_ANALYZE); commit
      ├─ 4. handlers.parse_channel_url(platform, url, db)        KIỂM URL TRƯỚC KHI TÍNH TIỀN
      │       ├─ flow = pick_channel_flow(platform, db)
      │       └─ match platform → handlers/<p>.parse_channel_url(url, flow)
      │            nền tảng không có trong match (X) → ChannelListError channel_list_unsupported
      │     ChannelListError → 400 + code của nó (invalid_channel_url, unsupported_platform, channel_list_unsupported…)
      │     AppError → _channel_failed (vd TikHub tắt → 503 download_platform_unavailable)
      ├─ 5. max_videos = clamp_max_videos(payload.max_videos)
      ├─ 6. require_quote_id(OP_CHANNEL_ANALYZE)
      ├─ 7. row = allocate_analysis(type=channel); commit
      ├─ 8. claim_download_quote(quantity=max_videos, pricing_key=channel_analyze_pricing_key(url))   GIỮ TIỀN
      │       lỗi → xoá row, billing HTTP
      ├─ 9. result = handlers.list_channel(platform, url, db, max_videos, cursor)
      │       └─ handlers/<p>.list_channel(url, flow, max_videos, cursor) → match flow
      │     lỗi (ChannelListError / AppError / khác→classify_download_error) → log; release; xoá row
      │       → _channel_failed(code, message)
      ├─ 10. dedupe_map = lookup_dedupe_map(user, platform, video_ids)   (best-effort: lỗi thì bỏ qua)
      │        status job mới nhất → downloaded / downloading / failed
      ├─ 11. has_more, next_cursor = normalize_channel_cursor(...)       (BE-121: has_more ↔ next_cursor)
      ├─ 12. parent, items = persist_channel_analysis(existing=row); commit   (1 DownloadAnalysisItem / video)
      ├─ 13. settle_download_charge(actual_quantity=len(items))         TRỪ TIỀN THEO SỐ VIDEO THẬT (≤ max_videos)
      └─ 14. ChannelAnalyzeResponse(analysis_id, platform, channel_id, channel_title,
                videos[{id, url, analysis_item_id, title, thumbnail_url, duration_seconds, created_at, dedupe_status}],
                count, has_more, next_cursor)
```

"Tải thêm" = gọi lại endpoint với `cursor=next_cursor` (một quote mới, một analysis mới).

`_CHANNEL_STATUS` (`batch.py:102`) — `_channel_failed` dùng sau bước kiểm URL:

| Code | HTTP |
|---|---|
| `download_platform_unavailable` | 503 (flow TikHub mà TikHub tắt; không chuyển sang flow khác) |
| `download_rate_limited` (alias `rate_limited`) | 429 |
| `cookies_required`, `csrf_failed`, `unsupported_platform`, `invalid_channel_url`, `channel_list_unsupported`, `channel_not_found`, `invalid_cursor` | 400 |
| `bilibili_space_blocked` | 429 |
| `bilibili_space_failed` | 502 |
| khác | 502 `download_failed` (message của nguồn) |

### 8.3 Handler kênh theo nền tảng

| Nền tảng | Flow kênh | `parse_channel_url` | `list_channel` |
|---|---|---|---|
| Douyin | TIKHUB | `tikhub_platforms.parse_channel_url` → `DouyinTikHub.parse_channel_url` → `channel/douyin.parse_douyin_channel_url` | `tikhub_platforms.list_channel` → `BaseTikHubPlatform.list_videos` |
| TikTok | TIKHUB | `TikTokTikHub.parse_channel_url` (`tiktok.com/@user`) | tikhub |
| Kuaishou | TIKHUB | `KuaishouTikHub.parse_channel_url` (eid trong link, hoặc 快手号 / id số) | tikhub |
| Xiaohongshu | TIKHUB | `XiaohongshuTikHub.parse_channel_url` (`/user/profile/{id}`) | tikhub |
| Instagram | TIKHUB (mặc định) / DIRECT | tikhub: `{user}` hoặc `{user}/reels` · direct: `channel/instagram.parse_instagram_channel_url` | tikhub · direct: `list_instagram_channel_videos` (curl_cffi; reels `/clips/user/`, posts `web_profile_info`) |
| YouTube | DIRECT | `channel/youtube.parse_youtube_channel_url` → `(kind, id)` lấy id | `list_youtube_channel_videos` (yt-dlp `extract_flat`) |
| Bilibili | DIRECT | `channel/bilibili.parse_bilibili_channel_url` → `(kind, id)` lấy id | `list_bilibili_channel_videos` (space: dynamic feed; 合集/series: API) |
| Facebook | DIRECT | `channel/facebook.parse_facebook_channel_url` | `list_facebook_channel_videos` (curl_cffi + GraphQL; reels + videos; `cdn_url=None`) |
| X | — | `channel_list_unsupported` | `channel_list_unsupported` |

Handler kênh **không đổi lỗi**: `ChannelListError` / `AppError` / lỗi khác đi thẳng lên `analyze_channel`.

### 8.4 TikHub liệt kê kênh — `BaseTikHubPlatform.list_videos`

```
list_videos(url, max_videos, cursor)
  ├─ channel_id = self.parse_channel_url(url)
  ├─ lặp trang tới khi đủ max_videos hoặc hết:
  │     request_posts(client, channel_id, cursor, count=còn thiếu)
  │     lỗi TikHub: đã có video → dừng, trả phần đã có (has_more + cursor trang lỗi để "tải thêm" thử lại)
  │                 chưa có video → ChannelListError download_rate_limited / download_failed
  │     parse_posts → channel_item(raw) (bỏ video đã thấy, vd video ghim lặp lại)
  │     trang dư video: cursor_after(video cuối lấy) nếu nền tảng có cursor theo bài, không thì giữ nguyên trang
  │     MAX_EMPTY_CHANNEL_PAGES trang rỗng liên tiếp → dừng
  └─ ChannelListResult(...)          không cookie, không proxy, không fallback
```

`tikhub_platforms.parse_channel_url` / `list_channel` đều qua `_reader(name)`: chưa có `TIKHUB_API_KEY` → `AppError("download_platform_unavailable")`.

Item kênh TikHub lưu `formats` (nhiều stream) và/hoặc `cdn_url`; Facebook/YouTube/Bilibili chỉ lưu link trang.

---

## 9. Batch — Bắt đầu (`POST /api/download/batch/start`)

### 9.1 Trước đó: FE hỏi giá từng video

Mỗi video được chọn → 1 quote `download_media` theo `analysis_item_id` (như mục 5.1).

### 9.2 Sơ đồ

```
POST /api/download/batch/start {items[{analysis_item_id | analysis_id, quote_id, title?, thumbnail_url?}],
                                quality, format, destination, project_id?, folder_key?, rights_confirmed}
│
├─ api/download/batch.py:119  start_download_batch
│     batch, items = start_batch(db, user, payload)
│     return _batch_to_response(batch, items)
│
└─ services/download/batch.py:319  start_batch
      ├─ rights_confirmed = false → 400 rights_required
      ├─ items rỗng → 400 empty_batch ; > BATCH_MAX_ITEMS (200) → 400 batch_too_large
      │
      ├─ KIỂM TỪNG ITEM (lỗi 1 item = từ chối cả batch, chưa tạo gì):
      │     không có analysis_id lẫn analysis_item_id → 400 cdn_url_rejected
      │     require_quote_id(OP_MEDIA)
      │     resolved = resolve_owned_start(...)  (hết hạn → billing HTTP; None → 404)
      │     resolved.platform rỗng → 400 unsupported_platform
      │     resolve_download_quote(OP_MEDIA) → quantity           (LookupError → 404)
      │     quote = CreditQuote(quote_id); không có / không của user → 404 "Không tìm thấy quote."
      │     → _PreparedItem(page_url, title, thumbnail_url, platform, analysis_id, analysis_item_id,
      │                     quote_id, quantity, maximum_credits=quote.maximum_credits)
      │       (title/thumbnail: FE gửi thì dùng, không thì lấy từ analysis)
      │
      ├─ ĐỦ TIỀN CẢ BATCH (BE-503): sum(maximum_credits) > get_balance → 402 batch_insufficient_credits
      │     (required_credits, available_credits, shortfall_credits) — chưa tạo batch, chưa giữ tiền
      │
      ├─ destination: project → project_id_required / _require_owned_project_for_download (của single.py)
      │               folder  → normalize_folder_key + resolve_folder_output_dir
      │
      ├─ tạo DownloadBatch(status=queued, quality, format, destination, project_id, folder_key, total_count, rights…)
      ├─ tạo DownloadBatchItem(position, source_url=page_url, title, thumbnail_url, analysis_id, analysis_item_id,
      │                        quote_id, status=pending) cho từng _PreparedItem; flush
      │
      ├─ GIỮ TIỀN TỪNG ITEM: claim_media_quote(key="download_batch_item:{item.id}")
      │     1 item lỗi → _fail_batch_authorization: trả mọi khoản đã giữ, mọi item skipped,
      │                  batch failed stop_reason=batch_authorization_failed → billing HTTP
      │     (batch không bị xoá: khoản đã trả là bản ghi audit)
      ├─ commit; refresh batch + items
      │
      └─ start_batch_background(batch.id)  → threading.Thread(daemon) → run_download_batch
            lỗi khởi động → _fail_batch_authorization (trả hết) + 503 batch_authorization_failed
```

Batch **không** dùng `find_reusable_job` như single.

---

## 10. Batch — Worker `run_download_batch`

`services/download/batch.py:882`.

```
run_download_batch(batch_id)
├─ _mark_batch_running: batch phải queued/running → running; không → bỏ
├─ limit = settings.download_batch_concurrency (env DOWNLOAD_BATCH_CONCURRENCY, mặc định 3, kẹp 1..5)
├─ ThreadPoolExecutor(max_workers=limit)
└─ lặp:
     ├─ batch bị huỷ → đợi item đang chạy xong → _finalize_batch(cancelled=True) → hết
     ├─ stop (cookies_required) → đợi item đang chạy → _finalize_batch(cancelled=False) → hết
     ├─ claim = _claim_next_item(batch_id)                 (luôn theo position, chỉ thread điều phối gọi)
     │     ├─ item pending đầu tiên; không còn → None
     │     ├─ platform = detect_platform(item.source_url); analysis_item.platform có thì dùng cái đó
     │     ├─ khoản giữ "download_batch_item:{id}" phải còn RESERVED (worker không claim lại quote)
     │     │     không → item failed "charge_missing", failed_count+1 → _CLAIM_RETRY (lấy item kế)
     │     ├─ tạo DownloadJob(queued, source_url, platform, quality/format/destination của batch,
     │     │                  external_video_id, analysis_id, analysis_item_id, rights kế thừa batch)
     │     └─ item.download_job_id = job.id, item.status = downloading → _Claim(item_id, job_id, platform)
     ├─ None + còn item đang chạy → đợi 1 cái xong, lặp tiếp; None + hết → _finalize_batch → hết
     ├─ limit ≤ 1 hoặc platform ∉ _PARALLEL_PLATFORMS {youtube, bilibili}
     │     → đợi hết item đang chạy, chạy item này MỘT MÌNH (Douyin/TikTok… bị giới hạn tần suất)
     └─ ngược lại → submit _process_item vào pool (tối đa limit cùng lúc)

_process_item(batch_id, claim, execute_download_job)
  ├─ execute_download_job(job_id)        ← cùng worker với single (mục 6); tải link CDN đã lưu nếu có
  └─ _finish_item:
        job completed → item completed (bổ sung title/thumbnail nếu trống), completed_count +1 (UPDATE SQL)
        còn lại → item failed (error_code/message của job, mặc định download_failed), failed_count +1
           error_code = cookies_required → stop_reason=cookies_required, mọi item pending → skipped + trả tiền
                                           → dừng điều phối item mới

_finalize_batch(cancelled)
  ├─ cancelled → item pending còn lại skipped "cancelled" + trả tiền; stop_reason = cancelled
  └─ status = _final_batch_status(completed, failed, skipped, total, cancelled):
        huỷ: có việc xong/lỗi → partial, không → cancelled
        completed == total → completed ; completed == 0 → failed ; có failed/skipped → partial
```

Tiền item batch: giữ ở `start_batch`, chốt/trả trong `execute_download_job` qua `charge_key_for_job` → `download_batch_item:{id}`. Item bị skipped → `_mark_remaining_skipped` trả tiền.

---

## 11. Batch — Xem, Huỷ, Khởi động lại server

**`GET /api/download/batch/{id}`** (`api/download/batch.py:135`): `_require_owned_batch` (404 nếu không phải của user) → items theo `position` → `_load_batch_jobs` (lấy `progress` từ job) → `_batch_to_response`.

**`POST /api/download/batch/{id}/cancel`** (`api/download/batch.py:153`):

```
├─ batch đã kết thúc (cancelled/completed/partial/failed) → trả trạng thái hiện tại
├─ request_batch_cancel(batch.id)                  (cờ trong RAM, worker đọc mỗi vòng)
├─ mọi item downloading có job → request_cancel(job_id)   (progress hook ném DownloadCancelled)
├─ item pending → skipped "cancelled" + release_media_charge(download_batch_item:{id}); skipped_count +
├─ không còn item downloading → status partial (có việc xong/lỗi) hoặc cancelled; stop_reason; completed_at
│   còn item đang chạy → để worker tự kết thúc sau
└─ commit → _batch_to_response
```

**Khởi động lại server** (`main.py:256`):
- `recover_orphaned_batches()` (`batch.py:951`): mọi batch `queued`/`running` → item pending/downloading: trả khoản giữ, job đang chạy → failed `server_restarted`, item failed `server_restarted`; đếm lại; batch `partial` (có item xong) hoặc `failed`, `stop_reason=server_restarted`.
- `recover_orphaned_download_jobs()` (`recovery.py:38`): job single `queued`/`downloading` không thuộc batch và heartbeat đã cũ → trả tiền, failed `server_restarted`.

---

## 12. `GET /api/download/platforms`

`api/download/channel.py:26`. Với mỗi nền tảng trong catalog `platforms.list_platforms()` (thứ tự `PLATFORM_ORDER`):

```
PlatformDescriptorResponse(
  id, label, hostname_hints,
  capabilities = {
    single:       desc.capabilities.single        (catalog, đều True)
    channel_list: pick_channel_flow(id, db) is not None
    batch_queue:  desc.capabilities.batch_queue   (catalog, đều True)
  },
  channel = ChannelMeta(max_videos_cap, default_max_videos, url_example, path_hints) | None
)
```

- `channel_list` = **có flow kênh trong `DOWNLOAD_METHODS`**, không phụ thuộc key TikHub: Douyin/TikTok/XHS/Kuaishou/Instagram/YouTube/Bilibili/Facebook = `true`, X = `false`.
- Catalog `services/download/platforms.py` không còn field `channel_list` (bỏ ở commit cuối). Response API vẫn giữ field này cho FE.
- `ChannelMeta`: YouTube mặc định 50 video, còn lại 30; tất cả trần 200; X không có `channel`.

---

## 13. Ba flow: TikHub / Proxy / Direct

Mỗi flow: **(1) lấy data** (link CDN / info) → **(2) tải file**. Bước (2) luôn là `pipeline/downloader.py` từ IP server.

```
Direct : URL trang ────────────────────────────────────▶ downloader.download: yt-dlp đọc trang + tải
TikHub : URL trang ─▶ API TikHub ─▶ link CDN ──────────▶ downloader._extract_download (tải link CDN)
Proxy  : URL trang ─▶ proxy pool ─▶ info / link CDN ───▶ Bilibili: downloader.download(resolved_info)
                                                         XHS:      downloader._extract_download (link CDN)
```

### 13.1 TikHub — `tikhub_platforms/`

```
__init__.py
  platform_for(name)   → reader đã đăng ký, None nếu chưa có TIKHUB_API_KEY
  _reader(name)        → platform_for; None → AppError("download_platform_unavailable")
  analyze(name, url)   → _reader.info(url); không phải dict → download_private_or_removed;
                         không có formats → download_format_unavailable
  download(name, url, job_id, options) → _reader.download(url, job_id, output_dir, quality,
                         media_format=options.media_format or "mp4", progress_hook, max_filesize_bytes)
  parse_channel_url(name, url) → _reader.parse_channel_url(url)
  list_channel(name, url, max_videos, cursor) → _reader.list_videos(...)

base.py  BaseTikHubPlatform
  get_detail(url)   detail_cache → TikHub SDK request() → parse() → cache (TTL theo nền tảng)
                    lỗi TikHub → TikHubUnavailableError (rate_limited → classify ra download_rate_limited)
  info(url)         info_from_aweme(get_detail(url), url)
  download(url, …)  url không phải link trang (link CDN kênh lưu) → _download_cdn(url) luôn, không gọi TikHub
                    _play(url, quality) → link CDN theo quality; không có → download_private_or_removed
                    _download_cdn → dl._extract_download (+ ydl_options của nền tảng, merge mp4); giữ title bài
  list_videos(...)  mục 8.4

Lớp con (douyin, tiktok, kuaishou, instagram, xiaohongshu): name, page_hosts, channel_endpoint,
  request(), parse(), parse_channel_url(), request_posts(), parse_posts(), channel_item(), channel_title(), cursor_after()
```

### 13.2 Proxy — Bilibili (`proxy_platforms/bilibili.py`)

```
extract_bilibili_info(url, ydl_opts)          (analyze)
  ├─ detail_cache theo url → hit: trả bản sao, from_cache=True
  ├─ thử từng proxy trong bilibili_proxy_pool (tối đa bilibili_proxy_max_attempts)
  │     bị chặn (412/risk) → mark_blocked, thử proxy kế ; proxy không kết nối được → mark_blocked, thử kế
  │     lỗi khác → raise
  ├─ thành công → mark_ok, cache
  └─ mọi proxy bị chặn → BilibiliBlockedError ; không có pool → chạy direct như trước khi có proxy

download_bilibili(url, job_id, …, run_in_subprocess)   (tải)
  ├─ info, from_cache = _extract_for_download(url, opts)
  │     bị chặn hoặc code chết (cookies/rate_limited/private) → AppError
  │     lỗi khác → info=None (để downloader tự extract, có thang thử lại)
  ├─ download_from(info): project đang chạy → run_in_subprocess(url, info)
  │                       không → downloader.download(url, …, resolved_info=info)   (KHÔNG qua proxy)
  └─ lỗi AppError + info từ cache (trừ rate_limited) → xoá cache, extract lại 1 lần, tải lại
```

### 13.3 Proxy — Xiaohongshu (`proxy_platforms/xiaohongshu.py`)

```
normalize_xiaohongshu_url(url)
  ├─ có note_id → link chuẩn /explore/<id>?xsec_token=…
  ├─ host xhslink.com → _resolve_short_link (theo redirect qua proxy)
  └─ khác → XiaohongshuUrlError("invalid_url")

extract_xiaohongshu_info(url)                 (analyze)
  ├─ url = normalize(url).canonical_url
  ├─ note = fetch_xiaohongshu_note(url)       detail_cache theo note_id; _page_request trang mobile /discovery/item/<id> qua proxy pool
  │     3xx → lỗi theo location ; 403/429 / không có __INITIAL_STATE__ → risk_control ; không phải video → media_type_unsupported
  ├─ info = xiaohongshu_info_from_note(note, url)  (mapper domain/download/mappers/xiaohongshu.py + format gốc qua ffprobe)
  └─ không có formats → XiaohongshuExtractError

download_xiaohongshu_single(url, job_id, …, run_in_subprocess)   (tải)
  ├─ host không phải XHS (link CDN kênh lưu) → tải thẳng link đó, không đọc bài
  ├─ url = normalize(url).canonical_url      (link rút gọn → link bài)
  └─ run_xiaohongshu_download(url, quality, attempt)
       ├─ _load: extract_xiaohongshu_info → pick_xiaohongshu_format → danh sách link CDN (master + backup)
       ├─ _play: thử từng link bằng attempt (dl._extract_download, IP server); chỉ lỗi CDN mới thử link kế
       └─ hết link + note lấy từ cache → xoá cache, _load lại 1 lần
     meta lấy title/duration/thumbnail/webpage_url từ note
```

### 13.4 Direct — `direct.py`

```python
EXTRACT_OPTS = {"quiet", "no_warnings", "skip_download": True, "noplaylist": True}

analyze(url, platform)     # yt-dlp extract_info(download=False); YouTube kèm cookie admin nếu có
download(url, job_id, options)
    run_in_subprocess có → run_in_subprocess(url)
    không → downloader.download(url, job_id, output_dir, quality, media_format, progress_hook, max_filesize_bytes)
```

Direct không dùng lại info của analyze: lúc tải yt-dlp đọc lại trang.

---

## 14. Bộ máy tải chung `pipeline/downloader.py`

```
download(url, job_id, output_dir, *, quality, media_format, progress_hook, max_filesize_bytes, resolved_info)
  └─ with youtube_cookie.cookiefile(detect_platform(url)) → _download(...)

_download(...)
  ├─ out_tmpl "{job_id}_%(id).64B.%(ext)s"; handler = pipeline.platforms.detect(url) → ydl_options riêng
  ├─ cookiefile → opts["cookiefile"]
  ├─ có quality/media_format (Download page):
  │     kế hoạch: quality yêu cầu → hạ tối đa 2 bậc (CHỈ khi luồng bị cắt giữa chừng) → "bv*+ba/b"
  │     lỗi thuộc _FATAL_DOWNLOAD_CODES {cookies_required, download_rate_limited, download_private_or_removed} → dừng ngay
  └─ không (nguồn Project): FORMAT_LADDER, retry/backoff, client YouTube dự phòng

_extract_download(ydl_opts, url, job_id, destination, out_tmpl, *, media_format, resolved_info)
  ├─ resolved_info có → ydl.process_ie_result(info, download=True)   (không đọc lại trang)
  │  không         → ydl.extract_info(url, download=True)
  ├─ quá max_filesize → xoá file của job → AppError("source_file_too_large")
  ├─ không thấy file → FileNotFoundError
  ├─ _transcode_to_h264_if_needed (HEVC → H.264, tắt bằng DOWNLOAD_TRANSCODE_H264=false)
  ├─ extract_poster_image ; _probe_media_facts (ffprobe: vcodec, width, height, duration khi extractor không có)
  └─ {"path", "meta": {title, uploader, duration, width, height, view_count, like_count, webpage_url, ext,
                       original_language, thumbnail, poster_path, vcodec}}
```

TikHub và XHS proxy gọi thẳng `_extract_download` (đã có link CDN). Direct và Bilibili gọi `download()`.
`download_cli.py` = cùng `downloader.download` trong subprocess; nhận `--info-file` (info caller đã extract, vd Bilibili) — thêm trong PR này.

---

## 15. Tiền: giữ / chốt / trả ở từng luồng

| Luồng | Operation / pricing key | Số lượng | Idempotency key | Giữ (claim) | Chốt (settle) | Trả (release) |
|---|---|---|---|---|---|---|
| Single analyze | `download_analyze` / `download.analyze.<p>` | 1 | `download_analysis:{analysis_id}` | trước khi đọc URL | sau khi lưu analysis | đọc URL lỗi |
| Kênh analyze | `download_channel_analyze` / `download.channel_analyze.<p>` | `max_videos` (1..200) | `download_analysis:{analysis_id}` | sau khi kiểm URL kênh | `actual_quantity = số video lưu` | liệt kê lỗi |
| Single tải | `download_media` / `download.media` | phút (duration/60; không rõ → 10) | `download_media:{job_id}` | `start_single` | `execute` xong, theo duration đo được | lỗi/huỷ/xoá job/recovery/dispatch lỗi |
| Batch tải | `download_media` / `download.media` | như trên, từng item | `download_batch_item:{item_id}` | `start_batch` (cả batch hoặc không gì) | `execute` xong từng item | lỗi item, skipped, huỷ, recovery, `_fail_batch_authorization` |

- **Tài khoản free:** `check_free_quota` (mặc định `FREE_ANALYZE_QUOTA=3`, kênh theo `FREE_CHANNEL_ANALYZE_QUOTA`) chạy ở đầu analyze single/kênh và lần nữa trong `claim_download_quote` (dưới khoá theo user). Khoản đã trả không tính lượt.
- **Batch đủ tiền:** cộng `quote.maximum_credits` mọi item so với số dư trước khi tạo bất cứ gì.
- **`/{id}/complete`** (client tự tải): job completed + `settle_job_media_charge`.

---

## 16. Lỗi: đi từ dưới lên + bảng mã HTTP

### 16.1 Single analyze

```
yt-dlp / httpx / TikHub / proxy raise
        ▼
handlers/<p>.analyze: except Exception → AppError
        ├─ XHS: handle_xiaohongshu_failure trước
        ├─ còn lại: classify_download_error(exc, platform)   (đọc chữ trong lỗi → code)
        └─ Douyin/XHS: ACCESS_BLOCKED → download_failed (không private hint)
        ▼
analyze_single: except AppError → trả tiền, xoá row
        ├─ ACCESS_BLOCKED → 200 private hint
        └─ _analyze_failed → _ANALYZE_STATUS hoặc 502 download_failed
```

### 16.2 Tải (single + item batch)

```
handlers/<p>.download (trừ XHS): không bắt lỗi
        ▼
execute_download_job: AppError giữ nguyên ; khác → classify_download_error
        → job failed (error_code, error_message) + trả tiền
        ▼ (batch)
_finish_item: item failed với code của job ; cookies_required → dừng batch
```

### 16.3 Kênh

```
handlers/<p>.parse_channel_url / list_channel: không bắt lỗi
        ▼
analyze_channel
  bước kiểm URL:  ChannelListError → 400 + code ; AppError → _channel_failed
  bước liệt kê:   ChannelListError / AppError / khác (classify_download_error) → trả tiền, xoá row → _channel_failed
```

### 16.4 `classify_download_error` (`domain/errors.py:196`)

Đọc chữ thường trong lỗi: có cookie/login/sign in… → `cookies_required`; 429/rate limit… → `download_rate_limited`; "format is not available"… → `download_format_unavailable`; private/removed/404… → `download_private_or_removed`; geo / còn lại → `download_failed`. Message = `MESSAGES[code]` + câu riêng theo nền tảng.

### 16.5 Bảng mã HTTP hay gặp

| Code | HTTP | Ở đâu |
|---|---|---|
| `unsupported_platform` | 400 | analyze single, kênh, start, batch item |
| `invalid_channel_url`, `channel_list_unsupported`, `channel_not_found`, `invalid_cursor`, `cookies_required`, `csrf_failed` | 400 | kênh |
| `rights_required`, `cdn_url_rejected`, `project_id_required`, `folder_key_required`, `invalid_folder_key`, `empty_batch`, `batch_too_large` | 400 | start / batch |
| `quote_required`, `quote_not_found`, các lỗi pricing khác | 400 | billing |
| `insufficient_credits` | 402 | claim |
| `batch_insufficient_credits` | 402 | batch (trước khi tạo gì) |
| `free_quota_exhausted` | 403 | analyze single / kênh |
| `not_found` | 404 | analysis / project / quote / batch / job |
| `quote_already_used`, `charge_idempotency_conflict` | 409 | claim |
| `xiaohongshu_media_type_unsupported` | 422 | analyze single |
| `download_rate_limited`, `bilibili_space_blocked` | 429 | analyze single / kênh |
| `download_failed`, `xiaohongshu_resolve_failed`, `bilibili_space_failed` | 502 | analyze single / kênh |
| `download_platform_unavailable` | 503 | kênh (TikHub tắt) |
| `download_dispatch_failed`, `batch_authorization_failed` | 503 | không khởi động được thread |
| 200 + `access_type` private | 200 | analyze single bị chặn (trừ Douyin, XHS) |

---

## 17. Bảng tra nền tảng × flow

| Nền tảng | Analyze single | Tải single | Liệt kê kênh | Batch chạy song song? |
|---|---|---|---|---|
| Douyin | TikHub | TikHub → `_extract_download`; tối đa 2 job cùng lúc | TikHub | Không (1 mình) |
| TikTok | TikHub | TikHub | TikHub | Không |
| Kuaishou | TikHub | TikHub | TikHub (nhận cả 快手号 / id) | Không |
| YouTube | Direct (+cookie admin) | `direct.download` → `downloader.download` (+cookie) | Direct (yt-dlp flat) | **Có** |
| Bilibili | Proxy (`extract_bilibili_info`, cache) | Proxy → `downloader.download(resolved_info)` từ IP server | Direct (`channel/bilibili`) | **Có** |
| Facebook | Direct | Direct | Direct (curl_cffi + GraphQL) | Không |
| X | Direct | Direct | — (`channel_list_unsupported`) | Không |
| Instagram | TikHub (mặc định) / Direct | TikHub / Direct | TikHub (mặc định) / Direct (trang đầu) | Không |
| Xiaohongshu | TikHub (mặc định) / Proxy | TikHub / Proxy (`download_xiaohongshu_single`) | TikHub | Không |

Tải item kênh: worker dùng `media_url_for_item` → thường là **link CDN** (TikHub lưu formats/cdn_url). TikHub `base.download` và XHS proxy nhận link CDN thì tải thẳng; Direct (Instagram để Direct) để yt-dlp generic tải link CDN.

---

## 18. PR #248 đã đổi gì

### 18.1 21 commit

| # | Commit | Nội dung |
|---|---|---|
| 1 | add Platform and DownloadFlow constants | thêm `domain/download/constants.py`; `download_sources.py`, `platforms.py`, 4 lớp TikHub dùng hằng thay chuỗi |
| 2 | route single analyze and download through per-platform handlers | thêm `handlers/` 9 file, `direct.py`, `fetch.py`, `domain/download/options.py`, `domain/download/mappers/xiaohongshu.py`; `bilibili_detail.py` → `proxy_platforms/bilibili.py`; `xiaohongshu.py` → `proxy_platforms/xiaohongshu.py`; bỏ `platform_fetch.py`; router single −194 dòng; `pipeline/source.py` gọi chung đường tải |
| 3 | remove unused Douyin limit, proxy helpers and resolve_owned_start url | `douyin_rate_limit.py` chỉ còn semaphore tải; `proxy_pool.py` bỏ helper thừa; `resolve_owned_start` bỏ tham số url; `.env.docker.example` bỏ 1 biến |
| 4 | **fix**: check free analyze quota before reserving credits | `check_free_quota` ở đầu analyze |
| 5 | move Bilibili extraction and cache retry out of shared downloader | `proxy_platforms/bilibili.py` nhận `extract_bilibili_info` + `download_bilibili` (extract lại 1 lần khi info cache hỏng); `downloader` nhận `resolved_info`, bỏ phần riêng Bilibili; `download_cli --info-file`; `run_in_subprocess(url, info)` |
| 6 | **fix**: keep xiaohongshu_resolve_failed code on analyze | `_ANALYZE_STATUS` thêm code này |
| 7 | pick analyze flow inside _analyze; drop dead error path | `analyze.py` gọn; `download_sources.py` |
| 8 | make Platform and DownloadFlow StrEnums | |
| 9 | rename fetch.py to download_single.py; move DownloadOptions to services | `options.py` sang `services/download/` (sau đó `download_single.py` gộp vào `handlers/__init__.py`) |
| 10 | **fix**: let the XHS proxy flow download channel CDN links | `download_xiaohongshu_single` tải thẳng link không phải XHS; handler XHS chỉ truyền url |
| 11 | move single download start out of the router | thêm `services/download/start.py` (sau đổi tên `single.py`); router single −247 dòng |
| 12 | drop redundant checks and flow aliases; share utcnow | `execute.py`, `download_sources.py`, `start.py` gọn; thêm `core/clock.py` (commit 15 bỏ) |
| 13 | replace current_method and uses_tikhub with pick_flow and pick_channel_flow | `download_sources.py`, `tikhub_platforms/__init__.py` |
| 14 | merge single service into single.py; platform dispatch in handlers | `start.py` → `single.py` (thêm `analyze_single`); bỏ `analyze.py`; `download_single.py` → `handlers/__init__.py` (`analyze`/`download`) |
| 15 | drop core/clock.py; keep local _utcnow helpers | mỗi file tự giữ `_utcnow` |
| 16 | move channel analyze into services/download/batch.py | `analyze_channel`; router `/channel/analyze` 1 dòng; bảng `_CHANNEL_STATUS`; billing theo khuôn single |
| 17 | channel list through handlers + pick_channel_flow; drop channel adapters | `handlers.parse_channel_url`/`list_channel`; bỏ `channel_reader_for`, `supports_channel`, `ChannelListAdapter`, 4 adapter, `_CHANNEL_ADAPTERS`, `get_channel_adapter`, `platform_supports_channel_list`; `/platforms` dùng `pick_channel_flow` |
| 18 | use Platform constants for parallel batch platforms | `_PARALLEL_PLATFORMS` |
| 19 | move batch start into services/download/batch.py | `start_batch`, `_PreparedItem`, `_fail_batch_authorization`; bỏ `allowed_dest` + bản `_require_owned_project_for_download` thứ 2 |
| 20 | drop BE-100 compat shims | xoá `services/download_batch.py`, `download_dedupe.py`, `download_platforms.py` |
| 21 | drop unused channel_list from the platform catalog | |

### 18.2 File thêm / xoá

| Thêm | Đổi chỗ | Xoá |
|---|---|---|
| `domain/download/constants.py` | `services/download/bilibili_detail.py` → `proxy_platforms/bilibili.py` | `services/download/analyze.py` |
| `domain/download/mappers/xiaohongshu.py` (tách từ XHS proxy) | `services/download/xiaohongshu.py` → `proxy_platforms/xiaohongshu.py` | `services/download/platform_fetch.py` |
| `services/download/handlers/` (10 file) | | `services/download_batch.py` |
| `services/download/direct.py` | | `services/download_dedupe.py` |
| `services/download/options.py` | | `services/download_platforms.py` |
| `services/download/single.py` | | |
| `services/download/proxy_platforms/__init__.py` | | |

Thêm rồi bỏ trong cùng PR: `services/download/fetch.py` / `download_single.py` (→ `handlers/__init__.py`), `services/download/start.py` (→ `single.py`), `core/clock.py`.

Router gọn: `api/download/single.py` −435 dòng, `api/download/channel.py` −247, `api/download/batch.py` −314. `services/download/platforms.py` −218 (bỏ adapter).

### 18.3 Hành vi đã đổi (có chủ đích)

| Trước | Sau |
|---|---|
| Free quota kiểm sau khi giữ tiền | Kiểm trước (commit 4) |
| XHS proxy nhận link CDN kênh → `invalid_url` | Tải thẳng (commit 10) |
| Kênh: TikHub tắt → lặng lẽ chuyển adapter riêng (Instagram) hoặc 400 `channel_list_unsupported` | 503 `download_platform_unavailable`, trước khi tính tiền |
| `/platforms` `channel_list` = catalog **hoặc** TikHub đang bật | = có flow kênh (`pick_channel_flow`), không phụ thuộc key |
| Kênh: lỗi giữ tiền không phải `PricingError` (vd free quota lúc claim) → 502 + bỏ lại row rác | Xoá row, trả mã billing (403…) |
| Kênh: chỉ lỗi chung mới log | Mọi lỗi liệt kê đều `log.warning` |

---

## 19. Chỗ còn lệch / cần lưu ý

1. **Single analyze khi TikHub tắt** → handler bắt `AppError("download_platform_unavailable")`, `classify_download_error` đổi thành `download_failed` → 502 sau khi đã giữ rồi trả tiền. Kênh thì trả 503 trước tính tiền. 3 test `test_analyze_through_tikhub_without_tikhub_fails_before_any_row` (Kuaishou, XHS, Instagram) đang fail vì chờ 503 — owner để sửa sau.
2. **Semaphore Douyin vẫn ở `execute.py`** (`is_douyin` + `download_semaphore`), chưa chuyển về handler Douyin.
3. **Cookie YouTube** vẫn tự đoán theo platform trong `direct.py` và `pipeline/downloader.py`.
4. **Instagram tải item kênh khi single = Direct**: link CDN đi yt-dlp generic, không có `ydl_options` riêng như TikHub `_download_cdn`.
5. **XHS link rút gọn**: log analyze ghi `note_id=-`; cache nguồn Project tách đôi giữa link rút gọn và link đầy đủ. 2 test `xhslink.com` đang fail sẵn.
6. **Batch không có `find_reusable_job`**: chọn lại video đã tải sẽ tải lại (FE thấy `dedupe_status` để cảnh báo).
7. **`detail_cache`** dùng chung TikHub + Bilibili proxy + XHS proxy.
8. **Docs repo lỗi thời** (không sửa trong PR): `docs/api-contracts/download-api.md` (adapter, `channel_list`), `docs/dev/setup.md` (thêm nền tảng: `_CHANNEL_ADAPTERS`), `docs/dev/download-smoke.md`.
9. **Test fail sẵn trên nhánh, không do PR** (Windows local): `test_download_artifact_cleanup` ×5, `test_cleanup_downloads_script` ×4, `test_downloader::test_outtmpl_caps_long_id_under_filename_limit`, cộng mục 1 và 5.
