# Kế hoạch Triển khai: Gom cụm Phụ đề cho Dubbing (Sub-Merging & Auto-Fit Alignment)

## 1. Mục tiêu & Nguyên lý cốt lõi

### Mục tiêu:
- Loại bỏ hoàn toàn hiện tượng chồng đè âm thanh (audio overlap) giữa các câu dub liền kề.
- Giữ nguyên tone giọng đọc, ngữ điệu mượt mà, tự nhiên xuyên suốt video bằng cách đọc liền mạch thay vì ngắt từng câu ngắn vụn.
- Khớp khung hình chính xác với video gốc bằng cách giới hạn số câu gộp tối đa (max_sentences).

### Nguyên lý hoạt động:
- Duyệt danh sách câu phụ đề dịch theo thứ tự thời gian.
- Nếu khoảng cách giữa 2 câu liền kề `gap = next_start - current_end <= 0.1s (100ms)` (con số này nên để trong env và config, vì có thể thay đổi tuỳ vào ngôn ngữ) VÀ số câu trong cụm hiện tại `< max_sentences (mặc định 3)` (con số này nên để trong env và config, vì có thể thay đổi tuỳ vào ngôn ngữ):
  - Gộp câu tiếp theo vào cùng một đoạn Dub duy nhất.
  - Nối văn bản: `text = sub1.text + " " + sub2.text + ...`
  - Mở rộng thời gian: `start = sub_đầu.start`, `end = sub_cuối.end`.
  - Lưu danh sách định danh: `sub_ids = [sub1.id, sub2.id, sub3.id]`.
- Nếu `gap > 0.1s` hoặc đã đủ `max_sentences`:
  - Chốt cụm Dub hiện tại và bắt đầu một cụm Dub mới.

---

## 2. Thuật toán Autofit & Speed Rate cho Cụm Gộp

### Xác định Khung Slot:
- `slot_start` = `start` của câu đầu tiên trong cụm gộp.
- `slot_end` = `start` của cụm Dub kế tiếp (nếu là cụm cuối thì lấy end `end` của câu cuối cùng).
- `slot_duration = slot_end - slot_start`.

### Tính toán Tốc độ:
- TTS tạo file âm thanh cho toàn bộ văn bản của cụm gộp, đo thời lượng thô: `raw_duration`.
- Sử dụng hàm chuẩn của codebase `_choose_target_duration(raw_duration, slot_duration, voice_autorate=True)`:
  - Nếu `raw_duration <= slot_duration`: Giữ nguyên tốc độ gốc `speed_ratio = 1.0`, thời lượng phát `duration = raw_duration`, kết thúc tại `end = slot_start + duration`.
  - Nếu `raw_duration > slot_duration`: Tăng tốc độ cả cụm theo tỷ lệ `speed_ratio = raw_duration / slot_duration`, thời lượng phát `duration = raw_duration / speed_ratio`, kết thúc tại `end = slot_start + duration`. (đang yêu cầu không bị đè lên câu sau, cứ để nó tăng speed để không bị đè lên câu sau dù nghe hơi nhanh, ok?)

---

## 3. Cấu trúc Dữ liệu & Lưu trữ (Schema)

### 3.1. File `tts_manifest.json` (Backend Storage)
```json
{
  "language": "vi",
  "provider": "elevenlabs",
  "voice": "pNInz6obpgDQGcFmaJgB",
  "segments": [
    {
      "id": "dub_1",
      "source_segment_id": 1,
      "sub_ids": [1, 2, 3],
      "source_segment_ids": [1, 2, 3],
      "text": "Chào các chị em, cuối cùng cũng tan làm rồi. Hôm nay món đồ lớn mình mong chờ bấy lâu đã về. Chính là chiếc bàn đa năng này đây.",
      "start": 0.0, // Thời điểm bắt đầu phát âm thanh cụm dub (trùng với slot_start).
      "end": 5.82, // Thời gian kết thúc phát thực tế (Vượt quá 5.6s chút do speed_ratio < 1.0)
      "slot_start": 0.0, // Mốc bắt đầu cho phép của cụm dub (bằng start của câu đầu tiên trong cụm).
      "slot_end": 6.4, // Mốc kết thúc tối đa cho phép của cụm dub (là thời điểm cụm tiếp theo bắt đầu cất tiếng nói).
      "slot_duration": 6.4, // Tổng khoảng thời gian tối đa cho phép (slot_end - slot_start = 6.4 - 0.0 = 6.4s).
      "file": "segment_0001.wav", // Tên file âm thanh của cụm dub
      "duration": 5.82, // Thời lượng phát thực tế của cụm dub (đã được time-stretch)
      "raw_duration": 5.82, // Thời lượng thô của cụm dub (trước khi time-stretch)
      "speed_ratio": 1.0, // Tỷ lệ thay đổi tốc độ (1.0 = giữ nguyên, >1.0 = nhanh hơn)
      "fits_slot": true // Có vừa với slot cho phép hay không
    }
  ]
}
```

### 3.2. Studio State API (`GET /api/projects/{id}/studio`)
Trường `dubSegments` trả về cho Frontend sẽ chứa:
- `id`: string (ví dụ "dub_1")
- `sourceSegmentId`: number (id câu sub đầu tiên)
- `subIds`: number[] (mảng danh sách id các sub được gộp, ví dụ [1, 2, 3])
- `text`: string (nội dung gộp)
- `start`, `end`: number (mốc thời gian phát)
- `slot_start`, `slot_end`, `slot_duration`: number (thông số slot)
- `speedRatio`, `rawDuration`, `duration`: number
- `file`: string ("segment_0001.wav")

---

## 4. Chi tiết các file thay đổi (Surgical Implementation)

### 4.1. Backend

1. **`app/services/studio_nodes.py`**:
   - Thêm hàm gom cụm:
     ```python
     def merge_subtitles_for_dubbing(
         sub_segments: list[dict],
         max_gap_seconds: float = (trong env),
         max_sentences: int = (trong env),
     ) -> list[dict]:
     ```
   - Trong `run_tts()`:
     - Tự động gom cụm các câu phụ đề theo quy tắc `max_gap_seconds` và `max_sentences` khi tạo danh sách TTS queue.
     - Tính toán `slot_start`, `slot_end`, `slot_duration` và `speed_ratio` cho từng cụm gộp.
     - Lưu `subIds` và `source_segment_ids` vào `manifest_segments`.
   - Trong `run_build_custom_voiceover()`:
     - Ghép audio theo danh sách các cụm gộp đã được time-stretch đúng tốc độ.

2. **`app/application/studio_document.py`**:
   - Cập nhật `_to_frontend_segment()` để ánh xạ `subIds` / `sub_ids` từ `tts_manifest.json` sang `document.dubSegments`.

3. **`app/models/schemas.py`**:
   - Bổ sung trường `sub_ids: list[int] | None = None` (alias `subIds`) vào schema segment.

### 4.2. Frontend

1. **`frontend/src/api/types.ts`**:
   - Bổ sung `subIds?: number[]` vào interface `StudioDubSegment`.

2. **`frontend/src/pages/Studio.tsx`**:
   - Cập nhật hàm hydrate để nhận danh sách các cụm Dub (kèm `subIds`, `start`, `end`, `speedRatio`, `rawDuration`, `duration`) trực tiếp từ Backend manifest.
   - Đồng bộ state `dubSegments` phản ánh chính xác 100% các cụm gộp từ Backend.

3. **`frontend/src/features/studio/StudioDubPanel.tsx` (Table Dub Segments / Inspector Sidebar)**:
   - Danh sách các card Dub hiển thị theo đúng số lượng cụm Dub mà Backend trả về (không còn hiển thị rời rạc từng câu ngắn).
   - Mỗi card Dub hiển thị rõ ràng:
     - Badge định danh các câu sub con được gộp: ví dụ `Sub #1 - #3` (hoặc `Phụ đề 1, 2, 3`).
     - Nội dung văn bản gộp liền mạch của cả cụm.
     - Ô tốc độ `speedRatio` (hiển thị chính xác tỷ lệ Backend đã tính toán).
     - Thời gian phát thực tế `start - end` và thời lượng `duration`.
     - Nút Play nghe thử riêng từng cụm Dub.

4. **`frontend/src/features/studio/StudioTimelineEditor.tsx` (Timeline Track)**:
   - **Track Voice (Dub Track):** Vẽ các khối thanh lồng tiếng (Voice Block) tương ứng với từng cụm Dub gộp (bắt đầu tại `start`, kéo dài đến `end`).
   - **Track Subtitle (Sub Track):** Vẫn giữ nguyên các khối phụ đề đơn lẻ bên trên.
   - **Tính trực quan cao:** Trên timeline, người dùng sẽ nhìn thấy rõ ràng 1 khối Voice lớn bên dưới bao trọn các khối Sub tương ứng bên trên mà không hề có bất kỳ khoảng hở hay xung đột thời gian nào.
   - Nhấp chọn (Click / Focus) vào một cụm Dub sẽ tự động highlight cụm Dub và các câu Sub tương ứng.

5. **`frontend/src/features/studio/StudioVideoPlayer.tsx` (Video Player Preview)**:
   - Trình phát âm thanh phát các file audio của cụm Dub (`segment_0001.wav`, `segment_0002.wav`...) theo đúng mốc thời gian của từng cụm gộp, đồng bộ mượt mà với playhead video và phụ đề.

---

## 5. Kế hoạch Kiểm thử & Tiêu chí Nghiệm thu

1. **Kiểm tra gom cụm (Clustering Test):**
   - Test case 1: 5 câu liên tiếp có gap = 0.05s, `max_sentences = 3` -> Sinh ra Dub 1 (gồm sub 1, 2, 3) và Dub 2 (gồm sub 4, 5).
   - Test case 2: Câu 1 và câu 2 có gap = 0.5s (> 0.1s) -> Không gộp, tách riêng Dub 1 và Dub 2.
2. **Kiểm tra Autofit & Không Overlap:**
   - Đảm bảo `dub_1.end <= dub_2.start` trên 100% các đoạn Dubbing.
   - Giọng đọc liền mạch, tự nhiên, không bị đổi tone bất thường giữa các câu ngắn.
3. **Kiểm tra Render Video cuối:**
   - File video render cuối cùng có phụ đề ASS hiển thị đúng từng câu ngắn gốc, trong khi âm thanh lồng tiếng phát mượt mà theo cụm gộp.

---

## 6. Chi tiết Danh sách Task Triển khai (Step-by-Step Task Breakdown)

### Phase 1: Cấu hình & Hàm gom cụm cốt lõi ở Backend [ĐÃ HOÀN THÀNH]
- [x] **Task 1.1: Cấu hình biến môi trường (`backend/app/core/config.py` & `.env.example`)**
  - Thêm `DUB_MERGE_MAX_GAP_SECONDS: float = 0.1` (100ms).
  - Thêm `DUB_MERGE_MAX_SENTENCES: int = 3`.
- [x] **Task 1.2: Viết hàm gom cụm `merge_subtitles_for_dubbing` (`backend/app/services/studio_nodes.py`)**
  - Đã có test suite riêng `tests/test_dub_merge.py` (3/3 test cases passed).

### Phase 2: Pipeline TTS, Autofit & Manifest Storage ở Backend [ĐÃ HOÀN THÀNH]
- [x] **Task 2.1: Cập nhật hàm `run_tts()` trong `backend/app/services/studio_nodes.py`**
  - Tự động gom cụm khi đầu vào chưa gom, tính `slot_start`, `slot_end`, `slot_duration`, `speed_ratio = raw_duration / slot_duration`.
  - Ghi đầy đủ `sub_ids`, `slot_start`, `slot_end`, `slot_duration`, `speed_ratio`, `file` vào `tts_manifest.json`.
- [x] **Task 2.2: Cập nhật `run_build_custom_voiceover()` trong `backend/app/services/studio_nodes.py`**
  - Mix chuẩn xác audio clip các cụm gộp vào `voiceover.wav`.
- [x] **Task 2.3: Đồng bộ API Studio State & Schemas**
  - `studio_document.py` và `schemas.py`: Bổ sung `sub_ids: list[int] | None` và `subIds`.

### Phase 3: Đồng bộ Schema & State Hydration ở Frontend [ĐÃ HOÀN THÀNH]
- [x] **Task 3.1: Cập nhật Type Definitions (`frontend/src/api/types.ts`)**
  - Thêm `subIds?: number[]`, `slot_start`, `slot_end`, `slot_duration`, `fits_slot` vào `StudioDubSegment`.
- [x] **Task 3.2: Cập nhật Studio State Hydration (`frontend/src/pages/Studio.tsx`)**
  - Hydrate danh sách `dubSegments` trực tiếp từ Backend manifest, bảo lưu chính xác các cụm gộp và mảng `subIds`.

### Phase 4: Giao diện Table Dub Segments & Timeline Track [ĐÃ HOÀN THÀNH]
- [x] **Task 4.1: Cập nhật Table Dub Segments (`frontend/src/features/studio/StudioDubPanel.tsx`)**
  - Hiển thị badge cụm gộp ví dụ: `Sub #1–#3` (hoặc `Sub #1`), text gộp và ô `speedRatio` thực tế.
- [x] **Task 4.2: Cập nhật Timeline Track (`frontend/src/features/studio/StudioTimelineEditor.tsx`)**
  - Track Voice vẽ các block theo từng cụm Dub.
  - Track Subtitle giữ nguyên các câu sub đơn lẻ bên trên.
  - Tự động liên kết và highlight đồng thời cụm Dub và các Sub liên quan khi click chọn.
- [x] **Task 4.3: Video Player Preview (`frontend/src/features/studio/StudioVideoPlayer.tsx`)**
  - Đồng bộ audio cụm Dub theo đúng mốc thời gian `start - end`.

### Phase 5: Test tổng thể & Nghiệm thu [ĐÃ HOÀN THÀNH]
- [x] Chạy toàn bộ test backend: `pytest tests/test_dub_merge.py tests/test_speed_rate.py` (37/37 passed 100%).
- [x] Build kiểm tra frontend: `npm run build` (passed 100%).
