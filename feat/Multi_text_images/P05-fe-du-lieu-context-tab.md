# P5: Frontend: dữ liệu, context, 2 tab trên thanh công cụ

> Plan: §5.1, §5.2. Phụ thuộc: P1.

**Mục tiêu:** FE có kiểu dữ liệu mới, normalize chữ cũ đúng một lần, thêm được nhiều vùng, và thanh công cụ có 2 tab mới thay cho Logo. Panel và preview thật làm ở P6–P9; phase này chỉ nối khung cho app chạy được.

**File:**
- `frontend/src/api/types.ts`
- `frontend/src/features/studio/StudioContextValue.ts`
- `frontend/src/features/studio/StudioContext.tsx`
- `frontend/src/features/studio/studioLogo.ts`
- `frontend/src/features/studio/StudioToolRail.tsx`
- `frontend/src/features/studio/mobile/MobileStudioToolRail.tsx`
- `frontend/src/features/studio/StudioInspector.tsx`
- `frontend/src/pages/Studio.tsx`
- `frontend/src/analytics/events.ts`
- `frontend/src/i18n/locales/vi.json`, `en.json`

## Checklist

### Kiểu dữ liệu
- [ ] `api/types.ts:859` `StudioLogoRegion`: thêm `isBold, isItalic, isUnderline, textCase, outlineColor, outlineWidth, backgroundColor, backgroundOpacity, characterSpacing, align, presetStyle, styleVersion` (tên khớp P1)
- [ ] Viết helper `textStyleOf(region): SubtitleStyle` và `textStylePatch(style): Partial<StudioLogoRegion>`, để P7/P9/P10 dùng lại hàm style/ASS của phụ đề

### Normalize chữ cũ (`studioLogo.ts`)
- [ ] `normalizeLogoRegion(region)`: chỉ chạy khi `type === 'text' && styleVersion !== 2`:
  - [ ] `fontSize = round(fontSize × 640/1080)`, tối thiểu 8
  - [ ] `outlineWidth = strokeWidth × 640/1080`, `outlineColor = strokeColor`
  - [ ] `backgroundOpacity = 0`, `align = 'left'`, các field style còn thiếu lấy mặc định
  - [ ] `styleVersion = 2`
- [ ] Gọi normalize khi load logo từ document (`StudioContext.tsx`, chỗ set `logoRegions` lúc load). Chạy nhiều lần vẫn ra cùng kết quả.
- [ ] `createDefaultLogoRegion(duration, type)` (`studioLogo.ts:218`):
  - vùng chữ có đủ style mặc định (lấy từ `DEFAULT_SUBTITLE_STYLE`, nền tắt) + `styleVersion: 2`;
  - `endTime = duration`.

### Context
- [ ] `addLogoRegion(type: 'text' | 'image')` (`StudioContext.tsx:1652`): **bỏ** `if (length > 0) return`, nối vào cuối mảng, chọn vùng mới (`setSelectedLogoId`)
- [ ] Cập nhật chữ ký trong `StudioContextValue.ts` và mọi chỗ gọi (`StudioLogoPanel`, `MobileLogoPanel`)

### Tab
- [ ] `StudioContextValue.ts:150` `StudioTool`: bỏ `'logo'`, thêm `'text' | 'image'`
  - FE không đọc lại `active_tool` lúc mở project (chỉ gửi lên khi lưu), nên **không cần map** `logo` → `text`. BE giữ `"logo"` chỉ để document cũ vẫn validate.
- [ ] `StudioToolRail.tsx:38`: thay mục `logo` bằng `text` (icon `Type`) + `image` (icon `ImageIcon`), cùng vị trí sau "Làm mờ"
- [ ] `mobile/MobileStudioToolRail.tsx:23,38`: `TOOL_ORDER` và danh sách mục như trên
- [ ] i18n: `studio.tools.text` = "Chèn chữ" / "Text", `studio.tools.image` = "Chèn ảnh" / "Image"
- [ ] `analytics/events.ts:83`: thay `'logo'` bằng `'text' | 'image'`
- [ ] `StudioInspector.tsx:577`: route `text` và `image` **tạm** về `StudioLogoPanel` (P8/P9 thay bằng panel thật)
- [ ] `pages/Studio.tsx:2381, 2958`: tạm `logoInteractive={(selectedTool === "text" || selectedTool === "image") && !isPlaying}`. P6 thay bằng tách theo type.
- [ ] `pages/Studio.tsx:2775`: nhánh inspector mobile `selectedTool === "logo"` → `text` / `image`
- [ ] Tìm hết chỗ còn `'logo'` là tool id (`grep -rn "'logo'\|\"logo\"" frontend/src`) và sửa (trừ i18n key `studio.logo.*`)

## Test
- [ ] `studioLogo.test.ts`:
  - [ ] normalize chữ cũ (fontSize 24 → 14, strokeWidth 1 → outlineWidth ≈ 0.59, …)
  - [ ] normalize 2 lần ra cùng kết quả
  - [ ] vùng ảnh không bị đổi
- [ ] Test context: `addLogoRegion('text')` 3 lần → 3 vùng, vùng mới được chọn
- [ ] Sửa test đang dùng tool `'logo'` (`Studio.mobileShell.test.tsx`, `StudioSettingsModal.test.tsx`, …)

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio
```
Chrome: 2 tab mới hiện trên thanh công cụ (desktop + mobile), bấm vào không lỗi console. Project có logo chữ cũ mở ra không lỗi.

## Xong khi
`tsc` sạch, test pass (so baseline), app chạy được với 2 tab mới.
