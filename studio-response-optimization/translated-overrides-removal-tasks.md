# Tasks — Xóa `translatedOverrides`

Plan: `translated-overrides-removal-plan.md`. Thứ tự: BE trước (BE đọc thẳng `translate.json` vẫn đúng với FE cũ, vì FE cũ ghi song song vào câu), FE sau. Mỗi task một commit.

Quy tắc khi code và lệnh test: như `translation-voice-state-tasks.md` (karpathy-guidelines + ponytail; BE `POSTGRES_TEST_URL` + `--basetemp=C:/project/test/pytest`; FE `NODE_OPTIONS=--no-experimental-webstorage`).

Đã chốt (xem plan): không gộp dữ liệu override cũ; bỏ hẳn field trong schema.

---

## OV-BE. BE bỏ override ở mọi chỗ

Files: `studio_document.py`, `projects_studio.py`, `studio_operations.py`, `models/schemas.py`

- [x] `needs_revoice_ids`: text = `line.text`, bỏ đọc override.
- [x] `_lines_with_dub`: bỏ tham số `overrides`; GET không trả field `translatedOverrides`.
- [x] `_apply_segment_updates`: câu không gửi giữ nguyên `stored`, bỏ bước gộp override.
- [x] `write_translate_segments`, translate xong (`run_operation`), import xong (`import_asset`): bỏ bước xóa override.
- [x] `write_subtitle_style`: bỏ dòng thêm `translatedOverrides: {}`.
- [x] Schema `StudioDocumentBody`: bỏ `translated_overrides` (và khỏi `exclude` của `validate_serialized_size`); `save_draft` bỏ nhánh ghi override; `_document_body_without_files` bỏ `pop("translatedOverrides")`.
- [x] Xóa `read_translated_overrides`, `write_translated_overrides` (không còn ai gọi).

Test (sửa test cũ, không thêm logic mới):
- [x] `test_studio_needs_revoice.py`: bỏ `test_override_text_is_compared`; các test còn lại pass.
- [x] `test_studio_api.py`: bỏ/sửa test giữ override (`test_segment_update_keeps_override_text_of_lines_not_sent`, test GET gộp override); PATCH có `translatedOverrides` → 422.
- [x] `test_studio_operations.py`, `test_studio_asset_import.py`, `test_subtitle_region_apply.py`: bỏ assert xóa/giữ override.
- [x] Project còn key `translatedOverrides` trong `subtitle.json`: GET không trả field này, không lỗi (test mới).
- [x] `grep -rn "translated_overrides\|translatedOverrides" backend/app` trả về rỗng.

## OV-FE. FE bỏ state `translatedOverrides`

Files: `StudioContext.tsx`, `StudioContextValue.ts`, `api/types.ts`, `pages/Studio.tsx`, `dialogueRows.ts`, `studioUtils.ts` (`translatedTextAt`), `studioAssBuilder.ts`

- [ ] Context: bỏ state, ref, `parseTranslatedOverrides`, `setTranslatedOverrides`, khỏi context value; `syncStudioDocumentData` nạp câu như BE trả (không gộp).
- [ ] `api/types.ts`: bỏ `translatedOverrides` khỏi `StudioDocumentBodyDto`.
- [ ] `Studio.tsx`, chỗ ghi:
  - `onUpdateText` (2 chỗ), rút gọn AI (`commitShortenedLines`): chỉ gọi `updateTranslatedSegment`;
  - xóa câu (4 chỗ): bỏ đoạn xóa override;
  - `startTranslation`: bỏ `setTranslatedOverrides({})`;
  - dịch lại câu trống (`translateRetry`): bỏ đoạn lọc override; trước khi dịch vẫn lưu ngay các sửa chưa lưu (thay `flushTranslatedText(translatedOverrides)` bằng lưu danh sách hiện tại).
- [ ] `Studio.tsx`, chỗ đọc: `translatedSegments` dùng thẳng `translatedResult.segments`; các lời gọi `translatedTextAt(...)` bỏ tham số override.
- [ ] `translatedTextAt`, `buildDialogueRows`/`useDialogueRows`, `buildAssFromStudioState`: bỏ tham số override.
- [ ] `grep -rn "translatedOverrides" frontend/src --include=*.ts --include=*.tsx` (không tính test) trả về rỗng.

Test (16 file đang dùng override; sửa mock và kỳ vọng):
- [ ] `dialogueRows.test.ts`, `StudioContext.translatePersist.test.tsx`.
- [ ] `Studio.*.test.tsx`: `automationState`, `autoShorten`, `dubSeeding`, `expiry`, `mobileExport`, `mobileShell`, `mobileSubtitle`, `mobileTranscript`, `mobileTranslateDub`, `multiVoiceGenerate`, `regenerateConfirmation`, `translateMode`, `translateQuote`, `ttsGenerate`.
- [ ] Test mới: sửa câu → text hiện trên dòng thoại và phụ đề lấy từ câu (không qua override); dịch lại câu trống vẫn lưu sửa chưa lưu trước khi gọi.
- [ ] `npm run build` pass.

## Kiểm tra tay

- [ ] Project còn key `translatedOverrides` cũ (tạo tay trong `subtitle.json`): F5 không lỗi, hiện text của `translate.json`.
- [ ] Sửa câu, sửa về như cũ: cảnh báo tạo lại giọng đúng.
- [ ] Rút gọn AI 1 câu: text mới hiện ở dòng thoại và phụ đề.
- [ ] Xóa câu, thêm câu, dịch lại, dịch lại câu trống: chạy như cũ.
- [ ] Render: phụ đề trên video là text mới nhất.
