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
- [x] `StudioVideoPlayer`: thay `logoInteractive?: boolean` bằng `logoInteractiveType?: 'text' | 'image' | null`
- [x] `pages/Studio.tsx` (cả player desktop lẫn mobile): `logoInteractiveType = !isPlaying && (tab là text/image) ? selectedTool : null`

### Overlay (`LogoOverlay.tsx` + player)
- [x] Player truyền vào `LogoOverlay` **chỉ các vùng cùng loại với tab** (`interactiveLogos`, `useMemo`)
- [x] ⚠️ `onChange` của overlay được bọc (`handleLogoOverlayChange`) để **gộp về mảng đầy đủ**: `logoRegions.map((r) => changed.find((c) => c.id === r.id) ?? r)`. Áp cho cả lúc kéo lẫn lúc tự kẹp vị trí.
- [x] ~~Bỏ nhánh vẽ chữ trong `LogoOverlay`~~ **Để lại tới P7 (khác plan, có chủ đích):** bỏ bây giờ thì từ P6 tới P7 tab Chèn chữ sẽ không kéo được chữ. P7 thay bằng lớp chữ riêng rồi mới xoá nhánh này.

### Preview thụ động (`StudioVideoPlayer.tsx`)
- [x] Vẽ các vùng **không** thuộc loại đang tương tác (`passiveLogos`). Ngoài hai tab chèn thì vẽ tất cả.
- [x] Lọc theo thời gian như blur live preview: `isLogoVisibleAt(region, currentTimeState)` = `startTime ≤ t` và (`endTime <= 0` hoặc `t ≤ endTime`). Hàm mới trong `studioLogo.ts`.
- [x] Trong tab đang sửa, overlay hiện **mọi** vùng loại đó, không lọc thời gian (giống `BlurOverlay`)
- [x] Thêm `data-testid="studio-logo-preview"` + `data-logo-id` cho vùng preview (để test)
- [x] Nhánh vẽ chữ ở preview giữ tạm cách cũ cho tới P7

### Căn chỉnh theo từng vùng
- [x] `registerLogoBoxMeasure` nhận `(id) => LogoBox | null`; `LogoOverlay` đăng ký đo **theo id** (trước chỉ đo vùng đầu)
- [x] `resolveLogoBox(region)` đo theo `region.id`; vùng không nằm trên overlay (loại của tab kia) dùng giá trị ước lượng như cũ

## Test
- [x] mới `StudioVideoPlayer.logos.test.tsx` (4):
  - [x] tab Chèn ảnh: overlay có 2 khung kéo (2 ảnh), chữ chỉ ở preview
  - [x] kéo ảnh #2 → mảng gửi ra đủ 3 vùng đúng thứ tự, ảnh #1 và chữ y nguyên, chỉ ảnh #2 đổi `x/y`
  - [x] ngoài tab: vùng `5–10s` ẩn ở t=2, hiện ở t=7, ẩn ở t=12; vùng `8→hết` hiện ở t=12
  - [x] trong tab: vùng ảnh `5–10s` vẫn có khung kéo ở t=2
- [x] `studioLogo.test.ts` (+2): `resolveLogoBox` đo đúng vùng theo id (vùng không đo được thì ước lượng); `isLogoVisibleAt` tại 5 mốc + trường hợp `endTime = 0`
- [x] `Studio.mobileShell.test.tsx`: mock player nhận `logoInteractiveType`, `data-logo-interactive` ghi loại (`text`/`false`); test thật truyền `logoInteractiveType="text"`

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio src/components/projects
```
→ `tsc` sạch; **745/745 pass**.

**Chrome** (project 18, hiện có 1 vùng ảnh chưa có file):
- tab Chèn ảnh: overlay có 1 khung kéo "Chưa chọn ảnh #1 • Xoá" với 4 góc resize
- tab Chèn chữ: overlay không có khung kéo nào, vùng ảnh chuyển sang preview chỉ để xem
- không có lỗi console

## Xong khi ✅ (2026-09-30)
Test pass, kiểm tra Chrome đúng như trên. Phần "kéo nhiều ảnh" được phủ bằng test tự động; kiểm tra bằng tay với nhiều ảnh thật để tới P8, khi có panel thêm ảnh.
