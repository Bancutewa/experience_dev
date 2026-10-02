# Nghiên cứu: xưng hô sai giới tính nhân vật khi dịch

> Ngày 2026-10-02. **Chỉ là nghiên cứu, chưa sửa code.** Chờ user chọn hướng.
> Liên quan: [P04b](P04b-be-chot-xung-ho.md) (chốt danh xưng theo phong cách). P04b lo chuyện *nhất quán*, file này lo chuyện *đúng người, đúng giới tính*.

## Bối cảnh

- Video: `C:\Users\trann_578w\Videos\daitunhanxung.mp4` (173s, phim ngắn tiếng Trung, 99 câu).
- Transcript: `Downloads\transcript_output (2).json`. Bản dịch lỗi: `Downloads\translate_output (1).json`.
- User báo: chủ quán là phụ nữ nhưng bản dịch gọi "ông chủ".


Lỗi xưng hô gồm 3 bài toán con

1. Nhân vật là ai: giới tính, tuổi, quan hệ.
2. Ai nói câu nào, và nói với ai. Tiếng Việt chọn đại từ theo cả người nói lẫn người nghe.
3. Bước dịch dùng hai thông tin trên.

## Kiểm tra video: user đúng

Xem khung hình cách 6s một lần:
- **Chủ quán: nữ**, tóc dài; lúc đầu mặc áo sọc, sau mặc sơ mi trắng và tạp dề. Cô là người đưa đồ ăn cho shipper (12–16s).
- **Chồng chủ quán: nam**, áo đen.
- **Shipper: nam trẻ**, áo vàng.

Ba kiểu lỗi trong bản dịch:

| Câu | Gốc | Dịch | Đúng ra |
|---|---|---|---|
| #1, #27 | 老板 | ông chủ | chị chủ / bà chủ |
| #8 (chủ quán nói với shipper) | 我这有份菜 你拿去吃 | **anh** có đĩa… | **chị** có đĩa… |
| #15 | 我给他了 | anh đưa cho **cô ấy** | em đưa cho **cậu ấy** |
| #49–54, #68 | 卖给她 / 她一个外卖员 | cô ấy | cậu ấy (shipper là nam) |

## Nguyên nhân

1. **Dịch chỉ dựa vào chữ.** `extract_global_context` và `build_translation_messages` chỉ nhận transcript. Trường `speaker` trống ở mọi câu, nên không biết ai đang nói, cũng không biết người đó là nam hay nữ.
2. **Tiếng Trung không cho biết giới tính:**
   - 老板 dùng cho cả nam lẫn nữ, model mặc định chọn "ông chủ".
   - 他/她 đều đọc "tā", nên ASR chỉ đoán chữ. Transcript ghi "**她**一个外卖员" cho shipper nam, tức là **lỗi đã có từ transcript**.
3. **Có manh mối nhưng không được dùng.** Câu #33 có 老板娘, câu #12 có 媳妇. Nhưng prompt trích context chỉ nói chung chung "nêu rõ cách xưng hô".

### Lịch sử: dự án từng có diarization

- BE-050 (`4ae616b1`) từng phân biệt người nói bằng pyannote, gắn nhãn `SPEAKER_00`, `SPEAKER_01`…; FE-024 hiển thị badge người nói.
- Commit `49d0103a` ("Main no models") xóa `pipeline/diarization.py`. Từ đó `_maybe_diarize` chỉ còn báo `legacy_workflow_unavailable`.
- Kể cả lúc còn chạy, nó chỉ nhận ra "người số mấy", **không biết nam hay nữ**.
- faster-whisper (`pipeline/transcriber.py`) chỉ trả về chữ và mốc thời gian, không có thông tin người nói.

## Thử nghiệm 1: đoán giới tính bằng cao độ giọng ❌

**Cách làm:**
- Dùng demucs (`htdemucs`) tách giọng nói khỏi nhạc nền.
- Đo F0 (cao độ cơ bản) bằng autocorrelation, lấy trung vị của từng câu.
- Ngưỡng: trên 165 Hz thì coi là nữ.

| Người nói (theo hình) | F0 đo được | Kết luận theo ngưỡng |
|---|---|---|
| Chồng (#16, #36, #37) | 89–96 Hz | nam ✅ |
| Chủ quán (#39, #40) | 250–281 Hz | nữ ✅ |
| **Shipper nam** (#1, #3, #29, #33, #72) | **222–288 Hz** | **nữ ❌** |

**Kết luận:** shipper là nam trẻ nói giọng cao, hào hứng (phim ngắn hay lồng tiếng cường điệu), nên cao độ rơi vào vùng giọng nữ. Chỉ dựa vào cao độ thì sai đúng nhân vật quan trọng nhất của video này.

## Thử nghiệm 2: người dùng nhập "Ghi chú nhân vật" ⚠️ được một phần

**Cách làm:**
- Script nháp, không sửa code: patch `build_translation_messages` để chèn ghi chú vào đầu `[GLOBAL CONTEXT]`, ghi rõ là "ưu tiên cao nhất".
- Chạy `translate_segments` thật với Gemini `gemini-3.5-flash-lite`, 99 câu, 3 batch.
- Lúc chạy, `extract_global_context` chưa nhận `translate_style`, tức là bản trước P04b.

Ghi chú đã nhập (đóng vai người dùng):
> Chủ quán: NỮ ~28t (người được gọi 老板). Chồng: nam ~35t. Shipper chính: NAM trẻ ~20t.
> Shipper gọi chủ quán "chị chủ/chị", xưng "em"; chủ quán xưng "chị" gọi shipper "em"; chồng xưng "anh" gọi shipper "em"; vợ chồng xưng anh–em.
> 他/她 nói về shipper thì dịch "cậu ấy". Cuối video nhóm shipper khác gọi vợ chồng là "anh chị".

Kết quả: `Downloads\translate_output_ghichu.txt` (dạng gốc | dịch), `Downloads\translate_output_ghichu.json`.

**Đã sửa được:**

| # | Trước | Sau |
|---|---|---|
| 1 | ông chủ đây là đồ giao… | **chị chủ** đơn này số mấy thế |
| 3, 29 | lấy cho **tôi**… / **tôi** đến ăn cơm | lấy cho **em**… / **em** đến để ăn cơm |
| 8 | **anh** có đĩa thức ăn… | **chị** có phần thức ăn này… |
| 15 | **anh** đưa cho **cô ấy** rồi | **em** đưa cho **cậu ấy** rồi |
| 27 | ông chủ | **chị chủ** ơi |
| 42 | **anh** làm cho em một đĩa | **chị** làm cho em một đĩa |

**Vẫn sai:**
1. **#48–54, #68 vẫn là "cô ấy"**, dù ghi chú đã dặn rõ. Model bám theo chữ 她 trong transcript.
2. **Không biết câu nào ai nói,** nên dùng đúng bộ xưng hô nhưng gán sai người:
   - #47 "là **chị** tự nguyện đưa…": vợ nói với chồng, phải là "em".
   - #44 "**tôi** đúng là làm ơn mắc oán": hai vợ chồng nói với nhau mà xưng "tôi".
3. **Đoạn cuối không đồng nhất:**
   - #77 chủ quán nói với nhóm shipper trẻ "tặng **các anh chị**", phải là "các em".
   - #82 shipper nói "tụi **tôi**", nhưng #89 lại "tụi **em**".
4. **Tone tự trích vẫn ngược với ghi chú:** "tôi/mình – bạn/cô ấy (giữa chủ quán và nhân viên giao hàng)". Ghi chú mới chỉ vào bước dịch, chưa vào bước trích context, nên hai chỉ dẫn đánh nhau.
5. **Lỗi ASR không sửa được** (#86, #96 chữ sai), bản dịch sai theo.

**Kết luận:** ghi chú nhân vật giải quyết được câu hỏi "nhân vật là ai". Câu hỏi "**ai nói câu nào, với ai**" thì không, mà phần lớn lỗi còn lại nằm ở đó.

## Bài toán gồm 3 phần

1. **Nhân vật là ai:** giới tính, tuổi, quan hệ ("bảng nhân vật").
2. **Ai nói câu nào, và nói với ai.** Tiếng Việt chọn đại từ theo cả người nói lẫn người nghe. "老板 → chị chủ" phụ thuộc vào **người nghe**.
3. **Bước dịch dùng 1 và 2.**

## Nghiên cứu bên ngoài

### Hướng 1: model đa phương thức xem video (khuyên dùng)

- **FunCineForge** (Alibaba, dữ liệu lồng tiếng phim):
  - Gemini-2.5-Pro nhận giọng đã tách, transcript ASR và kết quả diarization; suy ra số người nói, giới tính, độ tuổi, chất giọng của từng nhân vật, và sửa luôn lỗi chữ của ASR.
  - Nhãn không chắc thì để "Unknown".
  - Kết quả Gemini lệch với model chuyên dụng thì bỏ mẫu đó.
- **Visually-Guided Subtitle Translation** (2026):
  - Lấy khung 1 fps; FastVLM-0.5B mô tả, Llama 3.1 tóm thành `[SETTING] [GENDER] [RELATION] [HONORIFIC] [SUMMARY]` rồi chèn trước câu nguồn trong prompt dịch.
  - **Tóm tắt thô theo thuộc tính ổn định hơn mô tả chi tiết từng khung**, vì mô tả chi tiết dễ lệch thời gian và làm bản dịch tệ hơn baseline.
- **Oxford VGG**, character-aware subtitling:
  - Dùng audio-visual sync tìm khuôn mặt đang nói để gán người nói.
  - Câu ngắn thì kết hợp voice embedding cục bộ với LLM suy luận từ lời thoại.
- **Gemini video** (tài liệu Google, bài Google Cloud): nhận diện người nói bằng cả giọng lẫn hình trong một lần gọi.

**Áp vào dự án:**
- Local đang dùng `LOCALIZATION_PROVIDER=gemini` (`gemini-3.5-flash-lite`), nên đã có key.
- Gemini mặc định lấy 1 fps cùng âm thanh, khoảng 100 token/giây ở độ phân giải thấp (khoảng 300 token/giây ở độ phân giải cao).
- Flash-Lite giá $0.30 cho 1 triệu token (gồm cả text, ảnh, video, audio). Video 3 phút khoảng 17–50 nghìn token, tức **chưa tới 0,02 USD**.
- **Không bắt Gemini tự chép lại lời thoại.** Gửi kèm danh sách câu đã có (`id`, `start`, `end`, `text`) và yêu cầu trả về:
  - bảng nhân vật: tên/vai, giới tính, tuổi ước lượng, quan hệ, cách xưng hô từng cặp;
  - với mỗi `id`: `speaker`, `addressee`, và 他/她 trong câu chỉ ai; không chắc thì `unknown`.

  Nhờ vậy mốc thời gian và transcript giữ nguyên.
- Phải gọi API gốc `generateContent` với video (File API, hoặc inline nếu dưới 100MB; video này 22MB). `gemini.py` đang dùng endpoint tương thích OpenAI: endpoint đó chắc chắn nhận ảnh và audio, còn video thì tài liệu không nói rõ.
- **Rủi ro:**
  - Mốc thời gian của Gemini chỉ chính xác khoảng 1s, nên các câu nói nối nhau nhanh có thể bị gán nhầm.
  - Model có thể bịa.
  - Phải **gửi video lên Google**.
  - → Cần bước cho người dùng xem lại và sửa.

### Hướng 2: pipeline âm thanh (diarization + giới tính theo giọng)

- **Diarization:**
  - pyannote 4.0 / community-1: thư viện vẫn còn trong venv.
  - CAM++ của FunASR: 7,2 triệu tham số, chạy thời gian thực trên CPU, hợp tiếng Trung.
- **Giới tính:** `audeering/wav2vec2-large-robust-24-ft-age-gender` đạt độ chính xác giới tính ≥91%. Nhưng license **CC BY-NC-SA, cấm dùng thương mại**, nên dự án (có ví Credit) không dùng được. ViDove cũng cùng license đó.
- **DiarizationLM** (Google): dùng LLM sửa nhãn người nói từ lời thoại, nhưng vẫn cần bước âm thanh làm đầu vào.
- **Hạn chế:**
  - Chỉ biết **người nói**, không biết **người nghe**.
  - Giọng lồng tiếng cao vẫn có thể bị nhận nhầm (xem thử nghiệm 1).
  - Phải thêm model chạy trên worker (Main không chạy model).
- → Tốn công hơn Hướng 1 mà vẫn thiếu thông tin người nghe. Chỉ đáng làm nếu không muốn gửi video ra ngoài.

### Hướng 3: chỉ sửa prompt và bước dịch (rẻ, nên làm dù chọn hướng nào)

1. **Gắn nhãn vào từng câu khi dịch:** gửi `{"id","text","speaker":"Chủ quán (nữ)","to":"Shipper (nam trẻ)"}`. Nghiên cứu kính ngữ tiếng Nhật (WMT25) và tiếng Hàn đều cho thấy thẻ người nói/lượt nói giúp dịch đúng cách xưng hô.
2. **Bước trích context trả bảng nhân vật** thay cho câu chung chung. Ghi chú của người dùng phải vào **cả bước trích context** lẫn bước dịch (thử nghiệm 2 cho thấy hai bước mâu thuẫn).
3. **Thêm quy tắc vào prompt:**
   - 他/她/它 là chữ do ASR đoán, không dùng để xác định giới tính.
   - 老板 không cho biết giới tính.
   - Tin các từ như 老板娘 / 媳妇 / 老公 / 哥 / 姐.
4. Không có video model thì để LLM tự đoán người nói từ lời thoại, như cách bài Oxford làm với câu ngắn. Độ tin cậy thấp hơn.

Lưu ý khi đụng P04b: đã quyết định không đổi `tone_and_pronouns` sang JSON có cấu trúc. Nếu chọn Hướng 3.2 thì phải mở lại quyết định đó, hoặc thêm một trường riêng (vd `characters`) để không phải sửa `studio_shorten`.

## Đề xuất kết hợp

1. Có transcript → **Gemini xem video** (Hướng 1) → bảng nhân vật và speaker/addressee cho từng câu. Tiện thì sửa luôn lỗi ASR như 外卼员 → 外卖员, 房秤 → 房租.
2. **Studio hiển thị để người dùng sửa:**
   - Bảng nhân vật: chính là ô "Ghi chú nhân vật", nhưng được điền sẵn.
   - Nhãn người nói cho từng câu (làm theo mẫu badge FE-024 cũ).
3. **Bước dịch dùng bảng nhân vật và nhãn từng câu** (Hướng 3.1–3.3).
4. Gemini lỗi hoặc không có video → dùng Hướng 3 chỉ dựa trên chữ, cộng ghi chú người dùng tự nhập.

## Bước tiếp (chờ user)

- [ ] **Thử Hướng 1 trên video này** bằng script nháp: gửi video và 99 câu cho Gemini, xem có nhận đúng shipper giọng cao và các câu #44–54 không, rồi dịch lại với nhãn để so với hai bản trước. **Cần user đồng ý gửi video lên Google.**
- [ ] Chọn hướng làm thật: chỉ Hướng 3 / Hướng 3 + ô ghi chú / Hướng 1 + 3 (đề xuất).

## Nguồn

- [Character-aware audio-visual subtitling in context (Oxford VGG)](https://arxiv.org/pdf/2410.11068)
- [Towards Visually-Guided Movie Subtitle Translation for Indic Languages](https://arxiv.org/pdf/2605.11993)
- [FunCineForge: dataset toolkit for movie dubbing](https://arxiv.org/pdf/2601.14777)
- [ViDove: multimodal translation agent](https://arxiv.org/pdf/2507.07306)
- [MLLM-Enabled Video Translation: A Role-Oriented Survey](https://arxiv.org/html/2604.11283)
- [Unlocking Multimodal Video Transcription with Gemini](https://towardsdatascience.com/unlocking-multimodal-video-transcription-with-gemini/)
- [Gemini API — Video understanding](https://ai.google.dev/gemini-api/docs/video-understanding)
- [Gemini API — Pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [Gemini API — OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai)
- [audeering wav2vec2 age-gender (CC BY-NC-SA)](https://huggingface.co/audeering/wav2vec2-large-robust-24-ft-age-gender)
- [FunASR models (CAM++)](https://www.funasr.com/en/models.html)
- [3D-Speaker-Toolkit (multimodal diarization)](https://arxiv.org/pdf/2403.19971)
- [pyannote-audio](https://github.com/pyannote/pyannote-audio)
- [DiarizationLM](https://arxiv.org/abs/2401.03506)
- [Character-Aware English-to-Japanese Translation (WMT25)](https://aclanthology.org/anthology-files/pdf/wmt/2025.wmt-1.10.pdf)
- [Context-Aware NMT for Korean Honorific Expressions](https://www.mdpi.com/2079-9292/10/13/1589)
- [Pronouns in Vietnamese (Wikipedia)](https://en.wikipedia.org/wiki/Pronouns_in_Vietnamese)
