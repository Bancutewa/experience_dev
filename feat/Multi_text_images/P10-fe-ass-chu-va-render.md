# P10: Frontend: dựng ASS chữ, gửi kèm render, chặn ảnh thiếu file

> Plan: §2.2, §4 (A2), bẫy 11–13. Phụ thuộc: P4, P9.

**Mục tiêu:**
- Bấm render thì FE dựng một **file ASS riêng cho chữ** bằng đúng logic đo, xuống dòng, hộp nền và preset của phụ đề, rồi gửi kèm lệnh render.
- Trước đó, nếu có ảnh chưa có file thì chặn lại và báo đúng ảnh nào.

**File:**
- `frontend/src/features/studio/studioAssBuilder.ts`
- `frontend/src/features/studio/studioSubtitleLayout.ts` (dùng lại)
- `frontend/src/pages/Studio.tsx` (`renderSubtitleVideo`, `:2063`)
- i18n
- test mới `studioAssBuilder.textOverlay.test.ts`

## Checklist

### Builder ASS chữ (`studioAssBuilder.ts`)
- [x] Tách phần dùng chung của `buildAssFromStudioState` (`:185`) mà **không đổi output của phụ đề** (`playResXFor`, `assLook`, `assStyles`, `blockEvents`, `assScript`; đã so bản cũ/mới trên 14 kiểu — 6 style + 8 preset — giống hệt từng ký tự):
  - map style → `styleLine` (`:116`);
  - đo chữ (`createCanvasMeasurer`, `:101`);
  - xuống dòng;
  - hộp nền `roundedRect` (`:160`);
  - `studioAssFontSize`;
  - preset effect.
- [x] Hàm mới `buildTextOverlayAss({ regions, videoWidth, videoHeight, duration, fonts, measureText })`:
  - [x] chỉ lấy vùng `type === 'text'`, `enabled`, `text.trim()` khác rỗng. Không còn vùng nào → trả `''`.
  - [x] cùng `PlayResY = 1920`, `PlayResX` theo tỉ lệ canvas, như phụ đề
  - [x] mỗi vùng một Style riêng (`T1`, `T2`…) từ `textStyleOf(region)`, cộng độ mờ vùng vào alpha
  - [x] xuống dòng như phụ đề: khung tối đa 90% `PlayResX` (`TEXT_AREA_RATIO`), balance, giữ dòng người dùng tự xuống (Ctrl/Alt+Enter)
  - [x] vị trí: góc trên-trái = `(x·PlayResX, y·1920)`. Tính điểm neo từng dòng theo `align` giống cách phụ đề tính từ khung.
  - [x] (thêm sau P9) khung đã kéo dãn (`boxWidth`): xuống dòng ở `boxWidth·PlayResX` và đặt khối chữ trong khung theo `align`, như `StudioTextLayer`
  - [x] mỗi chữ một bộ layer riêng (`3·i` … `3·i+2`), chữ sau đè chữ trước như preview
  - [x] hộp nền khi `backgroundOpacity > 0`: vẽ như phụ đề, rộng hết khung khi đã xuống dòng
  - [x] `Start/End` = `startTime` / (`endTime > 0 ? endTime : duration`)
  - [x] tên font dùng `familyName` trong `.ttf` (như phụ đề, `:202`)
  - [x] **không phụ thuộc `subtitleStyle`**, không throw khi phụ đề tắt
  - [x] bỏ khoảng trắng/dòng trống đầu-cuối như phụ đề; preview (`StudioTextLayer`) cũng `trim()` cho khớp

### Chặn ảnh thiếu file (`renderSubtitleVideo`, `Studio.tsx:2063`)
- [x] **Đầu hàm**, trước `flushDubSegments` / `flushLogoRegions` / `createSubtitleSnapshot`:
  - lấy danh sách ảnh (`type === 'image'`) theo thứ tự;
  - tìm thẻ không có `imageFile` và không có `imageUrl`.
- [x] Có thẻ thiếu:
  - `setSubtitleActionError(t('studio.image.missingFile', { list: '#2, #4' }))`;
  - `setSelectedLogoId(id thẻ thiếu đầu tiên)`;
  - `return`: không gửi request nào.
- [x] i18n `studio.image.missingFile`: vi "Ảnh {{list}} chưa có file. Tải ảnh lên hoặc xoá vùng đó trước khi xuất video." + en tương ứng
- Không tự chuyển sang tab Chèn ảnh (plan chỉ chọn thẻ).

### Gửi ASS chữ kèm render
- [x] Sau `createSubtitleSnapshot()`: dựng `buildTextOverlayAss` với cùng khung canvas (`studioCanvasFrame(canvas, …)`) và độ dài video
- [x] Có nội dung → thêm `text_overlay_ass` vào `options` ở **cả 2 nhánh** (có audio mix / chỉ `{ canvas }`, `Studio.tsx:2088-2098`)
- [x] Lệnh render chỉ gửi từ đây (các panel mobile và `StudioExportModal` chỉ lấy báo giá). Đã `grep`: chỉ `Studio.tsx` gửi `node: "render"`.

## Test
- [x] `studioAssBuilder.textOverlay.test.ts` (dùng `measureText` giả như test phụ đề):
  - [x] 2 vùng → 2 Style + 2 Dialogue, đúng thời gian (`endTime` 0 → `duration`)
  - [x] chữ dài → số dòng và bề rộng hộp nền giống phụ đề cùng style
  - [x] dòng người dùng tự xuống (`
` trong nội dung) được giữ
  - [x] không có vùng chữ → `''`
  - [x] vị trí `\pos` đúng với `x/y` và `align`
- [x] Test ASS phụ đề hiện có vẫn pass (output không đổi)
- [x] Test trang Studio (`Studio.mobileExport.test.tsx`, dùng chung đường render với desktop):
  - [x] ảnh #2 thiếu file → báo lỗi có `#2`, thẻ #2 được chọn, **không** có request subtitle snapshot hay render
  - [x] có chữ → body request render có `options.text_overlay_ass`
  - [x] không có chữ → không có key đó

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio
```
Render thật trên local (cần backend P4):
- 3 chữ (có nền, viền đậm, chữ dài xuống dòng, preset) + 2 ảnh, thời gian khác nhau;
- chụp khung hình preview và video xuất ra ở cùng thời điểm để so.

## Kết quả (2026-09-30)
- `tsc` sạch. Toàn bộ frontend **1724 pass**, 2 fail có sẵn (`seoCrawlFiles`). `studioAssBuilder.textOverlay.test.ts` 7 test, trang Studio +2 test (+1 kiểm tra không có key).
- **Chưa render thật qua worker**: project 18 đang được user sửa, render sẽ tạo operation + trừ credit trên project đó. Thay vào đó:
  - dựng ASS chữ ngay trong trang Studio (đúng builder, đúng danh sách font), in lên khung 1080×1920 bằng ffmpeg + libass local với `fontsdir` của worker (`backend/app/static/fonts`);
  - so với preview: khối chữ preview x 0,36% / y 22,08% / rộng 99,64% / cao 12,19% canvas; ASS y 423,94/1920 = 22,08%, rộng 1076/1080 = 99,63%, cao 234/1920 = 12,19%. Xuống dòng, font Cal Sans đậm, hộp nền vàng giống nhau.
  - Đường ffmpeg của worker (`[vsub]` rồi `[vtext]`) đã được kiểm ở P4.
- Còn: 1 lần render thật đầu-cuối khi tiện (3 chữ + 2 ảnh, thời gian khác nhau), chụp preview và video cùng thời điểm.
