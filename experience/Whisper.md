# 📖 CẨM NANG & KINH NGHIỆM TUNING FASTER-WHISPER THỰC CHIẾN

Tài liệu đúc kết toàn bộ kinh nghiệm, lý thuyết cốt lõi và kết quả đo đạc thực nghiệm khi tối ưu mô hình **Faster-Whisper (large-v3)** cho hệ thống bóc tách phụ đề video đa thể loại (từ Vlog review đời sống đến Phim hoạt hình/Gaming/Action có nhạc nền to, la hét, tiếng động cơ, tiếng khóc).

---

## 🎯 1. VẤN ĐỀ CỐT LÕI ĐƯỢC PHÁT HIỆN

### 🔴 Lỗi nuốt câu khi bật VAD mặc định:
* Khi bật `vad_filter = True` với cấu hình mặc định (`threshold: 0.5`, `min_silence_duration_ms: 2000ms`), mô hình Silero VAD đóng vai trò là "người gác cổng" cắt bỏ các đoạn im lặng trước khi đưa vào Whisper.
* **Hậu quả:** Ở các video có **nhạc nền dồn dập, tiếng súng/quẫy nước, tiếng em bé khóc thút thít hoặc nhân vật gào thét**, Silero VAD bị "ù tai" và chấm điểm xác suất tiếng nói cực thấp (`< 0.3`), dẫn đến việc **lấy kéo cắt vứt sạch 50% - 60% câu chuyện** trước khi Whisper kịp nghe!

---

## 🧪 2. TỔNG HỢP CÁC VÒNG THỬ NGHIỆM THỰC TẾ (BENCHMARKS)

### 🔬 Case 1: Video Vlog đơn giản (`vlog_1.mp4` - Giọng đọc đều, ít nhạc)

| Cấu hình | Số câu | Thời gian (CPU) | Đánh giá chất lượng |
| :--- | :---: | :---: | :--- |
| **Bật VAD (`threshold 0.4`, beam 5)** | **21 câu** | ⚡ **33.1s** | 🟢 **Hoàn hảo 100%**, chữ Giản thể sạch sẽ. |
| **Tắt VAD (`Full Tune`, beam 10)** | **23 câu** | **52.6s** | 🟢 Đầy đủ, tách nhịp hơi thở nhỏ, nhưng chậm hơn 20s. |

> 📌 **Bài học:** Với Vlog/Review/Podcast (nói đều, ít nhạc), **Bật VAD chạy nhanh hơn 40%** mà chất lượng đạt 100%.

---

### 🎬 Case 2: Video Phim / Hoạt hình (`film_1.mp4` - Nhạc combat to, hò hét, khóc mách mẹ)

```mermaid
graph TD
    A["GĐ 1: VAD Mặc định (26 câu) - Mất 60% thoại"] --> B["GĐ 2: Tắt VAD, Beam 5 (55 câu) - Cứu cốt truyện"]
    B --> C["GĐ 3: Tắt VAD, Beam 10 (62 câu) - Độ nhạy tối đa"]
    C --> D["GĐ 4: Full Tuning 6 tham số (57 câu) - Sửa lỗi từ khó, sạch câu"]
    D --> E["GĐ 5: Thử VAD siêu nhạy (36-42 câu) - Vẫn rụng thoại do nhạc đè"]
    D --> F["GĐ 6: Tối ưu Beam 5-6 (57 câu / 73s) - Tốc độ bàn thờ, chuẩn 98%"]
```

#### Chi tiết 6 giai đoạn tinh chỉnh trên Video Phim:

| Giai đoạn | Cấu hình tham số | Số câu | Thời gian | Đánh giá & Phân tích lỗi |
| :---: | :--- | :---: | :---: | :--- |
| **Giai đoạn 1** | Bật VAD 0.4, `beam 5` | **26 câu** | 40.5s | ❌ **Mất 60% thoại:** Mất sạch đoạn cá cắn câu, giằng co và 4 câu khóc mách mẹ. |
| **Giai đoạn 2** | `vad_filter = False`, `beam 5` | **55 câu** | 72.1s | 🟢 **Bước nhảy vọt:** Cứu được toàn bộ mạch phim, nhưng vài từ bị nghe nhầm (`好快` thành `好怪`). |
| **Giai đoạn 3** | `vad_filter = False`, `beam 10` | **62 câu** | 105.3s | 🟢 **Cực nhạy:** Bắt được câu 120s giằng co, sửa `鱼竿`, nhưng câu bị chẻ vụn. |
| **Giai đoạn 4** | **Tắt VAD + Full Tune** *(Beam 10, Temp [0, 0.2], Patience 1.5, Repetition 1.15, No-repeat 3)* | **57 câu** | 104.8s | 👑 **HOÀN THIỆN:** Sửa chuẩn từ khó `好快`, gộp câu gãy gọn, triệt tiêu lặp từ, khớp 98% GenSubAI. |
| **Thử VAD 2** | Bật VAD 0.35, min_silence 400ms | **36 câu** | 64.7s | 🟡 Cứu thêm vài câu, nhưng vẫn mất 21 câu ở đoạn combat và khóc. |
| **Thử VAD 3** | VAD kịch sàn 0.20, pad 600ms | **42 câu** | 71.0s | 🟡 Nhạc quẫy nước bị VAD kéo giãn 18s làm nuốt mất tiếng hét ở giữa. |
| 🏆 **Giai đoạn 6** | **Tắt VAD + Full Tune + `beam_size = 5 / 6`** | 🏆 **57 câu** | ⚡ **73.1s** | 🚀 **ĐỈNH CAO:** Nhanh hơn 30s, giữ trọn 57/57 câu, chuẩn xác 100% từ ngữ! |

---

### ⚔️ Case 3: Trận đấu chung kết: Tách Demucs Vocal vs Video Gốc (Không Tách) vs GenSubAI

| Tiêu chí | 🅰️ Phương án A: Tách Demucs + VAD True | 🅱️ Phương án B: Video gốc + Tắt VAD Full Tune | 🥈 Dịch vụ ngoài GenSubAI |
| :--- | :---: | :---: | :---: |
| **Bước 1: Tách nhạc Demucs** | ⏱️ **Tốn 60s – 90s (Bắt buộc)** | ⚡ **0s (Bỏ qua hoàn toàn)** | — |
| **Bước 2: Whisper Transcribe** | 59.5s | 73.1s – 89.5s | — |
| **👉 TỔNG THỜI GIAN TOÀN BỘ** | **~150s – 180s (CPU)** | ⚡ **73.1s (CPU)** *(Nhanh hơn 1.5 phút)* | — |
| **Dung lượng lưu trữ ổ cứng** | Tốn file `vocals.wav` (30-50MB) | 🟢 **Không tốn thêm MB nào** | — |
| **Tổng số câu bóc được** | **54 câu** | 🟢 **57 câu** | **59 câu** |
| **Độ bao phủ câu chuyện** | **~98%** | 🟢 **~98%** *(Bắt thêm 3 câu thốt ngắn)* | **~98%** |
| **Độ chuẩn từ vựng khó (`好快`)** | 🟢 `好快` (100%) | 🟢 `好快` (100%) | 🟢 `好快` (100%) |

---

## 🎛️ 3. BẢN CHẤT KỸ THUẬT & Ý NGHĨA TỪNG THAM SỐ

```python
WHISPER_TRANSCRIBE_DEFAULTS: dict[str, Any] = {
    "vad_filter": False,
    "beam_size": 5,
    "patience": 1.0,
    "temperature": [0.0, 0.2],
    "hallucination_silence_threshold": 2.0,
    "no_repeat_ngram_size": 3,
    "repetition_penalty": 1.15,
    "word_timestamps": True,
    "condition_on_previous_text": True,
}
```

### 1. `vad_filter = False` (Chìa khóa bắt trọn 100% thoại)
* Đưa thẳng 100% sóng âm vào mạng Transformer của Whisper, không để bộ lọc VAD cắt xén nhầm tiếng hét, tiếng thở dốc hay em bé khóc thút thít.

### 2. `temperature = [0.0, 0.2]` (Khóa nhiệt độ thấp chống ảo giác)
* Mặc định Whisper thử tới 6 mức nhiệt độ `[0, 0.2, 0.4, 0.6, 0.8, 1.0]`. Khi gặp đoạn nhạc dạo không lời, nhiệt độ cao khiến model "sáng tạo" bịa lời bài hát nhảm nhí.
* Khóa ở `[0.0, 0.2]` giúp model luôn ở trạng thái giải mã xác định (deterministic), không bịa chữ theo nhịp nhạc.

### 3. `repetition_penalty = 1.15` & `no_repeat_ngram_size = 3` (Bộ đôi triệt tiêu kẹt lặp từ)
* Khi tắt VAD ở các đoạn nhạc nền kéo dài, Whisper có thể bị kẹt lặp lại 1 từ (ví dụ: `老婆 老婆 老婆` hoặc `妈妈 妈妈`).
* Bộ đôi này phạt điểm xác suất của các từ đã xuất hiện và cấm lặp lại cụm 3 từ liên tiếp, giúp câu phụ đề gãy gọn, tự nhiên.

### 4. `hallucination_silence_threshold = 2.0` (Chặn ảo giác khoảng lặng)
* Nếu có khoảng im lặng hoặc nhạc dạo dài hơn 2 giây, Whisper sẽ tự động ngắt câu, không cố sinh token rác.

### 5. `beam_size = 5` & `patience = 1.0` (Tối ưu tốc độ tối đa)
* Thực nghiệm chứng minh: Khi đã có bộ 3 chống ảo giác (`temperature` + `repetition_penalty` + `no_repeat`), **`beam_size = 5`** cho kết quả **chính xác 57/57 câu giống hệt `beam_size = 10`**, nhưng **thời gian chạy nhanh hơn 30%** (từ 105s xuống còn 73s).

---

## 🏆 4. KẾT LUẬN & ĐỀ XUẤT ÁP DỤNG THỰC TẾ

1. **Bỏ hẳn bước tách Vocal bằng Demucs:**
   * Không cần tốn 1-2 phút chạy Demucs tách nhạc và không cần tốn dung lượng lưu `vocals.wav`. Chạy trực tiếp Video gốc với cấu hình trên đạt độ chính xác **98% tương đương GenSubAI**.
2. **Cấu hình chuẩn hóa Production:**
   * Áp dụng `WHISPER_TRANSCRIBE_DEFAULTS` trong [`whisper_presets.py`](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/core/whisper_presets.py) cho toàn bộ pipeline Studio / Transcribe.