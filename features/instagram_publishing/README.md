# Instagram: Liên kết nick Professional + Tự động đăng bài

> Cập nhật: 2026-11-25 · Repo `tool-reup-video`, branch `feat/instagram-page-publishing` (đã push, chưa có PR) · Tiến độ: [tasks/README.md](tasks/README.md)
> Tài liệu vận hành (nguồn chính, có đủ luồng, API, mã lỗi, smoke): `tool-reup-video/docs/ops/instagram-publishing.md`

Như Facebook: **không phải đăng nhập bằng Instagram.** Người dùng đã đăng nhập 4KStudio liên kết nick Instagram **Professional** (Business / Creator) ở `/publishing`, rồi đăng / hẹn giờ bài lên đó bằng cùng form và lịch với Page Facebook.

## Hiện trạng (2026-11-25)

| Phần | Trạng thái | Commit |
|---|---|---|
| Tách `services/facebook` → `services/publishing/` (registry theo nền tảng) | ✅ | `89cb1034` |
| Liên kết Instagram (connect, callback, danh sách, gỡ nick, huỷ liên kết) + UI | ✅ liên kết thật 2026-11-23 qua ngrok | `1b8c708e` |
| Màn "Trước khi liên kết Instagram" còn 2 bước | ✅ | `75e05b54` |
| Đăng bài: 1 ảnh, carousel 2–10 ảnh, video → Reel; đăng ngay / hẹn giờ / sửa / huỷ / thử lại / chạy tiếp khi restart | ✅ đăng thật 2026-11-25 (ảnh, carousel 3 ảnh, Reel 5 s) | `8ee6f3dc` |

## Nhật ký quyết định

| Ngày | Quyết định | Lý do / ghi chú |
|---|---|---|
| 2026-11-21 | Làm liên kết + đăng Instagram theo mẫu Facebook | Khách không có Page / portfolio vẫn muốn dùng |
| 2026-11-21 | Ban đầu chọn phương án A: Instagram Login (`graph.instagram.com`) | — |
| 2026-11-22 | **Bỏ phương án A** → **Instagram API with Unified Login** trên cùng Meta App `4kstudio-demo`, dùng chung env `FACEBOOK_*` | Dashboard báo "API setup with Instagram login is not available for newer apps" |
| 2026-11-22 | Redirect phải là HTTPS + domain thật → dev test qua tunnel | Meta từ chối `http(s)://localhost` cho nút "Continue with Instagram" |
| 2026-11-24 | Token = **system-user token của business portfolio, không hết hạn** → không cần refresh | Kết quả liên kết thật (`type=SYSTEM_USER`, `expires_at=0`) |
| 2026-11-24 | Luật K1–K3 giống Facebook (1 kết nối = 1 portfolio; lưu mọi nick được chia sẻ; 1 nick chỉ thuộc 1 user) | Theo mẫu Facebook |
| 2026-11-25 | Nick cá nhân: không tự làm luồng chuyển sang Professional, chỉ nhắc | Meta tự mời chuyển sang Creator / Business ngay trong lúc liên kết |
| 2026-11-25 | Loại bài: 1 ảnh, carousel, video luôn là Reel (`share_to_feed=true`); chỉ chữ thì không đăng | Giới hạn API Instagram |
| 2026-11-25 | Giá riêng `instagram.publish` (seed 0, admin đặt); upload dùng chung `facebook.upload` | Dùng lại cơ chế billing có sẵn |

## Còn mở

1. **Deauthorize / data-deletion cho Instagram**: chưa làm. Test thật 2026-11-25: gỡ app ở Business Settings → Connected apps → token portfolio chết ngay (Graph trả 190/458 "The user has not authorized application"), nhưng Meta **không gọi** Deauthorize callback URL (đã khai `/api/integrations/facebook/deauthorize` ở Facebook Login for Business → Settings, ngrok 0 request). Hiện chỉ biết qua lỗi 190 lúc đăng (đánh dấu cả portfolio `needs_reconnect`). Chưa thử: gỡ ở cài đặt cá nhân Facebook/Instagram, và Data Deletion Request.
2. **App Review**: `instagram_basic`, `instagram_content_publish` cần Advanced Access trước khi mở cho người ngoài.
3. **Smoke tay đầy đủ** (checklist ở doc ops) chưa tick.
4. **PR** cho branch chưa mở.
5. Doc ops trỏ proxy ở `experience_dev/.../callback_proxy.py` (không còn). Bản hiện tại: [tools/callback_proxy.py](tools/callback_proxy.py). Cần sửa đường dẫn trong doc ops khi commit tiếp.
6. Doc ops Facebook ghi Deauthorize callback URL ở "App settings → Basic"; dashboard hiện tại để ở **Facebook Login for Business → Settings** (mục Deauthorize + Data Deletion Requests). Cần sửa doc ops.
