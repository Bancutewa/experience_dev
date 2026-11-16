# T16: Làm lại tab "Tạo bài đăng"

> Phụ thuộc: T15. Mockup: [`../dang-facebook-tao-bai-preview-lich-v3.png`](../dang-facebook-tao-bai-preview-lich-v3.png) (**bỏ qua** ô tag / chuyên mục trong mockup).
> Tham khảo Buffer (2026-11-16): preview bên phải soạn bài; bài trong hàng chờ có "Publish Now", sửa, ⋮.
> Mỗi task con xong → chạy verify → dừng cho user đọc diff.

## Bố cục chốt (user 2026-11-16)

- Giữ 3 tab: Liên kết | Tạo bài đăng | Lịch sử.
- Trái: form **chỉ có** Video, Fanpage, Nội dung, Thời điểm đăng (user 2026-11-16: bỏ ô Tiêu đề video).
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
| T16d | FE: khung Xem trước (cột phải, trên) | vitest + Chrome | ✅ `44767e29` |
| T16e | FE: danh sách Đã lên lịch có Đăng ngay / ⋮ | vitest + Chrome | ✅ `10715e8e` |
| T16f | FE: form tạo bài gọn (4 ô) | vitest + Chrome | ✅ |
| T16g | FE: đăng 1 video lên nhiều Fanpage | vitest + Chrome | ✅ `44767e29` |
| T16h | BE+FE: Xem trước phát video ngay (stream, không tải hết) | pytest + vitest + Chrome | T16h-1 ✅ `f11639a1` · T16h-2 ✅ `4de94a9f` |

### T16a — BE: Đăng ngay bài đã hẹn giờ
- `publish.py`: `publish_now(db, user, job_id)` dùng `_scheduled_job` (404 / 409 `job_not_scheduled` như sửa/huỷ) → `status = uploading`, `scheduled_at` giữ nguyên để lịch sử biết là bài hẹn → `start_job_background`.
- Credit đã giữ lúc hẹn → **không** báo giá lại.
- Chống bấm 2 lần / đụng scheduler: chuyển trạng thái bằng 1 câu `UPDATE ... WHERE status='scheduled'` (giống `claim_due_jobs`); 0 dòng → 409.
- **Đã làm (2026-11-16):** `publish.publish_now` + route `publish-now`; 4 test mới. Thêm route vào `openapi.json` + `docs/ops/facebook-publishing.md`.

### T16d — FE: Xem trước
- Component mới `PostPreview.tsx`: nhận Page (tên, avatar), ảnh bìa (`Cover`), tiêu đề, caption.
- Chỉ kiểu **Bảng tin** (user 2026-11-16: bỏ xem kiểu Reel): thẻ bài, caption 3 dòng + "Xem thêm", ảnh bìa (không tiêu đề). Nút thu gọn, nhớ bằng `localStorage` (try/catch).
- Thay khối `<details>` preview hiện có trong `PostForm`. Ảnh bìa + nút ▶ (user 2026-11-16): bấm mới tải video về (blob, như Studio) rồi phát. Render: `GET /api/projects/{id}/studio/operations/{op}/artifact`; video gốc: `source_media_url` của `GET /api/projects/{id}`. Tải hết file mới phát (chưa stream).
- Verify: vitest gõ caption → preview đổi; Chrome so mockup (desktop + mobile).
- **Đã làm (2026-11-16):** `PostPreview.tsx`; `PostForm` nhận `onDraftChange` (desktop: preview vẽ ở cột phải của `ScheduleTab`; mobile + sheet sửa bài: preview nằm trong form). "Xem thêm" chỉ hiện khi caption dài (ước lượng theo số ký tự / số dòng). 4 test mới, vitest publishing 51 pass, build pass, Chrome desktop đã xem.

### T16e — FE: Đã lên lịch
- Mỗi bài: nút **Đăng ngay** (gọi T16a, có xác nhận), ✏️ Sửa (giữ như cũ), ⋮: Nhân bản, Sao chép caption, Huỷ bài (giữ hộp xác nhận cũ).
- **Nhân bản** = điền sẵn form bên trái bằng dữ liệu bài đó (bài mới, báo giá mới khi đăng). Cơ chế điền sẵn để ở `ScheduleTab` (truyền `initial` vào `PostForm`) — T17 dùng lại.
- Verify: vitest từng nút; Đăng ngay xong → toast + bài rời danh sách.
- **Đã làm (2026-11-16):** `publishPublishJobNow` (`api/facebookIntegration.ts`); `RowMenu.tsx` (⋮ dùng chung, T17 dùng lại); mỗi bài: Đăng ngay (hộp xác nhận, báo dùng credit đã giữ) · Sửa · ⋮ Nhân bản / Sao chép caption (ẩn khi caption rỗng) / Huỷ bài. Đăng ngay xong → toast "đang đăng" + sang tab Lịch sử (như Đăng ngay ở form). `PostForm` nhận `initial` (Nhân bản: video, Page, caption; không lấy giờ). 4 test mới, vitest publishing 62 pass, build pass. Chrome (bài hẹn user tạo): menu ⋮, Sao chép caption (toast), Nhân bản (form + preview điền sẵn), hộp Đăng ngay (bấm Hủy, không đăng) đều đúng. Sửa sau khi xem: Nhân bản cuộn lên form (desktop); giờ trong hộp xác nhận / sheet sửa bỏ giây.

### T16f — FE: Form gọn
- Thứ tự: Video → Fanpage → Nội dung → Thời điểm đăng (Đăng ngay / Hẹn giờ). Không ô nào khác.
- **Đã bỏ ô Tiêu đề (cùng lúc T16d):** form không gửi `title` (tạo bài) và không sửa `title` (sửa bài); backend giữ nguyên trường `title` (gửi Facebook `""`).
- ~~Ghi chú 1080p dưới ô Video~~: bỏ (user 2026-11-16: không cần).
- Verify: vitest form chỉ có 4 ô, tạo / sửa bài gửi đúng dữ liệu; Chrome so mockup.
- **Đã làm (2026-11-16):** 4 ô đã gọn từ T16d/T16g (bỏ Tiêu đề, Fanpage chọn nhiều). Ghi chú 1080p đã thêm rồi bỏ theo user. Chỉ thêm 1 test kiểm 3 bước + chỉ 1 ô chữ (caption); vitest publishing 63 pass, build pass, Chrome desktop đã xem.

### T16g — FE: Nhiều Fanpage (user 2026-11-16, hướng A sau khi xem Buffer)
- Tham khảo Buffer: chọn nhiều kênh, mỗi kênh thành 1 bài riêng, 1 nút lên lịch chung. Hướng B (thêm Instagram / TikTok / YouTube…) để giai đoạn sau.
- Tạo bài mới: ô Fanpage thành danh sách checkbox (avatar + tên), mặc định tick Page đầu. Sửa bài hẹn giờ: vẫn chọn 1 Page.
- Đăng: mỗi Page 1 báo giá + 1 job (`createBillingQuote` → `createPublishJob`), lần lượt. Không đổi backend; phí tính riêng từng bài như cơ chế hiện có.
- 1 Page lỗi sau khi Page trước đã tạo: báo "Đã tạo bài cho: …" + lý do, bỏ tick các Page đã tạo (bấm lại không đăng trùng), làm mới danh sách bài.
- Xem trước: hiện Page đầu tiên được tick.
- **Đã làm (2026-11-16):** 3 test mới (2 Page → 2 báo giá + 2 job; Page thứ 2 lỗi; không tick Page → không bấm được), vitest publishing 54 pass, build pass, Chrome desktop đã xem.

### T16h — Phát video ngay trong Xem trước (user duyệt 2026-11-16)
- **Hiện tại (T16d):** bấm ▶ → tải cả file về trình duyệt (blob, có Bearer) rồi mới phát. File lớn chờ lâu.
- **Phát hiện (2026-11-16):** video project nằm trên S3/R2 (Main không chạy với `ASSET_STORAGE_BACKEND=local`). App đã có cơ chế link S3 ký sẵn ngắn hạn (TTL `ASSET_S3_SIGNED_URL_TTL_SECONDS`, mặc định 3600 s), trình duyệt stream + tua (Range) thẳng từ S3, không cần token app. **Không cần** `media-access` kiểu Tải xuống (cái đó dành cho file local).
  - Video gốc: `GET /api/projects/{id}` → `source_media_url` **đã là** link ký sẵn → gắn thẳng vào `<video src>`, không cần backend.
  - Bản render: `GET …/studio/operations/{op}/artifact` cần Bearer rồi mới 307 sang link ký → `<video>` không gọi được. Thiếu 1 endpoint trả link.
- **T16h-1 BE:** `GET /api/projects/{project_id}/studio/operations/{operation_id}/artifact-url` (JWT chủ project) → `{url, expires_in}`.
  - Chỉ op `render`, `done`, `artifact_path` là tham chiếu S3; dùng lại `resolve_reference(kind="render_output")` như endpoint `artifact`, trả `target.signed_url`.
  - Không phải chủ → 404 (như `get_owned_project`); chưa xong / không phải render / không phải S3 → 404.
  - pytest: chủ nhận link; user khác 404; op chưa xong 404. Thêm path vào `openapi.json`.
  - **Đã làm (2026-11-16):** logic ở `application/media_access.render_stream_url` (theo quy ước: router mỏng, đọc media qua `media_access`); lỗi `AppError("render_not_streamable")` → 404 `{code, message}`, message tiếng Anh (user 2026-11-16); router chỉ gọi + đổi lỗi; schema `StudioArtifactUrlResponse`; `tests/test_studio_artifact_url.py` 4 test (chủ nhận link, user khác 404, render chưa xong / render local → `render_not_streamable`); thêm path + schema vào `openapi.json`.
- **T16h-2 FE:** `PostPreview` → render: gọi `artifact-url`; video gốc: `getProject().source_media_url`; gắn thẳng `<video src>` (bỏ tải blob). Render cũ không có link S3 (404) → dùng lại cách tải blob hiện tại.
  - vitest: render dùng link từ API; video gốc dùng `source_media_url`; 404 → tải blob.
  - **Đã làm (2026-11-16):** `getStudioArtifactUrl` (`api/studio.ts`); `PostPreview` gắn link thẳng vào `<video>`, chỉ tải blob khi `render_not_streamable`; `<video>` lỗi (vd. link hết hạn) → về ảnh bìa + báo lỗi, ▶ lấy link mới. 4 test thay 2 test cũ, vitest publishing 58 pass, build pass. Chrome: cả render và video gốc đi thẳng tới S3 (`206 Partial Content`), không tải hết file.
- Lưu ý: link hết hạn sau TTL; dừng video quá lâu rồi tua có thể lỗi → bấm ▶ lại để lấy link mới.

## Xong khi
Tab khớp mockup v3 (không tag / chuyên mục) trên desktop + mobile; pytest Facebook, vitest publishing, `npm run build` pass; user duyệt.

**Kiểm tra cuối (2026-11-16):** pytest Facebook + `test_studio_artifact_url` + head migration: 218 pass. vitest publishing 63 pass, build pass. Chrome desktop: mọi task con. Chrome mobile (khung 390px): nút "Tạo bài đăng" → form toàn màn hình (chọn video, Fanpage chọn nhiều, Nội dung, Xem trước trong form phát được video, Thời điểm đăng, nút đăng ghim đáy). Chưa xem danh sách bài hẹn trên mobile (lúc kiểm tra không còn bài hẹn nào).
