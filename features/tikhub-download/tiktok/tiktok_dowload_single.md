# TikTok download single qua TikHub (cập nhật 2026-10-16)

Kiến trúc chung + công tắc: [kien-truc-tikhub.md](../kien-truc-tikhub.md). Code: `tikhub_platforms/tiktok.py` (`TikTokTikHub`). Commit `14d64f80`.

- **Phạm vi:** Download Single (`analyze` + `start`), thêm video vào Project và ROI preview. TikTok không có liệt kê kênh → không có batch.
- Có key: không còn dùng extractor TikTok của yt-dlp, `storage/cookies/tiktok.txt`, hay Cookie Profile.

## Endpoint (App V3)

| Link | Endpoint | Khoá giá |
|---|---|---|
| Có id (`/@user/video/<id>`) | `tiktok_app_v3.fetch_one_video(aweme_id)` | `download.analyze.tikhub.tiktok.aweme_id` |
| Rút gọn (`vt.tiktok.com/…`, `vm.tiktok.com/…`, `tiktok.com/t/…`) | `tiktok_app_v3.fetch_one_video_by_share_url(share_url)` | `download.analyze.tikhub.tiktok.share_url` |

- Tách id: `tiktok_aweme_id`, regex `/(?:video|photo|v)/(\d+)`.
- `parse` lấy `data.aweme_detail` — đã là aweme, mapper Douyin đọc thẳng.
- `page_hosts = ("tiktok.com",)`; link CDN `tiktokcdn-us.com`, `tiktokv.us` tải thẳng.
- Link `http://` → share-url trả 400. Người dùng copy ra là `https://` nên không tự đổi.
- TTL cache `platform_detail_cache_ttl("tiktok")` (mặc định 180 giây, tạo dòng `tiktok` ở admin Proxy lần đầu).

**Không dùng Web `fetch_post_detail`:** chỉ nhận `itemId` (link rút gọn phải tự redirect), response camelCase phải chuyển đổi (~50 dòng), CDN chỉ link đầu dùng được và bắt buộc `Referer`; bản `_v2` còn cần cookie `tt_chain_token`.

## Response (`data.aweme_detail`)

`aweme_id`, `desc` (tiêu đề), `video.duration` (ms), `video.origin_cover`/`cover`, `video.play_addr`/`download_addr`, **`video.bit_rate[]`** (`gear_name`, `bit_rate`, `is_bytevc1` = H.265, `fps` chữ thường, `play_addr.{width,height,data_size,url_list}`).

## Test thật

- Cả 2 endpoint 200, cùng khoá. Video thử: 60 giây, 1080p 13.1 MB / 720p 7.0 MB / 576p 5.6 MB, H.265.
- CDN (`v16m`, `v45.tiktokcdn-us.com`, `api16-normal-useast5.tiktokv.us`): 206 không cookie, không Referer. Hạn link ~7 giờ.

## Billing

Seed `0007_seed_tikhub_analyze_pricing`, 0 credit. Dòng tắt → yt-dlp + cookie, tính `download.analyze`. Quote/claim chung `analyze_pricing_key` như Douyin. `download.media` không đổi.

## Test

`test_tikhub_platforms.py` (`TIKTOK_RESPONSE`): chọn endpoint, mapper 1080/720/576 + H.265, khoá giá, `download` chọn 720p + ghi đè tiêu đề + gọi lại 1 lần, analyze không chạy yt-dlp. `test_download_analyze_billing.py`: `test_quote_tiktok_uses_tiktok_keys`, `test_quote_without_tikhub_uses_download_analyze`.

## Còn tồn tại

1. Chưa test qua UI với link thật (mới test SDK, mapper, tải CDN bằng script).
2. Lỗi analyze hiện thông báo chung (502): `single.py` đoán mã bằng chữ, mất `download_private_or_removed`.
3. Bản App có thể gặp chặn khu vực như Douyin App (reason 8), chưa gặp.
4. `fps` chữ thường, mapper đọc `FPS` → fps trống (không ảnh hưởng tải).
