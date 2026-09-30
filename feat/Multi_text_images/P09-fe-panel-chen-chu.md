# P9: Frontend: panel Chèn chữ (style đầy đủ như phụ đề)

> Plan: §5.3, chốt #4. Phụ thuộc: P7.

**Mục tiêu:** panel tab Chèn chữ là danh sách thẻ. Mỗi thẻ có nội dung + **đủ bộ tuỳ chỉnh của phụ đề** + độ mờ, căn chỉnh, thời gian, xoá. Bộ tuỳ chỉnh dùng chung component với phụ đề, **không đổi hành vi của form phụ đề**.

**File:**
- `frontend/src/features/studio/StudioSubtitleStyleForm.tsx` (tách khối)
- mới `frontend/src/features/studio/StudioTextPanel.tsx`
- `StudioRegionParts.tsx` (từ P8), `StudioInspector.tsx`, i18n
- test mới `StudioTextPanel.test.tsx`

## Checklist

### Tách bộ tuỳ chỉnh dùng chung
- [x] `SubtitleStyleFields({ style, onChange })` (export) trong `StudioSubtitleStyleForm.tsx`, gồm đúng các khối mà form phụ đề đang có:
  - [x] Mẫu có sẵn (presets)
  - [x] Font + cỡ chữ
  - [x] Định dạng: B / U / I + TT / tt / Tt
  - [x] Màu sắc & hiệu ứng: màu chữ, viền (màu + độ dày), nền (bật/tắt + màu + độ mờ)
  - [x] ~~Giãn chữ~~: form phụ đề **không có** ô này, nên không thêm (field `characterSpacing` vẫn được preset đặt)
- [x] Form phụ đề render `<SubtitleStyleFields />` đúng chỗ cũ. **Giữ riêng**: bật/tắt phụ đề, chữ xem trước, "Bố cục & Vị trí". Thẻ `<datalist>` màu chuyển vào trong khối chung (ẩn, không đổi giao diện).
- [x] ~~Export thêm `Row`, `SegmentedGroup`, `SegmentBtn` để panel chữ thêm hàng "Căn dòng"~~ → hàng căn lề chuyển vào bộ dùng chung (xem "Sửa sau review")
- [x] Test form phụ đề hiện có vẫn pass (28/28), không đổi giao diện phụ đề

### Panel (`StudioTextPanel.tsx`)
- [x] Khung copy `StudioBlurPanel` (qua `StudioRegionParts` của P8): header "Chèn chữ" + số đếm + "+ Thêm chữ" (`addLogoRegion('text')`), empty state, danh sách `type === 'text'`, `#n` theo thứ tự trong danh sách chữ, bấm thẻ → chọn + tua
- [x] Mọi thẻ:
  - [x] `textarea` nội dung (tối đa 500 ký tự như BE). Enter / Ctrl+Enter: xem "Sửa sau review"
  - [x] thời gian bắt đầu/kết thúc + ⏱ + báo lỗi
  - [x] nút xoá
- [x] **Chỉ thẻ đang chọn** mở thêm (để danh sách không quá dài):
  - [x] bộ tuỳ chỉnh dùng chung, qua `textStyleOf(region)` → `textStylePatch(style)` (P5)
  - [x] căn lề (`align` trái/giữa/phải): nay nằm trong bộ dùng chung
  - [x] độ mờ (`opacity`)
  - [x] căn vị trí X/Y (`RegionAlign`, đo theo id)
- [x] Sửa một thẻ dùng ref tới danh sách mới nhất (như P8)
- [x] `StudioInspector.tsx`: `selectedTool === 'text'` → `<StudioTextPanel />`. Inspector không còn dùng `StudioLogoPanel`; file đó **giữ lại tới P11** vì modal Setting còn nhúng nó.
- [x] i18n vi/en `studio.text.{add, addFirst, empty, hint, deleteTitle, content, placeholder}`; căn lề dùng `studio.subtitleStyle.{align, alignLeft, alignCenter, alignRight}`

## Sửa sau review (2026-09-30)

User: "enter là để xác nhận thì hay hơn, như cách mình chỉnh sub ở tab dịch và lồng tiếng… căn chỉnh phụ đề… xuống dòng thì bấm alt enter hay ctrl enter".

- [x] Ô nội dung (`TextContentField` trong `StudioTextPanel.tsx`): **mỗi phím hiện ngay trên video** (Studio tự lưu sau khi ngừng gõ, `debouncedLogoRegions`). **Enter** → xong (rời ô); **Esc** → trả về chữ lúc bắt đầu sửa rồi rời ô; **Ctrl+Enter / Alt+Enter** → xuống dòng (Shift+Enter vẫn xuống dòng).
  - Bản đầu để video chỉ đổi sau Enter (như tab Dịch); user muốn video hiện theo khi gõ → đổi lại, và làm luôn cho tab Dịch & Lồng tiếng (dưới).
- [x] Tab **Dịch & Lồng tiếng** (desktop): lúc sửa một câu, video hiện đúng bản nháp đang gõ (`onDraftTextChange` → `dialogueDraft` trong `Studio.tsx`, thay chữ phụ đề khi `selectedTool === 'translate'`, dù playhead đang ở câu nào). Enter/rời ô vẫn lưu như cũ, Esc bỏ; xong/bỏ/rời tab → bỏ bản nháp khỏi video. Mobile không đổi (bảng sửa câu che video, có nút Lưu riêng).
- [x] Hàng **Căn lề** (trái / giữa / phải, icon lucide) chuyển vào `SubtitleStyleFields`, nằm dưới "Định dạng" → **tab Phụ đề cũng có**, và thẻ chữ có ở cùng chỗ.
  - Phụ đề: căn lề đổi luôn `positionX` 7.5 / 50 / 92.5, y như control cũ đã có trước commit `d5258e1d` (ASS builder và preview vẫn neo khối theo `positionX` + `align`). Phụ đề sang hẳn bên trái / phải khung.
  - Chữ chèn: `textStylePatch` không lấy `positionX`, nên chữ giữ `x` của nó, chỉ căn các dòng với nhau.
- [x] Chữ chèn **mặc định căn giữa** (user chốt 2026-09-30): `TEXT_STYLE_DEFAULTS.align`, fallback của `textStyleOf`, và default BE `StudioLogoRegion.align` đều là `center`. Phụ đề vốn đã mặc định căn giữa. Chữ đã lưu `align: 'left'` thì giữ nguyên, không migrate.
- [x] **Không** thêm "căn đều" (icon thứ 4 trong ảnh): libass không có justify, preview CSS sẽ khác video xuất ra.
- [x] i18n: bỏ `studio.text.lineAlign`, `studio.text.align.*`; thêm `studio.subtitleStyle.{align, alignLeft, alignCenter, alignRight}`; sửa `studio.text.placeholder`.

## Test (`StudioTextPanel.test.tsx`, 10 + `StudioSubtitleStyleForm.align.test.tsx`, 4)
- [x] chỉ liệt kê chữ, đánh số trong danh sách chữ
- [x] "+ Thêm chữ" và empty state → `addLogoRegion('text')`
- [x] mỗi phím sửa ngay chữ đó, đủ 3 vùng, không chọn lại thẻ; Enter rời ô, không ghi thêm
- [x] Ctrl+Enter, Alt+Enter thêm dòng, vẫn trong ô
- [x] Esc trả về chữ lúc bắt đầu sửa, rời ô
- [x] `StudioDialoguePanel.test.tsx` (+3): bản nháp báo lên theo từng phím, Enter lưu rồi báo `null`; Esc báo `null` không lưu; rời panel giữa chừng báo `null`
- [x] căn lề phụ đề: trái/giữa/phải → `align` + `positionX` 7.5/50/92.5; nút đang chọn có `aria-pressed`
- [x] chỉ thẻ đang chọn có bộ tuỳ chỉnh (B, presets)
- [x] bấm B → `isBold` của chữ đó (giữ `text`, `x`); "Căn giữa" → `align: 'center'`, giữ `x`, không có `positionX`
- [x] bấm thẻ → chọn + tua tới `startTime`
- [x] xoá không chọn thẻ

## Verify
```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio src/pages/Studio src/components/projects
```
- `tsc` sạch. Toàn bộ frontend: **1706 pass**, 2 fail có sẵn (`seoCrawlFiles`). `npm run build` pass.
- Sau "Sửa sau review": `tsc` sạch, toàn bộ frontend **1715 pass**, 2 fail có sẵn (`seoCrawlFiles`).

**Chrome sau review** (project 18, đã trả dữ liệu về như cũ):
- thẻ chữ (bản đầu, video đổi sau Enter): Ctrl+Enter + Alt+Enter → 2 dòng mới; Enter → video cập nhật, rời ô; Esc → ô trở lại nội dung đã lưu
- tab Dịch (bản sau): nháy đúp câu #1, gõ " XYZ" → phụ đề trên video thành "CHO CÁC BẠN XEM BẤT NGỜ NÀY XYZ" ngay; Esc → về chữ cũ, không lưu. Không lỗi console
- thẻ chữ "Căn trái" → các dòng căn trái, khung chữ đứng yên
- tab Phụ đề có hàng "Căn lề": trái → phụ đề sang trái khung, phải → sang phải, giữa → về `left: 50%`. Không lỗi console.

**Chrome** (project 18, 2 chữ có sẵn "aaa"/"bbbbb"):
- 2 thẻ chữ; chỉ thẻ đang chọn mở bộ style (mẫu, font, cỡ, B/U/I, màu, viền, nền, căn dòng, độ mờ)
- bấm B ở thẻ #1 → **chỉ** chữ #1 trên video đậm lên (font-weight 400 → 700), chữ #2 giữ nguyên
- đã bấm B lần nữa để trả về như cũ; không có lỗi console

## Xong khi ✅ (2026-09-30)
Test pass, kiểm tra Chrome như trên. Tab Phụ đề vẫn như trước (test form phụ đề pass).
