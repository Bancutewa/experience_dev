# P05: Frontend: cảnh báo tối thiểu khi có `failed_segment_ids`

> Spec: §12.2 (bản tối thiểu), §22 Phase 1. Phụ thuộc: P04.

**Mục tiêu:** user biết có câu chưa dịch được. Dòng rỗng không được âm thầm đi tiếp: dub segment bắt buộc `text` không rỗng (`schemas.py:385`, `min_length=1`), nên dòng rỗng sẽ làm tạo lồng tiếng lỗi validate.

**File (xác nhận khi làm):** `frontend/src/api/types.ts`, `frontend/src/features/studio/StudioContext.tsx`, `frontend/src/features/studio/StudioDialoguePanel.tsx`, `frontend/src/features/studio/mobile/MobileDialogueSegmentList.tsx`, file i18n

## Checklist

- [ ] Type output translate thêm `failed_segment_ids?: string[]`
- [ ] Translate xong mà có failed → toast/banner "Dịch xong X/Y câu, N câu chưa dịch được" (qua `t('key')`, không hardcode chữ)
- [ ] Dòng failed nhìn ra được là chưa dịch (vd ô rỗng có placeholder), user sửa tay được
- [ ] Bấm tạo lồng tiếng khi còn dòng rỗng → báo lỗi dễ hiểu (vd "Còn N câu chưa có bản dịch"), không để lỗi validate 422 chung chung
- [ ] Mobile: cảnh báo hiện được
- [ ] Theo luật FE trong `CLAUDE.md`: không hardcode màu, không inline style cho layout

## Test
- [ ] vitest: output có `failed_segment_ids` → hiện cảnh báo, đúng số câu
- [ ] vitest: không có failed → không hiện gì
- [ ] Chrome: giả lập output có failed (sửa tay `translate_output.json` hoặc mock API) → thấy cảnh báo, dòng trống, chặn tạo lồng tiếng đúng thông báo

## Verify
```bash
cd frontend && npx vitest run src/features/studio && npm run build
```

## Xong khi
Test pass, build pass, Chrome thấy đúng. Phase 1 (P01–P05) xong, có thể deploy cùng nhau.
