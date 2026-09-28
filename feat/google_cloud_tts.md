claude --resume 8c983c6f-5660-4acf-b3e7-ee404da63cd8
# Plan: tích hợp Google Cloud Text-to-Speech

> Trạng thái: **PLAN, chưa code provider**. Viết 2026-09-24. Mọi link đã kiểm tra còn sống (HTTP 200) ngày 2026-09-24.
> Docs gốc: [Cloud TTS docs](https://docs.cloud.google.com/text-to-speech/docs)
> Code tham chiếu: `backend/app/pipeline/tts_providers/{vbee,vibi,edge}.py`, `backend/app/services/tts_services/engines/adapter.py`

**Quy ước nguồn**, đặt ngay cạnh mỗi thông tin:
- 📄 = docs chính thức của Google (link thẳng tới section)
- 🧪 = đã test thật, ghi kèm file/lệnh để chạy lại. Script test: [`google_cloud_tts_tests/`](google_cloud_tts_tests/); Postman: [`google_cloud_tts.postman_collection.json`](google_cloud_tts.postman_collection.json)
- 💻 = code trong repo `tool-reup-video`
- ⚠️ = suy luận, docs không nói thẳng

---

## 0. TL;DR

| Câu hỏi | Trả lời | Nguồn |
|---|---|---|
| Có **webhook/callback** như Vbee không? | **Không.** Không method nào nhận callback URL, cũng không có Pub/Sub. | 📄 [REST reference](https://docs.cloud.google.com/text-to-speech/docs/reference/rest) · 🧪 [discovery v1](https://texttospeech.googleapis.com/$discovery/rest?version=v1) (mục 1.1) |
| Có nhận **SRT** / batch nhiều câu như Vibi không? | **Không.** | 🧪 mục 1.1, 1.2 |
| Có async không? | Chỉ có `synthesizeLongAudio`, ra 1 file lên GCS, không cắt được theo câu, nên **không dùng**. | 📄 [synthesizeLongAudio](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/projects.locations/synthesizeLongAudio#request-body) · mục 1.3 |
| Vậy gọi kiểu gì? | **Đồng bộ**: `POST /v1/text:synthesize` cho mỗi câu, response chứa luôn audio. Không poll, không tải link. | 📄 [text.synthesize v1](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body) · 🧪 mục 1.8 |
| Auth? | **API key**, gửi bằng header `X-Goog-Api-Key`. | 📄 [Use API keys › REST](https://docs.cloud.google.com/docs/authentication/api-keys-use#using-with-rest) · 🧪 mục 1.7 |
| Giới hạn chính? | 5.000 **bytes**/request; Chirp3-HD **200 request/phút/project**. Không giới hạn số request đồng thời. | 📄 [Quotas](https://docs.cloud.google.com/text-to-speech/quotas) · 🧪 mục 1.8 |

---

## 1. Nghiên cứu webhook / batch / SRT

### 1.1 Toàn bộ method của API

Nguồn: 🧪 discovery document, revision `20260827`. Bản lưu lại: [`discovery_v1_rev20260827.json`](google_cloud_tts_tests/discovery_v1_rev20260827.json), [`discovery_v1beta1_rev20260827.json`](google_cloud_tts_tests/discovery_v1beta1_rev20260827.json). Bản live: [v1](https://texttospeech.googleapis.com/$discovery/rest?version=v1) · [v1beta1](https://texttospeech.googleapis.com/$discovery/rest?version=v1beta1). Bản dễ đọc: 📄 [REST reference](https://docs.cloud.google.com/text-to-speech/docs/reference/rest).

**v1: 7 method** (bản sẽ dùng)
```
POST   v1/text:synthesize                                   ← đồng bộ, 1 request = 1 audio
GET    v1/voices
POST   v1/projects/{p}/locations/{l}:synthesizeLongAudio    ← async (LRO), ghi ra GCS
GET    v1/projects/{p}/locations/{l}/operations
GET    v1/projects/{p}/locations/{l}/operations/{id}
POST   v1/operations/{id}:cancel
DELETE v1/operations/{id}
```
**v1beta1: 5 method.** Giống v1 nhưng không có `operations.cancel/delete`.

**Diff v1 và v1beta1** (🧪 so schema 2 file discovery bằng script):

| | v1 | v1beta1 | Nguồn đọc |
|---|---|---|---|
| Request `text:synthesize` | `input, voice, audioConfig, advancedVoiceOptions` | thêm `enableTimePointing: ["SSML_MARK"]` | 📄 [v1 request body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#request-body) · [v1beta1 request body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1beta1/text/synthesize#request-body) |
| Response | `audioContent` | thêm `timepoints[{markName, timeSeconds}]`, `audioConfig` | 📄 [v1beta1 Timepoint](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1beta1/text/synthesize#timepoint) |
| `audioEncoding` | `LINEAR16, MP3, OGG_OPUS, MULAW, ALAW, PCM, M4A` | thêm `MP3_64_KBPS` | 🧪 discovery. ⚠️ Trang 📄 [AudioEncoding v1](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/AudioEncoding) (cập nhật 2025-06-27) chỉ liệt kê tới `ALAW`, chưa có `PCM`/`M4A`. Discovery mới hơn. |

Tìm từ khóa trong cả 2 discovery (🧪):
- `webhook`, `pubsub`, `notification`, `srt`, `subtitle` đều ra **0 kết quả**.
- `callback`: có 1 kết quả, nhưng đó là tham số JSONP dùng chung cho mọi Google API, **không phải webhook** (📄 [System parameters](https://docs.cloud.google.com/apis/docs/system-parameters#http_mapping): *"`$callback`, `callback` — JSONP callback parameter"*).
- `batch`: chỉ có `"batchPath": "batch"`, là endpoint HTTP batch chung của Google (xem 1.4).

Chi tiết schema v1:
- Input tối đa **5000 bytes**, mỗi request chọn một trong `text` hoặc `ssml`. 📄 [SynthesisInput](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/SynthesisInput): *"Either text or ssml must be supplied. Supplying both or neither returns INVALID_ARGUMENT. The input size is limited to 5000 bytes."*
- `LINEAR16` trả kèm WAV header. 📄 [text.synthesize › Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body): *"For LINEAR16 audio, we include the WAV header."*
- `MP3` là 32 kbps. 📄 [AudioEncoding](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/AudioEncoding): *"MP3 audio at 32kbps"*. 🧪 Thực tế đo được: Chirp3-HD khoảng 32 kbps, Neural2/Wavenet/Standard khoảng 64 kbps (mục 1.8).
- `speakingRate` [0.25, 2.0], `pitch` [-20, 20], `volumeGainDb` [-96, 16]. 📄 [AudioConfig](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/AudioConfig)
- `multiSpeakerVoiceConfig` (Gemini) nhận **đúng 2 giọng** / request. Nó dùng cho hội thoại, không phải để batch nhiều câu. 🧪 discovery: schema `MultiSpeakerVoiceConfig` ghi *"Exactly two speaker voice configurations must be provided"*.

### 1.2 Thử các endpoint "batch" đoán tên

🧪 `curl -X POST <url> -d '{}'` không có auth (ngày 2026-09-24):
```
POST v1/projects/123/locations/global:synthesizeLongAudio  → 403 (có tồn tại, chỉ thiếu auth)
POST v1beta1/.../global:synthesizeLongAudio                → 403 (có tồn tại)
POST v1/projects/123/locations/global:batchSynthesize      → 404 (không tồn tại)
POST v1/text:batchSynthesize                               → 404 (không tồn tại)
POST v1/.../global:synthesizeLongAudioBatch                → 404 (không tồn tại)
```

### 1.3 Long Audio (`synthesizeLongAudio`): vì sao không dùng

- Output **bắt buộc** là `gs://bucket/object`, bucket phải có sẵn. 📄 [synthesizeLongAudio › Request body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/projects.locations/synthesizeLongAudio#request-body): *"…and the bucket must already exist."*
- Cần IAM Storage Object Creator và Storage Object Viewer trên bucket. Input tối đa khoảng 1MB. 📄 [Create long-form audio › Before you begin](https://docs.cloud.google.com/text-to-speech/docs/create-audio-text-long-audio-synthesis#before-you-begin)
- Kết quả là **1 file cho cả input**. Metadata chỉ có `progressPercentage`, `startTime`, không có timepoint từng câu. 📄 [ví dụ response trong guide](https://docs.cloud.google.com/text-to-speech/docs/create-audio-text-long-audio-synthesis) · 🧪 discovery schema `SynthesizeLongAudioMetadata`
- Muốn lấy kết quả phải poll `operations.get`. Quota `LongAudioSynthesisQueryRequestsPerMinutePerProject` = 100. 📄 [Quotas › Requests limit](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit)
- ⚠️ Kết luận: dub cần mỗi câu 1 file để alignment engine khớp timeline, nên Long Audio không hợp.

### 1.4 Endpoint HTTP batch chung `https://texttospeech.googleapis.com/batch`

- 🧪 POST multipart/mixed chứa 1 sub-request `GET /v1/voices` → **HTTP 200 multipart**, sub-response 403 (vì chưa auth). Vậy endpoint này có tồn tại.
- ⚠️ Nó chỉ gói N HTTP call vào một kết nối, vẫn đồng bộ, không có callback, quota vẫn tính từng sub-request. **Không dùng.** Chưa test sub-request `text:synthesize` có auth.

### 1.5 Cách "giả SRT": gộp nhiều câu bằng SSML `<mark>` và timepoints

- Chỉ có ở **v1beta1**: `enableTimePointing: ["SSML_MARK"]` → response có `timepoints`. 📄 [v1beta1 TimepointType](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1beta1/text/synthesize#timepointtype) · 📄 [SSML › `<mark>`](https://docs.cloud.google.com/text-to-speech/docs/ssml#mark)
- **Chirp3-HD không hỗ trợ `<mark>`.** 📄 [Chirp 3 HD › Supported SSML elements](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#supported_ssml_elements) chỉ liệt kê `speak, say-as, p, s, phoneme, sub, break, audio, prosody, voice` và ghi *"Any tags that are not on this list will be ignored"*. 🧪 Test thật: Chirp3-HD trả `timepoints=[]`, còn Standard/Neural2 trả đúng mốc (`probe_test.py timepoints`, Postman request #4).
- **Không làm bản đầu**, vì:
  - Giới hạn 5000 bytes/request (📄 [Quotas › Content limits](https://docs.cloud.google.com/text-to-speech/quotas#content_limits)). Tiếng Việt có dấu nặng hơn: 🧪 5.200 ký tự = 7.360 bytes.
  - ⚠️ Cắt audio tại mark sẽ dính khoảng lặng và ngữ điệu nối câu, nên khác audio đọc riêng từng câu (chưa test đo).
  - Không cần thiết, vì gửi từng câu đã đủ nhanh (mục 1.8).

### 1.6 Streaming

- `StreamingSynthesize` là gRPC hai chiều, trả audio theo từng chunk realtime. 📄 [Bidirectional streaming quickstart](https://docs.cloud.google.com/text-to-speech/docs/create-audio-text-streaming)
- Chirp3-HD streaming **không nhận SSML**. 📄 [Chirp 3 HD › Supported SSML elements](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#supported_ssml_elements): *"SSML tags are not currently supported for streaming requests."*
- ⚠️ Streaming dùng cho voice bot, không thay được batch, không có callback. **Không dùng.**

### 1.7 Auth (🧪 test 2026-09-24)

| Test | Kết quả |
|---|---|
| `GET /v1/voices` không credential | `403 PERMISSION_DENIED` |
| `?key=<GEMINI_API_KEY cũ>` (key AI Studio) | `401` "API keys are not supported by this API". ⚠️ Chưa rõ nguyên nhân, khả năng là do loại key. |
| API key tạo trong chính project đã enable Cloud TTS | **`200`**: `voices.list` và `text:synthesize` đều chạy |
| Key sai | `400 INVALID_ARGUMENT` "API key not valid" |
| Key TTS gọi sang Gemini API | `403` "Requests to this API … are blocked", tức key đã bị restrict chỉ cho TTS |

- Gửi key bằng header `x-goog-api-key` hoặc query `?key=`. 📄 [Use API keys › Using an API key with REST](https://docs.cloud.google.com/docs/authentication/api-keys-use#using-with-rest)
- API key thường dùng được cho mọi API chấp nhận API key, trừ khi đã restrict. 📄 [API keys › Standard API keys](https://docs.cloud.google.com/docs/authentication/api-keys#standard-api-keys)
- ⚠️ Trang 📄 [Authenticate to Cloud TTS](https://docs.cloud.google.com/text-to-speech/docs/authentication) **không nhắc tới API key**, chỉ nói ADC và service account. Việc TTS nhận API key được **xác nhận bằng test**, không phải bằng docs của TTS.
- Phương án dự phòng: service account. Tải JSON, chuyển sang base64, đặt vào env, rồi dùng `from_service_account_info`. 📄 [Authenticate to Cloud TTS › On-premises](https://docs.cloud.google.com/text-to-speech/docs/authentication#on-prem)

### 1.8 Kết quả test thật với API key

**Danh sách giọng vi-VN: 40 giọng, tất cả 24 kHz.** Nguồn: 🧪 `probe_test.py voices`, Postman #1. Danh sách chính thức: 📄 [Supported voices](https://docs.cloud.google.com/text-to-speech/docs/list-voices-and-types). vi-VN nằm trong danh sách ngôn ngữ của Chirp3-HD: 📄 [Chirp 3 HD › Language availability](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#language_availability).
- **Chirp3-HD (30):** Achernar F, Achird M, Algenib M, Algieba M, Alnilam M, Aoede F, Autonoe F, Callirrhoe F, Charon M, Despina F, Enceladus M, Erinome F, Fenrir M, Gacrux F, Iapetus M, Kore F, Laomedeia F, Leda F, Orus M, Puck M, Pulcherrima F, Rasalgethi M, Sadachbia M, Sadaltager M, Schedar M, Sulafat F, Umbriel M, Vindemiatrix F, Zephyr F, Zubenelgenubi M
- **Neural2 (2):** A F, D M · **Wavenet (4):** A F, B M, C F, D M · **Standard (4):** A F, B M, C F, D M
- Định dạng tên giọng `<locale>-<model>-<voice>`: 📄 [Chirp 3 HD › FAQ](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#how_do_i_access_voices_in_supported_languages)

**Tổng hợp 1 câu** "Xin chào, đây là bài test giọng đọc tiếng Việt." (🧪 `probe_test.py synth`, Postman #2/#3)

| Giọng | Encoding | Latency | Size | Ghi chú |
|---|---|---|---|---|
| Chirp3-HD-Aoede | MP3 | 0.85s | 12 KB | khoảng 32 kbps |
| Chirp3-HD-Aoede | LINEAR16 | 0.80s | 125 KB | 4 byte đầu là `RIFF`, là WAV thật |
| Chirp3-HD-Charon | MP3 | 0.75s | 12 KB | |
| Neural2-A | MP3 | 0.33s | 24 KB | khoảng 64 kbps |
| Wavenet-B | MP3 | 0.48s | 25 KB | |
| Standard-A | MP3 | 0.61s | 24 KB | |

Response v1 chỉ có đúng một key `audioContent`.

**Case lỗi** (🧪 `probe_test.py errors`, Postman #5–#7):
- Sai tên giọng: `400 INVALID_ARGUMENT` "Voice '…' does not exist. Is it misspelled?"
- Key sai: `400` "API key not valid". **Lỗi này là 400, không phải 401/403.**
- 5.200 ký tự tiếng Việt = **7.360 bytes**: `400` "Either `input.text` or `input.ssml` is longer than the limit of 5000 bytes…". Giới hạn này không tăng được: 📄 [Quotas](https://docs.cloud.google.com/text-to-speech/quotas): *"The content limits cannot be increased."*

**Quota / RPM** (📄 [Quotas › Requests limit](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit), trang cập nhật 2026-09-18):

| Quota | Giá trị | Giọng vi-VN áp dụng |
|---|---|---|
| `Chirp3RequestsPerMinutePerProject` | 200 | Chirp3-HD |
| `Neural2RequestsPerMinutePerProject` | 1.000 | Neural2 |
| `RequestsPerMinutePerProject` | 1.000 | Standard, WaveNet ⚠️ (docs: *"applies to all Cloud TTS voices that don't have a dedicated quota listed"*) |
| `StudioRequestsPerMinutePerProject` | 500 | (vi-VN không có Studio) |
| `ConcurrentStreamingSessionsPerProject` | 100 | **chỉ streaming** |

- Quota request/phút xin tăng được, giới hạn nội dung (5000 bytes) thì không. 📄 [Quotas](https://docs.cloud.google.com/text-to-speech/quotas) · 📄 [Request a quota adjustment](https://docs.cloud.google.com/docs/quotas/help/request_increase)
- Xem quota thật của project: [Console › Quotas (texttospeech)](https://console.cloud.google.com/iam-admin/quotas?service=texttospeech.googleapis.com)
- Gemini-TTS có quota riêng (2.5 Flash 150 QPM, 2.5 Pro 125 QPM). 📄 [Quotas › Gemini-TTS](https://docs.cloud.google.com/text-to-speech/quotas#gemini-tts-limits)

**Concurrency:**
- ⚠️ Docs **không có** giới hạn số request đồng thời cho `text:synthesize`. Giới hạn "concurrent" duy nhất là streaming = 100 (📄 [Quotas › Requests limit](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit)). Kết luận này suy ra từ việc docs không nhắc tới, nên đã test để kiểm chứng.
- 🧪 `probe_test.py concurrency`: thả **150 request Standard-A cùng lúc** (barrier, peak in-flight 150) → **150/150 trả 200**, mất 2.6s, p50 1.39s, p95 2.03s, max 2.55s.
- → Thứ gây nghẽn là **số request/phút**, không phải số luồng.

**Test 429** (🧪 `probe_test.py quota429` + `probe_test.py recovery`): 260 request Chirp3-HD, 30 luồng, câu khoảng 10 ký tự.
- 6.3s, **201 × 200 và 59 × 429**, khớp quota 200 request/phút.
- Body 429:
  ```json
  {"error": {"code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED"}}
  ```
- **Không có header `Retry-After`**, không có `x-ratelimit-*`.
- Quota hồi lại **khoảng 55–60s** sau khi bắt đầu gửi (vẫn 429 ở giây 43, 200 ở giây 49 tính từ lúc bắt đầu probe).
- **Quota tách theo loại model:** lúc Chirp3-HD đang 429 thì Neural2-A vẫn 200.

**Mô phỏng 1 job dub thật: 260 câu Chirp3-HD** (70–100 ký tự/câu, 21.342 ký tự, khoảng 24 phút audio). 🧪 [`burst_test.py`](google_cloud_tts_tests/burst_test.py) `A` / `B`:

| | A: dồn 30 luồng, 429 thì chờ 15→30→60s | B: rate limiter 180 RPM + retry 429 |
|---|---|---|
| Kết quả | **260/260**, mất 0 | **260/260**, mất 0 |
| Câu thứ 200 xong lúc | **8.97s** | 67.5s |
| Tổng thời gian | 116.6s | **88.4s** |
| Số request 429 | 90 (30 câu bị 429 ba lần, lần 4 mới qua) | **0** |
| Latency 1 request | p50 1.21s · p95 1.48s · max 2.45s | p50 1.18s · p95 1.35s · max 2.28s |

- **Không poll.** Khoảng 1.2s sau khi gửi, response đã có audio (📄 [text.synthesize › Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body)).
- Retry sau 15s và 30s vẫn 429 vì chưa qua phút. Backoff ngắn chỉ tốn request.
- **Google không xếp hàng câu bị 429.** Câu đó bị trả về luôn, phía mình phải tự gửi lại.
- B nhanh hơn A và không có lỗi, nên gửi đều theo quota là cách tốt hơn.
- 💻 `backend/app/services/tts_services/engines/adapter.py`: câu lỗi sẽ vào pass2 **ngay lập tức**, và Studio chạy `strict=True`, **thiếu 1 câu là cả job fail** ("TTS thiếu N/M đoạn"). Vì vậy provider bắt buộc phải có limiter/backoff.
- 💻 `TTS_CONCURRENCY=8` (trong `backend/.env`) × latency khoảng 0.8–1.2s ≈ 400–600 request/phút, gấp 2–3 lần quota Chirp3-HD.

**Chưa test:** 429 của Neural2/Standard (quota 1.000 request/phút); request bị 429/400 có bị tính tiền không.

### 1.9 40 giọng vi-VN có đọc tiếng Việt thật không, và có trùng nhau không (🧪 2026-09-24)

Script: [`voice_identity_test.py`](google_cloud_tts_tests/voice_identity_test.py) (`language` / `identity`).

**Đọc tiếng Việt thật:** 40 giọng đọc câu *"Hôm nay trời nắng đẹp, chúng tôi đi dạo quanh hồ Gươm và ăn một bát phở bò."*, rồi faster-whisper `small` **tự đoán ngôn ngữ** (không truyền `language`):
- **40/40 nhận là `vi`** (xác suất 0.98–1.00); **40/40 khớp chữ ≥ 83%**.
- Chỗ lệch chủ yếu là tên riêng "Gươm" → "gương/gơm/gâm". Đây là giới hạn của Whisper `small`, không phải lỗi giọng.
- Không có giọng nào đọc ra tiếng Anh (khác với các giọng CapCut `vi` bên Vibi).
- Model `medium` bị lỗi `mkl_malloc: failed to allocate memory` trên máy dev, nên dùng `small`.

**Neural2 / Wavenet / Standard cùng chữ cái là CÙNG MỘT GIỌNG.** So PCM từng mẫu, trên 2 câu khác nhau, chạy 3 lần đều ra như nhau:

| So sánh | Tương quan | Lệch max (/32768) |
|---|---|---|
| Neural2-A ↔ Standard-A ↔ Wavenet-A | 1.0000 | 3–4 |
| Standard-B ↔ Wavenet-B | 1.0000 | 0–7 |
| Standard-C ↔ Wavenet-C | 1.0000 | 0–5 |
| Neural2-D ↔ Standard-D ↔ Wavenet-D | 1.0000 | 14–22 |
| *Đối chứng* Standard-A ↔ Standard-C | 0.02 | 28.382 |
| *Đối chứng* Chirp3-HD Aoede ↔ Kore | 0.02 | 36.816 |

- 10 tên giọng không phải Chirp3 thực chất chỉ là **4 giọng**: A nữ, B nam, C nữ, D nam. Độ dài audio bằng nhau đến từng byte; độ lệch mẫu nằm dưới ngưỡng nghe được.
- Neural2 tính **$16/1M**, còn Standard/WaveNet **$4/1M** (📄 [pricing](https://cloud.google.com/text-to-speech/pricing)), cho **cùng một audio**. Trang pricing cũng để WaveNet và Standard chung SKU `9D01-5995-B545`, khớp với việc hai loại này là một.
- ⚠️ Mới xác nhận cho **vi-VN**. Ngôn ngữ khác có thể không như vậy.
- → Quyết định: gói Bình dân **chỉ dùng Standard-A/B/C/D** (architect D1).

---

## 2. Thông tin API

| Mục | Giá trị | Nguồn |
|---|---|---|
| Endpoint | `POST https://texttospeech.googleapis.com/v1/text:synthesize` | 📄 [text.synthesize › HTTP request](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#http-request) |
| Body | `{"input":{"text":"…"}, "voice":{"languageCode":"vi-VN","name":"vi-VN-Chirp3-HD-Aoede"}, "audioConfig":{"audioEncoding":"LINEAR16"}}` | 📄 [Request body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#request-body) |
| Response | `{"audioContent":"<base64>"}` | 📄 [Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body) |
| Encoding | xem 1.1. Chirp3-HD mặc định `LINEAR16`, batch hỗ trợ `ALAW, MULAW, MP3, OGG_OPUS, PCM` | 📄 [Chirp 3 HD › Supported output formats](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#supported_output_formats) |
| speakingRate | 0.25–2.0, để 1.0 (alignment engine tự khớp timeline) | 📄 [AudioConfig](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/AudioConfig) |
| Giới hạn nội dung | 5.000 bytes / request | 📄 [Quotas › Content limits](https://docs.cloud.google.com/text-to-speech/quotas#content_limits) |
| Rate limit | Chirp3 200 · Neural2 1.000 · Standard/WaveNet 1.000 request/phút/project | 📄 [Quotas › Requests limit](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit) |
| Pause control (Chirp3-HD) | **Có cho vi-VN** (danh sách ngoại lệ không có vi-vn). Dùng tag `[pause]`, `[pause short]`, `[pause long]` trong field `markup` | 📄 [Chirp 3 HD › Language availability for voice controls](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#language_availability_for_voice_controls) · [Pause control](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#pause_control) |
| Custom pronunciation (Chirp3-HD) | **Không có cho vi-VN** (`vi-vn` nằm trong danh sách ngoại lệ) | 📄 [Language availability for voice controls](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#language_availability_for_voice_controls) |
| Region Chirp3-HD | global, us, eu, asia-southeast1, europe-west2, asia-northeast1 (GA) | 📄 [Chirp 3 HD › Regional availability](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#regional_availability) · [Endpoints](https://docs.cloud.google.com/text-to-speech/docs/endpoints#use-regional-endpoints) |
| Gemini-TTS | Cùng API (`voice.modelName` + `input.prompt`). vi-VN GA. Text và prompt mỗi field ≤ 4.000 bytes, tổng ≤ 8.000 bytes; audio ra tối đa khoảng 655s. **Để phase sau.** | 📄 [Gemini-TTS › Available languages](https://docs.cloud.google.com/text-to-speech/docs/gemini-tts#available_languages) · [Use Cloud TTS API](https://docs.cloud.google.com/text-to-speech/docs/gemini-tts#use-cloud-text-to-speech-api) |

### 2.1 Giá

Nguồn: 📄 [Text-to-Speech pricing](https://cloud.google.com/text-to-speech/pricing). Trang này không có anchor, bảng nằm ở mục "Pricing table". Đọc ngày 2026-09-24.

**Cách tính** (trích trang pricing): *"The total number of characters in the input string are counted for billing purposes, including spaces and newline characters. All SSML tags (except the `<mark>` tag) are also included in the character count."*
- Tính theo **ký tự**, không theo byte. Trang pricing ghi trong note dưới bảng, và note này viết cho WaveNet/Standard: *"Some character sets use more than one byte for a character… you are only charged for one character, not multiple bytes."* ⚠️ Các loại giọng khác không được nói rõ, suy ra là tính giống vậy.
- Free tier reset mỗi tháng, tính riêng theo SKU từng loại giọng. Bắt buộc bật billing.

| Loại giọng | Free / tháng | Giá sau free | SKU |
|---|---|---|---|
| **Chirp 3: HD** | 1M ký tự | **$30 / 1M** | F977-2280-6F1B |
| Neural2 | 1M | $16 / 1M | FEBD-04B6-769B |
| WaveNet | 4M | $4 / 1M | 9D01-5995-B545 |
| Standard | 4M | $4 / 1M | 9D01-5995-B545 |
| Studio | 1M | $160 / 1M | 84AB-48C0-F9C3 |
| Instant custom voice | không có | $60 / 1M | A247-37D7-C094 |
| Gemini 2.5 Flash TTS | không có | $0.50/1M token vào + $10/1M token audio ra (*"25 tokens per second of audio"*) | 242A-EA16-C1EC / 9228-79EF-B162 |
| Gemini 2.5 Pro / 3.1 Flash TTS | không có | $1/1M vào + $20/1M ra | |

⚠️ Blog bên ngoài ghi WaveNet $16 và Chirp3-HD $24 là **lỗi thời**. Tin trang chính thức.

**Ước tính** ⚠️ (giả định khoảng 750 ký tự lời đọc/phút; 🧪 `burst_test.py` đo được 21.342 ký tự ra 24,1 phút ≈ **885 ký tự/phút**):

| Video | Ký tự (≈885/phút) | Chirp3-HD | Neural2 | WaveNet/Standard |
|---|---|---|---|---|
| 10 phút | khoảng 8.850 | $0.27 | $0.14 | $0.035 |
| 60 phút | khoảng 53.000 | $1.59 | $0.85 | $0.21 |

Free 1M ký tự Chirp3-HD ≈ **18,8 giờ** audio/tháng cho cả project.

Lưu ý cho billing:
- 💻 Adapter có cache theo filename, nên đoạn trùng không bị tính tiền 2 lần (`adapter.py` `_is_ready`).
- `tts.google` nên tính theo `len(text)` (ký tự) cho khớp Google.
- Chưa rõ request lỗi có bị tính tiền không, trang pricing không nói. Kiểm tra ở [Console › Billing › Reports](https://console.cloud.google.com/billing), lọc SKU `F977-2280-6F1B`.

---

## 3. Chuẩn bị (step by step)

1. **Chọn / tạo project**: [Console](https://console.cloud.google.com).
2. **Bật Billing**: [Console › Billing](https://console.cloud.google.com/billing). Bắt buộc: *"You must enable billing to use Text-to-Speech"* (📄 [pricing](https://cloud.google.com/text-to-speech/pricing)).
3. **Enable API**: [Console › Library › Cloud Text-to-Speech API](https://console.cloud.google.com/apis/library/texttospeech.googleapis.com) → Enable.
4. **Tạo API key**: [Console › Credentials](https://console.cloud.google.com/apis/credentials) → Create credentials → API key. Hướng dẫn: 📄 [Create an API key](https://docs.cloud.google.com/docs/authentication/api-keys#create).
   - Restrict key chỉ cho Cloud Text-to-Speech API: 📄 [Add API restrictions](https://docs.cloud.google.com/docs/authentication/api-keys#adding-api-restrictions)
   - Production: thêm restrict theo IP server: 📄 [Add application restrictions › IP addresses](https://docs.cloud.google.com/docs/authentication/api-keys#ip)
5. **`backend/.env`** (✅ đã thêm):
   ```env
   # --- Google Cloud TTS --- (https://docs.cloud.google.com/text-to-speech/docs)
   GOOGLE_TTS_API_KEY=AIza...
   GOOGLE_TTS_VOICE=""
   ```
   Encoding `LINEAR16` và giới hạn 5000 bytes là hằng số trong code, không đưa ra env.
6. **Smoke test** ✅: Postman [`google_cloud_tts.postman_collection.json`](google_cloud_tts.postman_collection.json) (🧪 chạy newman 7/7 request, 11/11 assertion pass), và [`probe_test.py`](google_cloud_tts_tests/probe_test.py).
   - [ ] Nghe thử và chọn giọng pin
   - [x] Test 429 / concurrency / job 260 câu (mục 1.8)
7. **Quota & budget**: [Console › Quotas](https://console.cloud.google.com/iam-admin/quotas?service=texttospeech.googleapis.com), đặt budget alert ở [Billing](https://console.cloud.google.com/billing).
8. **Chốt giá bán** `credits_per_unit` cho `tts.google` (mục 2.1).

---

## 4. Plan code (branch `feat/*` từ `develop`, backend trước UI)

### Phase 1: Backend provider

1. 💻 **`app/core/config.py`**: thêm `google_tts_api_key`, `google_tts_voice` (mặc định rỗng), `google_tts_base_url` (mặc định `https://texttospeech.googleapis.com/v1`, không cần trong `.env`). Làm theo mẫu các biến `vibi_*` trong cùng file.
2. 💻 **`app/pipeline/tts_providers/google_cloud.py`** (mới), `@register_provider class GoogleCloudTTSProvider`, `name = "google"`:
   - Auth: header `X-Goog-Api-Key` (📄 [Use API keys › REST](https://docs.cloud.google.com/docs/authentication/api-keys-use#using-with-rest)). Dùng header thay vì `?key=` để key không lọt vào log URL.
   - Hằng số `_AUDIO_ENCODING = "LINEAR16"` (WAV có header, ghi thẳng, không cần `convert_to_wav`) và `_MAX_TEXT_BYTES = 5000` (📄 [Content limits](https://docs.cloud.google.com/text-to-speech/quotas#content_limits)).
   - `synthesize(request, output_path)`:
     - Text rỗng → `TTSError`. `len(text.encode("utf-8")) > 5000` → `TTSError`, không gọi API (🧪 5.200 ký tự = 7.360 bytes).
     - Voice rỗng và `GOOGLE_TTS_VOICE` rỗng → `TTSError` "Chưa chọn giọng Google" (giống 💻 `vibi.py` `synthesize`).
     - `languageCode` lấy từ tên giọng (`vi-VN-Chirp3-HD-X` → `vi-VN`, 📄 [định dạng tên](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#how_do_i_access_voices_in_supported_languages)).
     - Lỗi:
       - 400/401/403/404 → fatal, không retry (🧪 key sai và text dài đều ra **400**).
       - 5xx → retry ngắn.
       - **429 `RESOURCE_EXHAUSTED` → chờ khoảng 60s** (🧪 không có `Retry-After`, quota hồi theo phút).
     - **Rate limiter theo loại model**, dùng chung trong process: Chirp3-HD khoảng 180/phút, loại khác khoảng 900/phút (📄 [Requests limit](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit) · 🧪 `burst_test.py B`). ⚠️ Nhiều worker process dùng chung quota project, nên vẫn giữ backoff 429 làm lớp dự phòng.
   - `list_voices(language_code)`: `GET /v1/voices?languageCode=vi-VN` (📄 [voices.list](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/voices/list)), map sang shape chung như 💻 `vbee.py` `_fetch_voices`. `category` lấy từ tên (Chirp3/Neural2/Wavenet/Standard). Không có `preview_url`.
   - **Không** implement `synthesize_srt`. 💻 `adapter.py` chỉ gọi bulk khi provider có method đó, nếu không thì đi thẳng vào pass per-segment.
3. 💻 **`tts_providers/__init__.py`**: import và thêm vào `__all__`. Chưa thêm vào `_PICKER_PROVIDERS` tới khi QA xong.
4. 💻 **Billing / enum**: `app/domain/workflows.py` (`GOOGLE = "google"`), `app/services/billing_pricing.py` (seed `tts.google`, unit=character), `app/application/studio_operations.py` (map `("tts","google")`), `app/services/free_tier.py` (hỏi PO).
5. **Tests** (`tests/test_google_tts.py`, mock `requests`): ghi file từ base64; >5000 bytes thì không gọi API; 400 không retry; 429/503 có retry; `list_voices` map đúng shape; thiếu key thì `TTSError`.
6. `pytest -q`

### Phase 2: Frontend
1. 💻 Thêm `("google", "<public_id>", "<label>")` vào `_PICKER_PROVIDERS` (`tts_providers/__init__.py`). Public id không lộ tên vendor.
2. i18n qua `t('key')` (💻 quy ước trong `CLAUDE.md`).
3. Preview giọng: Google không có `preview_url` → hỏi PO. 💻 Có thể dùng lại endpoint preview ở `app/api/projects.py:147`.
4. `npm run build`

### Phase 3 (tùy chọn)
- Gemini-TTS (📄 [Gemini-TTS](https://docs.cloud.google.com/text-to-speech/docs/gemini-tts)).
- Pause control `[pause short]` qua field `markup` cho Chirp3-HD (📄 [Pause control](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#pause_control)).
- Regional endpoint (📄 [Endpoints](https://docs.cloud.google.com/text-to-speech/docs/endpoints#use-regional-endpoints)). ⚠️ Multi-region `eu`/`us` **chỉ có Neural2**, nên với Chirp3-HD phải dùng region trong 📄 [Chirp 3 HD › Regional availability](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#regional_availability).

---

## 5. So sánh với 2 provider hiện có

| | Vbee (💻 `vbee.py`) | Vibi (💻 `vibi.py`) | **Google** |
|---|---|---|---|
| Kiểu gọi | Async: `POST /tts` → `request_id` → poll `GET /tts/{id}` hoặc webhook | Async: `POST` SRT → `id` → poll `GET /history/{id}` | **Sync**: audio nằm trong response (📄 [Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body)) |
| Webhook | Có | Không | **Không** |
| Bulk / SRT | Không (tự bắn song song) | Có (`turn_audios[]`) | **Không** |
| 20 câu = mấy request | khoảng 60 | 1 tạo + vài poll + 20 tải | **20** |
| Auth | Bearer + app_id | `xi-api-key` | **API key** `X-Goog-Api-Key` |
| Giới hạn / request | 5.000 ký tự | 5.000 ký tự (theo lời đọc) | **5.000 bytes** |
| Giới hạn tốc độ | — | — | **200 request/phút** (Chirp3-HD) |
| Tải file | Có (link hết hạn khoảng 3 phút) | Có | **Không** |

---

## 6. Câu hỏi mở

1. Giọng mặc định: Chirp3-HD (hay nhất, $30/1M, 200 request/phút) hay Neural2/WaveNet (rẻ, 1.000 request/phút)?
2. Giá credits `tts.google`; có vào free tier không?
3. Có làm preview giọng không (tốn ký tự)?
4. Có xin tăng quota Chirp3-HD không ([Console › Quotas](https://console.cloud.google.com/iam-admin/quotas?service=texttospeech.googleapis.com))? Cần nếu nhiều job chạy song song.
