**Tiêu đề:** Callback xoá dữ liệu cho Instagram API với Unified Login: làm sao biết `user_id` trong callback thuộc doanh nghiệp nào?

## Cấu hình hiện tại

- App: 4kstudio-demo, App ID `1686023346599087`, loại Business.
- Use case: Instagram API → **API setup with Unified login**. App tạo mới nên không còn chọn được "API setup with Instagram login".
- Configuration `4479995858810775` trong Facebook Login for Business, có nhãn "Instagram Login Compatible":
  - Access token: **System-user access token**, không hết hạn.
  - Assets: Instagram accounts.
  - Permissions: `instagram_basic`, `instagram_content_publish`.
- Hộp thoại đăng nhập: `https://www.facebook.com/v27.0/dialog/oauth?client_id=...&config_id=4479995858810775&response_type=code&override_default_response_type=true&redirect_uri=...`. Người dùng đăng nhập bằng **Instagram** (không có tài khoản Facebook), chọn business portfolio và tài khoản Instagram.
- Sau khi đổi code lấy token, chúng tôi gọi `GET /me?fields=client_business_id` và lưu **id business portfolio** làm khoá liên kết. Token là Business Integration System User token.
- App Dashboard có một Deauthorize Callback URL và một Data Deletion Request URL, khai ở Facebook Login for Business → Settings. Ô Data deletion này chính là ô App settings → Basic → User data deletion: sửa ở chỗ này thì chỗ kia đổi theo.

## Những gì đã test thật (2026-11-26)

1. **Gỡ app** ở Business Settings → Integrations → Connected apps → Remove:
   - **không có callback nào** (cả Deauthorize lẫn Data deletion);
   - token chết ngay: mọi lệnh Graph trả `code 190`, `error_subcode 458` ở lần gọi đầu tiên, các lần sau trả `464` ("Sessions for the user are not allowed because the user is not a confirmed user").
2. **Connected apps → tab Removed → Send request** ("Request 4kstudio-demo to delete info it has about your business"):
   - Meta gọi Data Deletion Request URL với `signed_request` hợp lệ;
   - payload chỉ có `{"user_id": "61596504135601", "algorithm": "HMAC-SHA256", "issued_at": ...}`;
   - chúng tôi trả `{url, confirmation_code}`, và trang Business hiện đúng mã xác nhận đó.
3. `user_id` đó **không trùng** với ID nào mà chúng tôi có:
   - không phải id business portfolio (`1721235629438687`);
   - không phải id system user lấy từ `debug_token`. Id system user đổi sau mỗi lần liên kết, ví dụ `122095815405567827`, `122095882797567699`, `122107077945553634`, trong khi `user_id` của callback giữ nguyên qua các lần cài lại app;
   - không phải id business user: GraphQL của chính trang Business Suite trả `business_user_for_viewer.id = 61596790373906`;
   - nó trùng với **`actorID`** của người đang đăng nhập business.facebook.com. Người này đăng nhập bằng Instagram, `user_type: INSTAGRAM_USER`. Một portfolio khác, đăng nhập bằng tài khoản Instagram khác, thì callback gửi một id khác (`61596505146420`).
4. Token system user không đọc được id đó:
   - `/me` chỉ trả `client_business_id`;
   - khi đổi code lấy token, Meta chỉ trả `access_token` và `token_type`;
   - `/me/ids_for_business`, `/me/ids_for_apps`, `/me/businesses` trả "Missing Permission";
   - `/{business_id}/business_users` đòi quyền `business_management`.
5. Configuration dùng **User access token** thì `/me` có trả id của người đăng nhập. Nhưng hộp thoại của nó chỉ có "Continue with Facebook", không có đăng nhập bằng Instagram, nên người chỉ có Instagram không dùng được.

## Câu hỏi

1. Với Instagram API dùng Unified Login (configuration token system user), `user_id` trong `signed_request` khi doanh nghiệp bấm Business Settings → Connected apps → Removed → Send request là id gì? Có phải là app-scoped id của người bấm không?
2. App nên làm thế nào để biết `user_id` đó ứng với business portfolio hoặc tài khoản Instagram nào cần xoá dữ liệu? Có endpoint, có trường nào lấy được lúc đăng nhập, hay có trường nào trong payload (ví dụ id doanh nghiệp) mà chúng tôi đang bỏ sót không?
3. Khi doanh nghiệp gỡ app ở Connected apps, Meta có gửi thông báo nào (callback hoặc webhook) cho app không? Hiện tại chúng tôi chỉ biết khi một lệnh Graph trả `190/458` hoặc `190/464`.
4. Khi nộp App Review, cách làm sau có được chấp nhận không: xoá dữ liệu của doanh nghiệp ngay khi phát hiện app bị gỡ (token trả `190/458` hoặc `190/464`), và vẫn trả mã xác nhận cho callback Data deletion kể cả khi `user_id` không khớp bản ghi nào?
