claude --resume c702f592-d03c-4f5d-91a0-f77224b89ae6
# Manual Withdraw Affiliate — Plan

User gửi yêu cầu rút hoa hồng → admin chuyển khoản tay → admin bấm duyệt. **Chưa code dòng nào.**

## Chốt

- Rút **toàn bộ** số dư khả dụng, không nhập số tiền tùy ý
- Duyệt **1 bước**: admin chuyển khoản xong rồi bấm Duyệt + dán mã giao dịch
- Tối thiểu **100.000đ** (`AFFILIATE_MIN_WITHDRAW_VND`, 0 = tắt)
- Đang có đơn chờ → **không cho tạo đơn mới**
- Thông báo admin = **badge số đơn chờ** trên tab Affiliate ở `/admin`. Không email/websocket
- Mỗi user **1 tài khoản ngân hàng**, lưu trên `affiliate_profiles`

Không làm: rút một phần, user tự hủy đơn, export CSV, phân trang, danh sách mã BIN, QR.

## Mô hình 3 ô — cốt lõi của cả tính năng

| Ô | Field | Dữ liệu |
|---|---|---|
| Khả dụng | `available_commission` | dòng `AVAILABLE` **và** `withdrawal_id IS NULL` |
| Đang chờ | `pending_commission` | dòng đang hold + dòng đã bị đơn rút giữ chỗ (`withdrawal_id IS NOT NULL`) |
| Đã trả | `paid_commission` | dòng `PAID` |

```
bấm rút       : Khả dụng → Đang chờ    (đóng dấu withdrawal_id, số tiền y nguyên)
admin duyệt   : Đang chờ → Đã trả      (dòng → PAID)
admin từ chối : Đang chờ → Khả dụng    (gỡ dấu)
hoa hồng mới  : ────────→ Khả dụng     (kể cả khi đang có đơn chờ)
```

**Dùng đúng 3 field sẵn có, không thêm field nào.** Hai field đổi nghĩa một chút, cùng một hướng: tiền bị đơn rút giữ chỗ rời ô Khả dụng sang ô Đang chờ.

- `available_commission`: trước là mọi dòng `AVAILABLE`, nay trừ phần đã bị giữ chỗ
- `pending_commission`: trước chỉ là tiền hold theo `AFFILIATE_COMMISSION_HOLD_DAYS`, nay cộng thêm tiền của đơn đang chờ duyệt. Hold hiện = 0 nên trên thực tế ô này **chính là** "đang chờ admin duyệt"

Chưa ai rút thì cả hai ra đúng số như trước → test và UI cũ không vỡ. Muốn tách riêng phần chờ duyệt thì lấy `amount_vnd` của đơn `PENDING` trong `withdrawals[]`, không cần field mới.

Invariant: **3 ô cộng lại = tổng hoa hồng chưa reverse**, không đếm trùng ở bất kỳ thời điểm nào.

## Tái sử dụng, đừng viết lại

- Tab **Affiliate** ở `/admin` **đã có** (`pages/Admin.tsx:135` + `AdminAffiliatePanel.tsx`) → thêm section vào đó, không tạo tab mới
- `mark_commission_paid()` — `services/affiliate_commissions.py:324`, nút Duyệt gọi lại
- `serialized_session()` — `services/db_locking.py`, khoá lúc tạo đơn
- Repo **không có Alembic**: đổi schema ở `core/db.py → migrate_schema()`
- `require_admin` đã gắn sẵn ở router cha; `translateError()` lo phần dịch lỗi ở FE

---

# Bước 1 — Schema

`backend/app/models/affiliate.py` + `backend/app/core/db.py`

**Bảng mới `affiliate_withdrawals`:**
`id` · `user_id` (FK, index) · `amount_vnd` · `status` (`PENDING`/`APPROVED`/`REJECTED`, index) · `bank_name` · `bank_account_number` · `bank_account_holder` · `created_at` · `reviewed_at` · `reviewed_by_user_id` · `review_note`

- 3 field bank là **snapshot** lúc gửi đơn — user đổi STK sau đó không được đổi đích đơn đã gửi
- `review_note` dùng chung: duyệt = mã CK, từ chối = lý do (không bao giờ cùng tồn tại)

**`affiliate_profiles` +4 cột:** `payout_bank_name`, `payout_account_number`, `payout_account_holder`, `payout_updated_at`

**`affiliate_commissions` +1 cột:** `withdrawal_id` (INTEGER, null, index) — field then chốt, đánh dấu dòng nào thuộc đơn nào. Giữ chỗ **nguyên dòng** nên không bao giờ phải tách nhỏ số tiền.

- [ ] Model + 3 hằng `WITHDRAWAL_STATUS_*`
- [ ] 5 cột mới trên 2 bảng cũ
- [ ] `migrate_schema()`: thêm bảng vào `create_all(tables=[...])` + 2 lời gọi `_add_missing_columns()`
- [ ] Verify: boot lại app trên DB cũ → không lỗi, `.schema affiliate_withdrawals` có bảng

# Bước 2 — Config

`core/config.py` (~dòng 687) + 2 file `.env*.example`

- [ ] `affiliate_min_withdraw_vnd = int(os.getenv("AFFILIATE_MIN_WITHDRAW_VND", "100000"))`, raise nếu âm

# Bước 3 — Service (dễ sai tiền nhất)

File mới `backend/app/services/affiliate_withdrawals.py`, exception typed `WithdrawalError(code, message)` theo mẫu `affiliate_referrals.py`.

**`set_payout_bank()`** — ghi 4 cột lên profile. Validate: số TK `^[0-9]{6,20}$`, tên NH và chủ TK 1..100, strip cả 3.

**`create_withdrawal()`** — trong `serialized_session`, đúng thứ tự:
1. tắt chương trình → `affiliate_disabled` · chưa có bank → `payout_bank_missing` · đang có đơn `PENDING` → `withdrawal_pending`
2. `available = SUM WHERE referrer_user_id=:u AND status='AVAILABLE' AND withdrawal_id IS NULL`
3. `< min` → `below_min_withdraw` · `== 0` → `no_available_commission`
4. insert đơn (`amount_vnd=0`) → flush lấy id
5. giữ chỗ: `UPDATE affiliate_commissions SET withdrawal_id=:wid WHERE referrer_user_id=:uid AND status='AVAILABLE' AND withdrawal_id IS NULL` → `rowcount==0` thì rollback
6. `amount_vnd = SUM WHERE withdrawal_id=:wid` → commit

Hai request song song thì cái thứ hai giữ được 0 dòng → tự chặn double-withdraw, khỏi cần constraint.

**`approve_withdrawal()`**
1. conditional UPDATE `... WHERE id=:id AND status='PENDING'` → `rowcount==0` phân loại `withdrawal_not_found` 404 / `withdrawal_not_pending` 409
2. **guard stale**: `SUM WHERE withdrawal_id=:id AND status='AVAILABLE'` phải `== amount_vnd`, lệch → `withdrawal_stale` 409 (hoàn tiền xen vào giữa chừng)
3. commit, rồi loop `mark_commission_paid(...)` từng dòng

**`reject_withdrawal()`** — UPDATE sang `REJECTED` + `SET withdrawal_id = NULL WHERE withdrawal_id = :id`

**`list_withdrawals(user_id=None, status=None, limit)`** — dùng chung cho user và admin (admin join `users` lấy email + trả `pending_count`)

- [ ] 5 hàm trên
- [ ] Log `affiliate.withdrawal.*` chỉ id/user_id/amount — **cấm log số tài khoản**

# Bước 4 — API user

`backend/app/api/affiliate.py`

| Method | Path | Body → Response |
|---|---|---|
| `PUT` | `/api/affiliate/payout-bank` | `{bank_name, account_number, account_holder}` → bank object |
| `POST` | `/api/affiliate/withdrawals` | không body → `{id, amount_vnd, status, created_at}` |
| `GET` | `/api/affiliate/me` | **sửa**: thêm `payout_bank`, `min_withdraw_vnd`, `withdrawals[]` (5 đơn gần nhất). `stats` không thêm field, chỉ đổi nghĩa 2 field theo mô hình 3 ô |

Lỗi (`detail: {code, message}`): `payout_bank_missing` 400 · `no_available_commission` 400 · `below_min_withdraw` 400 · `withdrawal_pending` 409 · `affiliate_disabled` 403

- [ ] 2 endpoint + sửa `build_affiliate_dashboard()`: `available_commission` lọc thêm `withdrawal_id IS NULL`, phần bị lọc ra cộng vào `pending_commission`
- [ ] `_WITHDRAWAL_ERROR_STATUS` map theo mẫu `_CLAIM_ERROR_STATUS`

# Bước 5 — API admin

`backend/app/api/admin/affiliate.py` (prefix `/affiliate`, `require_admin` có sẵn)

| Method | Path | Body → Response |
|---|---|---|
| `GET` | `/withdrawals?status=&limit=` | → `{items, pending_count}` |
| `POST` | `/withdrawals/{id}/approve` | `{payout_reference}` |
| `POST` | `/withdrawals/{id}/reject` | `{reason}` |

Item: id, user_id, user_email, amount_vnd, status, 3 field bank, created_at, reviewed_at/by, review_note.

- [ ] 3 endpoint, body validate strip + non-empty theo mẫu `MarkPaidBody`
- [ ] `pending_count` luôn trả kể cả khi lọc status khác (badge cần)

# Bước 6 — Test backend

File mới `tests/test_affiliate_withdrawals.py` (mẫu: `test_affiliate_api.py`)

- [ ] Chưa có bank → 400 · số TK sai định dạng → 422 · dưới 100k → `below_min_withdraw`
- [ ] Rút OK → `amount_vnd` đúng, các dòng có `withdrawal_id`; gọi lần 2 → 409, không tạo đơn thứ hai
- [ ] Duyệt → dòng `PAID` + có mã CK, `pending_commission` về 0, `paid_commission` tăng đúng; duyệt lần 2 → 409
- [ ] Từ chối → `withdrawal_id IS NULL`, tiền chạy ngược về Khả dụng đúng số cũ
- [ ] **Hoa hồng mới khi đang có đơn chờ** → vào thẳng Khả dụng, `amount_vnd` đơn cũ không đổi, guard stale không báo lệch
- [ ] **Invariant 3 ô**: `pending + available + paid` không đổi khi bấm rút và khi từ chối; khi duyệt thì `pending` giảm đúng bằng `paid` tăng
- [ ] Reverse 1 dòng sau khi giữ chỗ → duyệt = 409 `withdrawal_stale`
- [ ] User thường gọi API admin → 403

`cd backend && pytest tests/test_affiliate*.py -q` — pytest local vốn fail sẵn nhiều test khác, nghi regression thì `git stash` so baseline trước.

# Bước 7 — FE api client

- [ ] `api/affiliate.ts`: types + `setPayoutBank()`, `createWithdrawal()`, mở rộng `AffiliateDashboardDto` (`payout_bank`, `min_withdraw_vnd`, `withdrawals`)
- [ ] `api/adminAffiliate.ts`: `listAffiliateWithdrawals()`, `approveWithdrawal()`, `rejectWithdrawal()`

# Bước 8 — FE user `/affiliate`

`components/affiliate/AffiliateDashboardCard.tsx` (thêm prop `onChanged`, page truyền `load` xuống)

- [ ] **3 ô số dư** cạnh nhau: Khả dụng (`available_commission`) · Đang chờ (`pending_commission`) · Đã trả (`paid_commission`)
- [ ] Khối bank: chưa có → form inline 3 input + nút Lưu; có rồi → hiện `bank_name · ••••1234 · HOLDER` + nút Sửa
- [ ] Nút **Yêu cầu rút tiền**: chưa có bank → mở form (không gọi API) · dưới ngưỡng → disabled + "Tối thiểu 100.000đ" · đang có đơn chờ → disabled, nếu Khả dụng > 0 thì hint rõ "Có {tiền} mới phát sinh, rút được sau khi đơn hiện tại được xử lý"
- [ ] List 5 đơn gần nhất: ngày · tiền · trạng thái · `review_note`

Dùng form inline, không modal — khớp `SettingsReferralCard`.

# Bước 9 — FE admin

- [ ] `AdminAffiliatePanel.tsx`: section "Yêu cầu rút tiền" đặt **trên** bảng profiles, filter trạng thái (mặc định `PENDING`)
- [ ] Mỗi dòng: ngày · email · tiền · bank (nút copy số TK) · trạng thái. Đơn chờ: input mã CK + nút Duyệt, nút Từ chối mở input lý do — cả hai bắt buộc nhập
- [ ] `Admin.tsx`: gọi list lúc mount → badge số trên nhãn tab Affiliate (đây chính là phần "thông báo về admin")

# Bước 10 — i18n + test FE

- [ ] `vi.json` / `en.json`: `settings.affiliate.withdraw.*`, `admin.affiliate.withdrawals.*`, 6 key `errors.*` (2 file phải cùng bộ key)
- [ ] Test: chưa có bank bấm rút → chỉ mở form, không gọi API; dưới ngưỡng / đang chờ → nút disabled; admin duyệt không nhập mã → disabled
- [ ] `npm run test -- affiliate` + `npx tsc --noEmit`

# Bước 11 — Nghiệm thu tay

- [ ] Seed user có ≥100k Khả dụng → lưu STK → rút → tiền chạy sang Đang chờ
- [ ] `/admin`: badge hiện 1, thấy đúng số TK → Từ chối → tiền về lại Khả dụng
- [ ] Rút lại → Duyệt + mã CK → user thấy Đã trả tăng đúng, badge biến mất

---

## Thứ tự & rủi ro

`1 → 2 → 3 → 4 → 5 → 6` (curl thử được rồi mới đụng FE) `→ 7 → 8 → 9 → 10 → 11`

- **Hoàn tiền xen giữa lúc chờ duyệt** → guard `withdrawal_stale` chặn, admin từ chối để user tạo đơn mới. Không sửa luồng reverse
- **Admin bấm Duyệt hai lần** → conditional UPDATE + `mark_commission_paid` idempotent, lần 2 trả 409, không trả tiền đôi
- **SQLite, không Alembic** → mọi thay đổi schema phải idempotent qua `migrate_schema()`, test bằng cách boot lại trên DB cũ

---
---

# Phụ lục — Ghi chú API affiliate hiện có (trước khi làm tính năng này)

API 1: Kiểm tra quyền nhập mã giới thiệu
Endpoint: GET /api/affiliate/referral/status
Mục đích: Hỏi backend xem: "Tôi có được phép nhập mã giới thiệu của ai đó không?"
Hỏi: Thế trường hợp nào là không được phép nhập giữ liệu?

Respones trả về:

can_claim: true/false — Có được nhập mã không.
has_referrer: true/false — Đã từng gắn với người giới thiệu nào chưa.
reason — Lý do nếu không được nhập (ví dụ: already_referred - đã nhập rồi, hoặc payment_already_completed - đã từng thanh toán đơn hàng trước đó nên không cho nhập nữa).

API 2: Lấy dữ liệu bảng điều khiển (Dashboard) của chính bạn
Mục đích: Lấy toàn bộ thông tin mã giới thiệu và doanh thu của bạn.
Dữ liệu trả về gồm 3 nhóm thông tin chính:

Thông tin mã của bạn: code (mã gồm 8 ký tự, hệ thống tự tạo ngay lần đầu bạn vào trang) và status (đang ACTIVE hay bị khóa).


Tỷ lệ hoa hồng `rates` (%): Mức hoa hồng nhận được theo từng tầng (L1, L2, L3, L4).

Thống kê (Stats):
referred_users: Số người bạn đã mời đăng ký thành công.
paying_users: Số người đã phát sinh thanh toán thực tế.
total_revenue: Tổng tiền mà những người dưới bạn đã nạp/mua.
pending_commission: Hoa hồng đang chờ duyệt (nếu có thời gian giữ tiền hold).
available_commission: Hoa hồng khả dụng (được phép nhận).
paid_commission: Hoa hồng đã được Admin chi trả

```json
{
    "code": "24H75JK2",
    "status": "ACTIVE",
    "rates": {
        "l1": {
            "configured_bps": null,
            "effective_bps": 1500,
            "source": "default"
        },
        "l2": {
            "configured_bps": null,
            "effective_bps": 0,
            "source": "default"
        },
        "l3": {
            "configured_bps": null,
            "effective_bps": 0,
            "source": "default"
        },
        "l4": {
            "configured_bps": null,
            "effective_bps": 0,
            "source": "default"
        }
    },
    "stats": {
        "referred_users": 2,
        "paying_users": 2,
        "total_revenue": 7000000,
        "pending_commission": 0,
        "available_commission": 1050000,
        "paid_commission": 0
    },
    "commission_by_level": {
        "l1": {
            "pending": 0,
            "available": 1050000,
            "paid": 0,
            "total": 1050000
        },
        "l2": {
            "pending": 0,
            "available": 0,
            "paid": 0,
            "total": 0
        },
        "l3": {
            "pending": 0,
            "available": 0,
            "paid": 0,
            "total": 0
        },
        "l4": {
            "pending": 0,
            "available": 0,
            "paid": 0,
            "total": 0
        }
    }
}
```
