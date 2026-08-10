# Day 8 — Render video từ subtitle đã chỉnh trong Studio

> **Cập nhật theo code:** 2026-08-10
>
> **Estimate còn lại:** 6 giờ / 1 developer
>
> **Code app:** `tool-reup-video/frontend` và `tool-reup-video/backend`
>
> **Phụ thuộc:** Day 5–7 đã có timeline, sửa text, translated override và subtitle style trên UI

---

## 1. Mục tiêu

Khi user bấm **Generate full** trong Export, `full_output.mp4` phải burn đúng track đang thấy trong Studio:

- text gốc hoặc text dịch đã override;
- segment đã thêm/xóa;
- timing đã kéo/resize;
- font, size, màu, viền, vị trí và căn lề đã chọn.

Day 8 không thay render engine và không tạo API render mới. Phần còn thiếu là đồng bộ state đã chỉnh ở frontend thành file ASS trước khi gọi render hiện có.

---

## 2. Luồng code hiện tại

### Frontend

- `StudioContext.tsx` giữ `segments`, `subtitleStyle`, operation history và poll operation đang chạy.
- `Studio.tsx` giữ `translatedOverrides` và hiển thị preview bằng HTML overlay.
- `generateSubtitle()` hiện gọi `POST /studio/operations` với `node: "subtitle"`. Backend vì vậy đọc `transcript_output.json` hoặc `translate_output.json` trên disk, không đọc state React đã chỉnh.
- `renderSubtitleVideo()` chỉ gửi `subtitleOperation.id` hiện tại cho operation `render`.
- `importStudioAsset()` đã có sẵn trong context/API nhưng hiện chỉ được dùng khi user import file ở Assets panel.
- `StudioExportModal.tsx` đã có năm lựa chọn download, nút Generate full, trạng thái render và Download All (ZIP).

### Backend

Luồng chuẩn đang có:

```text
POST /api/projects/{id}/studio/assets
  node=subtitle + file ASS + input_operation_id tùy chọn
        ↓ tạo StudioOperation status=done, artifact=.ass
POST /api/projects/{id}/studio/operations
  { node: "render", input_operation_id: <subtitle operation id>, options: {} }
        ↓ commit operation queued trước
background Thread → studio_operations.run_operation()
        ↓ studio_nodes.run_render()
app.nodes.render.render_transform(aspect="", subtitle_path=ASS)
        ↓ FFmpeg/libass burn subtitle, giữ nguyên khung hình nguồn
studio/<render-operation-id>/full_output.mp4
```

Các contract cần giữ nguyên:

- route dùng `get_owned_project`; dependency phải cùng project, `done` và đúng node;
- import ASS tối đa 2 MiB, UTF-8, có dấu hiệu `[Script Info]` hoặc `Dialogue:`;
- link ASS nhập từ track dịch với `input_operation_id` của translate operation để backend đặt tên `translated_subtitle.ass`; track gốc link whisper operation để có `original_subtitle.ass`;
- render chỉ nhận một subtitle operation đã hoàn thành;
- frontend poll `GET /studio/operations/{operation_id}` khoảng 1.8 giây và download qua authenticated helper;
- artifact cuối là `full_output.mp4`; ZIP chỉ gom artifact mới nhất của từng `node` và không khởi chạy render.

---

## 3. Khoảng trống đã xác nhận

- `frontend/src/features/studio/studioAssBuilder.ts` **chưa tồn tại**.
- `generateSubtitle()` **chưa** build/upload ASS từ state Studio.
- `renderSubtitleVideo()` **chưa** tạo snapshot ASS mới trước mỗi lần render.
- Vì vậy MP4 hiện có thể bỏ mất edit text, translated override, add/delete, timing và style ở frontend.
- `TASKS.md` cũ đánh dấu 8.1–8.3 hoàn tất nhưng không khớp code; checklist mới bên dưới là nguồn trạng thái đúng.

---

## 4. Thiết kế tối thiểu

Chụp một snapshot ASS ở thời điểm user yêu cầu export:

```text
Studio state hiện tại
  → buildAssFromStudioState(...)
  → File("original_subtitle.ass" | "translated_subtitle.ass")
  → importStudioAsset(node="subtitle", inputOperationId=<whisper|translate id>)
  → nhận subtitle operation status=done
  → startStudioOperation(node="render", input_operation_id=<id vừa nhận>)
  → poll đến done/failed
  → download full_output.mp4
```

Không tìm “latest subtitle” từ history để render vì có race và có thể lấy artifact cũ. Hàm export phải dùng trực tiếp operation vừa trả về từ `importStudioAsset`.

Không sửa backend ASS generator cho luồng này: frontend là nơi duy nhất đang có đầy đủ edit chưa lưu. Backend tiếp tục làm trust boundary, lưu artifact và burn video.

---

## 5. Kế hoạch triển khai

### 8.1 — Tạo ASS snapshot từ Studio state — `2.0h`

**Files:**

- Tạo `frontend/src/features/studio/studioAssBuilder.ts`.
- Tái sử dụng `StudioSegment`, `SubtitleStyle` và `translatedTextAt`; không thêm dependency.

**Việc:**

- [x] Tạo `buildAssFromStudioState({ segments, subtitleStyle, textMode, translatedResult, translatedOverrides })` trả về string UTF-8.
- [x] Với `textMode: "original"`, lấy `segment.text`; với `"translated"`, lấy đúng override/translation đang dùng cho preview.
- [x] Bỏ segment rỗng; reject timing không hợp lệ; sort bản copy theo `start` và không mutate state.
- [x] Format thời gian `H:MM:SS.cc`, gồm trường hợp làm tròn qua phút/giờ.
- [x] Escape ASS theo cách FFmpeg dùng cho backslash, `{`, newline và không cho text tạo thêm override/`Dialogue:` ngoài ý muốn.
- [x] Sinh header ASS v4.00+ với `PlayResY/LayoutResY` là `1920`; `PlayResX/LayoutResX` đổi theo aspect ratio metadata của video (`1080` cho 9:16, `1920` cho 1:1, `3413` cho 16:9).
- [x] Map các style có ASS equivalent: Fontname, Fontsize, PrimaryColour, OutlineColour, background alpha, Bold, Italic, Underline, Spacing, Outline, Alignment 1–9 và MarginV.
- [x] Ghi rõ giới hạn không thể map 1:1: line spacing, rounded background, CSS blur/glow và font availability.

**Done when:** ASS sinh ra mở được bằng libass/FFmpeg và các Dialogue phản ánh đúng text/timing hiện tại.

**Mapping đã chốt sau khi đối chiếu ASS v4+/libass:**

| Studio state | ASS output | Ghi chú |
|---|---|---|
| `segment.start/end` | `Dialogue Start/End` | Làm tròn centisecond; event cực ngắn có tối thiểu 0.01 giây |
| original/translated override | `Dialogue Text` | Apply `textCase`, escape newline/braces/backslash trước khi ghi |
| `fontFamily` | `Fontname` | Render đúng khi font tương ứng có trên máy backend |
| `fontSize` | `Fontsize` | Canvas preview luôn cao 640 logical px và ASS cao 1920 px, nên nhân 3; default Studio 20px luôn chiếm 3.125% chiều cao ở 9:16, 1:1 và 16:9 |
| bold/italic/underline | `Bold/Italic/Underline` | ASS dùng `-1` cho true, `0` cho false |
| `color` | `PrimaryColour` | `#RRGGBB` → `&H00BBGGRR` |
| outline color/width | `OutlineColour/Outline` | Width đổi từ preview px sang script px bằng hệ số 3 |
| background color/opacity | layer `Background`, `BorderStyle=3` | Alpha ASS đảo chiều; tách layer để không làm mất stroke chữ |
| `characterSpacing` | `Spacing` | Nhân 3; hỗ trợ cả giá trị âm |
| align + position | `Alignment` 1–9 | Numpad mapping: bottom 1–3, middle 4–6, top 7–9 |
| preset stroke/shadow/glow | outline/shadow hoặc effect layer | Stroke map trực tiếp; blur/glow là xấp xỉ gần nhất của libass |
| `lineSpacing` | Không có field ASS chuẩn tương đương | Builder báo lỗi khi khác 0 để không âm thầm xuất sai preview |

ASS chuẩn không hỗ trợ rounded background như CSS. Background dùng opaque-box layer nên hình học góc/padding có thể khác nhẹ. Font Inter/Roboto/Arial cũng cần được cài trong môi trường render; chỉ ghi đúng `Fontname` vào ASS chưa bảo đảm máy backend có font đó.

### 8.2 — Đồng bộ ASS rồi mới render — `1.5h`

**File:** `frontend/src/pages/Studio.tsx`.

**Việc:**

- [x] Lấy `importStudioAsset` từ `useStudio()`.
- [x] Dùng `subtitleInputOperation` làm nguồn duy nhất để xác định `textMode`: node `translate` là translated, node `whisper` là original.
- [x] Cập nhật subtitle overlay dùng cùng `textMode`; lựa chọn source, preview, ASS download và MP4 không được lệch nhau.
- [x] Build ASS, tạo `File` đúng tên và upload với `node: "subtitle"`.
- [x] Gửi `inputOperationId` tương ứng (`translateOperation.id` hoặc `whisperOperation.id`) để giữ đúng lineage và filename backend.
- [x] Trong `renderSubtitleVideo()`, chờ import hoàn tất rồi truyền **ID operation vừa tạo** vào render; không dùng `subtitleOperation` cũ.
- [x] Khóa double click trong toàn bộ chuỗi upload + render; hiển thị lỗi import/render và luôn reset loading trong `finally`.
- [x] Nếu không có segment hợp lệ hoặc thiếu operation nguồn tương ứng, chặn render với thông báo rõ ràng.
- [x] Giữ `generateSubtitle()` cho chức năng tạo/download ASS, nhưng chuyển nó sang cùng helper snapshot để ASS export và MP4 không khác nhau.

**Done when:** mỗi lần Generate full tạo một ASS snapshot mới và render operation trỏ chính xác tới snapshot đó.

### 8.3 — Trạng thái Export và artifact — `1.0h`

**Files:** `frontend/src/pages/Studio.tsx`, `frontend/src/features/studio/StudioExportModal.tsx`.

**Việc:**

- [x] Dùng trạng thái riêng cho bước `Preparing subtitle…` và `Rendering…`, hoặc một label tuần tự rõ nghĩa.
- [x] Sau khi import, danh sách ASS và Assets panel nhận operation mới qua `applyOperation`; sau render, MP4 mới thay bản cũ theo history newest-first.
- [x] Không đánh dấu MP4 cũ là current sau khi đã tạo ASS snapshot mới. Full video chỉ `Ready` khi render operation `done` có `input_operation_id` khớp subtitle snapshot tương ứng; khóa download cũ trong lúc chuẩn bị/render bản mới.
- [x] Chỉ enable Download khi operation `done` có artifact; tiếp tục dùng `downloadAuthorizedMedia`.
- [x] Giữ đúng năm lựa chọn Export hiện có. Không thêm nút/format export ngoài scope.
- [x] Giữ Download All (ZIP), nhưng không mô tả ZIP như thao tác render và không coi ZIP là điều kiện hoàn thành luồng MP4.

### 8.4 — Regression backend tối thiểu — `0.5h`

**File:** `backend/tests/test_studio_asset_import.py` hoặc `backend/tests/test_studio_operations.py`.

- [x] Thêm một test: import ASS liên kết translate → tạo render từ operation vừa import → mock `run_render` → assert đầu vào là ASS vừa upload và output là `full_output.mp4`.
- [x] Giữ các test owner scope, validation và artifact download hiện có; chỉ sửa backend nếu test chứng minh contract đang sai.

### 8.5 — Verification end-to-end — `1.0h`

- [ ] `cd tool-reup-video/frontend && npm.cmd run build`.
- [ ] `cd tool-reup-video/frontend && npm.cmd run lint`; phân biệt warning có sẵn với lỗi mới.
- [ ] Chạy backend Studio regression suite trong `.venv`.
- [ ] Chạy `git diff --check` riêng trong nested repo `tool-reup-video` và kiểm tra diff tài liệu riêng.
- [ ] Manual: sửa text gốc, timing, add/delete và style → Generate full → kiểm tra MP4.
- [ ] Manual: sửa translated override → Generate full → kiểm tra MP4 dùng bản dịch mới, không dùng JSON cũ.
- [ ] Reload Studio và xác nhận operation/artifact mới vẫn xuất hiện trong history/download.

---

## 6. Tiêu chí hoàn thành

- MP4 burn đúng text/timing/track/style từ snapshot Studio tại thời điểm bấm Generate full.
- Render operation trỏ tới subtitle operation vừa import, không thể vô tình dùng ASS cũ.
- Backend ownership, validation, background execution và artifact contract không bị nới lỏng.
- Build/lint/backend tests/diff check đạt; manual QA xác nhận bằng video đầu ra thật.

---

## 7. Ngoài phạm vi Day 8

- Save toàn bộ Studio draft lên backend, autosave, revision conflict UI.
- Waveform, multi-track, undo/redo, animation subtitle hoặc template marketplace.
- Thay FFmpeg/libass, thêm ASS player frontend hoặc thêm dependency chỉ để build text file.
- Progress phần trăm thật từ FFmpeg: operation hiện chỉ có queued/running rồi 100% khi done.
- Render nhiều subtitle track cùng lúc hoặc mux subtitle mềm vào container.
