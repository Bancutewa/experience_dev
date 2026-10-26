claude --resume ad3a55ce-ea04-4e94-8623-f30f008b26e7
# Bilibili proxy flow — analyze không có chất lượng, download lỗi `extension ('html')`

Ngày: 2026-10-26 · Branch: `fix/bilibili-proxy-flow-dowload` · Job lỗi: `197`

## Triệu chứng

- Analyze vẫn trả title/thumbnail nhưng **không có danh sách chất lượng**.
- Download lỗi ngay (~30ms mỗi lần thử, không chạm CDN):
  `ERROR: The extracted extension ('html') is unusual and will be skipped for safety reasons`
- Retry "extracting again once" cũng lỗi y hệt.

## Bước 1 đã làm: nâng yt-dlp

- `backend/.venv`: `yt-dlp 2026.08.19 → 2026.10.21` (bản mới nhất trên PyPI, khớp `requirements.txt: yt-dlp>=2025.10`, không cần sửa pin).
- **Kết quả: KHÔNG sửa được.** Hành vi giống hệt bản cũ.
- **Chưa tải được video** — extract không ra format nào nên script không chạy bước download
  (bước download chỉ chạy khi `format_count > 0`).

## Input

| | |
|---|---|
| URL (job 197) | `https://www.bilibili.com/zh-Hans/video/BV1ACoPBfEaE/?share_source=copy_web` |
| URL so sánh | `https://www.bilibili.com/video/BV1ACoPBfEaE/` (bỏ `/zh-Hans/` + query) |
| Proxy | proxy đầu tiên trong `download_proxies` platform `bilibili` (`dc.decodo.com:10001`, IP region `HK`) |
| yt-dlp | `2026.10.21` |
| Extract opts | giống `proxy_platforms/bilibili.py`: `quiet, skip_download, noplaylist, socket_timeout=30, retries=4, fragment_retries=5, format="bv*+ba/b", proxy=<pool>` |
| Download (dự kiến) | `downloader.download(url, 999197, out_dir, quality="1080p", media_format="mp4", resolved_info=<original_info.json>)` — không proxy, như production |

Script: [`probe_bilibili_v2.py`](probe_bilibili_v2.py) — ghi mọi `YoutubeDL.urlopen` (request + status + headers, body HTML/JSON ra file; cookie/authorization đã redact).

## Request / Response

### A. URL gốc `/zh-Hans/video/...` → [`original_report.json`](probe_2026-10-26/original_report.json)

| # | Request | Response | Body |
|---|---|---|---|
| 1 | `GET https://www.bilibili.com/zh-Hans/video/BV1ACoPBfEaE/?share_source=copy_web` (qua proxy) | `200 text/html` 159 KB | [`original_body_01.html`](probe_2026-10-26/original_body_01.html) |

- Extractor `BiliBili` **không match** URL này — `_VALID_URL` là
  `bilibili\.com/(?:video/|festival/...)` (yt_dlp/extractor/bilibili.py:372), không có `/zh-Hans/`.
- yt-dlp rơi về extractor `generic` → chỉ đọc thẻ meta → info có `extractor: generic`, `ext: html`,
  `url: https://player.bilibili.com/player.html?bvid=BV1ACoPBfEaE`, **`formats: []`**.
- Output: [`original_info.json`](probe_2026-10-26/original_info.json) — đây chính là info mà
  production cache lại và đưa vào `process_ie_result` → lỗi `extension ('html')`.
- Trang này **có** `window.__INITIAL_STATE__={...}` (SSR) nhưng **không gán** `window.__playinfo__`
  (chỉ đọc nó trong JS).

### B. URL chuẩn `/video/...` → [`normalized_report.json`](probe_2026-10-26/normalized_report.json)

| # | Request | Response | Body |
|---|---|---|---|
| 1 | `GET https://www.bilibili.com/video/BV1ACoPBfEaE/` | `200 text/html` **10 KB** | [`normalized_body_01.html`](probe_2026-10-26/normalized_body_01.html) |
| 2 | `GET https://api.bilibili.com/x/web-interface/nav` | `200 json` — `code -101 账号未登录`, `ip_region: HK` (bình thường, chỉ để lấy key wbi) | [`normalized_body_02.json`](probe_2026-10-26/normalized_body_02.json) |
| 3 | `GET https://api.bilibili.com/x/web-interface/wbi/view/detail?bvid=BV1ACoPBfEaE&...` | `200 json` — `code 0 OK`, đủ metadata video | [`normalized_body_03.json`](probe_2026-10-26/normalized_body_03.json) |

- Kết quả: `ERROR: [BiliBili] 1ACoPBfEaE: Unable to extract initial state`.
- Trang `/video/` giờ là **khung CSR rỗng** (10 KB): chỉ có script *đọc* `window.__INITIAL_STATE__`,
  không có `window.__INITIAL_STATE__=` → `_search_json` ở yt_dlp/extractor/bilibili.py:735 trả None →
  raise ở dòng 752. Request 3 (view/detail) có dữ liệu, nhưng extractor vẫn bắt buộc phải có initial state.
- Chưa tới bước gọi playurl (`/x/player/wbi/playurl`), nên chưa có link DASH nào.

## Kết luận

1. **Không phải proxy bị chặn**: mọi request đều 200, không có 412/352; lần probe trước (yt-dlp `2026.08.19`) chạy trực tiếp không proxy cũng ra kết quả giống hệt.
2. **Bilibili đổi trang web**: `/video/` không còn SSR state; state SSR giờ nằm ở `/zh-Hans/video/`
   (link share cũng ra dạng này). yt-dlp mới nhất (`2026.10.21`) chưa theo kịp.
3. Code mình cache info `generic` không có format như extract thành công → analyze không có chất lượng, download lỗi `html`.

## Upstream

- Issue: [yt-dlp#17879](https://github.com/yt-dlp/yt-dlp/issues/17879) "[bilibili] Formats not detected, only 'html' is in the list"
  (mở 2026-10-21, OPEN) — cùng 2 triệu chứng: URL có tiền tố ngôn ngữ (`/en/`, `/pt/`, `/zh-Hans/`) → `generic`/`html`;
  URL `/video/` → `Unable to extract initial state` (bilibili.py:752).
- Fix: [yt-dlp#17898](https://github.com/yt-dlp/yt-dlp/pull/17898) "[ie/Bilibili] Fix extractor" (OPEN, chưa merge;
  head `0xvd/yt-dlp-exp@e88263195a928487cd1802f1a626931f738db5e3`). Chỉ sửa `yt_dlp/extractor/bilibili.py`:
  `_VALID_URL` nhận `(?:[a-z]{2}(?:-Hans)?/)?`, `_real_extract` lấy metadata từ `wbi/view/detail` khi trang không có initial state.
- `2026.10.21` (bản mới nhất) chưa có fix này.

## Bước test PR #17898 — ĐÃ TẢI ĐƯỢC 1080p (cần thêm Range)

### Môi trường test (chỉ `backend/.venv` local, không sửa code repo)

- `yt-dlp 2026.10.21` + áp [`pr17898.diff`](pr17898.diff) (`gh pr diff 17898`, chỉ sửa `yt_dlp/extractor/bilibili.py`)
  bằng `patch -p1` trong `.venv/Lib/site-packages`.
- Sửa thêm **1 dòng** `_VALID_URL` của `BiliBiliIE` trong `yt_dlp/extractor/lazy_extractors.py` cho giống PR —
  wheel dùng lazy extractor nên chỉ patch `bilibili.py` thì URL `/zh-Hans/` vẫn rơi về `generic`.
- Hoàn tác: `uv pip install --python .venv/Scripts/python.exe --reinstall "yt-dlp==2026.10.21"`.

### 1. Extract qua proxy — OK → [`1_no_range/original_report.json`](probe_2026-10-26_pr17898/1_no_range/original_report.json)

Input: `https://www.bilibili.com/zh-Hans/video/BV1ACoPBfEaE/?share_source=copy_web`, proxy `dc.decodo.com:10001`.

| # | Request (qua proxy) | Response | Body |
|---|---|---|---|
| 1 | `GET www.bilibili.com/zh-Hans/video/BV1ACoPBfEaE/?share_source=copy_web` | 200 html | [`original_body_01.html`](probe_2026-10-26_pr17898/1_no_range/original_body_01.html) |
| 2 | `GET api.bilibili.com/x/web-interface/nav` | 200 json (`-101` chưa login, lấy key wbi) | [`original_body_02.json`](probe_2026-10-26_pr17898/1_no_range/original_body_02.json) |
| 3 | `GET api.bilibili.com/x/player/wbi/playurl?bvid=BV1ACoPBfEaE&cid=37655481851&...` | 200 json — DASH | [`original_body_03.json`](probe_2026-10-26_pr17898/1_no_range/original_body_03.json) |
| 4 | `GET api.bilibili.com/x/player/wbi/v2?aid=116434986403351&cid=37655481851` | 200 json | [`original_body_04.json`](probe_2026-10-26_pr17898/1_no_range/original_body_04.json) |

Output: extractor `BiliBili`, **15 formats** → [`original_info.json`](probe_2026-10-26_pr17898/1_no_range/original_info.json)

| Độ phân giải | avc1 | hevc | av1 |
|---|---|---|---|
| 1920x1080 | `30080` | `30077` | `100026` |
| 1280x720 | `30064` | `30066` | `100024` |
| 852x480 | `30032` | `30033` | `100023` |
| 640x360 | `30016` | `30011` | `100022` |

Audio: `30216`, `30232`, `30280` (mp4a). URL `/video/` (không `zh-Hans`) cũng ra 15 formats —
[`normalized_report.json`](probe_2026-10-26_pr17898/1_no_range/normalized_report.json).

### 2. Download từ `original_info.json`, không proxy — FAIL HTTP 567

Call: `downloader.download(url, 999197, out, quality="1080p", media_format="mp4", resolved_info=<original_info.json>)`.

- yt-dlp chọn đúng `30080` (1080p avc1) + audio, nhưng CDN `upos-sz-mirrorcosov.bilivideo.com` trả
  **`HTTP Error 567: Unknown Status`** cho cả 10 request (2 bậc format ladder × retries) → `download_failed`.
- Mọi request tải đều **không có header `Range`**.

### 3. Kiểm tra CDN → [`1_no_range/cdn_check.json`](probe_2026-10-26_pr17898/1_no_range/cdn_check.json), script [`cdn_check.py`](cdn_check.py)

Link `30080` có `oi=459505665` (= `27.99.128.1`, IP proxy lúc extract; máy local `183.80.237.215`) nằm trong `upsig`.

| Request tới link 1080p avc1 | Range | Kết quả |
|---|---|---|
| trực tiếp (IP local) | `bytes=0-1023` | **206** `bytes 0-1023/16614548` |
| qua proxy | `bytes=0-1023` | **206** |
| backup `upos-hz-mirrorakam.akamaized.net`, trực tiếp | `bytes=0-1023` | **206** |
| trực tiếp (IP local) | *không có* | **567** |

→ Link **không** bị khoá theo IP (khớp ghi chú 2026-09). CDN giờ **bắt buộc header `Range`**.

### 4. Download lại với `http_chunk_size=10MB` — OK → [`2_with_range/original_report.json`](probe_2026-10-26_pr17898/2_with_range/original_report.json)

Cùng call như bước 2, chỉ thêm yt-dlp param `http_chunk_size=10485760` (để yt-dlp luôn gửi `Range`).
Info: [`2_with_range/original_info.json`](probe_2026-10-26_pr17898/2_with_range/original_info.json) (extract mới).

| # | Request (không proxy) | Range | Response |
|---|---|---|---|
| 1 | `…/37655481851-1-30080.m4s` (video 1080p avc1) | `bytes=0-10426121` | 206 |
| 2 | `…/37655481851-1-30080.m4s` | `bytes=10426122-16614547` | 206 |
| 3 | `…/37655481851-1-30280.m4s` (audio) | `bytes=0-10467354` | 206 |

Output: `999197_BV1ACoPBfEaE.mp4` — **1920x1080 h264 + aac, 77.68s, 18,471,235 bytes, 9.5s**
([`ffprobe.json`](probe_2026-10-26_pr17898/2_with_range/ffprobe.json)). File mp4 không commit, nằm ở scratchpad của session.

### Kết luận

1. PR #17898 sửa được phần extract (URL `/zh-Hans/` và `/video/` đều ra format đến 1080p avc1).
2. Có **lỗi thứ hai** độc lập: CDN Bilibili trả 567 khi không có `Range` → cần `http_chunk_size` cho Bilibili.
3. Cả hai cần có thì luồng proxy mới chạy lại như trước.

## Fix extract đã chọn: yt-dlp plugin trong repo (2026-10-26)

Thay vì pin fork trong `requirements.txt` / lock (cả yt-dlp lấy từ fork cá nhân, build phụ thuộc fork + git):

- File mới: `tool-reup-video/backend/yt_dlp_plugins/extractor/bilibili_pr17898.py` — class `BiliBiliPR17898IE(BiliBiliIE)`,
  `_VALID_URL` + `_real_extract` + `_extract_part` chép **nguyên văn** từ PR (so bằng AST: identical).
- yt-dlp tự nạp plugin từ `yt_dlp_plugins` trên `sys.path` (uvicorn `app-dir` = `/app/backend`; subprocess
  `python -m app.pipeline.download_cli` cũng chạy trong `backend`). Image `app` đã `COPY backend/` → không đổi Dockerfile/lock.
- Plugin thường, **không** dùng `plugin_name=` override: wheel bật lazy extractors, match URL bằng regex cũ trong
  `lazy_extractors.py`; override không đổi regex đó. Plugin thường được yt-dlp xếp trước built-in.
- Routing kiểm tra: `/zh-Hans/video/`, `/en/video/`, `/video/` → `BiliBiliPR17898`; `/bangumi/play/ep…` vẫn `BiliBiliBangumi`.
- Gỡ: xoá file plugin khi yt-dlp release có PR #17898, rồi nâng yt-dlp + `./scripts/lock-python-deps.sh`.

### Test end-to-end: yt-dlp **gốc** 2026.10.21 (đã cài lại sạch) + plugin → [`probe_2026-10-26_plugin/original_report.json`](probe_2026-10-26_plugin/original_report.json)

| # | Request | Range | Response |
|---|---|---|---|
| 1 | `GET www.bilibili.com/zh-Hans/video/BV1ACoPBfEaE/` (proxy) | | 200 |
| 2 | `GET api.bilibili.com/x/web-interface/nav` (proxy) | | 200 |
| 3 | `GET api.bilibili.com/x/player/wbi/playurl` (proxy) | | 200 |
| 4 | `GET api.bilibili.com/x/player/wbi/v2` (proxy) | | 200 |
| 5 | `…/37655481851-1-30080.m4s` (không proxy) | `bytes=0-10138470` | 206 |
| 6 | `…/37655481851-1-30080.m4s` | `bytes=10138471-16614547` | 206 |
| 7 | `…/37655481851-1-30280.m4s` | `bytes=0-10012485` | 206 |

- Extract: extractor `BiliBiliPR17898`, 15 formats → [`original_info.json`](probe_2026-10-26_plugin/original_info.json)
- Download từ `original_info.json`: **1920x1080 h264 + aac, 77.68s, 18,471,235 bytes** ([`ffprobe.json`](probe_2026-10-26_plugin/ffprobe.json))
- Lưu ý: bước download vẫn bật `http_chunk_size` **trong probe** — chưa có trong code repo, nên production vẫn 567 cho tới khi thêm.
- `pytest` chưa chạy được local: test DB `clipflow_test` từ chối mật khẩu (lỗi môi trường, trước khi test nào chạy).

## Fix download đã làm: `http_chunk_size` trong repo (2026-10-26)

- `tool-reup-video/backend/app/pipeline/platforms/bilibili.py` — `BilibiliPlatform.ydl_options()` thêm
  `"http_chunk_size": 10 * 1024 * 1024` (+3 dòng gồm comment). `downloader.py:344` merge `ydl_options` vào opts tải,
  nên cả download trực tiếp lẫn subprocess project run đều có.

### Test end-to-end chỉ với code repo (probe **không** bật `--chunk`) → [`probe_2026-10-26_repo_fix/original_report.json`](probe_2026-10-26_repo_fix/original_report.json)

yt-dlp gốc 2026.10.21 + plugin + `http_chunk_size` từ repo:

| # | Request | Range | Response |
|---|---|---|---|
| 1–4 | page `/zh-Hans/…`, `nav`, `wbi/playurl`, `wbi/v2` (proxy) | | 200 |
| 5 | `…/37655481851-1-30080.m4s` (không proxy) | `bytes=0-10040826` | 206 |
| 6 | `…/37655481851-1-30080.m4s` | `bytes=10040827-16614547` | 206 |
| 7 | `…/37655481851-1-30280.m4s` | `bytes=0-10305265` | 206 |

Output: **1920x1080 h264 + aac, 77.68s, 18,471,235 bytes** ([`ffprobe.json`](probe_2026-10-26_repo_fix/ffprobe.json)).

## Verify trong app (2026-10-26)

- **Server dev thật (sau restart uvicorn)** — job `202`, `/zh-Hans/video/BV1sfGpzsEvM/…`, quality `360p`:
  `completed` ở attempt 1/2, ~2.6s; file `storage/downloads/202_BV1sfGpzsEvM.mp4` = h264 480x360 + aac, 116.8s, 5.1 MB.
- **Code path app, 1080p** — script [`app_flow_1080.py`](app_flow_1080.py): `handlers.bilibili.analyze(url, PROXY)` →
  `handlers.bilibili.download(url, 999198, PROXY, DownloadOptions(quality="1080p", media_format="mp4"))`, URL job 197.
  → [`probe_2026-10-26_app_1080/app_flow_report.json`](probe_2026-10-26_app_1080/app_flow_report.json)
  - analyze: 2.7s, extractor `BiliBiliPR17898`, 15 formats, heights `[360, 480, 720, 1080]`
  - download: 1.0s, dùng info cache từ analyze (không extract lại), attempt 1/4 OK
  - output: **h264 1920x1080 + aac, 77.68s, 18,471,235 bytes** ([`ffprobe.txt`](probe_2026-10-26_app_1080/ffprobe.txt))

## Hướng tiếp theo (chưa làm)

- Extract: đã có plugin (trên); xoá khi PR #17898 vào release.
- Coi info `extractor == "generic"` / `formats` rỗng là extract lỗi, không cache.
