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
- [ ] Tách phần dùng chung của `buildAssFromStudioState` (`:185`) mà **không đổi output của phụ đề**:
  - map style → `styleLine` (`:116`);
  - đo chữ (`createCanvasMeasurer`, `:101`);
  - xuống dòng;
  - hộp nền `roundedRect` (`:160`);
  - `studioAssFontSize`;
  - preset effect.
- [ ] Hàm mới `buildTextOverlayAss({ regions, videoWidth, videoHeight, duration, fonts, measureText })`:
  - [ ] chỉ lấy vùng `type === 'text'`, `enabled`, `text.trim()` khác rỗng. Không còn vùng nào → trả `''`.
  - [ ] cùng `PlayResY = 1920`, `PlayResX` theo tỉ lệ canvas, như phụ đề
  - [ ] mỗi vùng một Style riêng (`T1`, `T2`…) từ `textStyleOf(region)`, cộng độ mờ vùng vào alpha
  - [ ] xuống dòng như phụ đề: khung tối đa 90% `PlayResX` (`TEXT_AREA_RATIO`), balance, giữ dòng người dùng tự xuống (Ctrl/Alt+Enter)
  - [ ] vị trí: góc trên-trái = `(x·PlayResX, y·1920)`. Tính điểm neo từng dòng theo `align` giống cách phụ đề tính từ khung.
  - [ ] hộp nền khi `backgroundOpacity > 0`: vẽ như phụ đề, rộng hết khung khi đã xuống dòng
  - [ ] `Start/End` = `startTime` / (`endTime > 0 ? endTime : duration`)
  - [ ] tên font dùng `familyName` trong `.ttf` (như phụ đề, `:202`)
  - [ ] **không phụ thuộc `subtitleStyle`**, không throw khi phụ đề tắt

### Chặn ảnh thiếu file (`renderSubtitleVideo`, `Studio.tsx:2063`)
- [ ] **Đầu hàm**, trước `flushDubSegments` / `flushLogoRegions` / `createSubtitleSnapshot`:
  - lấy danh sách ảnh (`type === 'image'`) theo thứ tự;
  - tìm thẻ không có `imageFile` và không có `imageUrl`.
- [ ] Có thẻ thiếu:
  - `setSubtitleActionError(t('studio.image.missingFile', { list: '#2, #4' }))`;
  - `setSelectedLogoId(id thẻ thiếu đầu tiên)`;
  - `return`: không gửi request nào.
- [ ] i18n: vi "Ảnh {{list}} chưa có file. Tải ảnh lên hoặc xoá vùng đó trước khi xuất video." + en tương ứng

### Gửi ASS chữ kèm render
- [ ] Sau `createSubtitleSnapshot()`: dựng `buildTextOverlayAss` với cùng khung canvas (`studioCanvasFrame(canvas, …)`) và độ dài video
- [ ] Có nội dung → thêm `text_overlay_ass` vào `options` ở **cả 2 nhánh** (có audio mix / chỉ `{ canvas }`, `Studio.tsx:2088-2098`)
- [ ] Lệnh render chỉ gửi từ đây (các panel mobile và `StudioExportModal` chỉ lấy báo giá). Kiểm tra lại bằng `grep -rn "node: \"render\"" frontend/src` trước khi xong.

## Test
- [ ] `studioAssBuilder.textOverlay.test.ts` (dùng `measureText` giả như test phụ đề):
  - [ ] 2 vùng → 2 Style + 2 Dialogue, đúng thời gian (`endTime` 0 → `duration`)
  - [ ] chữ dài → số dòng và bề rộng hộp nền giống phụ đề cùng style
  - [ ] dòng người dùng tự xuống (`
` trong nội dung) được giữ
  - [ ] không có vùng chữ → `''`
  - [ ] vị trí `\pos` đúng với `x/y` và `align`
- [ ] Test ASS phụ đề hiện có vẫn pass (output không đổi)
- [ ] Test trang Studio:
  - [ ] ảnh #2 thiếu file → báo lỗi có `#2`, thẻ #2 được chọn, **không** có request subtitle snapshot hay render
  - [ ] có chữ → body request render có `options.text_overlay_ass`
  - [ ] không có chữ → không có key đó

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio
```
Render thật trên local (cần backend P4):
- 3 chữ (có nền, viền đậm, chữ dài xuống dòng, preset) + 2 ảnh, thời gian khác nhau;
- chụp khung hình preview và video xuất ra ở cùng thời điểm để so.

## Xong khi
Test pass. Video xuất ra khớp preview về vị trí, style, xuống dòng và thời gian.
