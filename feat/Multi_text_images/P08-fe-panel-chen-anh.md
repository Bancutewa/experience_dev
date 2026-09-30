# P8: Frontend: panel Chèn ảnh

> Plan: §5.3. Phụ thuộc: P6.

**Mục tiêu:** panel bên phải của tab Chèn ảnh là danh sách thẻ, copy khung `StudioBlurPanel`. Mỗi thẻ là một ảnh, có upload, cỡ, độ mờ, căn chỉnh, thời gian và nút xoá.

**File:** mới `frontend/src/features/studio/StudioImagePanel.tsx`, `StudioInspector.tsx`, i18n, test mới `StudioImagePanel.test.tsx`

## Checklist

### Khung (copy `StudioBlurPanel.tsx`)
- [ ] Header: tên tab, số đếm (số vùng ảnh), nút "+ Thêm ảnh" → `addLogoRegion('image')`
- [ ] Chưa có ảnh nào: empty state (icon ảnh + gợi ý + nút thêm)
- [ ] Danh sách = `logoRegions.filter(type === 'image')`. Số `#n` là thứ tự **trong danh sách ảnh**, khớp nhãn trên video.
- [ ] Thẻ đang chọn (`selectedLogoId`) viền sáng như thẻ blur. Bấm thẻ → chọn + tua tới `startTime`.
- [ ] Sửa một thẻ → `updateLogoRegions(all.map(...))`, không đụng vùng chữ

### Nội dung thẻ
- [ ] Chưa có ảnh: nút upload đứt nét (như `StudioLogoPanel.tsx:317`). Có ảnh: thumbnail `LogoImage` + tên file (`logoImageName`) + nút "Đổi ảnh".
- [ ] Upload bằng `uploadStudioLogoImage` → gán `imageFile/imageUrl/imageName` cho **đúng thẻ đó**. Mỗi thẻ có trạng thái đang upload / lỗi riêng.
- [ ] Thanh trượt cỡ (`scale`) và độ mờ (`opacity`)
- [ ] Căn chỉnh X/Y: dùng lại `AlignRow` + `getCoordinatesFromAlign(id, region, resolveLogoBox(region))`, đo theo id (P6)
- [ ] Thời gian: Bắt đầu / Kết thúc + nút ⏱ lấy playhead + báo lỗi (vượt độ dài video, kết thúc < bắt đầu). Copy từ blur (`exceedsDuration`, `StudioBlurPanel.tsx:209-288`).
- [ ] Nút xoá → `deleteLogoRegion(id)`

### Nối vào app
- [ ] `StudioInspector.tsx`: `selectedTool === 'image'` → `<StudioImagePanel />`
- [ ] i18n vi/en cho mọi chữ mới. Dùng lại key `studio.blur.*` cho phần thời gian nếu nghĩa trùng.

## Test
- [ ] Thêm 2 ảnh → 2 thẻ `#1 #2`, không ảnh hưởng vùng chữ
- [ ] Upload ở thẻ #2 chỉ gán cho #2
- [ ] Đổi thời gian, bấm ⏱, báo lỗi khi kết thúc < bắt đầu
- [ ] Xoá #1 → còn 1 thẻ, đánh số lại `#1`

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```
Chrome: thêm 3 ảnh, upload 2 ảnh, để 1 thẻ trống; đổi cỡ, căn chỉnh, thời gian; preview khớp.

## Xong khi
Test pass, kiểm tra Chrome đúng như trên.
