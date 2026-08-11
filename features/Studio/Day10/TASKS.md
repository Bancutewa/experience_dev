# Day 10 — Task Cards (Checklist)

Chi tiết thiết kế & kiến trúc: xem `Day_10.md`.

---

## Task 10.1 — Whisper Language & Initial Prompt Config
**Estimate:** 1.0h · **P0**  
**Files:** `backend/app/core/whisper_presets.py`, `backend/app/pipeline/transcriber.py`, `backend/app/pipeline/whisper_cli.py`

- [x] Tạo file preset ngôn ngữ `app/core/whisper_presets.py` (chứa code, label, default initial_prompt)
- [x] Cập nhật `transcribe_inprocess()` tiếp nhận `language: str | None` và `initial_prompt: str | None`
- [x] Truyền `language` và `initial_prompt` vào `model.transcribe()` của `faster_whisper`
- [x] Thêm CLI flags `--language` và `--initial-prompt` vào `whisper_cli.py`
- [x] Fallback giữ nguyên behavior cũ khi không truyền (`language=None`, `initial_prompt=None`)

**Done when:** Gọi Whisper với `language="zh"` và `initial_prompt="..."` chạy chính xác, không crash khi thiếu param.

---

## Task 10.2 — LLM Pass 1: Global Context Extraction
**Estimate:** 1.5h · **P0**  
**Files:** `backend/app/pipeline/translator.py` (chính cho node `translate`) & `backend/app/pipeline/script_rewriter.py`

- [x] Viết hàm `extract_global_context(transcript_text: str, target_lang: str) -> dict`
- [x] Thiết kế Prompt Pass 1 lấy: `summary`, `glossary` (tên riêng/món ăn), `tone_and_pronouns` (xưng hô)
- [x] Parse JSON trả về từ Pass 1 an toàn (fallback dict rỗng nếu LLM fail Pass 1 để không nghẽn pipeline)
- [x] Đơn vị test cho hàm Pass 1 với mock LLM

**Done when:** Pass 1 nhận full transcript và trả về dict bối cảnh dạng JSON hợp lệ.

---

## Task 10.3 — LLM Pass 2: Context-Aware Batched Translation (Fixed Batch Size 50)
**Estimate:** 2.0h · **P0**  
**Files:** `backend/app/pipeline/translator.py`, `backend/app/pipeline/script_rewriter.py`, `backend/app/pipeline/localization_translate.py`

- [x] Tăng `_BATCH = 50` trong `translator.py` (50 câu / batch) để giảm số lượng API call, tối ưu latency
- [x] Cập nhật `_translate_batch()` trong `translator.py` tiếp nhận `global_context` + `previous_5_sentences`
- [x] Inject `Global Summary`, `Glossary` và `5 câu batch trước` vào Prompt mỗi batch
- [x] Đảm bảo LLM giữ nguyên 100% số lượng segment và độ dài mảng (1-1 mapping)
- [x] Đảm bảo không dịch lại 5 câu context của batch trước

**Done when:** Chạy dịch batch 50 câu khớp 1:1 ID, nhận đủ context xưng hô và glossary từ Pass 1.

---

## Task 10.4 — Integration vào Studio API & Workflow Payload
**Estimate:** 1.5h · **P0**  
**Files:** `backend/app/services/studio_nodes.py`, `backend/app/schemas/studio_operation.py`

- [x] Thêm `source_language` và `initial_prompt` vào Studio Whisper Node payload schema
- [x] Cho phép Studio Operation node `whisper` nhận options tùy chỉnh từ Frontend
- [x] Nối pipeline `translate` / `rewrite` tự động gọi Pass 1 → Pass 2

**Done when:** Nút Whisper & Translate trong Studio chuyển dữ liệu options chuẩn từ API xuống pipeline backend.

---

## Task 10.5 — Unit Test & Verification
**Estimate:** 1.0h · **P0**  
**Files:** `backend/tests/test_whisper_presets.py`, `backend/tests/test_llm_2pass_translate.py`

- [x] Unit test cho `whisper_presets.py`
- [x] Unit test cho Pass 1 (Global Context extraction)
- [x] Unit test cho Pass 2 (Batched 50-segment translation với context)
- [x] Verifiable test run: `uv run pytest tests/test_whisper_presets.py tests/test_llm_2pass_translate.py`

**Done when:** Toàn bộ pytest liên quan pass 100%.

---

## Task 10.6 — Dynamic Token-Based Batching Optimization
**Estimate:** 1.0h · **P0**  
**Files:** `backend/app/pipeline/translator.py`, `backend/app/core/localization_presets.py`, `backend/tests/test_llm_2pass_translate.py`

- [x] Loại bỏ `TRANSLATION_BATCH_SIZE = 50`. Thêm `TRANSLATION_MAX_CHARS_PER_BATCH = 30000`.
- [x] Sửa `translate_segments()` duyệt chuỗi và tự cắt batch khi vượt ngưỡng 30.000 ký tự.
- [x] Nếu mảng chỉ có 1 batch, bỏ qua bước `extract_global_context()`.
- [x] Ghi đè giới hạn 4000 bằng `max_tokens=65536` khi gọi Gemini để tương thích độ dài batch mới.

**Done when:** Test cases liên quan đến split theo ký tự pass, script gọi chat LLM với đúng `max_tokens`.
