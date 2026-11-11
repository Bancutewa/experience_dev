# Tasks: Liên kết Facebook Page + Tự động đăng bài

> Plan đầy đủ: [`../README.md`](../README.md), [01](../01-cai-dat-meta-app.md), [02](../02-lien-ket-facebook.md), [03](../03-tu-dong-dang-bai.md), [04](../04-thu-nghiem-va-lo-trinh.md).
> Repo `tool-reup-video`, nhánh `feat/facebook-page-publishing` (từ `develop`).
> **Không commit**: xong mỗi task thì dừng, user đọc diff rồi tự commit.
> **Backend trước UI.** Làm hết GĐ1 (liên kết) trước. GĐ2+ chỉ làm khi đã chốt P1–P6.

## Tiến độ

Ký hiệu: ⬜ chưa làm · 🔄 đang làm · ✅ xong · ⏸ chờ chốt/chờ user

### GĐ1: Liên kết Facebook (đã chốt K1–K3, làm được ngay)

| Task | Nội dung | Phụ thuộc | Verify chính | Trạng thái |
|---|---|---|---|---|
| [T00](T00-chuan-bi.md) | Chuẩn bị: nhánh, baseline test | — | có số test fail sẵn BE/FE | ⬜ |
| [T01](T01-thu-nghiem-tay.md) | Thử tay token bằng Graph API Explorer, xoá 🔍 | Meta App ✅ | ghi kết quả vào 02/03 | ✅ |
| [T02](T02-be-config-ma-hoa-graph.md) | BE: config + mã hoá token + gọi Graph API | T00 | pytest helper | ✅ |
| [T03](T03-be-bang-du-lieu.md) | BE: model + migration `facebook_connections`, `social_accounts` | T02 | alembic up/down + pytest | ✅ (chờ migrate DB dev) |
| [T04](T04-be-connect-callback.md) | BE: `connect` + `callback` (K1–K3) | T01, T03 | pytest + liên kết thật | ⬜ |
| [T05](T05-be-danh-sach-huy-lien-ket.md) | BE: danh sách Page + huỷ liên kết | T04 | pytest | ⬜ |
| [T06](T06-be-deauthorize-data-deletion.md) | BE: Deauthorize + Data Deletion callback | T03 | pytest `signed_request` | ⬜ |
| [T07](T07-fe-trang-publishing-lien-ket.md) | FE: `/publishing` nút liên kết + danh sách Page | T05 | vitest + Chrome | ⬜ |
| [T08](T08-docs-nghiem-thu-gd1.md) | Docs ops + nghiệm thu GĐ1 | T04–T07 | checklist cuối | ⬜ |

### GĐ2+: Đăng bài (⏸ chờ chốt P1–P6)

| Task | Nội dung | Phụ thuộc | Trạng thái |
|---|---|---|---|
| [T09](T09-chot-dang-bai.md) | Chốt P1–P6 (không code) | T01 | ⏸ |
| [T10](T10-be-dang-ngay.md) | BE: `publish_jobs` + worker đăng ngay | T08, T09 | ⏸ |
| [T11](T11-fe-dang-ngay-app-review.md) | FE: form đăng ngay + quay video nộp App Review | T10 | ⏸ |
| [T12](T12-hen-gio.md) | Hẹn giờ + lịch + credit + báo lỗi | T11 | ⏸ |

Thứ tự: T00 → T01 → T02 → T03 → T04 → T05 → T06 → T07 → T08 → (chốt) T09 → T10 → T11 → T12.
T06 độc lập với T04/T05 (chỉ cần T03).

## Việc song song, không code (owner)

- [ ] O1: chọn công ty, nộp **Business verification** (mất vài tuần, nộp càng sớm càng tốt)
- [ ] O2: ai giữ admin Meta App + App Secret
- [ ] O3: cách giải trình "reup video" với Meta
- [ ] Privacy Policy URL + Terms of Service URL + app icon (bắt buộc trước khi Live)
- [ ] Become a Tech Provider ([01 §9](../01-cai-dat-meta-app.md#9-trước-khi-mở-cho-người-dùng-thật-live))

## Quyết định đã chốt

- K1: 1 user 4KStudio ↔ 1 tài khoản Facebook. Liên kết tài khoản khác → thay thế cái cũ.
- K2: Lưu tất cả Page đã cấp quyền và có task `CREATE_CONTENT`. Page không còn → `revoked`.
- K3: 1 Page chỉ thuộc 1 user. Trùng → báo lỗi, vẫn lưu các Page còn lại.

## Đề xuất (chốt khi code)

- State liên kết: **dùng lại `oauth_sessions`** với `provider = "facebook_link"`. Bảng đã có sẵn `user_id`, `code_verifier`, `browser_binding_hash`, `consumed_at` → không cần bảng mới, không đổi schema. Chốt ở T03.

## Baseline test (T00)

| Bộ test | Kết quả trước khi sửa |
|---|---|
| BE `pytest -q -n auto` | |
| FE `npx vitest run` | |
| FE `npm run build` | |

Cách chạy trên máy này: Postgres test ở cổng **5433**, vitest cần `NODE_OPTIONS=--no-experimental-webstorage` (xem README của Multi_text_images).
