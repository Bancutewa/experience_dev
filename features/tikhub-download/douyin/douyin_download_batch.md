# Plan: Douyin download batch (liệt kê kênh) qua TikHub (2026-10-16)

Kiến trúc chung: [kien-truc-tikhub.md](../kien-truc-tikhub.md). Single: [douyin_dowload_single.md](douyin_dowload_single.md). Luồng hiện tại: [luong-tai-hien-tai.md](../luong-tai-hien-tai.md) §4. Đường dẫn tính từ `tool-reup-video/backend/app/`.

## Vấn đề

1. **Liệt kê kênh bị chặn.** `POST /api/download/channel/analyze` với Douyin vẫn gọi thẳng web API `/aweme/v1/web/aweme/post/` (`services/download/channel/douyin.py`, `DouyinAPIClient.get_user_post`), kèm Cookie Profile của user và proxy pool. Từ 2026-10-16, mọi proxy đều bị trả `403 Blocked by ArgusSecurityPlugin Uifid Not Found`:
   - client gửi `"uifid": ""` (`douyin_services/api_client.py:320`);
   - cookie chỉ có `UIFID_TEMP`, không có `UIFID`.

   Đổi proxy không giúp được. Lỗi lại bị xếp vào `download_rate_limited`, nên code thử lần lượt 5 proxy và đánh dấu lỗi cho cả 5.
2. **Link lưu lúc liệt kê không đúng chất lượng và chết sớm.** `extract_cdn_video_url` (`domain/download/mappers/douyin.py:248`) lấy link **đầu tiên** không watermark trong `play_addr_h264` → `play_addr_265` → … → `bit_rate`. Nó không xét độ phân giải và chỉ lưu 1 link vào `DownloadAnalysisItem.cdn_url`. Lúc tải, `tikhub_platforms/base.py:178` tải thẳng link đó: bỏ qua `batch.quality` và không thử lại khi link lỗi. Đo trên [response_batch.json](response_batch.json):

   | aweme_id | Link đang lưu | Độ phân giải | Bản cao nhất trong `bit_rate` |
   |---|---|---|---|
   | 7696095413049519035 | `play_addr_h264` | 576p | 1080p |
   | 7694616570371795633 | `play_addr_h264` | 576p | 720p |
   | 7693130125483358705 | `play_addr_h264` | 576p | 720p |
   | 7691654162874209969 | `play_addr_h264` | 576p | 720p |
   | 7690871046162295729 | `play_addr_h264` | 720p | 720p |
   | 7690160196848958897 | **`download_addr`** (`api-play.amemv.com/aweme/v1/play/`) | — | 720p |
   | 7688636235330339054 | `play_addr_h264` | 576p | 720p |

   - 6/7 video ra 576p dù chọn 1080p, trong khi tên file vẫn ghi `_1080p`.
   - `download_addr` trên Douyin thường là **bản có watermark**. `_best_media_url` không nhận ra vì chỉ xét dấu hiệu watermark trong URL. Chưa tải thử nên chưa chắc chắn.
   - Hạn link: mốc hết hạn nằm trong URL (`zjcdn.com/{sign}/{hex_expire}/video/...`). Tính từ `time_stamp` của response:

     | Link | Hex | Còn sống |
     |---|---|---|
     | `video.play_addr` | `6ad1dbe0` (= `video.cdn_url_expired`) | ~1 giờ |
     | `video.bit_rate[].play_addr` | `6ad31f50` | ~24 giờ |

     Analysis sống 24 giờ (`ANALYSIS_TTL`, `models/download_analysis.py:24`). Vì vậy bấm `batch/start` sau hơn 1 giờ vẫn qua kiểm tra, nhưng item lỗi lúc tải. Đây là suy ra từ URL, phải kiểm chứng ở T8.

## Phạm vi

- **Làm:**
  - Liệt kê kênh Douyin qua TikHub, không cookie.
  - Lưu **mọi mức chất lượng** của từng video lúc liệt kê, đến lúc tải mới chọn mức gần `batch.quality` nhất (B2).
  - Link CDN lỗi thì gọi lại TikHub 1 lần (C).
  - Phần chung đặt ở `BaseTikHubPlatform`. Nền tảng con chỉ khai báo endpoint và cách đọc kết quả.
- **Không làm:**
  - Tên file theo độ phân giải thật, cảnh báo chất lượng trên UI (owner 2026-10-16).
  - Liệt kê kênh cho TikTok, Kuaishou, XHS: base sẵn sàng, chưa viết hook.
  - Instagram, YouTube, Bilibili, Facebook: không đổi.
  - Xoá luồng cũ: để task xoá cookie ([xoa-luong-cookie.md](../xoa-luong-cookie.md)).

## Endpoint

`GET /api/v1/douyin/app/v3/fetch_user_post_videos`. SDK `tikhub>=2.2` đã có hàm này:

```python
client.douyin_app_v3.fetch_user_post_videos(
    sec_user_id=..., max_cursor=0, count=20, sort_type=0, channel="normal",
)
```

| Tham số | Giá trị | Ghi chú |
|---|---|---|
| `sec_user_id` | từ `parse_douyin_channel_url` (`/user/{sec_uid}`) | Giữ hàm parse hiện có |
| `max_cursor` | `0` cho trang đầu, sau đó lấy `data.max_cursor` | Thời điểm đăng (ms) của video cũ nhất trong trang. Mẫu: `1790157600000` = `create_time` của video cuối × 1000 |
| `count` | `20` | Mẫu gọi với 20 |
| `sort_type` | `0` (mới nhất) | |
| `channel` | `"normal"` | |

Response mẫu ([response_batch.json](response_batch.json), kênh 耶牌棉花糖):

- `code: 200`, `message: "Request successful. This request will incur a charge."`
- `data`: `status_code: 0`, `has_more: 0` (**kiểu int**), `max_cursor`, `min_cursor`, `aweme_list` (7 video), `sec_uid`, `uid`.
- Mỗi phần tử `aweme_list` là aweme gốc, cùng dạng với web API. Mapper hiện có đọc được 7/7 video (`id`, `title`, `thumbnail_url`, `duration_seconds`, `created_at`), và `channel_title_from_payload` trả `耶牌棉花糖`.
- `video.bit_rate` có 6–8 mức (ví dụ video đầu có 1080 / 720 ×3 / 576 ×3 / 540), mỗi mức có `play_addr.{width, height, url_list, data_size}` và `bit_rate`.

## Thiết kế

### Nguyên tắc

- Base chứa toàn bộ logic chung: phân trang, chọn mức chất lượng, công tắc theo dòng giá, gọi lại khi link chết. Base **không chứa giá trị riêng của nền tảng nào**.
- Nền tảng con khai báo hằng số có tên (endpoint, kích thước trang, tham số SDK) và cách đọc response. Không có literal nằm rải rác trong logic.
- Chọn mức chất lượng theo **đúng một quy tắc**, dùng chung cho cả tải lẻ lẫn batch.
- Minh bạch: lúc tải, log ghi lại mức được yêu cầu và mức được chọn, để biết vì sao một video ra 480p.

### 1. Kiểu dữ liệu chung (`domain/download/`)

`MediaFormat`, một mức chất lượng của một video, không gắn với nền tảng nào:

```python
@dataclass(frozen=True)
class MediaFormat:
    short_edge: int   # cạnh ngắn: dọc 1080×1920 → 1080, khớp nhãn 1080p
    pixels: int
    bitrate: int
    url: str
```

`pick_format(formats, quality) -> MediaFormat | None`, quy tắc chọn duy nhất. Quy tắc này được **chuyển ra** từ `_sorted_bit_rows`, không viết lại:

| `quality` | Thứ tự |
|---|---|
| `"{n}p"` | `abs(short_edge − n)` tăng dần → `bitrate` giảm → `pixels` giảm |
| `"lowest"` | `bitrate` tăng → `pixels` tăng |
| khác (`"highest"`, `None`) | `pixels` giảm → `bitrate` giảm → `short_edge` giảm |

`_sorted_bit_rows` / `play_url_from_aweme` (tải lẻ) chuyển sang gọi `pick_format`. Test tải lẻ hiện có phải vẫn pass, không sửa test.

`ChannelVideoItem` thêm `formats: tuple[MediaFormat, ...] = ()`.

### 2. Lưu và chọn (`models/`, `services/download/analysis.py`)

- `DownloadAnalysisItem` thêm cột `formats_json` (JSON, nullable): danh sách `{short_edge, pixels, bitrate, url}`. Migration bằng `./scripts/migration.sh`.
- `persist_channel_analysis` ghi `formats_json` từ `ChannelVideoItem.formats`. `cdn_url` = `pick_format(formats, "highest").url`, giữ cho các chỗ đang đọc `cdn_url`.
- `media_url_for_item(item, quality)`:
  1. Có `formats_json` → `pick_format(..., quality).url`, kèm log `analysis item format pick item=… requested=1080p picked=720 bitrate=…`.
  2. Không có → `cdn_url` (Instagram, analysis tạo trước migration).
  3. Không có nữa → `source_url`.
- `execute.py:329` truyền `job.quality`.

Kết quả: batch 20 video chọn 1080, có 1 video chỉ có 480 → 19 video ra 1080, video kia ra 480 và log ghi rõ.

### 3. Base liệt kê kênh (`tikhub_platforms/base.py`)

Nền tảng con khai báo:

| Thuộc tính / hook | Ý nghĩa |
|---|---|
| `channel_endpoint: str \| None = None` | Nhãn endpoint, dùng cho khoá giá. `None` = nền tảng không liệt kê kênh qua TikHub |
| `channel_page_size: int` | Số video mỗi request |
| `channel_user_id(url) -> str` | Lấy id kênh từ URL, lỗi thì `ChannelListError` |
| `request_posts(client, user_id, cursor) -> Any` | Gọi SDK |
| `parse_posts(response) -> ChannelPage` | `ChannelPage(raws, next_cursor, has_more)` |
| `channel_item(raw) -> ChannelVideoItem \| None` | Map một phần tử, `None` = bỏ qua (bài ảnh, không có video) |
| `channel_title(response, raws) -> str \| None` | Tên kênh |

Base làm sẵn:

| | |
|---|---|
| `supports_channel` | `channel_endpoint is not None` |
| `channel_pricing_key()` | `download.channel_analyze.tikhub.{name}.{channel_endpoint}` |
| `channel_enabled(db)` | Cùng cơ chế với `endpoint_enabled`: dòng giá tắt hoặc thiếu → `False` |
| `list_channel(url, max_videos, cursor) -> ChannelListResult` | Xem bên dưới |

`list_channel`:
1. `channel_user_id(url)`.
2. Lặp: `request_posts` → `parse_posts` → `channel_item`. Dừng khi đủ `max_videos`, khi `has_more` false, hoặc sau `MAX_EMPTY_CHANNEL_PAGES` trang rỗng liên tiếp (hằng số của base, cùng giá trị với `_MAX_EMPTY_PAGES` hiện tại).
3. Trang sau lỗi mà đã có video → trả danh sách đang có, `has_more=True`, `next_cursor` = cursor của trang lỗi (giữ cách BE-122).
4. Trang đầu lỗi: `TikHubRateLimitError` → `ChannelListError("download_rate_limited")`, `TikHubError` khác → `ChannelListError("download_failed")`. Response 200 mà không có video → danh sách rỗng, không trả `cookies_required`.
5. `cookie_source="none"`. Không cache, không proxy, không fallback sang luồng cũ.

### 4. Douyin (`tikhub_platforms/douyin.py`)

```python
channel_endpoint = "user_videos"
channel_page_size = 20
CHANNEL_SORT_NEWEST = 0
CHANNEL_FEED = "normal"
```

| Hook | Douyin |
|---|---|
| `channel_user_id` | `parse_douyin_channel_url` |
| `request_posts` | `client.douyin_app_v3.fetch_user_post_videos(sec_user_id=…, max_cursor=cursor or 0, count=self.channel_page_size, sort_type=CHANNEL_SORT_NEWEST, channel=CHANNEL_FEED)` |
| `parse_posts` | `data.aweme_list`, `data.max_cursor`, `int(data.has_more) == 1` |
| `channel_item` | `item_from_aweme` |
| `channel_title` | `channel_title_from_payload` |

Mapper `domain/download/mappers/douyin.py`:
- Thêm `formats_from_bit_rate(video) -> tuple[MediaFormat, ...]`, dựng từ `_bit_rate_entries` (đã trả `short_edge, pixels, bit_rate, play_addr`). URL của mỗi mức lấy bằng `cdn_from_play_addr`.
- `item_from_aweme` điền `formats`. Có `formats` thì `cdn_url` = mức cao nhất, không có (aweme thiếu `bit_rate`) thì vẫn dùng `extract_cdn_video_url`.
- Với response mẫu, cả 7 video đều có `bit_rate`, nên không video nào còn lấy từ `play_addr` hay `download_addr`.

### 5. Gọi lại khi link chết (C, ở base)

`BaseTikHubPlatform.download(url, …, page_url=None)`, nhánh link CDN (`base.py:178`):
- Tải lỗi và có `page_url` thuộc `page_hosts` → `_play(page_url, quality)` (gọi TikHub qua `get_detail`, chọn bằng `pick_format`) → tải lại **1 lần**. Lỗi tiếp thì báo lỗi.
- Giống cơ chế "lỗi trên cache → gọi lại 1 lần" đang có ở nhánh URL trang, nên mọi nền tảng TikHub đều có. Log `tikhub cdn link failed platform=… job=… — refetching from page once`.
- `page_url` đi theo đường: `execute.py` (`job.source_url`, là URL trang) → `download_platform_media(..., page_url=)` → `tikhub.download`.
- Mỗi lần gọi lại tốn thêm 1 request TikHub, không thu thêm credit, giống lần gọi thứ 2 ở start của tải lẻ.

### 6. Nối vào luồng (không gắn với Douyin)

`tikhub_platforms/__init__.py` thêm `channel_reader_for(name, db) -> BaseTikHubPlatform | None`: trả `platform_for(name)` nếu `supports_channel` và `channel_enabled(db)`, ngược lại `None`.

| File | Đổi |
|---|---|
| `api/download/channel.py` `analyze_channel_url` | `reader = channel_reader_for(platform, db)`. Có reader thì: bỏ điều kiện `batch_require_user_cookie` và không resolve cookie, không lấy `list_semaphore`, gọi `reader.list_channel(...)`. Không có thì luồng cũ giữ nguyên |
| `api/download/channel.py` `list_download_platforms` | `batch_require_user_cookie = desc.batch_require_user_cookie and channel_reader_for(id, db) is None` |
| `application/download_billing.py` | `OP_CHANNEL_ANALYZE`: có reader thì dùng `reader.channel_pricing_key()`, ngược lại `KEY_CHANNEL_ANALYZE`. Quote và claim cùng gọi một hàm nên ra cùng khoá |
| `migrations/` | Cột `formats_json` + seed dòng giá `download.channel_analyze.tikhub.douyin.user_videos` (bật, theo video như `download.channel_analyze`) |

`platforms.py:88` (`batch_require_user_cookie=True`) giữ nguyên, vì luồng cũ vẫn cần khi TikHub tắt.

## Task

| # | Việc | Kiểm chứng |
|---|---|---|
| T1 | `MediaFormat` + `pick_format`; `play_url_from_aweme` gọi `pick_format` | Test cũ của tải lẻ Douyin pass, không sửa; test mới: chọn 1080 / 720 / gần nhất / `highest` / `lowest` / danh sách rỗng |
| T2 | `formats_from_bit_rate`, `item_from_aweme` điền `formats` | Fixture `response_batch.json`: video đầu có mức 1080; 7/7 `cdn_url` lấy từ `bit_rate`; không còn `download_addr` |
| T3 | Cột `formats_json`, `persist_channel_analysis`, `media_url_for_item(item, quality)` | Có JSON chọn 1080 → link 1080; video chỉ có 576 → 576; không có JSON → `cdn_url`; không có nữa → `source_url` |
| T4 | Base: hook + `list_channel`; hook Douyin | Fixture: 7 item, tên kênh, `has_more=False`; 2 trang; dừng ở `max_videos`; trang 2 lỗi → trả một phần; 429 → `download_rate_limited`; rỗng → `[]` |
| T5 | `channel_reader_for`, khoá giá, seed dòng giá | Dòng giá bật → TikHub; tắt hoặc thiếu → luồng cũ; quote và claim cùng khoá |
| T6 | `analyze_channel_url` + `GET /platforms` | Không gửi `cookie_profile_id` → 200 (mock TikHub), cờ `batch_require_user_cookie=false`; TikHub tắt → vẫn 400 `cookies_required` |
| T7 | C: `page_url` + gọi lại 1 lần | Mock CDN lỗi 403 → gọi TikHub 1 lần → tải ok; lỗi lần 2 → job fail và hoàn credit; không có `page_url` → hành vi cũ |
| T8 | Chạy thật | Liệt kê kênh mẫu `MS4wLjABAAAAtlbZ…` → batch 3 video chọn 1080 → video đầu ra 1080, video khác ra 720, log ghi mức chọn, upload S3 ok. **Đợi hơn 1 giờ mới bấm start** để kiểm chứng link `bit_rate`; sửa tay một link trong `formats_json` cho hỏng để kiểm chứng C |

Thứ tự T1 → T8, backend làm trước UI. FE: kiểm tra `DownloadBatch.tsx` có đọc cờ `batch_require_user_cookie` không (T6); nếu không đọc thì báo lại, không tự sửa.

Test theo phạm vi: `test_tikhub_platforms.py`, `test_download_channel*.py`, `test_download_analyze_billing.py`, `test_billing_pricing.py`, test mapper Douyin.

## Rủi ro / cần owner quyết

1. **Giá:** TikHub tính tiền mỗi request (một trang tối đa 20 video), còn mình thu theo số video. Cần chốt đơn giá cho dòng mới.
2. **Endpoint App và bản quyền:** bản tải lẻ không dùng App vì video bị chặn bản quyền trả `null`. Bản liệt kê App có thể lọc mất video (danh sách thiếu nhưng không báo). Nếu gặp thì cân nhắc `douyin_web.fetch_user_post_videos`; chỉ cần đổi `request_posts`.
3. Hạn ~24 giờ của link `bit_rate` mới là suy ra từ URL, phải kiểm chứng ở T8.
4. `formats_json` làm mỗi item nặng thêm khoảng 6–8 URL dài. 200 video × 8 URL vẫn nhỏ, nhưng nên kiểm tra kích thước dòng.
5. Server ở Trung Quốc đại lục phải dùng `api.tikhub.dev`. Code chưa cấu hình được, giống tồn tại 4 của bản tải lẻ.

## Triển khai

Đã có `TIKHUB_API_KEY` trong `backend/.env` → `./scripts/migration.sh` (cột `formats_json` + seed dòng giá) → restart. Không ghi API key vào tài liệu hay code.
