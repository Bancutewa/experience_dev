claude --resume 59764067-6048-44ba-9922-918866b5d8c9
# Kuaishou download single qua TikHub (cập nhật 2026-10-16)

Kiến trúc chung + công tắc: [../kien-truc-tikhub.md](../kien-truc-tikhub.md). Code: `tikhub_platforms/kuaishou.py` (`KuaishouTikHub`). Commit `47a6aa95`. Đường dẫn tính từ `tool-reup-video/backend/app/`.

- **Phạm vi:** Download Single (`analyze` + `start`), thêm video vào Project và ROI preview (chung `download_platform_media`). Kuaishou không có liệt kê kênh → không có batch (trang Batch hiện chip "Soon").
- **Chỉ có TikHub:** Kuaishou không có luồng riêng, yt-dlp không có extractor Kuaishou. Không cookie, không proxy.
- Mẫu response: [by_id.md](by_id.md), [by_share_url.md](by_share_url.md), [response.json](response.json) (âm thanh gốc), [response1.json](response1.json) (dùng nhạc khác).

## Endpoint (App)

| Link | Endpoint | Khoá giá |
|---|---|---|
| Copy từ web `www.kuaishou.com/short-video/<eid>?...` | `kuaishou_app.fetch_one_video(photo_id=<eid>)` | `download.analyze.tikhub.kuaishou.photo_id` |
| Rút gọn `v.kuaishou.com/...` hoặc text share | `kuaishou_app.fetch_one_video_by_url(share_text=url)` | `download.analyze.tikhub.kuaishou.share_url` |

- Tách eID: `kuaishou_photo_id`, regex `/short-video/([0-9A-Za-z]+)` trên **path** (link web dạng ngắn không có query `photoId=`).
- `fetch_one_video` nhận cả eID (`3x...`) lẫn id số; `fetch_one_video_by_url` nhận cả link web đầy đủ.
- `page_hosts = ("kuaishou.com",)`; link CDN `kwaicdn.com` tải thẳng.
- Nhận diện nền tảng: `pipeline/platforms/kuaishou.py` (host `kuaishou.com` và subdomain, khớp chính xác/hậu tố), `pipeline/source.py` `detect_platform`, catalog `services/download/platforms.py`.

## Response → info (`data.photos[0]`)

| info | Field | Ghi chú |
|---|---|---|
| `id` | `originalPhotoId` | eID chuỗi. `photo_id` là số 19 chữ số (> 2^53), không dùng |
| `title` | `caption` | Có thể rỗng → `None` |
| `duration` | `duration` | **ms** → giây |
| `uploader` | `user_name` | |
| `webpage_url` | `https://www.kuaishou.com/short-video/<eid>` | |
| `thumbnail` | `soundTrack.avatarUrls[0].url`, không có thì `music.image` | Xem mục Thumbnail |
| `formats` | `streamManifest.adaptationSet[].representation[]` | Xem mục Format |

`photos` rỗng → `None` → `download_private_or_removed`.

## Format

- Mỗi representation → 1 format: `url`, `backupUrls` (`backupUrl`), `width`, `height`, `fps` (`frameRate`), `tbr` (`avgBitrate`), `filesize` (`fileSize`).
- **Bỏ trùng theo URL**: manifest lặp cùng link nhiều lần (khác `id`, `minorInfo`).
- **Không dùng `qualityType`**: có bản 720×960 ghi `576p`. Xếp theo `width × height`, rồi `fileSize`.
- `vcodec`: `comment` có `HEVC` → `hevc`, còn lại lấy `videoCodec` (tên encoder, vd `venus7-cape4-v1`). Cả 4 mẫu đều toàn HEVC, không có H.264.
- Manifest rỗng → 1 format từ `main_mv_urls[0]`, kích thước lấy `ext_params.w/h`, `vcodec = "unknown"`.
- Tải: `representative_format(formats, quality)` như analyze, không khớp thì lấy format lớn nhất.
- Link CDN `http://`, có hạn trong URL (`pkey=`, `tag=1-<timestamp>`).

## Thumbnail

Ảnh bìa (`cover_thumbnail_urls`, `ff_cover_thumbnail_urls`) là định dạng riêng Kuaishou (`.kvif` / `.kpg`, header `RIFF....KPGBKWVC`, `content-type: image/kpg`) → bước thumbnail báo "Định dạng thumbnail không được hỗ trợ". Đã thử:

- Đổi đuôi `.jpg` / `.webp`, bỏ query, đổi cả `clientCacheKey`: `ws2` trả 400, `tx2` trả 424 `MirrorFailed`.
- Gửi `Accept: image/jpeg`: CDN vẫn trả KPG.

Nên lấy ảnh JPG khác trong response (owner chốt 2026-10-16, if/else không fallback thêm):

| Video | Có field | Thumbnail |
|---|---|---|
| Dùng âm thanh gốc (`…的作品原声`) | `soundTrack` | `soundTrack.avatarUrls[0].url` — bìa video, cắt vuông 300×300 |
| Dùng nhạc khác | `music` (không có `soundTrack`) | `music.image` — **bìa bài nhạc**, không phải ảnh video |

`headurls` (avatar tác giả) luôn có nhưng không dùng.

## TikHub tắt

`TIKHUB_ONLY_PLATFORMS = {"kuaishou"}` (`tikhub_platforms/__init__.py`). Khi không có `TIKHUB_API_KEY` hoặc dòng giá của endpoint tắt/thiếu:

- Analyze (`api/download/single.py`): 503 `download_platform_unavailable` "Nền tảng này tạm thời không tải được. Vui lòng thử lại sau." — **trước** khi tạo analysis và claim quote, không gọi yt-dlp, không gợi ý Cookie Profile.
- Start / project (`platform_fetch.py`): `AppError("download_platform_unavailable")`, không chạy `generic()`.

Task 2 (chưa làm): thêm Douyin, TikTok vào `TIKHUB_ONLY_PLATFORMS` để fail giống nhau, bỏ luồng cookie.

## Billing

- Seed trong `0007_seed_tikhub_analyze_pricing`, 0 credit, bật: `download.analyze.tikhub.kuaishou.photo_id`, `download.analyze.tikhub.kuaishou.share_url`.
- ⚠️ DB đã chạy `0007` trước commit này **không** có 2 dòng (Alembic không chạy lại). DB dev đã insert tay bằng `upgrade()` của `0007` (insert-if-missing). Staging/prod cần admin thêm hoặc tách sang `0008`.
- Quote/claim chung `analyze_pricing_key` như Douyin. Quote lấy lúc thiếu dòng mang khoá `download.analyze` → phải lấy quote mới.

## Frontend

Bỏ `kuaishou` khỏi `COMING_SOON_PLATFORM_IDS` (`frontend/src/pages/downloadPlatforms.ts`); chip lấy từ catalog backend. i18n `download.platforms.kuaishou`, icon `PlatformIcon` có sẵn.

## Test

- `test_tikhub_platforms.py` (`KS_RESPONSE`): 2 dạng link chọn đúng endpoint + khoá giá, bỏ format trùng + xếp theo kích thước, `main_mv_urls` khi không có manifest, `photos` rỗng → `None`, chọn stream theo quality (1080p/720p/mặc định), thumbnail `music.image` khi không có `soundTrack`, TikHub tắt → `download_platform_unavailable` không chạy yt-dlp.
- `test_download_analyze_billing.py`: quote Kuaishou đúng khoá; TikHub tắt → 503, không gọi extractor, không tạo analysis.
- `test_download_platforms.py`, `test_billing_pricing.py`: catalog + 2 dòng giá.
- Frontend: `DownloadSupportedPlatforms.test.tsx`.
- Chạy test local: Postgres `5432` từ chối `clipflow_test` → `POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test`.

## Còn tồn tại

1. Chưa đo tải CDN `kwaicdn.com` có cần header hay không (owner đã test analyze qua UI).
2. Video dùng nhạc khác: thumbnail là bìa bài nhạc. Muốn ảnh đúng video phải cắt frame bằng ffmpeg.
3. Toàn HEVC: phụ thuộc `download_transcode_h264` nếu cần H.264.
4. `caption` rỗng → không có tiêu đề.
5. Bài ảnh / atlas Kuaishou chưa gặp, chưa xử lý riêng.
6. Alembic 2 head (`0007`, `202610070000`) → `test_alembic_has_one_head` fail, có từ trước.
