# Sắp xếp lại `services/download/` — Đề xuất

> Ngày lập: 2026-10-23 · Repo: `tool-reup-video` · Thư mục: `backend/app/services/download/`
> Trạng thái: **đề xuất, chưa làm.** Owner feedback dần ở mục cuối.

## Vấn đề

Thư mục có 22 file lẻ + 4 thư mục con nằm phẳng. Người mới mở ra không biết file nào làm gì:

- 5 nhóm việc khác nhau (tải, chạy job, file trên đĩa, proxy, dữ liệu analysis) trộn chung.
- Tên dễ nhầm: `analyze.py` ↔ `analysis.py`; `proxy_pool.py` ↔ `proxy_platforms/`; `platforms.py` ↔ `tikhub_platforms/`.
- Docstring nhiều file mở đầu bằng mã task (`BE-100`, `BE-499`) thay vì nói file làm gì.

## Hiện trạng: từng file làm gì

Cột "Import" = số file trong `app/` + `tests/` đang import module đó (đo 2026-10-23), để ước lượng công sửa khi chuyển chỗ.

### 1. Analyze + tải single (luồng vừa refactor ở PR #248)

| File | Làm gì | Import |
|---|---|---|
| `analyze.py` | API analyze 1 link: tính tiền, gọi handler, lưu kết quả | 1 |
| `fetch.py` | Tải 1 video: `match platform` → handler. Job Download và nguồn Project cùng gọi | 5 | Tôi tưởng dowload nó sẽ nằm ở trong dowload của từng nền tảng rồi chứ. file này sinh ra để làm gì thế ?

| `download_sources.py` | Admin chọn TikHub / proxy / direct cho từng nền tảng (`pick_flow`) | 14 | là file này sinh ra mục đích duy nhất là chọn flow ? 
| `direct.py` | Flow direct: yt-dlp từ IP server | 11 | flow direct này là gì ? Có thể kết hợp 
| `youtube_cookie.py` | Cookie hệ thống YouTube, chỉ flow direct dùng | 4 | Sao cái này không import từ bên file youtube handler, xong ở file youtube handler check xem là flow direct hay flow tikhub, flow proxy, flow direct dùng cookie này
| `detail_cache.py` | Cache ngắn hạn payload video lấy từ TikHub (aweme Douyin) | 10 |
| `handlers/` | Mỗi nền tảng 1 file, `match flow` | — |
| `tikhub_platforms/` | Flow TikHub theo nền tảng | — |
| `proxy_platforms/` | Flow proxy theo nền tảng (XHS, Bilibili) | — |

### 2. Chạy job tải

| File | Làm gì | Import |
|---|---|---|
| `execute.py` | Worker chạy 1 job: tiến độ, huỷ, tính tiền media | 14 |
| `batch.py` | Worker cho batch, chạy nhiều item | 6 |
| `reuse.py` | Bấm Start lại → trả job cũ, không tạo job trùng | 2 |
| `liveness.py` | Đánh dấu job còn sống giữa các process | 5 |
| `recovery.py` | Process chết → lúc khởi động dọn job dở, trả tiền đã giữ | 4 |

### 3. File trên đĩa

| File | Làm gì | Import |
|---|---|---|
| `retention.py` | Xoá media sau 24h | 10 |
| `artifact_cleanup.py` | Quét dọn file sót (`.part`…) theo tuổi file | 2 |
| `media_names.py` | Tên file local của media thuộc Project | 5 |
| `filenames.py` | Làm sạch tên file khi trả về cho user | 4 |
| `thumbnail.py` | Tải thumbnail gốc có giới hạn, chặn SSRF | 6 |

### 4. Proxy mạng ra ngoài (egress)

| File | Làm gì | Import |
|---|---|---|
| `proxy_pool.py` | Chọn proxy để gọi API nền tảng | 8 |
| `proxy_store.py` | Lưu proxy trong DB kèm tình trạng sống/chết | 5 |
| `proxy_probe.py` | Kiểm tra proxy còn chạy không | 2 |

### 5. Dữ liệu analysis

| File | Làm gì | Import |
|---|---|---|
| `analysis.py` | Lưu kết quả analyze; tìm analysis của user khi bấm Start | 9 |
| `dedupe.py` | Đánh dấu video đã tải rồi trong danh sách kênh | 6 |

### 6. Catalog + kênh

| File | Làm gì | Import |
|---|---|---|
| `platforms.py` | Danh sách nền tảng (`GET /platforms`) + adapter liệt kê kênh | 11 |
| `channel/` | Adapter liệt kê kênh theo nền tảng (bilibili, douyin, facebook, instagram, youtube) | — |

## Cấu trúc đề xuất

```
services/download/
  analyze.py          # cửa vào: analyze 1 link
  fetch.py            # cửa vào: tải 1 video
  download_sources.py # admin chọn flow
  handlers/           # theo nền tảng → match flow
  tikhub_platforms/   # flow TikHub (+ detail_cache.py → tikhub_platforms/cache.py)
  proxy_platforms/    # flow proxy theo nền tảng
  direct.py           # flow yt-dlp — giữ ở gốc (chốt vòng 1)
  egress/             # proxy_pool, proxy_store, proxy_probe (đổi tên để khỏi nhầm với proxy_platforms)
  jobs/               # execute, batch, reuse, liveness, recovery
  files/              # retention, artifact_cleanup, media_names, filenames, thumbnail
  channel/            # giữ nguyên
  analysis.py, dedupe.py, platforms.py   # giữ ở gốc
```

Mở thư mục ra là thấy 2 cửa vào (`analyze.py`, `fetch.py`), mỗi thư mục con làm một việc.

## Cái giá

- Khoảng 150 dòng import cần sửa trong `app/` + `tests/`.
- Các chuỗi monkeypatch trong test (`"app.services.download.direct.yt_dlp..."`) phải đổi theo.
- Không đổi hành vi, nhưng diff rất to, khó review nếu trộn với đổi logic.

## Phương án

| | Làm | Diff | Ghi chú |
|---|-----|------|---------|
| A | Chuyển file theo cấu trúc trên, PR riêng sau khi #248 merge. Mỗi nhóm 1 commit (`jobs/`, `files/`, `egress/`, `direct/`), chạy test sau từng commit | Lớn (chỉ chuyển + import) | Sạch nhất về lâu dài |
| B | Chưa chuyển file. Thêm bản đồ ~15 dòng vào docstring `services/download/__init__.py`; đổi docstring mở đầu bằng mã task thành 1 câu nói file làm gì | Nhỏ | Rẻ, làm được ngay; không giải quyết tên dễ nhầm |
| C | B trước, A sau | — | Người mới đọc được ngay, sắp xếp lại khi rảnh |

Khuyến nghị: **không gộp vào PR #248**, kẻo người review không tách được đâu là chuyển file, đâu là đổi logic. Nghiêng về C.

## Câu hỏi cho owner

1. Chọn A, B hay C?
2. Tên thư mục: `egress/` hay `network/` hay giữ `proxy_*` ở gốc?
3. `detail_cache.py` có chuyển vào `tikhub_platforms/` không? (chỉ TikHub dùng — cần kiểm tra lại trước khi chuyển)
4. `thumbnail.py` để ở `files/` hay giữ ở gốc?
5. `platforms.py` có tách phần adapter kênh sang `channel/` không, hay để nguyên?

## Feedback của owner

<!-- Ghi feedback ở đây, theo số mục hoặc tên file -->
### Vòng 1 (2026-10-23) — nhóm 1

**`fetch.py` — tưởng download nằm trong từng nền tảng rồi?**

Đúng, logic tải nằm ở `handlers/<p>.download`. `fetch.py` chỉ là chỗ `match platform` → gọi handler, giống `_analyze` tro
ng `analyze.py`. Nó tồn tại vì có 2 nơi gọi tải: job Download (`execute.py`) và nguồn Project (`pipeline/source.py`). Khô
ng có nó thì mỗi nơi phải tự viết một `match` 9 nhánh.

Chỗ lệch: dispatch của analyze nằm trong `analyze.py`, còn dispatch của tải lại ở file riêng tên `fetch.py`, không tự nói
 nó là "tải". Có thể đổi tên `fetch.py` → `download_single.py` (trùng tên hàm bên trong) cho dễ đoán.-> 
Nên đổi thành single_download.py cho đúng với tên hàm download_single.py bên trong.

> **Claude:** Đồng ý đổi tên. Lưu ý hàm bên trong tên `download_single`, nên `single_download.py` sẽ lệch thứ tự chữ với hàm. Hai cách cho khớp: (a) file `download_single.py`, giữ tên hàm; (b) file `single_download.py` + đổi hàm thành `single_download`. Đổi tên hàm phải sửa thêm 2 caller (`execute.py`, `pipeline/source.py`) và target monkeypatch trong test. Cần owner chốt (a) hay (b).
>
> **Chốt:** (a) — đổi `fetch.py` → `download_single.py`, giữ tên hàm.

**`download_sources.py` — chỉ để chọn flow?**

Không chỉ vậy. Đây là phần backend của trang admin Download > Nguồn tải:
- `DOWNLOAD_METHODS`: mỗi nền tảng, mỗi loại (single/batch) được phép dùng flow nào, flow nào là mặc định.
- `list_sources` / `set_source`: API admin đọc và lưu lựa chọn (`api/admin/download_sources.py`).
- `current_method`: đọc lựa chọn trong DB.
- `uses_tikhub`: batch/kênh dùng (`tikhub_platforms.channel_reader_for`).
- `pick_flow`: single analyze/tải dùng.

→ Nói gọn: "cấu hình flow của từng nền tảng do admin chọn". `pick_flow` chỉ là một phần.

**`direct.py` — flow direct là gì?**

Chạy yt-dlp thẳng từ IP server, không qua TikHub, không qua proxy. 4 nền tảng dùng chung: YouTube, Facebook, X, Instagram
 (khi admin chọn direct). Vì dùng chung nên nó nằm riêng, cùng cấp với `tikhub_platforms/` và `proxy_platforms/`. Gộp vào
 từng handler thì 4 handler phải lặp cùng một đoạn code.

-> Hiện tại hệ thống chỉ dùng proxy để lấy data. sau đó dùng direct để tải thẳng đúng không? -> thế thì cái này nên nhét vào luồng proxy chứ nhỉ. nó vẫn là 1 file nhưng sẽ dễ quản lý hơn.

> **Claude:** Đúng một nửa. Mỗi flow có 2 bước: (1) lấy data (link CDN, định dạng), (2) tải file. Bước (2) của **cả 3 flow** đều tải từ IP server, dùng chung `pipeline/downloader.py`, không phải `direct.py`:
>
> | Flow | (1) Lấy data | (2) Tải file | Nền tảng |
> |---|---|---|---|
> | TikHub | API TikHub | IP server (`pipeline/downloader`) | Douyin, TikTok, Kuaishou, XHS, Instagram |
> | Proxy | qua proxy pool (trang XHS, API Bilibili) | IP server (`pipeline/downloader`) — Bilibili ghi rõ "download from that info with no proxy" | XHS, Bilibili |
> | Direct | yt-dlp từ IP server, **không proxy** | IP server (`pipeline/downloader`) | YouTube, Facebook, X, Instagram |
>
> `direct.py` là flow thứ 3 hoàn chỉnh, không phải bước sau của proxy: YouTube/Facebook/X không đi qua proxy ở bước nào. Instagram admin chọn giữa TikHub và Direct, ngang hàng như XHS chọn TikHub / Proxy. Nhét `direct.py` vào `proxy_platforms/` sẽ làm người đọc tưởng YouTube có dùng proxy.
>
> Nếu mục tiêu là dễ quản lý, đề xuất gom 3 flow vào một chỗ cho thấy rõ chúng ngang hàng:
>
> ```
> services/download/flows/
>   tikhub/     (tikhub_platforms/ hiện tại)
>   proxy/      (proxy_platforms/ hiện tại)
>   direct.py
> ```
>
> Owner chốt: giữ `direct.py` ở gốc, hay gom cả 3 vào `flows/`?

-> Direct là 1 cách lấy data rồi qua `downloader.py` để tải về à?

> **Claude:** Không hẳn. Direct **không chuyển data sang** `downloader.py` — yt-dlp tự làm cả hai bước, mỗi lần gọi đọc lại trang từ đầu:
>
> - Analyze: `direct.analyze` → `yt_dlp.extract_info(url, download=False)` → chỉ lấy metadata.
> - Tải: `direct.download` → `downloader.download(url)` → `yt_dlp.extract_info(url, download=True)` — yt-dlp đọc lại trang gốc rồi tải luôn trong một lệnh. Data của bước analyze không được dùng lại.
>
> TikHub / Proxy thì khác: tự lấy link CDN (hoặc info Bilibili) trước, rồi đưa **link CDN đó** cho `downloader._extract_download` tải.
>
> ```
> Direct : URL trang ──────────────────────────────→ downloader (yt-dlp đọc trang + tải)
> TikHub : URL trang → API TikHub → link CDN ──────→ downloader (yt-dlp tải link CDN)
> Proxy  : URL trang → proxy pool → link CDN/info ─→ downloader (yt-dlp tải link CDN/info)
> ```
>
> Nên `pipeline/downloader.py` là **bộ máy tải chung** (yt-dlp: định dạng, retry, transcode) mà cả 3 flow dùng. `direct.py` là flow "giao hết cho yt-dlp", nhẹ nhất vì yt-dlp tự hiểu trang YouTube/Facebook/X/Instagram. Proxy và TikHub tồn tại vì đọc trang Douyin/XHS/Bilibili thẳng từ IP server hay bị chặn hoặc cần cookie.
>
> **Chốt:** giữ `direct.py` ở gốc, không gom vào `flows/`, không nhét vào `proxy_platforms/`.

**`youtube_cookie.py` — sao không để handler YouTube tự lấy cookie?**

Owner đúng, hiện đang sai quy ước "không đặc cách nền tảng ở file chung":
- `direct.analyze(url, platform)` truyền `platform` xuống, `youtube_cookie.cookiefile(platform)` tự check `platform != "y
outube"` (chuỗi hardcode).
- `pipeline/downloader.download` cũng tự mở cookie bằng `detect_platform(url)`.

Hướng sửa theo ý owner:
- `handlers/youtube.py` (flow DIRECT) mở `youtube_cookie.cookiefile()` rồi truyền `cookiefile` vào `direct.analyze` / `di
rect.download`.
- `direct.*` nhận `cookiefile: str | None`, bỏ tham số `platform`.
- `youtube_cookie.cookiefile()` bỏ tham số `platform` và bỏ check tên nền tảng.

Cái giá / cần lưu ý:
- `downloader.download` phải nhận `cookiefile` từ ngoài thay vì tự đoán theo URL.
- Luồng Project tải trong subprocess (`run_in_subprocess` → `download_cli`) — cookie phải truyền qua tham số CLI (kiểu `-
-cookie-file`, giống `--info-file` của Bilibili).
- `legacy_jobs/orchestrator.py` gọi thẳng `downloader.download` → Job cũ YouTube sẽ mất cookie nếu bỏ đoạn tự đoán trong
downloader (luồng đóng băng; quyết định giữ hay bỏ).
- Đây là đổi hành vi nhỏ (vị trí mở cookie), không chỉ chuyển file → nên làm riêng, không gộp với PR sắp xếp thư mục.

Tôi đã ghi câu trả lời cho từng câu hỏi vào mục Feedback của owner → Vòng 1 trong file plan. Tóm tắt:

fetch.py: anh đúng là logic tải nằm trong handlers/<p>.download. fetch.py chỉ chọn handler theo platform, giống _analyze bên analyze.py. Nó tồn tại vì có 2 nơi gọi tải là execute.py và pipeline/source.py; bỏ đi thì mỗi nơi phải tự viết lại match 9 nhánh. Cái tên fetch không nói lên là "tải", nên có thể đổi thành download_single.py.

download_sources.py: không chỉ chọn flow. Đây là backend của trang admin Nguồn tải:
- `pipeline/downloader.download` cũng tự mở cookie bằng `detect_platform(url)`.

Hướng sửa theo ý owner:
- `handlers/youtube.py` (flow DIRECT) mở `youtube_cookie.cookiefile()` rồi truyền `cookiefile` vào `direct.analyze` / `di
rect.download`.
- `direct.*` nhận `cookiefile: str | None`, bỏ tham số `platform`.
- `youtube_cookie.cookiefile()` bỏ tham số `platform` và bỏ check tên nền tảng.

Cái giá / cần lưu ý:
- `downloader.download` phải nhận `cookiefile` từ ngoài thay vì tự đoán theo URL.
- Luồng Project tải trong subprocess (`run_in_subprocess` → `download_cli`) — cookie phải truyền qua tham số CLI (kiểu `-
-cookie-file`, giống `--info-file` của Bilibili).
- `legacy_jobs/orchestrator.py` gọi thẳng `downloader.download` → Job cũ YouTube sẽ mất cookie nếu bỏ đoạn tự đoán trong
downloader (luồng đóng băng; quyết định giữ hay bỏ).
- Đây là đổi hành vi nhỏ (vị trí mở cookie), không chỉ chuyển file → nên làm riêng, không gộp với PR sắp xếp thư mục.