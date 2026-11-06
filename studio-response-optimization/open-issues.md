# Việc còn mở

Mỗi mục: hiện tượng → nguyên nhân (đã đọc code) → ảnh hưởng → hướng sửa. Số đo lấy từ project 18 (153 câu, 2026-11-06). Thứ tự đề xuất ở `README.md`.

| # | Việc | Loại | Mức |
|---|---|---|---|
| 1 | Thêm/xóa/tách câu PATCH cả mảng | Dung lượng request | Trung bình — đã chốt thiết kế |
| 2 | Chỉnh tốc độ rồi tạo lại giọng không giữ tốc độ | Lỗi chức năng | Chưa điều tra |
| 3 | Output TTS chở cả manifest (có `text`) | Dung lượng response | Trung bình |
| 4 | Request TTS gửi cả danh sách dub | Dung lượng request | Trung bình — làm chung #1 |
| 5 | `translation-context` gọi 2 lần | Không phải lỗi (chỉ bản dev) | Không sửa |
| 6 | Lỗi "chưa chọn chế độ dịch" bị ẩn | Lỗi UX | Nhỏ, nên sửa sớm |
| 7 | Chưa test tay | Kiểm chứng | — |

---

## 1. Thêm/xóa/tách câu PATCH cả mảng

**Hiện tượng**: thêm 1 câu → 2 PATCH: `translateSegments` 154 câu (24.6 KB) + `dubSegments` 154 dub (45.0 KB). Xóa tương tự.

**Nguyên nhân**: `changedTranslateLines` (`studioSegmentStore.ts`) trả `null` khi danh sách đổi số câu/thứ tự → FE gửi cả mảng. Dub luôn gửi cả mảng.

**Hướng sửa (đã chốt)**: thay `segmentUpdates` bằng `translateChanges` / `dubChanges`, mỗi cái `{insert, update, delete}`, phủ mọi thay đổi dub. BE gộp thay đổi, sắp theo `start`, rồi gọi hàm ghi hiện có. Cần plan + task riêng trước khi code.

---

## 2. Chỉnh tốc độ rồi tạo lại giọng không giữ tốc độ

**Hiện tượng** (người dùng báo): nhập tốc độ ở ô input của câu → hiện nút tạo lại giọng → bấm xong nút không mất, tốc độ không như đã chỉnh.

**Đã biết**:
- `revoiceSegments` (`Studio.tsx`) bỏ `speedRatio` khi câu nằm trong `needsRevoiceIds` (text đổi) — có chủ đích: tốc độ cũ là của audio cũ.
- "Tạo giọng đọc" cả bài (`generateDub`, `Studio.tsx:1634`) dựng lại dub bằng `createDubSegments` → bỏ `speedRatio` của mọi câu, kể cả câu không đổi text.
- Ở chế độ một giọng, nút "Tạo lại giọng N câu" trên banner cũng gọi `generateDub` (xem #4), nên cũng mất tốc độ.

**Chưa điều tra**: luồng `changeDialogueDubSpeed` → PATCH `dubSegments` → nút tạo lại giọng 1 câu (`generateTargetDubs`) → worker có tôn trọng `speedRatio` gửi lên không. Cần tái hiện trước, rồi mới plan.

---

## 3. Output TTS chở cả manifest (có `text`)

**Hiện tượng**: poll cuối của TTS nặng 96.3 KB. F5 tải danh sách operations cũng mang khối này.

**Nguyên nhân** (`backend/app/api/project_presenters.py:219`, `studio_operation_json`): với TTS đã xong, `output` bị thay bằng **toàn bộ** `tts_manifest` — 153 dòng, mỗi dòng có `text`, `window`, `slot_*`, `lead_in`… (≈56 KB). Hàm này dùng chung cho:
- poll `GET /studio/operations/{id}` — ở đây BE thêm `dubSegments` (đợt 2) → cùng dữ liệu dub đi 2 lần;
- `GET /studio/operations` (danh sách, mỗi F5 và `refreshOperations`).

Hệ quả phụ: `dub.text` vẫn tới FE qua đường này, trái với ý "text dub ở lại server" của đợt 2.

**FE còn đọc `output.segments` ở 3 chỗ** (vì vậy chưa bỏ được ngay):

| Chỗ | Dùng gì | Có trong `dubSegments`? |
|---|---|---|
| `dubSetChangedSinceGen` (`Studio.tsx:593`) | `id` | Có |
| `dubPreviewSegments` (`Studio.tsx:785`) | `id`, `file`, `raw_duration`, `duration` | Có (`rawDuration`) |
| Gợi ý rút gọn tự động (`Studio.tsx:1958` → `rushedManifestLines`, `autoShorten.ts:81`) | `text`, `raw_duration`, `window` / `slot_duration` + `lead_in` | Thiếu `text`, `window` |

**Hướng sửa**: 2 chỗ đầu đổi sang `dubSegments`. Chỗ thứ 3 lấy `text` từ câu dịch (ngay sau TTS, text câu = text vừa đọc) và thêm `window` vào metadata dub. Sau đó `studio_operation_json` bỏ `segments`. Tiết kiệm ≈56 KB mỗi lần TTS xong và mỗi F5.

---

## 4. Request TTS gửi cả danh sách dub

**Hiện tượng**:

| Thao tác | Body POST | Ghi chú |
|---|---|---|
| Banner "Tạo lại giọng 1 câu" (một giọng) | 26.8 KB, 153 dub **có** `text`, `target_segment_ids: []` | Chạy lại cả bài |
| Rút gọn AI 1 câu | 44.9 KB, cả danh sách dub, 1 target | |
| Render | 45.1 KB, 153 dub không `text` | |

Mỗi lần còn có thêm 1 request báo giá mang cùng danh sách. BE lưu lại vào `input_json` của operation (TTS 54.8 KB, render 36.2 KB trong DB).

**Nguyên nhân**:
- Banner một giọng gọi `generateDub` (`Studio.tsx:1634`, chọn ở `:1803` `revoiceTargeted = cast multi && …`): dựng lại toàn bộ dub từ text hiện tại, có chủ đích — worker dùng lại clip đã cache, chỉ đọc và tính tiền câu đổi text, và câu mới thêm cũng được đọc.
- `generateTargetDubs` (`Studio.tsx:1733`): gửi cả danh sách + `target_segment_ids` vì `run_tts` (`studio_operations.py:2493`) dựng `voiceover` từ **mọi** dub.

**Hướng sửa**: FE chỉ gửi dub mục tiêu (+ `target_segment_ids`); BE tự đọc các dub còn lại từ `tts_manifest.json` (FE đã `flushDubSegments()` trước khi gửi, nên manifest là bản mới nhất). Lưu ý nhiều giọng: giọng của câu không chọn hiện do FE gắn (`withLineVoices` → `usedVoice`), BE phải tự làm được việc này. Cùng tinh thần với #1 ("chỉ gửi phần đổi") → nên plan chung.

---

## 5. `translation-context` gọi 2 lần — không cần sửa

**Hiện tượng**: mỗi lần vào tab Dịch có 2 `GET /studio/translation-context` (1.7 KB) cùng giây.

**Nguyên nhân**: `TranslationContextButton` (`features/studio/TranslationContextButton.tsx`) gọi API trong `useEffect` khi mount. `frontend/src/main.tsx` bọc app trong `<StrictMode>` → ở bản dev React mount–unmount–mount để dò lỗi effect, nên effect chạy 2 lần. Giao diện mobile là nhánh `return` riêng, không render cùng desktop.

**Kết luận**: bản build production gọi 1 lần mỗi khi vào tab (nút mount lại khi đổi tab). 1.7 KB, chấp nhận được.

---

## 6. Lỗi "chưa chọn chế độ dịch" bị ẩn

**Hiện tượng**: project tạo với "Tự động tạo transcript và dịch". Xóa trắng 1 câu → banner "Dịch lỗi — Dịch lại 1 câu" → bấm, báo giá hiện bình thường → xác nhận → POST trả `translate_mode_required` ("Hãy chọn chế độ dịch…"). Người dùng không thấy gì ở chỗ vừa bấm.

**Nguyên nhân**:
1. Automation bỏ qua kiểm tra chế độ dịch (`_validate_create`, `studio_operations.py:1364`: `authorization_source != "automation_plan"`) → project tự động **không lưu `translateMode`**. Mọi lần dịch tay về sau đều bị chặn tới khi chọn chế độ.
2. Báo giá không kiểm chế độ → nút xác nhận vẫn bật.
3. Lỗi có được lưu (`createStudioOperation` → `operationErrors.translate`) và hiển thị ở khung đỏ cuối phần cấu hình dịch (`StudioInspector.tsx:588`) — nhưng phần này ở đầu panel, có thanh cuộn riêng, xa banner. `useTranslateRetry` (`useTranslateRetry.ts:77`) nuốt lỗi bằng `.catch(() => undefined)`.
4. Cùng lúc, nút chính đổi thành "Thử lại" (`translateFailed` bật vì `operationErrors.translate`) — bấm nó sẽ dịch lại **toàn bộ**, không phải 1 câu. Dễ gây hiểu nhầm và tốn credit.

**Hướng sửa (cần chốt)**:
- (a) Gốc: automation lưu chế độ dịch nó đã dùng vào document → project tự động không còn thiếu chế độ. Cần kiểm automation dịch bằng chế độ nào.
- (b) Banner dịch lại câu trống: khi chưa có chế độ thì báo "chọn chế độ dịch" thay vì cho bấm.
- Đề xuất làm (a); (b) chỉ cần nếu còn đường khác tạo ra project thiếu chế độ.

---

## 7. Chưa test tay

- "Dịch lại" toàn bộ sau khi bỏ override.
- Nhiều giọng: đổi giọng nhân vật → vẫn báo cần tạo lại; luồng lồng tiếng đa giọng không bị ảnh hưởng.
- Rút gọn nhiều câu: 1 PATCH; không đủ credit → không lưu text.
- `./scripts/test-all.sh`.
- Số GET khi F5 ở lần test 2026-11-06 không đo được (tool Chrome mất dấu sau reload); lần đo trước là 1 GET.
