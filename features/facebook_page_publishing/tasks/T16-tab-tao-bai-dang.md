# T16: Làm lại tab "Tạo bài đăng"

> Phụ thuộc: T15. Mockup: [`../dang-facebook-tao-bai-preview-lich-v3.png`](../dang-facebook-tao-bai-preview-lich-v3.png) (**bỏ qua** ô tag / chuyên mục trong mockup).
> Tham khảo Buffer (2026-11-16): preview bên phải soạn bài; bài trong hàng chờ có "Publish Now", sửa, ⋮.
> Mỗi task con xong → chạy verify → dừng cho user đọc diff.

## Bố cục chốt (user 2026-11-16)

- Giữ 3 tab: Liên kết | Tạo bài đăng | Lịch sử.
- Trái: form **chỉ có** Video, Fanpage, Tiêu đề, Nội dung, Thời điểm đăng.
- Phải: **Xem trước** ở trên, **Đã lên lịch** ở dưới.
- Mobile: form toàn màn hình như hiện tại, preview nằm trong form.

## Đã chốt

- **Không phân loại nội bộ (user 2026-11-16):** không chuyên mục Facebook (`content_category`), không tag, không thư mục. Code tag (T16b) đã hoàn tác trước khi commit, migration `202611160100_publish_jobs_tags.py` đã xoá, cột `tags` đã gỡ khỏi DB dev / test.
- Q3, Q4: xem [T17](T17-tab-lich-su.md).

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T16a | BE: `POST /api/publishing/jobs/{id}/publish-now` | pytest | ✅ `b12886f8` |
| ~~T16b~~ | ~~BE: tag~~ | — | ❌ bỏ |
| ~~T16c~~ | ~~BE: chuyên mục Facebook~~ | — | ❌ bỏ |
| T16d | FE: khung Xem trước (cột phải, trên) | vitest + Chrome | ⬜ |
| T16e | FE: danh sách Đã lên lịch có Đăng ngay / ⋮ | vitest + Chrome | ⬜ |
| T16f | FE: form tạo bài gọn (5 ô) | vitest + Chrome | ⬜ |

### T16a — BE: Đăng ngay bài đã hẹn giờ
- `publish.py`: `publish_now(db, user, job_id)` dùng `_scheduled_job` (404 / 409 `job_not_scheduled` như sửa/huỷ) → `status = uploading`, `scheduled_at` giữ nguyên để lịch sử biết là bài hẹn → `start_job_background`.
- Credit đã giữ lúc hẹn → **không** báo giá lại.
- Chống bấm 2 lần / đụng scheduler: chuyển trạng thái bằng 1 câu `UPDATE ... WHERE status='scheduled'` (giống `claim_due_jobs`); 0 dòng → 409.
- **Đã làm (2026-11-16):** `publish.publish_now` + route `publish-now`; 4 test mới. Thêm route vào `openapi.json` + `docs/ops/facebook-publishing.md`.

### T16d — FE: Xem trước
- Component mới `PostPreview.tsx`: nhận Page (tên, avatar), ảnh bìa (`Cover`), tiêu đề, caption.
- Nút chuyển **Reel | Bảng tin** (chỉ là kiểu xem) + nút thu gọn; nhớ trạng thái thu gọn bằng `localStorage` (try/catch).
  - Reel: khung 9:16, caption 1 dòng + "… thêm".
  - Bảng tin: thẻ bài, caption ~3 dòng + "… Xem thêm", tiêu đề dưới video.
- Thay khối `<details>` preview hiện có trong `PostForm`. Không phát video (dùng ảnh bìa).
- Verify: vitest gõ caption → preview đổi; chuyển Reel/Bảng tin; Chrome so mockup (desktop + mobile).

### T16e — FE: Đã lên lịch
- Mỗi bài: nút **Đăng ngay** (gọi T16a, có xác nhận), ✏️ Sửa (giữ như cũ), ⋮: Nhân bản, Sao chép caption, Huỷ bài (giữ hộp xác nhận cũ).
- **Nhân bản** = điền sẵn form bên trái bằng dữ liệu bài đó (bài mới, báo giá mới khi đăng). Cơ chế điền sẵn để ở `ScheduleTab` (truyền `initial` vào `PostForm`) — T17 dùng lại.
- Verify: vitest từng nút; Đăng ngay xong → toast + bài rời danh sách.

### T16f — FE: Form gọn
- Thứ tự: Video → Fanpage → Tiêu đề → Nội dung → Thời điểm đăng (Đăng ngay / Hẹn giờ). Không ô nào khác.
- Ghi chú nhỏ dưới ô Video: "Facebook nén video tối đa 1080p. Nên xuất 1080×1920 hoặc 1920×1080." (đo thực tế 2026-11-16).
- Verify: vitest form chỉ có 5 ô, tạo / sửa bài gửi đúng dữ liệu; Chrome so mockup.

## Xong khi
Tab khớp mockup v3 (không tag / chuyên mục) trên desktop + mobile; pytest Facebook, vitest publishing, `npm run build` pass; user duyệt.
