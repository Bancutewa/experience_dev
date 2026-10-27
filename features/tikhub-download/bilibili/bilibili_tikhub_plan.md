# Bilibili qua TikHub — chốt API và cách làm (2026-10-27)

Chi tiết + response: [tikhub_bilibili_research.md](tikhub_bilibili_research.md), [responses/](responses/).

## API chốt

| Việc | Endpoint | Lấy gì | Giá |
|---|---|---|---|
| Single — info | `web/fetch_one_video(bv_id)` | `data.data`: `title`, `pic`, `duration` (giây), `owner.name`, `cid` | 0.001 |
| Single — link | `web/fetch_video_playurl(bv_id, cid)` | `data.data.dash.video[]`, `dash.audio[]` (`baseUrl`, `backupUrl[]`, `width`, `height`, `codecs`, `bandwidth`) | 0.001 |
| Batch | `web/fetch_user_post_videos_v2(uid, pn, ps=100)` | `data.data.archives[]`: `bvid`, `title`, `pic`, `duration`, `pubdate`; `page.total` | 0.001/trang |

Single = 2 lần gọi/video. Không có endpoint nào trả cả info lẫn link.

## Giới hạn phải chấp nhận

- **Tối đa 480p** (`dash.video` chỉ có id 32/16). 720p+ cần cookie VIP (`fetch_vip_video_playurl`) → không dùng.
- **DASH**: video và audio tách riêng → phải ghép.
- **CDN cần `Referer: https://www.bilibili.com/`** (không có → 403). Link hết hạn ~2 giờ.

## Cách làm

1. **`tikhub_platforms/bilibili.py`** — `BilibiliTikHub`, đăng ký như các nền tảng khác.
   - Tách `BV...` từ path link. `cid`: `pages[p-1].cid` theo `?p=`, mặc định `cid`.
   - `info()`: gọi 2 endpoint, cache chung 1 key → dựng info dict kiểu yt-dlp:
     - mỗi `dash.video[i]` → format video-only (`vcodec`, `acodec="none"`, `width`, `height`, `tbr`)
     - mỗi `dash.audio[j]` → format audio-only (`vcodec="none"`)
     - mọi format kèm `http_headers = {"Referer": "https://www.bilibili.com/"}`
   - `download()`: đưa info đó vào `pipeline.downloader.download(..., resolved_info=info)` — yt-dlp tự chọn `video+audio` và ghép bằng ffmpeg, như `proxy_platforms/bilibili.py` đang làm. Không tự viết phần ghép.
   - Batch: tách `mid` từ `space.bilibili.com/<mid>`; cursor = `pn`. **Dừng khi `archives` rỗng hoặc `pn × ps ≥ total`** — không dừng khi trả ít hơn `ps` (hỏi 100 có lúc chỉ trả 99).
2. **`download_sources.py`** — `DOWNLOAD_METHODS[BILIBILI]`: `SINGLE: (PROXY, TIKHUB)`, `BATCH: (DIRECT, TIKHUB)`. Giữ luồng cũ làm mặc định → TikHub tự thành fallback (handlers đã có).
3. **`handlers/bilibili.py`** — thêm nhánh `case DownloadFlow.TIKHUB` cho `analyze` / `download` / `parse_channel_url` / `list_channel`.
4. Test: parse response mẫu trong `responses/` → info dict; phân trang dừng đúng.

## Đã chốt (owner 2026-10-27)

- Proxy hiện tại được 1080p → **TikHub chỉ là fallback**, proxy giữ mặc định (bước 2).
- Chọn stream: lấy **chất lượng cao nhất** có trong `dash.video` (thực tế 480p) + audio `bandwidth` cao nhất.
- Video nhiều P: theo `?p=` trong link, không có thì P1.
- Link `b23.tv/<mã>` (link rút gọn khi bấm Chia sẻ trong app Bilibili, không chứa BV): gửi 1 request thường (không qua TikHub, miễn phí) theo redirect để ra `bilibili.com/video/BV...`, rồi tách BV như bình thường. App đang nhận `b23.tv` (`services/download/platforms.py:107`), yt-dlp tự theo redirect nên luồng proxy không cần.
