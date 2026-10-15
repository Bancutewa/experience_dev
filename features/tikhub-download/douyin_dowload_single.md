# Douyin download single qua TikHub — plan

Phạm vi: **chỉ Download Single Douyin** (`analyze` + `start`). Dùng SDK `tikhub` (đã khai báo `tikhub>=2.2,<3` trong `backend/requirements.txt`).

Ngoài phạm vi: batch / channel list, nền tảng khác, dọn bỏ cookies.

Hiện trạng luồng tải: xem [luong-tai-hien-tai.md](luong-tai-hien-tai.md).

---

## Ý tưởng

`analyze` và `start` của Douyin cùng đi qua **một hàm**: `fetch_douyin_aweme` (`backend/app/services/download/douyin_detail.py:103`).

```
analyze → extract_info_metadata → fetch_douyin_aweme → info_from_aweme      (metadata + formats)
start   → download_douyin_single → resolve_douyin_play → fetch_douyin_aweme → play_url → tải CDN
```

Khi có `TIKHUB_API_KEY`, hàm này lấy aweme qua TikHub và bỏ qua identity, cookie và proxy. Các phần sau giữ nguyên:
- Mapper `info_from_aweme` / `play_url_from_aweme`
- Bước tải CDN bằng yt-dlp
- Billing, API, FE

## Các bước

### 1. Config: `core/config.py`, `backend/.env.example`
- Thêm `self.tikhub_api_key = os.getenv("TIKHUB_API_KEY", "").strip()`.
- Có key thì đi TikHub. Không có key thì chạy đường cũ, nên thử được mà không ảnh hưởng ai.

### 2. Hàm gọi TikHub: `services/download/douyin_detail.py`
Hàm mới `_fetch_with_tikhub(url, cache_key)`:

```python
from tikhub import TikHub, TikHubError

with TikHub(api_key=settings.tikhub_api_key) as client:
    resp = client.douyin_app_v3.fetch_one_video_by_share_url(share_url=url)
aweme = (resp.get("data") or {}).get("aweme_detail")
```

Xử lý kết quả:
- **Có `aweme`**: ghi `detail_cache` (TTL `douyin_detail_cache_ttl()`) rồi return.
- **`data` rỗng** (video bị lọc, reason 5/8/10): return `None`. Code hiện tại tự báo video không có hoặc bị chặn.
- **`TikHubError`**: raise `DouyinBlockedError`.
  - Lý do: chặn đường quay về yt-dlp. yt-dlp sẽ chạy kèm cookie và làm sai kết quả thử.

### 3. Gắn vào luồng
- **`fetch_douyin_aweme`**: ở đầu hàm, nếu có key thì:
  1. Đọc cache với key `detail_cache_key(url, None, "tikhub")`.
  2. Miss thì gọi `_fetch_with_tikhub`.
  3. Return luôn, không đọc strategy list.
- **`download_douyin_single`** (dòng ~398):
  - `cache_keys` đang tính từ `_managed_strategies`. Thêm key `"tikhub"` vào đó.
  - Mục đích: link CDN hết hạn thì invalidate cache và gọi lại TikHub đúng 1 lần.

Ước lượng khoảng 30–40 dòng ở 3 file. Không đổi schema, không migration, không đụng UI.

## Kiểm tra

1. **Gọi thật 1 request** bằng script nhỏ với một link Douyin.
   - Xác nhận response có `data.aweme_detail.video.bit_rate`. Cả plan dựa vào giả định này, docs TikHub chưa ghi.
   - **Nếu dữ liệu trả về khác dạng: dừng lại, báo trước khi viết mapper mới.**
2. **Chạy qua UI**: Download Single, dán link Douyin.
   - `analyze` phải hiện danh sách chất lượng.
   - `start` phải ra file.
3. **Unit test** mock SDK cho 3 trường hợp: có `aweme` / `data` rỗng / `TikHubError`.
   - Chạy lại các test Douyin hiện có (`test_douyin_*`, `test_download_analyze.py`).

## Lưu ý

- **Chi phí**: mỗi video tốn khoảng 1–2 request (`analyze` + `start` nếu cache hết hạn). Cache chỉ có tác dụng khi `douyin_detail_cache_ttl` > 0.
- **Cookie lúc tải CDN**: `_attempt` trong `download_douyin_single` vẫn gọi `_apply_cookies`. Bước tải CDN có thể vẫn gắn cookie hệ thống Douyin. Bản thử giữ nguyên.
- **Domain**:
  - Base URL mặc định của SDK là `https://api.tikhub.io`.
  - Server đặt tại Trung Quốc đại lục phải dùng `https://api.tikhub.dev` (tham số `base_url`).
- **Endpoint V3**: `fetch_one_video_v3` lấy được video bị chặn theo khu vực. Plan này **không dùng**, chờ owner quyết.

## Cần chuẩn bị
- `TIKHUB_API_KEY=...` trong `backend/.env`.
