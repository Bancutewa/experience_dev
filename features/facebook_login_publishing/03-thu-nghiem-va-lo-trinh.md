# Thử nghiệm tay, lộ trình, tài liệu cần đọc

[← Phần 2](02-tu-dong-dang-bai.md) · [Tổng quan](README.md)

## 1. Thử nghiệm tay trước khi code

**Mục tiêu:** tự tay chạy thử toàn bộ bằng công cụ của Meta, chưa viết code, để biết chắc cái gì chạy được. Mất khoảng nửa ngày.

**Phần đăng nhập**
1. Dùng Meta App đã tạo (chế độ Development).
2. Thử URL đăng nhập có nhận tham số PKCE (`code_challenge`) không. 🔍
3. Gọi `/me?fields=id,name,email` với:
   - Tài khoản Facebook có email.
   - Tài khoản đăng ký bằng số điện thoại → xem có trả email không.

**Phần đăng bài** (dùng một Meta App test riêng có use case Page, và một Page test)
1. Mở **Graph API Explorer**, lấy token với quyền `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`.
2. Đổi sang token dài hạn → lấy token Page → dùng `/debug_token` xem hạn.
3. Lấy một file MP4 render từ Studio, đăng thử:
   - 1 video thường (`/{page-id}/videos`).
   - 1 Reel (`/{page-id}/video_reels`, 3 bước).
4. Thử hẹn giờ (`scheduled_publish_time`).

**Ghi lại kết quả** vào các file này: version API, thông số Reels thực tế, lỗi gặp phải. Khi đó xoá dấu 🔍 tương ứng.

---

## 2. Lộ trình

| Giai đoạn | Nội dung | Phụ thuộc Meta |
|---|---|---|
| **GĐ1 — Đăng nhập Facebook** | Toàn bộ [phần 1](01-dang-nhap-facebook.md) | Không phải chờ |
| **GĐ2 — Thử nghiệm + thủ tục** (song song GĐ1) | Thử nghiệm tay ở trên; nộp xác minh doanh nghiệp; viết privacy policy, điều khoản | Nộp càng sớm càng tốt |
| **GĐ3 — Kết nối Page + đăng ngay** | Kết nối Page, worker upload, đăng 1 video ngay lập tức | Dev/test nội bộ được; **cho mọi người dùng thì cần duyệt app** (quay video từ bản này để nộp) |
| **GĐ4 — Hẹn giờ + trang Đăng bài** | Scheduler, lịch, sửa/huỷ, báo lỗi, credit | |
| **GĐ5 — Instagram** (tuỳ chọn) | | Duyệt thêm quyền Instagram |

---

## 3. Tài liệu cần đọc

### Tài liệu Meta (developers.facebook.com), theo thứ tự

1. **App Dashboard cơ bản**: chế độ Development/Live, vai trò trong app, use case, mức truy cập (Standard/Advanced).
2. **Facebook Login → Manual Login Flow**: luồng đăng nhập phía server (đúng kiểu app đang dùng).
3. **Access Tokens**: token ngắn hạn, dài hạn, token Page.
4. **Data Deletion Callback**: yêu cầu xoá dữ liệu.
5. **App Review** + **Business Verification**: chuẩn bị gì, quay video thế nào.
6. **Pages API**: danh sách Page, đăng bài, **Video API**, **Reels Publishing API**, upload từng phần.
7. **Graph API**: version, mã lỗi, rate limit.
8. **Meta Platform Terms** + **Developer Policies**: đặc biệt phần quyền nội dung.
9. (Nếu làm IG) **Instagram Platform → Content Publishing**.

### Trong repo

| File | Đọc để |
|---|---|
| `docs/ops/google-oauth.md` | Xem mẫu setup OAuth |
| `backend/app/services/oauth.py` | Hiểu provider + cách tạo user |
| `backend/app/api/auth.py` | Hiểu luồng start/callback/complete |
| `backend/app/models/oauth.py`, `backend/app/models/user.py` | Hiểu bảng dữ liệu liên quan |
| `docs/architecture/compute-plane.md` | Khi thiết kế worker đăng bài |
