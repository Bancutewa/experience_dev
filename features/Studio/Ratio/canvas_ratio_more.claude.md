claude --resume 38f054df-cab9-492d-b05b-7a566e01f5bd
# Thêm khung 16:9, 4:3, 3:4 và panel Ratio dạng danh sách có icon — Studio

- Thêm khung **16:9** (1920×1080) để chuyển **video dọc thành video ngang**.
- Thêm khung **4:3** (1440×1080) và **3:4** (1080×1440).
- Panel Ratio đổi thành **danh sách dọc**. Mỗi tỉ lệ có **icon hình khung** giống CapCut.
- Bỏ dòng mô tả "Khung video khi xuất. Phần ngoài video được lấp bằng nền đen hoặc chính video làm mờ."

Trạng thái: **xong P1–P3 (2026-10-09)**, commit `33adb1af`, `f69accd3`, `062f29f1`. Nền mờ ở BE **giữ code cũ** (kích thước cố định), user đã xem và chấp nhận (Câu F). **Giữ diff so với `develop` nhỏ nhất có thể** (Câu G).
Đây là phần mở rộng của tính năng [Ratio](canvasratio.claude.md); hãy đọc doc đó trước, mục "Chốt" vẫn giữ nguyên.
Repo `tool-reup-video`, nhánh `BUG204-add-ratio-34-43-169-and-add-gif-image`. **Không commit**: xong mỗi phase thì dừng để user đọc diff rồi tự commit.

---

## 1. Hiện trạng (đã đọc code)

Code khung hình đã viết sẵn cho tỉ lệ bất kỳ. Phần lớn **không phải sửa**:

| Chỗ | Vì sao không phải sửa |
|---|---|
| Nút và panel Ratio `StudioCanvasControl.tsx` | Tự liệt kê theo `STUDIO_CANVAS_RATIOS` = `original` + các key của `ASPECT_DIMS`. Nhãn chính là tỉ lệ, nên không cần thêm i18n |
| Preview: hộp khung, video đặt giữa (`StudioVideoPlayer.tsx:1121-1124`) | `studioCanvasFrame` + `fitVideoInFrame` tính theo tỉ lệ bất kỳ |
| Preview nền mờ `StudioCanvasBackground.tsx` | Cắt vùng theo `frameAspect`, kích thước `<canvas>` = 64 × tỉ lệ |
| Phụ đề .ass `studioAssBuilder.ts:192` `playResXFor` | `PlayResX = 1920 × tỉ lệ khung` |
| Gửi render `pages/Studio.tsx:987, :2213` | Gửi đúng khung vừa dựng .ass |
| Schema `models/schemas.py:211` | Chỉ kiểm `canvas` là object |
| Dispatch `studio_operations.py:1216` → `studio_canvas` (`editor.py`) | Nhận mọi ratio có trong `ASPECT_DIMS` của BE |
| Luồng render cũ `domain/options.py:63`, `domain/brand.py:55` | Có danh sách tỉ lệ riêng → thêm `3:4`, `4:3` vào `ASPECT_DIMS` không lộ ra ngoài Studio |

Những chỗ **phải sửa**:

| # | Chỗ | Hiện trạng |
|---|---|---|
| 1 | FE `studioCanvas.ts` `ASPECT_DIMS` | Chỉ có `'9:16'` |
| 2 | BE `editor.py:42` `ASPECT_DIMS` | Có `9:16`, `16:9`, `1:1`, **thiếu `3:4`, `4:3`** → `studio_canvas` bỏ chúng, render ra khung gốc trong khi .ass dựng theo khung mới → **sub méo** |
| 3 | FE `StudioCanvasControl.tsx` + i18n `vi.json:466`, `en.json:466` | Dòng mô tả `studio.canvas.hint`, chỉ dùng ở chỗ này |
| 4 | FE `StudioCanvasControl.tsx` | Các tỉ lệ là hàng chip nằm ngang, không có icon |

**Không sửa** (Câu F): `CANVAS_BLUR_SIZE = (135, 240)` ở `editor.py` cố định cho 9:16. Khung ngang vẫn render được, nền mờ nhoè ngang hơn preview một chút (mục 3.2); user chấp nhận.

## 2. CapCut làm thế nào (ảnh user gửi 2026-10-09)

- Bấm nút tỉ lệ trên thanh player → mở **menu dọc**: `Original`, `Custom` | `16:9`, `4:3`, `2.35:1`, `2:1`, `1.85:1` | `9:16`, `3:4`, `5.8-inch`, `1:1`.
- Mỗi dòng có **dấu ✓ bên trái** dòng đang chọn, **hình chữ nhật viền mảnh bên phải** đúng tỉ lệ. `Original`/`Custom` không có icon.
- Có đường kẻ chia 3 nhóm: Original/Custom, nhóm ngang, nhóm dọc.

Mình chỉ lấy **Gốc, 16:9, 4:3, 9:16, 3:4**. Không làm Custom.

## 3. Thiết kế

### 3.1 Kích thước khung

| Tỉ lệ | Kích thước xuất | Ghi chú |
|---|---|---|
| 16:9 | 1920×1080 | BE có sẵn |
| 4:3 | 1440×1080 | 1080p = cạnh ngắn 1080 |
| 9:16 | 1080×1920 | Có sẵn, không đổi |
| 3:4 | 1080×1440 | 1080p = cạnh ngắn 1080 |

Thứ tự trong panel là thứ tự key trong `ASPECT_DIMS` của FE: **16:9, 4:3, 9:16, 3:4**, tức khung ngang trước, khung dọc sau như CapCut. Thứ tự ở BE không quan trọng.

### 3.2 Render (BE `pipeline/editor.py`)

1. `ASPECT_DIMS` thêm `"4:3": (1440, 1080)` và `"3:4": (1080, 1440)`.
2. Nền mờ: **giữ code cũ** `CANVAS_BLUR_SIZE = (135, 240)` cho mọi khung (Câu F). Không sửa gì.

**Nền mờ với code cũ.** Render làm mờ trên một ảnh nhỏ 135×240 (hình đứng) rồi kéo to ra bằng khung. Khung không phải 9:16 thì chiều ngang bị bóp/kéo nhiều hơn chiều dọc, nên nền mờ theo chiều ngang mạnh hơn (độ mờ tính theo px trên khung xuất):

| Khung | Mờ theo chiều dọc | Mờ theo chiều ngang | Lệch |
|---|---|---|---|
| 9:16 | 107 | 107 | đều |
| 16:9 | 60 | ~190 | ~3.2× |
| 4:3 | 60 | ~142 | ~2.4× |
| 3:4 | 80 | ~107 | ~1.3× |

Đã xem frame thật (clip `testsrc2` 720×1280 → 16:9): với code cũ, các cột màu trong dải nền hoà vào nhau theo chiều ngang, vệt chéo gần như mất. Vẫn ra nền mờ dùng được, chỉ nhoè ngang hơn.
Preview (trình duyệt) luôn mờ đều, nên với khung ngang preview sẽ hơi khác video xuất.

**Phương án đã bỏ: "khung chia 8".** Đã code ở commit `33adb1af`; user xem nền mờ code cũ thấy vẫn ổn nên bỏ (Câu F). Ghi lại để sau này cần thì lấy lại. Ảnh nhỏ lấy bằng khung chia 8, nên luôn cùng hình với khung và mờ đều theo cả hai chiều:

| Khung | Ảnh nhỏ | Mặt màu (yuv420) | sigma |
|---|---|---|---|
| 9:16 | 135×240 (y như cũ) | 68×120 | 13.375 (y như cũ) |
| 16:9 | 240×135 | 120×68 | 7.500 |
| 4:3 | 180×135 | 90×68 | 7.500 |
| 3:4 | 135×180 | 68×90 | 10.000 |

```python
CANVAS_BLUR_SHRINK = 8
# trong _append_canvas, thay `small_w, small_h = CANVAS_BLUR_SIZE`:
small_w, small_h = w // CANVAS_BLUR_SHRINK, h // CANVAS_BLUR_SHRINK
```

Muốn áp dụng thì lấy lại đúng phần `editor.py` + `test_editor_canvas.py` trong `git show 33adb1af`. Lưu ý commit đó chưa có `4:3`, và test `test_background_blur_is_even_on_every_canvas` cần thêm dòng `("4:3", "scale=180:135:flags=area,gblur=sigma=7.500:steps=1,scale=1440:1080:")`.

### 3.3 Frontend

**`studioCanvas.ts`:**

```ts
export const ASPECT_DIMS = {
  '16:9': { width: 1920, height: 1080 },
  '4:3': { width: 1440, height: 1080 },
  '9:16': { width: 1080, height: 1920 },
  '3:4': { width: 1080, height: 1440 },
} as const
```

**`StudioCanvasControl.tsx`:**

- Bỏ `<p>` mô tả. Xoá key `studio.canvas.hint` ở `vi.json` và `en.json`.
- Nhóm **Tỉ lệ**: đổi hàng chip ngang thành **danh sách dọc**.
  - Mỗi dòng vẫn là `<label>` bọc radio `sr-only` như hiện nay, để giữ bàn phím (mũi tên), focus, và test tìm theo `role="radio"`.
  - Bên trái: dấu ✓ (`Check` của `lucide-react`, đã dùng ở `StudioAssetsPanel.tsx:3`). Dòng không được chọn để `invisible` cho nhãn thẳng cột.
  - Ở giữa: nhãn (`Gốc` / `16:9` / …).
  - Bên phải: **icon khung** `RatioShape`. Đây là một `<span aria-hidden>` viền 1px, bo góc 2px, kích thước lấy từ `ASPECT_DIMS` với cạnh dài 14px: 16:9 → 14×8, 4:3 → 14×11, 9:16 → 8×14, 3:4 → 11×14. Dòng Gốc không có icon, giống CapCut.
  - Một **đường kẻ dưới Gốc**. Không chia nhóm ngang/dọc như CapCut, vì icon đã cho thấy khung ngang hay dọc (Câu D).
- Nhóm **Nền** giữ nguyên hàng chip Đen/Mờ.
- Panel thu hẹp từ `w-64` (256px) xuống `w-48` (192px) cho vừa danh sách: sửa class và `PANEL_WIDTH_PX` (Câu C).
- **Không sửa nút Ratio** (icon `CanvasRatioIcon` + chữ tỉ lệ).
- Desktop (`StudioTimelineEditor.tsx:811`) và mobile (`StudioVideoPlayer.tsx:1287`) dùng chung component, nên cả hai đổi cùng lúc.

Icon khung là một component nhỏ đặt ngay trong `StudioCanvasControl.tsx`, không thêm vào `StudioIcons.tsx`, vì nó vẽ từ số liệu trong `ASPECT_DIMS` chứ không phải SVG cố định.

Mockup:

```
┌──────────────────────┐
│ Tỉ lệ                │
│ ✓ Gốc                │
│ ──────────────────── │
│   16:9           ▭   │
│   4:3            ▭   │
│   9:16           ▯   │
│   3:4            ▯   │
│                      │
│ Nền                  │
│ [  Đen  ] [  Mờ  ]   │
└──────────────────────┘
```

### 3.4 Hành vi sau khi làm

- **Video dọc → khung 16:9:** xuất 1920×1080, video 608×1080 ở giữa, hai dải trái/phải đen hoặc mờ.
- **Video dọc → khung 4:3:** xuất 1440×1080, hai dải bên. **Video 16:9 → khung 4:3:** dải trên/dưới mỏng.
- **Video ngang → khung 3:4:** dải trên/dưới. **Video 9:16 → khung 3:4:** hai dải bên hẹp.
- **Video đã đúng tỉ lệ khung** (ngang 16:9 vào 16:9): bỏ qua bước canvas, giữ độ phân giải gốc như 9:16 hiện nay. Video 1280×720 vẫn ra 1280×720.
- **Sub, logo, text** giữ % theo khung (đã chốt ở Ratio, không quy đổi). Khung 16:9 / 4:3 với video dọc không có dải dưới, nên sub ở 90% sẽ đè lên phần dưới video, giống CapCut.
- **Project cũ** không đổi: `inspector.canvas` giữ nguyên dạng `{ ratio, background }`.

## 4. Danh sách việc

| Việc | File | Độ khó |
|---|---|---|
| `3:4`, `4:3` vào `ASPECT_DIMS` | `backend/app/pipeline/editor.py` | Rất nhỏ |
| Test BE | `backend/tests/test_editor_canvas.py` | Nhỏ |
| `16:9`, `4:3`, `3:4` vào `ASPECT_DIMS` | `frontend/src/features/studio/studioCanvas.ts` | Rất nhỏ |
| Panel: bỏ mô tả, danh sách dọc + ✓ + icon khung, thu hẹp panel | `StudioCanvasControl.tsx`, `i18n/locales/{vi,en}.json` | Nhỏ |
| Test FE | `studioCanvas.test.ts`, `StudioCanvasControl.test.tsx` | Nhỏ |

## 5. Đã chốt (user trả lời 2026-10-09)

| # | Câu hỏi | Chốt |
|---|---|---|
| A | Khung để chuyển dọc → ngang là **16:9**? (Yêu cầu ghi "9:16", nhưng 9:16 là khung dọc và đã có sẵn) | **16:9** |
| B | Kích thước 3:4 | **1080×1440** |
| C | Thu hẹp panel 256px → 192px? | **Có** |
| D | Đường kẻ chỉ dưới Gốc, hay chia nhóm ngang/dọc như CapCut? | **Chỉ dưới Gốc** |
| E | Thêm cả 4:3? | **Có**, 1440×1080, đứng sau 16:9 |
| F | Nền mờ: đổi sang "khung chia 8"? | **Không.** Giữ `CANVAS_BLUR_SIZE = (135, 240)`. Khung ngang nhoè ngang hơn preview, user xem thấy vẫn ổn |
| G | Diff so với `develop` | **Nhỏ nhất có thể**: không sửa comment, không viết lại test cũ, chỉ thêm test thật cần |

## 6. Phase

Backend trước UI. Xong mỗi phase thì dừng cho user review.

### P1: BE thêm khung 3:4, 4:3

**Lần 1** (commit `33adb1af`): thêm `3:4` + nền mờ "khung chia 8". Viết test trước, chạy lần đầu fail 6 test đúng chỗ, sau khi sửa thì 128 + 65 passed. ffmpeg thật ra đúng kích thước, nền mờ đều.

**Lần 2** (2026-10-09, commit `f69accd3`): user bảo giữ code nền mờ cũ và thêm 4:3.
- [x] `editor.py`: trả `CANVAS_BLUR_SIZE = (135, 240)`, `small_w, small_h = CANVAS_BLUR_SIZE` và comment `ponytail:` về đúng như trước `33adb1af`
- [x] `editor.py:42` thêm `"4:3": (1440, 1080)` (giữ `"3:4"`)
- [x] `test_editor_canvas.py`: lấy lại bản `develop`, chỉ thêm 2 dòng vào `test_studio_canvas_keeps_only_valid_fields` (`4:3`, `3:4` được nhận) (Câu G)
- [x] So với `develop`: `editor.py` chỉ +2 dòng (`4:3`, `3:4`), test +2 dòng
- [x] 4 file test (canvas, dispatch, worker, schema): **119 passed**
- [x] ffmpeg thật, clip `testsrc2` 2s, nền mờ code cũ: 720×1280 → 4:3 ra 1440×1080; 720×1280 → 16:9 ra 1920×1080; 1280×720 → 3:4 ra 1080×1440; đủ 60 frame; cả 3 đều blur ở `scale=135:240`

```bash
cd backend && POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q tests/test_editor_canvas.py tests/test_studio_render_compute_dispatch.py tests/test_render_worker_process.py tests/test_studio_operation_schemas.py
```

### P2: FE tỉ lệ mới + panel danh sách có icon

✅ Xong 2026-10-09, commit `062f29f1`.

- [x] `studioCanvas.ts` `ASPECT_DIMS`: `'16:9'`, `'4:3'`, `'9:16'`, `'3:4'` (đúng thứ tự này); giữ nguyên comment cũ (+3 dòng so với `develop`)
- [x] `StudioCanvasControl.tsx`: bỏ `<p>` hint; nhóm Tỉ lệ thành danh sách dọc (`RATIO_ROW_CLASS`: ✓ `Check` `text-primary`, nhãn, `RatioShape` viền `border-current`, kẻ dưới Gốc); `w-64` → `w-48`, `PANEL_WIDTH_PX` 256 → 192
- [x] `vi.json:466`, `en.json:466`: xoá `studio.canvas.hint`

Test (viết trước, chạy thấy fail đúng chỗ rồi mới sửa code; sau đó thu gọn theo Câu G):
- [x] `studioCanvas.test.ts`: không sửa (giữ bản `develop`)
- [x] `StudioCanvasControl.test.tsx`:
  - `lists the ratios landscape first, each drawn as its own shape`: 5 radio theo thứ tự `Original, 16:9, 4:3, 9:16, 3:4`; Original không có icon, 16:9 = 14×8px, 9:16 = 8×14px
  - Test vị trí trên điện thoại: `111px` → `175px` (375 − 192 − 8)
  - Test cũ chọn `9:16`, Escape, bấm ra ngoài: không sửa, vẫn pass
- [x] `tsc -b --noEmit` sạch; vitest `src/features/studio src/pages/Studio src/i18n` **766 passed** (79 file)

```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```

### P3: Nghiệm thu (local, Chrome + render thật)

Restart compute worker trước khi render (worker không `--reload`). Dùng project **đã dịch sẵn** để khỏi tốn tiền ASR + LLM.

✅ Xong 2026-10-09. Worker khởi động lúc 10:58, sau lần sửa `editor.py` cuối (10:53), nên không cần restart. Render dùng 3 lần user tự xuất lúc 11:03–11:24 (project 77, 78, 79, đã dịch sẵn).

- [x] Panel desktop (Chrome, project 77): danh sách dọc, ✓ ở 16:9, đường kẻ dưới Gốc, icon 16:9/4:3 ngang, 9:16/3:4 đứng, không còn dòng mô tả. Phím ↓ chuyển 16:9 → 4:3 → 3:4, ✓ và nút Ratio đổi theo, preview đổi khung ngay
- [x] Panel mobile: trang Studio nhúng trong iframe 375px (cửa sổ Chrome đang maximize, không thu được). Nút Ratio nằm trong thanh điều khiển của player; panel rộng 192px, nằm 171–363px trong khung 371px, cách mép phải 8px
- [x] Preview project 77 (720×1280): 16:9 có hai dải bên mờ chuyển động theo video; 4:3 hai dải bên; 3:4 hai dải hẹp, sub xuống dòng theo khung hẹp. Logo và sub ở đúng chỗ như bản render
- [x] Preview project 79 (1920×1080 → 3:4): khung 3:4, logo trên dải trên/dưới, sub ở dải dưới. **Video không hiện** vì nguồn là **HEVC**, Chrome trên máy này không giải mã được (77 là H.264 thì chạy bình thường). Lỗi có sẵn, không liên quan tính năng này
- [x] Reload trang giữ 16:9 + Mờ; DB `inspector.canvas = {"ratio": "16:9", "background": "blur"}`
- [x] Flip: không test lại, code preview/flip không đổi trong lần này
- [x] Render 77 dọc 720×1280 → 16:9 nền mờ: job nhận `canvas 16:9`, ra **1920×1080**, 696/696 frame, có tiếng; dải bên mờ, logo 2 góc trên nằm trên dải nền, sub đè phần dưới video
- [x] Render 78 dọc 576×1024 → 4:3 nền mờ: ra **1440×1080**, 5189/5189 frame, có tiếng
- [x] Render 79 ngang 1920×1080 → 3:4 nền mờ: ra **1080×1440**, 1891/1891 frame, có tiếng; logo + sub trên dải nền
- [x] Ngang → 16:9 giữ kích thước gốc: clip 1280×720 (cắt 5s từ nguồn 79) chạy qua `editor.transform(canvas=16:9 blur)` → ra **1280×720**, 150 frame, lệnh ffmpeg không có bước canvas. Không đổi khung project nào của user
- [x] Cập nhật `canvasratio.claude.md` (mục Chốt) và memory `studio-canvas-ratio`

## 7. Bẫy

1. **Thiếu tỉ lệ ở BE** thì không có lỗi gì hiện ra: `studio_canvas` trả `None`, render ra khung gốc nhưng .ass dựng theo khung mới → sub méo. Thêm tỉ lệ ở FE thì phải có ở BE.
2. **Worker local không tự reload.** Sửa `editor.py` xong phải restart worker, không thì render vẫn chạy code cũ.
3. **Thứ tự hiện trong panel** là thứ tự key trong `ASPECT_DIMS` của FE.
4. **Radio phải nằm trong `<label>` và dùng `sr-only`**; dấu ✓ và icon khung đặt `aria-hidden`. Nhờ vậy tên của radio vẫn là `9:16`, test và trình đọc màn hình không đổi.
5. **Icon khung dựng từ `ASPECT_DIMS`**, không vẽ tay từng cái. Thêm tỉ lệ thì icon tự có.
6. **Nền mờ khung ngang** nhoè ngang hơn preview (mục 3.2). Đã chấp nhận (Câu F), đừng sửa lại.

## 8. Ngoài phạm vi

- Custom, 2.35:1, 2:1, 1.85:1, 5.8-inch, 1:1. BE có sẵn 1:1, muốn mở thì chỉ cần thêm 1 dòng vào `ASPECT_DIMS` của FE.
- Đổi icon của nút Ratio.
- Quy đổi toạ độ sub/logo khi đổi khung; đưa khung vào profile. Cả hai đã chốt là không làm ở tính năng Ratio.

## 9. Deploy

Compute worker (P1) lên **cùng lúc hoặc trước** Main + FE (P2).
- Worker cũ nhận `3:4` hoặc `4:3` → `KeyError` ở `_append_canvas` → render lỗi.
- Worker cũ nhận `16:9` → render như worker mới, vì code nền mờ giữ nguyên.
