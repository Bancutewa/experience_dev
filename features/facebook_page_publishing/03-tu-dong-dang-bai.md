# Phần 3: Tự động đăng bài lên Facebook

[← Phần 2: Liên kết](02-lien-ket-facebook.md) · [Tổng quan](README.md) · [Thử nghiệm & lộ trình →](04-thu-nghiem-va-lo-trinh.md)

## 1. Mục tiêu

Người dùng đã [liên kết Facebook](02-lien-ket-facebook.md), render xong video trong Studio → chọn Page → viết caption → bấm **"Đăng ngay"** hoặc **"Hẹn giờ"** → 4KStudio tự upload và đăng lên Page.

Hiện tại trang `/publishing` chỉ là trang giới thiệu "sắp ra mắt" (`frontend/src/features/futurePreview/futureCapabilities.ts`). **Backend chưa có gì.**

---

## 2. Đăng được lên đâu?

| Đích | Được không | Lý do |
|---|---|---|
| Trang cá nhân (profile) | ❌ | Meta khoá từ 2018 |
| Group | ❌ | Meta khoá từ 2024 |
| **Facebook Page** mà người dùng là quản trị viên | ✅ | |
| Instagram tài khoản Business/Creator | ✅ | Xem [mục 7](#6-instagram-tuỳ-chọn) |

→ Người dùng chỉ có trang cá nhân, không có Page thì **không dùng được**. Cần ghi rõ trên UI.

**Cần chốt (P1):** chỉ Facebook Page, hay cả Instagram?

---

## 3. Thủ tục với Meta

Quyền đăng bài lên Page **chỉ dùng được cho người có vai trò trong app** (Admin/Developer/Tester) cho tới khi qua **xác minh doanh nghiệp + App Review**. Đủ để dev và test nội bộ. Các bước chi tiết: [01 §9](01-cai-dat-meta-app.md#9-trước-khi-mở-cho-người-dùng-thật-live).

Quyền cần: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management` (xem [01 §4](01-cai-dat-meta-app.md#4-cấu-hình-quyền-permissions)).

---

## 4. Các vấn đề cần giải quyết

### Vấn đề 1: Token bị mất hiệu lực

Lấy, lưu, mã hoá token Page và xử lý khi token hỏng: xem [02 §3](02-lien-ket-facebook.md#3-token). Với đăng bài, chỉ cần nhớ:
- Worker lỗi token (mã `190`) → **không thử lại**, đánh dấu Page `needs_reconnect`, báo người dùng liên kết lại.
- Bài hẹn giờ trên Page đó giữ trạng thái chờ, đăng lại được sau khi liên kết lại.

---

### Vấn đề 2: Video thường hay Reels?

Facebook có 2 kiểu đăng video, **API khác nhau**:

| | Video thường | Reels |
|---|---|---|
| API | `POST /{page-id}/videos` | `POST /{page-id}/video_reels` (3 bước: bắt đầu → upload → hoàn tất) |
| Tỉ lệ | Tuỳ ý | **9:16** (dọc) |
| Thời lượng | Dài được | Ngắn, khoảng 3–90 giây 🔍 |
| Độ phân giải | Tuỳ | Tối thiểu khoảng 540×960, nên 1080×1920 🔍 |

→ Có thể cần thêm **preset xuất "Reels 9:16"** trong Studio, và **kiểm tra video trước khi đăng** (sai thông số thì báo ngay, không đợi Facebook từ chối).

**Cần chốt (P2):** đăng Reels, video thường, hay cả hai?

---

### Vấn đề 3: Upload video lớn

- Video render có thể vài trăm MB → upload lâu, dễ đứt mạng.
- Facebook có **upload từng phần (resumable)**: đứt thì tải tiếp từ chỗ dừng. 🔍 kiểm tra API hiện hành.
- Hoặc đưa Facebook một **link tải video** (`file_url`), Facebook tự tải về → storage phải tạo được link công khai tạm thời (presigned URL S3).
- **Upload xong chưa phải là đăng xong**: Facebook còn xử lý video (encode, kiểm tra bản quyền). Phải hỏi lại trạng thái định kỳ cho tới khi xong.
- Việc upload **phải chạy trong worker riêng** (qua RabbitMQ), không chạy trong request của backend Main.

---

### Vấn đề 4: Hẹn giờ đăng

| Cách | Ưu | Nhược |
|---|---|---|
| a. Dùng hẹn giờ của Facebook | Không cần tự làm; bài hiện "đã lên lịch" trên Page | Giới hạn khoảng thời gian hẹn 🔍; Instagram không có tính năng này |
| b. Tự làm: lưu lịch trong DB, đến giờ worker tự đăng | Dùng chung cho mọi nền tảng sau này (IG, TikTok, YouTube); tự retry được | Phải tự vận hành; video lớn có thể đăng trễ vài phút |

**Cần chốt (P3).** Gợi ý (b).

---

### Vấn đề 5: Xử lý lỗi

| Lỗi | Xử lý |
|---|---|
| Token hết hiệu lực | Báo "cần liên kết lại" |
| Thiếu quyền | Yêu cầu liên kết lại với đủ quyền |
| Gọi API quá nhiều (rate limit) | Chờ rồi thử lại |
| Video sai thông số | Kiểm tra trước khi upload, báo ngay |
| Video bị chặn bản quyền / vi phạm tiêu chuẩn cộng đồng | Hiện lý do, **không thử lại** |
| Upload đứt giữa chừng | Tải tiếp từ chỗ dừng |

**Cần chốt (P6):** báo lỗi cho người dùng qua đâu: chỉ trong app, hay gửi thêm email?

---

### Vấn đề 6: Rủi ro bản quyền

Đây là rủi ro **lớn nhất** của phần 2.

- 4KStudio là tool **reup video**: tải video từ nơi khác → dịch, lồng tiếng → xuất lại.
- Nếu Meta thấy app dùng để "đăng lại video của người khác" → **có thể từ chối duyệt app**.
- Page của khách có thể bị Facebook đánh bản quyền, giảm tiếp cận, mất kiếm tiền, bị gỡ → khách đổ lỗi cho tool.
- Rule dự án vẫn áp dụng: **không xoá watermark, không lách kiểm tra bản quyền.**

**Cần làm:**
- Thống nhất cách giải trình với Meta khi nộp duyệt (VD: "creator đăng video họ tự sản xuất/biên tập trong studio").
- Điều khoản sử dụng: người dùng cam kết có quyền với nội dung họ đăng.
- Chính sách bảo mật ghi rõ dữ liệu Facebook nào được thu thập, dùng để làm gì, lưu bao lâu, xoá thế nào.

**Cần chốt (O3)** với owner.

---

### Vấn đề 7: Thu credit

**Cần chốt (P4):**
- Có thu credit mỗi lần đăng không? Bao nhiêu?
- Đăng lỗi có hoàn credit không?

**Cần chốt (P5):** một video đăng nhiều Page cùng lúc được không? (Số tài khoản / Page liên kết: xem K1–K3 ở [02](02-lien-ket-facebook.md#6-cần-chốt).)

---

## 5. Thiết kế sơ bộ

> Chỉ để thảo luận, sẽ chốt sau khi trả lời các câu hỏi trên.

### Luồng

```
1. Liên kết Facebook: xem [02 §2](02-lien-ket-facebook.md#2-luồng)

2. Tạo bài đăng
   Người dùng chọn video đã render + Page + caption + giờ đăng
   → Backend tạo "publish job", giữ trước credit

3. Đăng
   Đến giờ → đưa job vào hàng đợi RabbitMQ
   → Worker upload video lên Facebook
   → Hỏi trạng thái cho tới khi đăng xong
   → Cập nhật job (thành công / lỗi), trừ hoặc hoàn credit
```

### Bảng dữ liệu

**`social_accounts`**: các Page đã liên kết. Định nghĩa ở [02 §5](02-lien-ket-facebook.md#5-dữ-liệu).

**`publish_jobs`**: các bài đăng

| Cột | Ý nghĩa |
|---|---|
| `user_id`, `social_account_id` | Ai đăng, đăng lên Page nào |
| `project_output_id` | Video đã render |
| `post_type` | `reel` / `video` |
| `caption`, `title`, `thumbnail` | Nội dung bài |
| `scheduled_at` | Giờ đăng |
| `status` | `scheduled` → `uploading` → `processing` → `published` / `failed` / `cancelled` |
| `remote_post_id`, `remote_permalink` | ID + link bài trên Facebook |
| `error_code`, `error_message`, `attempts` | Lỗi, số lần thử |

## 6. Instagram (tuỳ chọn)

Nếu chốt P1 có Instagram:

- Chỉ tài khoản **Business hoặc Creator**. 🔍 Có 2 cách kết nối: qua Facebook Page đã liên kết, hoặc đăng nhập Instagram trực tiếp.
- Quyền: `instagram_basic`, `instagram_content_publish`, cũng phải qua duyệt app.
- Cách đăng: tạo "container" với **link video công khai** → Instagram tự tải → chờ xử lý xong → bấm publish.
  → Storage **bắt buộc** tạo được link công khai tạm thời.
- Có giới hạn số bài đăng qua API mỗi 24 giờ. 🔍
- **Không có hẹn giờ sẵn** → bắt buộc tự làm scheduler.

---

## 7. Checklist phần 3

- [ ] Chốt P1–P6, O1–O3
- [ ] Nộp xác minh doanh nghiệp (càng sớm càng tốt)
- [ ] Thử nghiệm tay ([04](04-thu-nghiem-va-lo-trinh.md#1-thử-nghiệm-tay-trước-khi-code))
- [ ] Xong [phần 2: liên kết](02-lien-ket-facebook.md#8-checklist-phần-2)
- [ ] Bảng `publish_jobs`
- [ ] Worker đăng bài + kiểm tra video + xử lý lỗi
- [ ] Đăng ngay → quay video → nộp App Review
- [ ] Hẹn giờ + trang `/publishing` thật
- [ ] Điều khoản sử dụng + chính sách bảo mật
