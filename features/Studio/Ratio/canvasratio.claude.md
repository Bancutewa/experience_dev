claude --resume 82830bfd-1619-4568-8492-6fb5a165d02d

# Khung hình (Ratio / Canvas) — Studio

Nút **Ratio** trong Studio đổi khung video khi xuất: giữ **Gốc** hoặc chuyển thành **9:16** (1080×1920). Video được đặt vào giữa khung, phần còn trống lấp bằng **nền đen** hoặc **chính video đó làm mờ**. Sub, logo, text đặt được ở bất kỳ đâu trên khung, kể cả trên dải nền.

Nghiên cứu, benchmark và các lựa chọn đã cân nhắc nằm ở `features/Studio/Ratio/research.md`. Doc đó viết trước khi code, nên phần thanh kéo độ mờ và mục quy đổi toạ độ ở §6 đã **không còn đúng**; file này mới là bản chốt.

## Chốt

- **Tỉ lệ:** Gốc, 16:9 (1920×1080), 4:3 (1440×1080), 9:16 (1080×1920), 3:4 (1080×1440); thêm 2026-10-09, xem `features/Studio/Ratio/canvas_ratio_more.claude.md`. Panel Ratio là danh sách dọc có ✓ và icon khung giống CapCut. Bảng kích thước ở FE và BE cùng tên `ASPECT_DIMS`. BE còn có 1:1 từ tính năng cắt khung cũ; FE chỉ liệt kê những tỉ lệ cho chọn, theo đúng thứ tự hiện trong panel. Nền mờ dùng ảnh nhỏ cố định 135×240 cho mọi khung, nên khung ngang nhoè ngang hơn preview; đã chấp nhận. Muốn thêm tỉ lệ thì thêm vào `ASPECT_DIMS` ở FE, và ở BE nếu BE chưa có.
- **Nền:** đen hoặc mờ. Độ mờ **cố định 60**, không có thanh kéo.
- **Lưu theo từng project**, giống flip, không vào Studio profile. Document lưu `inspector.canvas = { ratio, background }`.
- **Hai hệ toạ độ:**
  - Theo **video**: flip, blur vùng, khung ROI của OCR.
  - Theo **canvas**: sub, logo, text.
- **Đổi tỉ lệ thì không quy đổi toạ độ.** Vị trí giữ nguyên % nhưng tính theo khung mới, nên sub đang ở 90% sẽ tự rơi xuống dải dưới.
- **Video đã đúng tỉ lệ khung** (ví dụ video dọc vào 9:16) thì bỏ qua bước canvas, render giống hệt Gốc.
- **Preview:** phần **xám** quanh khung là vùng nhìn, không được render. Phần **đen/mờ** bên trong khung thì có trong video xuất.
- **Không làm:** thanh kéo độ mờ, quy đổi toạ độ khi đổi tỉ lệ, đưa canvas vào profile, canvas cho luồng render legacy chạy tại chỗ.

## Luồng

```
1. Bấm nút Ratio, chọn khung + nền
   → StudioContext.setCanvas → PATCH inspector.canvas (qua hàng đợi lưu, cùng hàng với flip/blur/logo)
   → Preview vẽ lại: hộp canvas (đen hoặc mờ) chứa hộp video

2. Bấm Xuất
   → FE dựng file phụ đề .ass theo khung canvas (PlayRes 9:16)
   → FE gửi render kèm options.canvas = đúng khung vừa dùng để dựng .ass
   → Main (_dispatch_render): studio_canvas(options.canvas) → job.config.canvas
     (client cũ không gửi thì đọc từ inspector.canvas)
   → Worker: editor.transform(canvas=...)
```

**Thứ tự filter trong ffmpeg:**

```
video → flip → blur vùng → canvas (đen / mờ) → phụ đề .ass → logo/text → encode
└──────── toạ độ theo video ────────┘          └──── toạ độ theo canvas ────┘
```

**Bước canvas:**
- **Nền đen:** thu video vừa khung 1080×1920 rồi `pad` đen.
- **Nền mờ:** tách video làm 2 lớp.
  - Lớp nền: cắt vùng 9:16 ở giữa nguồn, thu rất nhỏ, `gblur`, rồi kéo lên 1080×1920. Blur ở kích thước nhỏ nên gần như không tốn máy; code tái dùng `level_blur_filter` sẵn có.
  - Lớp video: thu vừa khung, đặt vào giữa bằng `overlay`.
- **Preview nền mờ:** một `<canvas>` nhỏ vẽ lại từ chính thẻ `<video>` mỗi frame, CSS phóng to và làm mờ. Không mở thẻ video thứ hai.

## Code

**Backend**
- `pipeline/editor.py`:
  - `studio_canvas()` kiểm tra dữ liệu client gửi lên.
  - `_append_canvas()` dựng filter nền đen/mờ.
  - `transform(canvas=...)` đặt bước canvas sau blur vùng, trước phụ đề; logo tính theo kích thước khung canvas.
- `nodes/render/__init__.py`, `compute_services/render/run.py`: truyền `canvas` xuống.
- `application/studio_operations.py` `_dispatch_render`: ưu tiên `options.canvas`, không có thì đọc từ document.
- `models/schemas.py`: options của render nhận thêm `canvas`. Options chỉ có `canvas` thì không bị coi là options trộn audio.

**Frontend**
- `studioCanvas.ts`: các tỉ lệ, chuẩn hoá dữ liệu, kích thước khung, vị trí video trong khung.
- `StudioCanvasControl.tsx`: nút Ratio và panel chọn khung/nền. Panel luôn nằm trong màn hình.
- `StudioCanvasBackground.tsx`: nền mờ ở preview. Chỉ vẽ khi dải nền lộ ra, và không vẽ khi video đang dừng.
- `StudioVideoPlayer.tsx`: hộp canvas chứa hộp video; viewport màu xám; nút Ratio trong player mobile.
- `StudioContext.tsx`, `StudioContextValue.ts`: state `canvas` và `setCanvas`.
- `StudioTimelineEditor.tsx`: nút Ratio đặt cạnh nút flip.
- `pages/Studio.tsx`: dựng .ass theo khung canvas và gửi `canvas` kèm lệnh render.
- `StudioIcons.tsx`, `global.css` (`.studio-video-viewport`), `i18n` vi/en.

**Test mới**
- Backend: `test_editor_canvas.py`; thêm test vào `test_studio_render_compute_dispatch.py`, `test_render_worker_process.py`, `test_studio_operation_schemas.py`.
- Frontend: `studioCanvas.test.ts`, `StudioCanvasControl.test.tsx`, `StudioCanvasBackground.test.tsx`, `StudioVideoPlayer.canvas.test.tsx`, `StudioContext.canvas.test.tsx`; thêm test vào `StudioContext.flipHorizontal.test.tsx` và `Studio.mobileExport.test.tsx`.

## Hiệu năng render (đo 29/09/2026)

**Video test:** 1920×1080, dài 96 giây, 30fps. Cả 4 lần đều bật flip, không lồng tiếng.

| Case | Thời gian | So với Gốc |
|---|---|---|
| 1. Khung Gốc | 19.36s | — |
| 2. Khung 9:16, nền đen | 20.06s | +0.70s (+4%) |
| 3. Khung 9:16, nền mờ | 20.73s | +1.37s (+7%) |
| 4. Khung 9:16, nền mờ + 1 vùng blur | 35.12s | +15.76s (+81%) |

**Kết luận:**
- **Canvas gần như không làm render chậm:** nền đen thêm khoảng 4%, nền mờ thêm khoảng 7%.
- **Phần nặng là blur vùng:** case 4 chậm hơn case 3 tới 14.4 giây, trong khi bước canvas chỉ tốn khoảng 1.4 giây.
- Nguồn 1920×1080 và khung 1080×1920 có **cùng số pixel**, nên encode không phải làm thêm. Với nguồn 720p thì khung 1080×1920 nhiều pixel gấp 2.25 lần, nên sẽ tốn thêm hơn (đã đo trong `research.md` §8).
- Thời gian worker ghi trong DB có cùng xu hướng (17.8s / 15.4–15.8s / 21.3s / 33.7s); mỗi lần chạy lệch nhau khoảng ±2s.

## Nghiệm thu (29/09/2026)

| Test case | Kết quả |
|---|---|
| Nút Ratio | ✅ Desktop nằm cạnh nút flip (xem trên Chrome); mobile nằm trong thanh điều khiển của player (test tự động, chưa xem trên máy thật) |
| Panel chọn khung trên điện thoại | ✅ Không tràn khỏi màn hình (test tự động giả lập màn 375px, chưa xem trên máy thật) |
| Preview 9:16 nền đen | ✅ Viewport xám, video ở giữa, logo ở dải trên, sub ở dải dưới |
| Preview nền mờ | ✅ Vẽ từ chính video và đổi theo từng frame khi phát |
| Reload trang | ✅ Giữ khung và nền đã chọn; không làm mất `flipHorizontal` hay `audioMix` |
| Flip + nền mờ | ✅ Video lật; sub và logo không lật |
| Khung vẽ blur vùng | ✅ Nằm gọn trong video, không tràn ra canvas |
| Render thật 4 case | ✅ Thành công, thời gian như bảng trên |
| Render ffmpeg | ✅ Ra 1080×1920, đủ frame; nguồn dọc giữ nguyên 720×1280 |
| Dữ liệu `ratio` lỗi (list/dict) | ✅ Coi là Gốc, không còn lỗi 500 |
| Bấm liên tục / lần lưu trước lỗi / chuyển project | ✅ Lưu đúng giá trị cuối, không mất lựa chọn, không ghi nhầm sang project khác |
| Test tự động | ✅ BE 106 test liên quan pass; FE 68 test canvas pass; `npm run build` pass |

Các test fail có sẵn, không liên quan tới tính năng này (giống lúc làm flip):
- 15 test `AddSourceModal.roiBilling`.
- 2 test `seoCrawlFiles` và 1 test S3: do line ending CRLF trên Windows.

## Lưu ý

- **Worker không tự reload.** Sửa `editor.py` xong phải khởi động lại `python -m app.compute_services.main`. Lỗi `'blurStrength'` ngày 29/09 là do worker vẫn chạy code cũ.
- **Deploy worker cùng lúc hoặc trước main.** Worker cũ bỏ qua `canvas`, nên video xuất sẽ ở khung gốc trong khi file phụ đề dựng theo 9:16, làm phụ đề bị méo.
- **`compute_services/utils/cache.py` đang sửa tạm** cho Windows. Không commit file này.
- **Hai lỗi có sẵn đã sửa luôn trong lần này:**
  - `enqueuePersist` để lại unhandled rejection mỗi khi lưu thất bại.
  - Chặn ghi chéo project trong `writeInspector`; chặn này bảo vệ cả flip.
- **Chấp nhận, không xử lý:**
  - Preview nền mờ còn lộ vệt sub gốc mờ; video xuất thì không có.
  - Preview 9:16 trên điện thoại khá nhỏ.
  - Fullscreen trên desktop có nền xám.
  - Bấm vào dải canvas không phát/dừng video.
- **File .ass** tạo ra khi render có khung theo canvas, tức là khớp với video đã xuất chứ không khớp với video gốc.
- **Chạy test backend trên máy này** cần `POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test`, vì Postgres của docker chạy ở cổng 5433.
