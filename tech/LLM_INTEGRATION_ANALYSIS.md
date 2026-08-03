# Tổng Hợp Các Chức Năng và Đoạn Code Sử Dụng LLM Trong Dự Án ClipFlow AI

> **Đường dẫn repo:** `c:\project\tool-cutclip\tool-reup-video`  
> **Ngày cập nhật:** 03/08/2026

---

## I. Tổng Quan Kiến Trúc LLM

Dự án **ClipFlow AI (`tool-reup-video`)** **KHÔNG sử dụng** các framework Agentic như LangGraph, LangChain hay CrewAI. Thay vào đó, dự án xây dựng một **Facade Router mỏng (Multi-provider LLM Layer)** độc lập kết hợp với **Deterministic Pipeline** (luồng chạy tuần tự kiểm soát 100% bằng code Python thuần).

Mọi tương tác với LLM đều là **Single-turn Structured Prompting** (Gửi System + User Prompt $\rightarrow$ Nhận phản hồi định dạng **JSON Object / Array** $\rightarrow$ Parse và Validate dữ liệu bằng Python).

---

## II. Lớp Cấu Trúc Đóng Gói LLM (Core LLM Facade Layer)

Tất cả các kết nối API đến LLM được đóng gói tại package: [`backend/app/pipeline/llm/`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/__init__.py).

### 1. Unified Facade & Router
* **File:** [`backend/app/pipeline/llm/__init__.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/__init__.py) & [`backend/app/pipeline/llm_provider.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm_provider.py)
* **Chức năng:** 
  * Định tuyến provider linh hoạt qua cấu hình `settings.llm_provider` (`deepseek`, `claude`, `minimax`, `openai`...).
  * Hàm `get_localization_backend()` ghim cố định **DeepSeek** cho luồng bản địa hóa video.
  * Hàm facade `chat()` điều hướng yêu cầu tới backend phù hợp và hỗ trợ `json_mode=True`.

### 2. Base Class & Providers
* **File:** [`backend/app/pipeline/llm/base.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/base.py)
  * Định nghĩa interface `LLMBackend` và ngoại lệ chung `LLMError`.
* **File:** [`backend/app/pipeline/llm/deepseek.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/deepseek.py)
  * Tích hợp DeepSeek API (`deepseek-chat`). Có cơ chế retry tự động khi JSON rỗng/lỗi syntax.
* **File:** [`backend/app/pipeline/llm/claude.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/claude.py)
  * Tích hợp Anthropic Claude API (`claude-3-5-sonnet` / `claude-3-haiku`).
* **File:** [`backend/app/pipeline/llm/openai_compatible.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/openai_compatible.py)
  * Tích hợp các bên thứ 3 chuẩn OpenAI API (OpenAI, MiniMax, OpenRouter...).

---

## III. Chi Tiết Các Chức Năng Nghiệp Vụ Sử Dụng LLM

---

### 1. Phân Tích & Cắt Highlight Video Tự Động (`highlights.py`)

* **File:** [`backend/app/pipeline/highlights.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/highlights.py)
* **Nhiệm vụ:** Nhận toàn bộ transcript video (kèm mốc thời gian), phân tích và gợi ý 3–5 đoạn video ấn tượng nhất.
* **Tiêu chí đánh giá của LLM (Score Breakdown):**
  * **Hook (40%):** Mở đầu gây tò mò/kích thích trong 3 giây đầu.
  * **Insight (25%):** Giá trị nội dung/thông tin cốt lõi.
  * **Emotion (20%):** Cao trào cảm xúc/năng lượng.
  * **Completeness (15%):** Độc lập, tròn ý.
* **Đoạn code gọi LLM tiêu biểu:**
  ```python
  # highlights.py (hàm generate_highlights_json)
  out = llm_provider.chat(
      [
          {"role": "system", "content": system_prompt},
          {"role": "user", "content": user_prompt}
      ],
      max_tokens=HIGHLIGHT_JSON_MAX_TOKENS,
      json_mode=True
  )
  ```
* **Format đầu ra yêu cầu từ LLM:**
  ```json
  {
    "highlights": [
      {
        "start": 12.5,
        "end": 42.0,
        "score": 88,
        "title": "Claim mở đầu mạnh",
        "hook": "Bạn đang làm sai 1 việc...",
        "reason": "Hook claim rõ trong 3s đầu...",
        "score_breakdown": {"hook": 95, "insight": 80, "emotion": 70, "completeness": 85}
      }
    ]
  }
  ```

---

### 2. Viết Lại Kịch Bản Bản Địa Hóa AI (`script_rewriter.py`)

* **File:** [`backend/app/pipeline/script_rewriter.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/script_rewriter.py)
* **Nhiệm vụ:** Chuyển đổi và biên tập kịch bản gốc sang ngôn ngữ đích (Việt/Anh) theo văn phong nói tự nhiên, mượt mà, lọc bỏ các ký tự tag không hợp lệ.
* **Đặc điểm:** 
  * Sử dụng một chuỗi `subtitle_text` chuẩn duy nhất cho cả phụ đề hiển thị lẫn giọng đọc TTS (đảm bảo hình-tiếng khớp 100%).
  * Có cơ chế validate nghiêm ngặt: kiểm tra thiếu ID, chứa tag dính lỗi hoặc độ dài không phù hợp.
* **Đoạn code gọi LLM tiêu biểu:**
  ```python
  # script_rewriter.py (hàm rewrite_script)
  raw_response = get_localization_backend().chat(
      [
          {"role": "system", "content": system_instruction},
          {"role": "user", "content": payload_text}
      ],
      temperature=0.3,
      json_mode=True
  )
  ```

---

### 3. Dịch Thuật Phụ Đề Đa Ngôn Ngữ (`translator.py`)

* **File:** [`backend/app/pipeline/translator.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/translator.py)
* **Nhiệm vụ:** Dịch các đoạn phụ đề theo mảng (batch 40 câu/lần) hoặc từng câu đơn lẻ (`translate_one`).
* **Cơ chế chống lỗi:** Nếu LLM trả về kết quả copy nguyên văn ngôn ngữ gốc (copy-through detection), hàm `translate_one` sẽ tự động kích hoạt **Retry mạnh hơn** (Retry with stronger instruction).
* **Đoạn code gọi LLM tiêu biểu:**
  ```python
  # translator.py (hàm _translate_batch)
  out = get_localization_backend().chat(
      [
          {"role": "system", "content": system_prompt},
          {"role": "user", "content": user_prompt}
      ]
  )
  ```

---

### 4. Căn Chỉnh Câu Đoạn Cho Khớp Thời Lượng (`duration_adapter.py`)

* **File:** [`backend/app/pipeline/duration_adapter.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/duration_adapter.py)
* **Nhiệm vụ:** Khi thời lượng câu dịch mới quá dài hoặc quá ngắn so với khoảng thời gian cho phép của segment video gốc, LLM sẽ nhận thông số `duration` (giây) và viết lại câu thoại ngắn gọn hơn mà vẫn giữ nguyên ý nghĩa chính.
* **Đoạn code gọi LLM tiêu biểu:**
  ```python
  # duration_adapter.py (hàm adapt_segments)
  value = _json(
      llm_chat([
          {"role": "system", "content": "Bạn là biên tập viên lời thoại video."},
          {"role": "user", "content": prompt}
      ])
  )
  ```

---

### 5. Sinh Tiêu Đề, Mô Tả & Metadata Đăng Bài (`metadata.py`)

* **File:** [`backend/app/pipeline/metadata.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/metadata.py) & [`translator.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/translator.py) (hàm `rewrite_title`)
* **Nhiệm vụ:** Tạo tiêu đề hấp dẫn (SEO/viral headline), mô tả chi tiết bài đăng và các hashtag gợi ý theo ngôn ngữ đích dựa trên nội dung kịch bản đã xử lý.
* **Đoạn code gọi LLM tiêu biểu:**
  ```python
  # metadata.py (hàm generate_metadata)
  out = llm_provider.chat([
      {"role": "system", "content": system_prompt},
      {"role": "user", "content": user_prompt}
  ])
  ```

---

## IV. Bảng Tóm Tắt Tệp Code & Chức Năng Dùng LLM

| Tệp Code | Chức năng nghiệp vụ | Loại đầu ra từ LLM |
| :--- | :--- | :--- |
| [`pipeline/llm/`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/llm/__init__.py) | Core Provider Facade (DeepSeek, Claude, OpenAI) | String / JSON Object |
| [`pipeline/highlights.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/highlights.py) | Phân tích & Trích xuất 3–5 đoạn video Highlight | JSON Object (với mảng highlights, score_breakdown) |
| [`pipeline/script_rewriter.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/script_rewriter.py) | Biên tập & viết lại kịch bản cho luồng Localize | JSON Array (subtitle_text, delivery, qa_flags) |
| [`pipeline/translator.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/translator.py) | Dịch thuật phụ đề theo lô hoặc theo câu | JSON Array / Text string |
| [`pipeline/duration_adapter.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/duration_adapter.py) | Viết lại lời đọc khớp với thời lượng (duration) | JSON Array ([{id, spoken_text}]) |
| [`pipeline/metadata.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/pipeline/metadata.py) | Sinh tiêu đề, mô tả và hashtag đăng bài | JSON Object (title, description, tags) |
