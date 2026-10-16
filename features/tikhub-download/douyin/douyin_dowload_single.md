# Douyin download single qua TikHub (cập nhật 2026-10-16)

Kiến trúc chung + công tắc: [kien-truc-tikhub.md](../kien-truc-tikhub.md). Code: `tikhub_platforms/douyin.py` (`DouyinTikHub`). Đường dẫn tính từ `tool-reup-video/backend/app/`.

- **Phạm vi:** Download Single (`analyze` + `start`), thêm video vào Project và ROI preview (chung `download_platform_media`). Batch: chỉ bước tải từng video (tải thẳng link CDN); liệt kê kênh vẫn dùng cookie.
- **SDK:** `tikhub>=2.2,<3`. Bật bằng `TIKHUB_API_KEY`.

## Commit (`feat/aplly-tikhub-for-remove-cookies`)

`ffbe652d` aweme qua TikHub · `4b1ed20f` bỏ cookie khi tải CDN · `a154ccd3` giá theo endpoint · `ccc8a43d` không fallback yt-dlp khi có key · `14d64f80` module `tikhub_platforms` + TikTok + sửa batch CDN · `f79e119f` Xiaohongshu, khoá `.tikhub.`, công tắc theo endpoint, gộp migration `0007_seed_tikhub_analyze_pricing`.

## Endpoint (Web)

| Link | Endpoint | Khoá giá |
|---|---|---|
| Có `aweme_id` (`/video/<id>`, `iesdouyin.com/share/video/<id>`, `?modal_id=<id>`) | `douyin_web.fetch_one_video(aweme_id)` | `download.analyze.tikhub.douyin.aweme_id` |
| Rút gọn `v.douyin.com/...` | `douyin_web.fetch_one_video_by_share_url(share_url)` | `download.analyze.tikhub.douyin.share_url` |

- Tách id: `aweme_id_from_url` (regex, không gọi mạng; `douyin_detail.py` cũ cũng dùng). Dãy số trần không hỗ trợ (`unsupported_platform`).
- `parse` lấy `data.aweme_detail` — aweme gốc, mapper `domain/download/mappers/douyin.py` đọc thẳng. Bản Web có nhiều `bit_rate` hơn App (20 vs 5, cả H.264 lẫn H.265).

**Không dùng App** (`app/v3/fetch_one_video_by_share_url`): video bị chặn khu vực bản quyền trả `aweme_details: null`, `filter_list[].reason = 8`. Bản Web trả đủ.
- ⚠️ Bản Web trả cả video App chặn vì bản quyền — chưa báo owner.
- ⚠️ Docs: video đã xoá/giới hạn vẫn HTTP 200 + `filter_detail` và **vẫn tính tiền**.

## Cache

- Khoá `douyin:tikhub:<digest>` (luồng cũ: `douyin:{identity|shared_cookie|user_cookie}:<digest>`). TTL `platform_detail_cache_ttl("douyin")`, mặc định 180 giây, 0 = tắt.
- Bình thường 1 request TikHub/video (analyze gọi, start lấy cache). Gọi thêm khi cache hết hạn hoặc tải lỗi trên cache.
- Link rút gọn và link dài cùng video là 2 mục cache khác nhau.

## Tải CDN

Không cookie, không Referer: đã đo `zjcdn.com` → `206 video/mp4`. Link có chữ ký + hạn trong URL. Handler Douyin vẫn thêm Referer/Origin + impersonate.

## Lỗi (có key, không quay về yt-dlp)

| Tình huống | Analyze | Start |
|---|---|---|
| `TikHubError` | 502 (429 → `download_rate_limited`) | Job fail |
| 200 nhưng không có `aweme_detail` | `download_private_or_removed` | `download_private_or_removed` |
| Không có format (bài ảnh) | `download_format_unavailable` | — |

Analyze Douyin hiện thông báo chung "Hệ thống đang gặp lỗi…" (owner 2026-10-09, `api/download/single.py`). Start fail → hoàn credit.

## Billing

- Quote (`POST /api/billing/quote`) và claim (`POST /api/download/analyze`) cùng gọi `analyze_pricing_key(db, url)` với **đúng URL người dùng gõ**; `reserve_from_quote` kiểm tra khoá khớp. Lỗi analyze → `release_download_charge` hoàn credit.
- Dòng giá tắt → endpoint về luồng cũ (`douyin_detail` → yt-dlp + cookie), tính `download.analyze`.
- Không đổi: `download.media` (theo phút; lần gọi TikHub thứ 2 ở start không thu thêm), `download.channel_analyze`, project thêm video bằng URL (theo dung lượng).

## Test

- `test_tikhub_platforms.py`: registry, chọn endpoint theo dạng link, cache, bị lọc → None, map lỗi, khoá giá, tải CDN, link CDN batch bỏ qua TikHub, gọi lại 1 lần khi cache hỏng, analyze không chạy yt-dlp.
- `test_platform_fetch.py`, `test_download_analyze_billing.py` (khoá theo endpoint, không key / dòng tắt → `download.analyze`, trừ đúng credit), `test_billing_pricing.py`.
- 2 test fail có sẵn, không liên quan: `test_douyin_proxy_failover::test_source_download_surfaces_an_unopened_short_link`, `test_source::test_probe_media_timeout_is_invalid_upload` (`WinError 193`).
- Thật: project 98 link `v.douyin.com/rPDuJEntwQ8/` 720p, 1 request, ~26 MB, upload S3 ok; Download Single user đã test.

## Còn tồn tại

1. Chưa xoá luồng cookie cũ (`douyin_detail.py`, nhóm A trong [xoa-luong-cookie.md](../xoa-luong-cookie.md)).
2. Liệt kê kênh / batch vẫn `DouyinAPIClient` + Cookie Profile.
3. Bản quyền: chờ owner quyết.
4. Server ở Trung Quốc đại lục phải dùng `https://api.tikhub.dev` (`base_url`), code chưa cấu hình được.
5. `single.py` đoán mã lỗi bằng chữ (`classify_download_error`), mất mã `AppError` cụ thể.

## Triển khai

`TIKHUB_API_KEY` vào `backend/.env` → restart → `alembic upgrade head` (seed `0007_seed_tikhub_analyze_pricing`).
