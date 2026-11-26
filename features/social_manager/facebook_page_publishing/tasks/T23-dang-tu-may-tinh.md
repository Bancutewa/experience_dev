# T23: Đăng video từ máy tính, không tạo project

> Yêu cầu user 2026-11-18. Phụ thuộc: T22 (luồng đăng `file_url` / chia phần). Thay nút "Tải từ máy tính" đang mở `AddSourceModal` (tạo project, tính phí upload theo MB).

## Đã chốt (user 2026-11-18)
- Bấm "Tải lên từ máy tính" trong form đăng bài → mở chọn file ngay. Không dùng `AddSourceModal`, không tạo project.
- Bấm Đăng → trình duyệt upload thẳng lên R2 (không qua BE) → BE nhận **key** của file (không nhận link từ client), tự ký link và chạy luồng đăng cũ (T20–T22): `< 1 GiB` `file_url`, `≥ 1 GiB` chia phần, recovery giữ nguyên.
- Chỉ tính **phí đăng bài**, không tính phí upload.
- ~~Upload chia phần như modal upload source (3 endpoint)~~ → **đổi (user 2026-11-18): 1 endpoint, upload 1 lần** (`presign_put`): ít code nhất; rớt mạng thì tải lại từ đầu, tối đa 5 GiB / 1 request. Không dùng lại service `direct_upload.py`: service này gắn chặt với `Project` (tạo project, lưu phiên trong `project.source_metadata`, phí `upload_billing`, chạy pipeline).
- Tự xoá file sau **24 h**, cách làm giống dọn file của Download (`retention.py`): hàm dọn chạy định kỳ. Số giờ đặt trong env + `config.py`.
- Bài đang hẹn giờ / đang đăng thì không xoá file.

## Ghi chú khi thảo luận
- File của trang Download (`destination: library`, `project_id: null`) nằm trên **ổ đĩa Main** (`downloads_dir`), không phải R2. Chỉ tải vào project mới thành object R2 + `Asset`, và `Asset.project_id` bắt buộc. Vì vậy video đăng từ máy tính lưu key trực tiếp trên `publish_jobs`, không tạo `Asset`.
- Không dùng chung `DOWNLOAD_RETENTION_HOURS`: biến đó lo file Download trên đĩa (và cache nguồn URL), `0` = giữ mãi. Dùng chung thì muốn giữ Download lâu hơn sẽ kéo file đăng bài nằm lâu trên R2 theo.

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T23a | BE: endpoint upload + tạo bài bằng `video_key` | pytest | ✅ `614f3252` |
| T23b | BE: dọn file sau N giờ | pytest | ✅ `cc34b02d` |
| T23c | FE: chọn file, upload khi bấm Đăng | vitest + thử tay | ✅ `54f2fea3` |
| T23d | Tài liệu | — | ✅ |

### T23a: BE upload + tạo bài
**Endpoint upload** (router `integrations_facebook.py`, không project / phí / pipeline):
- `POST /publishing/uploads` `{filename, size_bytes}`: kiểm đuôi file + giới hạn theo gói (`resolve_source_entitlement`) và 5 GiB; cấp key `publish-uploads/{user_id}/{uuid}.{ext}`; trả `{storage_key, url}` (`presign_put`). Trình duyệt `PUT` file lên `url`.

**Tạo bài:**
- Body tạo bài thêm `video_key`, dùng thay `project_id`. Phải có đúng 1 trong 2, sai thì `422`.
- BE kiểm key thuộc người gọi, `head(key)` lấy kích thước. Không có object → `video_not_found` (mã sẵn có).
- `publish_jobs` thêm `video_key` (String, null), `video_size_bytes` (BigInteger, null), gộp vào migration `202611110000` (nhánh chưa vào `develop`).

**`run_job`:**
- Job không có `asset_id` thì đọc `video_key` + `video_size_bytes`.
- Chạy cùng `_upload_and_publish`. Hàm này chỉ cần thêm cặp `(storage_key, size)` thay cho `asset`.
- Ngưỡng 1 GiB, `file_url`, chia phần, recovery T21/T22 giữ nguyên.

**Sửa bài hẹn giờ / Nhân bản / Thử lại:** copy `video_key`. File đã bị dọn (quá 24 h sau khi bài cũ kết thúc) → `video_not_found`.

### T23b: BE dọn file
- Biến mới `PUBLISH_UPLOAD_RETENTION_HOURS` (mặc định `24`, `0` = tắt), khai trong `config.py` cạnh `download_retention_hours` và trong `.env.example`.
- `purge_publish_uploads()`: `list_objects("publish-uploads/")`, với mỗi object:
  - còn job `scheduled` / `uploading` / `processing` dùng key → giữ;
  - ngược lại, xoá khi đã quá N giờ tính từ mốc muộn nhất trong 2 mốc sau:
    - `LastModified` của object (lúc tải lên);
    - `updated_at` của job kết thúc cuối cùng dùng key đó.
  - Mốc `LastModified` lo luôn file mồ côi (upload xong nhưng tạo bài lỗi: hết credit, Page mất quyền…).
- Chạy trong vòng `start_publish_scheduler` có sẵn, mỗi `PUBLISH_UPLOAD_RETENTION_INTERVAL_SECONDS` (mặc định 3600, tối thiểu 60, như Download).
- Test:
  - giữ file khi còn bài hẹn giờ;
  - xoá sau N giờ khi mọi job đã xong;
  - giữ khi một job vừa xong chưa đủ N giờ;
  - xoá file mồ côi;
  - `0` → không xoá.

### T23c: FE
- **"Tải lên từ máy tính"** (`PostForm`, `VideoPicker`): mở `<input type="file" accept="video/*">` ngay. Bỏ `AddSourceModal` khỏi form đăng bài, modal vẫn giữ cho Studio.
- **Chọn file:** form hiện tên + dung lượng, xem trước bằng `URL.createObjectURL`.
- **Bấm Đăng:**
  - `POST /publishing/uploads`;
  - 1 XHR `PUT` file lên `url`, hiện % tải lên (`upload.onprogress`);
  - tạo bài với `video_key`.
  - Chọn nhiều Page: upload 1 lần, các job dùng chung key.
- **Lỗi upload:** hiện lỗi, giữ file đã chọn để bấm lại. Chuỗi hiển thị qua `t()`.
- **Lịch sử:** bài không có project hiện tên file (chờ chốt câu 3).

### T23d: Tài liệu
- `tool-reup-video/docs/ops/facebook-publishing.md`: luồng mới, prefix `publish-uploads/`, biến env.
- `docs/deploy/main.en.md`: dòng retention.
- File này + `README.md`.

## Đã chốt thêm (user 2026-11-18)
1. Biến riêng `PUBLISH_UPLOAD_RETENTION_HOURS` (mặc định 24).
2. Chu kỳ dọn mặc định 1 giờ, chỉnh bằng env như Download (`PUBLISH_UPLOAD_RETENTION_INTERVAL_SECONDS`, như `DOWNLOAD_RETENTION_INTERVAL_SECONDS`), không thêm gì khác.
3. Thêm cột `video_name` (tên file gốc) để Lịch sử hiển thị.

## Kết quả T23a (2026-11-18)
- `publish_jobs` thêm `video_key`, `video_size_bytes`, `video_name` (gộp `202611110000`; DB dev thêm cột bằng `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`, vẫn ở head `202611110000`).
- `POST /api/publishing/uploads` `{filename, size_bytes}` → `{storage_key, url}` (1 link `PUT`, `presign_put`). Lúc đầu làm 3 endpoint chia phần (`/uploads`, `/parts`, `/complete`), user đổi sang 1 endpoint.
- Link `PUT` ký trước khi biết kích thước thật → kích thước kiểm lại lúc tạo bài: `head(key)` + giới hạn gói và 5 GiB (`source_file_too_large` 413).
- Tạo / sửa bài: đúng 1 trong `project_id` / `video_key`, sai → `422 invalid_video`; key người khác / không có object → `404 video_not_found`. Đổi qua lại giữa video upload và video project thì xoá trường của bên kia.
- `run_job` / recovery đọc video qua `_job_video` (upload: kho mặc định `get_asset_storage()`; project: asset như cũ), rồi `_upload_and_publish` như T20–T22.
- `job_json` thêm `video_key`, `video_name` (cho Nhân bản / Thử lại ở FE).
- Test (`test_facebook_publish.py`, 9 test mới): link `PUT` đúng thư mục; đuôi file lạ 400, ≥ 5 GiB 413, quá gói 413; đăng video upload (chia phần + `file_url`), không project, settle credit; thiếu / thừa video 422; key người khác / thiếu object 404; sửa bài hẹn giờ đổi qua lại; restart không gửi lại `file_url`.
- pytest nhóm facebook / publishing / social / migration / s3 / direct upload: 363 passed, 1 failed `test_social_models.py::test_one_facebook_connection_per_user` (test cũ, lỗi từ T19a, không liên quan).

## Xong khi
pytest + vitest pass; thử tay ở dev: chọn file ≥ 1 GiB → đăng lên Page (dev MinIO `localhost` chỉ chạy được nhánh chia phần); file bị xoá sau N giờ. User duyệt.

## Kết quả T23b (2026-11-18)
- `config.py` + `backend/.env.example` + `.env.docker.example`: `PUBLISH_UPLOAD_RETENTION_HOURS=24` (`0` = giữ), `PUBLISH_UPLOAD_RETENTION_INTERVAL_SECONDS=3600` (tối thiểu 60), cùng cách khai với `DOWNLOAD_RETENTION_*`.
- `publish.py`:
  - `purge_publish_uploads(db, now=None)`: `list_objects("publish-uploads/")`, chỉ xét object có `LastModified` ≤ mốc (now − N giờ); 1 query lấy các job dùng các key đó; giữ key nếu còn job `scheduled` / `uploading` / `processing` hoặc job có `updated_at` > mốc; còn lại `delete`. Không đụng `video_key` trên job (Thử lại / Nhân bản sau đó → `video_not_found`).
  - `purge_publish_uploads_once()`: bọc lỗi + log, không làm sập thread.
  - Vòng `start_publish_scheduler`: chạy purge lượt đầu lúc khởi động, sau đó mỗi `PUBLISH_UPLOAD_RETENTION_INTERVAL_SECONDS`.
- `tests/fakes/object_storage.py`: thêm `list_objects` (mtime thay `LastModified`).
- Test (3): 1 lần dọn xoá file mồ côi > 24 h + file mà mọi bài đã xong > 24 h (2 bài cùng file); giữ file mới upload, file có bài vừa `failed` 1 h, file có bài `scheduled` / `uploading`, và object ngoài `publish-uploads/`; `0` giờ không xoá; lỗi không ném ra.
- pytest nhóm facebook / publishing / social / config / retention / s3 / direct upload: 468 passed, 1 failed (test cũ T19a như trên).

## Kết quả T23c (2026-11-18)
- `api/facebookIntegration.ts`: `PublishJobDto` thêm `video_key`, `video_name`; `PublishVideoFields` (project hoặc `video_key` + `video_name`) dùng cho tạo bài; `UpdatePublishJobBody` thêm `video_key` / `video_name`; `beginPublishUpload`; `putPublishVideo` (1 XHR `PUT`, % từ `upload.onprogress`).
- `PostForm.tsx`:
  - "Tải video từ máy" (cả nút trong `VideoPicker`) mở `<input type="file" accept="video/*">` ngay. Bỏ `AddSourceModal` khỏi form đăng bài (Studio vẫn dùng).
  - Chọn file: thẻ hiện tên + dung lượng, không có chọn phiên bản; chọn project thì bỏ file và ngược lại.
  - Bấm Đăng: `beginPublishUpload` → `putPublishVideo` (nút hiện "Đang tải video lên… N%") → tạo bài với `video_key` + `video_name` cho từng Page. Upload 1 lần; key giữ trong form nên bấm lại sau lỗi tạo bài không tải lại.
  - Lỗi: `PUT` lỗi → "Tải video lên không thành công…", giữ file để bấm lại; `invalid_upload`, `source_file_too_large` có câu riêng.
  - Sửa bài hẹn giờ / Nhân bản bài có `video_key`: form nhận lại video đó (thẻ "Video đã tải lên từ máy").
- `PostPreview.tsx`: file chọn từ máy phát ngay bằng `URL.createObjectURL` (thu hồi khi đổi video).
- `HistoryTab.tsx` / `ScheduleTab.tsx`: hiện tên file (`VideoName`) cho bài từ máy; Thử lại / Nhân bản chạy cả với bài có `video_key` (`hasVideo`, `videoOf` trong `publishingShared.ts`).
- i18n vi / en: `uploadingVideo`, `localVideoMeta`, `localVideoUploaded`, `errors.invalid_upload`, `errors.source_file_too_large`, `errors.upload_failed`.
- CORS: bucket đã có rule `PUT` + `AllowedHeaders: *` của modal upload (`docs/ops/s3-storage.md`), không cần thêm.
- Test (`PublishTabs.test.tsx`, thay test cũ của `AddSourceModal`): nút mở hộp chọn file, không tạo project; đăng file → upload 1 lần, hiện %, tạo bài cho 2 Page với `video_key`; `PUT` lỗi → báo, không tạo bài, giữ file; file quá dung lượng → báo, không `PUT`; chọn project sau file → bỏ file; Thử lại bài từ máy gửi đúng `video_key` + hiện tên file.
- vitest `src/features/publishing`: 79 passed. `tsc -p tsconfig.app.json`: sạch.
- Thử tay ở dev: chưa làm. Dev MinIO `localhost` → video < 1 GiB đi `file_url` sẽ lỗi `389`; muốn thấy chạy hết phải dùng file ≥ 1 GiB (đi chia phần).
- **Bỏ "Nhân bản"** (user 2026-11-18: không cần tính năng này): xoá mục "Nhân bản" trong menu ⋮ của tab Lịch sử và tab Hẹn giờ, xoá key i18n `duplicate`. Giữ "Sửa & đăng lại" của bài lỗi (dùng chung cơ chế điền form `copyRequest` / `initial`). Test: menu bài hẹn chỉ còn "Sao chép nội dung" + "Huỷ bài"; menu bài đã đăng chỉ còn "Sao chép liên kết". vitest publishing: 79 passed.
- **Thumbnail ở form** (user 2026-11-18): thẻ video + khung xem trước hiện khung hình đầu của file chọn từ máy (`LocalThumb`, `URL.createObjectURL`, `#t=0.1`), chưa upload gì.
- **Thumbnail ở Lịch sử / Hẹn giờ** (user 2026-11-18, theo spec của user): BE `job_json` thêm `video_url` = `presign_get(video_key, ASSET_S3_SIGNED_URL_TTL_SECONDS)` cho bài có `video_key`, `null` cho bài từ project. FE `PublishJobDto.video_url`; thẻ bài: có `cover` project → `<img>`; không có nhưng có `video_url` → `<video preload="metadata" src="…#t=0.1">`; không có cả hai → `ImageOff`. Form giữ nguyên `LocalThumb`. Test: pytest `video_url` có với bài từ máy, `null` với bài project (77 passed); vitest thẻ Lịch sử + Hẹn giờ (80 passed).
- **`onError` cho thumbnail danh sách** (user 2026-11-18): `PostThumb` (`VideoPicker.tsx`) gộp 3 nhánh ảnh bìa project / khung hình `video_url` / icon của tab Lịch sử + Hẹn giờ; ảnh hoặc video tải lỗi → icon `ImageOff`. Kiểm bằng Chrome trước đó: thẻ trống ở dev là do dữ liệu thiếu, không phải link hết hạn (project 39 không có object nào trên bucket R2 hiện tại, `NoSuchKey`; 26 bài cũ có `project_id = null` vì project đã bị xoá). vitest publishing: 81 passed.

## Kết quả T23d (2026-11-18)
- `tool-reup-video/docs/ops/facebook-publishing.md` (mục Đăng bài): luồng video từ máy (`/uploads` → `PUT` → tạo bài bằng `video_key`), mã lỗi, `video_url`, tự xoá `publish-uploads/` + 2 biến env.
- `tool-reup-video/docs/deploy/main.en.md`: thêm `PUBLISH_UPLOAD_RETENTION_*` vào bảng env (Retention) và dòng dọn dữ liệu.
- `docs/api/openapi.json` **chưa xuất lại**: `scripts.export_openapi` trên máy Windows dev ra diff ~6.700 dòng (đổi thứ tự / môi trường), nên hoàn lại. Xuất lại trên môi trường chuẩn khi cần.

