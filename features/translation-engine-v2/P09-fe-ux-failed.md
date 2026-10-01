# P09: Frontend: đánh dấu dòng lỗi, nút "Thử lại N câu"

> Spec: §12.2, §22 Phase 3. Phụ thuộc: P05, P08.

**Mục tiêu:** UX đầy đủ cho câu chưa dịch được, reuse pattern per-row TTS failure đang có.

**File (xác nhận khi làm):** `frontend/src/features/studio/StudioDialoguePanel.tsx`, `frontend/src/features/studio/StudioContext.tsx`, `frontend/src/features/studio/mobile/MobileDialogueSegmentList.tsx`, `frontend/src/features/studio/dialogueRows.ts`, `frontend/src/api/`, file i18n

## Checklist

- [ ] Tìm pattern per-row TTS failure đang dùng, mirror y nguyên (không tự chế UI mới)
- [ ] Banner "Dịch hoàn tất X/Y câu" + nút **"Thử lại N câu"** (thay cảnh báo tối thiểu của P05)
- [ ] Dòng failed có marker giống dòng TTS lỗi
- [ ] Bấm vào cảnh báo → nhảy tới dòng failed đầu tiên (rồi dòng tiếp theo)
- [ ] "Thử lại N câu" gọi API P08 với `target_segment_ids = failed_segment_ids`, hiện progress, xong thì cập nhật đúng các dòng đó
- [ ] User đã tự điền dòng failed → không còn tính là failed nữa
- [ ] Thông báo lỗi thân thiện theo mã lỗi (§15), qua `t('key')`
- [ ] Mobile: marker + nút thử lại dùng được
- [ ] Luật FE trong `CLAUDE.md`: không hardcode màu, không inline style cho layout, i18n

## Test
- [ ] vitest: có failed → banner + nút đúng số câu; marker đúng dòng
- [ ] vitest: bấm thử lại → gọi API với đúng id
- [ ] vitest: điền tay dòng failed → số N giảm
- [ ] Chrome desktop + mobile: luồng đầy đủ (giả lập failed như P05)

## Verify
```bash
cd frontend && npx vitest run src/features/studio && npm run build
```

## Xong khi
Test pass, build pass, Chrome thấy đúng. Phase 3 xong.
