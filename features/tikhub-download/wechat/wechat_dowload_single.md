claude --resume 7736cc63-6243-4ded-9760-97137add6dcd
# WeChat Channels (视频号) download single qua TikHub — nghiên cứu (2026-10-16)

Kiến trúc chung + công tắc: [../kien-truc-tikhub.md](../kien-truc-tikhub.md). **Chưa có code, chưa gọi API thật** (chưa có link mẫu). Nguồn: SDK `tikhub/resources/wechat_channels_v2.py` + OpenAPI `https://api.tikhub.io/openapi.json`.

> ⛔ **Chặn trước khi làm:** file video WeChat Channels **bị mã hoá**, phải giải mã bằng `decode_key`. Rule `CLAUDE.md` cấm DRM bypass. Owner cần chốt trước có được làm không (xem mục [Mã hoá](#mã-hoá-video)).

## Hiện trạng trong app

- Chưa có nền tảng `wechat` ở backend: không có handler `pipeline/platforms/`, không có trong `detect_platform`, catalog, `tikhub_platforms/`.
- SPA: `wechat` nằm trong `COMING_SOON_PLATFORM_IDS` (`frontend/src/pages/downloadPlatforms.ts:79`), chip "Soon".
- yt-dlp không có extractor WeChat Channels → nếu làm thì là `TIKHUB_ONLY_PLATFORMS` như Kuaishou.

## Endpoint

Chỉ có **V2**, tất cả là `POST` JSON (khác Kuaishou/TikTok là `GET`). Giá **$0.01/lần** (đắt hơn các nền tảng khác).

| Link | Gọi | Khoá giá đề xuất |
|---|---|---|
| Share `https://weixin.qq.com/sph/<code>` | `wechat_channels_v2.fetch_video_detail(share_url=url, raw=False)` | `download.analyze.tikhub.wechat.share_url` |
| Có objectId số (từ list kênh / search) | `fetch_video_detail(object_id=<id>, raw=False)` | `download.analyze.tikhub.wechat.object_id` |

- Tham số chọn 1, ưu tiên `object_id` > `export_id` > `share_url`.
- `share_url` phải khớp regex `^https?://weixin\.qq\.com/sph/[A-Za-z0-9]+/?$` → link có query/khác dạng sẽ 422. Cần chuẩn hoá trước khi gọi.
- `export_id` (`export/...`) chỉ có trong kết quả search, **hết hạn nhanh** → không dùng cho Download Single.
- Link web `channels.weixin.qq.com/web/pages/feed?oid=...&nid=...`: **chưa rõ** `oid` có phải objectId số không (cần thử). Nếu không → chỉ nhận link `sph`.
- Người dùng chủ yếu copy link trong app WeChat → thường ra dạng `weixin.qq.com/sph/...`.
- `page_hosts` đề xuất: `("weixin.qq.com", "channels.weixin.qq.com")`. CDN video là host khác (`finder.video.qq.com`, chưa xác nhận).

### Timeout / retry

- Tài liệu: phản hồi chậm, đặt timeout **30 giây**, timeout nhỏ hơn = bị trừ tiền mà không nhận được kết quả. SDK mặc định `DEFAULT_TIMEOUT = 30.0` → OK.
- SDK `max_retries=3`, retry cả timeout/5xx kể cả `POST` → 1 lần analyze lỗi mạng có thể bị TikHub trừ tối đa 4 × $0.01. Cân nhắc `TikHub(..., max_retries=0 hoặc 1)` riêng cho WeChat.

## Response (`raw=False`, khuyên dùng)

`data` là 1 object video:

| info | Field | Ghi chú |
|---|---|---|
| `id` | `data.id` | objectId 64-bit (> 2^53) — giữ dạng **string** |
| `title` | `data.title` | |
| `uploader` | `data.nickname` | `data.username` = `v2_…@finder` (dùng cho list kênh sau này) |
| `timestamp` | `data.create_time` | |
| `webpage_url` | link `sph` người dùng nhập | Không có URL trang cố định theo id |
| media | `data.media.full_url` (= `url` + `url_token`) | Kèm `decode_key` |
| `duration`, `width/height`, `thumbnail` | trong `data.media` (chưa rõ tên field) | Cần response thật để map |
| khác | `read_count`, `like_count`, `fav_count`, `forward_count`, `comment_count`, `object_type`, `location` | |

`raw=True`: `data.objects[0]` (camelCase), media ở `data.objects[0].objectDesc.media[0]` (`url`, `urlToken`, `decodeKey`), mã lỗi `data.baseResponse.ret`.

- **Không có nhiều chất lượng**: response chỉ 1 media → 1 format, `representative_format` luôn trả nó.
- `object_type` có thể là bài ảnh → cần kiểm tra trả `None` / `download_private_or_removed`.

## Mã hoá video

- `url` trần bị chống hotlink → phải dùng `full_url` (kèm token).
- Tải về được (HTTP 200) nhưng **file MP4 mã hoá, không phát được**. Phải giải mã bằng `decode_key` (theo tool công khai của TikHub/Evil0ctal: XOR phần đầu file với keystream sinh từ key).
- **Mỗi lần gọi API trả link + `decode_key` mới.** Key và file phải cùng 1 response → không thể tách analyze và download như các nền tảng khác nếu cache hết hạn; `_play` + retry "gọi TikHub lại 1 lần" phải lấy lại cả key.
- Hệ quả với kiến trúc hiện tại:
  - `_download_cdn` (yt-dlp tải thẳng) không đủ — cần bước giải mã sau khi tải, trước thumbnail/transcode.
  - Cache detail phải lưu cả `decode_key` cùng `full_url`.
  - Download lại (gọi TikHub lần 2) = thêm $0.01.

⚠️ Đây là giải mã cơ chế bảo vệ nội dung của nền tảng. `CLAUDE.md`: "**Không** watermark removal / spoof / DRM bypass"; ngoại lệ hiện có chỉ cho mint worker lấy cookie. **Owner phải quyết định** — nếu không chấp nhận thì WeChat Channels không làm được qua TikHub (không có endpoint trả file đã giải mã).

## Kế hoạch nếu owner duyệt (chưa làm)

1. `tikhub_platforms/wechat.py` (`WeChatTikHub`): `endpoint_for` (`share_url` / `object_id`), `request` (`raw=False`), `parse` → `data` hoặc `None`; ghi đè `info`, `_play`, `download` (tải + giải mã).
2. Nền tảng mới: `pipeline/platforms/wechat.py`, `pipeline/source.py` `detect_platform`, catalog `services/download/platforms.py`, thêm vào `TIKHUB_ONLY_PLATFORMS`, bỏ khỏi `COMING_SOON_PLATFORM_IDS`.
3. Migration giá **mới** (`0008`, không sửa `0007`): `download.analyze.tikhub.wechat.share_url`, `...object_id`.
4. Test như Kuaishou (`test_tikhub_platforms.py`, `test_download_analyze_billing.py`, `test_download_platforms.py`, frontend chip).

## Cần thử với link thật (mỗi lần $0.01)

1. Lưu response mẫu `raw=False` + `raw=True` vào `wechat/response.json` → map `duration`, kích thước, thumbnail, codec.
2. CDN `full_url`: cần header (`Referer`, UA) không, hạn link bao lâu.
3. Link web `channels.weixin.qq.com/...?oid=` có dùng được làm `object_id` không.
4. Video không mã hoá (`decode_key` rỗng/`0`) có tồn tại không.
5. Bài ảnh / live trả gì.

Bước tiếp sau (batch): `fetch_user_videos(username, last_buffer)` cho list kênh, cần `username` `v2_…@finder` (lấy từ `fetch_video_detail` hoặc `fetch_channel_id_to_username`).
