# T07: FE: `/publishing` liên kết Facebook

> Plan: [02 §1](../02-lien-ket-facebook.md#1-mục-tiêu). Phụ thuộc: T05.

**Mục tiêu:** thay trang "sắp ra mắt" bằng trang có khối liên kết Facebook. Chưa có form đăng bài.

**File:** `frontend/src/features/futurePreview/futureCapabilities.ts` (bỏ `publishing` khỏi danh sách sắp ra mắt), route `/publishing` (`App.tsx`, test ở `App.test.tsx`, `App.lazyRoutes.test.tsx`), feature mới `frontend/src/features/publishing/`, i18n

## Checklist

- [ ] Route `/publishing` render trang mới (giữ testid `publishing-page` để test cũ không vỡ, hoặc sửa test)
- [ ] Gọi `GET /api/integrations/facebook` khi vào trang
- [ ] Chưa liên kết: giải thích ngắn "Chỉ đăng được lên Facebook Page bạn quản lý" + nút **Liên kết Facebook** → `POST connect` → `window.location = authorize_url`
- [ ] Đã liên kết: "Đã liên kết với {name}", danh sách Page (ảnh, tên, trạng thái), nút **Huỷ liên kết** (xác nhận bằng modal của app, không dùng `confirm()`)
- [ ] `needs_reconnect` → nút **Liên kết lại**
- [ ] Đọc `?facebook=connected` / `?facebook_error=` → hiện toast, rồi xoá query khỏi URL
- [ ] Thông báo K3: "Fanpage này đã được liên kết với một tài khoản khác trong hệ thống"
- [ ] Đủ text i18n (vi + en)
- [ ] Mobile không vỡ layout

## Test
- [ ] vitest: 3 trạng thái (chưa liên kết / đã liên kết / cần liên kết lại), đọc query lỗi
- [ ] Chrome: liên kết thật → thấy Page → huỷ liên kết → về trạng thái chưa liên kết

## Verify
```bash
cd frontend && npx tsc --noEmit && NODE_OPTIONS=--no-experimental-webstorage npx vitest run src/features/publishing src/App
```

## Xong khi
tsc + vitest pass, luồng thật chạy trên Chrome.
