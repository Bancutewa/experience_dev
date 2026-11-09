# Role `admin-viewer` — admin chỉ xem

Ngày: 2026-11-09 · Repo: `tool-reup-video`

## Mục tiêu

Thêm role thứ 3 `admin-viewer` (ngoài `user`, `admin`):

- Vào được trang `/admin`, chỉ thấy 2 tab: **Users** (kèm trang chi tiết user) và **Đơn nạp**. Các tab khác ẩn.
- Chỉ **xem** (GET). Mọi action ghi (tạo/sửa/khóa/duyệt/điều chỉnh…) bị **ẩn** ở FE và bị **403** ở BE.
- Gán role: admin gọi `PATCH /api/admin/users/{id}` body `{"role": "admin-viewer"}` (hoặc sửa DB). Chưa làm dropdown chọn role.

## Backend — ĐÃ LÀM

Giữ tên `require_admin`, sửa logic tại chỗ. Router `/api/admin` đã gắn sẵn `Depends(require_admin)` nên mọi controller admin đều đi qua đây.

| File | Thay đổi |
|---|---|
| `backend/app/models/user.py` | `ROLE_ADMIN_VIEWER = "admin-viewer"` |
| `backend/app/api/deps.py` | `require_admin(request, user)`: `admin` → qua hết; `admin-viewer` → chỉ `GET` vào `/api/admin/{users, wallet, payment/orders}`; còn lại → 403 `forbidden` |
| `backend/app/api/admin/users.py` | Thêm `ROLE_ADMIN_VIEWER` vào `_ALLOWED_ROLES` |
| `backend/tests/test_auth.py` | Sửa test cũ (truyền `request`), thêm test parametrize 13 case cho viewer |

Các route gắn `require_admin` riêng (affiliate, billing, payment, wallet, identities, download_sources) đều là POST/PATCH/PUT → viewer vẫn bị 403.

Đã verify bằng script gọi trực tiếp `require_admin`: 13/13 case viewer đúng, admin/user giữ hành vi cũ.
**Chưa chạy được pytest** vì Postgres test local từ chối user `clipflow_test` — cần chạy lại khi có DB.

## Frontend — ĐÃ LÀM (chưa commit)

Kết quả: `tsc` sạch, `npm run build` ok, 17 file test liên quan pass (200/201; 1 fail `MobileShell > logs out from the More sheet` có sẵn từ trước).
- Test panel giờ mock `useAuth` (`vi.hoisted({ isAdmin: true })`), mỗi file có thêm 1 test viewer (Admin, UsersPanel, AdminUserDetail).
- `PaymentOrdersPanel` chưa có file test nên chưa có test viewer cho 3 nút action.
- Node 25+ (máy đang Node 26) có `localStorage` built-in đè jsdom → chạy test với `NODE_OPTIONS=--no-experimental-webstorage`.

Nguyên tắc: viewer có `isAdmin = false`, nên **`isAdmin` chính là cờ "được ghi"**. Action nào cũng chỉ cần bọc `{isAdmin ? <action/> : null}`. Chỉ thêm 1 cờ mới `isAdminViewer` để cho viewer vào trang.

Mọi API GET mà các tab được phép đang gọi đều nằm trong `/api/admin/{users,payment,wallet,billing}` → khớp whitelist BE, không bị 403 khi xem.

### Bước 1 — Nhận role từ BE (auth/routing)

| File | Thay đổi |
|---|---|
| `src/api/types.ts` | `UserRole = 'user' \| 'admin' \| 'admin-viewer'` |
| `src/auth/AuthContext.tsx` | Thêm `isAdminViewer: boolean` = `user?.role === 'admin-viewer'` vào context value |
| `src/auth/RequireAuth.tsx` | `RequireAdmin`: cho qua khi `isAdmin \|\| isAdminViewer` |
| `src/auth/postLoginPath.ts` | Viewer được giữ `next=/admin...` |
| `src/components/Layout.tsx` | `AppSidebarNav isAdmin={isAdmin \|\| isAdminViewer}` để hiện menu Admin. `HealthStrip` giữ chỉ admin |
| Test mock `AuthContextValue` (~5 file `*.test.tsx`) | Thêm `isAdminViewer: false` |

→ verify: `tsc` sạch; login viewer thấy menu Admin, vào được `/admin`.

### Bước 2 — Chỉ hiện tab được phép

| File | Thay đổi |
|---|---|
| `src/pages/Admin.tsx` | Ẩn nút tab **Download**, **Payment**, **Billing (Usage pricing)** khi `!isAdmin` (tab mặc định `users` vẫn đúng) |

→ verify: viewer chỉ thấy 3 tab.

### Bước 3 — Ẩn action trong từng tab (`{isAdmin ? … : null}`)

| File | Action ẩn | Giữ lại (đọc) |
|---|---|---|
| `src/components/UsersPanel.tsx` | Nút Activate/Deactivate (~L188) | Reload, search, link View, phân trang |
| `src/pages/AdminUserDetail.tsx` | Nút "Edit rates" affiliate (~L281) + modal | Toàn bộ thông tin, list referral/commission |
| `src/components/PaymentBanksPanel.tsx` | Không sửa — viewer không vào được tab Payment | — |
| `src/components/PaymentOrdersPanel.tsx` | 3 nút Complete / Reconcile / Adjust trong modal chi tiết (~L589–610) + confirm modal | List, search, modal chi tiết, tab webhooks |
| `src/components/AdminBillingPanel.tsx` | Không sửa — viewer không vào được tab Billing | — |
| `src/components/AdminCreditTransactionsPanel.tsx` | Không có action ghi | Giữ nguyên |

→ verify: login viewer, đi qua từng tab không thấy nút ghi nào; login admin thấy đầy đủ như cũ.

### Bước 4 — Test

- Thêm test FE:
  - `RequireAdmin` cho viewer vào.
  - `Admin.tsx` với viewer không có tab Download.
  - Mỗi panel có action: render với viewer thì không có nút action, render với admin vẫn có.
- `npm run build` (typecheck + build).
- Lưu ý: hiện nhiều test FE fail sẵn do môi trường (`localStorage` undefined, có từ trước thay đổi này) → cần xử lý môi trường test hoặc chạy trên CI.

## Ngoài phạm vi

- Dropdown chọn role ở trang Users.
- i18n label `admin.users.roles.admin-viewer` (hiện fallback hiển thị raw `admin-viewer` qua `defaultValue`) — thêm nếu muốn đẹp.
