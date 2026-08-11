# Day 10 — High-Quality Localization & Transcription Engine

> **Ngày plan:** 2026-08-11  
> **Estimate:** 7 giờ / 1 developer  
> **Phụ thuộc:** Day 4/Day 6 (Studio Operations API, Script Rewriter, Transcriber)  
> **Code app:** `tool-reup-video/backend`  
> **Skills áp dụng:** `@ponytail` (Tối giản, YAGNI, dùng stdlib/native features, không overengineer) + `@karpathy-guidelines` (Sửa phẫu thuật đúng chỗ, test rõ ràng)

---

## 1. Mục tiêu

Nâng cao vượt trội chất lượng nhận diện giọng nói (Whisper) và dịch thuật/viết lại nội dung (LLM Localization) cho hệ thống:

1. **Whisper Transcription Accuracy**:
   - Thêm bộ cấu hình ngôn ngữ (`language`) và `initial_prompt` chuẩn (ví dụ: tiếng Trung Giản thể, bối cảnh ẩm thực/tên riêng...) được lưu trong file config chuyên biệt, không hardcode.
   - Cho phép backend nhận `language` và `initial_prompt` từ payload API (Studio node options) để truyền xuống `faster_whisper`. Nếu không chọn sẽ tự động fallback về `auto-detect`.
2. **LLM Translation Quality & Speed (2-Pass Pipeline)**:
   - **Pass 1 (Global Context Analysis - 1 LLM Request)**: Phân tích 100% transcript thô để tạo ra Summary (Tóm tắt video), Glossary (Bảng thuật ngữ/tên món ăn/tên riêng), và Tone/Pronoun rules (Quy tắc xưng hô nhân vật).
   - **Pass 2 (Context-Aware Batched Translation - Batch Size 50)**: Dịch theo nhóm **50 câu / batch** (tăng từ 30 lên 50 để giảm số lần gọi API, tăng tốc độ phản hồi). Mỗi batch được đính kèm: **Summary + Glossary + 5 câu đã dịch của Batch trước**.

---

## 2. Ý tưởng sản phẩm & Phạm vi (Scope)

| Trong Day 10 (In Scope) | Ngoài Day 10 (Out of Scope) |
|---|---|
| File config `app/core/whisper_presets.py` lưu ngôn ngữ + default prompt | Tạo UI quản lý Prompt phức tạp trên Admin (YAGNI) |
| Cập nhật `transcriber.py` & `whisper_cli.py` nhận `language` + `initial_prompt` | Đổi sang Whisper API trả phí khác ngoài `faster_whisper` |
| Triển khai Pass 1 (Global Context Extraction) trả về JSON cấu trúc | Tự đẻ DB Table mới để lưu Glossary (dùng memory/metadata) |
| Triển khai Pass 2 với Batch size = 50 + Sliding window context (5 câu) | Dịch streaming từng từ real-time |
| Thêm Studio Operation payload options cho node `whisper` | Thay đổi giao diện Studio Timeline UI hiện tại |

---

## 3. Áp dụng Skills (`@ponytail` & `@karpathy-guidelines`)

### ✂️ `ponytail` (Lazy & Minimalist Senior Dev)
1. **No New DB Tables**: Không tạo bảng database mới để lưu Glossary hay Summary. Pass 1 chạy trực tiếp trong bộ nhớ của pipeline job hoặc lưu tạm vào `project.source_metadata`.
2. **Stdlib Python & Native Dicts**: Đưa `WHISPER_LANGUAGE_PRESETS` vào 1 file Python config đơn giản (`app/core/whisper_presets.py`). Không dùng YAML/JSON parser phức tạp hay DB query.
3. **Simple Array Slicing**: Batch size 50 sử dụng `range(0, len(segments), 50)` cơ bản. Sliding window 5 câu dùng `translated_so_far[-5:]`.
4. **Shortest Working Diff**: Chỉ can thiệp đúng 4-5 file backend cốt lõi (`whisper_presets.py`, `transcriber.py`, `whisper_cli.py`, `script_rewriter.py`, `studio_nodes.py`).

### 🎯 `karpathy-guidelines` (Surgical & Goal-Driven)
1. **Think Before Coding**: Xác định rõ các viễn cảnh (ví dụ: Pass 1 bị lỗi -> fallback nhẹ nhàng sang batch không context chứ không crash cả job).
2. **Surgical Edits**: Giữ nguyên signature cũ của các function, chỉ thêm optional parameters (`language: str | None = None`, `initial_prompt: str | None = None`).
3. **Goal-Driven Verification**: Viết unit test độc lập kiểm thử trích xuất Pass 1 và ghép batch Pass 2 trước khi ghép vào Studio Workflow.

---

## 4. Hiện trạng Code & Thiết kế chi tiết

### A. Whisper Enhancements

#### File mới: `backend/app/core/whisper_presets.py`
```python
"""Cấu hình ngôn ngữ và initial_prompt gợi ý cho Whisper."""
from __future__ import annotations

from typing import Dict, Any

WHISPER_LANGUAGE_PRESETS: Dict[str, Dict[str, Any]] = {
    "zh": {
        "code": "zh",
        "label": "Tiếng Trung (Chinese)",
        "default_prompt": "Phiên âm bằng tiếng Trung Giản thể (Simplified Chinese). Giữ nguyên các từ ngữ chuyên ngành, tên món ăn, tên riêng.",
    },
    "en": {
        "code": "en",
        "label": "Tiếng Anh (English)",
        "default_prompt": "Standard English transcription. Preserve technical jargon and proper nouns.",
    },
    "vi": {
        "code": "vi",
        "label": "Tiếng Việt (Vietnamese)",
        "default_prompt": "Phiên âm tiếng Việt chuẩn, đúng dấu câu và danh từ riêng.",
    },
    "ja": {
        "code": "ja",
        "label": "Tiếng Nhật (Japanese)",
        "default_prompt": "日本語の文字起こし。固有名詞や専門用語を正確に記録します。",
    },
}

def resolve_whisper_params(
    language: str | None = None,
    initial_prompt: str | None = None,
) -> tuple[str | None, str | None]:
    """Trả về (language_code, prompt) hợp lệ. Nối prompt mặc định nếu có."""
    if not language or language == "auto":
        return None, initial_prompt
    
    preset = WHISPER_LANGUAGE_PRESETS.get(language)
    if not preset:
        return language, initial_prompt
    
    effective_prompt = initial_prompt or preset["default_prompt"]
    return preset["code"], effective_prompt
```

#### Cập nhật `backend/app/pipeline/transcriber.py`:
```python
def transcribe_inprocess(
    media_path: str,
    language: str | None = None,
    initial_prompt: str | None = None,
) -> Dict[str, Any]:
    model = _get_model()
    lang_code, prompt = resolve_whisper_params(language, initial_prompt)
    
    kwargs: dict[str, Any] = {
        "beam_size": 5,
        "vad_filter": True,
        "word_timestamps": True,
    }
    if lang_code:
        kwargs["language"] = lang_code
    if prompt:
        kwargs["initial_prompt"] = prompt

    segments, info = model.transcribe(media_path, **kwargs)
    ...
```

---

### B. LLM 2-Pass Translation Architecture

#### **Pass 1: Phân tích Global Context (1 Request)**
Gửi toàn bộ nội dung transcript sang LLM để trích xuất JSON:
```json
{
  "summary": "Video hướng dẫn làm món Thịt Kho Đông Po chuẩn vị Tứ Xuyên.",
  "glossary": [
    {"src": "东坡肉", "target": "Thịt kho Đông Po"},
    {"src": "绍兴酒", "target": "Rượu Thiệu Hưng"}
  ],
  "tone_and_pronouns": "Văn phong ẩm thực thân thiện. Người nói xưng 'tôi', gọi người xem là 'các bạn'."
}
```

#### **Pass 2: Dịch theo Batch 50 câu (Sliding Window Context)**
Tăng `_BATCH = 50` trong `script_rewriter.py`. Mỗi Batch 50 câu được inject cấu trúc Prompt:

```markdown
SYSTEM: Bạn là chuyên gia dịch thuật video chuyên nghiệp.

[GLOBAL CONTEXT]
- Summary: {pass1_summary}
- Glossary (Bắt buộc tuân thủ): {pass1_glossary}
- Tone & Pronouns: {pass1_tone}

[PREVIOUS CONTEXT - CHỈ ĐỂ THAM KHẢO VĂN PHONG, KHÔNG DỊCH LẠI]
1. {prev_sentence_1}
2. {prev_sentence_2}
...
5. {prev_sentence_5}

[BATCH CẦN DỊCH - 50 CÂU]
Giữ nguyên ID và số lượng phần tử. Output JSON Array:
[
  {"id": 1, "subtitle_text": "..."},
  ...
]
```

---

## 5. Kế hoạch triển khai (Tasks)

| Task | File can thiệp | Nội dung công việc | Est. |
|---|---|---|---|
| **10.1** | `app/core/whisper_presets.py`<br>`app/pipeline/transcriber.py`<br>`app/pipeline/whisper_cli.py` | Tạo preset ngôn ngữ + prompt. Truyền `language` & `initial_prompt` xuống `faster_whisper`. | 1.0h |
| **10.2** | `app/pipeline/script_rewriter.py` | Xây dựng hàm Pass 1: `extract_global_context()`. Phân tích full transcript lấy Summary + Glossary + Pronouns. | 1.5h |
| **10.3** | `app/pipeline/script_rewriter.py`<br>`app/pipeline/localization_translate.py` | Cập nhật `_BATCH = 50`. Ghép `global_context` + 5 câu batch trước vào Prompt Pass 2. | 2.0h |
| **10.4** | `app/schemas/studio_operation.py`<br>`app/services/studio_nodes.py` | Cập nhật schema & execution node `whisper` tiếp nhận `language` & `initial_prompt` options. | 1.5h |
| **10.5** | `tests/test_whisper_presets.py`<br>`tests/test_llm_2pass_translate.py` | Viết unit tests kiểm tra toàn bộ luồng mới với mock LLM & mock Whisper. | 1.0h |

---

## 6. Verification Plan

### Kiểm thử tự động (Automated Tests)
```bash
# Chạy unit test kiểm tra Whisper Presets & Params resolution
uv run pytest tests/test_whisper_presets.py -v

# Chạy unit test kiểm tra LLM 2-Pass Translation & Batching 50
uv run pytest tests/test_llm_2pass_translate.py -v

# Chạy regression suite toàn bộ studio operations
uv run pytest tests/test_studio_operations.py -v
```

### Kiểm thử thủ công (Manual QA Criteria)
1. **Whisper Pass**: Chọn tiếng Trung (`zh`) trong Studio node options → log hiển thị `language='zh'`, Whisper nhận diện chính xác từ ngữ chuyên ngành theo `initial_prompt`.
2. **LLM Translation Pass 1 & 2**:
   - Tốc độ phản hồi nhanh hơn rõ rệt (giảm số batch nhờ batch size = 50).
   - Danh từ riêng / tên món ăn xuất hiện ở câu đầu tiên được dịch đồng nhất ở câu cuối cùng (nhờ Glossary từ Pass 1).
   - Đại từ xưng hô (tôi - các bạn) đồng nhất 100% qua các batch 50 câu.
