## 1. Nhóm điều khiển ngôn ngữ & tác vụ

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `language` | `None` (tự nhận diện) | Chỉ định ngôn ngữ audio (vd `"vi"`, `"en"`). Nếu để trống, Whisper sẽ nghe 30 giây đầu để đoán ngôn ngữ — vừa tốn thời gian vừa có thể đoán sai với audio ngắn/nhiều tạp âm. Nên set cứng nếu bạn biết trước ngôn ngữ. |
| `task` | `"transcribe"` | `"transcribe"` = giữ nguyên ngôn ngữ gốc; `"translate"` = dịch thẳng sang tiếng Anh. |
| `multilingual` | `False` | Nếu `True`, mô hình nhận diện lại ngôn ngữ cho **từng đoạn** thay vì chỉ 1 lần đầu — hữu ích khi video có nhiều ngôn ngữ xen kẽ. |
| `language_detection_threshold` | `0.5` | Ngưỡng xác suất để chấp nhận ngôn ngữ đã đoán. |
| `language_detection_segments` | `1` | Số đoạn audio dùng để đoán ngôn ngữ — tăng lên giúp đoán chính xác hơn với audio nhiễu. |

## 2. Nhóm chất lượng giải mã (decoding)

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `beam_size` | `5` | Số nhánh tìm kiếm song song khi sinh văn bản. Tăng → chính xác hơn nhưng **chậm hơn** đáng kể. Giảm về 1 = greedy decoding, nhanh nhất nhưng dễ sai. |
| `best_of` | `5` | Chỉ áp dụng khi lấy mẫu ngẫu nhiên (temperature > 0): số ứng viên sinh ra để chọn cái tốt nhất. |
| `patience` | `1` | Hệ số "kiên nhẫn" của beam search — cao hơn thì tìm kỹ hơn, chậm hơn. |
| `length_penalty` | `1` | Phạt/thưởng theo độ dài câu sinh ra, ảnh hưởng câu dài hay ngắn được ưu tiên. |
| `repetition_penalty` | `1` | >1 sẽ phạt các token đã lặp lại → giảm hiện tượng lặp từ/lặp câu. |
| `no_repeat_ngram_size` | `0` (tắt) | Cấm lặp lại cụm n-gram có kích thước này — hữu ích để chặn vòng lặp bị "kẹt". |
| `temperature` | `[0, 0.2, 0.4, 0.6, 0.8, 1.0]` | Độ "sáng tạo" khi sinh từ. Whisper thử temperature=0 trước (chính xác nhất, xác định); nếu thất bại (theo ngưỡng bên dưới) sẽ tăng dần temperature để random hơn, tránh bị kẹt. |

## 3. Nhóm phát hiện lỗi / đoạn im lặng (fallback)

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `compression_ratio_threshold` | `2.4` | Nếu tỉ lệ nén văn bản (gzip) vượt ngưỡng này → coi là bị lặp/hỏng, thử lại với temperature cao hơn. |
| `log_prob_threshold` | `-1.0` | Nếu xác suất trung bình các token quá thấp (dưới ngưỡng) → coi là kết quả kém, thử lại. |
| `no_speech_threshold` | `0.6` | Nếu xác suất "không có tiếng nói" cao hơn ngưỡng này **và** log_prob thấp → coi đoạn đó là im lặng, bỏ qua text. |
| `condition_on_previous_text` | `True` | Có dùng văn bản đoạn trước làm ngữ cảnh (prompt) cho đoạn sau không. Bật → mạch lạc hơn nhưng dễ bị "kẹt lặp lỗi" nếu 1 đoạn sai; tắt → từng đoạn độc lập, an toàn hơn với audio dài nhưng có thể mất mạch văn cảnh. |
| `prompt_reset_on_temperature` | `0.5` | Nếu phải fallback với temperature cao hơn ngưỡng này thì reset prompt ngữ cảnh (chỉ có tác dụng khi `condition_on_previous_text=True`). |

## 4. Nhóm VAD (lọc khoảng lặng) — rất quan trọng cho video

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `vad_filter` | `False` | Bật Silero VAD để **cắt bỏ các đoạn im lặng** trước khi đưa vào model → giảm hallucination (model "bịa" chữ ở đoạn không có tiếng nói), giảm thời gian xử lý. Rất nên bật với video thực tế có nhạc nền/khoảng lặng. |
| `vad_parameters` | `None` | Dict tùy chỉnh VAD, ví dụ `min_silence_duration_ms` (im lặng bao lâu mới bị cắt, mặc định ~2000ms khi dùng README, nhưng code default class VadOptions khác), `speech_pad_ms` (đệm thêm quanh tiếng nói để không cắt mất đầu/cuối từ), `max_speech_duration_s`. |
| `clip_timestamps` | `"0"` | Tự chỉ định thủ công các khoảng start,end (giây) cần xử lý, bỏ qua VAD. Dùng khi bạn đã biết trước đoạn nào có lời thoại. |

## 5. Nhóm timestamp & từ

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `word_timestamps` | `False` | Bật để lấy timestamp **từng từ** (dùng cross-attention + dynamic time warping) thay vì chỉ theo câu/đoạn — cần cho phụ đề chính xác kiểu karaoke. Chậm hơn khi bật. |
| `without_timestamps` | `False` | Nếu `True`, chỉ sinh text, bỏ timestamp hoàn toàn (nhanh hơn). |
| `max_initial_timestamp` | `1.0` | Giới hạn timestamp bắt đầu tối đa cho token đầu tiên. |
| `prepend_punctuations` / `append_punctuations` | ký tự dấu câu mặc định | Khi `word_timestamps=True`, quy định các dấu câu này gộp vào từ trước/sau nó thay vì đứng riêng. |
| `hallucination_silence_threshold` | `None` | Khi bật `word_timestamps`, nếu phát hiện khoảng lặng dài hơn ngưỡng này kèm nghi ngờ hallucination thì bỏ qua đoạn đó. |

## 6. Nhóm gợi ý / ràng buộc nội dung

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `initial_prompt` | `None` | Văn bản mồi ban đầu để định hướng phong cách/thuật ngữ (vd tên riêng, thuật ngữ chuyên ngành) cho **toàn bộ** audio. |
| `prefix` | `None` | Bắt buộc đoạn đầu tiên bắt đầu bằng chuỗi này. |
| `hotwords` | `None` | Cụm từ gợi ý giúp model ưu tiên nhận đúng (vd tên người, thương hiệu) — không có tác dụng nếu đã dùng `prefix`. |
| `suppress_tokens` | `[-1]` | Danh sách token ID bị cấm sinh ra; `-1` = dùng tập ký hiệu phi lời nói mặc định (emoji, ký tự lạ...). |
| `suppress_blank` | `True` | Cấm sinh output rỗng ở đầu quá trình sample. |

## 7. Nhóm hiệu năng / tài nguyên

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `chunk_length` | `None` (30s) | Độ dài mỗi đoạn audio đưa vào model (giây). |
| `max_new_tokens` | `None` | Giới hạn số token sinh ra mỗi đoạn — tránh model chạy quá dài. |
| `batch_size` (chỉ có ở `BatchedInferencePipeline`) | `8` | Số đoạn xử lý song song — tăng lên giúp nhanh hơn nhiều lần trên GPU nhưng tốn VRAM hơn. |
| `log_progress` | `False` | Hiện thanh tiến trình khi chạy. |

## Tham số của `vad_parameters` (khi `vad_filter=True`)

Cách dùng: `model.transcribe("audio.mp3", vad_filter=True, vad_parameters=dict(threshold=0.5, ...))`

| Tham số | Mặc định | Ảnh hưởng |
|---|---|---|
| `threshold` | `0.5` | Ngưỡng xác suất để coi 1 đoạn audio là **có tiếng nói**. VAD tính xác suất cho từng khung nhỏ; vượt ngưỡng này → coi là speech. **Tăng** (vd 0.6-0.7) → khắt khe hơn, giảm việc nhận nhầm tiếng ồn/nhạc thành lời nói, nhưng dễ bỏ sót giọng nói nhỏ. **Giảm** (vd 0.3) → bắt được nhiều tiếng nói hơn nhưng dễ lẫn tạp âm. |
| `neg_threshold` | `None` (tự tính ≈ threshold − 0.15) | Ngưỡng riêng cho việc xác định **kết thúc** câu nói (im lặng). Dưới ngưỡng này chắc chắn là im lặng; giữa `neg_threshold` và `threshold` thì tùy vào trạng thái trước đó (đang nói hay đang im) mà quyết định — cơ chế 2 ngưỡng này giúp tránh việc "chớp tắt" liên tục ở ranh giới câu nói/im lặng. |
| `min_speech_duration_ms` | `0`* | Đoạn tiếng nói phát hiện được mà **ngắn hơn** giá trị này sẽ bị loại bỏ (coi là nhiễu, tiếng cộc, ho...). Tăng lên giúp lọc bớt tạp âm ngắn nhưng có thể mất những từ ngắn thật sự là lời nói. *(Lưu ý: README/nhiều bản ghi cũ để mặc định 250ms, còn code hiện tại của class VadOptions để 0 — vì giá trị thực tế được set khi gọi `transcribe()` chứ không phải trong class.)* |
| `max_speech_duration_s` | `inf` | Giới hạn độ dài tối đa 1 đoạn tiếng nói liên tục. Nếu audio nói liên tục quá lâu không nghỉ, đoạn sẽ bị **cắt cưỡng bức** tại điểm im lặng gần nhất >100ms (hoặc cắt cứng nếu không tìm được điểm nghỉ) — quan trọng để tránh 1 segment quá dài khiến model dễ lạc hướng/hallucinate. |
| `min_silence_duration_ms` | `2000` | Khoảng lặng phải **dài hơn** giá trị này thì mới được coi là "hết câu" và tách đoạn. Đây là tham số hay chỉnh nhất: giảm xuống (vd 300-500ms) → tách câu nhạy hơn, phù hợp phụ đề cần timing sát; giữ mặc định 2000ms → gộp nhiều câu ngắn cách nhau bởi khoảng lặng nhỏ thành 1 đoạn dài. |
| `speech_pad_ms` | `400` | Đệm thêm (padding) vào **đầu và cuối** mỗi đoạn tiếng nói được phát hiện, để tránh cắt mất phần đầu/cuối của từ do VAD nhận diện hơi trễ/sớm. Tăng lên nếu thấy transcript bị mất chữ đầu/cuối câu. |
| `window_size_samples` | `1024` (không khuyến khích chỉnh) | Kích thước cửa sổ phân tích của model VAD mỗi lần — ảnh hưởng độ chi tiết vs tốc độ xử lý VAD, thường để mặc định. |

**Ghi nhớ nhanh khi transcript video thực tế:**
- Video có nhạc nền / tiếng ồn lẫn → tăng `threshold`.
- Phụ đề bị mất chữ đầu câu → tăng `speech_pad_ms`.
- Các câu ngắn bị gộp chung 1 đoạn dài → giảm `min_silence_duration_ms`.
- Bị dính tiếng ho/cộc thành 1 "câu" ngắn vô nghĩa → tăng `min_speech_duration_ms`.

Bạn hỏi tiếp phần nào cần rõ hơn nhé.