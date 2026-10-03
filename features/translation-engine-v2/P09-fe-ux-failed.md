# P09: Frontend: đánh dấu dòng lỗi, nút "Thử lại N câu"

> Spec: §12.2, §22 Phase 3. Phụ thuộc: P05, P08.

**Mục tiêu:** UX đầy đủ cho câu chưa dịch được, reuse pattern per-row TTS failure đang có.

**File (xác nhận khi làm):** `frontend/src/features/studio/StudioDialoguePanel.tsx`, `frontend/src/features/studio/StudioContext.tsx`, `frontend/src/features/studio/mobile/MobileDialogueSegmentList.tsx`, `frontend/src/features/studio/dialogueRows.ts`, `frontend/src/api/`, file i18n

## Checklist

- [x] Mirror pattern có sẵn: nút 2 bước giống "Tạo lại giọng" từng dòng (bấm 1 = báo giá, nút xác nhận mang giá + ✕), banner dùng thanh cảnh báo P05 (`StudioDialogueIssues`)
- [x] Nút **"Dịch lại N câu"** nằm trong banner "Chưa dịch" (desktop + mobile). Không làm banner riêng "Dịch hoàn tất X/Y câu": banner P05 đã có số câu, chip `#N` và ‹ › để nhảy dòng
- [x] Dòng chưa dịch có viền đỏ (`border-danger/40 bg-danger/10`, cùng màu dòng "đọc quá nhanh"); đang dịch thì không đánh dấu
- [x] Bấm chip / ‹ › → nhảy tới dòng (có sẵn từ P05)
- [x] Gọi API P08: báo giá `node: translate` + `target_segment_ids` (billing key mới `translateTarget`), tạo operation translate với `options.target_segment_ids`. Trước khi gửi: flush các dòng sửa tay chưa lưu (`flushTranslatedText`), bỏ override của các dòng được dịch lại
- [x] Lần dịch lại **không xoá** danh sách đang hiện (`startStudioOperation` chỉ xoá `translatedResult` khi dịch cả video); xong thì cập nhật đúng các dòng đó
- [x] Sửa tay một dòng trống → số N giảm, báo giá được xin lại cho đúng số câu còn lại
- [x] Lỗi: dùng chỗ báo lỗi dịch có sẵn (`operationErrors.translate`); quote bị chặn (thiếu credit, lỗi quote) hiện `StudioQuoteSummary` dưới nút
- [x] Mobile: nút cỡ chạm (`min-h-9`), viền đỏ trên thẻ dòng
- [x] Luật FE: không hardcode màu, không inline style, i18n (`studio.dialogue.issues.retry|retryConfirm|retryHint`)

**File:** `features/studio/useTranslateRetry.ts` (mới), `StudioDialogueIssues.tsx`, `StudioDialoguePanel.tsx`, `mobile/MobileDialogueSegmentList.tsx`, `mobile/MobileTranslateDubPanel.tsx`, `StudioContext.tsx`, `StudioContextValue.ts`, `studioQuoteInputKey.ts`, `pages/Studio.tsx`, `i18n/locales/{vi,en}.json`

## Test
- [x] vitest `useTranslateRetry`: chỉ đếm dòng có nguồn mà bản dịch rỗng; bấm 1 báo giá đúng id, bấm 2 gọi `start` đúng id; điền tay 1 dòng → N giảm + xin lại giá; đang dịch → khoá + bỏ chọn
- [x] vitest panel desktop: viền đỏ đúng dòng, không đánh dấu khi đang dịch, nút "Dịch lại 1 câu", xác nhận/✕, chưa có giá → nút xác nhận khoá + "Đang tính giá…"
- [x] vitest mobile: viền đỏ + nút cỡ chạm
- [x] vitest quote key: dịch lại khác key dịch cả video, khác theo id
- [x] Chrome desktop + mobile (dưới)

## Verify
```bash
cd frontend && npx vitest run src/features/studio src/pages && npm run build
```

## Kết quả (2026-10-03) ✅

- vitest `src/features/studio` + `src/pages`: **1016 passed** (105 file). `npm run build` pass (chỉ cảnh báo chunk > 500 kB có sẵn).
- **Chrome, project 30, Gemini thật** (backup `scratchpad/p30_translate_p09_backup.json`, xoá trắng #5, #100):
  - Desktop: banner "Chưa dịch 2" + "Dịch lại 2 câu" + chip #5 #100; dòng #5 viền đỏ "— chưa dịch —". Sửa tay #4 = "SUA TAY P09" (chưa đợi autosave) → bấm "Dịch lại" → "Xác nhận dịch lại 2 câu" ✕ → bấm → thanh tiến độ, danh sách vẫn hiện, #5 "Đang dịch…" → vài giây sau #5 "hương vị Quảng Đông chính gốc", banner biến mất.
  - File draft trên server: chỉ đổi **#4 (giữ sửa tay), #5, #100**; 276 dòng còn lại y nguyên.
  - Mobile (iframe 390px — cửa sổ Chrome không thu nhỏ được): banner + nút cao 36px, 2 dòng viền đỏ, bấm 2 bước → #100 "thơm quá đi", banner biến mất.
  - Console không lỗi. Sau test đã trả chữ mọi dòng về như backup.
- Giá dịch local đang 0 credit nên nút xác nhận không hiện số credit; nhánh có giá dùng chung `studioQuoteCtaSuffix` như nút "Tạo lại giọng".

## Xong khi
Test pass, build pass, Chrome thấy đúng. Phase 3 xong.
