# Affiliate — trang "Người được giới thiệu của tôi"

Ngày: 2026-10-09 · Nhánh: `feat/affiliate-referral-list` (từ `develop`)

## Mục tiêu

Người giới thiệu xem được danh sách người mình đã giới thiệu trực tiếp (F1), có
phân trang, tìm kiếm và sắp xếp, với các cột: tên, email, số tiền nạp, số dư
hiện tại, thời gian đăng ký.

## Quyết định sản phẩm

- Hiện **đầy đủ** tên, email, số tiền nạp, số dư của F1 cho người giới thiệu
  (owner quyết định 2026-10-09). Điều này thay thế quy tắc "không lộ danh tính
  downline" của FE-476 **chỉ cho endpoint mới**; `GET /api/affiliate/me` giữ
  nguyên dạng tổng hợp, các test riêng tư hiện có của nó không đổi.
- Chỉ F1 (`AffiliateReferral.referrer_user_id = người gọi`). Không gồm F2–F4.
- Danh sách nằm ở **trang riêng**, không nằm trong trang `/affiliate`.

## Backend

### Endpoint

`GET /api/affiliate/referrals` — `get_current_user`, router `app/api/affiliate.py`.

| Query | Kiểu | Mặc định | Ràng buộc |
|---|---|---|---|
| `limit` | int | 20 | 1..100 |
| `offset` | int | 0 | ≥ 0 |
| `q` | str | rỗng | tối đa 100 ký tự, strip; rỗng = không lọc |
| `sort` | enum | `registered_at` | `name`, `email`, `total_deposit`, `balance`, `registered_at` |
| `order` | enum | `desc` | `asc`, `desc` |

Giá trị `sort`/`order` ngoài danh sách → 422 (validation của FastAPI).

Response (có `response_model`):

```json
{
  "items": [
    {
      "name": "Nguyen Van A",
      "email": "a@example.com",
      "total_deposit_vnd": 500000,
      "balance_credits": 1200,
      "registered_at": "2026-09-01T03:04:05Z"
    }
  ],
  "total": 37,
  "limit": 20,
  "offset": 0
}
```

- `name` = `User.display_name`, có thể `null`.
- `registered_at` = `User.created_at` (ngày tạo tài khoản), ISO UTC có hậu tố `Z`.
- Không trả `user_id`, mã đơn, hay chi tiết hoa hồng.
- Endpoint không tạo affiliate profile và không phụ thuộc
  `settings.affiliate_enabled`: người chưa có F1 nhận `items: []`, `total: 0`.

### Service

File mới `backend/app/services/affiliate_referral_list.py`, hàm
`list_my_referrals(db, user_id, *, limit, offset, q, sort, order, now)`.

Một câu query:

- `AffiliateReferral` join `User` theo `referred_user_id`, lọc
  `referrer_user_id == user_id`.
- Left join subquery **tổng nạp**: `sum(PaymentOrder.amount_vnd)` nhóm theo
  `user_id`, chỉ `status == ORDER_STATUS_COMPLETED`. Không có đơn → 0.
- Left join subquery **số dư**: `sum(CreditLot.remaining - CreditLot.reserved)`
  nhóm theo `user_id`, chỉ lot `expires_at > now`; kẹp dưới 0. Cùng ngữ nghĩa
  với `wallet.get_wallet_totals()["available"]`. Không có lot → 0.
- `q`: `ILIKE %q%` trên `User.email` hoặc `User.display_name`, escape `%`, `_`,
  `\` trong chuỗi người dùng nhập.
- Sắp xếp theo cột được chọn, tie-break `AffiliateReferral.id` cùng chiều để
  phân trang ổn định. `name` null xếp cuối.
- `total` đếm với cùng bộ lọc (kể cả `q`).

## Frontend

### Điều hướng

- Trong `AffiliateDashboardCard`, cạnh khối thống kê "Người được giới thiệu",
  thêm nút **"Xem danh sách chi tiết"** (`<Link className="btn btn-sm">`) trỏ
  tới `/affiliate/my-referrals`.
- Route mới `affiliate/my-referrals` trong `App.tsx`, lazy-load như các trang
  khác, nằm trong vùng yêu cầu đăng nhập.
- Trang mới có link quay lại `/affiliate`.

### Trang `frontend/src/pages/AffiliateMyReferrals.tsx`

- Tiêu đề + mô tả ngắn, ô tìm kiếm (debounce 300 ms, đổi `q` thì về trang 1).
- Bảng 5 cột; bấm tiêu đề cột để sort, bấm lại để đảo chiều, có `aria-sort`.
- Phân trang trước/sau + "x–y / tổng", 20 dòng/trang.
- Trạng thái: đang tải, rỗng (chưa có F1), rỗng do tìm kiếm, lỗi + nút thử lại.
- Bảng cuộn ngang trên màn hẹp.
- Số tiền nạp dùng `formatVnd`; số dư hiển thị số credit; thời gian dùng
  `parseApiDateTime(...).toLocaleString(i18n.language)`; tên null hiện `—`.

### API client

`frontend/src/api/affiliate.ts`: `AffiliateReferralDto`,
`AffiliateReferralSort`, `listMyReferrals(params)`.

### Quy tắc dự án

Mọi chuỗi qua `t()` (thêm key vào `vi.json` và `en.json` dưới
`settings.affiliate.referrals.*`); chỉ Tailwind class + token màu; không inline
style.

## Test

Backend `backend/tests/test_affiliate_referral_list.py`:

- 401 khi chưa đăng nhập.
- Chỉ thấy F1 của mình; không thấy F1 của người khác, không thấy F2.
- Tổng nạp chỉ tính đơn `completed`; số dư bỏ lot hết hạn và trừ phần reserved.
- `q` khớp email và tên, không phân biệt hoa thường; ký tự `%`/`_` được escape.
- Sort từng cột theo cả hai chiều; phân trang + `total` đúng.
- `sort` không hợp lệ → 422.
- Người chưa có F1 → danh sách rỗng, không tạo profile.

Frontend:

- `AffiliateMyReferrals.test.tsx`: render dòng, đổi sort gọi API đúng tham số,
  tìm kiếm reset offset, chuyển trang, trạng thái rỗng và lỗi + thử lại.
- `AffiliateDashboardCard.test.tsx`: nút dẫn tới `/affiliate/my-referrals`.
- `App.lazyRoutes.test.tsx`: route mới nếu file này liệt kê route.

Trước PR: `./scripts/test-all.sh`.

## Ngoài phạm vi

- Danh sách F2–F4, chi tiết từng đơn nạp, hoa hồng theo từng người.
- Xuất CSV.
- Thay đổi endpoint admin hiện có.
