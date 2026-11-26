# T26: Test tay tính tiền upload + đăng bài

> Ghi 2026-11-21. Đi kèm [T26](T26-tinh-tien-upload-va-dang-bai.md). Tick `[x]` khi qua, ghi chú lỗi ngay dưới case.

## Chuẩn bị

1. Restart backend (code T26 mới chạy).
2. Admin › Billing › Pricing, đặt giá dễ tính:
   - `facebook.publish` = **20** credit / bài
   - `facebook.upload` = **2** credit / MiB
3. Ví user test còn ≥ 500 credit. Có ít nhất **2 Page** đã liên kết.
4. Chuẩn bị file: `video-10mb.mp4` (≈ 9,5 MiB → 10 MiB), 2 ảnh nhỏ (< 1 MiB → mỗi ảnh 1 MiB), 1 project đã render xong.

### Cách kiểm tra tiền

- Số dư trên header trước / sau mỗi case.
- Danh sách khoản trừ: `GET /api/billing/charges` (DevTools), hoặc SQL:

```sql
SELECT id, operation_type, status, quoted_credits, reserved_credits, settled_credits,
       released_credits, idempotency_key, created_at
FROM credit_charges
WHERE operation_type IN ('facebook_upload', 'facebook_publish')
ORDER BY id DESC LIMIT 20;
```

- `reserved` = đang giữ, `settled` = đã trừ thật, `released` = đã hoàn.

> Ghi chú tính số: phí upload = `ceil(dung lượng / 1 MiB) × 2`. File 9,5 MiB → 10 × 2 = **20**.

---

## A. Báo giá trên nút Đăng

- [ ] **A1.** Chọn 1 Page, chưa chọn file → nút hiện `Đăng ngay · 20 credit`.
- [ ] **A2.** Chọn thêm Page thứ 2 → `40 credit`.
- [ ] **A3.** Chọn `video-10mb.mp4` (2 Page) → `20 + 40 = 60 credit`. DevTools: 1 request `/api/billing/quote` với `facebook_upload` + `size_bytes`, 1 request `facebook_publish`.
- [ ] **A4.** Đổi sang 2 ảnh (2 Page) → `1×2 + 1×2 + 40 = 44 credit` (2 quote upload, mỗi ảnh 1).
- [ ] **A5.** Đổi sang video project → quote `facebook_upload` gửi `project_id` + `render_operation_id` (không có `size_bytes`); giá = MiB của video render × 2 + 20 × số Page.
- [ ] **A6.** Bỏ hết Page → nút hiện `0` / không bấm được.

## B. Đăng ngay, file từ máy

- [ ] **B1.** 1 Page + `video-10mb.mp4` → Đăng ngay.
  - Trong lúc upload: có 1 charge `facebook_upload` **reserved** 20, key `facebook_upload:publish-uploads/...`.
  - Upload xong: charge đó thành **settled** 20.
  - Có 1 charge `facebook_publish` key `facebook_publish:job:{id}`: **reserved** 20 → **settled** khi bài lên Page.
  - Số dư giảm đúng **40**.
- [ ] **B2.** 2 Page + 2 ảnh → Đăng ngay.
  - 2 charge upload settled (mỗi cái 2), 2 charge publish (mỗi Page 1, mỗi cái 20).
  - Số dư giảm **44**. Upload chỉ chạy 1 lần dù đăng 2 Page.

## C. Đăng từ video project

- [ ] **C1.** 2 Page + video project → Đăng ngay.
  - Chỉ **1** charge `facebook_upload`, key có đuôi `:q{quote_id}`, settled.
  - 2 charge `facebook_publish`.
  - Số dư giảm = phí upload 1 lần + 40.
- [ ] **C2.** Đăng lại **đúng video project đó** thành bài mới (1 Page).
  - Thêm 1 charge `facebook_upload` mới (key `:q` khác) → **bị tính tiền lần nữa**.
  - R2: không sinh file mới (cùng key `publish-uploads/{user}/{hash}.mp4`).

## D. Lên lịch / sửa / huỷ

- [ ] **D1.** Lên lịch 1 Page + video từ máy, giờ đăng sau 10 phút.
  - Upload settled ngay; publish charge **reserved** (chưa trừ).
- [ ] **D2.** Đến giờ, bài tự đăng → publish charge **settled**.
- [ ] **D3.** Lên lịch bài khác → **sửa** caption/giờ, giữ nguyên file.
  - Nút chỉ hiện phí upload (= 0 vì không có file mới). Không có quote / charge mới. Publish charge vẫn reserved như cũ.
- [ ] **D4.** Sửa bài hẹn, **đổi sang file mới** từ máy.
  - Có charge upload mới settled cho file mới. Charge upload file cũ vẫn settled (**không hoàn**). Publish charge không đổi.
- [ ] **D5.** Sửa bài hẹn, đổi sang **video project** → có charge upload `:q...` mới.
- [ ] **D6.** **Huỷ** bài hẹn → publish charge **released**, số dư được cộng lại 20. Phí upload không hoàn.

## E. Lỗi và hoàn tiền

- [ ] **E1. Đăng thất bại:** đăng vào Page đã mất quyền / token hết hạn → job `failed`, publish charge **released**. Phí upload vẫn settled.
- [ ] **E2. Thử lại trên lịch** bài lỗi → chỉ có 1 quote `facebook_publish` mới, không upload / tính phí upload lại.
- [ ] **E3. Thiếu credit:** để ví còn ít hơn phí upload → bấm Đăng → báo thiếu credit, **không** gọi `begin`, không có charge nào.
- [ ] **E4. Đủ tiền upload, thiếu tiền đăng:** ví = phí upload + 5 → upload xong (settled), tạo job báo thiếu credit. Ghi lại hành vi giao diện.
- [ ] **E5. Đóng tab giữa chừng upload:** charge upload còn **reserved**. Sau 24 giờ (hoặc sửa `reserved_at` lùi 25h trong DB rồi chờ lượt purge chạy) → **released**, file dở trên R2 bị xoá.

## F. Gọi API trực tiếp (DevTools / Postman)

- [ ] **F1.** `POST /api/publishing/uploads` với `size_bytes` **khác** quote → 400, không có charge.
- [ ] **F2.** `POST /api/publishing/uploads/complete` khi chưa PUT file → 409 `upload_incomplete`; charge vẫn reserved.
- [ ] **F3.** PUT file **khác dung lượng** đã báo rồi gọi complete → 400 `upload_size_mismatch`, file bị xoá, charge **released**.
- [ ] **F4.** `complete` với storage_key không tồn tại → 404 `upload_not_found`.
- [ ] **F5.** Gọi `begin` 2 lần cùng `quote_id` → lần 2 lỗi (quote đã dùng), chỉ 1 charge.
- [ ] **F6.** Tạo job với `project_id` mà **không** có `upload_quote_id` → lỗi thiếu quote.
- [ ] **F7.** Tạo job với `upload_quote_id` của project / render **khác** → lỗi quote không khớp.
- [ ] **F8.** Bỏ qua `complete`, tạo job luôn với `media_keys` vừa PUT → job tạo được, charge upload tự chuyển **settled** (không đăng miễn phí được).

## G. Hiển thị lỗi

- [ ] **G1.** Các lỗi E3, F2, F3, F4 hiện câu tiếng Việt dễ hiểu trên form (không hiện mã lỗi thô).
- [ ] **G2.** Đổi ngôn ngữ sang English → các câu đó có bản tiếng Anh.
