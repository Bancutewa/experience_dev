# Gộp câu dịch và giọng đọc trong response Studio

Trạng thái: đã chốt hướng, đã đối chiếu code (2026-11-05), chưa triển khai.

## Mục tiêu

- GET trả một mảng `translateSegments`, mỗi câu kèm `dub` (không có text). Bỏ mảng `dubSegments`.
- BE tính câu cần tạo lại giọng (`needsRevoiceIds`), FE bỏ so sánh text.
- PATCH chỉ gửi câu đã sửa. Không GET lại sau PATCH, sau TTS, khi đổi tab.
- Không thêm endpoint.

## Hiện trạng

- Tab "Dịch & Lồng tiếng" là tab `translate`; không có tab lồng tiếng riêng.
- Người dùng sửa text → chỉ đổi `translate.json` (PATCH `translateSegments` toàn mảng). Không UI nào sửa text dub.
- `dub.text` trong `tts_manifest.json` = text tại thời điểm tạo audio (dub nháp: text ban đầu của câu dịch). Chỉ dùng để:
  - so với text dịch → cần tạo lại giọng (`dialogueRows.ts`);
  - code tự bỏ `speedRatio` cũ khi text đổi lúc tạo lại (`Studio.tsx` `revoiceSegments`; hành vi hiện có, giữ nguyên);
  - gửi kèm câu không chọn trong request TTS để worker dùng lại audio cũ.
- FE gửi lại `dub.text` cũ khi PATCH `dubSegments` (đổi tốc độ, timeline) chỉ vì schema BE bắt buộc `text`.
- `save_draft` thay toàn bộ `document_json`, `revision += 1`. Schema `StudioDraftPatch` bắt buộc `document`, `extra: "forbid"`.
- GET lại toàn bộ khi: đổi tab, operation xong, 409.
- Output operation TTS đã có đủ metadata audio của mọi dub.

## Luồng mới

### 1. GET (vào trang / F5)

BE vẫn lưu riêng `translate.json` và `tts_manifest.json`. Khi trả response, ghép dub vào câu theo `sourceSegmentId` (fallback `dub_<translateId>`).

```json
{
  "translateSegments": [
    {
      "id": "seg-2", "start": 1, "end": 3, "text": "abc",
      "dub": { "id": "dub_seg-2", "status": "ready", "file": "segments/segment_0002.wav",
               "start": 1, "end": 3, "rawDuration": 1.8, "speedRatio": 1 }
    }
  ],
  "needsRevoiceIds": []
}
```

- `text` = `translatedOverrides[id] ?? translate.text`.
- `dub` giữ metadata hiện có, bỏ `text` và `sourceSegmentId`. Chưa có dub → `null`.
- Một câu một dub (tách dub đang tắt: `TIMELINE_SPLIT_ENABLED = false`). Dữ liệu cũ nhiều dub → lấy dub đầu; dub không khớp câu nào → bỏ (như FE hiện tại).
- `needsRevoiceIds` = câu có audio (`status: ready`, có `file`) và `trim(text) !== trim(dub.text)`.

FE dựng state dub (timeline, preview, mix) từ `translateSegments[].dub`.

### 2. Sửa câu (PATCH)

```json
{ "base_revision": 11, "segmentUpdates": [ {"id": "seg-2", "text": "Câu mới", "start": 1, "end": 3} ] }
```

- Mỗi phần tử: đủ trường sửa được của câu theo `StudioTranslateSegment`. Không gửi metadata audio.
- Phần tử thiếu ≠ xóa. Thêm/xóa/tách câu giữ như cũ.
- Schema: thêm `segmentUpdates`, `document` optional. Chỉ có `segmentUpdates` thì không gán lại `document_json`.
- BE: kiểm revision → cập nhật câu theo ID trong `translate.json` → tính `needsRevoiceIds`.

```json
{ "status": "ok", "revision": 12, "needsRevoiceIds": ["seg-2"] }
```

FE thay `needsRevoiceIds`, cập nhật revision, không GET. Lỗi → báo lỗi, không coi là đã lưu.

### 3. BE tự giữ `dub.text`

- Chỉ bước hoàn tất TTS ghi `dub.text`.
- PATCH `dubSegments`: `text` optional; dub đã có → giữ text cũ; dub mới (thêm câu) → dùng text gửi lên.
- Request TTS: câu trong `target_segment_ids` dùng text dịch hiện tại; câu không chọn BE lấy text từ manifest.
- Việc tự bỏ `speedRatio` cũ khi text đổi giữ nguyên; FE dựa vào `needsRevoiceIds` thay cho so `dub.text`.

### 4. Tạo lại giọng

- Giữ flow operation `tts` (202 + poll).
- Operation `done` trả thêm `needsRevoiceIds`. FE cập nhật dub từ output, không GET studio.
- Thất bại: giữ cảnh báo câu chưa tạo được (logic status hiện có).

### 5. Rút ngắn câu

Giữ `commitShortenedLines`: tạo operation TTS trước, được chấp nhận mới lưu text. Bước lưu đổi thành một PATCH `segmentUpdates` gồm các câu rút ngắn. Ánh xạ ID dub → câu dịch đã có (`shortenEdits`). Không đổi billing.

### 6. Đổi tab

Đã tải thì không GET lại. Phân biệt chưa tải với mảng rỗng. Đổi project → reset state.

## Ngoài phạm vi

- FE giữ nguyên: status từ TTS gần nhất, `languageChanged`, `voiceChanged` (nhiều giọng), `fitsSlot`, tốc độ đọc. Cảnh báo = `ready && (id ∈ needsRevoiceIds || languageChanged || voiceChanged)`.
- Không đụng chế độ nhiều giọng, trộn tiếng, xuất video, thêm/xóa/tách câu, billing.
- Không xóa `translatedOverrides` và không đổi thêm/xóa/tách câu trong task này (xem "Làm sau").
- Không thêm trạng thái/cảnh báo mới.

## Đầu việc

BE
- [ ] GET ghép một mảng + `needsRevoiceIds`.
- [ ] Một hàm `needsRevoiceIds` dùng chung GET / PATCH / TTS done.
- [ ] PATCH `segmentUpdates`.
- [ ] PATCH `dubSegments` giữ text cũ.
- [ ] Request TTS lấy text câu không chọn từ manifest.

FE
- [ ] Đọc mảng gộp, dựng state dub, dùng `needsRevoiceIds` thay so sánh text.
- [ ] PATCH chỉ câu đã sửa (cả rút ngắn hàng loạt).
- [ ] TTS xong cập nhật từ output, không GET.
- [ ] Không GET khi đổi tab.

## Kiểm chứng

- GET hiển thị đúng phụ đề, audio, timeline không có `dubSegments`.
- Sửa một câu: request chỉ chứa câu đó, không GET sau đó, revision tăng.
- `abc → abd → abc`: thêm rồi gỡ cảnh báo; F5 giữ kết quả.
- Tạo lại một câu: câu khác giữ audio cũ; không GET studio.
- Rút ngắn nhiều câu: một PATCH; operation bị từ chối thì không lưu text.
- Nhiều giọng: đổi giọng/ngôn ngữ vẫn báo như cũ.
- Đổi tab không GET; đổi project không lẫn state.

## Làm sau (sau khi xong các task hiện tại)

- Thêm/xóa/tách câu không gửi cả mảng: hiện vẫn PATCH `document` với toàn bộ `translateSegments` (và `dubSegments`). Đổi sang chỉ gửi câu thêm/xóa/tách.
- Xóa `translatedOverrides` (`subtitle.json`): bỏ nguồn text thứ ba, text câu chỉ còn ở `translate.json`.
- Tốc độ tự chỉnh: người dùng báo chỉnh tốc độ rồi tạo lại giọng chưa được; "Tạo giọng đọc" cả bài (`generateDub`) bỏ `speedRatio` của mọi câu, kể cả câu không đổi text.
- Hydrate sau TTS (`Studio.tsx`) chạy cả lúc mở trang, so dub từ GET với output lần TTS gần nhất; nên chỉ chạy khi TTS vừa xong trong phiên.
