# Kế hoạch Triển khai Chức năng "Chèn Phụ Đề" (Subtitle Only) trong Luồng Bản Địa Hóa

Tệp tài liệu này mô tả chi tiết cách kiểm thử trên Swagger API (Backend), cơ chế xử lý ngầm của Backend và kế hoạch nâng cấp giao diện Frontend tại đường dẫn `http://localhost:5173/projects/new`.

---

## 1. Cơ chế Backend Xử lý Chế độ "Chỉ Chèn Phụ Đề" (`original_subtitles`)

### 1.1 Khái niệm & Thiết lập
Trong kiến trúc Bản địa hóa (Localization) của hệ thống:
- Chế độ **Chỉ chèn phụ đề** tương ứng với cấu hình `AudioMode.ORIGINAL_SUBTITLES` (`original_subtitles`).
- Thiết lập Variant: `subtitle_enabled = True` và `voice_enabled = False`.

### 1.2 Luồng xử lý Pipeline ở Backend (`app/pipeline/localization_render.py` & `editor.py`)
1. **Phân tích & Tách thoại (ASR / Whisper):** Backend chạy Whisper / Faster-Whisper để nhận dạng lời thoại từ âm thanh video gốc và tạo các đoạn sub (`SourceSegment`).
2. **Dịch thuật (Translation):** Dịch văn bản sang ngôn ngữ đích (vi/en/zh).
3. **BỎ QUA sinh giọng đọc (Pass 2 TTS):** 
   - Vì `voice_enabled = False`, hệ thống **bỏ qua hoàn toàn** việc gọi EdgeTTS/gTTS để sinh các tệp âm thanh giọng đọc `.mp3`/`.wav`.
   - Giúp tiết kiệm thời gian và tài nguyên xử lý (không chạy Demucs tách nhạc nền, không chạy TTS).
4. **Dựng file phụ đề (.ass):** Tự động chuyển đổi các phân đoạn lời thoại thành file phụ đề kiểu ASS (`build_ass`).
5. **Render Video bằng FFmpeg:**
   - Đưa video gốc + file phụ đề `.ass` vào trình render FFmpeg.
   - Giữ nguyên luồng âm thanh gốc (Original Audio Track).
   - Render và xuất ra tệp MP4 hoàn chỉnh kèm phụ đề cứng/mềm.

---

## 2. Hướng dẫn Kiểm thử trên Swagger API (`http://localhost:8000/docs`)

Bạn có thể test toàn bộ luồng tạo project chỉ chèn phụ đề trên Swagger UI theo các bước sau:

### Bước 1: Đăng nhập lấy Bearer Token
1. Mở `http://localhost:8000/docs`.
2. Chọn `POST /api/auth/login` (hoặc `/api/auth/token`).
3. Nhập `username` & `password` để lấy `access_token`.
4. Nhấn nút **Authorize** ở góc trên bên phải Swagger và dán token vào.

### Bước 2: Tạo Project Bản Địa Hóa mới
1. Tìm endpoint `POST /api/projects`.
2. Truyền Request Body (JSON):
   ```json
   {
     "source_url": "https://v.douyin.com/0HYpnwLvopU/",
     "workflow_type": "localize",
     "target_language": "vi",
     "preset": "quick"
   }
   ```
   *(Backend sẽ trả về `202 Accepted` cùng với thông tin project, lấy `id` của project để dùng cho các bước tiếp theo)*.

### Bước 3: Xem và Xác nhận Bản gốc (Source Review)
1. Sau khi Project phân tích xong (tải video & nhận dạng giọng nói), gọi `GET /api/projects/{project_id}`.
2. Kiểm tra trường `status`. Khi `status` chuyển thành `"awaiting_source_review"`, lấy toàn bộ danh sách `transcript_segments` từ API trả về.
3. Tìm endpoint `POST /api/projects/{project_id}/localization/source-review` để chuyển sang bước dịch.
   - Body mẫu (Lưu ý: `id` trong `segments` phải khớp chính xác với id của các `transcript_segments` bạn lấy được ở bước trước):
   ```json
   {
     "variants": [
       {
         "language": "vi",
         "subtitle_enabled": true,
         "voice_enabled": false
       }
     ],
     "segments": [
       {
         "id": 1,
         "text": "Câu thoại gốc đã được chỉnh sửa (nếu cần)"
       }
     ],
     "voice_review_mode": "manual",
     "content_mode": "literal_translate"
   }
   ```
   *(Chú ý: Bắt buộc truyền đầy đủ tất cả các segment với id tương ứng từ `transcript_segments`)*.

### Bước 4: Xem và Xác nhận Bản Dịch (Translation Review)
1. Chờ hệ thống dịch thuật xong. Gọi `GET /api/projects/{project_id}` để kiểm tra `status`.
2. Khi `status` chuyển thành `"awaiting_translation_review"`, lấy danh sách `segments` nằm bên trong `localization_variants[0]`.
3. Gọi `POST /api/projects/{project_id}/localization/translation-review`:
   - Body mẫu (Lưu ý: `id` trong `segments` lúc này là id của các câu dịch thuộc `localization_variants[0].segments`, không phải `transcript_segments`):
   ```json
   {
     "variants": [
       {
         "language": "vi",
         "subtitle_enabled": true,
         "voice_enabled": false
       }
     ],
     "segments": [
       {
         "id": 1,
         "text": "Câu phụ đề đã được dịch (có thể sửa lại)"
       }
     ],
     "voice_review_mode": "manual"
   }
   ```
   *(Chú ý: Bắt buộc truyền đầy đủ tất cả các segment với id tương ứng từ `localization_variants[0].segments`)*.

### Bước 5: Yêu cầu Render Video
1. Gọi `POST /api/projects/{project_id}/localization/render`.
2. Theo dõi tiến độ qua `GET /api/projects/{project_id}` hoặc SSE endpoint `GET /api/projects/{project_id}/events`.
3. Khi hoàn tất, lấy file video kết quả qua `GET /api/outputs/{output_id}/file`.

---

## 3. Kế hoạch Triển khai Giao diện Frontend (`/projects/new`)

### 3.1 Mục tiêu Giao diện
Tại trang tạo project mới (`http://localhost:5173/projects/new`), khi người dùng chọn mục tiêu **Bản địa hóa (Localize)**, hiển thị thêm lựa chọn cấu hình mục tiêu đầu ra:
- **Tùy chọn 1:** Giữ giọng gốc + Thêm phụ đề (`original_subtitles` - Sub Only).
- **Tùy chọn 2:** Lồng tiếng mới + Phụ đề (`voiceover_subtitles`).

### 3.2 Các bước sửa đổi code Frontend

#### **Tệp 1: `frontend/src/pages/CreateProject.tsx`**
1. **Khai báo State mới:**
   ```tsx
   const [audioMode, setAudioMode] = useState<'original_subtitles' | 'voiceover_subtitles'>('original_subtitles')
   ```
2. **Thêm UI Block khi `workflow === 'localize'`:**
   Ngay bên dưới phần chọn Workflow/Source, thêm thẻ lựa chọn:
   ```tsx
   {workflow === 'localize' ? (
     <div>
       <p className="section-label">{t('home.localizeModeLabel') || 'Chế độ bản địa hóa'}</p>
       <div className="choice-row">
         <label className={`choice ${audioMode === 'original_subtitles' ? 'selected' : ''}`}>
           <input
             type="radio"
             name="audioMode"
             checked={audioMode === 'original_subtitles'}
             onChange={() => setAudioMode('original_subtitles')}
           />
           <span>
             <strong>{t('home.modeSubOnly') || 'Chỉ chèn phụ đề'}</strong>
             <div className="text-text-muted text-xs">
               {t('home.modeSubOnlyHint') || 'Giữ giọng nói gốc của video, chỉ tạo và ghép phụ đề dịch'}
             </div>
           </span>
         </label>
         <label className={`choice ${audioMode === 'voiceover_subtitles' ? 'selected' : ''}`}>
           <input
             type="radio"
             name="audioMode"
             checked={audioMode === 'voiceover_subtitles'}
             onChange={() => setAudioMode('voiceover_subtitles')}
           />
           <span>
             <strong>{t('home.modeVoiceAndSub') || 'Lồng tiếng + Phụ đề'}</strong>
             <div className="text-text-muted text-xs">
               {t('home.modeVoiceAndSubHint') || 'Tạo giọng đọc AI mới đè lên video và chèn phụ đề'}
             </div>
           </span>
         </label>
       </div>
     </div>
   ) : null}
   ```
3. **Truyền Overrides vào Payload khi gửi API Create Project:**
   ```tsx
   const overrides = workflow === 'localize' 
     ? { 
         subtitle: true, 
         voiceover: audioMode === 'voiceover_subtitles' 
       }
     : (preset === 'custom' ? { highlight_count: highlightCount, min_clip_seconds: minClip, max_clip_seconds: maxClip } : {})
   ```

#### **Tệp 2: i18n Locales (`frontend/src/i18n/locales/vi.json` & `en.json`)**
Thêm các key dịch ngôn ngữ cho UI:
- `home.localizeModeLabel`: "Chế độ bản địa hóa"
- `home.modeSubOnly`: "Chỉ chèn phụ đề"
- `home.modeSubOnlyHint`: "Giữ âm thanh gốc, dịch và đè phụ đề vào video."
- `home.modeVoiceAndSub`: "Lồng tiếng AI & Phụ đề"
- `home.modeVoiceAndSubHint`: "Tạo giọng đọc AI mới thay thế/đè lên giọng gốc và đính kèm phụ đề."

---

## 4. Kiểm tra & Kiểm thử Frontend
1. Khởi chạy frontend server: `./scripts/dev-frontend.sh`.
2. Truy cập `http://localhost:5173/projects/new`.
3. Chọn mục **Bản địa hóa video**, xác nhận xuất hiện ô radio button **Chỉ chèn phụ đề**.
4. Chọn radio "Chỉ chèn phụ đề", dán URL video/upload tệp và nhấn **Tạo dự án**.
5. Kiểm tra thông tin dự án được tạo thành công với cấu hình `original_subtitles`.
