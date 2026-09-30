# P11: Frontend: modal Setting Studio + mobile

> Plan: §5.6, chốt #3. Phụ thuộc: P2, P8, P9.

**Mục tiêu:**
- Modal Setting Studio lưu và áp profile có **nhiều chữ + nhiều ảnh**, hiển thị thành 2 mục riêng.
- Mobile có 2 tab mới, panel gọn cho từng loại.

**File:**
- `frontend/src/features/studio/StudioSettingsModal.tsx`
- `frontend/src/api/studioProfiles.ts`
- `frontend/src/components/projects/AddSourceModal.tsx`
- `frontend/src/features/studio/mobile/MobileLogoPanel.tsx`
- `frontend/src/features/studio/mobile/MobileRegionReview.tsx`
- `frontend/src/pages/Studio.tsx` (routing mobile)
- i18n

## Checklist

### Modal Setting Studio
- [ ] `SectionId` (`StudioSettingsModal.tsx:53`): thay `'logo'` bằng `'text'` + `'image'`
- [ ] Mục "Chèn chữ": chip đếm, preview các chữ (dùng `studioSubtitleTextStyle(textStyleOf(r))` thay cho `studioLogoTextStyle`), nhúng `StudioTextPanel`
- [ ] Mục "Chèn ảnh": chip đếm, preview thumbnail, nhúng `StudioImagePanel`
- [ ] Ẩn phần thời gian trong panel khi nhúng vào modal (profile luôn full video)
- [ ] Config lưu vẫn là `logo: [...]` (`:237`), vẫn ép `startTime: 0, endTime: 0`
- [ ] Áp profile vào project đang mở (`applyProfile`, `:261`): **gọi `POST /api/projects/{id}/studio/profile-logos` `{profile_id}`** (làm ở P2 §2.6) rồi `updateLogoRegions(normalize(response.logoRegions))`. **Không** gán thẳng `config.logo` nữa, vì key ảnh profile có thể bị xoá khi profile được sửa.
  - Thêm hàm gọi API vào `api/studio.ts` (hoặc `api/studioProfiles.ts`).
  - Lỗi gọi API → báo lỗi trong modal, không đổi logo hiện tại.
- [ ] Chip tóm tắt ở danh sách profile (`:497`): tách "N chữ" / "M ảnh" (sửa i18n `studio.settings.logoCount`, hiện đang là "logo chữ")
- [ ] Dòng giải thích lưu trữ (`studio.settings.logoStoredCopy`): sửa nội dung cho đúng cách mới ("ảnh được copy sang project khi tạo")

### Modal thêm video
- [ ] `AddSourceModal.tsx:573`: tóm tắt profile tách số chữ / số ảnh theo `type`

### `api/studioProfiles.ts`
- [ ] Kiểu `config.logo` dùng `StudioLogoRegion` mới (có field style)

### Mobile
- [ ] `MobileLogoPanel.tsx`: nhận `type: 'text' | 'image'` (hoặc tách thành 2 panel nhỏ), chỉ liệt kê / sửa vùng loại đó:
  - chữ: textarea nội dung + font + cỡ + màu cơ bản;
  - ảnh: upload / đổi ảnh;
  - giữ dòng "tuỳ chỉnh nâng cao trên máy tính" (`studio.logo.mobile.advancedDesktop`).
- [ ] Nút thêm → `addLogoRegion(type)`
- [ ] `MobileRegionReview.tsx:3`: `'blur' | 'logo'` → `'blur' | 'text' | 'image'`
- [ ] `pages/Studio.tsx:2775`: route panel mobile theo `text` / `image`
- [ ] Preview mobile (`layout="mobile"`) chạy đúng P6/P7 (khung kéo `compact`)

## Test
- [ ] `StudioSettingsModal.test.tsx`: lưu profile 2 chữ + 2 ảnh → payload có 4 vùng, thời gian 0/0; áp profile → project có đủ, chữ đã normalize
- [ ] `AddSourceModal` test: tóm tắt đúng "2 chữ, 2 ảnh"
- [ ] Test mobile: 2 tab mới, thêm/sửa chữ và ảnh trên mobile (`Studio.mobileShell.test.tsx`, …)

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio src/components/projects
```
Chrome:
- tạo profile 2 chữ + 2 ảnh → tạo project mới từ profile → mở Studio thấy đủ;
- đổi ảnh trong profile → project vừa tạo **không đổi**;
- mobile (thu nhỏ cửa sổ): 2 tab, thêm chữ/ảnh được.

## Xong khi
Test pass, kiểm tra Chrome đúng 3 ý trên.
