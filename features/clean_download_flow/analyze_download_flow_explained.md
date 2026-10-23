# Luồng Analyze + Tải single — giải thích chi tiết

> Viết 2026-10-23 theo code nhánh `refactor/clean-analyze-dowload-flow` (sau khi đổi `fetch.py` → `download_single.py`, `options.py` → `services/download/`, constants → `StrEnum`).
> Đường dẫn đều tính từ `backend/app/`. Số dòng là số dòng lúc viết, có thể lệch vài dòng khi code đổi.

## Mục lục

1. [Bức tranh tổng](#1-bức-tranh-tổng)
2. [Khái niệm cần biết trước](#2-khái-niệm-cần-biết-trước)
3. [Luồng ANALYZE](#3-luồng-analyze)
4. [Luồng TẢI (Download page)](#4-luồng-tải-download-page)
5. [Luồng TẢI nguồn Project](#5-luồng-tải-nguồn-project)
6. [Ba flow: TikHub / Proxy / Direct](#6-ba-flow-tikhub--proxy--direct)
7. [Bộ máy tải chung `pipeline/downloader.py`](#7-bộ-máy-tải-chung-pipelinedownloaderpy)
8. [Lỗi đi từ dưới lên thế nào](#8-lỗi-đi-từ-dưới-lên-thế-nào)
9. [Bảng tra: nền tảng × flow](#9-bảng-tra-nền-tảng--flow)
10. [Chỗ còn lệch / cần lưu ý](#10-chỗ-còn-lệch--cần-lưu-ý)

---

## 1. Bức tranh tổng

Người dùng làm 2 bước: **Phân tích** (xem video có gì, chất lượng nào) → **Tải** (tải file về).

```
 FE                      BACKEND
 ───────────────────────────────────────────────────────────────────────────────
 [Phân tích]  POST /api/download/analyze
                │
                ▼
              api/download/single.py ── analyze_download_url()      (router: chỉ nhận/trả)
                │
                ▼
              services/download/analyze.py ── analyze_single()      (tính tiền + lưu kết quả)
                │                    └── _analyze()                 (chọn flow + match platform)
                ▼
              services/download/handlers/<nền tảng>.py ── analyze(url, flow)   (match flow)
                │
                ├── tikhub_platforms/   (gọi API TikHub)
                ├── proxy_platforms/    (đọc trang qua proxy pool)
                └── direct.py           (yt-dlp từ IP server)
                │
                ▼
              trả AnalyzeResponse (title, thumbnail, chất lượng…) + analysis_id

 [Tải]        POST /api/download/start  (gửi analysis_id)
                │
                ▼
              api/download/single.py ── start_download()            (tạo DownloadJob + giữ tiền)
                │  start_download_background(job.id)  → thread nền
                ▼
              services/download/execute.py ── execute_download_job() (chạy job, cập nhật DB)
                │
                ▼
              services/download/download_single.py ── download_single()  (chọn flow + match platform)
                │
                ▼
              handlers/<nền tảng>.py ── download(url, job_id, flow, options)  (match flow)
                │
                ├── tikhub_platforms/ ─┐
                ├── proxy_platforms/  ─┼──▶ pipeline/downloader.py  (yt-dlp tải file thật)
                └── direct.py        ─┘
                │
                ▼
              {path, meta} → execute.py lưu file, settle tiền, job = completed
```

Nguồn **Project** (thêm video bằng link khi tạo project) đi đường riêng tới `pipeline/source.py`, nhưng **gọi cùng `download_single()`** — xem mục 5.

---

## 2. Khái niệm cần biết trước

| Khái niệm | Nghĩa | Ở đâu |
|---|---|---|
| **platform** | Tên nền tảng: `douyin`, `tiktok`, `youtube`, `bilibili`, `facebook`, `x`, `instagram`, `xiaohongshu`, `kuaishou` | `domain/download/constants.py` `Platform` |
| **flow** | Cách lấy video: `tikhub`, `proxy`, `direct` | `domain/download/constants.py` `DownloadFlow` |
| **pick_flow** | Đọc admin đã chọn flow nào cho nền tảng đó (trang admin Download > Nguồn tải) | `services/download/download_sources.py` |
| **handler** | 1 file / nền tảng, nhận `flow` rồi `match flow` gọi đúng chỗ, tự đổi lỗi thành `AppError` | `services/download/handlers/` |
| **info** | dict kiểu yt-dlp (`title`, `duration`, `formats`…) — kết quả analyze | các flow trả về |
| **AppError** | Lỗi nghiệp vụ có `code` (vd `download_failed`) + `user_message` tiếng Việt | `domain/errors.py` |
| **quote / charge** | Báo giá (FE hỏi trước) → giữ tiền (claim/reserve) → trừ thật (settle) hoặc trả lại (release) | `application/download_billing.py` |
| **DownloadOptions** | 6 tham số của một lần tải, gom lại để truyền xuống | `services/download/options.py` |

**Constants là `StrEnum`:** `Platform.X == "x"` là `True`, `f"{Platform.XIAOHONGSHU}"` ra `"xiaohongshu"`, dùng làm key dict hay so với chuỗi từ DB đều được.

```python
class Platform(StrEnum):
    DOUYIN = "douyin"
    ...
class DownloadFlow(StrEnum):
    TIKHUB = "tikhub"   # API TikHub
    PROXY = "proxy"     # trang của nền tảng, qua proxy pool
    DIRECT = "direct"   # yt-dlp từ IP server
```

### `pick_flow` lấy flow thế nào

`services/download/download_sources.py`

```python
DOWNLOAD_METHODS = {
    Platform.DOUYIN:      {SINGLE: (TIKHUB,),        BATCH: (TIKHUB,)},
    Platform.YOUTUBE:     {SINGLE: (DIRECT,),        BATCH: (DIRECT,)},
    Platform.BILIBILI:    {SINGLE: (PROXY,),         BATCH: (DIRECT,)},
    Platform.INSTAGRAM:   {SINGLE: (TIKHUB, DIRECT), BATCH: (TIKHUB, DIRECT)},
    Platform.XIAOHONGSHU: {SINGLE: (TIKHUB, PROXY),  BATCH: (TIKHUB,)},
    ...
}
```

- Tuple = các flow admin được chọn, **phần tử đầu là mặc định**.
- `current_method(platform, kind, db)`:
  - Chỉ có 1 lựa chọn → trả luôn, **không đọc DB**.
  - Có ≥ 2 lựa chọn → đọc bảng `download_sources` (row admin đã lưu); không có row hoặc giá trị không còn hợp lệ → mặc định.
  - `db=None` → tự mở `SessionLocal()` rồi đóng (luồng tải chạy trong thread không có session sẵn).
- `pick_flow(platform, db)` = `current_method(platform, SINGLE, db)`.

```
pick_flow("xiaohongshu", db)
   └─ current_method("xiaohongshu", "single", db)
        ├─ methods = ("tikhub", "proxy")        ← 2 lựa chọn → đọc DB
        ├─ row = DownloadSource(platform="xiaohongshu", kind="single")
        └─ row.method = "proxy" ∈ methods → "proxy"
```

---

## 3. Luồng ANALYZE

### 3.1 Sơ đồ

```
POST /api/download/analyze {url, quote_id}
│
├─ api/download/single.py  analyze_download_url()          dòng 165–176
│     return analyze_single(db, user, payload)
│
└─ services/download/analyze.py  analyze_single()          dòng 91–170
      │
      ├─ 1. url.strip(), rỗng → 400 unsupported_platform
      ├─ 2. platform = detect_platform(url); None → 400 unsupported_platform
      ├─ 3. check_free_quota()       (tài khoản free còn lượt không)  → lỗi: billing HTTP
      ├─ 4. require_quote_id()       (có quote_id hợp lệ)              → lỗi: billing HTTP
      ├─ 5. allocate_analysis()      tạo row DownloadAnalysis (trạng thái chờ)
      ├─ 6. claim_download_quote()   GIỮ TIỀN theo giá đã báo          → lỗi: xoá row, billing HTTP
      │
      ├─ 7. info = _analyze(db, platform, url)                     dòng 61–82
      │       ├─ flow = pick_flow(platform, db)
      │       └─ match platform → handlers/<p>.analyze(url, flow)
      │                              └─ match flow → tikhub / proxy / direct
      │
      │     lỗi AppError ──▶ release tiền, xoá row
      │                       ├─ code ∈ {cookies_required, download_private_or_removed}
      │                       │     → 200 "private hint" (gợi ý video riêng tư)
      │                       └─ khác → _analyze_failed(err)
      │                                  ├─ code ∈ _ANALYZE_STATUS → status riêng, giữ code
      │                                  └─ khác → 502 download_failed (message của handler)
      │
      ├─ 8. response = _build_response(info, url, platform, ...)  (info → AnalyzeResponse)
      ├─ 9. persist_single_analysis()  lưu response vào row
      ├─ 10. settle_download_charge()  TRỪ TIỀN THẬT
      └─ 11. response.analysis_id = row.id → trả FE
```

### 3.2 `analyze.py` từng dòng

**Phần đầu file (dòng 1–58)**

| Dòng | Code | Giải thích |
|---|---|---|
| 1–5 | docstring | File này: tính tiền, lưu, trả lời. Đọc URL là việc của handler. |
| 13–22 | import `download_billing` | Các hàm tính tiền: `check_free_quota`, `claim_download_quote`, `settle_download_charge`, `release_download_charge`… |
| 24 | `AnalyzeRequest, AnalyzeResponse` | Kiểu request/response (Pydantic) |
| 25 | `_build_response, _private_hint_response` | Đổi `info` → response; response "video riêng tư" |
| 26 | `ACCESS_BLOCKED_CODES, AppError` | `ACCESS_BLOCKED_CODES = {"cookies_required", "download_private_or_removed"}` |
| 30 | `detect_platform` | URL → tên nền tảng (dựa vào hostname) |
| 31 | `allocate_analysis, persist_single_analysis` | Tạo row, lưu kết quả vào row |
| 32 | `pick_flow` | Đọc flow admin chọn |
| 33–43 | import 9 handler | Mỗi nền tảng 1 module |
| 48–54 | `_ANALYZE_STATUS` | Mã lỗi nào được trả **nguyên code** cho FE, kèm HTTP status: `download_rate_limited` 429, `xiaohongshu_media_type_unsupported` 422, `xiaohongshu_resolve_failed` 502. Mã khác → `download_failed`. |
| 57–58 | `_error()` | Tạo `HTTPException(status, {"code", "message"})` — format lỗi FE đọc |

**`_analyze(db, platform, url)` (dòng 61–82)**

| Dòng | Giải thích |
|---|---|
| 63 | `flow = pick_flow(platform, db)` — đọc flow admin chọn, dùng session của request |
| 64–82 | `match platform` → gọi `handlers/<p>.analyze(url, flow)`. Không có `case _` vì `detect_platform` chỉ trả 9 tên này. |

**`_analyze_failed(err)` (dòng 85–88)** — `AppError` → `HTTPException`. Code nằm trong `_ANALYZE_STATUS` thì giữ code + status riêng; không thì 502 `download_failed` (message vẫn là của handler).

**`analyze_single(db, user, payload)` (dòng 91–170)**

| Dòng | Code | Giải thích |
|---|---|---|
| 97–99 | `url = payload.url.strip()` | URL rỗng → 400 |
| 100–102 | `detect_platform(url)` | Không nhận ra nền tảng → 400 kèm danh sách nền tảng hỗ trợ |
| 103–107 | `check_free_quota(...)`; `db.commit()` | Tài khoản free hết lượt → lỗi. Hàm này **khoá row theo user**; `commit` để nhả khoá |
| 109–112 | `require_quote_id(...)` | Bắt buộc có `quote_id` (FE đã hỏi giá) |
| 114–121 | `allocate_analysis(...)`; `commit` | Tạo row `DownloadAnalysis` trước, vì khoản giữ tiền gắn theo `analysis_id` |
| 122–136 | `claim_download_quote(...)` | **Giữ tiền** đúng giá trong quote. Lỗi (không đủ tiền, quote hết hạn…) → xoá row, trả lỗi billing |
| 137–139 | `info = _analyze(db, platform, url)` | Đọc video qua handler |
| 140–146 | `except AppError` → `log.warning` | Log `platform`, `code` và lỗi gốc (`__cause__`) |
| 147–149 | `release_download_charge`; `db.delete(row)`; `commit` | **Trả tiền** + xoá row: user không mất tiền khi analyze lỗi |
| 150–156 | `if err.code in ACCESS_BLOCKED_CODES` | Video cần đăng nhập / riêng tư → trả **200** với gợi ý (handler Douyin/XHS đã đổi những code này thành `download_failed` nên không tới đây) |
| 157 | `raise _analyze_failed(err)` | Lỗi khác → HTTP lỗi |
| 159–165 | `_build_response(info, ...)` | `info` → `AnalyzeResponse` (title, thumbnail, danh sách chất lượng/định dạng…) |
| 166–167 | `persist_single_analysis(...)`; `commit` | Lưu kết quả vào row (để `/start` dùng lại) |
| 168 | `settle_download_charge` | **Trừ tiền thật** |
| 169–170 | `response.analysis_id = row.id` | FE dùng `analysis_id` này khi bấm Tải |

**Vì sao giữ tiền trước rồi mới analyze?** Analyze gọi TikHub là tốn tiền thật. Giữ tiền trước để: user hết tiền không gọi được; 10 request cùng lúc với 1 credit thì chỉ 1 cái giữ được. Lỗi thì `release`, thành công thì `settle` — giống ngân hàng giữ tiền thẻ.

### 3.3 Handler analyze — ví dụ từng loại

**Loại 1 — chỉ TikHub (`handlers/douyin.py`; TikTok, Kuaishou tương tự)**

```python
def analyze(url, flow):
    try:
        match flow:
            case DownloadFlow.TIKHUB:
                return tikhub_platforms.analyze(PLATFORM, url)
            case _:
                raise ValueError(f"{PLATFORM} has no {flow} flow")
    except Exception as exc:
        err = classify_download_error(exc, platform=PLATFORM)   # lỗi bất kỳ → AppError
        if err.code in ACCESS_BLOCKED_CODES:
            # Douyin: không trả "private hint", trả lỗi chung (owner chốt 2026-10-09)
            raise AppError("download_failed", _ANALYZE_BLOCKED_MESSAGE) from exc
        raise err from exc
```

**Loại 2 — chỉ Direct (`handlers/youtube.py`; Facebook, X tương tự)**

```python
def analyze(url, flow):
    try:
        match flow:
            case DownloadFlow.DIRECT:
                return direct.analyze(url, PLATFORM)
            case _:
                raise ValueError(...)
    except Exception as exc:
        raise classify_download_error(exc, platform=PLATFORM) from exc
```

**Loại 3 — 2 flow (`handlers/instagram.py`: TikHub | Direct)** — giống trên, thêm 1 `case`.

**Loại 4 — Proxy (`handlers/bilibili.py`)**

```python
case DownloadFlow.PROXY:
    # có cache, để lần tải ngay sau dùng lại
    info, _from_cache = bilibili_proxy.extract_bilibili_info(url, dict(direct.EXTRACT_OPTS))
    return info
```

**Loại 5 — Xiaohongshu (`handlers/xiaohongshu.py`: TikHub | Proxy)** — phức tạp nhất:

```python
def analyze(url, flow):
    try:
        match flow:
            case DownloadFlow.TIKHUB:
                info = tikhub_platforms.analyze(PLATFORM, url)
            case DownloadFlow.PROXY:
                info = xhs_proxy.extract_xiaohongshu_info(url)   # proxy module tự giải link rút gọn
            case _:
                raise ValueError(...)
    except Exception as exc:
        err = (xhs_proxy.handle_xiaohongshu_failure(exc, operation="analyze", url=url)  # lỗi riêng XHS
               or classify_download_error(exc, platform=PLATFORM))                       # không khớp → lỗi chung
        if err.code in ACCESS_BLOCKED_CODES:
            raise AppError("download_failed", err.user_message) from exc                # XHS không có private hint
        raise err from exc
    xhs_proxy.log_xiaohongshu_request("analyze", url)   # mỗi lần analyze XHS có 1 dòng log xhs_request
    return info
```

Handler không biết URL là link bài, link rút gọn hay link CDN — chỉ `match flow` rồi truyền nguyên `url`. Mọi xử lý URL XHS nằm trong `proxy_platforms/xiaohongshu.py`.

---

## 4. Luồng TẢI (Download page)

### 4.1 Sơ đồ

```
POST /api/download/start {analysis_id | analysis_item_id, quote_id, quality, format, destination…}
│
├─ api/download/single.py  start_download()                         dòng 218–425
│     ├─ rights_confirmed?  analysis_id hoặc analysis_item_id?      (không có → cdn_url_rejected)
│     ├─ resolve_owned_start()  → page_url, platform, title…         (analysis phải của user, chưa hết hạn)
│     ├─ require_quote_id()
│     ├─ kiểm tra destination: library | project | folder
│     ├─ find_reusable_job()  → bấm Start lại: trả job cũ, không tạo job mới
│     ├─ resolve_download_quote()  → số lượng tính tiền
│     ├─ tạo DownloadJob(status=queued, source_url=page_url, platform…)
│     ├─ claim_media_quote()  GIỮ TIỀN media
│     └─ start_download_background(job.id)  → threading.Thread(daemon) → execute_download_job(job_id)
│           lỗi khởi động thread → job failed + trả tiền + 503
│
└─ services/download/execute.py  execute_download_job(job_id)       dòng 293–569  (chạy trong thread)
      ├─ đọc job; status != queued → bỏ; đã huỷ → failed + trả tiền
      ├─ job.status = downloading
      ├─ source_url = job.source_url
      │    nếu là item của danh sách kênh: source_url = media_url_for_item(item, quality)
      │       → link CDN theo chất lượng (nếu kênh lưu formats) / cdn_url / page URL
      ├─ output_dir = resolve_output_dir(job)
      ├─ Douyin: semaphore tối đa 2 job cùng lúc (hết chỗ → failed download_rate_limited)
      ├─ Heartbeat(job_id).start()   (đánh dấu job còn sống khi yt-dlp im lặng)
      │
      ├─ result = download_single(platform, source_url, job_id, DownloadOptions(
      │                output_dir, quality, media_format, progress_hook=_progress_hook))
      │
      ├─ thành công:
      │    ├─ persist_download_media()  (project: upload S3 + verify; library/folder: giữ path)
      │    ├─ kiểm tra lại: job đã bị huỷ / recovery đã đóng? → dọn file, trả tiền
      │    ├─ job.status = completed, file_path, size, title, duration, thumbnail…
      │    ├─ settle_job_media_charge()   TRỪ TIỀN THẬT (theo duration đo được)
      │    └─ try_materialize_original_thumbnail()
      │
      ├─ DownloadCancelled → failed "Download đã bị hủy." + trả tiền
      └─ Exception khác → AppError (giữ nguyên nếu đã là AppError, không thì classify_download_error)
             → job failed (error_code, error_message) + trả tiền
```

### 4.2 `download_single.py` từng dòng

```python
def download_single(platform, url, job_id, options, operation="download"):
    """``{path, meta}`` cho *url*, qua flow admin chọn."""
    flow = pick_flow(platform)          # không có db → current_method tự mở session nếu cần
    match platform:
        case Platform.DOUYIN:      return douyin.download(url, job_id, flow, options)
        case Platform.TIKTOK:      return tiktok.download(url, job_id, flow, options)
        case Platform.YOUTUBE:     return youtube.download(url, job_id, flow, options)
        case Platform.BILIBILI:    return bilibili.download(url, job_id, flow, options)
        case Platform.FACEBOOK:    return facebook.download(url, job_id, flow, options)
        case Platform.X:           return x.download(url, job_id, flow, options)
        case Platform.INSTAGRAM:   return instagram.download(url, job_id, flow, options)
        case Platform.XIAOHONGSHU: return xiaohongshu.download(url, job_id, flow, options, operation)
        case Platform.KUAISHOU:    return kuaishou.download(url, job_id, flow, options)
        case _:                    raise AppError("unsupported_source")
```

| Điểm | Giải thích |
|---|---|
| Ai gọi | `execute.py` (job Download) và `pipeline/source.py` (nguồn Project) |
| `operation` | Chỉ XHS dùng: ghi vào log `xhs_request operation=download|source` |
| `case _` | Có ở đây (khác `_analyze`) vì nguồn Project có thể đưa URL không nhận ra nền tảng (`platform=None`) |
| Trả về | `{"path": "<file đã tải>", "meta": {title, duration, width, height, thumbnail, vcodec…}}` |

### 4.3 `DownloadOptions`

```python
@dataclass(frozen=True)
class DownloadOptions:
    output_dir: Path | None                    # thư mục lưu
    quality: str | None = None                 # "1080p"… user chọn
    media_format: str | None = None            # "mp4"/"mp3"; None = nguồn Project, để yt-dlp tự chọn
    progress_hook: Callable | None = None      # báo % về DB
    max_filesize_bytes: int | None = None      # giới hạn dung lượng (chỉ nguồn Project)
    run_in_subprocess: Callable | None = None  # nguồn Project đang chạy: tải trong subprocess để kill được
```

| Field | Download page (`execute.py`) | Nguồn Project (`source.py`) |
|---|---|---|
| `output_dir` | ✓ | ✓ |
| `quality` | ✓ | tuỳ |
| `media_format` | ✓ | — (None) |
| `progress_hook` | ✓ | tuỳ |
| `max_filesize_bytes` | — | ✓ |
| `run_in_subprocess` | — | ✓ khi project đang chạy |

### 4.4 Handler download — theo nền tảng

| Handler | `download()` |
|---|---|
| douyin / tiktok / kuaishou | `TIKHUB` → `tikhub_platforms.download(PLATFORM, url, job_id, options)` |
| youtube / facebook / x | `DIRECT` → `direct.download(url, job_id, options)` |
| instagram | `TIKHUB` → tikhub · `DIRECT` → direct |
| bilibili | `PROXY` → `bilibili_proxy.download_bilibili(url, job_id, output_dir=…, …)` |
| xiaohongshu | `TIKHUB` → tikhub · `PROXY` → `xhs_proxy.download_xiaohongshu_single(url, …)` + đổi lỗi riêng XHS |

Handler `download` (trừ XHS) **không đổi lỗi** — lỗi bay thẳng lên `execute.py`, ở đó `classify_download_error` đổi thành `AppError`.

XHS `download` có xử lý lỗi riêng:

```python
except _DOWNLOAD_FAILURES as exc:          # AppError, XiaohongshuExtractError, httpx.HTTPError, DownloadError
    if isinstance(exc, AppError) and exc.code not in _REREAD_CODES:
        raise                              # lỗi đã là kết quả cuối (quá dung lượng, cookie…) → để nguyên
    err = xhs_proxy.handle_xiaohongshu_failure(exc, operation=operation, url=url)   # đọc lại trang để biết lỗi gì
    if err is None:
        raise
    raise err from exc
```

---

## 5. Luồng TẢI nguồn Project

```
Tạo project bằng link / ROI preview
│
└─ pipeline/source.py  ingest_url(url, project_id, files, max_file_bytes, …)
      ├─ cache_key = source_cache.make_cache_key(url, quality)
      ├─ cache hit → copy file từ storage/media_cache/ → xong (không tải)
      └─ cache miss → _download_source(url, project_id, output_dir, max_file_bytes, …)
            ├─ project đang chạy? → raise nếu đã bấm Dừng
            ├─ run_in_subprocess = hàm chạy yt-dlp trong subprocess (download_cli) để kill được
            └─ download_single(detect_platform(url), url, project_id,
                   DownloadOptions(output_dir, quality, progress_hook,
                                   max_filesize_bytes=max_file_bytes,
                                   run_in_subprocess=None nếu không có run đang chạy),
                   operation="source")
            → kiểm tra duration/size → put vào cache
```

Khác với Download page:
- Không có analysis / billing ở bước này (billing nguồn Project tính ở chỗ khác).
- `job_id` truyền vào là `project_id` (dùng đặt tên file).
- Có cache dùng chung giữa các project.
- `run_in_subprocess`: `direct.download` và `download_bilibili` gọi nó thay vì tải trong process; TikHub vẫn tải trong process.

---

## 6. Ba flow: TikHub / Proxy / Direct

Mỗi flow có 2 bước: **(1) lấy data** (link CDN, định dạng) → **(2) tải file**. Bước (2) của cả 3 đều dùng `pipeline/downloader.py` (yt-dlp, IP server).

```
Direct : URL trang ───────────────────────────────────▶ downloader: yt-dlp đọc trang + tải
TikHub : URL trang ─▶ API TikHub ─▶ link CDN ─────────▶ downloader: yt-dlp tải link CDN
Proxy  : URL trang ─▶ proxy pool ─▶ link CDN / info ──▶ downloader: yt-dlp tải link CDN / từ info
```

### 6.1 TikHub — `tikhub_platforms/`

```
tikhub_platforms/__init__.py
  analyze(name, url)
    ├─ reader = _reader(name)          ← platform_for(name): None nếu chưa có TIKHUB_API_KEY
    │                                     → AppError("download_platform_unavailable")
    ├─ info = reader.info(url)         ← base.info → get_detail → info_from_aweme (mapper)
    ├─ info không phải dict → AppError("download_private_or_removed")
    └─ info không có formats → AppError("download_format_unavailable")

  download(name, url, job_id, options)
    └─ reader.download(url, job_id, output_dir=…, quality=…, media_format=options.media_format or "mp4", …)

tikhub_platforms/base.py  BaseTikHubPlatform
  get_detail(url)
    ├─ detail_cache.get(cache_key)  → có thì trả (analyze rồi tải ngay không gọi TikHub 2 lần)
    ├─ TikHub(api_key).request(client, url)   ← lớp con (douyin.py, tiktok.py…) chọn endpoint
    ├─ lỗi TikHub → TikHubUnavailableError
    ├─ aweme = self.parse(response)           ← lớp con
    └─ detail_cache.put(key, aweme, ttl)
  info(url)      = info_from_aweme(get_detail(url), url)
  download(url, …)
    ├─ url không phải link trang (link CDN từ danh sách kênh) → _download_cdn(url) luôn
    ├─ play_url, title = _play(url, quality)  ← get_detail → chọn link CDN theo quality
    ├─ không có play_url → AppError("download_private_or_removed")
    └─ _download_cdn(play_url, title, …)
         └─ dl._extract_download(opts, play_url, …)   ← pipeline/downloader
```

Mỗi nền tảng TikHub = 1 lớp con (`douyin.py`, `tiktok.py`, `kuaishou.py`, `instagram.py`, `xiaohongshu.py`) khai báo: `name`, `page_hosts`, `request()` (gọi endpoint nào), `parse()` (lấy aweme từ response), và phần danh sách kênh.

### 6.2 Proxy — `proxy_platforms/`

**Bilibili (`proxy_platforms/bilibili.py`)**

```
extract_bilibili_info(url, ydl_opts)          (analyze)
  └─ yt-dlp extract_info qua proxy pool, có cache (cache_key_for)
download_bilibili(url, job_id, …)             (tải)
  ├─ info, from_cache = _extract_for_download(url, opts)   ← lấy info qua proxy (có thể từ cache analyze)
  ├─ download_from(info)
  │    ├─ project đang chạy → run_in_subprocess(url, info)
  │    └─ downloader.download(url, …, resolved_info=info)  ← tải từ IP server, KHÔNG qua proxy
  └─ lỗi + info từ cache (trừ rate_limited) → xoá cache, lấy info lại 1 lần, tải lại
```

**Xiaohongshu (`proxy_platforms/xiaohongshu.py`)**

```
normalize_xiaohongshu_url(url)               (extract_xiaohongshu_info và download_xiaohongshu_single tự gọi)
  ├─ có note_id trong URL → link chuẩn /explore/<id>?xsec_token=…
  ├─ host xhslink.com → _resolve_short_link (theo redirect qua proxy)
  └─ khác → XiaohongshuUrlError("invalid_url")

extract_xiaohongshu_info(url)                 (analyze)
  ├─ fetch_xiaohongshu_note(url)
  │    ├─ detail_cache theo note_id
  │    └─ _page_request(trang mobile /discovery/item/<id>) qua proxy pool
  ├─ xiaohongshu_info_from_note(note, url)   ← mapper domain/download/mappers/xiaohongshu.py
  └─ không có formats → XiaohongshuExtractError

download_xiaohongshu_single(url, job_id, …)   (tải)
  ├─ host không phải XHS (link CDN danh sách kênh lưu) → attempt(url): tải thẳng, không đọc bài
  ├─ url = normalize_xiaohongshu_url(url).canonical_url   (link rút gọn → link bài)
  └─ run_xiaohongshu_download(url, quality, attempt)
       ├─ _load(): extract_xiaohongshu_info → chọn format → danh sách link CDN (master + backup)
       ├─ _play(): thử từng link CDN bằng attempt() → dl._extract_download  (IP server)
       │           chỉ lỗi CDN mới thử link tiếp
       └─ hết link + note lấy từ cache → xoá cache, _load lại 1 lần
```

### 6.3 Direct — `direct.py`

```python
EXTRACT_OPTS = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True}

def analyze(url, platform):
    opts = dict(EXTRACT_OPTS)
    with youtube_cookie.cookiefile(platform) as cookiefile:   # chỉ YouTube có cookie (admin upload)
        if cookiefile:
            opts["cookiefile"] = cookiefile
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)        # chỉ lấy metadata
    if not isinstance(info, dict):
        raise RuntimeError("yt-dlp returned empty metadata")
    return info

def download(url, job_id, options):
    if options.run_in_subprocess is not None:                   # nguồn Project đang chạy
        return options.run_in_subprocess(url)
    return downloader.download(url, job_id, options.output_dir,
                               quality=…, media_format=…, progress_hook=…, max_filesize_bytes=…)
```

Direct **không dùng lại** info của analyze: lúc tải, yt-dlp đọc lại trang từ đầu.

---

## 7. Bộ máy tải chung `pipeline/downloader.py`

```
download(url, job_id, output_dir, *, quality, media_format, progress_hook, max_filesize_bytes, resolved_info)
  └─ with youtube_cookie.cookiefile(detect_platform(url)) as cookiefile:     ← YouTube: cookie admin
        _download(url, …, cookiefile=cookiefile)

_download(...)
  ├─ out_tmpl = "{job_id}_%(id).64B.%(ext)s"
  ├─ handler = pipeline.platforms.detect(url) → ydl_options riêng nền tảng (header, extractor_args…)
  ├─ cookiefile → opts["cookiefile"], bỏ extractor_args
  ├─ quality/media_format → build_format_prefs (chuỗi chọn định dạng + merge mp4)
  └─ thử tải, retry / hạ chất lượng khi lỗi stream → _extract_download(...)

_extract_download(ydl_opts, url, job_id, destination, out_tmpl, *, media_format, resolved_info)
  ├─ yt_dlp.YoutubeDL(opts)
  │    ├─ có resolved_info (Bilibili) → ydl.process_ie_result(info, download=True)   (không đọc lại trang)
  │    └─ không → ydl.extract_info(url, download=True)
  ├─ tìm file đã tải; quá max_filesize → AppError("source_file_too_large")
  ├─ _transcode_to_h264_if_needed()   (HEVC → H.264 nếu bật)
  ├─ extract_poster_image()            (ảnh poster)
  ├─ _probe_media_facts()              (ffprobe: duration/width/height/vcodec khi extractor không có)
  └─ return {"path": …, "meta": {title, uploader, duration, width, height, webpage_url, ext, thumbnail, poster_path, vcodec…}}
```

TikHub và XHS proxy gọi thẳng `_extract_download` (đã có link CDN). Direct và Bilibili gọi `download()`.

---

## 8. Lỗi đi từ dưới lên thế nào

```
yt-dlp / httpx / TikHub raise Exception
        │
        ▼
handler.analyze:  except Exception → AppError
        │            ├─ XHS: handle_xiaohongshu_failure() trước (lỗi riêng XHS)
        │            ├─ còn lại: classify_download_error(exc, platform) (đọc text lỗi → code)
        │            └─ Douyin/XHS: ACCESS_BLOCKED → download_failed (không private hint)
        ▼
analyze_single:   except AppError → release tiền, xoá row
        │            ├─ ACCESS_BLOCKED → 200 private hint
        │            └─ _analyze_failed → HTTP (code giữ nguyên nếu ∈ _ANALYZE_STATUS, không thì download_failed)
        ▼
FE: translateError(code) → câu tiếng Việt / Anh
```

```
handler.download (trừ XHS): không bắt lỗi
        │
        ▼
execute_download_job: except Exception
        ├─ AppError → giữ nguyên
        ├─ khác → classify_download_error(exc, platform)
        └─ job.status = failed, error_code, error_message; release_job_media_charge
```

Quy ước: **service chỉ nhận `AppError`**, việc đổi lỗi nền tảng → `AppError` nằm trong handler (analyze) hoặc `execute.py` (download, lỗi chung).

---

## 9. Bảng tra: nền tảng × flow

| Nền tảng | Single (analyze + tải) | Mặc định | Analyze đi qua | Tải đi qua |
|---|---|---|---|---|
| Douyin | TikHub | TikHub | `tikhub_platforms/douyin.py` | TikHub → `_extract_download` |
| TikTok | TikHub | TikHub | `tikhub_platforms/tiktok.py` | TikHub → `_extract_download` |
| Kuaishou | TikHub | TikHub | `tikhub_platforms/kuaishou.py` | TikHub → `_extract_download` |
| YouTube | Direct | Direct | `direct.analyze` (+cookie) | `direct.download` → `downloader.download` (+cookie) |
| Facebook | Direct | Direct | `direct.analyze` | `direct.download` → `downloader.download` |
| X | Direct | Direct | `direct.analyze` | `direct.download` → `downloader.download` |
| Instagram | TikHub / Direct | TikHub | tikhub hoặc direct | tikhub hoặc direct |
| Bilibili | Proxy | Proxy | `extract_bilibili_info` (proxy, cache) | `download_bilibili` → `downloader.download(resolved_info)` |
| Xiaohongshu | TikHub / Proxy | TikHub | tikhub hoặc `extract_xiaohongshu_info` | tikhub hoặc `download_xiaohongshu_single` |

---

## 10. Chỗ còn lệch / cần lưu ý

1. **Link CDN của danh sách kênh + XHS/Instagram không để TikHub** (sửa lại kết luận trước đó — trước tôi nói không sao, **sai**):
   `execute.py` dùng `media_url_for_item(item, quality)` cho item kênh → URL tải là **link CDN** (format đã lưu hoặc `cdn_url`), không phải link trang.
   - Trước refactor: `platform_for(name, url)` thấy không phải link trang → luôn đi TikHub (`base.download` tải thẳng CDN).
   - Bây giờ: `pick_flow` chỉ theo admin. XHS single = **Proxy** → (code lúc đó) `_note_url(cdn_url)` → `invalid_url` → job fail `unsupported_source`. Instagram single = **Direct** → yt-dlp generic tải CDN (có thể được, nhưng mất `ydl_options` riêng của nền tảng mà TikHub `_download_cdn` thêm vào).
   - Danh sách kênh XHS chỉ đi TikHub, nên tình huống xảy ra mỗi khi admin để XHS single = Proxy.
   - **Đã sửa:** handler XHS chỉ truyền `url`; `proxy_platforms/xiaohongshu.download_xiaohongshu_single` tự nhận link CDN (host không phải XHS) và tải thẳng, link bài/rút gọn thì chuẩn hoá rồi đọc bài. Instagram để nguyên.
2. **Douyin semaphore vẫn nằm trong `execute.py`** (`is_douyin(platform)` + `download_semaphore`) — plan mục 7 muốn chuyển về handler Douyin, chưa làm.
3. **Cookie YouTube** vẫn tự đoán theo `platform` trong `direct.py` và `pipeline/downloader.py` (xem `download_service_layout_plan.md` vòng 1).
4. **TikHub tắt** → lỗi sau khi đã giữ tiền, trả 502 `download_failed` (trước: 503 trước billing). Owner sửa sau.
5. **XHS link rút gọn**: log analyze ghi `note_id=-`; cache nguồn Project tách đôi giữa link rút gọn và link đầy đủ (`open_issues.md` mục 3).
6. `detail_cache.py` không chỉ TikHub dùng: XHS proxy (`fetch_xiaohongshu_note`) cũng dùng.
