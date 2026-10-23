# Clean luồng analyze + tải single theo nền tảng — Plan

> Ngày lập: 2026-10-22 · Repo: `tool-reup-video` · Branch: `refactor/clean-analyze-dowload-flow`

## Hiện trạng

Logic theo nền tảng đang rải ở router và nhiều service:
- `api/download/single.py` `/analyze` tự chặn TikHub, chuẩn hoá URL Xiaohongshu, map lỗi theo `if platform == ...`.
- `services/download/analyze.py`, `platform_fetch.py` mỗi file một chuỗi if TikHub / XHS / Bilibili / yt-dlp.
- `services/download/execute.py` và `pipeline/source.py` có nhánh riêng cho Xiaohongshu và Douyin.

## Mục tiêu

Refactor, **không đổi hành vi** (mã lỗi, HTTP status, message, file tải ra giữ nguyên).

## Luồng đích

```
router (nhận payload, trả response)
  → services/download/analyze.py | fetch.py   match platform → handler; chỉ nhận AppError
    → handlers/<platform>.py                  nhận flow (tikhub/proxy/direct), match flow; lỗi riêng → AppError
      → tikhub_platforms/<p>.py | proxy_platforms/<p>.py | direct (yt-dlp)
        → domain/download/mappers/<p>.py      parse JSON, không gọi mạng
```

## Quyết định đã chốt

- Làm Single trước (analyze + tải trong worker + tải nguồn Project dùng chung dispatch). Channel/batch làm sau.
- Hằng số chỉ thay trong các file của luồng refactor + `services/download/platforms.py` + `download_sources.py`.
- Flow proxy chuyển vào `proxy_platforms/`, song song với `tikhub_platforms/`.
- Giữ nguyên các mapper đang có.

## Làm

1. `domain/download/constants.py`: `Platform`, `DownloadFlow`. Thay chuỗi tên nền tảng/flow trong các file của plan này + `services/download/platforms.py` + `download_sources.py`.
2. `/analyze` trong `api/download/single.py` chỉ gọi service. Toàn bộ logic chuyển vào `services/download/analyze.py`.
3. `services/download/handlers/` — 1 file cho mỗi nền tảng (douyin, tiktok, youtube, bilibili, facebook, x, instagram, xiaohongshu, kuaishou). Lỗi riêng của nền tảng xử lý trong handler.
4. `services/download/fetch.py` thay `platform_fetch.py`; `execute.py` và `pipeline/source.py` cùng gọi nó.
5. Chuyển vào `proxy_platforms/`: `xiaohongshu.py` → `proxy_platforms/xiaohongshu.py`, `bilibili_detail.py` → `proxy_platforms/bilibili.py`.
6. Tách phần parse thuần của XHS sang `domain/download/mappers/xiaohongshu.py` để `tikhub_platforms/xiaohongshu.py` không import từ `proxy_platforms/`.
7. Bỏ nhánh theo nền tảng khỏi `execute.py` (map lỗi XHS, log XHS, semaphore Douyin) và `pipeline/source.py` (các nhánh `xiaohongshu`) → về handler tương ứng.
8. Xoá code chết:
   - `proxy_pool.py`: `douyin_proxy_pool`, `douyin_proxy_max_attempts`, `douyin_detail_cache_ttl`
   - `douyin_rate_limit.py`: `list_semaphore`, `DouyinRateLimitError`
   - `prepare_xiaohongshu_url`
   - nhánh `url=` của `resolve_owned_start` (hai caller đều truyền `None`)

## Không làm

- Router `/channel/analyze`, batch, `/start`.
- Gộp danh sách nền tảng / hostname / regex video id đang lặp ở nhiều nơi.
- Logic Bilibili và cookie YouTube bên trong `pipeline/downloader.py`.
- `app/douyin_services/`, đổi tên hay gộp các mapper đang có.
- Mọi thay đổi hành vi, kể cả bước giải link `xhslink` qua proxy khi flow là TikHub.

## Ghi chú khi làm

- Flow lấy từ `download_sources.current_method`, giữ đúng logic `platform_for` hiện tại (link CDN đi TikHub; TikHub được chọn mà tắt → `download_platform_unavailable` trước khi tạo analysis / trừ credit).
- Bước chuẩn hoá URL XHS phải chạy trước billing như hiện nay.
- `_origin_format` gọi `probe_media` (mạng) → phần probe ở lại tầng flow, mapper chỉ nhận kết quả.
- Ước lượng: ~25 file nguồn (mới / chuyển / sửa / xoá), ~15 file test sửa import. Phần lớn là chuyển code.

## Các bước

Chạy `cd backend && python -m pytest -q -n auto` trước khi sửa (baseline) và sau mỗi bước:

1. constants
2. chuyển `proxy_platforms/` + mapper XHS
3. handlers + `fetch.py` (execute, source)
4. analyze service + router
5. xoá code chết

## Tiêu chí xong

- [ ] `/analyze` trong router không còn import TikHub/XHS và không so sánh tên nền tảng.
- [ ] `analyze.py`, `fetch.py`, `execute.py`, `pipeline/source.py`, `handlers/` không còn chuỗi tên nền tảng — dùng `Platform.*` / `DownloadFlow.*`.
- [ ] Mỗi handler chọn flow bằng `match flow`; service chỉ bắt `AppError`.
- [ ] `tikhub_platforms/` không import từ `proxy_platforms/`; `mappers/xiaohongshu.py` không gọi mạng.
- [ ] Không còn `platform_fetch.py`, `services/download/xiaohongshu.py`, `bilibili_detail.py`.
- [ ] Test hiện có vẫn pass; test chỉ sửa đường import / target monkeypatch, và xoá test của code chết ở mục 8.
