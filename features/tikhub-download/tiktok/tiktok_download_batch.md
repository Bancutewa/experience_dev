# Plan: TikTok download batch (liệt kê kênh) qua TikHub (2026-10-16)

Làm theo khuôn Douyin: [douyin_download_batch.md](../douyin/douyin_download_batch.md) (commit `47cca72d`). Kiến trúc chung: [kien-truc-tikhub.md](../kien-truc-tikhub.md). Tải lẻ TikTok: [tiktok_dowload_single.md](tiktok_dowload_single.md). Đường dẫn tính từ `tool-reup-video/backend/app/`.

## Owner chốt (2026-10-16)

1. **Catalog động:** `GET /platforms` và `/channel/analyze` coi một nền tảng là liệt kê được kênh khi catalog cho phép **hoặc** `channel_reader_for(...)` có reader. TikTok chỉ hiện là hỗ trợ khi TikHub bật và dòng giá bật.
2. **Giá:** seed `download.channel_analyze.tikhub.tiktok.user_videos` ở 0 credit, giống Douyin.
3. **Endpoint:** `tiktok_app_v3.fetch_user_post_videos_v3` (owner gọi thử, response mẫu bên dưới).

## Phạm vi

- **Làm:** liệt kê kênh TikTok (`tiktok.com/@username`) qua TikHub, lưu mọi mức chất lượng, chọn mức lúc tải, gọi lại TikHub khi link chết. Tất cả dùng lại phần đã có trong `BaseTikHubPlatform`.
- **Không làm:** thêm cột DB (đã có `formats_json`), sửa FE, liệt kê kênh cho Kuaishou hay XHS.

## Endpoint

`GET /api/v1/tiktok/app/v3/fetch_user_post_videos_v3`. SDK `tikhub>=2.2` có sẵn:

```python
client.tiktok_app_v3.fetch_user_post_videos_v3(
    unique_id=..., max_cursor=0, count=20, sort_type=0,
)
```

| Tham số | Giá trị | Ghi chú |
|---|---|---|
| `unique_id` | `@handle` trên URL, ví dụ `uncle.tan1992` | Endpoint nhận thẳng username, **không cần** gọi thêm request để đổi sang `sec_user_id` |
| `max_cursor` | `0` cho trang đầu, sau đó lấy `data.max_cursor` | Cursor dạng mờ, đơn vị ms; **không** bằng `create_time` của video cuối (mẫu: `1790177884160` so với `1790197544000`), nên chỉ chuyển nguyên giá trị |
| `count` | `20` | Mẫu trả 20 video khi không gửi `count` |
| `sort_type` | `0` | Mẫu không gửi. ⚠️ Chưa xác minh `0` là "mới nhất" trên TikTok, kiểm chứng ở T6 |

### Response mẫu ([response_app_v3_fetch_user_post_videos_v3.json](response_app_v3_fetch_user_post_videos_v3.json), kênh `uncle.tan1992`)

- `code: 200`. `data`: `aweme_list` (20 video), `has_more: 1` (**int**, giống Douyin), `max_cursor`, `min_cursor`, `status_code`.
- Mỗi phần tử là aweme đầy đủ (144 field). Bản V3 "rút gọn" vẫn có `video.bit_rate` (4 mức: 720 / 576 ×3).
- Chạy mapper Douyin hiện có trên 20 video:

  | | Kết quả |
  |---|---|
  | `item_from_aweme` | 20/20 có id, `cdn_url`, title, thời lượng, ngày đăng |
  | `formats` | 20/20 có mức; 13 video có 720 + 576, 7 video chỉ có 576. Chọn 1080 → ra 720 hoặc 576 |
  | `channel_title_from_payload` | `Uncle Tân 🇻🇳` |
  | Thumbnail | `.webp`, trình duyệt hiển thị được (bộ lọc HEIC không ảnh hưởng) |
  | **URL trang** | ❌ ra `https://www.douyin.com/video/{id}`: `item_from_aweme` đang cố định domain Douyin |

- **Hạn link CDN:** `v16me.tiktokcdn.com/...?expire=...` sống **~24 giờ** với cả 20/20 video, bằng hạn analysis. Field `video.cdn_url_expired` của TikTok gần như bằng 0, không dùng được.
- **Video ghim:** 3 video đầu có `is_top: 1` và cũ hơn các video sau. ⚠️ Chưa biết trang 2 có trả lại video ghim không. Base hiện **không** lọc trùng theo id, nên có thể bị trùng (xem T2).
- `prevent_download: false` với cả 20/20. `aweme_type: 0`, không có bài ảnh.
- ⚠️ File mẫu có 32 escape JSON không hợp lệ (`\&` ×28 trong query của link ảnh, `\` + byte lỗi ×4), nên `json.load` thường không đọc được. Nhiều khả năng do lúc lưu file; SDK đọc response thật. Kiểm chứng ở T6.

## Thiết kế

### 1. Hook TikTok (`tikhub_platforms/tiktok.py`)

```python
ENDPOINT_USER_VIDEOS = "user_videos"
CHANNEL_SORT_NEWEST = 0      # sort_type, xác minh ở T6

channel_endpoint = ENDPOINT_USER_VIDEOS
channel_page_size = 20
```

| Hook | TikTok |
|---|---|
| `parse_channel_url` | Lấy `unique_id` từ path `/@{unique_id}` (có thể chứa dấu chấm). Link `/video/…`, `/photo/…` hoặc không có `@` → `ChannelListError("invalid_channel_url")`; host khác → `unsupported_platform` |
| `request_posts` | `client.tiktok_app_v3.fetch_user_post_videos_v3(unique_id=…, max_cursor=int(cursor or 0), count=count, sort_type=CHANNEL_SORT_NEWEST)`; cursor không phải số → `invalid_cursor` |
| `parse_posts` | `data.aweme_list`, `data.max_cursor`, `data.has_more` (dùng chung `_parse_has_more`) |
| `channel_item` | `item_from_aweme(raw, page_url=tiktok_page_url)` |
| `channel_title` | `channel_title_from_payload` |

### 2. URL trang theo nền tảng (`domain/download/mappers/douyin.py`)

`item_from_aweme(aweme, page_url: Callable[[dict], str] = douyin_page_url)`:
- `douyin_page_url(aweme)` → `https://www.douyin.com/video/{aweme_id}`: giữ hành vi hiện tại, Douyin không phải sửa.
- `tiktok_page_url(aweme)` (đặt trong `tiktok.py`) → `https://www.tiktok.com/@{author.unique_id}/video/{aweme_id}`. Không dùng `aweme.share_url`, vì link đó kèm query theo dõi (`?_r=1&u_code=0…`).
- URL trang này là `source_url` của item. Bước C (link chết → đọc lại trang) cần nó: `TikTokTikHub.endpoint_for` đọc id từ `/video/{id}` rồi gọi `fetch_one_video`.

### 3. Catalog động

| File | Đổi |
|---|---|
| `services/download/platforms.py` | TikTok: thêm `channel=ChannelMeta(max_videos_cap=200, default_max_videos=30, url_example="https://www.tiktok.com/@username", path_hints=("/@",))`. **`capabilities.channel_list` giữ `False`** |
| `api/download/channel.py` `list_download_platforms` | `channel_list = desc.capabilities.channel_list or channel_reader_for(desc.id, db) is not None` |
| `api/download/channel.py` `analyze_channel_url` | Tính `tikhub_reader` **trước** bước kiểm tra catalog; chặn bằng `channel_list_unsupported` chỉ khi catalog không cho **và** không có reader |

Khi TikHub tắt hoặc dòng giá tắt, TikTok trở lại như hiện tại: FE hiện "coming soon", API trả `channel_list_unsupported`. Không cần adapter cũ cho TikTok.

### 4. Migration `0009`

Seed `download.channel_analyze.tikhub.tiktok.user_videos` (`download_channel_analyze`, `item`, 0 credit), mẫu giống `0008`. Thêm file vào `tests/pricing_seed.py` và `EXPECTED_SEED` trong `test_billing_pricing.py`.

### Không phải đổi

`list_videos` (base), `channel_reader_for`, billing (`channel_analyze_pricing_key`), `formats_json` + `pick_format`, nhánh C, bộ lọc HEIC, batch start, worker (TikTok đã chạy tuần tự).

## Task

| # | Việc | Kiểm chứng |
|---|---|---|
| T1 | `item_from_aweme(page_url=…)` + `tiktok_page_url` | Test Douyin cũ pass, không sửa; aweme TikTok → `https://www.tiktok.com/@uncle.tan1992/video/{id}` |
| T2 | Hook TikTok. **Hỏi owner:** có thêm lọc trùng theo id vào `list_videos` của base không (video ghim) | Fixture rút gọn từ file mẫu: 20 item, tên kênh, `has_more=True`, `next_cursor`; 2 trang; `@user.name` parse đúng; `/video/` bị từ chối |
| T3 | Catalog động (`/platforms`, `/channel/analyze`) | TikHub bật → TikTok `channel_list=true` và analyze 200 không cookie; TikHub tắt → `channel_list=false` và `channel_list_unsupported` |
| T4 | Migration `0009` + seed test | Quote TikTok ra khoá `…tiktok.user_videos`; `test_billing_pricing` pass |
| T5 | Chạy test phạm vi | `test_tikhub_channel_list.py`, `test_tikhub_platforms.py`, `test_download_channel_analyze.py`, `test_download_analyze_billing.py`, `test_download_platforms.py`, `test_billing_pricing.py` |
| T6 | Chạy thật (owner bảo mới chạy) | Liệt kê `@uncle.tan1992` 30 video (2 trang) → kiểm tra trùng video ghim, thứ tự theo `sort_type=0`; batch 2 video chọn 1080 → ra 720; SDK đọc response không lỗi escape |

Ước tính: khoảng 4 file code (`tiktok.py`, `mappers/douyin.py`, `platforms.py`, `api/download/channel.py`), 1 migration, test.

## Rủi ro / còn mở

1. **Video ghim bị trùng giữa các trang:** chưa biết, cần quyết định có lọc trùng ở base không (T2). Lọc theo `ChannelVideoItem.id` trong `list_videos` khoảng 3 dòng, có lợi cho mọi nền tảng.
2. **Ý nghĩa `sort_type`:** chưa xác minh với TikTok (T6).
3. **Escape JSON lỗi:** nếu chính TikHub trả như vậy thì SDK sẽ lỗi lúc parse. Kiểm chứng ở T6.
4. **Catalog động** làm `GET /platforms` đọc DB thêm một lần cho mỗi nền tảng có reader (hiện là Douyin và TikTok). Không đáng kể.
