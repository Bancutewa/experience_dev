# Bilibili qua TikHub — nghiên cứu API (2026-10-27)

Gọi thử mỗi endpoint liên quan tới tải **1 lần**, không retry. Video mẫu `BV1S5uKzzE4r` (ví dụ trong docs TikHub, 36 phút, gốc 3840×1920), kênh `245069296` (chủ video).
Response đầy đủ: [responses/](responses/). Giá: [responses/00_endpoint_prices.json](responses/00_endpoint_prices.json). Tóm tắt id dùng khi gọi: [responses/00_summary.json](responses/00_summary.json).

Tổng tiền đã tiêu: **≈ 0.014 USD** (12 × 0.001 + 1 × 0.002).

## Endpoint đã gọi

| # | Endpoint | Tham số | Giá | Dùng cho | Ghi chú |
|---|---|---|---|---|---|
| 01 | `web/bv_to_aid` | `bv_id` | 0.001 | — | Chỉ trả số aid. Không cần (aid có trong 02) |
| 02 | `web/fetch_one_video` | `bv_id` | 0.001 | **Single: metadata** | `data.data`: `title`, `pic`, `duration` (giây), `owner`, `cid`, `pages[]`, `dimension`. Không có link play |
| 03 | `web/fetch_video_parts` | `bv_id` | 0.001 | — | Chỉ `pages[]` (cid, part, duration). 02 đã có |
| 04 | `web/fetch_one_video_v2` | `a_id`, `c_id` | **0.002** | — | Thông tin player (subtitle, login…), không có title/link. Bỏ |
| 05 | `web/fetch_one_video_v3` | `url` | 0.001 | Single: metadata (thay 02) | Giống 02 nhưng nhận **link**, dữ liệu ở `data` (không lồng `data.data`) |
| 06 | `web/fetch_video_detail` | `aid` | 0.001 | — | `View` + Tags/Related… nặng (545 KB). Bỏ |
| 07 | `web/fetch_video_play_info` | `url` | 0.001 | **Single: link play** | DASH như 08, nhận link thay vì bv+cid |
| 08 | `web/fetch_video_playurl` | `bv_id`, `cid` | 0.001 | **Single: link play** | `data.data.dash.video[]` / `dash.audio[]` |
| 09 | `app/fetch_one_video` | `bv_id` | 0.001 | — | API App, 609 KB, không có link play. Bỏ |
| 10 | `web/fetch_get_user_id` | `share_link` | 0.001 | — | Trả `user_id`. Link `space.bilibili.com/<mid>` tự tách được, không cần |
| 11 | `web/fetch_user_post_videos` | `uid`, `pn`, `ps≤50` | 0.001 | Batch | `list.vlist[]`, `page.count`. Tối đa 5000 video, `length` dạng chuỗi `"44:36"` |
| 12 | `web/fetch_user_post_videos_v2` | `uid`, `pn`, `ps≤100` | 0.001 | **Batch** | `archives[]`: `bvid`, `title`, `pic`, `duration` (giây), `pubdate`; `page.total`. Không giới hạn trang |
| 13 | `app/fetch_user_videos` | `user_id`, `page`, `ps` | 0.001 | — | `item[]` + `count`, không có cờ trang sau. Bỏ |
| 14 | *(không phải TikHub)* | Range 1 KB lên CDN | 0 | Kiểm tra tải | Xem mục CDN |

Mọi endpoint: rate limit 10/giây. `allow_free_credit = False` với 04, 06, 09, 12, 13.

## Phát hiện quan trọng

### 1. Link play chỉ tối đa 480p

`accept_quality` liệt kê `[120 4K, 112 1080P+, 80 1080P, 64 720P, 32 480P, 16 360P]`, nhưng `dash.video[]` **chỉ có id 32 (854×426) và 16 (640×320)**, mỗi mức 3 codec (`avc1`, `hev1`, `av01`). Cả 07 và 08 đều vậy. Đây là mức của khách chưa đăng nhập; Bilibili khoá 720p trở lên sau login.

→ Video gốc 4K chỉ tải được 480p qua TikHub. **Chưa so** với luồng proxy hiện tại lấy được mức nào.

### 2. DASH: video và audio tách riêng

Không có file mp4 gộp sẵn (khác Douyin/TikTok/Kuaishou). Phải tải `dash.video[i]` + `dash.audio[j]` rồi ghép bằng ffmpeg. Audio: id 30216 / 30232 / 30280 (~75–83 kbps).

Mỗi stream có `baseUrl` + `backupUrl[]` (mirror khác host).

### 3. CDN cần Referer, hết hạn sau ~2 giờ

[responses/14_cdn_range_probe.json](responses/14_cdn_range_probe.json):

| Host | Không Referer | `Referer: https://www.bilibili.com/` |
|---|---|---|
| `cn-hbwh-cm-01-02.bilivideo.com` (07) | 403 | **206** |
| `upos-sz-mirrorcosov.bilivideo.com` (08) | 403 | **206** |

`deadline` trong URL − `time_stamp` của response = 7199 giây ≈ **2 giờ**.

## Đề xuất luồng

**Single** (2 lần gọi = 0.002 USD/video):

1. Tách `BV...` từ link → `web/fetch_one_video(bv_id)` → title, thumbnail, duration, `cid` (`pages[0].cid` hoặc `cid`).
2. `web/fetch_video_playurl(bv_id, cid)` → formats từ `dash.video[]` (+ audio tốt nhất).

Có thể thay bằng 05 + 07 (đều nhận `url`) nếu muốn khỏi tách BV, nhưng vẫn là 2 lần gọi. Link rút gọn `b23.tv` **chưa thử** endpoint nào nhận được.

Download: tải video + audio với Referer, ghép ffmpeg — có thể dùng lại phần ghép của `proxy_platforms/bilibili.py` (chưa đọc kỹ).

**Batch** (1 lần gọi/trang = 0.001 USD):

- `web/fetch_user_post_videos_v2(uid, pn, ps)` — cursor = số trang `pn`, hết khi `archives` rỗng hoặc `pn*ps >= page.total`. `uid` tách từ `space.bilibili.com/<mid>`.

### So sánh batch: app vs web v2 (gọi thêm 2 lần, `ps=100`)

[responses/15_app_fetch_user_videos_ps100.json](responses/15_app_fetch_user_videos_ps100.json), [responses/16_web_fetch_user_post_videos_v2_ps100.json](responses/16_web_fetch_user_post_videos_v2_ps100.json), [responses/17_batch_compare.json](responses/17_batch_compare.json).

| | app `fetch_user_videos` | web `fetch_user_post_videos_v2` |
|---|---|---|
| Hỏi `ps=100`, trả về | **20** (bị chặn ở 20) | **99** (thiếu 1 so với 100) |
| Tổng báo | `count` 204 | `page.total` 207 |
| 20 video đầu | trùng thứ tự với v2 | |
| Kênh 204 video tốn | 11 lần gọi | 3 lần gọi |

→ Chốt **web v2** cho batch. Chênh 207/204 và trang 99/100 chưa rõ lý do (có thể có video ẩn/bị lọc khỏi danh sách).

## Câu hỏi mở

- Luồng proxy hiện tại tải được tối đa bao nhiêu p? Nếu proxy được 1080p thì TikHub (480p) chỉ nên là fallback, không thay hẳn.
- Video nhiều P (`videos > 1`): chỉ lấy P1 hay theo `?p=` trong link?
- `b23.tv`: tự resolve redirect hay để 05/07 xử lý?
