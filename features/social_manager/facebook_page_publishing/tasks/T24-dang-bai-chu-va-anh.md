# T24: Đăng bài chỉ có chữ hoặc kèm ảnh lên Facebook Page

> Yêu cầu user 2026-11-18: đăng post lên Page: chỉ chữ, 1 ảnh, nhiều ảnh.
> Phụ thuộc: T23 (upload từ máy thẳng lên R2 `publish-uploads/` + tự xoá sau 24 h).
> Trạng thái: ⏸ chốt xong kế hoạch, chờ user bảo làm T24a. Còn 1 ca cần thử (mục 5).

---

## 1. Đã thử (user 2026-11-18, Graph API Explorer, v27.0, Page `1367635529773892`)

Một endpoint cho cả 3 loại: **`POST /{page-id}/feed`**. Ảnh tải trước bằng `POST /{page-id}/photos` với `published=false` để lấy `media_fbid`.

| Ca | Gọi | Kết quả |
|---|---|---|
| Chỉ chữ | `/feed` `message` | `{"id"}` ✅ |
| 1 ảnh | `/feed` `message` + `attached_media=[{"media_fbid":"122096890383557208"}]` | `{"id": "1367635529773892_122096902515557208", "post_supports_client_mutation_id": true}` ✅ |
| Nhiều ảnh | `/feed` `message` + `attached_media` 2 phần tử | `{"id": "1367635529773892_122096889027557208", …}` ✅ |

- Token chỉ có `pages_show_list`, `pages_read_engagement`, `pages_manage_posts` (+ `business_management`, `public_profile`) → **không xin thêm quyền, không App Review lại** (app đã xin đúng 3 quyền, `link.py` `REQUIRED_PERMISSIONS`).
- `post_supports_client_mutation_id`: trường thêm, bỏ qua; chỉ lấy `id`.

Docs (đọc 2026-11-18, bản mới nhất v27.0 ra 2026-11-04):
- [Page › Feed](https://developers.facebook.com/docs/graph-api/reference/page/feed/): `POST /v27.0/{page-id}/feed`, cần `link` hoặc `message`, trả `{"id"}`.
- [Page › Photos](https://developers.facebook.com/docs/graph-api/reference/page/photos/): `url` ("a photo that is already uploaded to the Internet") hoặc file multipart; `published=false` giữ ảnh "for about 24 hours"; nhiều ảnh → `/feed` + `attached_media`; ảnh `.jpeg .bmp .png .gif .tiff`, tối đa 4 MB (PNG 1 MB).
- [Pages API › Posts](https://developers.facebook.com/docs/pages-api/posts): bài chữ = `/feed` + `message`.
- Docs không ghi số ảnh tối đa trong 1 bài.
- Cỡ ảnh (bảng Photo Specifications, mục Tạo): "File không được vượt quá 4MB." / "Đối với file .png, file không được vượt quá 1MB." / "Nếu không, hình ảnh có thể bị bể hình." → cảnh báo chất lượng, không phải giới hạn API → app không chặn (user 2026-11-18).

## 2. Đã chốt (user 2026-11-18)
1. **Một luồng `/feed` cho mọi post**: 0 ảnh = chỉ `message`; 1 hay nhiều ảnh = `message` + `attached_media`. Không đi `/photos` với `published=true` cho bài 1 ảnh.
2. **Hẹn giờ dùng chung scheduler của app** (T12) như video, không dùng `scheduled_publish_time` của Facebook. Giữ / trừ / hoàn credit như cũ.
3. **Thêm cột `post_type`**: `video` | `post`. Bài cũ = `video`.
4. **Ảnh tải từ máy lên R2 chung thư mục `publish-uploads/` của T23** (dùng lại `POST /api/publishing/uploads` + `PUT` thẳng), tự xoá sau 24 h như video. Gửi cho Facebook bằng **`url` = link ký R2** (`presign_get`): dev đã chạy R2 test nên Facebook tải được.
5. **Không làm recovery riêng cho post.**
6. **Giao diện:** nút chuyển ở đầu form **`[ Bài viết ] | [ Video/Reels ]`**.
7. **Không giới hạn số ảnh** trong 1 bài (docs không ghi tối đa).
8. **Phí:** dùng chung key `facebook.publish` như video, không thêm key giá.
9. **Có trường `link`** (tuỳ chọn) cho bài viết: chỉ thêm 1 trường gửi kèm `/feed`.

## 3. Thiết kế

**BE**
- `graph.py`: `page_photo_unpublished(page_id, token, *, url) -> media_fbid` (`POST /{page}/photos` `url` + `published=false`); `page_feed_post(page_id, token, *, message, link, media_fbids) -> post_id` (`POST /{page}/feed`, `link` khi có, `attached_media` khi có ảnh); permalink lấy bằng `GET /{post-id}?fields=permalink_url`.
- `publish_jobs`: `post_type` (String, not null, default `video`), `image_keys` (JSON list key trong `publish-uploads/{user}/`), `link` (String, null). Gộp migration `202611110000`.
- `/uploads`: nhận thêm đuôi ảnh (`.jpg .jpeg .png .gif .bmp .tiff`), giới hạn dung lượng ảnh theo docs Facebook (4 MB, PNG 1 MB).
- Tạo bài `post_type=post`: `caption` + `link` (tuỳ chọn) + `image_keys` (0..N, không giới hạn số, mỗi key kiểm thuộc người gọi + `head`). Phải có ít nhất chữ hoặc link (docs `/feed`: cần `link` hoặc `message`); bài chỉ ảnh không chữ tuỳ kết quả thử ở mục 5.
- `run_job` nhánh `post`: mỗi ảnh `page_photo_unpublished(url=presign_get(key))` → `page_feed_post` → permalink → `published` + settle. Lỗi Facebook → `failed` + hoàn credit (đường lỗi sẵn có). Không `processing`.
- Dọn file T23b: tính cả key trong `image_keys` là "đang được dùng" như `video_key`.
- Khởi động lại (điểm 5, không làm gì thêm): recovery sẵn có chạy lại mọi job `uploading` → job post chạy lại từ đầu; nếu Main tắt sau khi Facebook đã nhận `/feed` thì có thể ra 2 bài (chấp nhận).

**FE**
- Đầu form: nút chuyển **`[ Bài viết ] | [ Video/Reels ]`**. Video/Reels = form như nay. Bài viết = nội dung + link (tuỳ chọn) + 0..N ảnh chọn từ máy (xem trước, bỏ từng ảnh).
- Bấm Đăng: upload từng ảnh (`/uploads` + `PUT`) → tạo bài với `image_keys`.
- **Khoá nút Đăng khi bài viết trống** (user 2026-11-18): tab Bài viết mà nội dung (bỏ khoảng trắng), link và ảnh đều trống → nút Đăng / Hẹn giờ / Lưu bị khoá. BE không chặn ca này (bỏ `empty_post`); nếu lọt qua thì Facebook báo lỗi → `failed` + hoàn credit. Có test vitest cho nút bị khoá / mở lại khi thêm chữ, link hoặc ảnh.
- Xem trước Facebook: chữ + lưới ảnh. Lịch sử / Hẹn giờ: ảnh đầu làm thumbnail (link ký từ BE như `video_url`), bài chữ hiện icon.

## 4. Task con

| Task | Nội dung | Verify | Trạng thái |
|---|---|---|---|
| T24a | BE graph: `page_photo_unpublished`, `page_feed_post`, permalink | pytest (mock HTTP) | ✅ `9c0ee801` |
| T24b | BE: `post_type` + `image_keys`, `/uploads` nhận ảnh, tạo bài post, `run_job` nhánh post, dọn file tính `image_keys` | pytest | ✅ `f9379cc6` |
| T24c | FE: chọn loại bài, chọn nhiều ảnh, upload, xem trước, khoá nút Đăng khi bài viết trống, Lịch sử / Hẹn giờ | vitest + thử tay | ✅ `a5f5b53f` (bỏ link BE: `008d9b23`) |
| T24d | Tài liệu + đăng thật (chữ / 1 ảnh / nhiều ảnh) | đăng thật | ✅ (user đăng thật 2026-11-18) |

## 5. Đã thử thêm
- **Bài chỉ có ảnh, không chữ, không link** (user 2026-11-18): `/feed` chỉ `attached_media=[{"media_fbid":"122096920179557208"}]` → `{"id": "1367635529773892_122096920887557208"}` ✅ (docs `/feed` ghi cần `link` hoặc `message`, thực tế không cần khi có ảnh). → Bỏ kiểm "phải có chữ hoặc link"; `page_feed_post` không gửi `message` khi rỗng (đúng như request đã thử).

## 6. Ghi chú về bản nghiên cứu Gemini (`Hướng dẫn đăng bài Facebook qua Graph API.pdf`, user 2026-11-18)
- Khớp docs + thử thật: luồng `/photos` `published=false` → `/feed` `attached_media`; Page access token; bài chữ `message`; lỗi `#324 Requires upload file` khi gửi `attached_media` vào `/photos` thay vì `/feed`.
- Không xác minh được, không dùng: "tối đa ~10–50 ảnh"; các câu "trích dẫn" tiếng Anh (không thấy nguyên văn trong docs); phiên bản "v21 / v22" (mới nhất là v27.0).

## Kết quả T24a (2026-11-18)
- `graph.py` (cuối file, mục "Page posts"):
  - `page_photo_unpublished(page_id, token, *, url) -> photo_id`: `POST graph.facebook.com/{v}/{page}/photos` form `url` + `published=false`, timeout dài như upload video (Facebook tự tải ảnh). Không có `id` → `FacebookGraphError("other")`.
  - `page_feed_post(page_id, token, *, message, link=None, media_fbids=None) -> post_id`: `POST /{page}/feed` form `message`, `link` khi có, `attached_media` = JSON `[{"media_fbid": …}]` khi có ảnh. Không có `id` → lỗi `other`.
  - `get_post_permalink(post_id, token) -> str | None`: `GET /{post-id}?fields=permalink_url`.
  - Đều gửi `appsecret_proof` và đi qua `_call` sẵn có (lỗi Facebook giữ `code` + `message`).
- Test (`test_facebook_graph.py`, 6 test): ảnh `published=false` đúng URL + form; lỗi `324` giữ message; bài chữ chỉ có `message`; bài có link + 2 ảnh → `attached_media` đúng JSON; trả lời thiếu `id` → lỗi `other`; permalink có / không có.
- pytest `test_facebook_graph.py` + `test_facebook_publish.py`: 112 passed.

## Kết quả T24b (2026-11-18)
- `publish_jobs` thêm `post_type` (String, not null, `server_default 'video'`), `image_keys` (JSON, null), `link` (Text, null); gộp `202611110000`. DB dev thêm cột bằng `ALTER TABLE … ADD COLUMN IF NOT EXISTS` (34 job cũ = `video`).
- `POST /api/publishing/uploads` nhận thêm ảnh `.jpg .jpeg .png .gif .bmp .tiff`. **Không chặn cỡ ảnh riêng** (user 2026-11-18): docs ghi 4 MB / PNG 1 MB nhưng chỉ cảnh báo "có thể bị bể hình", không nói Facebook từ chối; ảnh đi chung giới hạn của video (gói + 5 GiB / 1 `PUT`). Ảnh Facebook từ chối → bài `failed` + hoàn.
- Tạo bài `post_type="post"`: `caption` + `link` (tuỳ chọn) + `image_keys` (không giới hạn số). Không bắt buộc chữ / link: bài chỉ có ảnh đăng được (user thử 2026-11-18). Mỗi ảnh: thuộc người gọi, đuôi ảnh, có trên kho (`404 image_not_found`). Bài post kèm `project_id` / `video_key` → `422 invalid_post`; bài video kèm ảnh / link → `422 invalid_video`.
- Sửa bài hẹn giờ: bài post đổi được `image_keys`, `link`, `caption`; không đổi sang video và ngược lại (`invalid_post` / `invalid_video`), sửa bị từ chối thì không đổi gì.
- `run_job` nhánh post (`_publish_post`): mỗi ảnh `page_photo_unpublished(url = presign_get)` (có `_retry` mạng / rate) → 1 lần `page_feed_post` (không retry) → lưu post id vào `remote_video_id` → `get_post_permalink` (lỗi thì để `null`, bài vẫn `published`) → `published` + settle. Lỗi Facebook → `failed` + hoàn (đường sẵn có). Không `processing`.
- Khởi động lại: recovery sẵn có chạy lại job post từ đầu (không đổi gì ở `recover_interrupted_jobs`).
- Dọn file (T23b): file còn cần = `video_key` **hoặc** `image_keys` của job đang hẹn / chạy / kết thúc chưa đủ N giờ.
- `job_json` thêm `post_type`, `image_keys`, `link`, `image_urls` (link ký từng ảnh, cho xem trước / danh sách ở T24c).
- Test (`test_facebook_publish.py`, 11 test): bài chữ → `/feed` → `published` + settle; link + 2 ảnh → 2 lần `/photos` đúng link ký rồi 1 lần `/feed` đúng `media_fbids`; bài chỉ ảnh (không chữ, không link) → published, không gửi `message`; trộn post / video → 422; ảnh người khác / thiếu / không phải ảnh / có `..`; `/uploads` nhận ảnh 20 MB (không chặn cỡ ảnh); `/feed` lỗi → failed + hoàn; thiếu permalink vẫn published; sửa bài hẹn; restart chạy lại; dọn file giữ ảnh bài hẹn.
- pytest nhóm facebook / publishing / social / migration / retention / s3: 360 passed, 1 failed (`test_one_facebook_connection_per_user`, test cũ T19a).

## Kết quả T24c (2026-11-18)
- `PostForm.tsx`:
  - Đầu form: nút chuyển `[ Bài viết ] | [ Video/Reels ]` (radio `post-kind`). Bài mới mở ở **Video/Reels** (form như cũ); sửa / "Sửa & đăng lại" giữ loại của bài, khi sửa không đổi loại được.
  - Bài viết: bước 1 "Ảnh (không bắt buộc)" — "Thêm ảnh" (`<input type="file" accept="image/*" multiple>`), lưới ảnh có nút bỏ từng ảnh, không giới hạn số; bước 2 thêm ô "Link (không bắt buộc)".
  - Bấm Đăng: ảnh chưa có key được tải lên lần lượt (`/uploads` + `PUT`, nút hiện "Đang tải ảnh lên… n/N"), key giữ lại nên bấm lại không tải lại → tạo bài `post_type: 'post'`, `image_keys` (đúng thứ tự), `link` (đã trim) cho từng Page. Sửa bài hẹn gửi `image_keys` + `link`.
  - **Khoá nút Đăng / Hẹn giờ / Lưu khi bài viết trống** (nội dung chỉ khoảng trắng, không link, không ảnh) + dòng gợi ý dưới giá.
  - Lỗi tải ảnh → "Tải video lên không thành công…" (dùng chung `errors.upload_failed`), giữ ảnh; thêm `errors.image_not_found`.
- `PostPreview.tsx`: bài viết hiện link + `PhotoGrid` (1 ảnh to; nhiều ảnh lưới 2 cột tối đa 4, "+N" trên ảnh cuối).
- Lịch sử / Hẹn giờ: thumbnail = ảnh đầu (`image_urls[0]`), bài chỉ chữ hiện icon. Thử lại / Sửa & đăng lại chạy với bài viết (`canPostAgain`, `contentOf` thay `hasVideo` / `videoOf` trong `publishingShared.ts`).
- API FE: `PublishJobDto` thêm `post_type`, `image_keys`, `image_urls`, `link`; `PublishPostFields`; `UpdatePublishJobBody` thêm `image_keys`, `link`.
- i18n vi / en: `postKinds.*` (lúc đầu đặt `kinds.*`, trùng key `publishing.post.kinds` có sẵn của Lịch sử nên bị đè, hiện ra key thay vì chữ — đã đổi tên; test giờ so cả chữ thật "Bài viết" / "Video/Reels" / "Loại bài đăng"), `steps.photos`, `addPhotos`, `removePhoto`, `noPhotos`, `link`, `uploadingImages`, `emptyPost`, `errors.image_not_found`; `errors.invalid_upload` nhắc cả đuôi ảnh.
- Test (`PublishTabs.test.tsx`, 9 test): mặc định Video/Reels, chuyển Bài viết đổi bước 1 + có ô link; bài trống khoá nút, chữ / link / ảnh mở lại; bài chữ không upload; 3 ảnh bỏ 1 → tải 2 ảnh đúng thứ tự, 2 Page cùng `image_keys` + link; tải ảnh lỗi; xem trước 5 ảnh → 4 + "+1" + link; sửa bài hẹn giữ loại, ảnh, link, không tải lại; Thử lại bài viết + thumbnail ảnh đầu.
- vitest `src/features/publishing` + `src/i18n`: 96 passed; `tsc -p tsconfig.app.json` sạch. Chưa xem trên Chrome (Chrome không phản hồi lúc kiểm).

## Đổi sau khi thử thật (user 2026-11-18)
- **Bỏ trường `link` (BE + FE).** Thử thật bài link + nhiều ảnh (`https://www.facebook.com/122093788773557208/posts/122096942457557208`): Facebook chỉ hiện thẻ xem trước của link, bỏ hết ảnh đính kèm, không báo lỗi. Docs Feed tách "bài liên kết" (ảnh lấy từ trang web, chỉ đổi được bằng `picture` / `thumbnail`) và "bài ảnh" (link "trong phần mô tả"). User chọn bỏ hẳn link.
  - BE: xoá cột `publish_jobs.link` (migration `202611110000`, DB dev `DROP COLUMN` — 4 bài thử có link), `page_feed_post` không nhận `link`, API / `job_json` không còn `link`.
  - FE: bỏ ô link, xem trước không hiện link; bài viết trống = không chữ và không ảnh; i18n bỏ `link`, sửa `noPhotos` / `emptyPost`.
- **Bài mới mở ở "Bài viết"** (user 2026-11-18); sửa / Sửa & đăng lại vẫn giữ loại của bài.
- **Giá trên nút như các nút Studio**: "Đăng ngay · 10000 credit" = giá 1 bài × số Page đang tick (mỗi Page 1 bài, tính phí riêng; không tick Page nào thì không hiện giá) (dùng key `studio.billing.ctaCost`, giá 0 hoặc đang sửa bài thì không hiện); bỏ dòng "Mỗi lần đăng: … credit" riêng và key `publishing.post.price_*`.
- Test: pytest facebook / migration 141 passed; vitest `src/features/publishing` + `src/i18n` 98 passed (giá trên nút so chữ thật "Đăng ngay · 5 credit").

