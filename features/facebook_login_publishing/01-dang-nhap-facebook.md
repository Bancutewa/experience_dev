# Phần 1 — Đăng nhập bằng Facebook

[← Tổng quan](README.md) · [Phần 2 →](02-tu-dong-dang-bai.md)

## 1. Mục tiêu

Trang `/login` có thêm nút **"Tiếp tục với Facebook"**, hoạt động y như nút Google hiện tại:
- Người mới → tự tạo tài khoản.
- Người cũ → đăng nhập vào đúng tài khoản.

Phần này **chỉ lấy tên, ảnh đại diện, email**. Không xin quyền đăng bài.

---

## 2. Luồng hoạt động

```
1. Người dùng bấm "Tiếp tục với Facebook"
2. Backend chuyển người dùng sang trang facebook.com
3. Người dùng bấm "Cho phép" trên Facebook
4. Facebook chuyển về backend kèm một "mã" (code)
5. Backend đổi mã lấy access token (gọi Facebook, có App Secret)
6. Backend dùng token hỏi Facebook: "người này là ai?" → nhận id, tên, email
7. Backend tìm/tạo user → đăng nhập → chuyển về SPA
```

Bước 1–5 và bước 7 **giống hệt Google**, code đã có. Chỉ **bước 6 khác**:
- Google trả sẵn thông tin người dùng trong `id_token`.
- Facebook không có `id_token` → phải gọi thêm API `GET /me?fields=id,name,email`.

Nếu người dùng bấm "Huỷ" ở bước 3 → Facebook trả `error=access_denied` → quay về trang login, báo lỗi nhẹ.

---

## 3. Code hiện có và việc cần làm

### Đã có (dùng lại)

| Thứ | File | Ghi chú |
|---|---|---|
| Danh sách provider (hiện chỉ Google) | `backend/app/services/oauth.py` — `PROVIDERS`, `GoogleOAuthProvider` | Thêm `FacebookOAuthProvider` cạnh Google |
| Bảng lưu phiên đăng nhập | `backend/app/models/oauth.py` — `oauth_sessions` | Có sẵn cột `provider`, dùng nguyên |
| API start / callback / complete | `backend/app/api/auth.py` | Dùng nguyên |
| Nút + trang hoàn tất | `frontend/src/auth/GoogleOAuthButton.tsx`, `pages/OAuthComplete.tsx` | Thêm nút Facebook |
| Hướng dẫn setup Google | `docs/ops/google-oauth.md` | Viết bản tương tự cho Facebook |

### Cần làm

1. **Backend**
   - Tách interface chung cho provider (hiện `get_provider()` gắn cứng kiểu `GoogleOAuthProvider`).
   - Viết `FacebookOAuthProvider`: tạo URL đăng nhập, đổi code lấy token, gọi `/me`.
   - Sửa `resolve_oauth_user` cho chạy được với cả Google và Facebook (hiện gắn cứng `google_sub`).
   - Migration DB: thêm cột `users.facebook_id` (xem [Vấn đề 4](#vấn-đề-4-một-người-nhiều-cách-đăng-nhập)).
   - Thông báo lỗi rõ ràng: thiếu email, email đã đăng ký bằng cách khác (xem [Vấn đề 1](#vấn-đề-1-facebook-có-thể-không-trả-email), [Vấn đề 2](#vấn-đề-2-email-facebook-trùng-tài-khoản-đã-có)).
   - API nhận yêu cầu xoá dữ liệu từ Meta (xem [Vấn đề 6](#vấn-đề-6-meta-bắt-buộc-có-chức-năng-xoá-dữ-liệu)).
2. **Frontend**: nút Facebook, text i18n (`vi.json`, `en.json`), thông báo lỗi.
3. **Docs**: `docs/ops/facebook-oauth.md`.
4. **Tests**: theo mẫu `backend/tests/test_oauth.py`, `test_oauth_start.py`.

### Biến môi trường dự kiến

```bash
FACEBOOK_APP_ID=...
FACEBOOK_APP_SECRET=...
FACEBOOK_REDIRECT_URI=http://localhost:5173/api/auth/oauth-callback   # giống GOOGLE_REDIRECT_URI (đi qua Vite proxy)
FACEBOOK_GRAPH_VERSION=v26.0
```

- Redirect dùng chung endpoint `/api/auth/oauth-callback` với Google; backend biết là Facebook nhờ `state` trong `oauth_sessions`.
- Graph API version (theo changelog Meta, 2026-11-10): v26.0 phát hành 29/07/2026; changelog cũng nhắc v27.0 nhưng chưa có ngày. Dùng v26.0; đối chiếu với **App settings → Advanced → Upgrade API version** trên dashboard.
- ⚠️ Code chưa đọc các biến này: phải thêm vào `backend/app/core/config.py` + `backend/.env.example` khi làm GĐ1.

### Tài khoản test

- Meta **đang tạm tắt tạo test user** (báo *"The ability to create test users is disabled temporarily"*, đã gặp 2026-11-10).
- Thay thế: **App roles → Roles → Add People** → thêm tài khoản Facebook thật (của mình hoặc đồng nghiệp) làm **Tester**. Người được mời phải chấp nhận lời mời (thông báo Facebook hoặc developers.facebook.com/requests) và có thể phải đăng ký tài khoản Meta for Developers.
- Admin tạo app (chính bạn) đăng nhập thử được luôn, không cần thêm.
- Muốn test ca "tài khoản không có email" → cần một tài khoản Facebook thật đăng ký bằng SĐT, thêm làm Tester.

---

## 4. Các vấn đề cần giải quyết

### Cách Google đang xử lý (để so sánh)

Hàm `resolve_oauth_user` (`backend/app/services/oauth.py`) đang làm:

1. Không có email, hoặc email chưa xác minh → **báo lỗi**.
2. Đã từng đăng nhập Google (tìm theo `google_sub`) → **đăng nhập**.
3. Email không thuộc domain cho phép → **báo lỗi**.
4. Email đã có tài khoản (đăng ký bằng mật khẩu) → **báo lỗi**, không tự gộp.
5. Còn lại → **tạo tài khoản mới**.

Facebook vướng ở bước 1 và bước 4, chi tiết bên dưới.

---

### Vấn đề 1: Facebook có thể không trả email

**Khi nào xảy ra:**
- Tài khoản Facebook đăng ký bằng số điện thoại, không có email.
- Người dùng bỏ tick quyền "email" khi cho phép.

**Vì sao là vấn đề:** cột `users.email` trong DB **bắt buộc có giá trị** → không tạo được user.

**Cần chốt (L1):**

| Cách | Ưu | Nhược |
|---|---|---|
| a. Từ chối, báo "Tài khoản Facebook cần có email" | Làm nhanh nhất | Mất một phần người dùng |
| b. Hỏi người dùng nhập email, gửi mail xác minh rồi mới tạo tài khoản | Không mất người dùng | Tốn công: thêm màn hình + luồng xác minh |
| c. Cho phép tài khoản không có email | Không mất người dùng | Phải sửa nhiều chỗ đang giả định có email (quên mật khẩu, thông báo, affiliate, chống trùng tài khoản…) |

**Gợi ý:** làm (a) trước, nếu nhiều người gặp thì nâng lên (b).

> ✅ **Đã chốt (2026-11-10): cách (a).** Không có email → không tạo tài khoản, quay về `/login` với mã lỗi mới (VD `facebook_email_required`) và thông báo "Tài khoản Facebook cần có email". Nên hướng dẫn thêm: thêm email vào Facebook, hoặc đăng ký bằng email/Google.

---

### Vấn đề 2: Email Facebook trùng tài khoản đã có

**Ví dụ:** anh A đã đăng ký 4KStudio bằng `a@gmail.com` + mật khẩu. Hôm sau anh bấm "Đăng nhập Facebook", Facebook cũng trả `a@gmail.com`.

**Cần chốt (L2):**

| Cách | Ưu | Nhược |
|---|---|---|
| a. Báo lỗi: "Email này đã có tài khoản, hãy đăng nhập bằng mật khẩu" (giống Google hiện tại) | An toàn, đơn giản | Người dùng phải nhớ mình đăng ký bằng cách nào |
| b. Tự gộp vào tài khoản cũ | Tiện | **Nguy hiểm**: nếu email Facebook chưa thật sự xác minh, kẻ xấu có thể tạo Facebook với email người khác rồi chiếm tài khoản |
| c. Bắt đăng nhập tài khoản cũ trước, rồi vào Cài đặt bấm "Liên kết Facebook" | An toàn và tiện | Phải làm thêm màn hình liên kết |

**Gợi ý:** (a) trước, (c) về sau. Tránh (b).

> ✅ **Đã chốt (2026-11-10): cách (a).** Không tự gộp. Lưu ý code Google hiện tại:
> - Trùng tài khoản **mật khẩu** → lỗi `email_exists_password` (đã có thông báo rõ).
> - Trùng tài khoản **Google** → đang trả lỗi chung `oauth_failed` (khó hiểu).
>
> Khi thêm Facebook, nên tách thành lỗi rõ ràng theo cách đăng ký cũ, ví dụ:
> - Email đã đăng ký bằng mật khẩu → "Hãy đăng nhập bằng email và mật khẩu".
> - Email đã đăng ký bằng Google → "Hãy đăng nhập bằng Google".
> - Email đã đăng ký bằng Facebook (khi đăng nhập Google) → "Hãy đăng nhập bằng Facebook".

---

### Vấn đề 3: Email Facebook có đáng tin không?

- Google trả rõ ràng `email_verified: true/false`.
- Facebook **không trả trường này**. Thực tế Facebook thường chỉ trả email đã xác nhận, nhưng không cam kết rõ ràng trong tài liệu. 🔍

**Cần chốt (L3):** có coi email Facebook là "đã xác minh" không? Câu này liên quan trực tiếp tới L1 và L2. Nếu không tin thì càng không được tự gộp tài khoản.

> ✅ **Đã chốt (2026-11-10): tin.** Tạo user Facebook thì set `email_verified_at = now` (giống Google), không gửi mail xác minh. Rủi ro thấp vì không tự gộp tài khoản (L2).

---

### Vấn đề 4: Một người nhiều cách đăng nhập

Hiện bảng `users` có cột `google_sub` (ID Google). Thêm Facebook có 2 cách:

| Cách | Ưu | Nhược |
|---|---|---|
| a. Thêm cột `facebook_id` vào `users` | Nhanh | Mỗi nhà cung cấp mới (Apple, TikTok…) lại thêm cột; khó làm "liên kết nhiều cách đăng nhập" |
| b. Tạo bảng riêng `user_identities` (user_id, provider, provider_id) | Gọn, mở rộng dễ, hỗ trợ liên kết | Phải chuyển dữ liệu `google_sub` cũ sang bảng mới |

**Cần chốt (L4).** Gợi ý (b).

> ✅ **Đã chốt (2026-11-10): cách (a), làm đơn giản.**
> - Migration: thêm cột `users.facebook_id` (String, nullable, unique, có index), giống `google_sub`.
> - Thêm giá trị `auth_provider = "facebook"`.
> - Chấp nhận: một tài khoản chỉ có **một** cách đăng nhập ngoài; chưa có chức năng "liên kết Facebook" trong Cài đặt. Sau này cần thì mới chuyển sang bảng `user_identities`.

**Lưu ý về Facebook ID:** ID Facebook trả về **khác nhau giữa các app** (gọi là app-scoped ID). Cùng một người, app A thấy ID `111`, app B thấy ID `222`. Vì vậy:
- Lưu ID này làm khoá nhận diện (giống `google_sub`).
- Đừng đổi sang Meta App khác sau khi đã chạy thật, nếu không mọi người dùng cũ sẽ bị coi là người mới.

---

### Vấn đề 5: Tặng credit và referral

Hiện người dùng Google mới được tặng credit và tính referral (`?ref=CODE`).

**Cần chốt (L5):** người dùng Facebook có giống vậy không? Lưu ý tài khoản Facebook clone rất dễ tạo → có thể bị lợi dụng để lấy credit miễn phí.

> ✅ **Đã chốt (2026-11-10): có tặng** credit + tính referral giống Google. Dùng lại luồng sẵn có (`grant_signup_bonus`, `referral_code` trong `oauth_sessions`). Vẫn áp dụng quy tắc "một hộp mail – một tài khoản" (email canonical) như Google. Nếu sau này thấy bị farm bằng tài khoản clone thì xem lại.

---

### Vấn đề 6: Meta bắt buộc có chức năng xoá dữ liệu

Muốn bật app cho mọi người dùng (chế độ Live), Meta yêu cầu:
- **Link chính sách bảo mật** (privacy policy).
- **Cách xoá dữ liệu**: một trong hai:
  - API callback: khi người dùng yêu cầu xoá trên Facebook, Meta gọi vào backend, backend xoá dữ liệu rồi trả mã xác nhận.
  - Hoặc một trang hướng dẫn người dùng tự yêu cầu xoá.

Không bắt buộc nhưng nên có: **callback gỡ app**: Meta báo khi người dùng gỡ app khỏi Facebook.

---

### Vấn đề 7: Chạy thử ở máy local

- ✅ Đã xác nhận (2026-11-10): Meta ghi *"http://localhost redirects are automatically allowed while in development mode only and do not need to be added here"*. Nghĩa là:
  - Khi app ở chế độ **Development**: mọi redirect `http://localhost...` tự được phép, **không cần khai báo** trong Valid OAuth Redirect URIs.
  - Khi chuyển app sang **Live**: localhost **không còn được phép** → phải khai báo URL HTTPS thật của server (VD `https://<domain-api>/api/auth/oauth-callback`).
- Dùng đúng `localhost`, không dùng `127.0.0.1`.
- Môi trường dev/staging trên VPS (không phải localhost) vẫn phải khai báo URL HTTPS của nó.

---

## 5. Setup Meta App cho đăng nhập

1. Vào developers.facebook.com → **My Apps → Create App**.
2. Bước **Use cases**: chỉ tick **"Authenticate and request data from users with Facebook Login"**.
   - Không tick "Manage everything on your Page" lúc này (để phần 2).
   - Không chọn "Other" (Meta sắp bỏ).
3. Tạo xong, vào use case Facebook Login:
   - **Permissions**: bấm **Add** cho `email` (`public_profile` có sẵn).
   - **Settings → Valid OAuth Redirect URIs**: chạy local thì **để trống** (localhost tự được phép ở chế độ Development). Chỉ thêm URL HTTPS của server dev/staging/production khi deploy. Giữ **Strict Mode** bật.
4. **App settings → Basic**: lấy **App ID** và **App Secret** → cho vào `backend/.env`.
5. Lúc này app ở chế độ **Development**: chỉ những người có vai trò trong app (Admin/Developer/Tester) đăng nhập được. Thêm tài khoản test ở mục **App roles**.
6. Khi lên production: điền privacy policy, cách xoá dữ liệu, icon, category → chuyển sang **Live**.

---

## 6. Checklist hoàn thành phần 1

- [x] Chốt L1–L5 (2026-11-10)
- [x] Tạo Meta App, lấy App ID/Secret
- [x] Backend: interface provider chung (`OAuthProvider`) + `FacebookOAuthProvider` (2026-11-10)
- [x] Migration `202611100000_users_facebook_id` thêm cột `users.facebook_id` + `auth_provider = "facebook"`
- [x] Sửa `resolve_oauth_user` cho nhiều provider: thiếu email → `facebook_email_required`; trùng email → `email_exists_password|google|facebook`; tạo user với `email_verified_at`; tặng credit + referral
- [x] Đăng ký bằng email trùng tài khoản Facebook → `email_exists_facebook`
- [ ] Callback xoá dữ liệu (cần trước khi chuyển Live)
- [x] Frontend: nút Facebook dưới nút Google, i18n vi/en, thông báo lỗi, analytics `provider: facebook`
- [x] Tests backend (`tests/test_oauth_facebook.py`) + frontend (`Login.test.tsx`)
- [x] `docs/ops/facebook-oauth.md`
- [ ] Thử tay: tài khoản có email, không có email, email trùng, bấm Huỷ
- [ ] Privacy policy + chuyển app sang Live
