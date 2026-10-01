# P8: Frontend: panel Chèn ảnh

> Plan: §5.3. Phụ thuộc: P6.

**Mục tiêu:** panel bên phải của tab Chèn ảnh là danh sách thẻ, copy khung `StudioBlurPanel`. Mỗi thẻ là một ảnh, có upload, cỡ, độ mờ, căn chỉnh, thời gian và nút xoá.

**File:**
- mới `frontend/src/features/studio/StudioImagePanel.tsx`
- mới `frontend/src/features/studio/StudioRegionParts.tsx` (phần dùng chung với P9)
- `frontend/src/features/studio/StudioInspector.tsx`, `StudioLogoPanel.tsx` (dùng `AlignRow` từ file chung)
- i18n vi/en
- test mới `StudioImagePanel.test.tsx`

## Checklist

### Phần dùng chung (`StudioRegionParts.tsx`)
- [x] `AlignRow`: **chuyển** từ `StudioLogoPanel` sang (panel cũ import lại; nó còn được modal Setting dùng tới P11)
- [x] `RegionAlign`: 2 hàng căn X/Y cho một vùng, đo theo `id` (`resolveLogoBox`)
- [x] `RegionTimeFields`: Bắt đầu / Kết thúc + nút ⏱ lấy playhead + báo lỗi (vượt độ dài video, kết thúc < bắt đầu). **Copy** markup và key i18n `studio.blur.*` từ `StudioBlurPanel`; **không** sửa panel blur.
- [x] `RegionCardHeader` ("#n • bắt đầu → kết thúc" + nút xoá) và `regionCardClass` (khung thẻ đang chọn / không chọn của blur)

### Khung (copy `StudioBlurPanel.tsx`)
- [x] Header: "Chèn ảnh", số đếm vùng ảnh, nút "+ Thêm ảnh" → `addLogoRegion('image')`
- [x] Chưa có ảnh: empty state (icon ảnh + gợi ý + "Thêm ảnh đầu tiên")
- [x] Danh sách = `logoRegions.filter(type === 'image')`; `#n` đếm **trong danh sách ảnh**, khớp nhãn trên video
- [x] Thẻ đang chọn (`selectedLogoId`) viền sáng như thẻ blur; bấm thẻ → chọn + tua tới `startTime`
- [x] Sửa một thẻ → `updateLogoRegions(all.map(...))`, không đụng vùng chữ. Dùng ref tới danh sách **mới nhất**, để upload xong mà trong lúc chờ đã có chỉnh sửa khác thì không bị ghi đè bằng dữ liệu cũ.
- [x] Các nút và thanh trượt bên trong thẻ không kích hoạt chọn/tua (`stopPropagation`, như thẻ blur)

### Nội dung thẻ
- [x] Chưa có ảnh: nút upload đứt nét. Có ảnh: thumbnail `LogoImage` + tên file (`logoImageName`) + "Đổi ảnh khác".
- [x] Upload bằng `uploadStudioLogoImage` → gán `imageFile/imageUrl/imageName` cho **đúng thẻ đó** (một `<input type=file>` chung, nhớ thẻ đích). Trạng thái "đang tải" và lỗi hiện **riêng từng thẻ**.
- [x] Thanh trượt cỡ (`scale` 0.02–1) và độ mờ (`opacity`)
- [x] Căn chỉnh X/Y (`RegionAlign`)
- [x] Thời gian (`RegionTimeFields`)
- [x] Nút xoá → `deleteLogoRegion(id)`

### Nối vào app
- [x] `StudioInspector.tsx`: `selectedTool === 'image'` → `<StudioImagePanel />`
- [x] i18n vi/en `studio.image.{add, addFirst, empty, hint, deleteTitle}`; phần còn lại dùng lại `studio.logo.*` và `studio.blur.*`

## Test (`StudioImagePanel.test.tsx`, 8)
- [x] chỉ liệt kê ảnh, đánh số `#1 #2` trong danh sách ảnh, hiện tên file
- [x] "+ Thêm ảnh" → `addLogoRegion('image')`; không có ảnh → empty state với "Thêm ảnh đầu tiên"
- [x] upload ở thẻ #2 chỉ gán cho #2 (`imageFile/imageUrl/imageName`), đủ 3 vùng, vùng khác y nguyên
- [x] lỗi upload hiện ở đúng thẻ
- [x] bấm thẻ → chọn + tua tới `startTime`
- [x] đổi cỡ và bấm ⏱ chỉ sửa thẻ đó, không chọn lại thẻ
- [x] xoá không chọn thẻ

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```
Chrome (project 18): bấm "+ Thêm ảnh" 2 lần → 2 thẻ `#1 #2` đủ ô upload / kích thước / độ mờ / căn vị trí / thời gian, thẻ đang chọn tô sáng, trên video có 2 khung kéo. Đã xoá lại 2 ảnh thêm thử.

## Xong khi ✅ (2026-09-30)
Test pass, kiểm tra Chrome như trên. Upload file thật được phủ bằng test tự động (không chọn file thật qua hộp thoại trong Chrome).
