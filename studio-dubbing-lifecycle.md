# Kiến Trúc & Vòng Đời Luồng Lồng Tiếng (Studio Dubbing / TTS Lifecycle)

> **Tài liệu chuẩn hóa 100% dựa trên mã nguồn thực tế của dự án.**  
> Mục tiêu: Cung cấp bức tranh toàn cảnh, mạch lạc, dễ hiểu ngay từ lần đọc đầu tiên kèm định danh chính xác file code, hàm, dòng và cấu trúc dữ liệu.

---

## 1. Sơ Đồ Tổng Quan Vòng Đời (End-to-End Flow)

```text
[1. Frontend Studio UI]
   │
   ├── (A) PATCH /api/projects/{id}/studio 
   │       └── Lưu bản nháp (Draft): storage/projects/{id}/studio/tts_manifest.json
   │
   ├── (B) POST /api/projects/{id}/studio/operations (node="tts")
   │       └── Backend trả 202 Accepted, đẩy task vào Background Thread
   │
   ▼ (C) Polling GET /operations định kỳ theo dõi progress 0% ➔ 100%
[2. Backend Background Worker]
   │
   ├── (1) Tạo phụ đề trung gian: op_{id}/dub_input.srt (cung cấp text, line, start, end)
   │
   ├── (2) Kiểm tra MD5 Cache: MD5("{lang}-{text}-{voice}-{rate}-{vol}-{pitch}-{engine}")
   │       └── Thư mục: storage/projects/{id}/studio/tts-raw-cache-v1/{provider}/
   │           ├── [Hit]  : Dùng lại file .wav có sẵn trên đĩa
   │           └── [Miss] : Gọi API (ElevenLabs / Edge-TTS) ➔ trim silence ➔ convert WAV
   │
   ├── (3) Phân phối audio lẻ từng câu: op_{id}/segments/segment_0001.wav, segment_0002.wav...
   │
   ├── (4) Ghép Track tổng (voiceover.wav): 
   │       └── Trải dải băng im lặng (pydub.silent) ➔ Dán đè (overlay) từng câu vào đúng start_ms
   │
   └── (5) Xuất Manifest kết quả: op_{id}/tts_manifest.json (gắn file, duration, fits_slot, ready)
   │
   ▼
[3. Frontend Hiển Thị & Playback]
   ├── (A) GET /operations/{id}/segments-pack ➔ Nhận JSON gói gọn Base64 Data URLs
   ├── (B) Bấm Play từng câu lẻ ➔ new Audio(base64).play() (phát tức thì 0ms trễ mạng)
   └── (C) Render Video MP4 ➔ FFmpeg gộp: Video gốc + voiceover.wav + no_vocals.wav + subtitle.ass
```

---

## 2. Chi Tiết Từng Giai Đoạn

### Giai đoạn 1: Lưu Draft qua `PATCH` & Khởi tạo Operation

#### 1. Tại sao lại dùng `PATCH`? Nếu chưa có bản ghi thì tạo kiểu gì?
* **Mục đích:** `PATCH /api/projects/{project_id}/studio` cập nhật trạng thái nháp (draft segments, thời gian, text) trước khi bấm Generate.
* **Cơ chế Upsert (Tự tạo nếu chưa có):**
  * **File:** `backend/app/application/studio_document.py` (hàm `save_draft`, dòng 339–361).
  * Nếu Database chưa có bản ghi `StudioDocument` ➔ Tự tạo mới (`revision = 1`).
  * Nếu đã có ➔ Tăng `revision += 1` và cập nhật.
  * Mảng `dubSegments` **không lưu vào SQL Database** (để tránh phình DB) mà được hàm `write_dub_segments()` (dòng 107–162) ghi ra file `storage/projects/{id}/studio/tts_manifest.json`.

#### 2. Handshake 202 Accepted & Polling
* **File:** `backend/app/services/studio_operations.py`
* Frontend gửi `POST /projects/{id}/studio/operations` với `node: "tts"`.
* Backend lưu bản ghi `StudioOperation(status="queued")`, tạo một `Thread(target=_run_background)` và trả ngay `202 Accepted`.
* Frontend liên tục gọi `GET /projects/{id}/studio/operations` để cập nhật tiến trình (0% ➔ 90% khi sinh voice, 90% ➔ 100% khi ghép voiceover tổng).

---

### Giai đoạn 2: Phân Biệt 2 File `tts_manifest.json` & File `dub_input.srt`

#### 1. Bảng so sánh 2 file `tts_manifest.json`

| Tiêu chí | `studio/tts_manifest.json` (Thư mục gốc Studio) | `studio/op_{id}/tts_manifest.json` (Thư mục Operation) |
| :--- | :--- | :--- |
| **Vị trí** | Nằm cố định tại `storage/projects/{id}/studio/` | Nằm trong từng thư mục op `storage/projects/{id}/studio/op_{id}/` |
| **Vai trò** | **Bản nháp ban đầu (Draft Manifest)** của Project. | **Bản kết quả thực thi (Operation Manifest)** của lần chạy đó. |
| **Thời điểm tạo** | Khi khởi tạo Dub layer / sync từ Translate sang. | Khi tiến trình TTS chạy xong (`status="done"`). |
| **File âm thanh** | Không có (`"file": null` hoặc không có trường `file`). | Có file cụ thể: `"file": "segment_0001.wav"`. |
| **Thời lượng** | Chưa có `duration` và `raw_duration`. | Đo chính xác: `"duration": 1.806, "raw_duration": 1.806`. |
| **Trạng thái** | Toàn bộ là `"status": "draft"`. | `"status": "ready"` (hoặc `"stale"` nếu sửa lại text). |
| **Kiểm tra vừa slot**| Chưa xác định (`fits_slot` không có). | `"fits_slot": true / false`. |

> **Giải thích khác biệt `start/end` (Ví dụ `end: 0.97` vs `end: 1.96`):**
> * Ở bản nháp ban đầu, `start/end` được kế thừa từ phụ đề gốc (`0.15 ➔ 0.97`).
> * Khi người dùng kéo dài thời gian trên Timeline hoặc khi hệ thống cập nhật lại mốc thời gian hiển thị theo câu thoại dài hơn, giá trị mới (`0.15 ➔ 1.96`) được lưu vào manifest của Operation.

#### 2. Trạng thái `ready` vs `stale`
* **`ready`**: Sinh ra sau khi TTS tạo thành công file audio khớp chuẩn với nội dung text (ví dụ: các câu `dub_2`, `dub_3`, `dub_4` trong op manifest).
* **`stale`**: Khi người dùng sửa nội dung `text` của câu trên UI sau khi đã gen audio:
  * **File:** `frontend/src/features/studio/studioSegmentStore.ts` (dòng 169):
    ```typescript
    status: prev.text !== next.text ? 'stale' : prev.status
    ```
  * Đánh dấu `"status": "stale"` để thông báo audio hiện tại đã cũ so với text mới, người dùng cần bấm generate lại.

#### 3. Thuật toán tính `fits_slot` (File & Line)
* **File code:**
  * `backend/app/application/studio_document.py` (dòng 132–136)
  * `backend/app/services/studio_nodes.py` (dòng 237–251)
* **Công thức toán học:**
  $$\text{slot\_duration} = \text{end} - \text{start}$$
  $$\text{played\_duration} = \frac{\text{raw\_duration}}{\text{speed\_ratio}}$$
  $$\text{fits\_slot} = (\text{played\_duration} \le \text{slot\_duration})$$
* **Ý nghĩa:**
  * `true` (Màu xanh trên Timeline): Giọng đọc phát vừa vặn trong khoảng thời gian phụ đề.
  * `false` (Màu vàng/đỏ trên Timeline): Giọng đọc dài hơn khoảng thời gian phụ đề (bị tràn).

#### 4. Vai trò của file trung gian `dub_input.srt`
* **Vị trí:** `storage/projects/{id}/studio/op_{id}/dub_input.srt`
* **File sinh code:** `backend/app/services/studio_nodes.py` (dòng 145–165).
* **Tại sao cần?** Engine lõi `tts_services` hoạt động dựa trên định dạng phụ đề chuẩn quốc tế SRT. File này cung cấp đủ 3 thông số:
  1. `text`: Nội dung gửi cho AI đọc.
  2. `start` & `end`: Mốc thời gian trên timeline video.
  3. `line index` (1, 2, 3...): Số thứ tự để đánh số và map chính xác tên file (`segment_0001.wav`, `segment_0002.wav`...), không bao giờ bị đảo lộn câu.

---

### Giai đoạn 3: Cơ Chế Cache MD5 & TTS Providers

#### 1. Thuật toán băm Cache Key MD5
* **File code:** `backend/app/services/tts_services/queue_builder.py` (hàm `build_queue_tts`, dòng 73–75)
* **Chuỗi tham số băm:**
  ```python
  cache_key = get_md5(
      f"{language_code}-{it['text']}-{voice}-{rate}-{volume}-{pitch}-{tts_type}"
  )
  ```
* **Đường dẫn lưu file Cache:**
  * Thư mục: `storage/projects/{project_id}/studio/tts-raw-cache-v1/{provider}/`
  * Tên file: `dubb-{line_index}-{cache_key}.wav`
  * Ví dụ: `storage/projects/16/studio/tts-raw-cache-v1/elevenlabs/dubb-0-8f6a9b4c2....wav`

#### 2. Đoạn code kiểm tra Cache Hit
* **File code:** `backend/app/services/tts_services/engines/adapter.py` (hàm `_synthesize_one`, dòng 72–93)
* **Logic:** Hệ thống **luôn kiểm tra cache ở mọi lần chạy** (lần đầu hay lần sau):
  ```python
  def _is_ready(path: Path) -> bool:
      return path.is_file() and path.stat().st_size > 0

  ready = _is_ready(output_path)
  if ready:
      # CACHE HIT: Đã có file trên đĩa -> return ngay, không gọi API!
      return line, preview, None
  ```

#### 3. Xử lý ElevenLabs & Lấy Danh Sách Giọng (Voices)
* **File code:** `backend/app/pipeline/tts_provider.py` (class `ElevenLabsProvider`)
  * **Sinh giọng (`synthesize`, dòng 66–125):**
    * Đọc `ELEVENLABS_API_KEY` từ cấu hình.
    * Model: `eleven_v3` (hoặc cấu hình tương ứng cho ngôn ngữ).
    * Gửi POST tới: `https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`.
    * Tải MP3 về ➔ gọi `trim_silence()` ➔ gọi `convert_to_wav()` (WAV 44.1kHz).
    * Tự động Retry 2 lần nếu gặp sự cố mạng.
  * **Lấy danh sách giọng cho UI (`list_voices`, dòng 127–151):**
    * Gửi GET tới `https://api.elevenlabs.io/v2/voices` kèm header `xi-api-key`.
    * Trả về danh sách: `[{"id": "voice_id", "name": "...", "category": "...", "preview_url": "..."}]`.
  * **API Endpoint:** `GET /api/tts/voices?provider=elevenlabs` (`backend/app/api/projects.py` dòng 72).

---

### Giai đoạn 4: Ghép `voiceover.wav` & Cơ Chế Xử Lý Khoảng Lặng

#### 1. Xử lý khoảng lặng như thế nào khi gộp `voiceover.wav`?
* **File code:** `backend/app/services/studio_nodes.py` (hàm `run_build_custom_voiceover`, dòng 347–364).
* **Kỹ thuật "Trải thảm im lặng rồi dán đè":**
  1. **Bước 1 (Tạo khoảng lặng):** Tạo một track âm thanh hoàn toàn im lặng dài bằng tổng thời lượng video:
     ```python
     mixed = AudioSegment.silent(duration=max(end_ms, 1), frame_rate=first.frame_rate)
     ```
  2. **Bước 2 (Dán đè âm thanh từng câu):** Lặp qua từng câu thoại, dán đè file audio vào đúng mốc thời gian `start_ms`:
     ```python
     for start_ms, clip in loaded:
         mixed = mixed.overlay(clip, position=start_ms)
     ```
  3. **Bước 3 (Xuất file):** Các khoảng trống giữa các câu thoại tự nhiên là sự im lặng. Xuất ra file `voiceover.wav`.

#### 2. Khi sửa 1 câu lẻ hoặc chỉnh Speed Ratio, `voiceover.wav` có được tạo lại không?
* **CÓ, luôn luôn được tạo lại mới 100%:**
  * **Khi bấm Gen lại 1 câu lẻ (`studio_nodes.py` dòng 218–270):**
    * Câu được chọn: Lấy audio mới sinh (`synth_by_id.get(seg_id)`).
    * Các câu còn lại: Kế thừa audio từ lần chạy trước (`_find_previous_segment_file(...)`).
    * Gọi `run_build_custom_voiceover(...)` để ghép nối lại toàn bộ thành `voiceover.wav` mới.
  * **Khi chỉnh Speed Ratio / Timing rồi Render Video (`studio_nodes.py` dòng 385–410):**
    * `run_build_custom_voiceover` được gọi lại để áp dụng tốc độ mới trước khi nạp vào FFmpeg.

---

### Giai đoạn 5: Hiển Thị Lên Frontend & Final Render Video

#### 1. Cơ chế tải nhanh trọn gói (`segments-pack`)
* **Backend Endpoint:** `GET /api/projects/{id}/studio/operations/{op_id}/segments-pack` (`backend/app/api/projects_studio.py` dòng 280–310).
* Backend đọc toàn bộ các file trong `op_{id}/segments/` (`segment_0001.wav`, `segment_0002.wav`...), mã hóa thành Base64 Data URL và trả về trong 1 payload JSON:
  ```json
  {
    "segments": {
      "dub_1": "data:audio/wav;base64,UklGRiQAAABXQVZF...",
      "dub_2": "data:audio/wav;base64,UklGRmAAAABXQVZF..."
    }
  }
  ```
* **Frontend State & Phát âm thanh tức thì:**
  * **File:** `frontend/src/features/studio/StudioDubPanel.tsx` (dòng 181–202 & 235–265).
  * Frontend lưu vào State `segmentAudioUrls`.
  * Khi bấm Play câu nào: `new Audio(segmentAudioUrls[segment.id]).play()` (kèm `audio.playbackRate = segment.speedRatio`).
  * Phát ngay lập tức, không tốn thời gian gửi thêm request mạng riêng lẻ.

#### 2. Render Video MP4 Hoàn Chỉnh (`run_render`)
* **File code:** `backend/app/services/studio_nodes.py` (hàm `run_render`, dòng 385–410).
* FFmpeg tổng hợp đồng thời 4 thành phần:
  1. `source_path`: Video gốc.
  2. `voiceover.wav`: Track giọng đọc lồng tiếng tổng hợp.
  3. `no_vocals.wav`: Nhạc nền đã tách giọng gốc bằng Demucs (`run_separate`).
  4. `subtitle.ass`: Phụ đề để burn đè lên video.
* ➔ Xuất ra file `.mp4` cuối cùng hoàn chỉnh, khớp chính xác từng giây.

---

## 3. Cấu Trúc Thư Mục Storage Thực Tế

```text
storage/projects/{project_id}/studio/
│
├── tts_manifest.json                               <-- [Draft] Bản nháp khởi tạo của Studio
├── subtitle.json                                   <-- Phụ đề dự án
│
├── tts-raw-cache-v1/                               <-- [Kho Cache MD5 chung]
│   ├── elevenlabs/
│   │   └── dubb-0-8f6a9b4c2....wav
│   └── edge/
│       └── dubb-1-3a7d1e9f0....wav
│
└── op_c429f1e4de2847f6ac271c67fef842ec/            <-- [Thư mục Operation của lần chạy TTS]
    ├── dub_input.srt                               <-- Phụ đề SRT trung gian nạp vào TTS engine
    ├── voiceover.wav                               <-- Track lồng tiếng tổng hợp (đã overlay khoảng lặng)
    ├── tts_manifest.json                           <-- [Result] Manifest kết quả (fits_slot, ready, duration)
    └── segments/                                   <-- Từng câu audio riêng lẻ phục vụ UI Playback
        ├── segment_0001.wav
        ├── segment_0002.wav
        └── segment_0003.wav
```
