# Phân định Kiến trúc: Direct Subtitle Translate (`translator.py`) vs AI Script Rewrite (`script_rewriter.py`)

> **Ngày ghi chú:** 2026-08-11  
> **Mục đích:** Lưu lại định hướng phân tách 2 luồng dịch thuật & viết lại kịch bản cho hệ thống Reup Video / Localization.

---

## 1. Bản chất & Phân định Vai trò

| Tiêu chí | `translator.py` (Direct Subtitle Translation) | `script_rewriter.py` (AI Script Rewrite) |
|---|---|---|
| **Mục đích chính** | Dịch chính xác 1-1 nghĩa của phụ đề nguồn sang ngôn ngữ đích. | Viết lại kịch bản sáng tạo (Adaptation/Reup) theo phong cách mới. |
| **Input / Output** | Input: Mảng câu thô `List[str]`<br>Output: Mảng câu đã dịch `List[str]` | Input: Transcript + Thời lượng (`duration_seconds`) + Aspect ratio<br>Output: Phụ đề + `voice_delivery` + `qa_flags` |
| **Trigger Point** | Nút **Translate** trong Studio (`node="translate"`). | Luồng **Auto-Reup AI** (`content_mode="ai_rewrite"`). |
| **Độ linh hoạt** | Bảo toàn tối đa nguyên bản nghĩa gốc. | Cho phép biến đổi văn phong, rút gọn câu cho vừa thời lượng TTS. |

---

## 2. Ứng dụng Kỹ thuật & Hướng phát triển Tương lai (`script_rewriter.py`)

Khi nâng cấp ứng dụng Reup Video sang giai đoạn tự động hóa cao cấp hơn, `script_rewriter.py` sẽ được dùng cho:

1. **Phong cách Kịch bản Tự động (Preset Tones)**:
   - Viết lại kịch bản theo giọng văn: *Kịch tính / Giật gân*, *Hài hước / Hào hứng*, *Review ngắn gọn*, *Phong cách kể chuyện (Storytelling)*.
2. **Hướng dẫn Giọng đọc & Cảm xúc TTS (`voice_delivery`)**:
   - Tự động bổ sung các thẻ cảm xúc đọc cho TTS engine như ElevenLabs, MiniMax, Edge TTS (ví dụ: `[thoughtful]`, `[whispering]`, `[excited]`).
3. **Phân tích Cảnh báo Tốc độ Đọc (`qa_flags`)**:
   - Kết hợp với `duration_adapter.py` để tính toán số từ/giây. Phát hiện các câu bị quá dài so với độ dài video clip gốc và gắn cờ `too_fast_for_tts` để cảnh báo user trên Studio UI.

---

## 3. Định hướng Triển khai Trước mắt (Day 10 - Ponytail & Karpathy Guidelines)

- **Trước mắt (Ưu tiên P0)**: Tập trung làm đơn giản hóa và tối ưu chất lượng cho luồng **Direct Translate (`translator.py`)** cho nút `translate` trong Studio.
- **Áp dụng Shared Module**: Xây dựng hàm trích xuất **Pass 1 (Global Context Extraction)** dạng shared helper để về sau cả `translator.py` và `script_rewriter.py` đều có thể tái sử dụng chung bộ Summary + Glossary + Pronoun Rules.
