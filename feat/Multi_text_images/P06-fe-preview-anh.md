# P6: Frontend: preview + kéo thả nhiều ảnh, hiện theo thời gian

> Plan: §5.4, bẫy 1–2. Phụ thuộc: P5.

**Mục tiêu:**
- Ở tab Chèn ảnh: chỉ vùng ảnh kéo/resize được, vùng chữ hiện để xem.
- Các tab khác: mọi vùng hiện theo thời gian của nó.
- Kéo một loại **không làm mất** vùng của loại kia.

**File:**
- `frontend/src/features/studio/StudioVideoPlayer.tsx`
- `frontend/src/features/studio/LogoOverlay.tsx`
- `frontend/src/features/studio/studioLogo.ts`
- `frontend/src/pages/Studio.tsx`

## Checklist

### Props player
- [ ] `StudioVideoPlayer`: thay `logoInteractive?: boolean` bằng `logoInteractiveType?: 'text' | 'image' | null`
- [ ] `pages/Studio.tsx:2381, 2958`: `logoInteractiveType={isPlaying ? null : selectedTool === 'image' ? 'image' : selectedTool === 'text' ? 'text' : null}`

### Overlay ảnh (`LogoOverlay.tsx`)
- [ ] Player truyền vào `LogoOverlay` **chỉ vùng ảnh** khi `logoInteractiveType === 'image'`
- [ ] ⚠️ Bọc `onChange` trong player để **gộp về mảng đầy đủ**:
  ```ts
  (changed) => onLogoRegionsChange(all.map((r) => changed.find((c) => c.id === r.id) ?? r))
  ```
  - `LogoOverlay` gọi `onChange` với danh sách nó nhận được, cả khi kéo (`:137`) lẫn khi tự kẹp vị trí (`:191-205`). Không gộp thì **mất sạch vùng chữ**.
- [ ] Bỏ nhánh vẽ chữ trong `LogoOverlay` (chữ chuyển sang lớp riêng ở P7). Nhãn resize chỉ còn `%` cho ảnh.

### Preview thụ động (`StudioVideoPlayer.tsx:1533-1580`)
- [ ] Đổi điều kiện `!logoInteractive` thành "vẽ các vùng **không** thuộc loại đang tương tác"
- [ ] Lọc theo thời gian như blur live preview: hiện khi `startTime ≤ t` và (`endTime <= 0` hoặc `t ≤ endTime`), dùng `currentTimeState`
- [ ] Trong tab đang sửa, overlay tương tác hiện **mọi** vùng loại đó, không lọc thời gian (giống `BlurOverlay`)
- [ ] Nhánh chữ ở đây giữ tạm cách vẽ cũ cho tới P7

### Căn chỉnh theo từng vùng
- [ ] `registerLogoBoxMeasure` (`LogoOverlay.tsx:180`, `studioLogo.ts:199`): đổi thành đo **theo id** (`(id) => measureBox(id)`), không chỉ vùng đầu
- [ ] `resolveLogoBox(region)` (`studioLogo.ts:205`) truyền `region.id` khi đo

## Test
- [ ] `LogoOverlay.test.tsx` / test player:
  - [ ] 2 ảnh + 1 chữ, kéo ảnh #2 → mảng gửi ra vẫn đủ 3 vùng, chỉ ảnh #2 đổi `x/y`
  - [ ] hiệu ứng tự kẹp vị trí cũng giữ đủ vùng chữ
- [ ] Preview thụ động: ảnh có `startTime=5,endTime=10` ẩn ở t=2, hiện ở t=7, ẩn ở t=12
- [ ] `studioLogo.test.ts`: `resolveLogoBox` của vùng thứ 2 dùng kích thước vùng thứ 2

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```
Chrome:
- thêm 2 ảnh (tạm qua `StudioLogoPanel`/console), kéo từng ảnh, chữ không biến mất;
- tua video thì ảnh ẩn/hiện đúng thời gian ở tab khác.

## Xong khi
Test pass, kiểm tra Chrome đúng 2 ý trên.
