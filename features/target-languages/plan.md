# Danh sách ngôn ngữ dịch dùng chung (TARGET_LANGUAGES)

Ngày: 2026-10-28 · Trạng thái: **chưa code, chờ chốt 2 điểm ở cuối file**

## 1. Hiện trạng

Luồng: chọn ngôn ngữ nguồn → bóc lời → chọn ngôn ngữ dịch → dịch → lồng tiếng.

### Ngôn ngữ nguồn: đã có một chỗ khai báo duy nhất

- `backend/app/const/languages.py` → `TRANSCRIPT_LANGUAGES` (`zh-hans, zh-hant, en, vi, ja`), alias `zh → zh-hans`.
- API `GET /api/studio/transcript-languages` (`backend/app/api/projects.py:224`).
- FE `features/studio/transcriptLanguages.ts` gọi API, cache, gộp 2 loại tiếng Trung thành 1.
- Thêm ngôn ngữ nguồn = thêm 1 dòng ở `languages.py` + 1 preset ở `core/whisper_presets.py` (có `assert` chặn quên)
  + (tuỳ chọn) `nodes/visual_ocr/ocr.py` `_APP_LANG_TO_PADDLE`.

### Ngôn ngữ dịch / lồng tiếng: hard code rải rác

Dịch và lồng tiếng **dùng chung một bộ mã** `vi / en / zh`:

- Ngôn ngữ dịch quyết định bản dịch ra tiếng gì: `translator.py` đổi mã → tên ("Vietnamese", "Chinese")
  rồi ghép vào prompt *"translator into {lang}"*, kèm luật chữ Latin (`SCRIPT_RULES`) và kiểm tra sót chữ Hán (`_LATIN_LANGS`).
- Lồng tiếng lấy lại mã đó: `Studio.tsx:2086` `ttsLanguage = … || targetLanguage || "vi"`.
  Mã đi xuống bảng của từng provider TTS: `_VIBI_SEARCH_TERMS`, `_GOOGLE_LOCALES`, `_VBEE_LANGUAGES`, `edge_voice_*`.

Backend có nhiều bảng trùng ý: `domain/options.py` `SUPPORTED_LANGUAGES`, `translator.py` `_PROMPT_LANG_NAMES`
(`core/localization_presets.py` `LOCALIZATION_LANGUAGE_NAMES` chỉ là fallback của `_PROMPT_LANG_NAMES`; nơi gọi thẳng nó
đều là luồng localization/legacy không còn dùng). Lệnh dịch Studio (`schemas.py:166`) chỉ kiểm tra độ dài,
không so danh sách.

FE gõ tay `vi / en / zh` trong 7 ô chọn (xem mục 3).

**Lệch đang có:** ô "Tự dịch sang" ở `AddSourceModal.tsx:1651` là `vi / en / ja` (không có `zh`), mà backend chưa dịch được `ja`
(không có tên trong prompt, không có mã TTS).

### Vì sao không trả thẳng TRANSCRIPT_LANGUAGES cho ô dịch

- Mã tiếng Trung khác: nguồn dùng `zh-hans`, còn dịch + TTS + dữ liệu đã lưu dùng `zh`.
- Danh sách khác: nguồn có `ja`, còn dịch/lồng tiếng chưa có → dropdown sẽ hiện ngôn ngữ chọn được nhưng lồng tiếng lỗi.

## 2. Hướng làm (đã chốt)

Làm giống y cách ngôn ngữ nguồn đang làm, không thêm cấu trúc mới:

- `languages.py` thêm biến `TARGET_LANGUAGES` cùng dạng với `TRANSCRIPT_LANGUAGES`.
- API mới `GET /api/studio/target-languages`.
- FE gọi API này thay cho danh sách gõ tay.

**Ngoài phạm vi:** không đụng `options.SUPPORTED_LANGUAGES`, `models/job.py`, `_PROMPT_LANG_NAMES`, bảng TTS,
`ProjectDetail.tsx`, `SourceReviewPanel.tsx`, không thêm validate cho `target_lang`.

## 3. Các bước

### Backend

1. `backend/app/const/languages.py`
   ```python
   TARGET_LANGUAGES: tuple[tuple[str, str], ...] = (
       ("vi", "Vietnamese"),
       ("en", "English"),
       ("zh", "Chinese"),
   )

   def target_catalog() -> list[dict[str, str]]:
       return [{"code": code, "label": label} for code, label in TARGET_LANGUAGES]
   ```
   Sửa docstring đầu file: câu "Translate *target* languages remain separate (`domain.options.SUPPORTED_LANGUAGES`)"
   đổi thành trỏ tới `TARGET_LANGUAGES`.

2. `backend/app/api/projects.py`: thêm ngay dưới `list_transcript_languages` (dòng 224)
   ```python
   @router.get("/studio/target-languages")
   def list_target_languages():
       from app.const.languages import target_catalog
       return {"languages": target_catalog()}
   ```

3. `backend/tests/test_transcript_languages.py`: thêm 1 test cho `target_catalog()` và 1 test gọi API.

### Frontend

4. `frontend/src/api/studio.ts`: thêm `getTargetLanguages()` gọi `/api/studio/target-languages`,
   dùng lại type `TranscriptLanguageOption` / `{ languages: [...] }`.

5. `frontend/src/features/studio/transcriptLanguages.ts`: thêm `loadTargetLanguages()` (cache promise như
   `loadTranscriptLanguages`, lỗi thì fallback) và hook `useTargetLanguages()` để từng component tự gọi,
   không phải truyền props qua nhiều tầng.
   Hiển thị dùng lại hàm có sẵn, không viết mới:
   - ô dịch: `transcriptLanguageOptionText` → "Tiếng Việt (vi)", "Tiếng Trung(中文)", giống hiện tại;
   - ô lồng tiếng: `transcriptLanguageLabel` → "Tiếng Việt", giống hiện tại.

6. Thay `options={[vi, en, zh]}` bằng danh sách từ hook:

   | File | Dòng | Loại ô |
   |---|---|---|
   | `features/studio/StudioSettingsModal.tsx` | 639 | dịch |
   | `features/studio/StudioInspector.tsx` | 462 | dịch |
   | `features/studio/mobile/MobileTranslateSettings.tsx` | 104 | dịch |
   | `components/projects/AddSourceModal.tsx` | 1651 | dịch (giữ thêm option "— chỉ bóc lời —") |
   | `features/studio/StudioDubConfig.tsx` | 433 | lồng tiếng |
   | `features/studio/StudioDubCastModal.tsx` | 667 | lồng tiếng |
   | `features/studio/mobile/MobileDubControls.tsx` | 410 | lồng tiếng |

## 4. Kiểm tra

- `pytest backend/tests/test_transcript_languages.py` pass.
- `curl :8000/api/studio/target-languages` → 3 ngôn ngữ.
- FE: `npm run typecheck` + `vitest` các file test của 7 component trên.
  **Rủi ro:** test hiện mock `transcriptLanguages` bằng `importOriginal` nên `loadTargetLanguages` thật vẫn chạy và gọi API.
  Nếu fallback chỉ có `vi`, các test chọn `en`/`zh` sẽ fail → cần mock thêm `getTargetLanguages` trong các test đó.
- Mở Studio: 7 ô vẫn hiện đủ Việt / Anh / Trung; dịch sang `zh` và lồng tiếng vẫn chạy như cũ.
- Thử thêm 1 dòng vào `TARGET_LANGUAGES`, restart backend → cả 7 ô hiện thêm, không sửa FE.

## 5. Sau này thêm ngôn ngữ dịch mới (ví dụ `ja`)

Danh sách xong vẫn phải bổ sung các chỗ gắn với từng ngôn ngữ, nếu không thì dịch/lồng tiếng lỗi khi chạy:

- `translator.py`: `_PROMPT_LANG_NAMES` (prompt dịch, line_roles, knowledge đều đọc bảng này), quyết định có thêm vào
  `SCRIPT_RULES` / `_LATIN_LANGS` không;
- `domain/options.py` `SUPPORTED_LANGUAGES` (brand / render);
- bảng TTS: vibi, vbee, google_cloud, edge (+ biến `edge_voice_ja` trong settings);
- câu đọc thử `api/projects.py:176`;
- i18n `languages.ja` (đã có).

## 6. Đã chốt (2026-10-28)

1. `AddSourceModal` dùng chung hook, nối thêm option "chỉ bóc lời"; hệ quả: `ja` mất, `zh` xuất hiện (backend chưa dịch/lồng tiếng được `ja`).
2. 3 ô lồng tiếng dùng chung `TARGET_LANGUAGES` — dịch sang tiếng nào thì lồng tiếng tiếng đó.

## 7. Tiến độ

- [x] Backend (bước 1–3): `TARGET_LANGUAGES` + `target_catalog()`, API `/api/studio/target-languages`, test pass.
- [x] Frontend (bước 4–6): `getTargetLanguages` + `loadTargetLanguages` / `useTargetLanguages` (đặt trong
  `transcriptLanguages.ts`), 7 ô dùng hook. 4 test Studio mock nguyên module `transcriptLanguages` → thêm
  `useTargetLanguages: () => []` vào mock. vitest studio/projects/pages pass, `npm run build` pass.
- [x] Commit: `2d209016` (BE), `bfc8d294` (FE).
- [x] Thêm 34 ngôn ngữ (ja ko es fr de ru th id pt ar hi bn ms nl it pl lo tr sv uk tl hu ro el cs km my hr bg no fi
  da ta ne) vào cả nguồn + dịch: `languages.py`, `whisper_presets.py`, câu đọc thử `api/projects.py`, i18n vi/en.
  Không đụng code dịch LLM (`_PROMPT_LANG_NAMES`, `SCRIPT_RULES`, `_LATIN_LANGS`) theo yêu cầu.
  Test cũ dùng `fr` làm "mã không hỗ trợ" → đổi thành `xx`.
  Chưa làm: mã Paddle OCR cho ngôn ngữ mới (`_APP_LANG_TO_PADDLE`), giọng Edge/Vbee.
