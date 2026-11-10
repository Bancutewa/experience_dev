claude --resume 4289a596-326a-4d6f-9f0a-903194448c1a
# Facebook: Đăng nhập + Tự động đăng bài

> Cập nhật: 2026-11-10 · Branch: `feat/login-with-facebook`

Tính năng gồm **2 phần độc lập**, làm lần lượt:

| Phần | Làm gì | Độ khó | Phải chờ Meta duyệt? |
|---|---|---|---|
| **1. Đăng nhập Facebook** | Người dùng bấm "Tiếp tục với Facebook" để đăng nhập 4KStudio | Dễ — code Google đã có, chỉ cần thêm Facebook | Không |
| **2. Tự động đăng bài** | Người dùng kết nối Facebook Page, 4KStudio đăng video đã render lên Page (ngay hoặc hẹn giờ) | Khó — phải xây mới hoàn toàn | **Có** (vài tuần) |

## Đọc theo thứ tự

1. [01-dang-nhap-facebook.md](01-dang-nhap-facebook.md) — phần 1
2. [02-tu-dong-dang-bai.md](02-tu-dong-dang-bai.md) — phần 2
3. [03-thu-nghiem-va-lo-trinh.md](03-thu-nghiem-va-lo-trinh.md) — thử nghiệm tay, lộ trình, tài liệu cần đọc

## 3 điều quan trọng nhất

1. **Không thể đăng lên trang cá nhân (profile) của người dùng.** Meta đã khoá quyền này từ 2018. Đăng vào Group cũng không được (khoá từ 2024). **Chỉ đăng được lên Facebook Page** (và Instagram Business/Creator). Người dùng không có Page thì không dùng được phần 2.
2. **Phần 2 phải qua thủ tục của Meta** (xác minh doanh nghiệp + duyệt app) mất vài tuần → nên nộp sớm, làm song song với code.
3. **Đăng nhập và đăng bài là 2 luồng riêng.** Đăng nhập chỉ xin tên + email. Khi muốn đăng bài, người dùng bấm "Kết nối Page" riêng. Người đăng nhập bằng Google/email cũng kết nối Page được.

> ⚠️ Thông tin về Meta viết theo hiểu biết hiện có. Chỗ có 🔍 là cần kiểm tra lại trên docs Meta mới nhất.

## Danh sách việc cần chốt

Chi tiết từng câu nằm trong file tương ứng. ⭐ = chốt trước.

**Phần 1 — Đăng nhập** ([chi tiết](01-dang-nhap-facebook.md#4-các-vấn-đề-cần-giải-quyết))

✅ Đã chốt hết (2026-11-10):

- ⭐ **L1.** Facebook không trả email → **từ chối**, báo "Tài khoản Facebook cần có email".
- ⭐ **L2.** Email trùng tài khoản đã có → **báo lỗi**, bảo đăng nhập bằng cách cũ (giống Google). Không tự gộp.
- **L3.** Email Facebook → **tin là đã xác minh**.
- **L4.** Lưu Facebook ID → **thêm cột `facebook_id` vào `users`** (làm đơn giản, chưa hỗ trợ liên kết nhiều cách đăng nhập).
- **L5.** Người dùng Facebook mới → **có tặng credit + tính referral** như Google.

**Phần 2 — Đăng bài** ([chi tiết](02-tu-dong-dang-bai.md#5-các-vấn-đề-cần-giải-quyết))

- ⭐ **P1.** Chỉ Facebook Page, hay cả Instagram?
- **P2.** Đăng Reels, video thường, hay cả hai?
- **P3.** Hẹn giờ: dùng của Meta hay tự làm?
- **P4.** Có thu credit mỗi lần đăng không?
- **P5.** Một người kết nối tối đa bao nhiêu Page? Một video đăng nhiều Page cùng lúc?
- **P6.** Báo lỗi cho người dùng qua đâu (trong app, email)?

**Pháp lý — owner quyết**

- ⭐ **O1.** Công ty nào đứng tên xác minh doanh nghiệp với Meta? Đã có giấy phép, domain, chính sách bảo mật, điều khoản chưa?
- **O2.** Ai giữ quyền admin Meta App và App Secret?
- **O3.** Giải trình với Meta thế nào khi sản phẩm là "reup video"? (xem [rủi ro bản quyền](02-tu-dong-dang-bai.md#vấn-đề-6-rủi-ro-bản-quyền))

## Nhật ký quyết định

| Ngày | Quyết định | Lý do |
|---|---|---|
| 2026-11-10 | Meta App cho đăng nhập: chỉ tick use case **"Authenticate and request data from users with Facebook Login"**. Use case Page để sau (thêm vào app này hoặc làm app riêng). Không chọn "Other" (Meta sắp bỏ). | Đăng nhập không cần xác minh doanh nghiệp/duyệt app → không bị phần 2 chặn |
| 2026-11-10 | **L1:** Facebook không trả email → từ chối đăng nhập, báo "Tài khoản Facebook cần có email". | Làm nhanh nhất; nếu nhiều người gặp sẽ nâng lên "nhập email + xác minh" |
| 2026-11-10 | **L2:** Email trùng tài khoản đã có (mật khẩu hoặc Google) → báo lỗi, hướng dẫn đăng nhập bằng cách cũ. Không tự gộp. | An toàn, đơn giản, giống Google hiện tại |
| 2026-11-10 | **L3:** Tin email Facebook là đã xác minh (set `email_verified_at` khi tạo user). | Facebook thực tế chỉ trả email đã xác nhận; không tự gộp (L2) nên rủi ro thấp |
| 2026-11-10 | **L4:** Thêm cột `facebook_id` vào `users` (giống `google_sub`). Không làm bảng `user_identities`. | Làm đơn giản; chấp nhận chưa có "liên kết nhiều cách đăng nhập" |
| 2026-11-10 | **L5:** Người dùng Facebook mới được tặng credit + tính referral giống Google. | Đồng nhất trải nghiệm giữa các cách đăng ký |
| | | |
