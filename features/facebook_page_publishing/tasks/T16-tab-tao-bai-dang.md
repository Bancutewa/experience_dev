# T16: Làm lại tab "Tạo bài đăng"

> Phụ thuộc: T15. Mockup: [`../dang-facebook-tao-bai-preview-lich-v3.png`](../dang-facebook-tao-bai-preview-lich-v3.png).
> Tham khảo Buffer (2026-11-16): preview bên phải soạn bài; bài trong hàng chờ có "Publish Now", sửa, ⋮.
> Mỗi task con xong → chạy verify → dừng cho user đọc diff.

## Bố cục chốt (user 2026-11-16)

- Giữ 3 tab: Liên kết | Tạo bài đăng | Lịch sử.
- Trái: form (Video → Nội dung → Thời gian đăng).
- Phải: **Xem trước** ở trên, **Đã lên lịch** ở dưới.
- Mobile: form toàn màn hình như hiện tại, preview nằm trong form.

## Cần chốt trước

- [x] **Q1 Chuyên mục Facebook** (`content_category`, 18 giá trị Meta): **làm** (user 2026-11-16).
- [x] **Q2 Giới hạn tag**: **không giới hạn** (user 2026-11-16). FE cắt chữ dài bằng "…".

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T16a | BE: `POST /api/publishing/jobs/{id}/publish-now` | pytest | ⬜ |
| T16b | BE: tag cho bài đăng | pytest + alembic | ⬜ |
| T16c | BE: chuyên mục Facebook | pytest | ⬜ |
| T16d | FE: khung Xem trước (cột phải, trên) | vitest + Chrome | ⬜ |
| T16e | FE: danh sách Đã lên lịch có Đăng ngay / ⋮ | vitest + Chrome | ⬜ (sau T16a) |
| T16f | FE: ô Tag + Chuyên mục + ghi chú 1080p | vitest + Chrome | ⬜ (sau T16b, T16c) |

### T16a — BE: Đăng ngay bài đã hẹn giờ
- `publish.py`: `publish_now(db, user, job_id)` dùng `_scheduled_job` (404 / 409 `job_not_scheduled` như sửa/huỷ) → `status = uploading`, `scheduled_at` giữ nguyên để lịch sử biết là bài hẹn → `start_job_background`.
- Credit đã giữ lúc hẹn → **không** báo giá lại.
- Chống bấm 2 lần / đụng scheduler: chuyển trạng thái bằng 1 câu `UPDATE ... WHERE status='scheduled'` (giống `claim_due_jobs`); 0 dòng → 409.
- Verify: pytest — đăng ngay → thread được gọi, charge vẫn `reserved`; gọi lần 2 → 409; bài người khác → 404.

### T16b — BE: Tag
- Migration: `publish_jobs.tags` (JSON list chữ, mặc định `[]`).
- `PublishJobCreate/Update` nhận `tags: list[str]`; bỏ khoảng trắng, bỏ tag rỗng, bỏ trùng; không giới hạn số lượng / độ dài. `job_json` trả `tags`.
- Không bảng riêng: gợi ý tag = tag các bài cũ, FE tự gom.
- Verify: pytest tạo / sửa / trả về tag; khoảng trắng + trùng được dọn.

### T16c — BE: Chuyên mục Facebook
- Migration `publish_jobs.content_category` (null). API nhận đúng 18 giá trị Meta ([Page Videos](https://developers.facebook.com/docs/graph-api/reference/page/videos/)).
- `graph.page_video_finish(..., content_category=)` gửi khi có.
- Verify: pytest gửi đúng tham số ở bước `finish`; giá trị lạ → 422.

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

### T16f — FE: Tag, Chuyên mục, ghi chú
- Ô Tag dạng chip: Enter để thêm, × để xoá, gợi ý từ tag các bài cũ. Gợi ý: "Chỉ để lọc trong app".
- Chuyên mục: select 18 giá trị (không chọn = không gửi), i18n vi/en.
- Ghi chú: "Facebook nén video tối đa 1080p. Nên xuất 1080×1920 hoặc 1920×1080."
- Verify: vitest gửi `tags` + `content_category` khi tạo / sửa.

## Xong khi
Tab khớp mockup v3 trên desktop + mobile; pytest Facebook, vitest publishing, `npm run build` pass; user duyệt.
