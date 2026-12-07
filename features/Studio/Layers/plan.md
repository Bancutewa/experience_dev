# Plan: Hệ thống Layer cho Studio

> Mục tiêu: chuyển Studio từ "1 video + các tab công cụ" sang **timeline nhiều layer** như CapCut. Mỗi layer độc lập, chỉ ràng buộc với nhau qua thời gian trên timeline, và bật/tắt được từng layer.

---

## 1. Các loại layer

| # | Layer | Nội dung | Chỉnh sửa ở đâu |
|---|---|---|---|
| 1 | **Video nguồn** | Video gốc (sau này cắt thành nhiều clip) | Modal Video |
| 2 | **Transcript** | Lời thoại gốc (segment), bật thì đốt lên video thành phụ đề tiếng gốc | Tab *Lời thoại* + modal Transcript |
| 3 | **Dịch** | Lời thoại đã dịch, bật thì đốt lên video thành phụ đề tiếng dịch | Tab *Dịch* / *Phụ đề* + modal Dịch |
| 4 | **Lồng tiếng** | Các clip audio TTS | Tab *Lồng tiếng* + modal Âm thanh |
| 5 | **Hình ảnh** | Ảnh/logo đè lên video | Modal Hình ảnh |
| 6 | **Chữ** | Text tự do đè lên video | Modal Chữ |
| 7 | **Làm mờ** | Vùng blur theo thời gian, **chỉ làm mờ video gốc** | Modal Làm mờ |
| 8 | **Âm thanh** | File mp3 người dùng chèn thêm (nhạc nền…) | Modal Âm thanh |

- **Layer nào cũng hiện lên video được.** Bật cả Transcript và Dịch thì ra phụ đề song ngữ, nên **mỗi layer có kiểu chữ và vị trí riêng** (để hai dòng không đè lên nhau).
- **Nhóm "dữ liệu"** (Transcript, Dịch, Lồng tiếng): **mỗi loại chỉ có 1 layer**. Chạy lại (ví dụ bấm dịch lại) thì file mới thay file cũ, giống hiện tại. Vẫn giữ **tab bên trái** để sửa danh sách câu. Layer trên timeline dùng để hiển thị và bật/tắt.
- **Backend tự tạo layer** khi transcript, dịch hoặc TTS chạy xong; nếu layer đã có thì giữ nguyên layer đó, chỉ thay nội dung.
- **Nhóm "overlay"** (Hình ảnh, Chữ, Làm mờ, Âm thanh, Video chèn thêm): **chỉ là layer**, sửa trong modal. **Giữ 3 tab `blur`, `image`, `text`**; mỗi tab có nút bấm thêm layer mới của loại đó (thay cho nút "+").

---

## 2. UI

### 2.1 Timeline (viết lại, bỏ `@xzdarcy/react-timeline-editor`)
Học theo cấu trúc OpenReel (MIT), chỉ lấy những phần Studio cần:
- `TimeRuler` · `Playhead` (dùng `translateX`) · `TrackHeader` · `TrackLane` · `ClipItem` · `timelineStore` (zoom/cuộn)
- Kéo/resize clip cập nhật theo `requestAnimationFrame`, đến khi thả chuột mới ghi vào state.
- Giữ nguyên các tính năng đang có: đồng bộ đầu phát với video, tua, tự cuộn khi phát, zoom 1–32x, Ctrl+lăn chuột, chọn segment, màu theo trạng thái giọng.

### 2.2 Track header (mỗi layer)
`[👁 bật/tắt] [🔒 khóa] [🔇 tắt tiếng (layer có audio)] Tên layer`
- **Tắt** = ẩn khỏi preview **và** khỏi bản xuất (giống CapCut).
- **Khóa** = không kéo/sửa được trên timeline.
- Kéo header để đổi thứ tự layer, quyết định layer nào đè lên layer nào.

### 2.3 Modal layer (panel bên phải, như CapCut)
Bấm vào layer/clip → mở panel của đúng loại đó. Tận dụng component đang có:

| Layer | Nội dung modal | Component hiện có |
|---|---|---|
| Video | Zoom/Scale, vị trí, xoay, độ mờ, crop, lật, tỉ lệ canvas + nền, tốc độ, âm lượng gốc | `StudioCanvasControl`, `StudioSpeedControl`, `StudioAudioMixer` |
| Transcript / Dịch | Kiểu cài sẵn, font, định dạng, màu, vị trí (riêng từng layer); nội dung câu đang chọn | `StudioSubtitleStyleForm`, `StudioDialoguePanel` (rút gọn) |
| Lồng tiếng | Âm lượng, giọng, tốc độ câu | `StudioDubConfig`, `StudioVoicePicker` |
| Hình ảnh | Ảnh, vị trí, scale, độ mờ, thời gian hiện | `StudioImagePanel` |
| Chữ | Nội dung, kiểu chữ (dùng chung form với phụ đề) | `StudioTextPanel` |
| Làm mờ | Vùng, độ mờ, thời gian | `StudioBlurPanel` |

### 2.4 Tính năng nền tảng đi kèm
- **Undo/Redo** (Ctrl+Z / Ctrl+Y): học theo `action-history.ts` của OpenReel, mỗi thao tác lưu kèm action ngược, kéo một lần chỉ thành một bước undo.
- **Phím tắt**: Space (phát), Ctrl+B (tách), Delete, Ctrl+C/V/D, ←/→ (lùi/tiến 1 khung hình).
- Có undo rồi mới bật tách segment thoại (Ctrl+B).

---

## 3. Backend: lưu layer thế nào

### 3.1 Hiện trạng (đã có sẵn, nên tận dụng)
- Bảng **`studio_documents`**: mỗi project 1 dòng, gồm `document_json` (JSON) và `revision` (khóa lạc quan: PATCH sai revision thì trả 409).
- `document_json` **đã có sẵn field `tracks: []` nhưng chưa dùng**.
- Dữ liệu nặng được lưu ra **file JSON** trong `storage/projects/{id}/studio/`: `transcript.json`, `translate.json`, `tts_manifest.json`, `blur.json`, `logo.json`, kiểu phụ đề. Render, export-zip, export gate và các badge "ready" đều đọc các file này.
- Có PATCH từng phần: `segmentUpdates`, `dubUpdates` (chỉ gửi những câu đã sửa).

### 3.2 So sánh 3 cách

| Cách | Ưu | Nhược |
|---|---|---|
| **A. Bảng riêng** `studio_layers` (+ `studio_layer_items`) | Truy vấn, sửa từng layer | Phải đồng bộ nhiều dòng với undo/redo; render vẫn phải gom thành 1 bản chụp toàn timeline; cần migration; khó giữ đúng revision |
| **B. 1 file JSON, lưu URL vào DB** | Không giới hạn kích thước | Mất tính nguyên tử và revision; thêm bước đọc/ghi file; dễ lệch giữa DB và file |
| **C. Lai: khung layer trong `document_json.tracks`, nội dung nặng giữ trong file** ✅ | Dùng lại bảng, revision và PATCH đang có; **không cần migration**; undo/redo chỉ thao tác trên 1 document; render đọc 1 bản chụp | Phải giới hạn kích thước `tracks` (đã có giới hạn 256 KiB) |

### 3.3 Đề xuất: cách C

```jsonc
// studio_documents.document_json.tracks
[
  { "id": "trk_video",  "type": "video",      "name": "Video",     "order": 0, "enabled": true, "locked": false, "muted": false,
    "clips": [{ "id": "c1", "src": "source", "start": 0, "in": 0, "out": 120.5,
                "transform": { "x": 0, "y": 0, "scale": 1, "rotation": 0, "opacity": 1, "crop": null } }] },
  { "id": "trk_tr",     "type": "transcript", "order": 1, "enabled": false, "sourceFile": "transcript.json", "style": { /* kiểu phụ đề */ } },
  { "id": "trk_vi",     "type": "translate",  "order": 2, "enabled": true,  "sourceFile": "translate.json",  "style": { /* kiểu phụ đề */ } },
  { "id": "trk_dub",    "type": "dub",        "order": 3, "enabled": true,  "sourceFile": "tts_manifest.json" },
  { "id": "trk_img1",   "type": "image",      "order": 4, "enabled": true,  "clips": [/* StudioLogoRegion type "image" */] },
  { "id": "trk_txt1",   "type": "text",       "order": 5, "enabled": true,  "clips": [/* StudioLogoRegion type "text" */] },
  { "id": "trk_blur1",  "type": "blur",       "order": 6, "enabled": true,  "clips": [/* StudioBlurRegion */] }
]
```
- Clip Ảnh / Chữ / Làm mờ **dùng nguyên field của region cũ** (`StudioLogoRegion` / `StudioBlurRegion`), thời gian là `startTime` / `endTime` (không phải `start` / `end` như clip video/audio). Nhờ vậy sync qua lại `logo.json` / `blur.json` không mất dữ liệu.
- PATCH: ngoài `document` (cả draft), có thêm kiểu `{ base_revision, tracks }` chỉ thay mảng layer, giữ phần còn lại của draft.
- **Trong DB** (`tracks`): id, loại, tên, thứ tự, bật/tắt/khóa/tắt tiếng, clip video, clip overlay (ảnh, chữ, blur: ít và nhẹ).
- **Trong file** (giữ nguyên như hiện tại): danh sách segment Transcript, Dịch, Lồng tiếng, vì có thể tới hàng nghìn câu và đã có PATCH từng phần. Layer chỉ trỏ tới file qua `sourceFile`.
- Ảnh vẫn lưu trên S3 dạng `s3:asset:{id}` như logo hiện tại.

### 3.4 Các điểm backend phải xử lý
1. **Schema**: thay `tracks: list[dict]` bằng model Pydantic `StudioTrack` (theo loại), có giới hạn số layer và số clip.
2. **Project cũ**: không chạy migration DB. Khi `GET /studio` mà `tracks` rỗng thì dựng `tracks` mặc định từ các file đang có (transcript, translate, dub, blur, logo); lần PATCH sau sẽ lưu lại.
3. **Chuyển blur/logo vào layer**: `blur.json` và `logo.json` chuyển thành clip của layer Làm mờ / Hình ảnh / Chữ. **Giữ 2 file cũ một thời gian** để đọc (dựng layer cho project cũ, đọc dự phòng), sau đó mới bỏ.
4. **Render** (`editor.py` → `transform()`):
   - **Layer tắt bị loại khỏi bản xuất**: không đốt phụ đề, không trộn dub, không blur, không chèn ảnh/chữ.
   - Ghép các lớp đè **theo `order`** thay vì thứ tự cố định như hiện nay.
   - Layer Làm mờ **chỉ làm mờ video gốc** (layer Video nguồn), không làm mờ video chèn, ảnh, chữ, phụ đề, dù nằm ở thứ tự nào.
   - Mỗi layer Transcript / Dịch đang bật là **một dòng phụ đề riêng** (một file `.ass` hoặc một style trong cùng file), theo kiểu chữ của layer đó. Hiện tại chỉ đốt được 1 nguồn và 1 kiểu (`subtitle_style` chung) nên cần sửa.
   - Áp transform/crop/độ mờ của clip video.
5. **Export gate / báo giá**: điều kiện "đã sẵn sàng xuất" phải xét theo layer đang bật (ví dụ tắt layer dub thì không bắt buộc phải lồng tiếng xong).
6. **Khi operation chạy xong** (transcript/dịch/TTS): **BE tự tạo layer** nếu chưa có; chạy lại thì giữ layer cũ (giữ nguyên bật/tắt, thứ tự), chỉ thay file nội dung. Automation (`studio_automation`) và bản mobile vì thế cũng có layer.
7. **Các endpoint đang ghi trực tiếp vào blur/logo** như `profile-logos` và subtitle-region: phải ghi vào layer.
8. **Revision**: undo/redo chỉ ở FE. Mỗi lần thay đổi thì PATCH document (debounce) kèm `base_revision`; giữ nguyên cách xử lý 409.
9. **Mobile Studio**: tối thiểu phải đọc được `tracks` và bật/tắt layer, không bị lỗi với project đã có layer.
10. **Test**: dựng tracks mặc định cho project cũ, render bỏ qua layer tắt, ghép theo thứ tự, PATCH bị 409.

### 3.5 Cắt video (tham khảo OpenReel)

**Không copy file, không thêm field mới.** Mỗi clip chỉ ghi "lấy đoạn nào của file nào, đặt ở đâu trên timeline". Tách clip là tách 1 phần tử trong `clips` thành 2 phần tử cùng trỏ một file.
- `src`: file nguồn (`source` = video gốc, `s3:asset:{id}` = file người dùng chèn thêm)
- `start`: vị trí trên timeline (giây)
- `in` / `out`: đoạn lấy từ file nguồn (giây)

OpenReel làm y như vậy: `prepareClipSplit` / `createClipFragment` trong `packages/core/src/editing/clip-fragments.ts`. Clip trái giữ id cũ, clip phải id mới, `in` của clip phải = `in` cũ + độ lệch × tốc độ.

```
File nguồn (không copy):  [=========== source.mp4 60s ===========]
Timeline trước:   |──────────── c1 (0 → 60) ────────────|
Cắt tại 20, 40:   |── c1 ──|── c2 ──|── c3 ──|
Xóa c2:           |── c1 ──|── c3 ──|          ← clip video phía sau dồn lên, video còn 40s
```
```jsonc
"clips": [
  { "id": "c1", "src": "source", "start": 0,  "in": 0,  "out": 20 },
  { "id": "c3", "src": "source", "start": 20, "in": 40, "out": 60 }
]
```

**Layer Video nguồn luôn dính liền (chốt 2026-12-04):**
- Clip đầu: `start = 0`. Clip sau: `start` = end của clip trước = `start_trước + (out_trước − in_trước)`. Không bao giờ có khoảng trống.
- Kéo clip trong layer = **đổi thứ tự**, các clip tự xếp liền lại.
- Kéo mép cắt đầu/cuối clip (đổi `in`/`out`) thì các clip phía sau **dồn theo**.
- Kéo clip sang layer khác thì chỗ trống **dồn lại**.
- Luật "nhảy sát mép trước/sau" bên dưới chỉ áp cho các layer khác.

**Kéo thả clip (các layer khác):**
- **Thả trong cùng một layer, chồng lên clip khác:** không cho chồng. Clip **nhảy sát mép trước hoặc sau** clip bị chồng (phía gần điểm thả hơn). Nếu chỗ đó không đủ trống thì clip **quay về vị trí cũ**.
- **Thả lên vùng trống phía trên các layer:** **tạo layer mới** cùng loại, đặt clip vào đó. Layer mới nằm trên cùng nên đè lên các layer dưới.
- **Thả vào một layer khác đang có:** được phép trùng thời gian với clip ở layer khác (layer trên đè lên layer dưới); trong layer đích vẫn áp dụng quy tắc không cho chồng như trên.
- So chồng nhau theo **thời gian trên timeline**: clip nằm ở `start` → `start + (out − in)`, không so với `out`.

**Khi xóa đoạn giữa:**
- **Clip cùng layer video dồn lên** để lấp chỗ trống.
- **Các layer khác không dồn** (Transcript, Dịch, Lồng tiếng, Làm mờ, Ảnh, Chữ giữ nguyên thời gian). Người dùng tự kéo cho khớp, nên trên UI cần cho phép chọn nhiều segment rồi kéo cả cụm.

**Render (ffmpeg):**
1. Layer video chính: mỗi clip mở file bằng `-ss in -t (out-in)`, rồi `setpts=PTS-STARTPTS` / `asetpts` và nối bằng `concat`. Cách này giống `buildConsolidateArgs` trong `apps/desktop/src/main/project-manager/ffmpeg-args.ts` của OpenReel.
2. Layer video / ảnh đè lên: `trim`, rồi `setpts=PTS-STARTPTS+start/TB`, `scale`, `overlay=…:enable='between(t,start,end)'`.
3. mp3 đè lên: `atrim`, rồi `adelay=start`, rồi `amix`.
4. Kết quả sau bước nối đi tiếp vào pipeline hiện tại (blur, phụ đề, logo, canvas). Có thể tận dụng `_segment_plan` / `_transform_in_parts` đang có trong `editor.py`.

### 3.6 Lưu và Undo/Redo

**Lưu:** không có nút Lưu. Mọi thao tác sửa state ở FE, đợi ~1s không thao tác thì PATCH `tracks` kèm `base_revision`.

**Undo/Redo:** chỉ ở FE (RAM), DB không lưu lịch sử.
- Mỗi bước ghi **phần tử bị đổi, trước/sau** (không chụp cả document):
  `{ label, edits: [{ layer, clip, before, after }] }`
- Ctrl+Z: áp `before` rồi PATCH như một lần sửa bình thường. Ctrl+Y: áp `after` rồi PATCH.
- Kéo một lần = 1 bước. Tải lại trang thì mất lịch sử (dữ liệu vẫn còn trong DB).
- Sửa câu thoại (trong file): undo gửi `segmentUpdates` cho đúng câu đó.

**Không đưa vào lịch sử:** chạy dịch / TTS / tải file (tốn credit), layer do BE tự tạo. Undo thêm clip thì file vẫn ở S3; redo gắn lại, không tải lại, không trừ credit.

**Xung đột 409** (BE vừa sửa `tracks`, ví dụ tự tạo layer khi dịch xong):
1. FE tải document mới nhất.
2. Áp lại các thay đổi chưa lưu (vì lịch sử ghi theo phần tử).
3. PATCH lại với revision mới; giữ nguyên lịch sử undo.

---

## 4. Lộ trình

| GĐ | Nội dung | Đụng tới | Xong khi |
|---|---|---|---|
| **1** | **Timeline mới** viết theo OpenReel, thay `@xzdarcy/react-timeline-editor`. Giữ nguyên tính năng cũ (2 hàng phụ đề/dub). Kèm **undo/redo** (RAM, ghi trước/sau từng phần tử, 3.6) + **phím tắt** (Ctrl+Z/Y, Space, Delete…) | FE | Timeline cũ gỡ bỏ, mọi thao tác hiện có chạy được, undo/redo đúng |
| **2** | **Schema `tracks`** trong `document_json` (không migration) + dựng tracks mặc định cho project cũ + PATCH `tracks` kèm `base_revision` + **BE tự tạo layer** khi transcript/dịch/TTS xong + đọc `blur.json`/`logo.json` thành layer | BE | API trả/nhận `tracks`, project cũ mở được, test pass |
| **3** | **UI layer**: timeline đọc `tracks`; header bật/tắt, khóa, tắt tiếng; bấm layer → modal theo loại (dùng lại panel có sẵn, 2.3); giữ 3 tab Làm mờ/Ảnh/Chữ, mỗi tab có nút thêm layer; style chữ riêng cho layer Transcript/Dịch; **lưu tự động** (~1s, 1 PATCH một lúc, 409 → tải lại + áp lại) | FE | Sửa layer nào cũng lưu DB, tải lại trang vẫn giữ |
| **4** | **Render theo layer**: bỏ layer tắt, đè theo `order`, phụ đề từ Transcript và/hoặc Dịch theo style từng layer, ảnh/chữ/làm mờ theo layer | BE (render) | File xuất khớp những gì thấy trên preview |
| **5** | **Cắt ghép clip video**: tách Ctrl+B, sao chép/dán/nhân bản/xóa, xóa đoạn giữa thì dồn (chỉ layer video), kéo thả theo luật 3.5, crop, zoom/xoay/vị trí, độ mờ. Render: `-ss in -t (out−in)` + `concat` | FE + BE (render) | Cắt/ghép/zoom xuất ra đúng |
| **6** | **Chèn nhiều nguồn** video/mp3/ảnh: thả file → tải ngay lên R2 (multipart, preview bằng blob URL), xong mới ghi clip vào `tracks`; tính credit; dọn asset mồ côi. Render overlay `trim/setpts/overlay enable`, mp3 `atrim/adelay/amix` | FE + BE | Chèn file khác, xuất ra đúng, credit trừ đúng |

| **7** | **Timeline lite / nâng cao**: nút "Edit nâng cao" trên timeline, mặc định lite (video + phụ đề, như timeline cũ), nâng cao = timeline layer hiện tại; 2 component nhận chung data. **Gộp render về một luồng**: bỏ luồng cũ, sửa thẳng vào render hiện có (không giữ file/nhánh render song song) | FE + BE | Người dùng phổ thông thấy timeline đơn giản; render chỉ còn một luồng |

Thứ tự: theo CLAUDE.md, contract đổi thì làm backend trước, nên **GĐ 2 xong trước GĐ 3**. GĐ 1 làm song song được với GĐ 2 vì chưa đổi contract.

Chia task chi tiết: [`README.md`](README.md) (mỗi giai đoạn = 1 epic E1–E7).

---

## 5. Đã chốt (2026-12-03)

1. Transcript / Dịch / Lồng tiếng **mỗi loại 1 layer**; chạy lại thì file mới thay file cũ như hiện tại.
2. **Không có layer Phụ đề riêng.** Layer Transcript và layer Dịch tự hiện chữ lên video khi bật; bật cả hai thì ra phụ đề song ngữ.
3. **Layer tắt bị loại khỏi bản xuất.**
4. **Backend tự tạo layer** khi transcript / dịch / TTS chạy xong.
5. **Giữ `blur.json` / `logo.json` một thời gian** rồi mới bỏ.
6. **Hình ảnh / Chữ / Làm mờ: mỗi lần bấm nút thêm layer là một layer mới.** Nút nằm trong tab tương ứng; **giữ 3 tab**, không dùng nút "+" (chốt 2026-12-04).
7. **Bật layer Transcript thì chữ gốc hiện lên video** (giữ khả năng hiện tại: operation `subtitle` nhận nguồn `whisper` hoặc `translate`).
8. **Cắt video không copy file**: tách clip = 2 phần tử trong `clips` cùng `src`, khác `in`/`out`.
9. **Xóa đoạn giữa: chỉ clip trong layer video dồn lên**, các layer khác giữ nguyên, người dùng tự kéo.
10. **Cùng một layer không cho clip chồng nhau**: thả chồng thì clip nhảy sát mép trước/sau, không đủ chỗ thì quay về. **Thả lên vùng trống phía trên thì tạo layer mới.**

11. **Có layer Âm thanh (mp3)**, mỗi lần "+" là một layer mới.
12. **Layer Làm mờ chỉ làm mờ video gốc.**
13. **Upload**: chỉ nhận định dạng hệ thống đang hỗ trợ; dung lượng tối đa theo gói của user (`entitlement.max_file_bytes`).
14. **Credit file chèn thêm**: dùng key `source.storage` như upload video nguồn (quote → reserve → settle/release). **Hỏi xác nhận mỗi lần thêm file.**

Chốt thêm khi làm E2 (2026-12-03):

15. **Luật chuyển tiếp (bỏ khi E3 xong):** PATCH `document` có `blurRegions` / `logoRegions` (tab Blur / Logo cũ gửi) thì regions đó thắng `tracks` client gửi kèm, và được đưa vào layer: region về layer đang chứa clip cùng id, id mới vào layer đầu tiên cùng loại (chưa có thì tạo), region bị bỏ thì xóa clip.
16. **PATCH `{ base_revision, tracks }`** ở top-level là kiểu lưu riêng cho autosave timeline (E3); không gửi kèm `document`.
17. **Project cũ / file cũ → layer:** mỗi loại (Làm mờ từ `blur.json`, Hình ảnh và Chữ từ `logo.json` theo `type`) là **1 layer chứa mọi region làm clip**, không tách 1 region = 1 layer (tự-blur phụ đề sinh 1 region mỗi câu). Clip giữ nguyên field region cũ (`startTime` / `endTime`). Ghi ngược ra file: `enabled` của region = layer bật **và** clip bật. BE không kiểm tra clip chồng nhau trong layer (luật không chồng chỉ áp khi kéo thả ở FE).

Chốt cho sau này (2026-12-04, E7):

18. **Timeline lite / nâng cao:** 1 nút trên timeline, mặc định lite (video + phụ đề, như timeline cũ); nâng cao = timeline layer hiện tại. 2 component riêng nhận chung data (`tracks`, câu thoại, undo/redo); lite chỉ ít chức năng hơn, dành cho người dùng phổ thông.
19. **Bỏ luồng render cũ:** sửa thẳng vào code render hiện có, không giữ file / nhánh render mới song song (gộp `studio_render_layers.py` vào `_create_render_job`, bỏ nhánh `text_overlay_ass` / `blur.json` / `logo.json`). Đây là thay đổi code, không phải vá thêm.

20. **Layer Video nguồn luôn dính liền:** `start` clip sau = `start + (out − in)` của clip trước, clip đầu ở 0. Kéo trong layer = đổi thứ tự; cắt mép hay chuyển clip đi thì clip sau dồn theo. Không có khoảng trống nên không cần luật xuất đoạn trống (chốt 2026-12-04).

Mock dữ liệu sau khi chốt: [`mock.jsonc`](mock.jsonc).
