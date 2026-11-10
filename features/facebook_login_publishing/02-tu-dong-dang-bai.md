# Phần 2 — Tự động đăng bài lên Facebook

[← Phần 1](01-dang-nhap-facebook.md) · [Tổng quan](README.md) · [Thử nghiệm & lộ trình →](03-thu-nghiem-va-lo-trinh.md)

## 1. Mục tiêu

Người dùng render xong video trong Studio → chọn Page → viết caption → bấm **"Đăng ngay"** hoặc **"Hẹn giờ"** → 4KStudio tự upload và đăng lên Page.

Hiện tại trang `/publishing` chỉ là trang giới thiệu "sắp ra mắt" (`frontend/src/features/futurePreview/futureCapabilities.ts`). **Backend chưa có gì.**

---

## 2. Đăng được lên đâu?

| Đích | Được không | Lý do |
|---|---|---|
| Trang cá nhân (profile) | ❌ | Meta khoá từ 2018 |
| Group | ❌ | Meta khoá từ 2024 |
| **Facebook Page** mà người dùng là quản trị viên | ✅ | |
| Instagram tài khoản Business/Creator | ✅ | Xem [mục 7](#7-instagram-tuỳ-chọn) |

→ Người dùng chỉ có trang cá nhân, không có Page thì **không dùng được**. Cần ghi rõ trên UI.

**Cần chốt (P1):** chỉ Facebook Page, hay cả Instagram?

---

## 3. Vì sao tách khỏi đăng nhập?

Đăng nhập chỉ xin **tên + email**. Đăng bài cần **quyền quản lý Page**, là quyền "nặng". Nếu gộp vào nút đăng nhập:
- Ai đăng nhập cũng bị hỏi quyền Page → nhiều người sợ, không đồng ý.
- Người đăng nhập bằng Google/email không đăng bài được.
- Meta duyệt khó hơn.

→ Làm nút **"Kết nối Facebook Page"** riêng trong trang Đăng bài. Người dùng đăng nhập bằng gì cũng kết nối được.

---

## 4. Thủ tục với Meta (phần mất thời gian nhất)

Quyền đăng bài lên Page **không dùng được ngay** cho mọi người. Phải qua 2 thủ tục:

### 4.1. Xác minh doanh nghiệp (Business Verification)

- Làm trong Meta Business Manager (business.facebook.com).
- Cần: giấy phép kinh doanh, tên + địa chỉ + SĐT công ty, xác minh domain.
- **Cần chốt (O1):** công ty nào đứng tên?

### 4.2. Duyệt app (App Review)

- Với mỗi quyền xin, phải viết giải thích + **quay video màn hình** toàn bộ luồng: đăng nhập → kết nối Page → đăng bài → bài hiện trên Page.
- Người duyệt của Meta phải tự vào app thử được (cần cấp tài khoản test).
- Mất từ vài ngày đến vài tuần. Bị từ chối thì sửa và nộp lại.

### Trước khi được duyệt thì sao?

App vẫn chạy được, nhưng **chỉ những người có vai trò trong app** (Admin/Developer/Tester) dùng được. Đủ để dev và test nội bộ.

### Các quyền cần xin

| Quyền | Để làm gì |
|---|---|
| `pages_show_list` | Lấy danh sách Page người dùng quản lý |
| `pages_read_engagement` | Đọc thông tin Page (thường bắt buộc đi kèm) |
| `pages_manage_posts` | Đăng / sửa / xoá bài |
| `business_management` | 🔍 Có thể cần nếu Page thuộc Business Manager |

---

## 5. Các vấn đề cần giải quyết

### Vấn đề 1: Token bị mất hiệu lực

**Token là gì:** "chìa khoá" Facebook cấp để 4KStudio được đăng bài thay người dùng.

**Cách lấy chìa khoá cho Page:**
```
Người dùng bấm "Kết nối Page"
  → nhận token ngắn hạn (hết hạn sau 1–2 giờ)
  → đổi sang token dài hạn (khoảng 60 ngày)
  → từ token dài hạn, lấy token của từng Page (không có hạn cố định)
```

**Nhưng token Page vẫn bị vô hiệu khi:**
- Người dùng đổi mật khẩu Facebook.
- Người dùng gỡ app hoặc thu hồi quyền.
- Người dùng không còn là quản trị viên Page.
- Facebook reset vì lý do bảo mật.

**Cần làm:**
- **Mã hoá token** khi lưu DB, không bao giờ ghi token ra log.
- Khi gọi API bị lỗi token (mã lỗi 190) → đánh dấu tài khoản "cần kết nối lại" → báo người dùng.
- Có nút **"Kết nối lại"**.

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
| Token hết hiệu lực | Báo "cần kết nối lại" |
| Thiếu quyền | Yêu cầu kết nối lại với đủ quyền |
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

**Cần chốt (P5):** một người kết nối tối đa bao nhiêu Page? Một video đăng nhiều Page cùng lúc được không?

---

## 6. Thiết kế sơ bộ

> Chỉ để thảo luận, sẽ chốt sau khi trả lời các câu hỏi trên.

### Luồng

```
1. Kết nối Page
   Người dùng bấm "Kết nối Facebook Page"
   → Facebook hỏi quyền Page → đồng ý
   → Backend lấy token dài hạn → lấy danh sách Page → người dùng chọn Page
   → Lưu Page + token (mã hoá)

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

**`social_accounts`**: các Page đã kết nối

| Cột | Ý nghĩa |
|---|---|
| `user_id` | Người dùng 4KStudio |
| `platform` | `facebook_page` / `instagram` |
| `remote_id`, `name`, `avatar_url` | ID, tên, ảnh của Page |
| `access_token_encrypted` | Token đã mã hoá |
| `token_status` | `active` / `needs_reconnect` / `revoked` |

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

> Token Page lưu theo `user_id` của 4KStudio, **không phụ thuộc Facebook ID lúc đăng nhập**. Vì vậy phần 2 có thể dùng Meta App riêng mà không ảnh hưởng phần 1.

---

## 7. Instagram (tuỳ chọn)

Nếu chốt P1 có Instagram:

- Chỉ tài khoản **Business hoặc Creator**. 🔍 Có 2 cách kết nối: qua Facebook Page đã liên kết, hoặc đăng nhập Instagram trực tiếp.
- Quyền: `instagram_basic`, `instagram_content_publish`, cũng phải qua duyệt app.
- Cách đăng: tạo "container" với **link video công khai** → Instagram tự tải → chờ xử lý xong → bấm publish.
  → Storage **bắt buộc** tạo được link công khai tạm thời.
- Có giới hạn số bài đăng qua API mỗi 24 giờ. 🔍
- **Không có hẹn giờ sẵn** → bắt buộc tự làm scheduler.

---

## 8. Checklist hoàn thành phần 2

- [ ] Chốt P1–P6, O1–O3
- [ ] Nộp xác minh doanh nghiệp (càng sớm càng tốt)
- [ ] Thử nghiệm tay ([03](03-thu-nghiem-va-lo-trinh.md#1-thử-nghiệm-tay-trước-khi-code))
- [ ] Backend: bảng `social_accounts`, luồng kết nối Page, mã hoá token
- [ ] Worker đăng bài + kiểm tra video + xử lý lỗi
- [ ] Đăng ngay → quay video → nộp App Review
- [ ] Hẹn giờ + trang `/publishing` thật
- [ ] Điều khoản sử dụng + chính sách bảo mật
