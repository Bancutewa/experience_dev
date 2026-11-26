# T07: FE: `/publishing` liên kết Facebook

> Plan: [02 §1](../02-lien-ket-facebook.md#1-mục-tiêu). Phụ thuộc: T05.

**Mục tiêu:** thay trang "sắp ra mắt" bằng trang có khối liên kết Facebook. Chưa có form đăng bài.

## Quyết định (2026-11-12)
- **Giữ `publishing` trong `FUTURE_CAPABILITIES`**: thẻ trang chủ marketing + nhóm "Sắp tới" ở sidebar không đổi (chưa đăng bài được). Chỉ đổi route `/publishing` sang trang mới. Chuyển ra nhóm chính ở T11.
- Thông báo thành công dùng `Toast` có sẵn (chỉ có kiểu success). Lỗi hiện khối `form-error` đóng được, không dùng toast.
- Nút **Liên kết lại** luôn có khi đã liên kết (để thêm Page). Thành nút chính khi connection không `active`, không có Page, hoặc có Page không `active`.

**File:**
- `frontend/src/api/facebookIntegration.ts` (mới): `getFacebookLink`, `startFacebookConnect`, `disconnectFacebook`
- `frontend/src/features/publishing/PublishingPage.tsx` (mới, giữ testid `publishing-page`) + `PublishingPage.test.tsx`
- `frontend/src/App.tsx`: route `publishing` → `PublishingPage` (lazy)
- `frontend/src/i18n/locales/vi.json`, `en.json`: `publishing.facebook.*`
- Test cũ: `App.test.tsx` (2 test `/publishing` đổi sang trang mới, mock `@/api/facebookIntegration`), `App.lazyRoutes.test.tsx` (thêm mock + probe `PublishingPage`)

## Checklist
- [x] Route `/publishing` render trang mới, testid `publishing-page`
- [x] Gọi `GET /api/integrations/facebook` khi vào trang; lỗi → thông báo + nút Thử lại
- [x] Chưa liên kết: giải thích + nút **Liên kết Facebook** → `POST connect` → `window.location.assign(authorize_url)`; 503 `not_configured` → báo lỗi
- [x] Đã liên kết: "Đã liên kết với {name}", danh sách Page (ảnh, tên, badge trạng thái), nút **Huỷ liên kết** qua `ConfirmDialog` (busy / lỗi)
- [x] `needs_reconnect` / `revoked` → cảnh báo + **Liên kết lại** thành nút chính
- [x] Đọc `?facebook=connected[&conflicts=n]` / `?facebook_error=` → toast / khối lỗi, xoá query (replace). Mã lạ → `failed`
- [x] Thông báo K3 (số nhiều vi/en)
- [x] i18n vi + en
- [x] Mobile: `flex-wrap`, tên Page `truncate`, không có độ rộng cố định

## Test
- [x] vitest `PublishingPage.test.tsx` (12 test): chưa liên kết → chuyển trang; đã liên kết; cần liên kết lại; huỷ liên kết qua dialog; toast + conflicts; 4 mã lỗi; mã lạ; 503; tải lỗi → thử lại
- [x] Chrome (2026-11-12): query lỗi + toast conflicts; huỷ liên kết qua dialog → về chưa liên kết; Cancel trên Facebook → `cancelled`; liên kết lại, chọn "current Pages only" + 1 Page → chỉ Page đó được lưu
- [ ] Mobile: chưa kiểm bằng Chrome (cửa sổ không resize được), cần xem bằng DevTools device mode

**Ghi chú:** bước chọn Page của Facebook nằm sau nút "Continue as …". Nếu lần đầu chọn "all current and future Pages" thì Page tạo sau tự được cấp quyền.

## Verify
- [x] `npm run build` pass
- [x] `vitest run src/features/publishing src/App` → 59 passed
- [x] Full vitest: 5 fail = đúng 5 fail baseline (Windows)

## Xong khi
tsc + vitest pass, luồng thật chạy trên Chrome.

## Sửa sau thử thật K3 (2026-11-12)
User B liên kết cùng nick FB, Page duy nhất đã thuộc user A → B có connection nhưng 0 Page. Trước: toast K3 tự tắt sau 4s, rồi trang hiện "Một số Page đã mất quyền" (sai) + "Bấm Liên kết lại" (vô ích).
- [x] Cảnh báo "mất quyền" chỉ khi connection/Page thật sự `needs_reconnect` / `revoked`, không tính danh sách trống
- [x] Thông báo K3 thành khung `form-warning` đứng yên, user tự đóng; nói rõ "mỗi Fanpage chỉ dùng được ở một tài khoản 4KStudio"
- [x] Câu danh sách trống nêu 2 nguyên nhân (Page thuộc tài khoản khác / chưa cấp quyền đăng)
- [x] Test: 0 Page + `conflicts=1` → có cảnh báo K3, không có câu "mất quyền" (vitest 60 passed, build pass). Kiểm trên Chrome với user B
- [x] Cách C: `?facebook_error=pages_taken&owner=…` → 1 khung lỗi duy nhất "Fanpage này đã thuộc về tài khoản 4KStudio {owner}, vui lòng kiểm tra lại.", user vẫn chưa liên kết. Câu danh sách trống rút gọn: "Chưa có Fanpage nào trong danh sách. Bấm "Liên kết lại" để thêm Fanpage bạn quản lý." (vitest 62 passed, build pass)
- [x] Thử thật trên Chrome (2026-11-12, 2 user): B liên kết khi 1 Page trống + 1 Page của A → lưu Page trống + cảnh báo K3; B huỷ liên kết → Facebook vẫn giữ quyền (A không mất liên kết); B liên kết chỉ với Page của A → 1 khung lỗi "…******min@example.com…", B vẫn chưa liên kết; A vẫn thấy Page "Hoạt động"
