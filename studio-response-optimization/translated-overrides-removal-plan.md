# Xóa `translatedOverrides`

Tasks: `translated-overrides-removal-tasks.md`. Đợt trước: `translation-voice-state-plan.md`.

## Mục tiêu

Text của một câu dịch chỉ còn **một nơi**: `studio/translate.json`. Bỏ `translatedOverrides` ở BE (file, schema, response) và FE (state, setter, tham số), để các việc sau (thêm/xóa/tách gửi phần thay đổi, sửa lỗi tốc độ) không phải gộp override nữa.

## Hiện trạng (đã kiểm trong code)

`translatedOverrides` = `{id câu: text}` lưu trong `studio/subtitle.json`, kiểu lưu text cũ trước khi có `translate.json`.

**Trên branch này không còn ai ghi override lên server.** Từ commit `7713f0a8`, FE không gửi override khi lưu style phụ đề; các luồng BE (`write_translate_segments`, translate xong, import xong) đều xóa override.

**Nhưng code `develop` (đang chạy trên dev/prod) vẫn lưu override** mỗi lần lưu style phụ đề. Vì vậy mọi project đã sửa text trên dev/prod đều có override trong `subtitle.json` (dữ liệu cũ):
- phần lớn override **giống** `translate.json` (FE ghi song song cả hai);
- số ít **khác**, khi lần lưu bản dịch bị lỗi hoặc mất mà override vẫn lưu kèm style.

**Ở FE, override là bản sao trùng của `text`.** Mọi chỗ ghi override đều ghi song song vào câu:

```ts
onUpdateText={(id, text) => {
  setTranslatedOverrides((prev) => ({ ...prev, [id]: text }))  // trùng
  updateTranslatedSegment(id, text)                            // nguồn thật, được lưu
}}
```

Nhưng vẫn phải "gộp override" ở nhiều chỗ đọc:

| Nơi | Đang làm |
|---|---|
| BE `needs_revoice_ids` | `overrides.get(id, line.text)` |
| BE `_lines_with_dub` (GET) | gộp override vào `text`; GET còn trả field `translatedOverrides` |
| BE `_apply_segment_updates` | gộp override vào câu không gửi (vì bước ghi xóa override) |
| BE `write_translate_segments`, translate xong, import xong | xóa override |
| BE `write_subtitle_style` | thêm `translatedOverrides: {}` nếu chưa có |
| BE schema `StudioDocumentBody.translated_overrides` | nhận field (FE không còn gửi) |
| FE `syncStudioDocumentData` | gộp override vào câu lúc tải; nạp state override |
| FE `translatedSegments` (Studio.tsx), `translatedTextAt`, `dialogueRows`, `studioAssBuilder` | `overrides[id] ?? text` |
| FE sửa câu (2 chỗ), rút gọn AI, xóa câu (4 chỗ), dịch lại, dịch lại câu trống | ghi/xóa override song song |

Số chỗ: BE 4 file (~21 chỗ), FE 6 file (~64 chỗ, `Studio.tsx` 37), test 33 file.

**Override có ảnh hưởng tới phụ đề khi render.** BE không đọc override, nhưng file `.ass` để render do FE dựng (`buildAssFromStudioState`, `Studio.tsx`) có gộp override, rồi mới upload. Override cũng ảnh hưởng hiển thị ở FE và `needsRevoiceIds`.

**Nếu bỏ override mà không gộp dữ liệu cũ:** project có override khác `translate.json` sẽ mất chỉnh sửa: dòng thoại, phụ đề và file render quay về text cũ. Lần lưu đầu tiên sau đó ghi đè `translate.json`, nên mất vĩnh viễn.

## Luồng mới

1. **BE:** mọi chỗ đọc text dùng thẳng `translate.json`. Không đọc, không trả, không nhận, không xóa override ở đâu cả. Key `translatedOverrides` còn sót trong `subtitle.json` của project cũ bị bỏ qua.
2. **FE:** không còn state `translatedOverrides`. Sửa câu chỉ gọi `updateTranslatedSegment`. Mọi chỗ đọc dùng `segment.text`.

Ví dụ sửa câu a "abc" → "abd" sau thay đổi: FE `updateTranslatedSegment('a', 'abd')` → PATCH `segmentUpdates` → `translate.json` có "abd" → `needs_revoice_ids` so "abd" với `dub.text`. Không có bước gộp nào.

## Quyết định đã chốt

1. **Không gộp dữ liệu override cũ** (không có bước migrate).
   - Lý do: project không hoạt động bị xóa cứng sau `PROJECT_RETENTION_HOURS` giờ (mặc định 24, `backend/app/core/config.py`), ít người sửa tay, và override thường giống `translate.json`.
   - Rủi ro chấp nhận: project được sửa tay trong ~24h trước khi deploy *và* bị lệch hai nơi sẽ mất các chỉnh sửa đó.
   - Kiểm tra trước khi deploy: `PROJECT_RETENTION_HOURS` trên dev/prod khác 0 (0 = giữ project mãi, khi đó rủi ro không còn giới hạn 24h).
2. **Bỏ hẳn field `translatedOverrides`** trong schema PATCH (`StudioDocumentBody`). Tab đang chạy SPA cũ gửi field này sẽ nhận 422 tới khi F5 (response PATCH cũng đã đổi ở `fa3e824a`).

## Ngoài phạm vi

- Thêm/xóa/tách câu gửi phần thay đổi (task kế tiếp).
- Lỗi chỉnh tốc độ rồi tạo lại giọng.
- Transcript không có override, không đổi.

## Kiểm chứng

- Project còn key `translatedOverrides` trong `subtitle.json`: GET không trả field này, câu hiện text của `translate.json`, không lỗi.
- Sửa câu, rút gọn AI, xóa câu, dịch lại, dịch lại câu trống: chạy như cũ.
- Phụ đề trên video và file ASS khi render dùng text mới nhất.
- `needsRevoiceIds` đúng (sửa câu có giọng → báo; sửa về như cũ → hết).
- `grep translatedOverrides` trong code (không tính test) trả về rỗng.
