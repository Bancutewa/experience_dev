# P05: Frontend: cảnh báo tối thiểu khi có câu chưa dịch được

> Spec: §12.2 (bản tối thiểu), §22 Phase 1. Phụ thuộc: P04.

**Mục tiêu:** user biết có câu chưa dịch được. Dòng rỗng không được âm thầm đi tiếp: dub segment bắt buộc `text` không rỗng (`schemas.py`, `min_length=1`), nên dòng rỗng sẽ làm tạo lồng tiếng lỗi 422.

## Quyết định khi làm (2026-10-02)

**Không đọc `failed_segment_ids` từ output operation.** Lý do:
- Sau khi dịch xong, FE tải lại draft `studio/translate.json` (`syncStudioDocumentData`), không đọc output operation. Draft **không có** `failed_segment_ids`; muốn có phải sửa thêm backend.
- Dòng failed chính là dòng **có câu nguồn nhưng bản dịch rỗng** (P04 để `text = ""`). Nhận diện theo dữ liệu dòng thì đơn giản hơn, còn nguyên khi mở lại project, và tự hết khi user điền tay. Không cần sửa backend.
- Hệ quả: dòng mà user tự xoá trắng bản dịch cũng bị tính "chưa dịch". Như vậy là đúng, vì dòng đó cũng không tạo giọng được.

**Mirror pattern có sẵn:** dùng thanh vấn đề đang ghim trên danh sách dòng (`StudioDialogueIssues`, đang có "Lỗi tạo giọng", "Giọng tràn khung"…), thêm loại `untranslated`. Dòng rỗng đã có sẵn placeholder "— chưa dịch —".

## Checklist

- [x] `dialogueIssues.ts`: thêm loại `untranslated` (đứng đầu danh sách) + hàm `isUntranslatedRow` (có `originalText`, `text` rỗng)
- [x] `StudioDialogueIssues.tsx`: màu cho loại mới (tone `danger` sẵn có)
- [x] Thanh vấn đề hiện "Chưa dịch N" + chip `#N` để nhảy tới dòng, nút ‹ › và ? giải thích; desktop và mobile dùng chung component nên mobile tự có
- [x] Dòng chưa dịch hiện placeholder "— chưa dịch —" (có sẵn), user sửa tay được
- [x] `Studio.tsx`: còn dòng chưa dịch thì `canGenerateDub = false` → khoá nút "Tạo lồng tiếng" (desktop + mobile). Nút khoá nên cũng không gửi báo giá với text rỗng (không còn lỗi 422)
- [x] Prop mới `blockedReason` cho `StudioDubConfig` / `MobileDubControls` (truyền qua `MobileTranslateDubPanel` bằng `dubBlockedReason`): ô nhắc ngay trên nút hiện "Còn N câu chưa có bản dịch…" thay cho câu mặc định "Cần chạy Dịch xong…" (câu đó sai khi đã dịch xong)
- [x] i18n `vi`/`en`: `studio.dialogue.issues.untranslated`, `studio.dialogue.issues.label.untranslated`, `studio.errors.untranslatedSegments`
- [x] Luật FE trong `CLAUDE.md`: không hardcode màu (dùng token `danger`), không inline style, mọi chuỗi qua `t()`

## Test
- [x] vitest `dialogueIssues.test.ts`: dòng có nguồn mà bản dịch rỗng/khoảng trắng → `untranslated` (kể cả dòng đã có giọng); dòng nguồn rỗng không tính; điền bản dịch → hết. Sửa kỳ vọng cũ thêm `untranslated: []`.
- [x] Chrome desktop (project 30): xoá trắng bản dịch dòng #1 → thanh "Chưa dịch 1 · #1", dòng hiện "— chưa dịch —"; tab Lồng tiếng: nút khoá, ô nhắc "Còn 1 câu chưa có bản dịch…"; điền lại → thanh và ô nhắc biến mất, nút mở lại. Console không lỗi. Không bấm tạo lồng tiếng. Draft project 30 đã khôi phục y bản gốc.
- [ ] Chrome mobile: chưa thử bằng mắt (dùng chung component thanh vấn đề; ô nhắc qua `MobileDubControls`)

## Verify
```bash
cd frontend && npx vitest run src/features/studio && npm run build
```

## Kết quả (2026-10-02) ✅
- vitest studio: **564 passed**; vitest toàn bộ: 2 fail có sẵn (`seoCrawlFiles`, CRLF), không fail mới; `npm run build` pass.
- File đổi: `features/studio/dialogueIssues.ts`, `features/studio/dialogueIssues.test.ts`, `features/studio/StudioDialogueIssues.tsx`, `features/studio/StudioDubConfig.tsx`, `features/studio/mobile/MobileDubControls.tsx`, `features/studio/mobile/MobileTranslateDubPanel.tsx`, `pages/Studio.tsx`, `i18n/locales/vi.json`, `i18n/locales/en.json`.
- Ghi nhận (có sẵn, không do P05): mỗi lần sửa tay một dòng dịch, autosave ghi lại draft với `originalText` thay `original_text` và làm mất field `translate_style` trong `translate.json`.

Phase 1 (P01–P05) xong phần Studio, có thể deploy cùng commit backend `11c208b7`.

Automation chưa theo P05: vẫn bỏ qua dòng dịch rỗng rồi lồng các câu còn lại. Đã chốt dừng và báo cùng câu với Studio. Chưa code — [P05b](P05b-be-automation-dung-khi-chua-dich.md).
