# T12: Hẹn giờ + lịch

> Phụ thuộc: T11. Quyết định: [T09](T09-chot-dang-bai.md) P3 (tự làm scheduler), U2 (chạy trong Main).
> Trạng thái (2026-11-13): **đã code + test tự động + test thật**, chưa commit.
> Giao diện ở đây chỉ làm mức tối thiểu để dùng và test được; làm lại ở [T13](T13-lam-lai-giao-dien.md).

## 1. Đọc từ code (cái gì dùng lại)

| Cần | Có sẵn | File |
|---|---|---|
| Đăng 1 bài | `create_job`, `start_job_background`, `run_job` (T10) | `services/facebook/publish.py` |
| Timer nền | daemon thread quét định kỳ, khởi động trong `lifespan`, lỗi không làm sập app | `services/direct_upload_expiry.py`, `main.py` |
| Khởi động lại | `recover_interrupted_jobs` chỉ xét `uploading` / `processing`; bài `scheduled` nằm trong DB nên không mất | `publish.py` |
| Chỗ làm mất Page | `disconnect`, K1 đổi nick (xoá connection cũ), K2 (Page không còn được cấp → `revoked`), `deauthorize`, `delete_facebook_data` | `services/facebook/link.py` |
| Số bản Main | 1 tiến trình uvicorn (`Dockerfile`: `uvicorn app.main:app`) | |

Lưu ý: `publish_jobs.social_account_id` là `SET NULL` khi Page bị xoá, nên phải huỷ bài hẹn **trước** khi xoá connection.

## 2. Thiết kế

**Dữ liệu** (migration mới):
- `publish_jobs.scheduled_at` (UTC, có index), null = đăng ngay.
- Thêm trạng thái `scheduled` và `cancelled`.
- Luồng trạng thái: `scheduled` → `uploading` → `processing` → `published` / `failed`. Hoặc `scheduled` → `cancelled`.

**API:**
- `POST /api/publishing/jobs` nhận thêm `scheduled_at` (ISO 8601 có múi giờ). Có thì: kiểm tra giờ (Q2) + như đăng ngay (video, Page, chuẩn Reels) → giữ credit (Q1) → `scheduled`, không mở thread.
- `PATCH /api/publishing/jobs/{id}`: sửa bài `scheduled` theo **Q3**.
- `POST /api/publishing/jobs/{id}/cancel`: bài `scheduled` → `cancelled`, hoàn credit.
- `GET /api/publishing/jobs`: thêm `scheduled_at`.

**Scheduler** (`publish.py`, thread `facebook-publish-scheduler` khởi động trong `lifespan`):
- Mỗi **Q7** giây: nhận các bài `scheduled` tới giờ bằng một câu `UPDATE … SET status='uploading' WHERE status='scheduled' AND scheduled_at <= now RETURNING id`. Câu này khoá nguyên tử, sau này chạy nhiều bản Main cũng không đăng trùng.
- Mỗi bài nhận được → `run_job` trên thread riêng, y như đăng ngay.
- Bài quá giờ do Main tắt: theo **Q8**.

**Mất Page** (các chỗ trong `link.py` ở mục 1): huỷ bài `scheduled` của Page đó → `cancelled` + mã lý do + hoàn credit + báo người dùng theo **Q6**.

**FE tối thiểu:** trong form có chọn "Đăng ngay / Hẹn giờ" và ô ngày giờ (giờ máy người dùng). Danh sách bài hiện giờ hẹn, nút **Sửa** và **Huỷ** cho bài `scheduled`.

## 3. Đã chốt (2026-11-12)

- **Q1:** giữ credit **lúc hẹn**. Huỷ thì hoàn.
- **Q2:** giờ hẹn cách hiện tại **ít nhất 5 phút**, **tối đa 30 ngày**. Sai → 400.
- **Q3:** sửa được hết (giờ, caption, tiêu đề, video, Page, kiểu đăng). Đổi video hoặc đổi sang Reels → kiểm tra chuẩn Reels lại như lúc tạo. Đổi Page → Page phải của user và `active`.
- **Q4:** huỷ → `cancelled` + hoàn credit.
- **Q5:** tới giờ mà Page cần liên kết lại → `failed` + hoàn credit + email (y như T10, `run_job` đang làm vậy).
- **Q6:** mất Page do huỷ liên kết / đổi nick / bỏ quyền → bài hẹn `cancelled`, lý do "Page đã huỷ liên kết" (`page_unlinked`), hoàn credit. Không email.
- **Q7:** thread nền quét mỗi **30 giây** (không dùng cron hệ điều hành).
- **Q8:** Main tắt lúc tới giờ → bật lại thì **đăng ngay** (bài `scheduled_at <= now`).

## 4. File sẽ sửa / thêm

- **BE:**
  - migration `publish_jobs.scheduled_at`
  - `models/publishing.py`
  - `services/facebook/publish.py` (hẹn, sửa, huỷ, scheduler)
  - `services/facebook/link.py` (huỷ bài hẹn khi mất Page)
  - `api/integrations_facebook.py` (`publishing_router`)
  - `main.py` (khởi động scheduler)
  - openapi, test
- **FE:**
  - `api/facebookIntegration.ts`
  - `features/publishing/PublishPanel.tsx`
  - i18n, test

## 5. Test

- [ ] Tạo bài hẹn: sớm hơn 5 phút / xa hơn 30 ngày → 400. Hợp lệ → `scheduled`, đã giữ credit, không gọi Facebook.
- [ ] Sửa / huỷ: chỉ bài `scheduled` của chính mình; huỷ thì hoàn credit.
- [ ] Scheduler: bài tới giờ được nhận đúng 1 lần, chạy `run_job`; bài chưa tới giờ không đụng tới.
- [ ] Mất Page (5 chỗ trong `link.py`) → bài hẹn của Page đó `cancelled` + hoàn credit; bài của Page khác giữ nguyên.
- [ ] Q5: Page `needs_reconnect` lúc tới giờ → `failed` + hoàn. Q8: bài quá giờ được nhận ngay ở lần quét đầu.
- [ ] FE: chọn hẹn giờ, gửi `scheduled_at`; danh sách có giờ hẹn, Sửa, Huỷ.
- [x] Thật (2026-11-13): job 7, Reels project 29 lên OnlyYasuo, tạo lúc 09:48, sửa giờ hẹn 09:58 → 09:57 qua nút Sửa, tự đăng lúc 09:58:04 (lượt quét 30 s), status `published`, có permalink.

## Đã làm

- **BE:**
  - migration `202611130000`: `scheduled_at`, `render_operation_id` (để sửa bài hẹn biết đang dùng bản render nào).
  - `publish.py`: `create_job(scheduled_at=…)`, `update_job`, `cancel_job`, `cancel_scheduled_for_pages`, `claim_due_jobs` (1 câu `UPDATE … RETURNING`), `run_scheduler_once`, `start_publish_scheduler` (thread `facebook-publish-scheduler`, 30 giây, lượt đầu chạy ngay).
  - `link.py`: huỷ bài hẹn ở 5 chỗ mất Page.
  - API: `scheduled_at` khi tạo, `PATCH /jobs/{id}`, `POST /jobs/{id}/cancel`. `job_json` thêm `scheduled_at`, `social_account_id`, `render_operation_id`.
  - `main.py` khởi động scheduler; `conftest.py` / `test_oauth.py` stub nó như các timer khác.
- **FE** (tối thiểu, làm lại ở T13): chọn "Đăng ngay / Hẹn giờ" + ô ngày giờ (giờ máy, gửi UTC); danh sách bài hẹn có "Hẹn lúc…", **Sửa** (điền lại form, lưu bằng PATCH) và **Huỷ bài** (hỏi xác nhận); bài bị huỷ do mất Page hiện lý do.

## Kết quả

- `test_facebook_publish.py` 55 pass (thêm 18 test T12). Các file test Facebook / OAuth / migration / startup / billing: pass, trừ 2 lỗi có sẵn ở `test_oauth.py`.
- Test DB: phải xoá các schema `pytest_*` cũ để `create_all` tạo lại bảng có cột mới.
- FE: `PublishPanel.test.tsx` 30 pass (thêm 6 test T12), `tsc` pass.
- Migration đã chạy trên DB dev. Khởi động thử backend ở cổng khác: lên bình thường.

## Xong khi
Hẹn giờ 1 bài 5 phút sau → tự đăng đúng giờ.
