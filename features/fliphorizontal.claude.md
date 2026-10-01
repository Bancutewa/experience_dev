claude attach 50b100de    open in this terminal
# Lật ngang video (Horizontal Flip) — Studio

Nút trên thanh timeline Studio lật video trái ↔ phải như soi gương. Cả preview lẫn bản render đều lật. Trạng thái lật lưu theo từng project và lưu được vào Studio Settings Profile.

## Chốt

- **Thứ tự render:** `hflip` → blur → phụ đề → logo.
  - `hflip` là filter đầu tiên trên video.
  - Blur áp đúng vị trí nhìn thấy trên hình đã lật.
  - Phụ đề và logo không bị lật, chữ vẫn đọc xuôi.
- **Preview FE chỉ lật thẻ `<video>`.** Vùng blur không tự lật theo: đang che logo mà bấm lật thì người dùng tự kéo lại vùng mờ.
- **Khung ROI (OCR) có lật theo**, vì OCR đọc video gốc chưa lật.
- **Blur tự dò vùng phụ đề** tính trên video gốc, nên khi lật nó nằm ở vị trí đối xứng. Để nguyên, vì phụ đề thường nằm giữa màn hình.
- **Cờ lưu ở ba chỗ:**
  - document: `inspector.flipHorizontal`;
  - job render: `hflip`;
  - profile: `config.video.flipHorizontal`.

  Không cần migration, không đổi schema API.
- **Không làm:** lật poster, lật dải thumbnail timeline, lật trong worker OCR/subtitle_region, phím tắt, undo.

## Code

**Backend**
- `pipeline/editor.py`: `transform(hflip=False)` chèn `hflip` trước blur.
- `nodes/render/__init__.py`, `compute_services/render/run.py`: truyền `hflip` xuống.
- `application/studio_operations.py` `_dispatch_render`: đọc cờ từ Studio document. Không gửi qua render options, vì validator sẽ trả 422.
- `application/studio_document.py`: thêm `write_inspector_field`, dùng chung với `audioMix`.
- `application/studio_profile_apply.py`: profile có cờ lật thì ghi vào `inspector` của project mới.

**Frontend**
- `StudioTimelineEditor.tsx`, `StudioIcons.tsx`, `global.css`: nút lật ngay sau Undo, trạng thái active theo `aria-pressed`.
- `StudioContext.tsx`, `StudioContextValue.ts`: state `flipHorizontal`, PATCH qua `enqueuePersist`, gặp 409 thì thử lại 1 lần.
- `StudioVideoPlayer.tsx`: class `-scale-x-100` cho `<video>`, `mirrorX` cho ROI.
- `studioVideoLayout.ts`: thêm helper `mirrorX`.
- `StudioSettingsModal.tsx`, `api/studioProfiles.ts`, `AddSourceModal.tsx`: lưu và áp profile, chip "Lật ngang video", dòng tóm tắt khi chọn profile.
- `pages/Studio.tsx`, `i18n` vi/en.

**Test mới**
- Backend: `test_editor_hflip.py`, và thêm test vào `test_render_worker_process.py`, `test_studio_render_compute_dispatch.py`, `test_studio_profiles_api.py`.
- Frontend: `studioVideoLayout.test.ts`, `StudioContext.flipHorizontal.test.tsx`, và thêm test vào `StudioSettingsModal.test.tsx`.

## Nghiệm thu (28/09/2026)

| Test case | Kết quả |
|---|---|
| Nút lật trên timeline | ✅ Nằm sau Undo, tooltip vi/en, bấm vào thì active |
| Preview bật/tắt lật | ✅ Video lật; logo và phụ đề đứng yên, đọc xuôi |
| Reload trang | ✅ Giữ trạng thái lật |
| Vẽ blur trên hình đã lật | ✅ Lưu đúng vị trí nhìn thấy |
| Render thật | ✅ Job có `hflip=true`; output khớp nguồn đã lật; blur đúng chỗ vẽ; phụ đề đọc xuôi |
| Khung ROI (OCR) | ✅ Bật/tắt lật thì khung đi theo, luôn nằm trên đúng đoạn chữ |
| Profile | ✅ Lưu `video.flipHorizontal`, hiện chip trong modal Cài đặt |
| Modal thêm video khi chọn profile | ✅ Tóm tắt có "lật ngang video" |
| Test tự động | ✅ Test mới BE/FE pass; `npm run build` pass; 475 test Studio FE pass |

Các test fail có sẵn, không liên quan tới tính năng này:
- 15 test `AddSourceModal.roiBilling`: do commit #174 đổi nhãn OCR.
- 2 test `seoCrawlFiles` và 1 test S3: do line ending CRLF trên Windows.

## Lưu ý

- **Deploy worker cùng lúc với main.** Worker cũ bỏ qua cờ `hflip`, nên bản xuất sẽ lặng lẽ không lật mà không báo lỗi.
- **`compute_services/utils/cache.py` đang sửa tạm** (đổi `:` thành `_` trong đường dẫn cache) để worker chạy được trên Windows. **Không commit file này.**
- **Lỗi có sẵn, chưa sửa:** `enqueuePersist` gọi `void run.finally(...)`, nên mỗi lần lưu thất bại đều để lại một unhandled rejection.
