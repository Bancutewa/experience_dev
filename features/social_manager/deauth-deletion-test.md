# Kịch bản test: gỡ app / xoá dữ liệu (Facebook, Threads, Instagram)

Mỗi kịch bản: **làm gì → Meta gọi gì → 4KStudio phải ra sao**. Đánh dấu ✅ / ❌ vào cột Kết quả, ghi log thật vào phần Ghi chú.

## Chuẩn bị (làm 1 lần)

1. Backend chạy code mới (có log callback). Mở log backend, lọc chữ `callback`.
2. Tunnel: `python instagram_publishing/tools/callback_proxy.py` + `ngrok http --url=<domain> 127.0.0.1:8766`.
3. Meta App dashboard khai đúng URL (domain ngrok):
   - Facebook Login for Business → Settings: **Deauthorize callback URL** = `https://<domain>/api/integrations/facebook/deauthorize`, **Data Deletion Request URL** = `https://<domain>/api/integrations/facebook/data-deletion`.
   - Threads use case → Settings: **Uninstall Callback URL** = `.../threads/deauthorize`, **Delete Callback URL** = `.../threads/data-deletion`.
4. Kiểm đường đi trước (không đụng dữ liệu thật, `fake-123` không khớp ai):
   ```
   python instagram_publishing/tools/send_signed_callback.py https://<domain> facebook deauthorize fake-123
   python instagram_publishing/tools/send_signed_callback.py https://<domain> threads deauthorize fake-123 --bad-secret
   ```
   → lần 1: `200 {}` + log `facebook deauthorize user_id=fake-123: revoked 0 connection(s) []`.
   → lần 2: `400` + log `threads deauthorize callback refused: bad_signature`.
5. **Dữ liệu mồi** cho mỗi nền tảng sắp test (Page Facebook, hồ sơ Threads):
   - 1 bài **đã đăng** (để xem lịch sử còn giữ không).
   - 1 bài **hẹn giờ** xa (ngày mai) — để xem bị huỷ + hoàn credit.
   - Ghi lại **số credit** trước khi test.
6. Ghi lại `remote_user_id` để đối chiếu log:
   ```sql
   select id, user_id, platform, remote_user_id, status from social_connections order by id;
   ```

> ⚠️ Gỡ app là gỡ thật: sau mỗi kịch bản phải **liên kết lại** từ `/publishing` mới test tiếp được. Phải dùng **đúng nick Facebook / Threads đã liên kết** để gỡ, nick khác → log `0 connection(s)`.

---

## A. Facebook

### A1. Gỡ app trong cài đặt Facebook cá nhân (Deauthorize)

**Làm:** facebook.com → Cài đặt & quyền riêng tư → Cài đặt → **Tích hợp doanh nghiệp** (Business integrations; nếu không thấy thì **Ứng dụng và trang web**) → chọn app → **Gỡ**.

| Phải thấy | Kết quả |
|---|---|
| Log `facebook deauthorize callback received: payload={'user_id': '<remote_user_id>', ...}` (user_id trùng bước chuẩn bị 6) | ✅ 2026-11-26 `user_id=2567812357073454` |
| Log `facebook deauthorize user_id=...: revoked 1 connection(s) [<id>]` | ✅ `[20]` |
| `/publishing` → kênh: Page hiện trạng thái **Mất quyền** (vẫn còn dòng, không mất) | ✅ tài khoản + 2 Page Mất quyền, có banner liên kết lại |
| Bài hẹn giờ của Page → **Đã huỷ** (lý do Page bị gỡ) | ⏳ chưa có bài hẹn giờ |
| Credit tăng lại đúng phí bài hẹn giờ | ⏳ |
| Bài đã đăng vẫn còn trên lịch, "Xem bài" vẫn mở được | ✅ |
| Đăng bài mới lên Page đó → không cho chọn / báo cần liên kết lại | ✅ không hiện Page |
| Liên kết lại → Page về **Đang hoạt động**, đăng được | ✅ |

### A2. Gửi yêu cầu xoá dữ liệu (Data deletion)

**Làm:** sau khi gỡ (A1) → Business integrations → tab **Removed** → 4kstudio-demo → **View details** → **Send Request** (hộp thoại gỡ không có ô xoá dữ liệu; nút chỉ có ở tab Removed).

| Phải thấy | Kết quả |
|---|---|
| Log `facebook data-deletion callback received: payload=...` | ✅ 2026-11-26 10:34:40 |
| Log `facebook data deletion user_id=...: deleted N connection(s) [...] confirmation_code=<mã>` | ✅ `[24]`, `805ea9df0534a38f` |
| Facebook hiện mã xác nhận **trùng** `<mã>` trong log | ✅ "Request received by 4kstudio-demo", cùng mã |
| Mở link Facebook đưa (`/api/integrations/facebook/data-deletion/status?code=...`) → trả `{"confirmation_code": ..., "status": "deleted"}` (hiện là JSON thô) | |
| `/publishing` → Page **biến mất** khỏi danh sách kênh | |
| `select ... from social_connections` → không còn dòng Facebook của nick đó | |
| Bài đã đăng vẫn còn trên lịch (không còn gắn Page) — ghi lại hiển thị ra sao | |

> Nếu làm A2 ngay sau A1 thì kết nối đã `revoked` → vẫn bị xoá (N = 1). Nếu đã liên kết lại giữa chừng thì cũng xoá dòng mới.

### A3. Gỡ app khi có bài hẹn giờ trên nhiều Page

**Làm:** liên kết 2 Page, mỗi Page 1 bài hẹn giờ → làm A1.

| Phải thấy | Kết quả |
|---|---|
| Cả 2 Page **Mất quyền**, cả 2 bài **Đã huỷ**, hoàn đủ 2 lần phí | |

---

## B. Threads

### B1. Gỡ app trong Threads (Uninstall callback)

**Làm:** threads.com → Cài đặt → Tài khoản → **Quyền đối với trang web** (Website permissions) → Đang hoạt động → app → **Gỡ**.

| Phải thấy | Kết quả |
|---|---|
| Log `threads deauthorize callback received: payload={'user_id': '<remote_user_id>', ...}` | |
| Log `threads deauthorize user_id=...: revoked 1 connection(s) [<id>]` | |
| Hồ sơ Threads → **Mất quyền**; bài hẹn giờ → **Đã huỷ**, hoàn credit | |
| Bài đã đăng còn trên lịch | |
| Liên kết lại → hoạt động bình thường | |

Nếu log ra `refused: bad_signature` → ô `THREADS_APP_SECRET` trong `backend/.env` sai (hay nhầm với App Secret chính).

### B2. Xoá dữ liệu Threads (Delete callback)

**Làm:** sau B1 → tab **Đã hết hạn / Đã gỡ** → app → yêu cầu xoá dữ liệu (nếu Threads có nút; không có thì ghi "không có cách gửi từ phía người dùng").

| Phải thấy | Kết quả |
|---|---|
| Log `threads data deletion user_id=...: deleted N connection(s) [...] confirmation_code=<mã>` | |
| Hồ sơ Threads biến mất khỏi `/publishing` | |
| Link status trả `"status": "deleted"` | |

---

## C. Instagram (thăm dò — code chưa xử lý)

Đã biết (2026-11-25): gỡ app khỏi business portfolio → token chết, Meta **không gọi** callback.

### C1. Gỡ app trong cài đặt Instagram cá nhân

**Làm:** Instagram → Cài đặt → **Ứng dụng và trang web** → gỡ app.

| Quan sát | Kết quả |
|---|---|
| Proxy có in `POST /api/integrations/facebook/deauthorize ...` không? Nếu có: chép payload (`decode_signed_request.py`) — `user_id` là gì? | |
| `/publishing`: tài khoản Instagram vẫn **Đang hoạt động** (code không đổi gì) | |
| Đăng thử 1 bài → lỗi token → cả portfolio **Cần kết nối lại**? | |

Kết quả C1 quyết định có cần làm phần Instagram cho callback hay không.

---

## Ghi chú khi test

| Kịch bản | Thời gian | Log thật / nhận xét |
|---|---|---|
| A1 | 2026-11-26 10:07 | Gỡ ở Business integrations (tick "Send notification"). Proxy `POST /facebook/deauthorize 200`. Còn thiếu: bài hẹn giờ + hoàn credit → làm lại A1 hoặc gộp vào A3. |
| A2 | 2026-11-26 10:34 | Gỡ ở Business integrations (Deauthorize `[24]` 10:34:22) → Removed → Send Request → data-deletion `[24]` 10:34:40. Apps and websites: gỡ ở đó **không** làm chết token Page (quyền Page nằm ở Business integrations), không tick notify → không callback. |
| | | |
