# E6: Chèn nhiều nguồn (video / mp3 / ảnh)

> Plan: §3.5 (render), §5 (11, 13, 14). Phụ thuộc: E5.
> Mục tiêu: thả file video / mp3 / ảnh vào timeline thành layer mới, upload ngay, tính credit, xuất ra đúng.

**Đã chốt:**
- Định dạng: những gì hệ thống đang hỗ trợ (video: `ALLOWED_UPLOADS` trong `pipeline/source.py`; ảnh: như endpoint logo-image).
- Dung lượng tối đa: theo gói user (`entitlement.max_file_bytes`).
- Credit: key `source.storage` (`application/upload_billing.py`), quote → reserve → settle/release. **Hỏi xác nhận mỗi lần thêm file.**
- ⚠️ `ALLOWED_UPLOADS` hiện chỉ có video, **chưa có mp3**: phải hỏi user danh sách định dạng âm thanh trước T6.1.

## Backend trước

### T6.1 Upload file chèn thêm
- [x] Endpoint khởi tạo upload cho project: kiểm tra định dạng + dung lượng gói, trả báo giá `source.storage`.
- [x] User xác nhận → reserve credit → presign multipart lên R2 (dùng lại `application/direct_upload.py`).
- [x] Upload xong: probe file (`probe_media`), tạo asset `s3:asset:{id}`, settle. Lỗi / hủy: release.
- [x] Ảnh: dùng lại endpoint logo-image hiện có.

### T6.2 Dọn asset mồ côi
- [x] Asset chèn thêm bị xóa cùng project (`PROJECT_RETENTION_HOURS`).
- [x] Đã chốt (2026-12-07): giữ cùng vòng đời project (`PROJECT_RETENTION_HOURS` / xóa tay qua `delete_project_and_storage`) để undo/redo an toàn.

### T6.3 Render nhiều nguồn
- [x] Video chèn: `trim`, `setpts=PTS-STARTPTS+start/TB`, scale/crop, `overlay=…:enable='between(t,start,end)'`, theo `order`.
- [x] mp3: `atrim`, `adelay=start`, `volume`, `amix` cùng tiếng gốc + dub.
- [x] Layer tắt / tắt tiếng thì bỏ.
- [x] Worker tải asset từ R2 trước khi render.

### T6.4 Test BE
- [x] pytest: định dạng sai, vượt dung lượng, thiếu credit, hủy giữa chừng (release), render overlay + mp3.

**Kết quả Backend T6.1–T6.4 (2026-12-07)**
- Định dạng âm thanh cho phép: `.mp3`, `.wav`, `.m4a`, `.aac`, `.ogg`, `.flac` (`ALLOWED_AUDIO_UPLOADS` trong `pipeline/source.py`; video giữ `ALLOWED_UPLOADS`).
- Key & Asset: thêm `studio_video` (`artifacts`) và `studio_audio` (`audio`) trong `storage/asset_keys.py`, gắn `project_id` nên tự dọn cùng project.
- Upload & Billing: `application/studio_media_upload.py`, `application/upload_billing.py` (`claim/settle/release_studio_media_charge`), 4 endpoint trong `api/projects_studio.py` (`/studio/media-uploads/init`, `/{token}/parts`, `/{token}/complete`, `DELETE /{token}`). `GET /studio` (`_shown_tracks`) tự gắn `mediaUrl` tạm cho clip `s3:asset:{id}` và `dump_tracks` tự lọc bỏ trước khi lưu.
- Render nhiều nguồn: `studio_render_layers.py`, `studio_operations.py` (kiểm tra quyền sở hữu `project_id`, truyền `media_asset_ids` + `extra_audio_clips`), `compute_services/render/dispatch.py`, `compute_services/render/run.py`, `nodes/render/__init__.py`, `pipeline/editor.py` (`_append_video_overlay_clips` + trộn `extra_audio_clips`).
- Test tập trung (chỉ chạy nhóm liên quan): `test_studio_multi_source.py` (8/8 pass, gồm FFmpeg thật overlay video PiP + mp3), `test_studio_tracks.py` (37/37), `test_studio_render_clips.py` (24/24), `test_s3_object_keys.py` (67/67) — tổng **136/136 pass**. Chưa commit.

## Frontend

### T6.5 Thả / chọn file
- [x] Nút "+" thêm Video / Âm thanh, và kéo file thẳng vào timeline.
- [x] Hiện hộp xác nhận credit **mỗi lần**; user hủy thì không upload.
- [x] Preview ngay bằng blob URL; thanh tiến độ upload trên clip.
- [x] Upload xong mới ghi clip vào `tracks` (layer mới, nằm trên cùng).
- [x] Upload lỗi: báo lỗi, bỏ clip tạm.

### T6.6 Modal + preview
- [x] Modal Video chèn: như E5 (transform, crop, độ mờ, tắt tiếng).
- [x] Modal Âm thanh: âm lượng, cắt `in`/`out`.
- [x] Preview phát video chèn và mp3 đúng thời gian.

### T6.7 Undo/Redo
- [x] Upload không vào lịch sử. Undo thêm clip thì file vẫn trên R2; redo gắn lại, không upload lại, không trừ credit.

### T6.8 Nghiệm thu
- [ ] Chrome/Edge: chèn video, mp3, ảnh; hủy xác nhận; upload lỗi; xuất file thật.
- [ ] Credit trừ đúng theo dung lượng.

**Kết quả Frontend T6.5–T6.7 (2026-12-07)**
- API client & types: `api/studio.ts` (`init/sign/complete/abortStudioMediaUpload`), `api/types.ts` (`StudioMediaClip.mediaUrl`).
- Hook upload: `useStudioMediaInsert.ts` — phân loại file video/audio/ảnh, báo giá `createBillingQuote({ operation_type: "source_intake", size_bytes })`, hiện `ConfirmDialog` mỗi lần, preview blob + tiến độ upload (`uploadFileMultipart`), hoàn tất mới commit 1 bước `editTracks` (undo/redo không upload lại, không trừ credit lần 2); lỗi tự gọi `abortStudioMediaUpload` và gỡ clip tạm.
- Timeline & Modal: `StudioTimelineEditor.tsx` (nút `+ Video` / `+ Audio`, kéo thả file thẳng vào timeline, thanh tiến độ `pendingUploads`, sửa/kéo/trim/cắt/xóa clip cho layer `media`), `StudioLayerBodies.tsx` (`LayerInsertedVideoBody`, `LayerAudioBody`), `StudioMultiSourcePreview.tsx` + `StudioVideoPlayer.tsx` (phát đồng bộ video đè theo `order`/`transform` và audio phụ theo playhead), `Studio.tsx` nối toàn bộ.
- Kiểm tra tập trung: `useStudioMediaInsert.test.tsx` (4/4), `StudioTimelineEditor.test.tsx` (38/38), `studioClips.test.ts` (21/21), `studioTracks.test.ts` (13/13) — tổng **76/76 pass**; `tsc --noEmit` sạch; `vite build` pass (`975ms`). Chưa commit phần FE.

## Xong khi
Chèn được video / mp3 / ảnh, xuất ra đúng, credit trừ đúng và có hỏi trước.

---

## Mở rộng: thêm video từ project khác (2026-12-08)

> Trạng thái: **đã triển khai và kiểm tra tự động**; chờ smoke R2/render thật bằng project thử nghiệm. Tiếp nối E6, không đổi timeline hay pipeline render.
> Thứ tự: T6.9 Backend → T6.10 Frontend → T6.11 Kiểm tra tích hợp.

### Luồng và quyết định đã chốt
- Bấm **Thêm video** → modal chọn **Tải lên từ máy** hoặc **Từ project**.
- Tải lên từ máy giữ nguyên luồng hiện tại.
- Từ project: chọn project khác → chọn **Video gốc** hoặc một **bản render đã hoàn tất** → xem dung lượng và phí → xác nhận → chèn vào timeline.
- Backend copy nội bộ R2 vào thư mục media của project hiện tại, tạo asset `studio_video` thuộc project đích. Không tải toàn bộ file về Main/trình duyệt để copy hoặc tính hash.
- Có bản lưu riêng: xoá project nguồn không làm mất video đã import trong project đích.
- Nếu có SHA-256 nội dung thật thì dùng hash; chưa có thì nhận diện ổn định theo asset nguồn. Hash định danh không được ghi nhãn như hash nội dung.
- Xoá clip giữ asset; chọn lại cùng video dùng lại bản copy nếu object còn trên R2.
- Mỗi lần người dùng xác nhận thêm mới vẫn tính phí như upload Studio, kể cả reuse. Retry cùng yêu cầu và Undo/Redo không thu phí thêm.
- Phạm vi chỉ video: không mở rộng sang audio/ảnh, project của người khác, dedup toàn hệ thống hoặc hash lại kho R2.
- Đã triển khai theo yêu cầu ngày 2026-12-08; chưa commit/push.

### T6.9 Backend: báo giá và import video giữa project

**Mục tiêu:** biến bản gốc/render của project nguồn thành asset chèn thêm độc lập trong project đích, chống copy trùng và tính phí đúng.

**API và quyền**
- [x] Thêm API báo giá/import riêng cho Studio; tham khảo Publishing nhưng không gọi endpoint tạo bài đăng hoặc dùng giá `publish_upload`.
- [x] Project đích nằm trong route; input nguồn gồm `source_project_id`, `render_operation_id?`. Thiếu render ID nghĩa là chọn bản gốc.
- [x] Kiểm tra quyền sở hữu cả nguồn và đích. Render phải thuộc project nguồn, `node=render`, `status=done`; asset/file phải còn tồn tại.
- [x] Backend tự resolve asset, dung lượng và R2 key; không tin size/checksum/storage key do FE cung cấp.
- [x] Áp giới hạn gói, phí `source_intake` / `source.storage`, quote → reserve → settle/release như thêm media hiện tại.
- [x] Quote gắn với project đích và asset nguồn đã resolve. Nếu lựa chọn/file thay đổi thì không được dùng quote cũ để copy file khác.
- [x] Import nhận `quote_id` và khoá idempotency của lần xác nhận; cùng khoá khác input phải bị từ chối. Retry cùng yêu cầu trả cùng kết quả.

**Copy và chống trùng**
- [x] Dùng `studio_media_key(project_id=project_đích, kind='studio_video', ...)` để lưu cùng cấu trúc media chèn thêm hiện tại.
- [x] Có SHA-256 thật: upload từ máy và import từ project đều dùng folder `video_<24 ký tự hash>`; nhạc dùng `music_<24 ký tự hash>`. Checksum nội dung đầy đủ vẫn được lưu trong DB. Import kiểm tra trực tiếp bằng `HEAD`. Theo quyết định local ngày 2026-12-09, không giữ nhánh tương thích key `sha_<24 ký tự>` hoặc `import_<ID>` cũ.
- [x] Chưa có SHA-256: hash định danh `studio_project_asset:<id>` thành folder R2 ổn định. Không dùng hash định danh làm checksum nội dung giả; không lưu map nguồn → đích để kiểm tra bản copy.
- [x] Khi worker bổ sung checksum thật cho nguồn, vẫn nhận diện được bản copy trước đó; không mất dedup vì chuyển từ fallback ID sang SHA-256.
- [x] Kiểm tra object còn tồn tại trước khi reuse; hai request đồng thời không tạo hai bản copy/asset cho cùng nguồn trong project đích.
- [x] Chỉ gộp hai asset khác ID nhưng nội dung giống nhau nếu có SHA-256 nội dung để đối chiếu; không cam kết dedup nội dung bằng ID.
- [x] Chưa có bản đích thì copy nội bộ R2, kiểm tra size, đọc metadata đúng file được chọn và tạo asset `studio_video` thuộc project đích.
- [x] Trả `asset_ref`, `media_url`, duration, width, height, has_audio và reused; không lấy duration video gốc của project thay cho duration render.
- [x] Xác minh giới hạn copy file lớn của storage adapter khi triển khai; giữ giới hạn gói hiện tại.
- [x] Ưu tiên persistence hiện có, chỉ bổ sung tối thiểu nếu cần để nhận diện ổn định/idempotency.

**Billing và vòng đời**
- [x] Mỗi lần thêm mới dùng yêu cầu/quote mới, vẫn tính tiền nếu reuse; retry cùng lần xác nhận không reserve/settle hai lần.
- [x] Reserve trước copy; sau khi file đích hợp lệ và asset đã lưu thành công mới settle. Lỗi thì release/hoàn theo cơ chế billing hiện có.
- [x] Retry sau copy thành công nhưng mất response hoặc lỗi giữa các bước khôi phục được kết quả nhất quán, không tích tụ file rác/khoản thu sai.
- [x] Dọn lỗi không xoá object đang được asset hợp lệ khác sử dụng.
- [x] Xoá clip không xoá asset; asset được dọn cùng vòng đời project đích, độc lập với project nguồn.

**Tham khảo code**
- `backend/app/services/publishing/uploads.py`: `video_asset`, `copy_project_video`, `resolve_publish_upload_quote`.
- `backend/app/application/studio_media_upload.py`, `application/upload_billing.py`, `api/projects_studio.py`, `api/billing.py`.
- Storage `copy`, repository asset và `storage/asset_keys.py`; không sao chép toàn bộ service Publishing vào Studio.

### T6.10 Frontend: modal chọn nguồn video

**Phụ thuộc:** T6.9 hoàn tất contract trước khi nối FE.

- [x] Bấm Thêm video mở modal hai lựa chọn **Tải lên từ máy** / **Từ project**; audio/ảnh và kéo thả file từ máy giữ luồng hiện tại.
- [x] Chọn tải lên chạy lại file picker, quote, xác nhận và progress hiện có.
- [x] Từ project dùng `listProjects`, cho tìm/chọn project khác; dùng `listStudioOperations` liệt kê render done và lựa chọn Video gốc.
- [x] Tái sử dụng component/pattern phù hợp từ Publishing `VideoPicker.tsx`, `Composer.tsx`; không sao chép toàn bộ Composer/PostForm.
- [x] Chọn rõ phiên bản trước khi báo giá; hiển thị file/phiên bản, dung lượng và phí của đúng lựa chọn.
- [x] Đổi project/phiên bản loại quote cũ; response đến muộn không ghi đè lựa chọn mới. Không xác nhận khi quote chưa hợp lệ.
- [x] Có loading, danh sách rỗng và lỗi tải project/render. Lỗi tải render phải thể hiện rõ, không tự coi là project không có render.
- [x] Huỷ trước xác nhận không gọi import, không thêm clip, không thu phí.
- [x] Khi import, hiện trạng thái đang thêm và chặn xác nhận lặp; retry cùng yêu cầu giữ khoá idempotency, lần thêm mới chủ động tạo yêu cầu mới.
- [x] Sau thành công thêm clip/layer tại playhead bằng luồng `useStudioMediaInsert` và edit tracks hiện tại; chỉ thêm clip một lần từ cùng kết quả.
- [x] Ghi duration đầy đủ vào map metadata, dùng asset/URL BE trả về để preview; một bước undo, Undo/Redo không gọi lại import hoặc billing.
- [x] Xử lý lỗi quyền, file mất, thiếu credit và copy lỗi; không tạo clip giả đã lưu khi thất bại.
- [x] Focus, Escape, đóng modal theo pattern hiện có; không redesign toolbar/timeline ngoài điểm vào Thêm video.

**Điểm nối:** `frontend/src/features/studio/StudioTimelineFrame.tsx`, `useStudioMediaInsert.ts`, `frontend/src/pages/Studio.tsx`, API Studio.

### T6.11 Test và nghiệm thu import giữa project

- [x] Pytest tập trung: quyền nguồn/đích, render sai project/chưa xong, file mất, quá giới hạn, thiếu credit và quote không khớp nguồn/đích.
- [x] Pytest: import bản gốc và render trả asset thuộc project đích, đúng key; metadata lấy từ đúng file.
- [x] Pytest: reuse theo SHA-256 thật, fallback ID, nguồn được bổ sung SHA-256 sau lần copy đầu, object đích bị mất và request đồng thời.
- [x] Pytest billing: thêm mới reused vẫn thu phí; retry không thu hai lần; copy/size/lưu asset lỗi release đúng; mất response không copy lại.
- [x] Vitest modal/hook: chọn nguồn, thay phiên bản khi request đang chạy, xác nhận/huỷ, lỗi/retry và chỉ thêm clip một lần.
- [x] E2E: chọn bản gốc và render → xác nhận phí → clip đúng playhead, preview được và còn sau reload.
- [x] Xoá clip rồi chọn lại cùng video: không tăng số asset/object, có khoản thu mới cho lần xác nhận mới.
- [ ] Smoke đầy đủ trim/kéo/chia clip import trên dữ liệu thật. Undo/Redo đã qua E2E; logic trim dùng lại code hiện tại và test timeline hồi quy đã qua.
- [ ] Smoke với project thử nghiệm: sau import xoá project nguồn, preview và render project đích vẫn đọc được video.
- [x] Hồi quy upload máy tính, huỷ báo giá, lỗi copy và Publishing project-copy; không thay luồng đăng bài.
- [x] Chạy pytest/Vitest chỉ các file liên quan; `npx.cmd tsc --noEmit -p tsconfig.app.json` và `npx.cmd vite build --logLevel error` tại `frontend`.
- [x] E2E mock không thay thế nghiệm thu R2/render thật. Smoke có tạo phí/xoá project chỉ dùng tài khoản/project thử nghiệm được chỉ định; báo rõ phần chưa kiểm chứng.

**Xong phần mở rộng khi:** chọn video gốc/render từ project khác, copy độc lập vào project hiện tại, chọn lại không tạo thêm bản copy, tính tiền đúng và edit/render như video tải lên.

### Kết quả triển khai T6.9–T6.11 (2026-12-08)

- API: `POST /api/projects/{project_id}/studio/media-imports/quote` và `POST /api/projects/{project_id}/studio/media-imports` trong `api/projects_studio.py`; use case `application/studio_project_import.py`.
- Quote lấy size từ asset, ràng buộc nguồn/đích/asset/key/size. Billing dùng lại `claim/settle/release_studio_media_charge`; mỗi lần thêm mới có quote/request ID mới, retry dùng lại request ID.
- Dùng storage `copy` hiện có; giới hạn copy theo mức thấp hơn giữa giới hạn gói và `SINGLE_PUT_CEILING_BYTES` (5 GiB, size phải nhỏ hơn giới hạn), không thay adapter hoặc thêm thư viện.
- Không migration DB; kết quả idempotent lưu trong metadata của charge. Cập nhật 2026-12-09: bỏ đọc/ghi map `Project.source_metadata.studio_project_imports`, dùng key hash + `HEAD` trên R2 quyết định reuse trước khi tìm/tạo asset theo storage key. Không tự xoá metadata cũ của project.
- Quy ước mới nhất: video `projects/<id>/artifacts/video_<24 ký tự hash>/media.<ext>`; ảnh `projects/<id>/artifacts/images_<24 ký tự hash>/logo.<ext>`; nhạc `projects/<id>/audio/music_<24 ký tự hash>/audio.<ext>`. Có SHA-256 nội dung thì dùng trực tiếp; chưa có thì dùng SHA-256 của chuỗi `studio_project_asset:<asset ID nguồn>`. Khi nguồn được bổ sung hash thật, kiểm tra cả key hash định danh cũ. Upload và import cùng tiền tố `video_` và cùng 24 ký tự đầu của hash; DB giữ checksum đầy đủ. Không thêm nhánh tương thích tên key cũ vì đang chạy local; không tự rename/xoá file đã có.
- Khoá row project đích để serialize các import đồng thời; lưu asset/kết quả trước settle. Lỗi rollback kiểm tra lại kết quả dưới khoá trước refund để không hoàn nhầm một retry đồng thời đã thành công. Copy dở dùng key ổn định, không tạo key mới mỗi lần thử.
- FE: `StudioVideoSourceDialog.tsx` dùng lại Publishing `VideoPicker`/`Cover`, chọn phiên bản, báo giá, loading/lỗi và focus trap hiện có. `useStudioMediaInsert.insertMedia` dùng chung cho upload và import, một bước edit tracks/undo. Timeline chỉ thêm callback mở modal ở nút Thêm video; kéo thả file máy giữ nguyên.
- UI cập nhật 2026-12-09 theo `ui-ux-pro-max`: header/icon theo theme cream–forest–lime của app; hai thẻ chọn nguồn có mô tả; thẻ project có thumbnail và nút Đổi; chọn phiên bản dùng `AppSelect` hiện có; dung lượng/phí tách rõ, footer xác nhận đồng bộ modal Publishing. Giữ nguyên API/billing; test modal/hook và 2 E2E bản gốc/render qua.
- Backend cập nhật 2026-12-09: 20 test trong `test_studio_project_import.py` và 13 test `test_studio_multi_source.py` qua (33 tổng). Có test object hash đã tồn tại nhưng chưa có row Asset, key cũ không cần map, hai asset nguồn cùng hash chỉ copy một lần và fallback được nâng cấp SHA-256. Hồi quy `test_s3_object_keys.py` (67), Publishing 9 test liên quan `project_video`/`upload_quote` trong `test_facebook_publish.py` đã qua ở lượt triển khai trước.
- Frontend: 72 test trong `StudioVideoSourceDialog.test.tsx`, `useStudioMediaInsert.test.tsx`, `StudioTimelineEditor.test.tsx` qua; TypeScript app, Vite build và oxlint các file mới/thay đổi liên quan qua.
- Playwright Chromium: 2 bài cho bản gốc/render qua; dùng fixture MP4 thật để xác nhận preview giải mã được, thêm clip, Undo/Redo, reload, xoá và thêm lại. API/storage/billing được mock trong E2E; ảnh modal lưu ở `frontend/test-results/studio-project-import-{source,render-done}.png`.
- Chưa nghiệm thu copy R2/render thật hoặc xoá project thật; không tạo phí/xoá dữ liệu của người dùng để kiểm tra. Không thay pipeline render. Chưa commit/push.

- Cập nhật đặt tên media 2026-12-09: API ảnh tính hash nội dung thay token ngẫu nhiên; persist ảnh dùng lại Asset/R2 khi checksum và size khớp, khoá project chống đăng ký trùng đồng thời. Ảnh vẫn đi qua API multipart ảnh tới Main, không chuyển sang luồng upload video hoặc đổi billing. 76 test backend liên quan upload/import/logo/profile/S3 qua; test upload video/nhạc có kiểm tra tiền tố tương ứng.
- Modal phiên bản chỉ hiển thị **Video gốc** và **Bản render mới nhất**, không đánh số hoặc liệt kê render cũ; giữ ID chính xác của render done mới nhất khi báo giá/import. 6 test modal đã qua.
