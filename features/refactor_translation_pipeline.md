# Kế hoạch Tái cấu trúc Translation Pipeline (Minimal Context Architecture)

## 1. Vấn đề hiện tại (The Problem)
Hiện tại, Pipeline dịch video (đặc biệt là node `script_rewriter.py`) đang ôm đồm quá nhiều nhiệm vụ trong một lần gọi LLM:
- **Xử lý đa mục tiêu**: Vừa dịch (Translate) + Vừa viết lại cho mượt (Rewrite) + Vừa cố gắng khớp thời lượng (Duration Adaptation) + Vừa gán nhãn QA.
- **Metadata dư thừa**: Gửi toàn bộ các con số `start`, `end`, `duration` vốn vô nghĩa với LLM ở bước dịch. Việc lặp lại `previous_text` và `next_text` cho từng câu cũng làm lãng phí token (vì bản thân mảng JSON đã cung cấp ngữ cảnh toàn cục - Window Context).
- **Hệ quả**:
  - Prompt phình to khổng lồ (5,000 - 8,000 tokens cho 1 video ngắn dưới 2 phút).
  - Tốn kém chi phí Input/Output tokens.
  - Tốc độ phản hồi cực chậm (thường mất 30-45 giây).
  - Dễ sinh lỗi đứt gãy response (Truncated output) khi file quá dài, LLM chạm giới hạn max tokens hoặc bị ngắt kết nối giữa chừng (như bài test 66 segments với Gemini 3.1 Pro).

## 2. Ý tưởng cốt lõi (The Concept)
Triết lý thiết kế (System Design) mới: **Tách bạch rạch ròi nhiệm vụ (Separation of Concerns)**.
1. **Node Translate (Chỉ Dịch thuật)**: LLM chỉ làm đúng 1 việc là dịch và viết lại sao cho tự nhiên theo văn cảnh. Cắt bỏ hoàn toàn biến số "thời gian" ra khỏi tư duy của LLM ở bước này.
2. **Node Duration Adapt (Khớp thời lượng)**: Phân quyền làm chủ thời gian cho **Backend**, không phải LLM. Backend tự sinh TTS, tự đo đạc độ dài audio. Nếu TTS sinh ra audio bị lố thời gian so với video gốc, backend mới "gõ đầu" LLM yêu cầu rút gọn đúng câu đó (dùng `duration_adapter.py`).

## 3. Giải pháp & Luồng kiến trúc mới (The Solution)

**Luồng dữ liệu (Data Flow) mới sẽ diễn ra như sau:**

1. **ASR trích xuất**: Data gốc có đầy đủ `start`, `end`, `duration`, `text`...
2. **Backend nén Payload (Minimal Payload)**: Backend chỉ lấy `id` và `text` đưa vào mảng JSON. 
   *(Ví dụ: `[{"id": 1, "text": "你好"}]`)*
3. **Gọi LLM Dịch thuật**: Gửi mảng rút gọn lên LLM. LLM tự đọc từ trên xuống dưới để nắm ngữ cảnh (Window Context).
4. **LLM trả về (Minimal Response)**: LLM chỉ trả về ID và bản dịch.
   *(Ví dụ: `[{"id": 1, "translated": "Xin chào"}]`)*
5. **Backend Merge (Khôi phục Metadata)**: Backend dùng `id` dò lại Object gốc và chèn `translated` vào. Lúc này, Object vừa có bản dịch tiếng Việt, vừa giữ nguyên 100% `start`, `end`, `duration` ban đầu.
6. **TTS sinh Audio**: Đưa bản dịch tiếng Việt qua AI sinh giọng đọc.
7. **Kiểm soát thời lượng (Duration Controller)**:
   - Backend đo thời lượng file Audio mới sinh ra (`measured_duration`).
   - Nếu `measured_duration` > `target_duration` (thời lượng cho phép) -> Gọi `duration_adapter.py` ép LLM gọt bớt chữ riêng câu đó -> Sinh lại Audio.
   - Nếu hợp lý -> Đi tiếp.

## 4. Kế hoạch Triển khai (Implementation Steps)

### Bước 1: Refactor Payload & Prompt trong `script_rewriter.py` (hoặc `localization_translate.py`)
- Xóa bỏ việc tính toán và truyền `start_seconds`, `end_seconds`, `duration_seconds`, `previous_text`, `next_text` trong hàm sinh user prompt (ví dụ: `_build_user_prompt`).
- Tối ưu lại System Prompt: Yêu cầu LLM dịch mượt mà, dựa trên ngữ cảnh toàn bài (do các câu đã được sắp xếp theo trình tự thời gian).
- Chỉnh sửa Schema JSON trả về: Chỉ yêu cầu `[{"id": 1, "subtitle_text": "bản dịch", "delivery": null}]`. Xóa bỏ các cờ (flags) dư thừa nếu không bắt buộc.

### Bước 2: Cập nhật hàm Map/Merge kết quả (Backend Merge)
- Trong logic xử lý sau khi nhận response từ AI (hàm `_call_rewrite_batch` hoặc tương tự), đảm bảo việc map `subtitle_text` vào đúng segment thông qua thuộc tính `id`.
- Tránh ghi đè các trường thời gian của object `ScriptSegment` / `TranslatedSegment`.

### Bước 3: Rà soát tích hợp `duration_adapter.py`
- Kiểm tra luồng TTS (Text-to-Speech) và Pipeline. Đảm bảo bước **Duration Adaptation** (đo thời lượng và gọi `shorten_segment`) đang được kích hoạt đúng lúc đúng chỗ như kỳ vọng của kiến trúc hai pha.

### Bước 4: Kiểm thử và Đo lường (Test & Verify)
- Chạy Pipeline hoàn chỉnh trên 2 video mẫu (tương đương 2 file transcript đã test).
- **Mục tiêu kỳ vọng**: 
  - API call latency giảm xuống < 10-15s (đối với Flash).
  - Tỷ lệ lỗi sinh JSON / đứt gãy response giảm xuống 0%.
  - Chất lượng bản dịch không đổi hoặc tốt hơn (do LLM không bị phân tâm).
  - Các Subtitle vẫn khớp chính xác thời gian trên Video Player.
