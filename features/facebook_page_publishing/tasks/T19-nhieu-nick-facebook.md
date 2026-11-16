# T19: Liên kết nhiều nick Facebook

> Yêu cầu user 2026-11-16 (góp ý mentor). Phụ thuộc: T18.
> Popup Facebook Login for Business có sẵn "Log into another account" / "+ Add another account", nên người dùng đổi nick ngay trong popup.

## Đã chốt (user 2026-11-16)
- **Bỏ K1** (1 user = 1 nick). 1 user liên kết nhiều nick; mỗi nick 1 lần.
- **Giữ K3**: 1 Page chỉ thuộc 1 user 4KStudio.
- API `GET` trả `{connected, connections: [{id, name, status, pages}]}`; thêm `DELETE /connections/{id}`.

- **Bỏ cookie `fb_link_browser`** (user quyết sau khi được báo rủi ro, 2026-11-16): callback chỉ kiểm `state` (có, chưa hết hạn, chưa dùng) + PKCE. Rủi ro đã báo và user chấp nhận: kẻ xấu bấm "Kết nối" bằng tài khoản 4KStudio của họ, gửi link Facebook cho nạn nhân; nạn nhân đăng nhập + cấp quyền → Page nạn nhân vào tài khoản kẻ xấu.

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T19a | DB + BE: nhiều nick + bỏ cookie liên kết | pytest | ✅ chờ duyệt |
| T19b | FE: mỗi nick 1 thẻ, "+ Kết nối kênh" luôn hiện, ⋮ huỷ từng nick | vitest + Chrome | ⬜ |

### T19a — DB + BE
- Migration `202611160300`: khoá duy nhất `social_connections` `(user_id, platform)` → `(user_id, platform, remote_user_id)`. Downgrade lỗi nếu còn user có 2 nick.
- `save_link`: tìm kết nối theo `(user, facebook_user_id)`; có → cập nhật, chưa → thêm. Bỏ đoạn thay nick cũ (không còn thu hồi quyền nick cũ, không huỷ bài hẹn của nick cũ).
- Page mà 2 nick của **cùng user** đều quản lý: giữ 1 dòng (cùng id, cùng bài), chuyển sang nick liên kết sau cùng. Page của user khác → K3 như cũ.
- `get_link`: danh sách kết nối, mỗi kết nối kèm Page (`page_url`, `published_count` như T18).
- `disconnect_connection` + `DELETE /api/integrations/facebook/connections/{id}`: thu hồi quyền nick đó (trừ khi user khác còn dùng), huỷ bài hẹn (hoàn credit), xoá nick + Page. Nick user khác → 404 `connection_not_found`. `DELETE /api/integrations/facebook` (huỷ mọi nick) giữ lại.
- **Đã làm (2026-11-16):** pytest Facebook 227 pass (sửa 5 test giả định K1 / hình dạng API cũ, thêm 6 test). DB dev đã chạy migration. `openapi.json` (path mới) + ops doc (K1 mới, 2 route).
- Bỏ cookie: `start_link` không tạo token trình duyệt, `/connect` không set cookie, `claim_link_session(db, state)` không đọc cookie, `_back_to_publishing` không xoá cookie. Test: bỏ test "callback từ trình duyệt khác", thêm test state lạ bị từ chối + `/connect` không set cookie. pytest Facebook + OAuth: 294 pass, 2 lỗi có sẵn từ trước ở `test_oauth.py` (Google login, lỗi cả khi bỏ thay đổi).
- **Frontend đang dùng hình dạng API cũ** → tab Liên kết hỏng cho tới khi làm T19b.

## Xong khi
Liên kết được 2 nick, mỗi nick 1 thẻ, huỷ từng nick; pytest + vitest + build pass; user duyệt.
