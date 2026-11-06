# Lịch sử — đã làm gì, vì sao

Gộp từ các file plan/tasks cũ. Thứ tự thời gian. Commit thuộc repo `tool-reup-video`, nhánh `refactor/studio-partial-payload`.

---

## Đợt 1 — Response gọn hơn (2026-11-04)

**Vấn đề ban đầu**

| Vấn đề | Kết quả |
|---|---|
| GET trả cả 3 mảng dù chỉ mở 1 tab | `?tab=transcript` → `transcriptSegments`; `?tab=translate` → `translateSegments` (+ dub). Tab đã chọn mà rỗng vẫn trả `[]`; mảng không chọn thì không có key. |
| Sửa 1 câu dịch tạo 2 PATCH (bản dịch + `translatedOverrides` trong subtitle) | Chỉ còn PATCH bản dịch; subtitle chỉ autosave style. |
| Revision được kiểm *sau* khi đã ghi file | `save_draft` kiểm `base_revision` trước mọi lệnh ghi/xóa; sai → 409, không file nào đổi. |
| PATCH trả lại cả document | Chỉ trả `{status, revision}`; FE không GET sau PATCH thành công. |

**Quyết định**

- `revision` là số phiên bản để phát hiện ghi đè, không phải lịch sử. DB và file JSON không chung transaction.
- PUT đổi chế độ vùng phụ đề vẫn trả document (FE cần vùng blur do BE tính lại).
- Lúc đó chốt *chưa* làm PATCH theo từng câu → đợt 2 làm.

**Commit**: `c8eba3f6`, `d0353c42`, `9aec2839` (thử `fields`, sau đổi sang `tab`), `8a730f91` (GET theo tab), `7713f0a8` (revision trước ghi + bỏ PATCH text trùng), `fa3e824a` (PATCH trả gọn).

---

## Đợt 2 — Gộp câu dịch và giọng đọc (2026-11-05)

**Mục tiêu**: GET 1 lần mỗi lần tải trang; câu dịch kèm `dub` (không text); BE tính `needsRevoiceIds`; PATCH chỉ câu đã sửa; không GET sau PATCH, sau TTS, khi đổi tab.

**Vì sao `dub.text` ở lại server**: `dub.text` = text tại lúc đọc giọng. Nó chỉ dùng để (1) biết câu nào cần tạo lại giọng, (2) worker dùng lại audio cũ cho câu không đổi. FE không cần đọc nó → BE so sánh và trả `needsRevoiceIds`.

**Đã làm**

| Task | Nội dung | Commit |
|---|---|---|
| BE-1 | `needs_revoice_ids(db, project_id)` dùng chung GET / PATCH / TTS done | `9f25036e` |
| BE-2 | GET: mỗi câu có `dub` (bỏ `text`, `sourceSegmentId`) hoặc `null`; bỏ `dubSegments`; thêm `needsRevoiceIds` | `daaebc40` |
| BE-3 | PATCH `segmentUpdates` (thay câu theo id, không đụng `document_json`, revision +1); id lạ → 400; gửi cả `document` lẫn `segmentUpdates` → 422 | `0a465ae1` |
| BE-4 | PATCH dub: `text` optional, dub đã có luôn giữ `text` cũ | `b0ed6ab5` |
| BE-5 | Request TTS: dub không có `text` → lấy từ manifest | `e02b4b1a` |
| BE-6 | Poll TTS done trả `output.needsRevoiceIds` | `330a5de0` |
| FE-1 | Đọc response gộp, tách lại thành state câu + state dub | `5744d074` |
| FE-2 | Cảnh báo tạo lại giọng dùng `needsRevoiceIds` (bỏ so text ở FE) | `9f75974f` |
| FE-3 | Autosave chỉ gửi `segmentUpdates` các câu đổi; rút gọn AI: tạo operation trước, rồi 1 PATCH | `20e04cbf` |
| FE-4 + dọn | TTS xong: lấy dub từ `output.dubSegments`, không GET/PATCH; xóa ~130 dòng hydrate manifest và `dubSourceId` | `86b4aaf5`, `0e8bd457` |
| FE-5 | Tab đã tải thì không GET lại; xóa cờ "đã tải" khi operation (trừ TTS) xong, import, đổi project | `0e8bd457` |
| Sửa render | Render gửi dub không `text` → `KeyError 'text'`; cho render đi qua `_dub_segments` như TTS | `c2415e62` |

**Quyết định**

- Giữ `splitTranslateLines` ở FE: PATCH dub, request TTS và báo giá vẫn cần danh sách dub riêng.
- Thêm/xóa/tách câu vẫn PATCH cả mảng (để đợt sau).
- Một câu một dub (tách dub đang tắt `TIMELINE_SPLIT_ENABLED = false`); dữ liệu cũ nhiều dub → lấy dub đầu.

**Số đo (cùng một project)**: PATCH sửa câu 10.7 KB → 264 B; GET dịch + dub 29.6 → 24.0 KB (−19%); đổi tab 0 request; TTS xong 0 GET / 0 PATCH.

---

## Đợt 3 — Bỏ `translatedOverrides` (2026-11-06)

**Vì sao bỏ**: text câu có 3 nơi (`translate.json`, override trong `subtitle.json`, state FE). FE luôn ghi song song override và câu, nên override chỉ là bản sao — nhưng mọi chỗ đọc phải "gộp override" (BE 4 file, FE 6 file, 16 file test). Bỏ đi để các việc sau không phải gộp nữa.

**Đã chốt**

- Không migrate override cũ: project không hoạt động bị xóa sau `PROJECT_RETENTION_HOURS` (mặc định 24h), ít người sửa tay, override thường bằng `translate.json`. Rủi ro chấp nhận: project sửa tay trong ~24h trước deploy *và* bị lệch 2 nơi sẽ mất bản sửa đó. **Trước deploy**: kiểm `PROJECT_RETENTION_HOURS` trên dev/prod khác 0.
- Bỏ hẳn field trong schema PATCH: SPA cũ còn mở gửi field này nhận 422 tới khi F5.

**Đã làm**

| Task | Nội dung | Trạng thái |
|---|---|---|
| OV-BE | Mọi chỗ đọc text dùng `translate.json`; xóa `read/write_translated_overrides`; GET không trả field; schema bỏ field; key cũ trong `subtitle.json` bị bỏ qua | `210a01bd` |
| OV-FE | Bỏ state/setter/tham số override (Context, `Studio.tsx`, `dialogueRows`, `translatedTextAt`, `studioAssBuilder`); dịch lại câu trống gọi `flushTranslatedText()` để lưu sửa chưa lưu | Chưa commit |

**Kiểm chứng**: BE 272 test studio pass; FE 85 file / 872 test pass, `npm run build` pass.

**Test tay bằng Chrome** (project 18, video 6 phút, 153 câu, 2026-11-06):

- GET không có `translatedOverrides` kể cả khi `subtitle.json` còn key cũ; `subtitle.json` mới chỉ có `style`.
- Sửa câu: PATCH 364 B chỉ câu đó, phụ đề hiện text mới; sửa về như cũ → `needsRevoiceIds: []`.
- Tạo lại giọng 1 câu: chỉ POST + poll, không GET/PATCH.
- Rút gọn AI câu #4: PATCH 0.24 KB, phụ đề hiện text mới, tốc độ 1.372 → 1.000.
- Thêm/xóa câu: chạy đúng, vẫn PATCH cả mảng (~25 KB câu + ~45 KB dub).
- Dịch lại câu trống: lưu câu trống trước rồi mới dịch. Phát hiện `open-issues.md` #6.
- Render xong; file ASS có text mới nhất.
- Chưa test: "Dịch lại" toàn bộ.

---

## Kiểm tra tay đợt 2 (người dùng tự test)

| Kiểm tra | Kết quả |
|---|---|
| F5, sửa câu, sửa về, tạo lại 1 câu, kéo timeline, đổi tab, đổi project | Đạt |
| Render | Lỗi `KeyError 'text'` → đã sửa ở `c2415e62`, test lại đạt |
| Chỉnh tốc độ 1 câu rồi tạo lại | **Chưa được** → `open-issues.md` #2 |
| Rút gọn nhiều câu, nhiều giọng | Chưa test |
