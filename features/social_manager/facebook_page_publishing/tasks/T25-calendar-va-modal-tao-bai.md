# T25: Trang Đăng bài dạng calendar + modal tạo bài + gộp loại bài ở BE

> Yêu cầu user 2026-11-18. Phụ thuộc: T24 (bài viết chữ / ảnh, đã xong).
> Mockup: [`../dang-facebook-calendar-v1.png`](../dang-facebook-calendar-v1.png) (trang calendar), [`../dang-facebook-modal-tao-bai-v1.png`](../dang-facebook-modal-tao-bai-v1.png) (modal tạo bài; phần "Chọn nguồn đăng" giữ modal `VideoPicker` như hiện tại).
> Trạng thái: ✅ T25a `05501a96` · ✅ T25b `b311b6e7` · ✅ T25c `740dca8e` · ✅ T25d `d6491042` · ✅ T25e `9eff19a3`.

---

## 1. Yêu cầu

- Bỏ 3 tab (Liên kết / Tạo bài đăng / Lịch sử). Trang chỉ còn **calendar Ngày / Tuần / Tháng**, thấy bài đã đăng, bài hẹn, bài lỗi.
- **Liên kết** không còn là tab: header có ô nhỏ "● n Trang đã liên kết ⚙", bấm mở **modal liên kết** (nội dung `LinkTab` hiện tại).
- **Tạo bài** thành modal: mở từ nút "+ Tạo bài đăng" hoặc bấm khung giờ trống trên calendar. Bỏ khối "Bài đang hẹn" (đã có trên calendar).
- **BE tự nhận loại bài** từ file gửi lên, FE bỏ nút chuyển `[Bài viết] | [Video/Reels]`.
- Upload từ máy chọn được cả video lẫn ảnh; chọn lẫn hai loại → báo lỗi.

## 2. Đã chốt (user 2026-11-18)

1. **Thư viện calendar: FullCalendar v7** (`@fullcalendar/react` 7.x, MIT, + `temporal-polyfill`). Giao diện viết bằng **class Tailwind** qua các prop class-name của v7, làm giống mockup. Không dùng shadcn (dự án không có), không dùng MUI X Scheduler (còn beta, phải kéo MUI + emotion), không tự code calendar.
2. **Đăng nhiều Trang:** dropdown "Đăng lên Trang" chọn được nhiều Trang (checkbox). Mỗi Trang 1 bài, tính phí riêng như nay.
3. **Sửa bài hẹn được đổi loại** video ↔ bài viết; BE tính lại `post_type`.
4. **Bấm khung giờ trên calendar:** giờ đã qua → không mở; hôm nay nhưng sớm hơn 5 phút tới → mở modal ở chế độ "Đăng ngay"; quá 30 ngày → khoá; còn lại → modal "Lên lịch" đúng giờ đó.
5. **Ô nội dung không có icon** (emoji, #, link). Chỉ ô nhập + bộ đếm "n / 5.000".
6. **Chưa liên kết:** không tự mở modal; hiện **thẻ nhỏ nổi ở góc** ("Liên kết Facebook · Kết nối Trang để bắt đầu đăng bài." + nút). Bấm "+ Tạo bài đăng" khi chưa liên kết → mở modal liên kết.
7. **Modal tạo bài:** desktop = modal giữa màn (không full màn), như mockup; mobile = sheet full màn. Cùng cách `StudioExportModal` đang làm.
8. **Đổi tên `FullScreenSheet` → `MobileFullScreenSheet`** cho dễ phân biệt.
9. **Nguồn đăng:** giữ modal `VideoPicker` hiện tại (Từ dự án / Từ máy tính).

10. **Bài đã huỷ không hiện trên calendar** (user 2026-11-18). Huỷ vẫn như nay: `status = cancelled` + hoàn credit, giữ dòng trong DB (kể cả huỷ do ngắt liên kết `page_unlinked`); chỉ calendar không lấy.
11. **Quay về từ Facebook** (`?facebook=connected` / `?facebook_error=`): báo toast / lỗi như cũ và **mở modal liên kết** để thấy danh sách Trang (thay cho mở tab Liên kết).

## 3. Chưa bàn

- **Calendar trên mobile** (mockup chỉ có desktop): user chưa bàn, chốt sau. Chưa làm phần mobile của calendar cho tới khi chốt.

## 4. Thiết kế

### BE (T25a)
- `PublishJobCreate`: **bỏ `post_type`**, thay `video_key` + `image_keys` bằng **`media_keys: list[str]`** (key từ `/uploads`); giữ `project_id` + `render_operation_id`, `video_name` (tên file video gốc để hiện).
- `create_job` tự xác định loại:
  - `project_id` (không có `media_keys`) → `video`
  - đúng 1 key đuôi video → `video` (`video_key`)
  - 0..N key đuôi ảnh → `post` (`image_keys`), 0 key = bài chữ
  - lẫn ảnh + video → `422 mixed_media`; ≥ 2 video → `422 multiple_videos`; `project_id` + `media_keys` → `422 invalid_media`
  - Kiểm thuộc người gọi / có trên kho như nay (`_own_upload_key`, `_uploaded_images`, `_uploaded_video_size`).
- `PublishJobUpdate` / `_apply_changes`: nhận `project_id` | `media_keys`, tính lại loại; **đổi loại được** (sang `post` thì xoá `project_id` / `asset_id` / `video_key`...; sang `video` thì xoá `image_keys`).
- Cột `post_type` giữ trong DB và `job_json` (calendar dùng để vẽ icon video / ảnh).
- `GET /api/publishing/jobs?from=&to=` (ISO, có múi giờ): bài có thời điểm `coalesce(scheduled_at, published_at, created_at)` trong khoảng, **không lấy bài `cancelled`** (§2.10). Không truyền thì như cũ (50 bài mới nhất).
- pytest: tự nhận video / ảnh / chữ / project; `mixed_media`; `multiple_videos`; sửa bài hẹn đổi loại hai chiều; lọc theo khoảng.

### FE modal tạo bài (T25b)
- Đổi tên `components/ui/FullScreenSheet.tsx` → `MobileFullScreenSheet.tsx` (5 chỗ dùng).
- `PostModal` bọc `PostForm`: desktop modal giữa màn (≈ `max-w-5xl`, cao ≤ 90vh, 2 cột: form | "Xem trước Facebook"), mobile `MobileFullScreenSheet`. Tiêu đề "Tạo bài đăng" + dòng ngày giờ đã chọn ("Thứ Năm, 19/11/2026 · 16:00").
- `PostForm` theo mockup:
  - "Đăng lên Trang": dropdown nhiều Trang (avatar + tên, checkbox).
  - "Nội dung bài đăng": textarea + "n / 5.000", không icon.
  - "Nguồn đăng": nút "Chọn từ dự án hoặc máy tính" → `VideoPicker`. Input máy tính `accept="video/*,image/*" multiple`. Lẫn ảnh + video hoặc ≥ 2 video → khung lỗi đỏ "Không thể chọn ảnh và video cùng lúc. Vui lòng chỉ chọn một video hoặc các ảnh." + nút "Chọn lại tệp" (như mockup), không nhận file nào.
  - Thẻ nguồn đã chọn: thumbnail, tên, "Video · 00:42 · 18,6 MB", nút ↻ (đổi) và ✕ (bỏ). Ảnh: lưới thumbnail, bỏ từng ảnh. Dự án: như nay (chọn bản render).
  - "Thời gian đăng": `[Đăng ngay | Lên lịch]` + ngày + giờ + "Giờ Việt Nam (GMT+7)" trên 1 dòng.
  - Footer: "19/11/2026 lúc 16:00" (khi lên lịch) · Huỷ · nút chính "Lên lịch đăng" / "Đăng ngay" kèm giá.
  - Bỏ nút chuyển `[Bài viết] | [Video/Reels]`; request gửi `media_keys` (BE tự nhận loại).
- `PostPreview`: làm lại giống thẻ Facebook (avatar, "Vừa xong · 🌐", chữ, hashtag xanh, video / lưới ảnh, Thích · Bình luận · Chia sẻ, chú thích "Bản xem trước có thể khác đôi chút trên từng thiết bị.").
- Props mới: `initialTime` (giờ từ khung calendar), giữ `editing` / `initial` (sửa / Sửa & đăng lại / Nhân bản).
- vitest: chọn lẫn ảnh + video báo lỗi; 1 video / nhiều ảnh / chỉ chữ gửi đúng `media_keys`; mở từ khung giờ điền sẵn ngày giờ; sửa bài đổi loại.

### FE calendar (T25c)
- Cài `@fullcalendar/react@7` + `temporal-polyfill`. Chỉ import `skeleton.css`, style còn lại bằng class Tailwind (theo token màu của app).
- Toolbar tự vẽ như mockup: `‹ 16 – 22 tháng 11, 2026 ›` · "Hôm nay" · lọc "Tất cả Trang" · `[Ngày | Tuần | Tháng]`. Chú thích: ✓ Đã đăng · 🕒 Đã lên lịch · ! Đăng lỗi.
- Thẻ bài (`eventContent`): ảnh bìa (icon ▶ video / 🖼 ảnh, huy hiệu Facebook), dòng đầu nội dung, "Tên Trang · 10:00", nhãn trạng thái (Đã đăng / Đã lên lịch / Đăng lỗi / Đang đăng n%).
- Đường giờ hiện tại (`nowIndicator`), ngày hôm nay tô tròn, hover khung trống hiện "+ Tạo bài lúc 16:00", chân trang "Nhấn vào khung giờ trống để tạo bài đăng." + "Asia/Ho_Chi_Minh · GMT+7".
- Bấm khung giờ: theo §2.4. Bấm bài → popover thao tác:
  - đã lên lịch: Sửa (mở modal) / Đăng ngay / Huỷ
  - đăng lỗi: lý do + Thử lại / Sửa & đăng lại / Liên kết lại (khi cần)
  - đã đăng: Mở trên Facebook / Copy link / Nhân bản
  - đang đăng: thanh %
- Lấy bài theo khoảng đang xem (`datesSet` → `GET /jobs?from=&to=`); poll khi có bài đang đăng như nay (`JOBS_POLL_MS`).
- Mobile: chưa chốt (§3).
- vitest: vẽ đúng bài theo trạng thái; bấm khung trống mở modal đúng giờ; giờ đã qua không mở; bấm bài hẹn / lỗi / đã đăng ra đúng thao tác; lọc theo Trang.

### FE trang + liên kết (T25d)
- `PublishingPage`: bỏ `HorizontalTabs`. Header: tiêu đề "Đăng bài & lên lịch" + ô liên kết nhỏ (●, "n Trang đã liên kết", ⚙) + nút "+ Tạo bài đăng".
- Callback Facebook: toast / lỗi như cũ + mở modal liên kết (§2.11).
- Modal liên kết = nội dung `LinkTab` (danh sách tài khoản / Trang, ngắt liên kết, bỏ Trang, liên kết thêm).
- Chưa liên kết: thẻ nổi góc phải dưới (§2.6), có ✕ để đóng.
- Xoá `ScheduleTab.tsx`, `HistoryTab.tsx` và test cũ của chúng; giữ / chuyển phần dùng chung (`RowMenu`, `publishingShared`) cho popover calendar.
- i18n vi / en cho chữ mới, bỏ key không còn dùng.
- vitest + xem tay trên Chrome (desktop + mobile).

## 5. Task con

| Task | Nội dung | Verify | Trạng thái |
|---|---|---|---|
| T25a | BE: tự nhận loại bài từ `media_keys` / `project_id`, `mixed_media`, đổi loại khi sửa, `GET /jobs?from=&to=` | pytest | ✅ `05501a96` |
| T25b | FE: `MobileFullScreenSheet`, `PostModal` + `PostForm` theo mockup, upload gộp ảnh / video, `PostPreview` mới | vitest | ✅ `b311b6e7` |
| T25c | FE: calendar FullCalendar v7 + Tailwind, bấm khung giờ, popover thao tác | vitest | ✅ `740dca8e` |
| T25d | FE: bỏ tab, ô liên kết + modal liên kết + thẻ nổi, xoá `ScheduleTab` / `HistoryTab` | vitest + Chrome | ✅ `d6491042` |
| T25e | Tài liệu (README task, 02, 03, docs ops) | — | ✅ `9eff19a3` |

## Kết quả T25a (2026-11-18)
- `publish.py`: hàm mới `_content(project_id, render_operation_id, media_keys, video_name)` trả mọi cột nội dung của job (`post_type`, `project_id`, `asset_id`, `render_operation_id`, `video_key`, `video_size_bytes`, `video_name`, `image_keys`). Loại bài theo nội dung: `project_id` → video; 1 key đuôi video (`ALLOWED_UPLOADS`) → video; 0..N key còn lại → post (kiểm ảnh như T24, đuôi lạ → `404 image_not_found`). Lỗi: `422 invalid_media` (project + key), `422 mixed_media` (video + key khác), `422 multiple_videos` (≥ 2 video).
  - `create_job` nhận `media_keys` thay `video_key` / `image_keys` / `post_type`. Không gửi gì = bài chữ (trước đây `invalid_video`).
  - `_apply_changes`: có `media_keys` → thay nội dung bằng `_content` (đổi loại được, hai chiều); chỉ `project_id` / `render_operation_id` → video của project như cũ (bài không có project mà chỉ gửi `render_operation_id` → `invalid_video`). Sửa bị từ chối không đổi gì (rollback sẵn có).
  - `list_jobs(start=, end=)`: thời điểm = `coalesce(scheduled_at, published_at, created_at)` trong `[start, end)`, bỏ bài huỷ, xếp theo thời điểm. Không truyền thì như cũ (50 bài mới nhất, có cả bài huỷ).
- API: `PublishJobCreate` / `PublishJobUpdate` có `media_keys`, bỏ `post_type` / `video_key` / `image_keys`, `extra="forbid"` → client cũ gửi trường cũ nhận 422 thay vì bị bỏ qua (bỏ qua thì video thành bài chữ). `GET /api/publishing/jobs?from=&to=` (ISO có múi giờ). `job_json` không đổi (vẫn trả `post_type`, `video_key`, `image_keys`, `image_urls`).
- FE chỉnh tối thiểu cho app chạy với hợp đồng mới (giao diện để T25b): type `PublishContentFields` (`project_id` | `media_keys` + `video_name`) thay `PublishVideoFields` / `PublishPostFields`; `PostForm` / `contentOf` gửi `media_keys`; test vitest sửa theo.
- Test (`test_facebook_publish.py`): nhận loại từ nội dung (project / video tải lên / ảnh / chỉ chữ / danh sách rỗng); `mixed_media` / `multiple_videos` / `invalid_media` không tạo job; trường cũ bị 422; sửa bài hẹn đổi post → video → post → chữ; sửa lẫn ảnh + video bị từ chối, giữ nguyên; lọc theo khoảng (giờ +07:00, `to` không tính, bỏ bài huỷ, thứ tự theo thời điểm); không truyền khoảng vẫn có bài huỷ. Bỏ test cũ `invalid_post` / `invalid_video` của T24.
- pytest `test_facebook_publish.py` + `test_facebook_graph.py`: 129 passed. Nhóm facebook / social / migration / retention: 347 passed, 1 failed (`test_one_facebook_connection_per_user`, lỗi cũ T19a). vitest `src/features/publishing` + `src/i18n`: 99 passed; `tsc -p tsconfig.app.json` sạch.

## Kết quả T25b (2026-11-18)
- Đổi tên `components/ui/FullScreenSheet.tsx` → `MobileFullScreenSheet.tsx` (+ `MobileFullScreenSheetProps`), sửa 5 chỗ dùng (`ScheduleTab`, `StudioExportModal`, 3 file `studio/mobile`).
- `PostModal.tsx` (mới): desktop = modal giữa màn (`max-w-5xl`, cao ≤ 90dvh), tiêu đề "Tạo bài đăng" / "Sửa bài hẹn giờ" + dòng giờ đã chọn ("Thứ Tư, 18/11/2026 · 17:11"), nút ✕; **không đóng khi bấm ra ngoài** (tránh mất bài đang viết), Esc / ✕ / Huỷ thì đóng. Mobile = `MobileFullScreenSheet`.
- `PostForm` làm lại theo mockup:
  - Bỏ nút chuyển `[Bài viết] | [Video/Reels]` và các bước đánh số. Loại bài suy ra từ nguồn (project / 1 video → video, còn lại → bài viết), gửi `media_keys`.
  - "Đăng lên Trang": dropdown (avatar + tên), bài mới tick nhiều Trang (checkbox), sửa bài chọn 1 Trang (radio, chọn xong tự đóng).
  - "Nội dung bài đăng": ô nhập + "n / 5.000" trong cùng khung, không icon.
  - "Nguồn đăng": nút "Chọn từ dự án hoặc máy tính" → `VideoPicker` (giữ nguyên; nút "Tải lên từ máy tính" mở 1 input `accept="video/*,image/*" multiple`). Lẫn ảnh + video → khung lỗi đỏ đúng câu mockup, liệt kê từng tệp có ✕, nút "Chọn lại tệp"; ≥ 2 video → "Mỗi bài chỉ đăng được một video…"; không nhận tệp nào, nguồn cũ giữ nguyên; bỏ tệp lạ bằng ✕ thì nhận phần còn lại.
  - Thẻ nguồn: thumbnail + tên + "Video · 18,6 MB" (project: ảnh bìa + thời lượng), nút ↻ (mở lại `VideoPicker`) và ✕ (bỏ nguồn). Ảnh: lưới thumbnail, bỏ từng ảnh, ô "+" thêm ảnh, "n ảnh".
  - "Thời gian đăng": `[Đăng ngay | Lên lịch]` + ngày + giờ + "GMT+7" trên 1 dòng. Prop mới `initialTime` (khung giờ calendar, T25c) → mở ở "Lên lịch" đúng giờ đó.
  - Footer: "18/11/2026 lúc 17:11" khi lên lịch (bài trống thì hiện gợi ý) · Huỷ · "Lên lịch đăng · 10000 credit" / "Đăng ngay · …".
  - `layout="modal"`: 2 cột (form cuộn | xem trước nền xám), footer cố định. `layout="sheet"` (mobile): 1 cột, xem trước thu gọn được như cũ.
  - Bắt lỗi BE mới `mixed_media`, `multiple_videos`, `invalid_media`.
- `PostPreview`: thẻ giống Facebook (avatar 40px, tên Trang, "Vừa xong · 🌐", ⋯, hashtag màu `text-info`, video / lưới ảnh khung 16:9, Thích · Bình luận · Chia sẻ, chú thích nghiêng "Bản xem trước có thể khác đôi chút trên từng thiết bị."). Nút thu gọn chỉ có khi `collapsible` (mobile).
- `ScheduleTab` (sẽ xoá ở T25d): bỏ form + xem trước nằm sẵn trên trang; nút "+ Tạo bài đăng" mở `PostModal`; sửa bài hẹn cũng mở `PostModal` (thay `BottomSheet`); "Sửa & đăng lại" từ Lịch sử mở modal đã điền sẵn.
- i18n vi / en: `modes.schedule` "Lên lịch", `submitSchedule` "Lên lịch đăng", `pages` "Đăng lên Trang", `source`, `sourceButton`, `changeSource`, `removeSource`, `removeFile`, `photosMeta`, `pickError.*`, `pickAgain`, `when` "Thời gian đăng", `whenSummary`, `captionPlaceholder`, `previewBox.*` mới, `errors.mixed_media|multiple_videos|invalid_media`; `uploadFromComputer` "Tải lên từ máy tính"; `errors.upload_failed` nói "tệp" thay "video". Bỏ `postKinds`, `steps`, `noPhotos`, `changeVideo`, `picker.choose`, `deviceTime`.
- CSS: style `input` / `textarea` toàn cục (không nằm trong layer) đè utility → ô nội dung và ô ngày / giờ dùng `border-0!` `shadow-none!` để không bị viền đôi.
- Test (`PublishTabs.test.tsx`): viết lại khối PostForm (46 test: chữ thật trên form, dropdown Trang, chọn lẫn ảnh + video bị từ chối / bỏ tệp lạ / 2 video / giữ nguồn cũ, sửa bài đổi video → ảnh, sửa bài 1 Trang, hashtag, layout modal không thu gọn + Huỷ, `initialTime`, lỗi `mixed_media`) + `PostModal` (2 test) + ScheduleTab mở modal.
- vitest `src/features/publishing` + `src/i18n`: 108 passed; `src/features/studio` + `src/components`: 1203 passed, 1 failed (`MobileShell` logout, lỗi Windows có sẵn); `tsc` sạch; oxlint sạch.
- Xem tay trên Chrome (desktop): modal trống, có chữ + hashtag, lên lịch (dòng giờ ở tiêu đề + footer), chọn project (thẻ nguồn + bản render + xem trước video) đúng mockup. Chưa xem mobile, chưa thử chọn tệp thật trên Chrome (hộp chọn tệp của hệ điều hành).

### Đổi sau góp ý (user 2026-11-18, tham khảo Buffer)
- Luồng cũ rối: tải tệp phải mở modal dự án → "Tải lên từ máy tính" → modal đóng → hộp chọn tệp; đổi nguồn lại đi vòng y như thế.
- Bỏ tiêu đề "Nội dung bài đăng" / "Nguồn đăng"; gộp chữ + media vào **1 khung soạn bài** (`data-testid="composer"`): ô nhập (giữ `aria-label`, placeholder "Viết nội dung bài đăng…") → khay media → lỗi chọn lẫn → bản render (khi là project) → thanh dưới: nút **"Từ dự án"** + "n / 5.000".
- "Đăng lên Trang" thành **hàng avatar** (checkbox ẩn, `aria-label` = tên Trang; chọn = viền + dấu ✓, chưa chọn = mờ); tên các Trang đã chọn ghi cạnh hàng. Sửa bài: radio, 1 Trang.
- Khay media: ô nét đứt **"Kéo thả hoặc chọn tệp"** bấm là mở thẳng hộp chọn tệp (video + ảnh, nhiều tệp); kéo thả tệp vào cả khung soạn bài (sáng lên khi kéo). Ảnh: chọn / thả thêm thì cộng dồn. Có video hoặc project thì ô nét đứt ẩn (1 video / bài); ✕ trên thumbnail bỏ nguồn, ô hiện lại. Thả / chọn 1 video khi đang là project thì thay. Thả video vào khi đang có ảnh → lỗi "Không thể chọn ảnh và video cùng lúc…" (giữ ảnh).
- Project trong khay: ảnh bìa + nhãn "Dự án" + tên + thời lượng + ✕. Bỏ nút ↻.
- `VideoPicker` **bỏ nút "Tải lên từ máy tính"** (và prop `onUpload`): modal chỉ để chọn project.
- "Thời gian đăng" giữ nhãn (nằm riêng dưới khung).
- i18n: thêm `fromProject`, `projectBadge`, `dropzone`, `dropzoneHint`; sửa `noProjects`, `picker.hint`; bỏ `source`, `sourceButton`, `changeSource`, `uploadFromComputer`, `photosMeta`.
- Test: form mới (hàng avatar, khung soạn bài, không còn tiêu đề "Nguồn đăng"), ô kéo thả mở thẳng hộp chọn tệp + ẩn khi có video + hiện lại khi bỏ, kéo thả ảnh rồi thả video → lỗi, modal dự án không có nút tải lên, sửa bài đổi Trang bằng radio. vitest `src/features/publishing` + `src/i18n`: 110 passed; tsc, oxlint sạch.
- Xem trên Chrome (desktop): khung soạn bài có chữ + 2 ảnh + ô kéo thả, xem trước lưới ảnh; thả video khi đang có ảnh → khung lỗi đỏ đúng câu, ảnh giữ nguyên.
- **Chọn Trang như Buffer** (user 2026-11-18, ảnh Buffer "Create Post"): hàng chỉ hiện avatar các Trang **đã chọn** (huy hiệu Facebook ở góc, rê chuột hiện tên) + nút **"+"** ("Chọn Trang"). Bấm "+" (hoặc avatar) mở danh sách nổi: ô **"Tìm Trang"**, tiêu đề "Trang" + **"Chọn tất cả" / "Bỏ chọn tất cả"**, mỗi dòng avatar + tên + checkbox; chưa chọn Trang nào thì hàng ghi "Chọn ít nhất 1 Trang."; cuối danh sách **"Liên kết thêm Trang"** khi có prop `onConnectPage` (nối ở T25d). Bấm ra ngoài thì đóng. Sửa bài: radio, chọn xong tự đóng, không có "Chọn tất cả". i18n thêm `pagesChoose`, `pagesSearch`, `pagesList`, `selectAll`, `deselectAll`, `pagesNoMatch`, `connectMore`. Test thêm: tìm / không khớp / chọn tất cả / bỏ chọn tất cả / liên kết thêm Trang, không có "liên kết thêm" khi không truyền prop. vitest publishing + i18n: 112 passed; tsc, oxlint sạch; xem Chrome: danh sách 3 Trang, tick thêm → 2 avatar + "Đăng lên 2 Trang…".
- **Danh sách Trang tắt khi mất focus** (user 2026-11-18): `onBlur` trên khung chọn Trang, focus ra ngoài (Tab đi, bấm chỗ khác) thì đóng; focus đi giữa các phần trong danh sách thì giữ. Khung danh sách `tabIndex={-1}` để bấm vào khoảng trống / chữ "Trang" không làm tắt. Vẫn giữ đóng khi `mousedown` ra ngoài. Test thêm (113 passed); Chrome: bấm chữ "Trang" → vẫn mở, bấm vùng xem trước → tắt.
- **Modal bớt trống** (user 2026-11-18): ô nội dung `rows=8`, `min-h-48` (trước 5 dòng / `min-h-28`), modal cao lên theo. Nền cột xem trước: thử chuyển màu xanh lá nhạt, user thấy xấu → **giữ xám cũ `bg-bg-secondary`**.
- **Ô nội dung co giãn** (user 2026-11-18: chứa được 2 hàng ảnh mà không cuộn): modal desktop cao cố định `h-[min(90dvh,48rem)]`; khung soạn bài `flex-1` lấp chiều cao còn trống của cột trái, ô nội dung `flex-1 min-h-24 resize-none` → chưa có ảnh thì cao, thêm ảnh thì thu lại. Chrome (màn 812 px): 6 ảnh (2 hàng) → cột trái không cuộn (`scrollHeight = clientHeight = 612`). Mobile (sheet) giữ 6 dòng, `min-h-36`, kéo giãn được. vitest publishing + i18n 113 passed; tsc, oxlint sạch.

## Kết quả T25c (2026-11-18)
- Cài `@fullcalendar/react@7.1.5` (MIT) + `temporal-polyfill`. Chỉ import `skeleton.css` (bố cục), không dùng theme của FullCalendar: mọi viền / nền / chữ là class Tailwind qua các prop `*Class` của v7 (`dayHeaderClass`, `dayLaneClass`, `slotLaneClass`, `nowIndicatorLineClass`…), làm theo cấu trúc theme "classic". Một số chỗ phải dùng `items-center!` vì skeleton đặt `!important`.
- `PublishCalendar.tsx` (mới), thay khối "Tạo bài + Bài đang hẹn" ở tab giữa (tab vẫn còn, bỏ ở T25d):
  - Toolbar tự vẽ (dùng `useCalendarController`): `‹ 16 – 22 tháng 11, 2026 ›` · "Hôm nay" · lọc "Tất cả Trang" · `[Ngày | Tuần | Tháng]`; chú thích ✓ Đã đăng · 🕒 Đã lên lịch · ! Đăng lỗi; chân trang "Nhấn vào khung giờ trống để tạo bài đăng." + "Asia/Saigon · GMT+7".
  - Tuần / Ngày: tiêu đề ngày "Thứ Tư / 18" (hôm nay tô tròn xanh lá), dòng giờ 56 px, cuộn tới 07:00, đường giờ hiện tại, ngày đã qua nền xám nhạt. Thẻ bài (`eventContent`) chiếm 2 giờ: ảnh (bìa project / ảnh đầu / khung đầu video) + icon ▶ / 🖼 / 📄 + huy hiệu Facebook, dòng đầu caption, "Trang · giờ", nhãn trạng thái (Đã đăng / Đã lên lịch / Đăng lỗi / Đang đăng n%). Cùng giờ tối đa 3 thẻ cạnh nhau (Ngày: 6), dư vào "+ thêm n" (`eventMaxStack`).
  - Tháng: mỗi ngày tối đa 3 dòng (icon trạng thái + giờ + tiêu đề), dư "+ thêm n" mở danh sách của FullCalendar.
  - Lấy bài theo khoảng đang xem (`datesSet` → `GET /jobs?from=&to=`, T25a); đang có bài đang đăng / sắp tới giờ thì tự tải lại mỗi 5 giây như trước.
  - **Bấm khung giờ** (`newPostAt`, `calendarShared.ts`, theo §2.4): khung đã qua → không làm gì; khung đang diễn ra hoặc sớm hơn 5 phút tới → modal "Đăng ngay"; quá 30 ngày → không làm gì; còn lại → modal "Lên lịch" đúng giờ khung. Ô ngày ở chế độ Tháng không có giờ: hôm nay → "Đăng ngay", ngày sau → **09:00** ngày đó (user chốt 2026-11-18), ngày đã qua → không làm gì.
  - **Bấm bài → popover** (`PostPopover.tsx`) cạnh thẻ: Trang + giờ, ảnh, nhãn, caption, thanh % khi đang đăng, lý do lỗi. Thao tác lấy từ tab Hẹn giờ / Lịch sử cũ: bài hẹn = Sửa (mở modal sửa) / Đăng ngay (hỏi trước) / Sao chép caption / Huỷ bài (hỏi trước); bài lỗi = Liên kết lại (khi mất quyền) / Thử lại (tạo bài mới, quote mới) / Sửa & đăng lại; bài đã đăng = Mở bài viết / Sao chép link / **Nhân bản** (modal tạo bài điền sẵn). Đóng khi bấm ra ngoài / Esc / ✕.
- `ScheduleTab.tsx` **xoá** (calendar làm thay toàn bộ) cùng test của nó. Đăng ngay xong **không nhảy sang Lịch sử** nữa (calendar hiện tiến độ).
- `listPublishJobs(range?)` nhận `{ from, to }`. i18n vi / en: `publishing.calendar.*` (label, prev / next, today, pageFilter, allPages, view, views.day|week|month, status.published|scheduled|failed|posting|postingPercent, hint, duplicate).
- Tách file cho fast refresh: hàm ở `calendarShared.ts` (`jobTime`, `postTitle`, `statusLook`, `newPostAt`), component nhãn ở `CalendarStatus.tsx`.
- Test: `PublishCalendar.test.tsx` (17 test: `newPostAt` đủ 5 ca; tải đúng tuần thứ Hai → thứ Hai; tiêu đề = dòng đầu caption; nhãn trạng thái; lọc Trang; đổi Tháng tải khoảng mới; popover bài hẹn đủ 4 thao tác + huỷ hỏi trước; Sửa mở modal sửa; Đăng ngay hỏi trước; bài đã đăng mở link / sao chép link / nhân bản; bài lỗi Thử lại gửi `media_keys` + quote mới; thiếu credit báo trong popover; mất quyền → Liên kết lại; đang đăng hiện %; tải lỗi + thử lại). `PublishingPage.test.tsx` đổi mock sang calendar, "Đăng ngay ở lại calendar". vitest publishing + i18n 119 passed; tsc, oxlint sạch; `npm run build` được (chunk trang Đăng bài ~365 KB, FullCalendar chiếm phần lớn, tải riêng theo route).
- Xem Chrome (desktop, dữ liệu dev thật): Tuần (thẻ bài, tiêu đề tuần đúng mockup, canh giữa), bấm bài → popover bài đã đăng, bấm 15:00 thứ Năm → modal "Lên lịch 19/11/2026 15:00", Tháng, Ngày. Chưa làm: ô ma "+ Tạo bài lúc 16:00" khi rê chuột (hiện chỉ tô sáng cả dòng giờ), mobile (§3 chưa bàn).

### Đổi kiểu lịch Tuần / Ngày (user 2026-11-18)
- Kiểu Google Calendar (trục thời gian liên tục của FullCalendar `timeGrid`, thẻ cao theo thời lượng) bị chê xấu: bài đăng là một thời điểm, nhiều bài sát giờ nhau (vd 20 bài 14:00–14:30) → thẻ chồng nhau, dẹt. Thử "thẻ dài theo khoảng trống tới bài kế + xếp tầng" vẫn xấu.
- **User chọn "khung giờ giãn ra"** (giống Buffer / Meta Business Suite): Tuần / Ngày là **lưới tự viết** `HourGrid.tsx` (FullCalendar không có kiểu này); Tháng vẫn FullCalendar `dayGridMonth`.
  - Mỗi hàng 1 giờ (00–23, mở ở 07:00), cột ngày; hàng trống thấp (~44 px), hàng có bài tự cao theo số thẻ. Thẻ **cùng cỡ, không chồng nhau**: ảnh 40 px (huy hiệu Facebook), giờ + icon trạng thái (+ % khi đang đăng), tiêu đề, avatar + tên Trang; viền trái màu theo trạng thái (xanh lá đã đăng / xanh dương đã lên lịch / đỏ lỗi / vàng đang đăng). Chế độ Ngày: thẻ xếp nhiều cột (`auto-fill, min 16rem`) và có thêm phần caption.
  - Một ô quá 3 bài → "+ n bài nữa" / "Thu gọn".
  - Rê chuột vào ô còn tạo được (theo `newPostAt`) → hiện **"+ Tạo bài lúc HH:00"** (đúng ô ma của mockup), bấm mở modal; giờ đã qua không có; ô đã qua nền xám.
  - Đường giờ hiện tại (chấm + vạch) trong ô giờ hiện tại của hôm nay, cập nhật mỗi phút.
- Ngày / kiểu xem do component tự giữ (`anchor` + `view`), không dùng `useCalendarController` nữa: `viewDays`, `viewRange` (Tuần thứ Hai → thứ Hai, Tháng 6 tuần), `shiftAnchor`, `viewTitle` ("16 – 22 tháng 11, 2026" bằng `Intl.DateTimeFormat.formatRange`), `byHour` trong `calendarShared.ts`. Bỏ `timegrid` plugin.
- Trang rộng hơn: khung trang `max-w-6xl` → `max-w-[100rem]` (user: dư khoảng trắng hai bên).
- i18n thêm `calendar.showMore`, `showLess`, `createAt`.
- Test: `PublishCalendar.test.tsx` 26 test (thêm ngày tuần / tháng / khoảng tải / lùi tới / tiêu đề / nhóm theo giờ; ô nhiều bài + mở rộng; ô ma tạo bài đúng giờ, giờ đã qua không có; viền màu trạng thái). vitest publishing + i18n 126 passed; tsc, oxlint sạch.
- Xem Chrome: Tuần (thẻ gọn, ô 14:00 có "+ 14 bài nữa", ô ma "+ Tạo bài lúc 14:00"), Ngày (thẻ nhiều cột + caption, đường giờ), Tháng.

## Kết quả T25d (2026-11-18)
- `PublishingPage` **bỏ 3 tab** (`HorizontalTabs`, `?tab=`): trang chỉ còn calendar. Header (theo mockup): "Đăng bài & lên lịch" + "Quản lý nội dung và lịch đăng trong một nơi." · ô **"[Facebook] ● 3 Trang đã liên kết ⚙"** (chấm xanh lá = ổn, vàng = có Trang mất quyền, xám = chưa liên kết; chưa liên kết ghi "Chưa liên kết") bấm mở **modal "Quản lý liên kết"** · nút **"+ Tạo bài đăng"** (có Trang dùng được → calendar mở modal tạo bài qua `createRequest`; không có → mở modal liên kết, §2.6).
- `LinkTab.tsx` → **`LinkPanel.tsx`** (bỏ nút "Tạo bài đăng" bên trong); **`LinkModal.tsx`** mới: desktop modal giữa màn (`max-w-2xl`, cao ≤ 85dvh, bấm ngoài thì đóng), mobile `MobileFullScreenSheet`. Hộp hỏi gỡ Trang / huỷ liên kết và hộp chọn nền tảng mở chồng lên modal; Esc chỉ đóng cái trên cùng.
- **Chưa liên kết** (§2.6): thẻ nổi góc phải dưới "Liên kết Facebook · Kết nối Trang để bắt đầu đăng bài." + nút "Liên kết Facebook" (mở thẳng cửa sổ Facebook) + ✕ đóng; calendar vẫn hiện (trống). Không tự mở modal.
- **Quay về từ Facebook** (§2.11): toast / lỗi / cảnh báo K3 như cũ + **tự mở modal liên kết**; query bị xoá hết (URL còn `/publishing`).
- Gỡ Trang / huỷ liên kết xong → calendar tải lại (`reloadKey`, bài hẹn của Trang đó đã bị huỷ). Bỏ `copyRequest` (từ Lịch sử cũ).
- **Xoá `HistoryTab.tsx`** (calendar + popover thay hết). Dọn code chết trong `publishingShared.ts` (`STATUS_BADGE`, `shorten`, `byDay`, `dayLabel`). Test `PublishTabs.test.tsx` → **`PostForm.test.tsx`** (bỏ test HistoryTab).
- i18n vi / en: `facebook.description`, `manageLinks`, `linkedPages`, `notLinked`, `linkCardTitle`, `linkCardText`; `removePageMessage` "Bài đã đăng vẫn còn trên lịch"; bỏ `publishing.tabs.*`, `facebook.linkFirst`, và các key Lịch sử / Bài đang hẹn của `publishing.post` (historyTitle, filters, scheduledTitle, noScheduled, today / tomorrow / yesterday, moreActions, newPost…).
- Trang rộng `max-w-[100rem]` (đã có từ T25c).
- Test: `PublishingPage.test.tsx` viết lại theo modal (mở bằng ô "n Trang đã liên kết"; hộp chọn nền tảng đóng bằng × / Esc mà modal liên kết vẫn còn; gỡ Trang; huỷ liên kết; callback tự mở modal + xoá query; …) + nhóm mới "one calendar, no tabs" (header có ô liên kết + Tạo bài, không tab; Tạo bài gọi calendar; chưa liên kết → thẻ góc, nút liên kết, ✕; chưa liên kết / mọi Trang mất quyền → Tạo bài mở modal liên kết; đăng xong ở lại calendar; `?tab=` cũ vẫn ra calendar). `App.test.tsx` đổi kỳ vọng sang nút "Quản lý liên kết". vitest publishing + i18n 109 passed; toàn bộ FE: 5 lỗi ngoài phạm vi (robots / sitemap CRLF, download thumbnail, DownloadSingle VIP preview, MobileShell logout — không đụng trong T25), còn lại passed; tsc, oxlint sạch; build được.
- Xem Chrome: header + calendar không tab, modal "Quản lý liên kết" (2 tài khoản, 3 Trang). Chưa xem thẻ nổi "chưa liên kết" trên Chrome (tài khoản dev đang liên kết, không huỷ để thử) — có test.
