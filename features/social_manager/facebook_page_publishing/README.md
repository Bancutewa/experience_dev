claude --resume 4289a596-326a-4d6f-9f0a-903194448c1a
# Facebook: Liên kết Page + Tự động đăng bài

> Cập nhật: 2026-11-19 · Branch: `feat/facebook-page-publishing` · Tiến độ: [tasks/README.md](tasks/README.md)

**Không làm đăng nhập bằng Facebook.** Người dùng vẫn đăng nhập 4KStudio như hiện tại (email/mật khẩu hoặc Google). Trong trang Đăng bài (calendar), họ **liên kết Facebook** để gắn các Facebook Page vào tài khoản, rồi 4KStudio đăng video (của project Studio hoặc từ máy) hay bài viết chữ / ảnh lên Page đó, ngay hoặc hẹn giờ.

| Phần | Làm gì | Phải chờ Meta duyệt? |
|---|---|---|
| **1. Cài đặt Meta App** | Tạo app Meta có use case quản lý Page | Không (dev/test bằng tài khoản có vai trò trong app) |
| **2. Liên kết Facebook** | Người dùng đã đăng nhập bấm "Liên kết Facebook" → chọn Page → lưu token Page | Có, khi mở cho người dùng thật |
| **3. Tự động đăng bài** | Đăng video / bài viết chữ, ảnh lên Page đã liên kết, ngay hoặc hẹn giờ | Có, khi mở cho người dùng thật |

## Đọc theo thứ tự

1. [01-cai-dat-meta-app.md](01-cai-dat-meta-app.md): hướng dẫn sửa/tạo Meta App
2. [02-lien-ket-facebook.md](02-lien-ket-facebook.md): luồng liên kết, token, huỷ liên kết, xoá dữ liệu
3. [03-tu-dong-dang-bai.md](03-tu-dong-dang-bai.md): đăng video, hẹn giờ, lỗi, bản quyền
4. [04-thu-nghiem-va-lo-trinh.md](04-thu-nghiem-va-lo-trinh.md): thử nghiệm tay, lộ trình, tài liệu
5. [luong-dang-bai-facebook.html](luong-dang-bai-facebook.html) ([bản xem trên claude.ai](https://claude.ai/artifact/Fhf6CzQ5Lhh1HeuEzpixhm)): luồng đăng bài theo code T10 (token, upload, polling, credit, mã lỗi)

## 4 điều quan trọng nhất

1. **Chỉ đăng được lên Facebook Page** (và Instagram Business/Creator). Không đăng được lên trang cá nhân (Meta khoá từ 2018), không đăng vào Group (khoá từ 2024). Người dùng không có Page thì không dùng được.
2. **Meta App hiện tại không dùng được cho chức năng này.** Use case "Authenticate and request data from users with Facebook Login" **không tương thích** với use case "Manage everything on your Page", và use case đã thêm thì không gỡ được. → **Phải tạo Meta App mới.** Xem [01](01-cai-dat-meta-app.md).
3. **Phải qua thủ tục Meta** (xác minh doanh nghiệp + duyệt app) mới mở cho người dùng thật. Mất vài tuần → nộp sớm, làm song song với code.
4. **Liên kết ≠ đăng nhập.** Liên kết không tạo tài khoản, không cần email Facebook, không dính chuyện email trùng hay tặng credit. Token Page gắn với `user_id` của 4KStudio.

> ⚠️ Thông tin về Meta viết theo hiểu biết hiện có. Chỗ có 🔍 là cần kiểm tra lại khi thử nghiệm tay.

## Danh sách việc cần chốt

⭐ = chốt trước.

**Liên kết** ([chi tiết](02-lien-ket-facebook.md#6-cần-chốt))

✅ Đã chốt hết (2026-11-11):

- ⭐ **K1.** ~~Mỗi người chỉ liên kết 1 tài khoản Facebook~~ → **đổi 2026-11-16 (T19):** liên kết được **nhiều** tài khoản Facebook; liên kết lại cùng tài khoản thì cập nhật, tài khoản khác thì thêm.
- **K2.** **Lấy tất cả** Page đã cấp quyền và có quyền đăng bài (`CREATE_CONTENT`), tự lưu, không bắt chọn lại.
- **K3.** **1 Page chỉ thuộc 1 tài khoản 4KStudio.** Page đã thuộc người khác → **báo lỗi**, không ghi đè.

**Đăng bài** ([chi tiết](03-tu-dong-dang-bai.md#4-các-vấn-đề-cần-giải-quyết))

- ⭐ **P1.** Chỉ Facebook Page, hay cả Instagram?
- ⭐ **P2.** Đăng Reels, video thường, hay cả hai?
- **P3.** Hẹn giờ: dùng của Meta hay tự làm?
- **P4.** Có thu credit mỗi lần đăng không?
- **P5.** Một video đăng nhiều Page cùng lúc được không?
- **P6.** Báo lỗi cho người dùng qua đâu (trong app, email)?

**Pháp lý (owner quyết)**

- ⭐ **O1.** Công ty nào đứng tên xác minh doanh nghiệp với Meta? Đã có giấy phép, domain, chính sách bảo mật, điều khoản chưa?
- **O2.** Ai giữ quyền admin Meta App và App Secret?
- ⭐ **O3.** Giải trình với Meta thế nào khi sản phẩm là "reup video"? (xem [rủi ro bản quyền](03-tu-dong-dang-bai.md#vấn-đề-6-rủi-ro-bản-quyền))

## Nhật ký quyết định

| Ngày | Quyết định | Lý do |
|---|---|---|
| 2026-11-10 | Tạo Meta App với use case "Authenticate and request data from users with Facebook Login". | Phục vụ đăng nhập Facebook (đã huỷ, xem dòng dưới) |
| 2026-11-10 | L1–L5 cho đăng nhập Facebook (từ chối khi không có email, không gộp tài khoản, cột `users.facebook_id`, tặng credit). | **Đã huỷ** cùng chức năng đăng nhập |
| 2026-11-11 | **Đổi plan: không làm đăng nhập Facebook.** Chức năng thực tế là **liên kết Facebook để đăng bài tự động**. Bỏ 3 commit đăng nhập (BE, FE, tách package `oauth`); DB đã downgrade migration `202611100000`. Branch mới `feat/facebook-page-publishing` từ `develop`. | Sản phẩm chỉ cần đăng bài, không cần thêm cách đăng nhập |
| 2026-11-11 | Tạo **Meta App mới** với use case "Manage everything on your Page". App cũ bỏ (hoặc xoá). | Use case Login không tương thích với use case Page và không gỡ được |
| 2026-11-11 | Đã tạo Meta App mới (**4kstudio-demo**) và cập nhật `backend/.env` (App ID, Secret, Redirect URI, `FACEBOOK_CONFIG_ID`). App token hợp lệ. | |
| 2026-11-11 | **K1:** 1 tài khoản Facebook / người dùng; liên kết tài khoản khác thì thay thế cái cũ. | Đơn giản, đủ dùng |
| 2026-11-11 | **K2:** Lấy tất cả Page đã cấp quyền và có `CREATE_CONTENT`, tự lưu. | Người dùng đã chọn Page trong hộp thoại Facebook rồi |
| 2026-11-11 | **K3:** 1 Page chỉ thuộc 1 tài khoản 4KStudio; trùng thì báo lỗi "Fanpage này đã được liên kết với một tài khoản khác trong hệ thống". | Tránh 2 người hẹn giờ đăng chồng chéo lên 1 Page; báo lỗi an toàn hơn ghi đè |
| 2026-11-16 | Bỏ Reels, mọi video đi `/{page}/videos` (T15). | Facebook tự hiện video mới ở tab Reels |
| 2026-11-16 | **K1 đổi:** nhiều tài khoản Facebook / người dùng (T19). Bỏ cookie trình duyệt ở luồng liên kết, chỉ kiểm `state` + PKCE. | |
| 2026-11-18 | Đăng file từ máy không tạo project (T23); bài viết chữ / ảnh (T24). | |
| 2026-11-18 | Trang Đăng bài thành calendar (FullCalendar v7, tháng) + lưới giờ tự làm (tuần / ngày), modal tạo bài, liên kết thành modal; backend tự nhận loại bài từ nội dung (T25). | |
| 2026-11-19 | Chu kỳ quét bài hẹn giờ đọc từ env `PUBLISH_SCHEDULER_INTERVAL_SECONDS` (mặc định 30). | |
