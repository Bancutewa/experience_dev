> ⚠️ **Cập nhật 2026-10-30:** Phần dưới mô tả kiến trúc **cũ** (SQLite + `queue.Queue` + thread trong Main) — nay chỉ còn ở `legacy_jobs/`, đã đóng băng. Luồng chính hiện tại: **PostgreSQL + RabbitMQ + compute workers**, xem `experience/microservices/README.md`.

1. Dự án làm gì (chức năng)

ClipFlow AI là ứng dụng local-first (chạy trên máy bạn, video không gửi lên cloud) nhận một URL (TikTok / Douyin / YouTube / Facebook Reel) hoặc file MP4/MOV/WebM, rồi chạy hai luồng công việc:

┌───────────────────┬─────────────────────────────────────────────────────────────────────────────────────────────┐
│       Luồng       │                                         Việc nó làm                                         │
├───────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────┤
│ Cắt highlight     │ Whisper bóc lời → AI (LLM) chấm điểm và đề xuất 3–5 đoạn hay nhất → bạn duyệt/chỉnh mốc cắt │
│                   │  → render MP4 dọc 9:16                                                                      │
├───────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────┤
│ Bản địa hóa       │ Giữ nguyên hình, dịch transcript sang Trung–Anh–Việt → bạn duyệt bản dịch → burn phụ đề     │
│ (localize)        │ và/hoặc lồng tiếng (TTS) đè lên, hạ tiếng gốc xuống nền                                     │
└───────────────────┴─────────────────────────────────────────────────────────────────────────────────────────────┘

Điểm nhấn xuyên suốt là con người duyệt trước khi máy làm (human-in-the-loop): AI đề xuất mốc cắt, bản dịch, lời đọc — nhưng bạn phê duyệt ở từng bước rồi mới render. Đây cũng là ranh giới đạo đức/pháp lý mà dự án cố ý giữ: README ghi rõ không xóa watermark, không spoof fingerprint, không bypass DRM.

---
2. Kiến trúc & công nghệ

Frontend (React + Vite + TS SPA)  ──HTTP/JSON + JWT──►  Backend (FastAPI)
                                                          │
                                          ┌───────────────┼───────────────┐
                                       SQLite         Worker threads    Pipeline
                                       (app.db)      (hàng đợi nền)   (yt-dlp, Whisper,
                                                                       LLM, TTS, Demucs, ffmpeg)

Backend — FastAPI + SQLite + worker threads. main.py khởi tạo DB, spawn worker, mount các router API dưới /api/*, rồi phục vụ luôn SPA build sẵn từ frontend/dist (nếu chưa build thì trả 503 kèm hướng dẫn — main.py:71).

Frontend — React SPA thuần (không còn Jinja/HTMX). Routing trong App.tsx dùng nested route với guard: RequireAuth → RequireAdmin / RequireProjectAccess. Người dùng mới có project_limit = 0 nên bị đẩy vào trang /waiting chờ admin cấp quota.

Các "cỗ máy" trong pipeline:
- yt-dlp — tải video
- faster-whisper — bóc lời (speech-to-text) có timestamp
- LLM (OpenAI-compatible) — chấm điểm highlight, dịch, sinh metadata
- edge-tts / ElevenLabs — lồng tiếng
- Demucs — tách giọng khỏi nhạc nền
- ffmpeg — cắt, ghép, burn sub, mix audio, xuất MP4

---
3. Các quyết định giải pháp quan trọng và tại sao

Đây là phần thú vị nhất — mỗi lựa chọn đều có lý do rõ ràng trong code:

a) SQLite + worker threads trong tiến trình, không dùng Celery/Redis.
main.py:202 gọi worker.start_workers() + project_queue.start() — hàng đợi chỉ là một queue.Queue Python với thread daemon (project_queue.py:150-167). Tại sao: đây là app local-first single-machine, thêm Redis/Celery là over-engineering. Đổi lại họ vẫn xử lý được crash: khi khởi động lại, requeue_pending() quét DB tìm job còn dở và đưa lại vào hàng đợi (main.py:203-208).

b) State machine lưu trong cột status của DB, không giữ trong RAM.
pending_action_for_status() (project_queue.py:34) map mỗi trạng thái (transcribing, translating, queued_for_render...) về đúng một action. Tại sao: nếu tiến trình chết giữa chừng, chỉ cần đọc status từ DB là biết phải làm tiếp bước nào — không mất tiến độ. Đây chính là cái làm cho "tải lại trang không mất bước duyệt" hoạt động.

c) LLM provider hoán đổi được qua .env, không sửa code.
config.py:19 có LLM_PRESETS (deepseek/minimax), chỉ cần đặt LLM_BASE_URL + LLM_MODEL là cắm được provider bất kỳ tương thích OpenAI. Tại sao: giá và chất lượng LLM biến động nhanh; không khóa cứng vào một nhà cung cấp.

d) Cắt highlight bằng "hook-first policy", không chỉ chọn đoạn hay.
highlights.py:16 chấm điểm 4 chiều với trọng số: hook 40%, insight 25%, emotion 20%, completeness 15%. Tại sao: video short-form sống chết ở 3 giây đầu — đoạn hay nhưng mở chậm sẽ thua đoạn mở mạnh (highlights.py:314).

e) Chạy Whisper trong subprocess killable.
transcriber.py:4-8: transcribe chạy qua python -m app.pipeline.whisper_cli như tiến trình con. Tại sao: Whisper trên CPU chạy vài phút; nếu chạy in-process thì lệnh "stop" của người vận hành phải chờ nó xong mới nhả worker. Tách subprocess → kill được ngay.

f) Nhịp giọng đọc thích ứng, có "đèn xanh/vàng/đỏ".
config.py:211 giới hạn voice_tempo 0.95–1.5x. LLM viết lời theo thời lượng câu, hệ thống đo file TTS thực tế; câu quá dài được rút gọn tối đa 2 lần (voice_rewrite_attempts). Tại sao: để giọng không bị ép nhanh đến mức méo. Câu "đỏ" (chưa khớp) chặn render cho đến khi bạn sửa (project_orchestrator.py:241-247).

g) Cookie & PO token sinh cục bộ.
Douyin/TikTok đòi cookie chữ ký chỉ trình duyệt sinh được; YouTube 1080p cần PO token. Tool chạy một service Node nhỏ ở 127.0.0.1:4416 sinh token ngay trên máy (main.py:80). Tại sao: không gửi dữ liệu phiên đăng nhập của bạn ra ngoài. Cookie user upload luôn ưu tiên hơn cookie hệ thống, và bị xóa sau job.

h) orchestrator.py là shim đóng băng. File này (pipeline/orchestrator.py) chỉ re-export từ legacy_jobs và ghi rõ "DEPRECATED / FROZEN, prefer Project path". Đường đi hiện tại là project_orchestrator.py. Đây là dấu vết của một cuộc refactor — code cũ giữ lại để không vỡ, code mới đi qua "Project".

---
4. Giải thích luồng code (đọc theo thứ tự chạy)

Lấy ví dụ luồng cắt highlight từ lúc tạo project:

1. analyze_project() (project_orchestrator.py:128) — worker nhặt action "analyze" từ hàng đợi và gọi hàm này. Nó:
  - raise_if_paused() kiểm tra người dùng có bấm tạm dừng không (kiểm tra trước mỗi bước nặng)
  - project_ingest.ensure_source_and_transcript() → tải video (yt-dlp) + bóc lời (Whisper)
  - Nếu là luồng LOCALIZE → dừng ở awaiting_source_review cho bạn duyệt
  - Nếu là HIGHLIGHT → gọi tiếp _analyze_highlights()
2. _analyze_highlights() (project_orchestrator.py:57):
  - highlights.analyze() gửi transcript cho LLM, nhận về các đoạn ứng viên. Nếu transcript quá dài (_chunk_segments, 12000 ký tự/chunk) thì tóm tắt từng phần trước rồi mới chọn — tránh vượt context LLM.
  - parse_candidates() (highlights.py:147) rất phòng thủ: LLM hay trả JSON kèm ```json hoặc thừa dấu phẩy, nên có nhiều lớp gỡ fence → sửa trailing comma → trích object {...} cân bằng ngoặc. Đây là kinh nghiệm thực chiến với LLM.
  - normalize_candidates() lọc đoạn quá ngắn/dài, loại đoạn chồng lấn >50%, xếp hạng theo hook.
  - editor.extract_segment() cắt preview mỗi highlight → set status awaiting_review chờ bạn duyệt.
3. Bạn duyệt/chỉnh trên SPA → enqueue action "render".
4. render_output() (project_orchestrator.py:303) làm việc nặng qua ffmpeg: cắt đoạn → (tùy chọn) burn phụ đề .ass, lồng tiếng, chèn logo/nhạc nền → add_intro_outro → sinh metadata + thumbnail. Mỗi ngôn ngữ ra một file MP4 riêng.
5. _refresh_project_status() (project_orchestrator.py:282) tổng hợp trạng thái các output: còn chạy → rendering, có lỗi → failed (retry riêng từng cái được), xong hết → completed.

Điểm code đáng khen: khắp nơi dùng pattern owns_session để quản lý vòng đời DB session đúng cách khi hàm vừa được gọi từ worker (tự mở/đóng) vừa được test gọi (truyền session vào) — thấy ở đầu mỗi orchestrator function.

---
Nếu bạn muốn mình đi sâu vào một mảng cụ thể — ví dụ luồng lồng tiếng thích ứng (tts + duration_adapter), cơ chế tách audio bằng Demucs, hệ thống cookie/quota, hay cách frontend gọi API và poll trạng thái job — nói mình một tiếng, mình sẽ đọc kỹ và giải thích tiếp.