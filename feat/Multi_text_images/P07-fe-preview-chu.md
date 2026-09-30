# P7: Frontend: preview + kéo thả nhiều chữ (style + xuống dòng như phụ đề)

> Plan: §5.4, bẫy 11. Phụ thuộc: P5.

**Mục tiêu:**
- Chữ trên preview trông **y như phụ đề cùng style** (vẽ trong lớp scale, dùng đúng CSS và cách xuống dòng của phụ đề).
- Ở tab Chèn chữ kéo được từng chữ (cả X lẫn Y), đổi cỡ bằng góc.
- Các tab khác: chữ hiện theo thời gian.

**File:**
- `frontend/src/features/studio/StudioVideoPlayer.tsx`
- `frontend/src/features/studio/studioLogo.ts`
- `frontend/src/features/studio/studioSubtitleEffects.ts` (chỉ dùng lại)
- `frontend/src/features/studio/studioSubtitleLayout.ts` (chỉ dùng lại)

## Checklist

### Lớp chữ (dùng đúng cấu trúc DOM của lớp phụ đề, để 4 quy tắc libass ↔ CSS vẫn đúng)
- [ ] Một lớp `div` cỡ `canvasWidth × STUDIO_PREVIEW_HEIGHT`, `transform: scale(videoLayout.scale)`, gốc trên-trái (như lớp phụ đề `StudioVideoPlayer.tsx:1472`)
- [ ] Mỗi vùng chữ:
  - wrapper `absolute`, `left: x%`, `top: y%`, rộng 90% canvas, `display: flex`, `justify-content: flex-start`;
  - `<span className="studio-subtitle-text">` với `studioSubtitleTextStyle(textStyleOf(region))`, `text-wrap: balance`, `white-space: pre-wrap` (cho Enter), `applyStudioSubtitleTextCase`, độ mờ `opacity/100`.
- [ ] Vùng chữ chưa có nội dung: không vẽ
- [ ] Ngoài tab chữ: lọc theo thời gian giống ảnh ở P6. Trong tab chữ: hiện hết.
- [ ] Bỏ đường vẽ chữ cũ (`fontSize × height/1080`, `StudioVideoPlayer.tsx:1560-1575`)

### Khung kéo (dùng lại cách đã làm cho phụ đề: khung ngoài lớp scale, đo theo chữ)
- [ ] Mỗi vùng chữ khi ở tab chữ và không phát: một khung `absolute z-20`, vị trí và kích thước đo từ `span` (`getBoundingClientRect` / `ResizeObserver`), nới 4px
- [ ] Class giống vùng blur:
  - chưa chọn: `border border-dashed border-accent/40 hover:border-accent hover:bg-accent/10`;
  - đang chọn hoặc đang kéo: `border-2 border-accent bg-accent/10 ring-2 ring-accent/30`;
  - `cursor-move`, `touchAction: 'none'`.
- [ ] Kéo thân khung (`usePointerGesture`): đổi `x` **và** `y` (góc trên-trái), kẹp bằng `clampLogoPosition` với kích thước khung đo được
- [ ] 4 góc resize (như `LogoOverlay`): đổi `fontSize` theo **đơn vị mới**. Sửa nhánh chữ của `applyLogoPointerDelta` (`studioLogo.ts:132`), kẹp 8–170.
- [ ] Bấm khung → chọn vùng (`onLogoRegionSelect`). Vùng đang chọn có thanh nhỏ `#n • Xoá` như `LogoOverlay`.
- [ ] Mọi `onChange` gộp về mảng đầy đủ (như P6)
- [ ] Chữ xuống dòng làm khung rộng hơn → tự kẹp lại `x` để không tràn canvas (như hiệu ứng kẹp của `LogoOverlay`)

## Test
- [ ] Style span chữ = `studioSubtitleTextStyle` của cùng style (so sánh object)
- [ ] Kéo chữ #2: chỉ `x/y` của #2 đổi, đủ vùng ảnh
- [ ] Kéo góc: `fontSize` đổi theo đơn vị mới, trong 8–170
- [ ] Ngoài tab chữ: chữ hiện đúng khoảng thời gian

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```
Chrome:
- đặt cùng style cho 1 chữ và cho phụ đề, 2 chữ trông giống hệt (font, nền, viền, cách xuống dòng);
- kéo và resize nhiều chữ;
- chữ dài tự xuống dòng như phụ đề.

## Xong khi
Test pass, kiểm tra Chrome đúng 3 ý trên.
