# Day 10 — High-Quality Localization & Transcription Engine

Cấu hình Whisper Language/Initial Prompt + LLM 2-Pass Context-Aware Translation với Batch Size 50 câu.

## Documents

| File | Nội dung |
|---|---|
| [Day_10.md](./Day_10.md) | Kiến trúc chi tiết, Whisper Config, LLM 2-Pass Pipeline, Batch Size 50, QA plan |
| [TASKS.md](./TASKS.md) | Checklist công việc từng task (10.1 – 10.5) |

## Key Enhancements

- **Whisper**: Thêm file config ngôn ngữ + `initial_prompt` chuẩn (Trung, Anh, Việt...), truyền payload xuống backend `faster_whisper` (fallback auto-detect).
- **LLM Translate Pass 1**: Phân tích 100% transcript thô → trích xuất Summary, Glossary (tên riêng/tên món ăn), Tone & Pronouns (xưng hô).
- **LLM Translate Pass 2**: Dịch theo Batch **50 câu** (tăng tốc độ, giảm số lần call API), đính kèm Summary + Glossary + 5 câu Batch trước.

## Skills Applied

- `@ponytail`: Đơn giản tối đa, không đẻ thêm DB table mới, dùng Python stdlib & dictionary config, slice array đơn giản.
- `@karpathy-guidelines`: Sửa đúng vị trí, kiểm thử rõ ràng với unit test, không refactor lan sang các module khác.
