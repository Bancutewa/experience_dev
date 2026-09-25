# Architect: tích hợp Google Cloud TTS (gói VIP + Bình dân)

> Plan triển khai code. Viết 2026-09-24. Nghiên cứu, test và nguồn: [`google_cloud_tts.md`](google_cloud_tts.md).
> Repo: `tool-reup-video`, branch `feat/google-cloud-tts` từ `develop`. Làm backend trước UI.
> Ký hiệu nguồn: 📄 docs Google · 🧪 đã test thật · 💻 code hiện có trong repo
> **Chia task, checklist và code chuẩn (đã chạy thử 13/13 test + qua adapter thật):** [`google_cloud_tts_tasks.md`](google_cloud_tts_tasks.md). Snippet ở §3 file này là bản phác thảo; nếu lệch nhau thì theo file task.

---

## 0. Quyết định đã chốt

| # | Quyết định | Ghi chú |
|---|---|---|
| D1 | **2 gói.** **VIP** = 30 giọng Chirp3-HD. **Bình dân** = **4 giọng Standard-A/B/C/D**. | Tách giọng theo tên model trong voice name. 🧪 vi-VN có 30 Chirp3-HD / 2 Neural2 / 4 Wavenet / 4 Standard, nhưng **Neural2-X = Wavenet-X = Standard-X cho ra cùng một audio** (tương quan 1.0000, lệch ≤ 22/32768, test 2 câu; xem `google_cloud_tts.md` §1.9). Nên chỉ lấy Standard: rẻ nhất ($4/1M, free 4M), và không hiện 10 tên cho 4 giọng. |
| D2 | FE chỉ thấy public id `vip` / `economy`, label **"VIP"** / **"Bình dân"**. Không có chữ Google hay Cloud TTS. Admin thấy vendor key `google_vip` / `google_economy`. | Theo cơ chế sẵn có 💻 `_PICKER_PROVIDERS`, `public_provider()`, `public_pricing_key()` |
| D3 | **Cửa sổ 60s** (góp ý mentor 2026-09-24, thay cho cổng rải đều): mỗi 60s gửi tối đa N câu nhanh nhất có thể, hết lượt thì ngủ tới phút sau. Mỗi gói một biến: `GOOGLE_TTS_VIP_RPM=180`, `GOOGLE_TTS_ECONOMY_RPM=900` (để dưới quota phòng restart giữa cửa sổ) | Quota 📄 [Chirp3 200, còn lại 1000](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit). 🧪 giới hạn 200: 300 câu và 400 câu đều **0 lỗi 429**, 200 câu đầu xong 16.3s (`window_vs_pacer_test.py`). Chi tiết §1.7 |
| D4 | Preview dùng file mẫu của Google: `preview_url = https://docs.cloud.google.com/static/text-to-speech/docs/audio/{voice}.wav` | 🧪 40/40 giọng vi-VN có file (HTTP 200). FE phát bằng `new Audio()` nên không cần CORS (💻 `VoiceSelectDropdown.tsx:124`). ⚠️ URL này lộ domain Google; user chấp nhận, sau này sẽ làm preview riêng. |
| D5 | Auth bằng API key, header `X-Goog-Api-Key` | 📄 [Use API keys › REST](https://docs.cloud.google.com/docs/authentication/api-keys-use#using-with-rest) · 🧪 mục 1.7 |
| D6 | Gọi đồng bộ `POST /v1/text:synthesize` cho mỗi câu. Không có `synthesize_srt`, không webhook, không poll. | 📄 [Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body) |

**Ngoài phạm vi:** Gemini-TTS, SSML/`<mark>`, pause tag, regional endpoint, preview tự sinh, sửa adapter.

---

## 1. Luồng chạy: câu lồng tiếng đi qua hệ thống

> Mục này để người hoặc agent đọc lại mà hiểu toàn bộ đường đi của 1 job, không cần mở code.
> Ví dụ xuyên suốt: **gói VIP** (Chirp3-HD, `GOOGLE_TTS_VIP_RPM=180`), `TTS_CONCURRENCY=8` (giá trị trong `backend/.env`).
> **`vi-VN-Chirp3-HD-Aoede` trong mục này chỉ là giọng ví dụ mà người dùng đã chọn trong picker, KHÔNG phải giọng mặc định của gói.** Gói không có giọng mặc định cứng (`GOOGLE_TTS_VOICE=""`).
>
> **Cách chia giọng:** cả hai gói gọi cùng `voices.list`, rồi lọc theo token thứ 3 của `name` (`vi-VN-<model>-…`):
> ```
> voices.list vi-VN (40 giọng)
>    ├─ token[2] == "Chirp3"    → gói VIP       (30 giọng: Achernar … Zubenelgenubi)
>    └─ token[2] == "Standard"  → gói Bình dân  (4 giọng: Standard-A..D)
>    (Neural2 / Wavenet bị bỏ: cùng audio với Standard nhưng Neural2 đắt gấp 4 — 🧪 §1.9 google_cloud_tts.md)
> ```
> Loại khác mà Google có ở ngôn ngữ khác (`Chirp-HD` đời cũ, `Studio`, `Polyglot`…) không khớp gói nào nên không hiện, có chủ đích.
> 💻 = code đã có sẵn, **không sửa**. 🆕 = code mới trong `google_cloud.py`. Số dòng tính theo commit `85c41ccf`.
>
> **Lịch sử quyết định giới hạn tốc độ (2026-09-24):** bản đầu dùng "cổng" rải đều (2 lần gửi cách nhau 60/RPM giây = 0.33s). Mentor góp ý là phức tạp, đề xuất **cửa sổ 60s**: bắn tối đa RPM câu càng nhanh càng tốt, đủ thì ngủ tới hết phút. Đã test thật (🧪 [`window_vs_pacer_test.py`](google_cloud_tts_tests/window_vs_pacer_test.py), Chirp3-HD, 8 luồng, giới hạn 200): **300 câu 300/300, 0 lỗi 429, xong 68.6s; 400 câu 400/400, 0 lỗi 429, xong 77.0s**; câu thứ 200 xong ở **16.3s** (cách cũ khoảng 67s). → Chốt dùng cửa sổ 60s.

### 1.1 Khái niệm cần nắm trước

| Khái niệm | Là gì | Ở đâu |
|---|---|---|
| **Câu / segment** | 1 dòng lời dub, gồm `text`, `filename` (đường dẫn `.wav` đích), `start_time`, `end_time` | item trong `queue` truyền vào `engine()` |
| **Luồng (thread)** | Công nhân chạy song song trong 1 job. Adapter tạo `min(TTS_CONCURRENCY, 8, số câu)` luồng. Luồng nào rảnh trước thì lấy câu kế tiếp | 💻 `adapter.py:65`, `:144`, `:153` |
| **Cửa sổ 60s** 🆕 | Bộ đếm **chung cho cả gói** (mọi job, mọi luồng): trong mỗi 60s chỉ được gửi tối đa `RPM` câu. Đủ rồi thì câu tiếp theo **ngủ tới khi cửa sổ sau mở** | `_MinuteWindow` (§3.2), class attribute `limiter` của provider. **Timeline chi tiết: §1.7** |
| **Request đang mở** | Đã gửi lên Google, đang chờ response. **Chỉ lúc này mới tốn RAM** (khoảng 1 MB/request: audio base64 khoảng 400 KB + luồng + socket) | 🧪 đo: 150 request mở cùng lúc thì +144 MB |
| **Đồng bộ** | 1 `POST` giữ kết nối khoảng 0.5–1.2s, response **chứa luôn audio**. Không có id, không poll, không tải link | 📄 [Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body) |

**Giới hạn RAM đến từ số luồng, không phải từ RPM:** mỗi job tối đa 8 luồng, nên tối đa 8 request mở cùng lúc, khoảng +8 MB. Câu đang chờ cửa sổ sau là luồng đang `sleep`: chưa gửi gì, gần như không tốn RAM.

### 1.2 Sơ đồ tổng

```
Studio bấm "Lồng tiếng" (N câu)
│
▼
studio_nodes.run_tts()                                    💻 studio_nodes.py:261
│  (trước đó FE đã xin báo giá POST /api/billing/quote → cần dòng giá tts.google_vip trong DB, xem T4/T6 file task)
│  engine = create_tts_engine_callback(                   💻 studio_nodes.py:352, adapter.py:24
│      provider_name="google_vip", voice="vi-VN-Chirp3-HD-Aoede", strict=True)
│  engine(queue = N câu, language = "vi")                 💻 studio_nodes.py:360
▼
adapter.engine()                                          💻 adapter.py:182
│
├─ BƯỚC 1  Lọc cache: câu đã có .wav thì bỏ qua; câu trùng file thì giữ 1   💻 adapter.py:190-215
├─ BƯỚC 2  Bulk pass: provider không có synthesize_srt → BỎ QUA            💻 adapter.py:234
├─ BƯỚC 3  Pass 1: ThreadPoolExecutor(8 luồng) chia N câu                 💻 adapter.py:262, :153
│            │
│            │   luồng 1   luồng 2   ...   luồng 8      ← mỗi luồng lấy 1 câu, xong lấy câu tiếp
│            │      ▼         ▼               ▼
│            │   _synthesize_one(câu)                    💻 adapter.py:81
│            │      ▼
│            │   GoogleVipTTSProvider.synthesize()       🆕
│            │      ├─ (a) text ≤ 5000 bytes?  giọng thuộc gói VIP?
│            │      ├─ (b) limiter.wait()   ← cửa sổ 60s: còn lượt thì đi ngay; hết lượt thì ngủ tới cửa sổ sau
│            │      ├─ (c) POST Google  ~0.5–1.2s  → {"audioContent": base64 WAV}
│            │      └─ (d) ghi seg_XXX.mp3  (nội dung là WAV, xem §5)
│            │      ▼
│            │   convert_to_wav → seg_XXX.wav 48 kHz stereo   💻 adapter.py:112
│            │   → luồng rảnh, lấy câu tiếp theo
│            │
├─ BƯỚC 4  Pass 2: câu lỗi chạy lại với 4 luồng (8 // 2)    💻 adapter.py:272-291
└─ BƯỚC 5  Kiểm đếm: thiếu ≥ 1 câu → TTSError, fail cả job   💻 adapter.py:295-330
```

### 1.3 Trace từng bước, kiểu debug

Log có 💻 là log đang có sẵn trong adapter; log có 🆕 là log của provider mới. Mốc thời gian lấy từ mô phỏng [`window_timeline_demo.py`](google_cloud_tts_tests/window_timeline_demo.py) (Google giả định 1.2s/câu) và từ các lần chạy thật ghi ở §1.5.

#### BƯỚC 1: Lọc cache (t = 0.00s)
```
💻 TTS engine start: total=200 cached=0 pending=200 provider=google_vip workers=8
```
- Adapter duyệt các câu (💻 `adapter.py:190-215`):
  - Text rỗng → bỏ.
  - File `.wav` đích đã tồn tại và có độ dài > 0 (`_is_ready`, 💻 `adapter.py:72`) → tính `cached`, **không gọi Google, không tốn tiền**.
  - Hai câu có cùng `filename` (cùng text + giọng + tham số) → chỉ giữ câu đầu.
- **Chạy lại** sau khi sửa 5 câu thì `cached=195 pending=5`, chỉ 5 câu bị gửi đi. 🧪 T4: chạy lại 15 câu thì `cached=15 pending=0`, 0 request.

#### BƯỚC 2: Bulk pass (t = 0.00s)
- 💻 `adapter.py:234`: `bulk = getattr(tts, "synthesize_srt", None)`. Provider Google không có method này → `None` → **bỏ qua**. (Google không có cơ chế bulk; xem [`google_cloud_tts.md`](google_cloud_tts.md) mục 1.)

#### BƯỚC 3: Pass 1, 8 luồng bắn liên tục trong cửa sổ đầu (t = 0 → khoảng 26s)
```
💻 TTS pass1: segments=200 workers=8 provider=google_vip
🆕 GoogleTTS vip waited=0.00s text='Hôm nay chúng ta…'      ← x8, cả 8 luồng gửi ngay lúc 0.00
```
- 8 luồng gửi 8 câu **cùng lúc** ở t=0. Cửa sổ mở từ request đầu tiên. Luồng nào xong thì lấy câu kế tiếp và gửi ngay, vì cửa sổ còn lượt.
- 192 câu còn lại nằm trong hàng đợi của pool, mỗi câu chỉ là 1 dict text.

**Bên trong 1 câu** (câu 1, t = 0.00 → khoảng 1.2s):
```
💻 [BE TTS synthesis check] line=1 cache_file=seg_001.wav text='Hôm nay chúng ta...' cache_hit=False   (adapter.py:94)
💻 adapter gọi tts.synthesize(SpeechRequest(text, "vi", voice), seg_001.mp3)                     (adapter.py:101)
🆕 (a) text.encode("utf-8") = 96 bytes ≤ 5000 ✔ ; token[2] "Chirp3" ∈ models của VIP ✔
🆕 (b) limiter.wait() → cửa sổ còn lượt (count 1/180) → đi ngay
🆕 (c) POST {base_url}/text:synthesize  (header X-Goog-Api-Key, audioConfig LINEAR16)
       ← request MỞ (~1 MB)   ... ~1.2s ...   ← 200 {"audioContent": "UklGR..."}
🆕 (d) decode → ghi seg_001.mp3 (WAV 24 kHz)   ← request ĐÓNG, RAM trả lại
🆕 GoogleTTS vip ok took=1.21s bytes=301524
💻 convert_to_wav(seg_001.mp3 → seg_001.wav 48 kHz stereo) ; xoá seg_001.mp3       (adapter.py:112)
```
(Provider không biết số thứ tự câu vì `SpeechRequest` chỉ có text/language/voice, nên log in 30 ký tự đầu; số câu nằm ở log `[BE TTS synthesis check]` ngay trước đó.)

#### Hết lượt cửa sổ đầu (câu 181, t khoảng 26.4s), đây là chỗ khác cách cũ
```
câu 180 luồng 4: tới 26.40s → ngủ  0.00s → GỬI 26.40s     ← lượt thứ 180 của cửa sổ [0, 60)
câu 181 luồng 5: tới 26.40s → ngủ 33.60s → GỬI 60.00s     ← hết lượt → đặt chỗ ở cửa sổ [60, 120), ngủ tới 60s
câu 182 luồng 6: tới 26.40s → ngủ 33.60s → GỬI 60.00s     ← luồng tới SAU cũng phải ngủ (xem "bẫy" §1.7)
...
câu 188 luồng 4: tới 27.60s → ngủ 32.40s → GỬI 60.00s
🆕 GoogleTTS vip waited=33.60s text='…'
```
- Trong khoảng 27.6s → 60s: **cả 8 luồng đều đang ngủ**, không có request nào mở, RAM gần như không tăng.
- Lúc 60s: 8 luồng thức dậy, gửi 8 câu cùng lúc, cửa sổ mới [60, 120) bắt đầu đếm.

#### Câu cuối
```
câu 200 luồng 4: tới 62.40s → GỬI 62.40s → có audio 63.60s
💻 TTS progress: 200/200
💻 TTS engine done: 200/200 ok
```

#### BƯỚC 4: Khi có câu lỗi (bình thường không xảy ra)
```
Lớp 1 — trong provider 🆕 (§3.3), tối đa 2 lần:
   503 / lỗi mạng  → ngủ 2s  → thử lại (vẫn đi qua cửa sổ)
   429             → ngủ 60s → thử lại (chỉ xảy ra khi process/máy khác dùng chung key, hoặc server restart giữa cửa sổ)
   400/401/403/404 → KHÔNG thử lại (giọng sai, text quá dài, key sai)
   hết lượt        → TTSError(câu chung, không có tên vendor)

Lớp 2 — adapter 💻:
💻 TTS failed pass1 segment (Câu thứ 57...): <lỗi>        (adapter.py:173)
💻 TTS pass2 retry: 1 segment(s)                           (adapter.py:274)
   → chạy lại câu 57 với max(1, 8 // 2) = 4 luồng             (adapter.py:284)
```

#### BƯỚC 5: Kiểm đếm (💻 `adapter.py:295-330`)
```
✔ đủ file .wav  → 💻 TTS engine done: 200/200 ok
✘ thiếu ≥ 1 câu  → 💻 "TTS thiếu 1/200 đoạn (…)" → TTSError → run_tts map lại câu thiếu cho UI   (studio_nodes.py:361-)
```
Studio luôn chạy `strict=True` (💻 `studio_nodes.py:357`): **thiếu 1 câu là fail cả job**, nên Lớp 1 phải thử lại cho chắc.

### 1.4 Nhiều job cùng lúc

`limiter` là **class attribute**: mọi instance của cùng một gói dùng chung **một** cửa sổ. Điều này bắt buộc, vì 💻 `provider_for()` tạo instance mới cho mỗi job.

```
Job A (VIP): 8 luồng ─┐
                      ├──► cửa sổ VIP (180 câu / 60s) ──► Google quota Chirp3 (200/phút)
Job B (VIP): 8 luồng ─┘

Job C (Bình dân): 8 luồng ──► cửa sổ Bình dân (900 câu / 60s) ──► Google quota chung (1000/phút)
```
- A và B **chia nhau** 180 lượt mỗi phút. Ai tới trước dùng trước; hết lượt thì cả hai cùng ngủ tới phút sau. Tổng không vượt quota.
- A + B có tối đa 16 request mở cùng lúc (8 luồng × 2 job), khoảng +16 MB.
- C có cửa sổ riêng, vì Google tính quota riêng theo loại giọng (🧪 lúc Chirp3 bị 429 thì giọng loại khác vẫn 200).
- Cửa sổ chỉ có hiệu lực **trong 1 process**. Đủ, vì TTS chạy trong 1 process uvicorn (💻 `Dockerfile:89` không có `--workers`; `project_queue.py` 1 thread; `COMPUTE_SERVICES` không có TTS). Restart server giữa cửa sổ sẽ làm mất bộ đếm, nên RPM đặt **thấp hơn quota** (180 < 200), còn retry 429 là lớp dự phòng.

#### 1.4.1 Hai video bấm lồng tiếng cùng lúc: audio có lẫn không, có chờ nhau không?

**Audio không bao giờ lẫn giữa 2 video.** Mỗi video có luồng, danh sách câu và thư mục riêng. Chỗ dùng chung duy nhất là bộ đếm `limiter`.

| Chỗ giữ audio về đúng video | Code |
|---|---|
| Mỗi thao tác lồng tiếng chạy trong **1 luồng riêng**, thư mục riêng `<project>/studio/<operation_id>` | 💻 `studio_operations.py:1690` (`Thread(name=f"studio-operation-{id}")`), `:1892` |
| Mỗi câu có **đường dẫn file đích định sẵn** trước khi gửi: `<project>/studio/tts-raw-cache-v1/<provider>/dubb-<md5(ngôn ngữ-text-giọng-…)>.wav` | 💻 `tts_services/queue_builder.py:126-142`, `studio_nodes.py:294` |
| `requests.post` **đồng bộ**: luồng gửi đứng chờ trên chính kết nối đó, response về **đúng luồng, đúng lời gọi**; `output_path` là biến cục bộ của câu đó. Không cần bảng nối `request_id` như Vbee (`vbee_callbacks`) | 💻 `adapter.py:81-101`, 🆕 `google_cloud.py:141-163` |
| Gắn file ngược về từng câu của video: `queue_by_line` → `synth_by_id[id câu]` → chép vào `segments/segment_0001.wav` của thao tác đó | 💻 `studio_nodes.py:397-437` |

**Hai video chạy song song, không xếp hàng theo video.** Nhưng chúng dùng chung **một hạn mức 180 câu/phút**, theo kiểu **ai tới trước dùng trước** (không chia đều).

🧪 Đo bằng luồng thật + đúng logic cửa sổ, thời gian thu nhỏ 10 lần rồi nhân lại ([`two_jobs_demo.py`](google_cloud_tts_tests/two_jobs_demo.py)). Mỗi video 8 luồng như adapter, Google giả 0.6s/câu (số đo thật khi 8 luồng):

| Tình huống | Video 1 phút (12 câu) | Video 10 phút |
|---|---|---|
| **A.** Video 10 phút = 150 câu, video 1 phút bấm sau 5s | xong trong **1.2s**, không chờ | 11.6s, không chờ |
| **B.** Video 10 phút = 300 câu, video 1 phút bấm sau 5s | xong trong **1.2s**, không chờ | 70.3s (8 luồng ngủ khoảng 47s chờ phút sau) |
| **C.** Video 10 phút = 300 câu, video 1 phút bấm sau **20s** (cửa sổ đã hết lượt) | **41.2s**, ngủ 40s ⚠️ | 69.1s |
| **D.** Chỉ video 1 phút (để so) | 1.2s | — |

Kết luận:
- **Thường gặp (A, B):** tổng số câu trong phút đó dưới 180 → cả hai đi ngay, video ngắn không chậm gì. Ở B, video ngắn chen vào lúc cửa sổ còn lượt; chính video dài mới là bên phải chờ phút sau.
- **Xấu (C):** video dài đã dùng hết 180 lượt của phút hiện tại → video bấm sau phải ngủ tới phút sau (41s thay vì 1.2s).
- ⚠️ Giả định số câu: khoảng 885 ký tự lời/phút (🧪 `burst_test.py`), khoảng 60–90 ký tự/câu → video 10 phút khoảng 100–150 câu. Vậy phần lớn rơi vào **A**; C chỉ xảy ra khi một video > 180 câu **và** video khác bấm đúng lúc cửa sổ vừa hết.
- Nếu C hay xảy ra: (1) **xin tăng quota Chirp3** trong [Console › Quotas](https://console.cloud.google.com/iam-admin/quotas?service=texttospeech.googleapis.com) rồi tăng `GOOGLE_TTS_VIP_RPM`, không phải sửa code; (2) chia lượt công bằng theo video: phức tạp hơn, chưa làm.

### 1.5 Bảng số liệu

| | VIP (180 câu / 60s) | Bình dân (900 câu / 60s) | Nguồn |
|---|---|---|---|
| Request mở cùng lúc / job | ≤ 8 (= số luồng) | ≤ 8 | 💻 `adapter.py:65` |
| RAM tăng thêm / job | khoảng +8 MB | khoảng +8 MB | 🧪 khoảng 1 MB/request |
| 15 câu | **2.4s** (🧪 chạy thật qua adapter, 0 lỗi 429) | 1.7s (🧪 T4, lúc còn dùng cổng cũ) | |
| 200 câu | khoảng 63.6s (mô phỏng: 180 câu đầu xong khoảng 27.6s, 20 câu sau chờ tới 60s) | khoảng 30s (mô phỏng, giới hạn bởi 8 luồng) | `window_timeline_demo.py` |
| 300 / 400 câu, giới hạn 200 | 🧪 68.6s / 77.0s, **0 lỗi 429** | — | `window_vs_pacer_test.py` |
| 1 request | khoảng 0.5–1.2s | 0.3–0.6s | 🧪 `google_cloud_tts.md` §1.8 |

⚠️ **Đánh đổi của cửa sổ 60s:** job **≤ RPM câu** xong nhanh (chỉ phụ thuộc 8 luồng). Job **vượt RPM một chút** thì phần dư phải chờ tới hết phút (200 câu với giới hạn 180: câu 181–200 ngủ khoảng 33s), nên tổng thời gian gần bằng cách cũ. Job lớn hơn nữa thì nhanh hơn cách cũ.

### 1.6 Hỏi nhanh (cho người hoặc agent đọc lại)

| Câu hỏi | Trả lời |
|---|---|
| Có poll / gọi history như Vbee, Vibi không? | **Không.** Response của `POST` chứa luôn audio. |
| Có bao giờ mở 200 request cùng lúc không? | **Không.** Tối đa 8 luồng/job, nên tối đa 8 request mở mỗi job. |
| Câu đang chờ cửa sổ sau có tốn RAM không? | Không đáng kể: nó là luồng đang `sleep`, chưa gửi gì. |
| Vì sao provider nhận đường dẫn `.mp3` mà ghi WAV? | Adapter luôn đặt tên `.mp3` (💻 `adapter.py:99`); ffmpeg đọc theo nội dung (🧪 §5). |
| Muốn nhanh hơn? | Tăng `GOOGLE_TTS_VIP_RPM`, nhưng **phải dưới quota** (200). Cao hơn thì xin tăng quota trong Console trước. |
| Thấy 429 trong log? | Có process/máy khác dùng chung key, hoặc server vừa restart giữa cửa sổ. Provider tự chờ 60s rồi thử lại; nếu lặp lại thì giảm RPM hoặc tách key. |
| Thấy log `waited=33.60s`? | Bình thường: cửa sổ phút này hết lượt, luồng đang chờ phút sau. |
| Thấy "Giọng không thuộc gói này"? | FE gửi giọng Chirp3 kèm gói `economy` (hoặc ngược lại). Chặn có chủ đích, vì giá hai gói khác nhau. |
| Job fail "TTS thiếu N/M đoạn"? | Có câu lỗi cả 2 lớp thử lại. Xem log `TTS failed pass1/pass2 segment`. |
| Studio báo `pricing_not_found`? | DB thiếu dòng giá `tts.google_*`. Chạy seed giá (file task, T6 → "Sau khi merge"). |

### 1.7 Cửa sổ 60s: chạy thế nào theo thời gian

**Code (🆕 `google_cloud.py`, `_MinuteWindow.wait`):**
```python
with self._lock:
    now = time.monotonic()
    if self._start is None or now >= self._start + 60:        # cửa sổ cũ hết → mở cửa sổ mới từ bây giờ
        self._start, self._count = now, 0
    if self._count >= getattr(settings, self._rpm_setting):     # nếu vượt quá N câu → đặt chỗ ở cửa sổ kế tiếp
        self._start, self._count = self._start + 60, 0
    self._count += 1
    sleep_for = max(0.0, self._start - now)                    # > 0 khi chỗ của mình ở cửa sổ tương lai
time.sleep(sleep_for)
```
Đọc bằng lời:
1. Chưa có cửa sổ, hoặc cửa sổ cũ đã quá 60s → **mở cửa sổ mới tính từ bây giờ**.
2. Cửa sổ hiện tại đã đủ `RPM` câu → **dời cửa sổ sang 60s sau** và đếm lại từ 0.
3. Ghi nhận 1 câu vào cửa sổ (của hiện tại hoặc của tương lai).
4. Nếu cửa sổ của mình bắt đầu trong tương lai → **ngủ tới lúc đó**. Còn không thì đi ngay.

**⚠️ Bẫy (đã dính khi test lần đầu):** nếu chỉ luồng *chạm giới hạn* ngủ, còn các luồng tới *sau* thấy bộ đếm = 0 và **bắn luôn**, thì mọi câu còn lại bay đi ngay. 🧪 Bản lỗi: 299 câu gửi trong 20s, **96 lần 429**. Bản đúng: mọi luồng có chỗ ở cửa sổ tương lai đều tính `sleep_for = start - now` và ngủ. Test [`test_window_sends_the_limit_then_books_the_next_window`](../../tool-reup-video/backend/tests/test_google_tts.py) giữ đúng điều này: giới hạn 2, 5 lượt gọi cùng lúc thì ngủ **0, 0, 60, 60, 120**.

**Timeline mô phỏng: 200 câu, giới hạn 180, 8 luồng, Google 1.2s/câu** (🧪 `window_timeline_demo.py 200 180`, dùng đúng class trong repo, đồng hồ giả):
```
câu   1 luồng 1: tới   0.00s → ngủ  0.00s → GỬI   0.00s → có audio   1.20s
...     (câu 1–8 gửi cùng lúc ở 0.00s; mỗi luồng xong là lấy câu kế, gửi ngay)
câu 177 luồng 1: tới  26.40s → ngủ  0.00s → GỬI  26.40s → có audio  27.60s
câu 180 luồng 4: tới  26.40s → ngủ  0.00s → GỬI  26.40s → có audio  27.60s   ← lượt cuối của cửa sổ [0,60)
câu 181 luồng 5: tới  26.40s → ngủ 33.60s → GỬI  60.00s → có audio  61.20s   ← hết lượt → chờ cửa sổ [60,120)
câu 182 luồng 6: tới  26.40s → ngủ 33.60s → GỬI  60.00s → có audio  61.20s
câu 183 luồng 7: tới  26.40s → ngủ 33.60s → GỬI  60.00s → có audio  61.20s
câu 184 luồng 8: tới  26.40s → ngủ 33.60s → GỬI  60.00s → có audio  61.20s
câu 185 luồng 1: tới  27.60s → ngủ 32.40s → GỬI  60.00s → có audio  61.20s   ← luồng 1 xong câu 177 rồi cũng phải chờ
...
câu 188 luồng 4: tới  27.60s → ngủ 32.40s → GỬI  60.00s → có audio  61.20s
câu 189 luồng 1: tới  61.20s → ngủ  0.00s → GỬI  61.20s → có audio  62.40s   ← cửa sổ mới còn lượt → đi ngay
...
câu 200 luồng 4: tới  62.40s → ngủ  0.00s → GỬI  62.40s → có audio  63.60s
xong câu 200 lúc 63.6s | request mở cùng lúc tối đa 8
```

**Đo thật trên Google** (🧪 `window_vs_pacer_test.py`, Chirp3-HD, 8 luồng, giới hạn 200, không retry 429 để đếm thẳng):

| Số câu | Số câu gửi theo từng 10s | Kết quả |
|---|---|---|
| 300 | 0–10s: 131 · 10–20s: 69 · 60–70s: 100 | 300/300, **0 lỗi 429**, xong 68.6s, câu 200 xong 16.3s |
| 400 | 0–10s: 131 · 10–20s: 69 · 60–70s: 123 · 70–80s: 77 | 400/400, **0 lỗi 429**, xong 77.0s. Cửa sổ 2 nhận đủ 200 câu ngay ở giây 60 |

Google thật trả nhanh hơn mô phỏng (khoảng 0.6s/câu khi 8 luồng), nên 200 câu đầu xong trong 16s thay vì 30s.

**So với cách cũ (cổng rải 0.33s, đã bỏ):**

| | Cổng rải đều (cũ) | Cửa sổ 60s (hiện tại) |
|---|---|---|
| Ý tưởng | 2 lần gửi cách nhau 60/RPM giây | Tối đa RPM câu mỗi 60s, gửi nhanh nhất có thể |
| 200 câu (giới hạn 200) | khoảng 67s | **16.3s** 🧪 |
| Request mở cùng lúc | 3–4 | ≤ 8 (số luồng) |
| Lỗi 429 | 0 | 0 🧪 |
| Code | khoảng 8 dòng | khoảng 10 dòng |

---

## 2. File thay đổi

| File | Việc | Mẫu tham chiếu |
|---|---|---|
| `backend/app/core/config.py` | +5 setting (gồm `google_tts_base_url`) | khối `vibi_*` (💻 `config.py:387-409`) |
| `backend/app/pipeline/tts_providers/google_cloud.py` | **mới**: 1 base class + 2 subclass | `vbee.py` (`VbeeTTSProvider` / `VbeeCommunityTTSProvider`) |
| `backend/app/pipeline/tts_providers/__init__.py` | import, `__all__`, 2 dòng `_PICKER_PROVIDERS` | các dòng vbee/vibi |
| `backend/app/domain/workflows.py` | `TTSProvider` +2 giá trị | `VIBI_COMMUNITY` |
| `backend/app/services/billing_pricing.py` | seed `tts.google_vip`, `tts.google_economy` | seed `tts.vibi` (💻 `billing_pricing.py:128`) |
| `backend/app/application/studio_operations.py` | `_PROCESSING_PRICING` +2 dòng | 💻 `studio_operations.py:95` |
| `backend/.env`, `backend/.env.example` | +2 biến RPM | |
| `backend/tests/test_google_tts.py` | **mới** | |
| `backend/app/services/free_tier.py` | `FREE_PROVIDERS` +2 | |
| `backend/tests/test_projects_api.py`, `backend/tests/test_free_tier.py` | cập nhật danh sách picker (paid và free), thêm `"google"` vào danh sách chữ vendor bị cấm | 💻 `test_projects_api.py:240-249`, `test_free_tier.py:179-186` |
| `frontend/src/i18n/locales/{vi,en}.json` | label `vip` / `economy` ở 3 chỗ | 💻 `vi.json:295-301, 3528-3533, 3805-3809` |
| `frontend/src/components/wallet/usagePricingCatalog.ts`, `chargeFormat.ts` | thêm `tts.vip`, `tts.economy` | 💻 `usagePricingCatalog.ts:17-26`, `chargeFormat.ts:20-28` |

**Không đổi:** adapter, `/tts/sample`, `VoiceSelectDropdown`, schema DB. `tts_provider` là string, validate qua registry (💻 `schemas.py:1080` `PublicTTSProvider` → `resolve_provider_id`).

---

## 3. Backend chi tiết

### 3.1 `config.py`

```python
# --- Google Cloud TTS (gói VIP = Chirp3-HD, Bình dân = Standard) ---
self.google_tts_api_key = os.getenv("GOOGLE_TTS_API_KEY", "").strip()
self.google_tts_voice = os.getenv("GOOGLE_TTS_VOICE", "").strip()
# Tự rải request dưới quota project (Chirp3 200/phút, còn lại 1000/phút).
self.google_tts_vip_rpm = max(1, int(os.getenv("GOOGLE_TTS_VIP_RPM", "180")))
self.google_tts_economy_rpm = max(1, int(os.getenv("GOOGLE_TTS_ECONOMY_RPM", "900")))
```
Base URL đọc từ `settings.google_tts_base_url` (env `GOOGLE_TTS_BASE_URL`, mặc định `https://texttospeech.googleapis.com/v1`), theo pattern `vibi_base_url`; provider nhận qua `__init__(api_key, base_url)`.

`.env` / `.env.example`, thêm vào khối Google đã có:
```env
GOOGLE_TTS_VIP_RPM=180        # gói VIP (Chirp3-HD), quota Google 200/phút/project
GOOGLE_TTS_ECONOMY_RPM=900    # gói Bình dân (Standard), quota 1000/phút/project
```

### 3.2 `google_cloud.py`: cấu trúc

```python
_MAX_TEXT_BYTES = 5000            # 📄 quotas#content_limits, không tăng được
_SAMPLE_URL = "https://docs.cloud.google.com/static/text-to-speech/docs/audio/{}.wav"
_BUSY = "Hệ thống giọng đọc đang quá tải, vui lòng thử lại sau ít phút."   # message lên FE, không tên vendor


class _MinuteWindow:
    """Tối đa rpm câu mỗi cửa sổ 60s, gửi nhanh nhất có thể; hết lượt thì ngủ tới cửa sổ sau.
    Code đầy đủ + giải thích từng dòng: §1.7."""
    def wait(self) -> float: ...   # trả về số giây đã ngủ (để log)


class GoogleCloudTTSProvider(BaseTTSProvider):   # KHÔNG @register_provider — chỉ là base
    models: tuple[str, ...]      # token thứ 3 của voice name: vi-VN-<Chirp3>-HD-Aoede
    limiter: _MinuteWindow

    def synthesize(self, request, output_path, attempts=2) -> Path: ...
    def list_voices(self, language_code=None) -> list[dict]: ...


@register_provider
class GoogleVipTTSProvider(GoogleCloudTTSProvider):
    name = "google_vip"
    models = ("Chirp3",)
    limiter = _MinuteWindow("google_tts_vip_rpm")


@register_provider
class GoogleEconomyTTSProvider(GoogleCloudTTSProvider):
    name = "google_economy"
    models = ("Standard",)
    limiter = _MinuteWindow("google_tts_economy_rpm")
```

- `limiter` là **class attribute**: mọi instance cùng gói dùng chung một cửa sổ. Chỗ này quan trọng, vì 💻 `provider_for()` tạo instance mới mỗi lần gọi.
- RPM đọc từ `settings` mỗi lần, nên test chỉ cần monkeypatch setting.
- `# ponytail: cửa sổ trong process — đủ vì TTS chạy 1 process uvicorn; nhiều process thì chuyển sang limiter dùng Redis/DB. Restart giữa cửa sổ làm mất bộ đếm, nên RPM đặt dưới quota.`

### 3.3 `synthesize()`

1. `text = request.text.strip()`. Rỗng thì `TTSError("Text rỗng…")`, giống 💻 `vibi.py:162`.
2. `len(text.encode("utf-8")) > _MAX_TEXT_BYTES` → `TTSError("Đoạn văn bản quá dài…")`, **không gọi API** (🧪 5.200 ký tự = 7.360 bytes → Google trả 400).
3. `voice = (request.voice or "").strip() or settings.google_tts_voice`. Rỗng thì `TTSError("Chưa chọn giọng")`.
4. **Kiểm tra giọng đúng gói:** `voice.split("-")[2] in self.models`, nếu không thì `TTSError("Giọng không thuộc gói này")`.
   Lý do: hai gói giá khác nhau ($30 so với $4–16 / 1M ký tự, 📄 [pricing](https://cloud.google.com/text-to-speech/pricing)). Nếu không kiểm tra, một request `economy` + giọng Chirp3 sẽ tiêu tiền VIP nhưng chỉ bị tính giá Bình dân.
5. Thiếu `settings.google_tts_api_key` → `log.error(...)` + `TTSError(_BUSY-like "…chưa sẵn sàng")`, giống 💻 `vibi.py:514-516`.
6. `languageCode = "-".join(voice.split("-")[:2])` (`vi-VN-Chirp3-HD-Aoede` → `vi-VN`; `cmn-CN-…` → `cmn-CN`). 📄 [định dạng tên](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#how_do_i_access_voices_in_supported_languages)
7. Vòng lặp tối đa 2 lần:
   - `waited = self.limiter.wait()` (`wait()` trả về số giây đã ngủ) → `log.info("GoogleTTS %s waited=%.2fs text=%r", tier, waited, text[:30])`
   - `requests.post(f"{self.base_url}/text:synthesize", headers={"X-Goog-Api-Key": key}, json={"input": {"text": text}, "voice": {"languageCode": lc, "name": voice}, "audioConfig": {"audioEncoding": "LINEAR16"}}, timeout=settings.tts_timeout)`
   - **200:** `output_path.write_bytes(base64.b64decode(body["audioContent"]))`. Nếu rỗng thì `TTSError`. Ghi `log.info("GoogleTTS %s ok took=%.2fs bytes=%d", …)` rồi return.
   - Mọi nhánh lỗi ghi `log.warning("GoogleTTS %s HTTP %s: %s", tier, status, body[:200])`, có tên vendor vì log chỉ dev đọc. `tier` = `"vip"` / `"economy"`.
   - Các dòng log này là thứ được dẫn trong trace §1.3.
   - **400/401/403/404:** fatal, không retry. `log.error` ghi body gốc; `TTSError` đưa lên FE dùng câu chung, không tên vendor. 🧪 Key sai và text quá dài đều trả **400**.
   - **429:** `sleep(60)` rồi thử lại. 🧪 Không có `Retry-After`, quota hồi sau khoảng 55–60s. Cửa sổ 60s đã chặn trước nên nhánh này chỉ là lớp dự phòng (process khác dùng chung key, hoặc restart giữa cửa sổ).
   - **5xx / lỗi mạng:** `sleep(2)` rồi thử lại.
   - Hết lượt → `TTSError(_BUSY)`.

**Message lên FE:** lỗi TTS hiện ở màn Studio (💻 commit `c2140b61` "show detail error studio"). Mọi `TTSError` trong file này **không chứa chữ Google/Chirp/Cloud**. Chi tiết gốc chỉ ghi vào `log`, theo đúng pattern 💻 `vibi.py:303-312`.

### 3.4 `list_voices(language_code)`

```python
params = {"languageCode": language_code} if language_code else {}
# 🧪 Google nhận mã ngắn: "vi" → 40 giọng vi-VN, "zh" → cmn-CN + cmn-TW, "en" → 260 giọng
GET f"{self.base_url}/voices"  (header key, timeout=settings.tts_timeout)
→ lọc v["name"].split("-")[2] in self.models
→ map:
{
  "id": name,                                   # vi-VN-Chirp3-HD-Aoede (cần nguyên để synthesize)
  "name": <tên hiển thị, xem dưới>,
  "description": None, "category": None, "age_group": None,
  "language": locale.split("-")[0],             # "vi"
  "language_code": locale,                      # "vi-VN"
  "gender": ssmlGender.lower(),                 # "female"/"male"
  "preview_url": _SAMPLE_URL.format(name),
}
```
Tên hiển thị không có chữ vendor:
- VIP: tên sao, lấy token cuối (`Aoede`, `Charon`…).
- Bình dân: `"Giọng " + letter`, ví dụ "Giọng B".

⚠️ `id` và `preview_url` vẫn để lộ Google. `id` phải giữ nguyên để synthesize; `preview_url` là quyết định D4. Muốn giấu hẳn thì làm sau, cùng lúc với preview riêng.

⚠️ File mẫu mới chỉ kiểm tra cho vi-VN (40/40). Ngôn ngữ khác, nếu thiếu file thì FE bắt `onerror` và dừng phát, không crash (💻 `VoiceSelectDropdown.tsx:135`).

Lỗi mạng hoặc HTTP khi lấy danh sách → `TTSError`, câu chung, giống 💻 `vibi.py:517-531`.

### 3.5 Registry, enum, billing

```python
# tts_providers/__init__.py — _PICKER_PROVIDERS (thứ tự render)
("google_economy", "economy", "Bình dân"),   # Bình dân đứng trước VIP (user chốt 2026-09-24)
("google_vip", "vip", "VIP"),
# + from .google_cloud import GoogleEconomyTTSProvider, GoogleVipTTSProvider ; thêm vào __all__
```
- `workflows.py`: `GOOGLE_VIP = "google_vip"`, `GOOGLE_ECONOMY = "google_economy"`.
- `billing_pricing.py`: 2 seed giống `tts.vibi` (`unit="character"`, `unit_size=1000`, `credits_per_unit=0`), **admin tự đặt giá** trên trang admin. Gợi ý theo giá vốn: VIP $30/1M, Bình dân $4/1M (Standard).
- `studio_operations.py`: `("tts","google_vip"): ("tts","tts.google_vip")`, `("tts","google_economy"): ("tts","tts.google_economy")`.
- FE nhận `tts.vip` / `tts.economy` nhờ 💻 `public_pricing_key()` sẵn có. Không cần code mới.
- `free_tier.FREE_PROVIDERS`: **thêm** `google_vip`, `google_economy`. User chốt 2026-09-24: tài khoản free (chưa nạp credit) dùng được luôn, giống Vbee/Vibi đang có trong danh sách.

---

## 4. Frontend

Chỉ có i18n và danh sách pricing key; picker tự nhận provider mới từ `/api/tts/providers`.

| File | Thêm |
|---|---|
| `vi.json` ~dòng 295 `…provider` | `"vip": "VIP"`, `"economy": "Bình dân"` |
| `vi.json` ~3528 `…tts` | `"vip": "Lồng tiếng AI (VIP)"`, `"economy": "Lồng tiếng AI (Bình dân)"` |
| `vi.json` ~3805 `…tts` (đơn vị) | `"vip"` / `"economy"`: `"Số ký tự lời lồng tiếng"` |
| `en.json` 3 chỗ tương ứng | `"VIP"`, `"Economy"`, `"AI voiceover (VIP)"`… |
| `usagePricingCatalog.ts` `DISPLAY_ORDER` | `'tts.vip'`, `'tts.economy'` sau `'tts.4kstudio'` |
| `chargeFormat.ts` `TASK_ICONS` | `'tts.vip': Mic`, `'tts.economy': Mic` |

Không đổi `AUTO_FLOW_DUB_PROVIDER` (vẫn là `standard` / Vbee).

---

## 5. Chi tiết kỹ thuật đã kiểm chứng

| Vấn đề | Kết luận | Nguồn |
|---|---|---|
| Adapter luôn truyền đường dẫn `.mp3`, mà Google trả WAV | Ghi bytes WAV vào file `.mp3` vẫn chạy: ffprobe nhận `format=wav` theo nội dung, `convert_to_wav` ra `pcm_s16le 48000 2ch` | 🧪 test 2026-09-24 · 💻 `adapter.py:99-112` |
| Vì sao chọn LINEAR16 mà không phải MP3 | MP3 của Google chỉ 32 kbps, còn LINEAR16 không nén | 📄 [AudioEncoding](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/AudioEncoding) |
| `get_audio_duration` | Trả **mili giây** (632 nghĩa là 0.63s, không phải 632s) | 💻 `audio_utils.py:136` |
| `/tts/sample` với Google | Không bị gọi, vì `preview_url` luôn có giá trị | 💻 `VoiceSelectDropdown.tsx:118-122` |
| Số request mở cùng lúc | ≤ 8 mỗi job (= số luồng adapter); cửa sổ 60s không giới hạn thêm | 💻 `adapter.py:65` |

`# ponytail:` comment ở chỗ ghi WAV: `WAV trong file .mp3 — adapter đặt tên, ffmpeg đọc theo nội dung; đổi adapter nhận suffix theo provider nếu có tool nào đọc theo đuôi file`.

---

## 6. Tests: `backend/tests/test_google_tts.py`

Monkeypatch `requests.post`/`requests.get` và `time.sleep`; không gọi mạng thật.

| Test | Kiểm |
|---|---|
| `test_synthesize_writes_decoded_audio` | 200 base64 → file đúng bytes; body gửi đi có `languageCode` lấy từ tên giọng, header `X-Goog-Api-Key` |
| `test_rejects_over_5000_bytes_without_calling_api` | 1.800 ký tự có dấu (> 5000 bytes) → `TTSError`, `post` không được gọi |
| `test_rejects_voice_of_other_tier` | `google_economy` + `vi-VN-Chirp3-HD-Aoede` → `TTSError`; `google_vip` + `vi-VN-Standard-A` → `TTSError`; `google_economy` + `vi-VN-Neural2-A` → `TTSError` |
| `test_400_is_not_retried` | `post` gọi đúng 1 lần |
| `test_429_waits_then_retries` | 429 rồi 200 → thành công, `sleep(60)` được gọi |
| `test_error_message_hides_vendor` | message của mọi `TTSError` không chứa `google`/`chirp`/`cloud` |
| `test_list_voices_splits_tiers` | danh sách giả 40 giọng → VIP 30, Bình dân 4 (chỉ Standard); `preview_url` đúng mẫu; `name` không có chữ vendor |
| `test_window_sends_the_limit_then_books_the_next_window` | Giới hạn 2, 5 lượt cùng lúc → ngủ 0 / 0 / 60 / 60 / 120 (giữ đúng "bẫy" §1.7) |
| `test_window_reopens_once_a_minute_has_passed` | Quá 60s thì cửa sổ mới mở, không ngủ; đầy lại thì chờ 60s |

Cập nhật test cũ:
- 💻 `test_projects_api.py::test_tts_provider_list`: danh sách id thêm `"vip"`, `"economy"`; tuple chữ vendor bị cấm thêm `"google"`.
- 💻 `test_free_tier.py:174-186`: danh sách gói tài khoản free thấy, thêm `vip`, `economy`.

---

## 7. Thứ tự làm và cách verify

1. `config.py` + `.env*` → verify: `python -c "from app.core.config import settings; print(settings.google_tts_vip_rpm)"` ra `180`
2. `google_cloud.py` + `test_google_tts.py` → verify: `pytest -q tests/test_google_tts.py` pass
3. Registry / enum / billing / studio_operations + free_tier + sửa 4 test cũ → verify: `pytest -q tests/test_billing_pricing.py tests/test_projects_api.py tests/test_free_tier.py tests/test_tts_providers.py tests/test_tts_engine_adapter.py`. Baseline có sẵn khoảng 105 test fail do thứ tự chạy, nên nếu fail thì chạy riêng từng test trước khi kết luận là regression.
4. Smoke thật (tốn khoảng 1–2k ký tự, nằm trong free tier):
   - `GET /api/tts/providers` có `vip`, `economy`, response không chứa chữ "google"
   - `GET /api/tts/voices?provider=vip&language_code=vi` ra 30 giọng; `economy` ra 4
   - Dub 1 project ngắn bằng mỗi gói; log có `GoogleTTS vip waited=…`, không có 429
5. FE: i18n + 2 file wallet → verify: `npm run build`; mở Studio thấy 2 gói, bấm nghe thử phát được file mẫu.
6. Dừng. **Không commit**: user tự đọc diff rồi commit.

---

## 8. Còn mở (không chặn code)

- Giá credits cho `tts.google_vip` / `tts.google_economy`: admin đặt sau khi deploy, mặc định 0.
- Preview riêng thay cho file mẫu Google (D4), user làm sau.
- Nhiều process hoặc nhiều môi trường dùng chung 1 key → cân nhắc limiter dùng chung (Redis) hoặc xin tăng quota ([Console › Quotas](https://console.cloud.google.com/iam-admin/quotas?service=texttospeech.googleapis.com)).
