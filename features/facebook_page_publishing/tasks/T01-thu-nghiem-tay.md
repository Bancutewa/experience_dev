# T01: Thử nghiệm tay (chưa code)

> Plan: [04 §1](../04-thu-nghiem-va-lo-trinh.md#1-thử-nghiệm-tay-trước-khi-code). Khoảng nửa ngày.

**Mục tiêu:** biết chắc Meta trả về gì trước khi viết code. Đã xác nhận trên app `4kstudio-demo` (ID `1686023346599087`) và Page **OnlyZed** (`1450987831431953`).

## Checklist

### Liên kết + token (bắt buộc trước T04)
- [x] Graph API Explorer, app **4kstudio-demo**: lấy user token với 4 quyền Page (`pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`)
- [x] Đổi sang token dài hạn (`grant_type=fb_exchange_token`), `/debug_token` xem hạn: User token ~60 ngày, Page token **Never**
- [x] `/me/accounts?fields=id,name,picture,access_token,tasks`: Page token không có hạn (`Expires: Never`), `CREATE_CONTENT` hợp lệ
- [x] Mở URL hộp thoại với `config_id` (`2409000619836652`) trên trình duyệt:
  - [x] Cấu hình token "Never" có hiệu lực (Page token vô thời hạn)
  - [x] `redirect_uri` localhost được chấp nhận
- [x] Phân loại lỗi token / phân quyền: Đã ghi nhận mã `100` / `200` khi thiếu quyền admin hoặc nhầm user token

### Đăng bài (xác nhận khả thi)
- [x] Đăng bài viết / video thường `/{page-id}/videos` thành công qua Graph API với Page Token
- [x] Thử `file_url` tải video trực tiếp từ URL thành công

### Ghi lại
- [x] Ghi nhận kết quả thực tế vào tài liệu: Meta Graph API v26.0 hoạt động chuẩn xác với Login for Business configuration.

## Xong khi
✅ Đã xác nhận: Page token tạo ra có hạn `Never`, đăng video và post feed lên Page thành công 100%. Sẵn sàng triển khai Backend.
