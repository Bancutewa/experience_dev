# Thử nghiệm tay, lộ trình, tài liệu cần đọc

[← Phần 3: Đăng bài](03-tu-dong-dang-bai.md) · [Tổng quan](README.md)

## 1. Thử nghiệm tay trước khi code

**Mục tiêu:** chạy thử toàn bộ bằng công cụ của Meta, chưa viết code, để biết chắc cái gì chạy được. Khoảng nửa ngày.

Chuẩn bị: Meta App mới đã cài theo [01](01-cai-dat-meta-app.md), một Page test bạn làm admin.

**Liên kết + token**
1. Mở **Graph API Explorer**, chọn app mới, lấy user token với `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`.
2. Đổi sang token dài hạn (`grant_type=fb_exchange_token`) → dùng `/debug_token` xem hạn.
3. Gọi `/me/accounts?fields=id,name,picture,access_token,tasks` → xem có `tasks` chứa `CREATE_CONTENT` không, page token có hạn không (`/debug_token`).
4. Thử URL hộp thoại với `config_id` (xem [02 §2](02-lien-ket-facebook.md#2-luồng)) trên trình duyệt:
   - Có nhận `code_challenge` (PKCE) không?
   - Cấu hình token "Never" có tạo token không hết hạn không?
5. Gỡ app trong cài đặt Facebook → gọi lại bằng page token → ghi lại mã lỗi.

**Đăng bài** (dùng page token ở trên)
1. Lấy một file MP4 render từ Studio, đăng thử:
   - 1 video thường (`/{page-id}/videos`).
   - 1 Reel (`/{page-id}/video_reels`, 3 bước).
2. Thử hẹn giờ (`scheduled_publish_time`).
3. Thử đưa `file_url` (link presigned S3) thay vì upload file.

**Ghi lại kết quả** vào các file này: version API, thông số Reels thực tế, lỗi gặp phải. Xong thì xoá dấu 🔍 tương ứng.

---

## 2. Lộ trình

| Giai đoạn | Nội dung | Phụ thuộc Meta |
|---|---|---|
| **GĐ0: Meta App + thủ tục** | Tạo app mới ([01](01-cai-dat-meta-app.md)); thử nghiệm tay; nộp xác minh doanh nghiệp; viết privacy policy, điều khoản | Nộp xác minh càng sớm càng tốt |
| **GĐ1: Liên kết Facebook** | Toàn bộ [phần 2](02-lien-ket-facebook.md) | Dev/test bằng tài khoản có vai trò trong app |
| **GĐ2: Đăng ngay** | Worker upload, đăng 1 video ngay lập tức | **Quay video từ bản này để nộp App Review** |
| **GĐ3: Hẹn giờ + trang Đăng bài** | Scheduler, lịch, sửa/huỷ, báo lỗi, credit | |
| **GĐ4: Instagram** (tuỳ chọn) | | Duyệt thêm quyền Instagram |

---

## 3. Tài liệu cần đọc

### Tài liệu Meta (developers.facebook.com), theo thứ tự

1. **App Dashboard cơ bản**: chế độ Development/Live, vai trò trong app, use case, mức truy cập (Standard/Advanced).
2. **Pages API → Create an app** (use case "Manage everything on your Page").
3. **Facebook Login for Business**: configuration, `config_id`, token người dùng.
4. **Access Tokens**: token ngắn hạn, dài hạn, token Page.
5. **Data Deletion Callback** + **Deauthorize Callback**.
6. **App Review** + **Business Verification** + **Tech Provider**.
7. **Pages API**: đăng bài, **Video API**, **Reels Publishing API**, upload từng phần.
8. **Graph API**: version, mã lỗi, rate limit.
9. **Meta Platform Terms** + **Developer Policies**: đặc biệt phần quyền nội dung.
10. (Nếu làm IG) **Instagram Platform → Content Publishing**.

### Trong repo

| File | Đọc để |
|---|---|
| `docs/ops/google-oauth.md` | Mẫu viết docs setup OAuth |
| `backend/app/api/auth.py` | Mẫu luồng start/callback với state + cookie |
| `backend/app/services/oauth.py`, `backend/app/models/oauth.py` | State, PKCE, bảng `oauth_sessions` |
| `frontend/src/features/futurePreview/futureCapabilities.ts` | Trang `/publishing` "sắp ra mắt" hiện tại |
| `docs/architecture/compute-plane.md` | Khi thiết kế worker đăng bài |
