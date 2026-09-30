# P5: Frontend: dữ liệu, context, 2 tab trên thanh công cụ

> Plan: §5.1, §5.2. Phụ thuộc: P1.

**Mục tiêu:** FE có kiểu dữ liệu mới, normalize chữ cũ đúng một lần, thêm được nhiều vùng, và thanh công cụ có 2 tab mới thay cho Logo. Panel và preview thật làm ở P6–P9; phase này chỉ nối khung cho app chạy được.

**File:**
- `frontend/src/api/types.ts`
- `frontend/src/features/studio/StudioContextValue.ts`
- `frontend/src/features/studio/StudioContext.tsx`
- `frontend/src/features/studio/studioLogo.ts`
- `frontend/src/features/studio/StudioIcons.tsx`
- `frontend/src/features/studio/StudioToolRail.tsx`
- `frontend/src/features/studio/mobile/MobileStudioToolRail.tsx`
- `frontend/src/features/studio/StudioInspector.tsx`
- `frontend/src/features/studio/StudioLogoPanel.tsx`, `mobile/MobileLogoPanel.tsx` (chỉ chỗ gọi `addLogoRegion`)
- `frontend/src/pages/Studio.tsx`
- `frontend/src/analytics/events.ts`
- `frontend/src/i18n/locales/vi.json`, `en.json`

## Checklist

### Kiểu dữ liệu
- [x] `api/types.ts` `StudioLogoRegion`: thêm `styleVersion, isBold, isItalic, isUnderline, textCase, outlineColor, outlineWidth, backgroundColor, backgroundOpacity, characterSpacing, align, presetStyle`. Để **tuỳ chọn** vì `logo.json` lưu trước P1 không có chúng.
- [x] `textStyleOf(region): SubtitleStyle` và `textStylePatch(style): Partial<StudioLogoRegion>` (`studioLogo.ts`), để P7/P9/P10 dùng lại code style/ASS của phụ đề

### Normalize chữ cũ (`studioLogo.ts`)
- [x] `normalizeLogoRegion(region)`: chỉ chạy khi `type === 'text' && styleVersion !== 2`
  - [x] `fontSize = round(fontSize × 640/1080)`, tối thiểu 8
  - [x] `outlineWidth = strokeWidth × 640/1080` (làm tròn 1 chữ số thập phân), `outlineColor = strokeColor`
  - [x] nền tắt, `align = 'left'`, các field style còn lại lấy mặc định (`TEXT_STYLE_DEFAULTS`)
  - [x] `styleVersion = 2` (`TEXT_STYLE_VERSION`)
- [x] Gọi normalize khi nạp logo từ document (`StudioContext.tsx`, khối `!logoDirtyRef.current`). `lastPersistedLogoJsonRef` giữ bản **gốc**, nên lần lưu kế tiếp (sửa bất kỳ, hoặc flush trước render) sẽ ghi bản đã đổi xuống.
- [x] `createDefaultLogoRegion(duration, type)`:
  - chữ mới có đủ style mặc định, `styleVersion: 2`, cỡ = cỡ mặc định của phụ đề (20);
  - `endTime = duration`;
  - **id** `logo_${Date.now()}_${6 ký tự ngẫu nhiên}`: bấm "+ Thêm" nhanh trong cùng 1 ms không ra id trùng. Cùng kiểu với `dub_${Date.now()}_${random}` đang có.

### Context
- [x] `addLogoRegion(type: 'text' | 'image')`: **bỏ** `if (length > 0) return`, nối vào cuối mảng, chọn vùng mới
- [x] Cập nhật chữ ký trong `StudioContextValue.ts` và chỗ gọi (`StudioLogoPanel`, `MobileLogoPanel` tạm gọi `addLogoRegion('text')`, sẽ thay ở P8/P9/P11)

### Tab
- [x] `StudioTool`: bỏ `'logo'`, thêm `'text' | 'image'`. FE không đọc lại `active_tool` khi mở project nên **không cần map**.
- [x] Icon: thêm `TextIcon` (chữ "T", cùng kiểu nét với các icon khác trong `StudioIcons.tsx`); tab ảnh dùng lại `LogoIcon` (vốn là hình bức ảnh)
- [x] `StudioToolRail.tsx`: thay mục `logo` bằng `text` + `image`, cùng vị trí sau "Làm mờ"
- [x] `mobile/MobileStudioToolRail.tsx`: `TOOL_ORDER` và danh sách mục
- [x] i18n: `studio.tools.text` = "Chèn chữ" / "Text", `studio.tools.image` = "Chèn ảnh" / "Image" (giữ key `studio.tools.logo`, panel cũ và modal Setting còn dùng)
- [x] `analytics/events.ts` `AnalyticsStudioTool`: thay `'logo'` bằng `'text' | 'image'`
- [x] `StudioInspector.tsx`: `text` và `image` **tạm** về `StudioLogoPanel` (có comment `ponytail:`), P8/P9 thay bằng panel thật
- [x] `pages/Studio.tsx`: 2 chỗ `logoInteractive` → `(text || image) && !isPlaying`; nhánh panel mobile → `text || image`. P6 tách theo type.
- [x] Không còn `'logo'` làm tool id trong code (trừ i18n `studio.logo.*`, `SectionId` của modal Setting và `MobileRegionReview` chưa được dùng, để P11)

## Test
- [x] `studioLogo.test.ts` (+6):
  - [x] chữ cũ đổi đơn vị: fontSize 24 → 14, strokeWidth 3 → outlineWidth 1.8, nền tắt, vị trí/chữ/màu/thời gian giữ nguyên
  - [x] normalize 2 lần ra cùng object (mở lại project không nhỏ đi)
  - [x] chữ cũ quá nhỏ (10) → 8
  - [x] vùng ảnh không đổi
  - [x] chữ mới tạo ra đã ở `styleVersion 2`, không bị normalize
  - [x] vùng chữ ↔ `SubtitleStyle` chuyển qua lại không mất field
- [x] mới `StudioContext.logoRegions.test.tsx` (2):
  - [x] `addLogoRegion` text/image/text → 3 vùng đúng thứ tự, 3 id khác nhau, vùng cuối được chọn, `endTime` = độ dài video
  - [x] mở project có chữ cũ → đã normalize
- [x] `Studio.mobileShell.test.tsx`: tab `'logo'` → `'text'` (11 chỗ), thanh công cụ mobile 6 tab, bấm "Chèn chữ" không pause/seek, `data-tool` = `text`

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio src/components/projects
```
- `tsc` sạch; nhóm Studio **739/739 pass**
- Toàn bộ `npx vitest run`: 1680 pass, 2 fail có sẵn (`seoCrawlFiles`, CRLF). `npm run build` pass.

**Chrome** (project 18, có logo chữ cũ):
- thanh công cụ: `Lời thoại | Dịch & Lồng tiếng | Phụ đề | Làm mờ | Chèn chữ | Chèn ảnh`
- bấm "Chèn chữ": panel logo tạm hiện, chọn được chữ "Text" trên video; bấm "Chèn ảnh" chuyển tab được
- không có lỗi console

**⚠️ Lưu ý tạm thời (P5 → P10), không deploy P5 riêng lẻ:** chữ đã được đổi cỡ sang đơn vị mới (vd 68 → 40; chữ mới mặc định 20), nhưng hai chỗ vẫn hiểu `fontSize` theo khung 1080:
- **Preview** vẽ `fontSize × chiều cao / 1080`, nên chữ trông nhỏ hơn khoảng 40%. P7 sửa (vẽ trong lớp scale 640 như phụ đề).
- **Video xuất ra**: trước khi render, `flushLogoRegions` lưu bản đã đổi xuống backend, mà Pillow vẫn vẽ chữ khi request chưa có ASS chữ. Chữ trong video vì vậy cũng nhỏ khoảng 40%. P10 sửa (gửi ASS chữ, Pillow không vẽ chữ nữa).

→ P5 tới P10 phải **lên production cùng một lần**. Trên local có thể thấy chữ nhỏ trong lúc làm các phase giữa.

## Xong khi ✅ (2026-09-30)
`tsc` sạch, test pass (so baseline), app chạy được với 2 tab mới.
