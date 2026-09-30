# P9: Frontend: panel Chèn chữ (style đầy đủ như phụ đề)

> Plan: §5.3, chốt #4. Phụ thuộc: P7.

**Mục tiêu:** panel tab Chèn chữ là danh sách thẻ. Mỗi thẻ có nội dung + **đủ bộ tuỳ chỉnh của phụ đề** + độ mờ, căn chỉnh, thời gian, xoá. Bộ tuỳ chỉnh dùng chung component với phụ đề, **không đổi hành vi của form phụ đề**.

**File:**
- `frontend/src/features/studio/StudioSubtitleStyleForm.tsx` (tách khối)
- mới `frontend/src/features/studio/StudioTextStyleFields.tsx` (hoặc tên tương tự)
- mới `frontend/src/features/studio/StudioTextPanel.tsx`
- `StudioInspector.tsx`, i18n
- test mới `StudioTextPanel.test.tsx`

## Checklist

### Tách bộ tuỳ chỉnh dùng chung
- [ ] Từ `StudioSubtitleStyleForm.tsx`, tách các khối sau thành component nhận `style: SubtitleStyle` + `onChange(patch)`:
  - [ ] Mẫu có sẵn (presets)
  - [ ] Font + cỡ chữ
  - [ ] Định dạng: B / I / U + TT / tt / Tt
  - [ ] Màu sắc & hiệu ứng: màu chữ, viền (màu + độ dày), nền (bật/tắt + màu + độ mờ)
  - [ ] Giãn chữ (nếu form phụ đề đang có)
- [ ] Form phụ đề dùng lại component vừa tách. **Giữ riêng** phần "Phụ đề video bật/tắt", "Chữ xem trước", "Bố cục & Vị trí".
- [ ] Test form phụ đề hiện có vẫn pass, không đổi giao diện phụ đề

### Panel
- [ ] Khung copy `StudioBlurPanel`: header + số đếm + "+ Thêm chữ" (`addLogoRegion('text')`), empty state, danh sách `type === 'text'`, `#n` theo thứ tự trong danh sách chữ, bấm thẻ → chọn + tua
- [ ] Thẻ:
  - [ ] `textarea` nội dung (Enter xuống dòng, tối đa 500 ký tự như BE)
  - [ ] bộ tuỳ chỉnh dùng chung, qua `textStyleOf(region)` / `textStylePatch(style)` (P5)
  - [ ] độ mờ (`opacity`)
  - [ ] căn chỉnh X/Y (`AlignRow`, đo theo id)
  - [ ] căn dòng trong khung (`align` trái/giữa/phải)
  - [ ] thời gian bắt đầu/kết thúc + ⏱ + báo lỗi (như P8)
  - [ ] nút xoá
- [ ] Thẻ dài: thẻ đang chọn mở đủ tuỳ chỉnh, thẻ khác thu gọn (chỉ hiện nội dung + thời gian), để danh sách không quá dài
- [ ] `StudioInspector.tsx`: `selectedTool === 'text'` → `<StudioTextPanel />`. Xoá `StudioLogoPanel.tsx` nếu không còn chỗ nào dùng (modal Setting đổi ở P11).
- [ ] i18n vi/en

## Test
- [ ] Thêm 2 chữ → 2 thẻ; sửa style #2 không đổi #1, không đổi ảnh
- [ ] Chọn preset → các field style đổi như phụ đề
- [ ] Form phụ đề: test hiện có pass nguyên vẹn

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```
Chrome:
- thêm 3 chữ với 3 style khác nhau (có nền, có viền, preset), preview đúng;
- tab Phụ đề vẫn y như trước.

## Xong khi
Test pass, kiểm tra Chrome đúng như trên.
