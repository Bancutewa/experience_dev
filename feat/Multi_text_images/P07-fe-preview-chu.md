# P7: Frontend: preview + kéo thả nhiều chữ (style + xuống dòng như phụ đề)

> Plan: §5.4, bẫy 11. Phụ thuộc: P5.

**Mục tiêu:**
- Chữ trên preview trông **y như phụ đề cùng style** (vẽ trong lớp scale, dùng đúng CSS và cách xuống dòng của phụ đề).
- Ở tab Chèn chữ kéo được từng chữ (cả X lẫn Y), đổi cỡ bằng góc.
- Các tab khác: chữ hiện theo thời gian.

**File:**
- mới `frontend/src/features/studio/StudioTextLayer.tsx`
- `frontend/src/features/studio/StudioVideoPlayer.tsx`
- `frontend/src/features/studio/LogoOverlay.tsx`
- `frontend/src/features/studio/studioLogo.ts`

## Cách làm (khác plan ở phần kéo thả, gọn hơn)
Plan định làm một lớp khung kéo riêng cho chữ (như khung kéo phụ đề). Thay vào đó:
- **`StudioTextLayer`** vẽ chữ trong lớp scale 640 y như phụ đề và **đo** kích thước chữ.
- **Kéo, resize, chọn, xoá dùng lại `LogoOverlay`**: với vùng chữ, overlay vẽ một khung trong suốt **đúng bằng kích thước chữ đã đo** (`textBoxes`). Chữ có sẵn khung chọn, 4 góc resize, thanh "#n • Xoá", phím Delete/Esc, tự kẹp trong khung, bản mobile góc to, y như logo ảnh, không phải viết thêm lớp kéo thả thứ hai.

## Checklist

### Lớp chữ (`StudioTextLayer.tsx`, dùng đúng cấu trúc DOM của lớp phụ đề)
- [x] Một lớp `div` cỡ `canvasWidth × STUDIO_PREVIEW_HEIGHT`, `transform: scale(videoLayout.scale)`, gốc trên-trái
- [x] Mỗi vùng chữ:
  - wrapper `absolute`, `left: x%`, `top: y%`, rộng 90% canvas (`w-[90%]`), `flex justify-start`, `textAlign` theo `align`, độ mờ;
  - `<span className="studio-subtitle-text">` với `studioSubtitleTextStyle(textStyleOf(region))`. Hàm này đã có sẵn `text-wrap: balance`, `white-space: pre-line` (giữ Enter), `overflow-wrap: break-word`, `data-background`, và `applyStudioSubtitleTextCase`.
- [x] Đo kích thước **layout** (chưa scale) bằng `offsetWidth/offsetHeight` + `ResizeObserver` (font tải xong, xuống dòng, sửa chữ); player tự nhân với `scale`, nên đổi cỡ cửa sổ không cần đo lại. Chỉ đo khi đang ở tab Chèn chữ.
- [x] Tab Chèn chữ: vẽ **mọi** chữ. Tab khác hoặc đang phát: chỉ chữ đang trong khoảng thời gian (`isLogoVisibleAt`).
- [x] Lớp chữ nằm **trên phụ đề, dưới ảnh**, cùng thứ tự với video xuất ra.
- [x] Bỏ đường vẽ chữ cũ (`fontSize × height/1080`) ở **cả hai** chỗ: preview trong `StudioVideoPlayer` (giờ chỉ còn vẽ ảnh) và nhánh chữ trong `LogoOverlay`. Bỏ luôn prop `displayHeight` của `LogoOverlay` và import `STROKE_OFF` không còn dùng.

### Khung kéo (`LogoOverlay.tsx`)
- [x] Prop mới `textBoxes: Record<id, {width, height}>` (px trên màn hình = kích thước đo × `scale`)
- [x] Vùng chữ = `<div data-testid="logo-text-box">` đúng kích thước đó; phần tử bọc dùng `flex` chứ không `inline-flex` (inline-flex chừa thêm khoảng baseline làm khung cao hơn chữ; đã gặp và sửa khi kiểm tra Chrome)
- [x] Hiệu ứng tự kẹp vị trí chạy lại khi `textBoxes` đổi, nên chữ xuống dòng rộng ra sẽ tự kéo `x` vào trong
- [x] Kéo thân: `x` và `y` (góc trên-trái). 4 góc: đổi `fontSize`, kẹp **8–170** (đơn vị phụ đề; trước là 10–200 đơn vị 1080). Dùng lại `applyLogoPointerDelta`.
- [x] Mọi `onChange` gộp về mảng đầy đủ (từ P6)

## Test
- [x] `StudioVideoPlayer.logos.test.tsx` (+3, P6 sửa helper để gom cả lớp chữ):
  - [x] chữ vẽ bằng CSS phụ đề: class `studio-subtitle-text`, chữ hoa theo `textCase`, `fontSize 30px`, đậm, nền bật, wrapper `left 25% / top 40%`
  - [x] tab Chèn chữ: 1 khung kéo; khung **200×40px** đúng bằng kích thước đo của chữ (scale 1 trong jsdom); ảnh chỉ ở preview
  - [x] kéo chữ #2 → đủ 3 vùng, ảnh và chữ #1 y nguyên, chỉ chữ #2 đổi `x/y`
- [x] `studioLogo.test.ts` (+1): resize chữ kẹp 170 (to) và 8 (nhỏ)
- [x] `LogoOverlay.test.tsx`: bỏ `displayHeight`; các test kéo/resize chữ cũ vẫn pass

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio src/components/projects
```
- `tsc` sạch; nhóm Studio **749/749 pass**
- Toàn bộ frontend: 1690 pass, 2 fail có sẵn (`seoCrawlFiles`); `npm run build` pass

**Chrome** (project 18, vùng chữ "Text"):
- tab Chèn chữ: khung kéo **trùng khít** chữ (577, 143, 26×16 px), lớp chữ `scale(0.70)`, font Arial 20px (đơn vị phụ đề)
- gõ câu dài: chữ tự xuống **3 dòng**, khung chữ rộng đúng **90% khung hình**, khung kéo theo đúng (226×48); đã trả nội dung về "Text"
- tab Phụ đề: chữ vẫn vẽ, không có overlay hay khung kéo
- không có lỗi console

## Xong khi ✅ (2026-09-30)
Test pass, kiểm tra Chrome như trên. So chữ với phụ đề cùng style trên cùng khung hình (và với video xuất ra) để tới P10, khi có ASS chữ.
