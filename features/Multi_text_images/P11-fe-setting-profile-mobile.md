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
- [x] `SectionId` (`StudioSettingsModal.tsx:53`): thay `'logo'` bằng `'text'` + `'image'`
- [x] Mục "Chèn chữ" (icon `TextIcon` như thanh công cụ): chip đếm, preview các chữ (span `studio-subtitle-text` + `studioSubtitleTextStyle(textStyleOf(r))`, căn theo `align`, độ mờ), nhúng `StudioTextPanel`
- [x] Mục "Chèn ảnh" (icon `LogoIcon` như thanh công cụ): chip đếm, preview thumbnail, dòng giải thích lưu ảnh, nhúng `StudioImagePanel`
- [x] Ẩn phần thời gian trong panel khi nhúng vào modal (profile luôn full video): prop `hideTime` cho 2 panel và `RegionCardHeader` (bỏ cả nhãn "bắt đầu → kết thúc" ở đầu thẻ)
- [x] Config lưu vẫn là `logo: [...]` (`:237`), vẫn ép `startTime: 0, endTime: 0`
- [x] Áp profile vào project đang mở (`applyProfile`, `:261`): **gọi `POST /api/projects/{id}/studio/profile-logos` `{profile_id}`** (làm ở P2 §2.6) rồi `updateLogoRegions(normalize(response.logoRegions))`. **Không** gán thẳng `config.logo` nữa, vì key ảnh profile có thể bị xoá khi profile được sửa.
  - Hàm `applyStudioProfileLogos(projectId, profileId)` trong `api/studioProfiles.ts`.
  - Lỗi gọi API → báo lỗi ở dòng trạng thái của modal, không đổi chữ/ảnh hiện tại.
  - Chọn profile liên tiếp: câu trả lời đến sau của lần chọn trước bị bỏ (lần chọn cuối thắng).
- [x] Chip tóm tắt ở danh sách profile (`:497`): tách "N chữ" / "M ảnh" (`studio.settings.textCount` / `imageCount` thay `logoCount`)
- [x] Dòng giải thích lưu trữ: `studio.settings.imageStoredCopy` ("… tạo project từ profile hoặc chọn profile trong Studio thì ảnh được copy thành ảnh riêng của project …"), chỉ ở mục Chèn ảnh

### Modal thêm video
- [x] `AddSourceModal.tsx:573`: tóm tắt profile tách số chữ / số ảnh theo `type` (`projects.source.profileText` / `profileImage` thay `profileLogo`)

### `api/studioProfiles.ts`
- [x] Kiểu `config.logo` dùng `StudioLogoRegion` mới (có field style); sửa lại chú thích cho đúng cách copy ảnh

### Mobile
- [x] `MobileLogoPanel.tsx`: nhận `type: 'text' | 'image'`, chỉ liệt kê / sửa vùng loại đó:
  - chữ: **textarea** nội dung (giữ được dòng tự xuống). ~~font + cỡ + màu~~: **không làm**, giữ đúng quyết định FE-510 có sẵn (mobile chỉ sửa nội dung, kiểu chữ chỉnh trên máy tính). Chờ user chốt nếu muốn thêm.
  - ảnh: upload / đổi ảnh, sửa qua ref tới danh sách mới nhất;
  - bỏ nút đổi loại chữ/ảnh (đã có 2 tab riêng);
  - chuỗi mới `studio.text.mobile.*` / `studio.image.mobile.*`, bỏ `studio.logo.mobile.*`.
- [x] Nút thêm → `addLogoRegion(type)`, **luôn hiện** (trước chỉ hiện khi trống) để thêm được nhiều vùng
- [x] ~~`MobileRegionReview.tsx:3`: `'blur' | 'logo'` → `'blur' | 'text' | 'image'`~~ → **xoá file**: không nơi nào import nó
- [x] `pages/Studio.tsx:2775`: route panel mobile theo `text` / `image` (`<MobileLogoPanel key={selectedTool} type={selectedTool} />`)
- [x] Preview mobile (`layout="mobile"`) chạy đúng P6/P7 (khung kéo `compact`) — không đổi ở P11

## Test
- [x] `StudioSettingsModal.test.tsx`: lưu profile (1 chữ hẹn giờ 2–8s + 1 ảnh) → payload đủ, thời gian 0/0; mục chữ/ảnh mở riêng, panel không có thời gian; preview chữ theo style phụ đề; chip "1 text" / "1 image"; áp profile gọi `applyStudioProfileLogos(60, 5)`, chữ cũ được normalize (v2, 24→14px); lỗi API → báo lỗi, không đổi chữ/ảnh
- [x] `AddSourceModal` test: tóm tắt đúng "2 texts · 2 images"
- [x] Test mobile (`Studio.mobileShell.test.tsx`): panel chỉ liệt kê đúng loại, trống → Thêm, Thêm luôn có, sửa nội dung (textarea, đủ danh sách), upload/lỗi/đang tải cho ảnh, xoá

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio src/components/projects
```
Chrome:
- tạo profile 2 chữ + 2 ảnh → tạo project mới từ profile → mở Studio thấy đủ;
- đổi ảnh trong profile → project vừa tạo **không đổi**;
- mobile (thu nhỏ cửa sổ): 2 tab, thêm chữ/ảnh được.

## Kết quả (2026-09-30)
- `tsc` sạch. Toàn bộ frontend **1725 pass**, 2 fail có sẵn (`seoCrawlFiles`). `npm run build` pass.
- Dọn: xoá `StudioLogoPanel.tsx`, `studioLogoTextStyle`, `MobileRegionReview.tsx`; `themeTokens.test.ts` bỏ `StudioLogoPanel`, kiểm `studio-range` trên `StudioImagePanel` thay.
- Chrome (project 18, chỉ xem, không lưu): modal có "Chèn chữ — 0 chữ" / "Chèn ảnh — 0 ảnh", mở ra đủ preview, dòng giải thích, panel không có thời gian. Mobile (iframe 390px vì cửa sổ đang phóng to): tab Chèn chữ / Chèn ảnh hiện đúng panel và chuỗi mới. Không lỗi console. Đã trả tab về "Dịch & Lồng tiếng".
- **Chưa kiểm trên Chrome** 2 ý cần ghi dữ liệu: tạo profile 2 chữ + 2 ảnh → tạo project mới → đủ; đổi ảnh trong profile → project đã tạo không đổi. Phía BE đã có test ở P2 (copy khi tạo project / khi chọn profile, xoá ảnh profile không còn dùng).
