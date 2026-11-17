# Phần 3: Tự động đăng bài lên Facebook

[← Phần 2: Liên kết](02-lien-ket-facebook.md) · [Tổng quan](README.md) · [Thử nghiệm & lộ trình →](04-thu-nghiem-va-lo-trinh.md)

## 1. Mục tiêu

Người dùng đã [liên kết Facebook](02-lien-ket-facebook.md), render xong video trong Studio → chọn Page → viết caption → bấm **"Đăng ngay"** hoặc **"Hẹn giờ"** → 4KStudio tự upload và đăng lên Page.

Hiện tại (2026-11-12): GĐ1 xong. Trang `/publishing` liên kết Facebook và hiện danh sách Page; **chưa đăng bài được**. Quyết định P1–P6: [T09](tasks/T09-chot-dang-bai.md).

---

## 2. Đăng được lên đâu?

| Đích | Được không | Lý do |
|---|---|---|
| Trang cá nhân (profile) | ❌ | Meta khoá từ 2018 |
| Group | ❌ | Meta khoá từ 2024 |
| **Facebook Page** mà người dùng là quản trị viên | ✅ | |
| Instagram tài khoản Business/Creator | ✅ | Xem [mục 7](#6-instagram-tuỳ-chọn) |

→ Người dùng chỉ có trang cá nhân, không có Page thì **không dùng được**. Cần ghi rõ trên UI.

**Đã chốt (P1, [T09](tasks/T09-chot-dang-bai.md)):** chỉ Facebook Page. Instagram để sau.

---

## 3. Thủ tục với Meta

Quyền đăng bài lên Page **chỉ dùng được cho người có vai trò trong app** (Admin/Developer/Tester) cho tới khi qua **xác minh doanh nghiệp + App Review**. Đủ để dev và test nội bộ. Các bước chi tiết: [01 §9](01-cai-dat-meta-app.md#9-trước-khi-mở-cho-người-dùng-thật-live).

Quyền cần: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management` (xem [01 §4](01-cai-dat-meta-app.md#4-cấu-hình-quyền-permissions)).

---

## 4. Các vấn đề cần giải quyết

### Vấn đề 1: Token bị mất hiệu lực

Lấy, lưu, mã hoá token Page và xử lý khi token hỏng: xem [02 §3](02-lien-ket-facebook.md#3-token). Với đăng bài, chỉ cần nhớ:
- Job đăng lỗi token (mã `190`) → **không thử lại**, đánh dấu Page `needs_reconnect`, báo người dùng liên kết lại.
- Bài hẹn giờ trên Page đó giữ trạng thái chờ, đăng lại được sau khi liên kết lại.

---

### Vấn đề 2: Video thường hay Reels?

Facebook có 2 kiểu đăng video, **API khác nhau**:

| | Video thường | Reels |
|---|---|---|
| API | `POST /{page-id}/videos` | `POST /{page-id}/video_reels` (3 bước: bắt đầu → upload → hoàn tất) |
| Tỉ lệ | Tuỳ ý | **9:16** (dọc) |
| Thời lượng | Dài được | 3–90 giây |
| Độ phân giải | Tuỳ | Tối thiểu 540×960, nên 1080×1920; 24–60 fps |

→ Có thể cần thêm **preset xuất "Reels 9:16"** trong Studio, và **kiểm tra video trước khi đăng** (sai thông số thì báo ngay, không đợi Facebook từ chối).

Nguồn: [Reels Publishing API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing).

**Đã chốt (P2, [T09](tasks/T09-chot-dang-bai.md)):** người dùng chọn Reels hoặc video thường; chọn Reels mà video không đạt chuẩn → 400.

---

### Vấn đề 3: Tải video lên Facebook

**Đã chốt ([T09](tasks/T09-chot-dang-bai.md)):**
- Upload trực tiếp từ storage (resumable khi file lớn), không dùng `file_url`.
- Nguồn video: **cả 2**: video đã render trong 4KStudio **và** file người dùng chọn từ máy.

#### 3.1. Video đang nằm ở đâu (đọc từ code, 2026-11-12)

- Mọi file của 4KStudio nằm trong **kho kiểu S3** (`get_asset_storage()`, cấu hình `ASSET_S3_*`). Dev đang trỏ vào kho chạy trên máy (`ASSET_S3_ENDPOINT=http://localhost`). Không cố định là R2.
- Server **không đọc được file trên máy người dùng**. Muốn đăng file từ máy thì trình duyệt phải upload lên kho trước, như luồng "Tải video lên" đang có.
- Hiện **chưa có code đăng video lên nền tảng nào**. `app/uploader/base.py` chỉ là interface trống ("Phase 5"), chưa có connector nào. Các file có chữ "youtube" đều là phần **tải về**.

**Nguồn 1: video đã render**
- Studio: mỗi lần render là 1 dòng `StudioOperation` với `node="render"`, `status="done"`. Video nằm ở `artifact_path = "s3:asset:{id}"`, tức 1 dòng `Asset` loại `render_output`. File `api/projects_studio.py` đang trả video render theo đúng cách này.
- (`Output.video_path` là của workflow highlight/localize cũ, không tạo mới được nữa → không dùng.)
- ~~Đọc ra file tạm bằng `materialized_media(...)`~~. Từ [T20](tasks/T20-stream-r2-len-facebook.md): đọc thẳng từng đoạn 64 MB từ kho (`AssetStorage.read_range`, S3 `GET` có `Range`) rồi gửi lên Facebook, không ghi ổ cứng.

**Nguồn 2: file chọn từ máy**
- Luồng upload hiện có (`POST /api/uploads` → ký URL từng phần → `/complete`, file `application/direct_upload.py`):
  - Trình duyệt upload thẳng lên kho theo từng phần (multipart). Main chỉ mở phiên và ký URL.
  - Luồng này **luôn tạo 1 Studio project** (`workflow_type="manual"`), **thu credit `source_intake`**, kiểm tra giới hạn dung lượng / thời lượng theo gói, rồi chạy ffprobe lấy thời lượng.
- **Đã chốt (U1 = a, [T09](tasks/T09-chot-dang-bai.md)):** dùng nguyên luồng có sẵn. File từ máy thành 1 Studio project như hiện nay (thu `source_intake`, giới hạn theo gói y như cũ). Lúc đăng thì lấy file nguồn của project đó (`Asset` loại `source`, `SqlAssetRepository.find_source`). Không viết code upload mới.

→ Cả 2 nguồn đều là **1 dòng `Asset`** trong kho, nên job đăng chỉ cần trỏ tới `asset_id`.

#### 3.2. Gửi lên Facebook (theo tài liệu Meta, API v27.0)

Cả 2 kiểu đều theo nhịp: **tạo phiên → gửi byte (đứt thì gửi tiếp từ offset) → công bố → hỏi trạng thái**.

**Reels** ([Reels Publishing API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing)). Dùng **Page token**.

1. `POST graph.facebook.com/{page-id}/video_reels`, tham số `upload_phase=start` → nhận `video_id`.
2. `POST rupload.facebook.com/video-upload/{video-id}`:
   - Header: `Authorization: OAuth {page-token}`, `offset`, `file_size`.
   - Body: byte của file (`application/octet-stream`).
3. Bị đứt: `GET /{video-id}?fields=status` → lấy `uploading_phase.bytes_transfered` → gửi lại bước 2 với `offset` bằng số đó. Vẫn hỏng thì làm lại từ bước 1.
4. `POST /{page-id}/video_reels`, tham số `video_id`, `upload_phase=finish`, `video_state=PUBLISHED`, `description` (caption).
5. Hỏi `GET /{video-id}?fields=status` tới khi xong:
   - `video_status`: `ready` / `error` / `upload_failed` / `expired`.
   - `publishing_phase.publish_status`: `published` / `error`.
   - Lý do lỗi nằm ở `processing_phase.error`.
   - Lưu ý: tài liệu ghi `completed` nhưng ví dụ lại là `complete`, nên chấp nhận cả 2.
6. Giới hạn: **30 Reels đăng qua API / Page / 24 giờ**.

**Video thường** ([Page Videos reference](https://developers.facebook.com/docs/graph-api/reference/page/videos/)). Upload chia phần trên chính `/{page-id}/videos`, **chỉ dùng Page token**. Tất cả gửi tới `graph-video.facebook.com/{page-id}/videos`:

1. `upload_phase=start`, `file_size` → nhận `upload_session_id`, `video_id`, `start_offset`, `end_offset` của phần đầu.
2. `upload_phase=transfer`, `upload_session_id`, `start_offset`, file `video_file_chunk` (byte `[start, end)`) → Facebook trả offset phần kế. Lặp tới khi `start_offset == end_offset`. Đứt mạng thì gửi lại đúng phần đó.
3. `upload_phase=finish`, `upload_session_id`, `title`, `description` → `{"success": true}`.
4. Hỏi trạng thái `GET /{video_id}?fields=status,permalink_url` như Reels.

> **Đã thử và bỏ (2026-11-12):** cách trong guide [Publish video](https://developers.facebook.com/docs/video-api/guides/publishing): upload bằng Resumable Upload API (`/{app-id}/uploads`, User token) rồi công bố bằng `fbuploader_video_file_chunk=<h>`. Facebook nhận đủ file nhưng bước công bố luôn lỗi `390` / subcode `1363030` ("Video Upload Time Out"), cả trên `graph-video.` lẫn `graph.`. Cách chia phần ở trên đăng thành công ngay lần đầu (Facebook chia phần 1 MB, ~30 giây xử lý cho video 2 phút 41 giây).

**Chuẩn Reels (P2, 400):** kiểm tra **trước bước 1** bằng ffprobe trên file. Đã có sẵn: `direct_upload` đang dùng ffprobe để lấy thời lượng.

#### 3.3. Chạy ở đâu

Không chạy trong request HTTP được: file có thể vài trăm MB, Facebook còn xử lý thêm vài phút, request sẽ timeout.

**Đã chốt (U2, [T09](tasks/T09-chot-dang-bai.md)):** chạy **thread nền trong Main**, theo mẫu có sẵn của tải video hàng loạt (`services/download/batch.py`):
- `start_batch_background()` mở 1 daemon thread để làm việc.
- Khi Main khởi động lại, `recover_orphaned_batches()` **không chạy lại** việc dở. Thread chết theo process, nên mọi batch còn `queued`/`running` bị **đánh lỗi và hoàn credit đang giữ**. ROI preview cũng vậy (`recover_orphaned_roi_preview_charges`).

Lý do không dùng worker RabbitMQ: các worker đó dành cho việc nặng GPU/CPU (whisper, render…). Đăng bài chỉ là đọc file rồi gửi đi. Đưa vào worker phải thêm `JWT_SECRET` và một hàng đợi mới.

Đánh đổi: Main restart giữa lúc đăng thì job đó thành `failed` và được hoàn credit, người dùng bấm đăng lại. Trường hợp cần chốt (Q4 ở [T10](tasks/T10-be-dang-ngay.md)): Facebook có thể đã nhận và đăng xong ngay trước lúc restart.

#### 3.4. Từng bước của 1 job

```
POST /api/publishing/jobs {video, page, post_type, caption}
  ├─ Kiểm tra: video thuộc user, Page thuộc user + active
  ├─ post_type=reel → ffprobe; không đạt chuẩn → 400
  ├─ Giữ credit từ quote (billing key đăng bài, P4)
  ├─ Tạo publish_jobs (status=uploading) → trả 201 ngay
  └─ Mở thread nền
        ├─ Gửi lên Facebook theo §3.2, mỗi đoạn đọc thẳng từ kho (read_range, T20), không file tạm
        │  (đứt → đọc lại + gửi lại đúng đoạn đó)
        ├─ status=processing → hỏi trạng thái định kỳ
        ├─ Xong → published + remote_post_id / permalink → trừ credit
        └─ Lỗi → failed + lý do → hoàn credit → gửi email (P6)
           (lỗi token/quyền → mark_needs_reconnect, không thử lại)
```

---

### Vấn đề 4: Hẹn giờ đăng

| Cách | Ưu | Nhược |
|---|---|---|
| a. Dùng hẹn giờ của Facebook | Không cần tự làm; bài hiện "đã lên lịch" trên Page | Giới hạn khoảng thời gian hẹn 🔍; Instagram không có tính năng này |
| b. Tự làm: lưu lịch trong DB, đến giờ worker tự đăng | Dùng chung cho mọi nền tảng sau này (IG, TikTok, YouTube); tự retry được | Phải tự vận hành; video lớn có thể đăng trễ vài phút |

**Đã chốt (P3, [T09](tasks/T09-chot-dang-bai.md)):** (b) tự làm scheduler.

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

**Đã chốt (P6, [T09](tasks/T09-chot-dang-bai.md)):** trong app (trạng thái + lý do lỗi trên `/publishing`) + email khi đăng lỗi. Chuông thông báo để sau.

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

**Đã chốt (P4, [T09](tasks/T09-chot-dang-bai.md)):** thêm 1 billing key cho đăng bài, giữ / trừ / hoàn y như các thao tác khác đang dùng billing key. Giá admin đặt.

**Đã chốt (P5, [T09](tasks/T09-chot-dang-bai.md)):** mỗi lần đăng 1 video lên 1 Page. (Liên kết nhiều Page: xem K1–K3 ở [02](02-lien-ket-facebook.md#6-cần-chốt).)

---

## 5. Thiết kế sơ bộ

> P1–P6 đã chốt ở [T09](tasks/T09-chot-dang-bai.md). Chi tiết làm ở T10 (đăng ngay) và T12 (hẹn giờ).

### Luồng

```
1. Liên kết Facebook: xem [02 §2](02-lien-ket-facebook.md#2-luồng)

2. Tạo bài đăng
   Người dùng chọn video (đã render hoặc từ máy, §3.1) + Page + caption + giờ đăng
   → Backend tạo "publish job", giữ trước credit

3. Đăng (chi tiết: Vấn đề 3, §3.2–3.4)
   Đăng ngay / đến giờ → chạy job bằng thread nền trong Main (U2)
   → Upload video lên Facebook
   → Hỏi trạng thái cho tới khi đăng xong
   → Cập nhật job (thành công / lỗi), trừ hoặc hoàn credit
```

### Bảng dữ liệu

**`social_accounts`**: các Page đã liên kết. Định nghĩa ở [02 §5](02-lien-ket-facebook.md#5-dữ-liệu).

**`publish_jobs`**: các bài đăng

| Cột | Ý nghĩa |
|---|---|
| `user_id`, `social_account_id` | Ai đăng, đăng lên Page nào |
| `project_id`, `asset_id` | Video đem đăng: render của Studio (nguồn 1) hoặc file nguồn của project (nguồn 2, U1). Chi tiết cột: [T10 §2](tasks/T10-be-dang-ngay.md#2-dữ-liệu) |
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

- [x] Chốt P1–P6 ([T09](tasks/T09-chot-dang-bai.md))
- [ ] Chốt O1–O3
- [ ] Nộp xác minh doanh nghiệp (càng sớm càng tốt)
- [x] Thử nghiệm tay ([04](04-thu-nghiem-va-lo-trinh.md#1-thử-nghiệm-tay-trước-khi-code))
- [x] Xong [phần 2: liên kết](02-lien-ket-facebook.md#8-checklist-phần-2)
- [x] Bảng `publish_jobs` (T10)
- [x] Chốt U1 (file từ máy dùng luồng upload có sẵn), U2 (thread trong Main): [Vấn đề 3](#vấn-đề-3-tải-video-lên-facebook)
- [x] Đăng bài + kiểm tra video + xử lý lỗi (T10)
- [x] Đăng ngay trên `/publishing` (T11)
- [ ] Hẹn giờ (T12)
- [ ] Làm lại giao diện (T13)
- [ ] Kiểm thử toàn bộ → quay video → nộp App Review (T14, cuối cùng)
- [ ] Điều khoản sử dụng + chính sách bảo mật
