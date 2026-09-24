# Architect: tích hợp Google Cloud TTS (gói VIP + Bình dân)

> Plan triển khai code. Viết 2026-09-24. Nghiên cứu, test và nguồn: [`google_cloud_tts.md`](google_cloud_tts.md).
> Repo: `tool-reup-video`, branch `feat/google-cloud-tts` từ `develop`. Làm backend trước UI.
> Ký hiệu nguồn: 📄 docs Google · 🧪 đã test thật · 💻 code hiện có trong repo
> **Chia task, checklist và code chuẩn (đã chạy thử 12/12 test + qua adapter thật):** [`google_cloud_tts_tasks.md`](google_cloud_tts_tasks.md). Snippet ở §3 file này là bản phác thảo; nếu lệch nhau thì theo file task.

---

## 0. Quyết định đã chốt

| # | Quyết định | Ghi chú |
|---|---|---|
| D1 | **2 gói.** **VIP** = 30 giọng Chirp3-HD. **Bình dân** = **4 giọng Standard-A/B/C/D**. | Tách giọng theo tên model trong voice name. 🧪 vi-VN có 30 Chirp3-HD / 2 Neural2 / 4 Wavenet / 4 Standard, nhưng **Neural2-X = Wavenet-X = Standard-X cho ra cùng một audio** (tương quan 1.0000, lệch ≤ 22/32768, test 2 câu; xem `google_cloud_tts.md` §1.9). Nên chỉ lấy Standard: rẻ nhất ($4/1M, free 4M), và không hiện 10 tên cho 4 giọng. |
| D2 | FE chỉ thấy public id `vip` / `economy`, label **"VIP"** / **"Bình dân"**. Không có chữ Google hay Cloud TTS. Admin thấy vendor key `google_vip` / `google_economy`. | Theo cơ chế sẵn có 💻 `_PICKER_PROVIDERS`, `public_provider()`, `public_pricing_key()` |
| D3 | **Giới hạn request/phút, rải đều**, mỗi gói một biến: `GOOGLE_TTS_VIP_RPM=180`, `GOOGLE_TTS_ECONOMY_RPM=900` | Quota 📄 [Chirp3 200, Neural2 1000, còn lại 1000](https://docs.cloud.google.com/text-to-speech/quotas#requests_limit). 🧪 RPM 180 thì tối đa **3** request mở cùng lúc, 260 câu **0 lỗi 429** (`burst_test.py B`) |
| D4 | Preview dùng file mẫu của Google: `preview_url = https://docs.cloud.google.com/static/text-to-speech/docs/audio/{voice}.wav` | 🧪 40/40 giọng vi-VN có file (HTTP 200). FE phát bằng `new Audio()` nên không cần CORS (💻 `VoiceSelectDropdown.tsx:124`). ⚠️ URL này lộ domain Google; user chấp nhận, sau này sẽ làm preview riêng. |
| D5 | Auth bằng API key, header `X-Goog-Api-Key` | 📄 [Use API keys › REST](https://docs.cloud.google.com/docs/authentication/api-keys-use#using-with-rest) · 🧪 mục 1.7 |
| D6 | Gọi đồng bộ `POST /v1/text:synthesize` cho mỗi câu. Không có `synthesize_srt`, không webhook, không poll. | 📄 [Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body) |

**Ngoài phạm vi:** Gemini-TTS, SSML/`<mark>`, pause tag, regional endpoint, preview tự sinh, sửa adapter.

---

## 1. Luồng chạy: 200 câu lồng tiếng đi qua hệ thống

> Mục này để người hoặc agent đọc lại mà hiểu toàn bộ đường đi của 1 job, không cần mở code.
> Ví dụ xuyên suốt: **200 câu, gói VIP** (Chirp3-HD, `GOOGLE_TTS_VIP_RPM=180`), `TTS_CONCURRENCY=8` (giá trị trong `backend/.env`).
> **`vi-VN-Chirp3-HD-Aoede` trong mục này chỉ là giọng ví dụ mà người dùng đã chọn trong picker, KHÔNG phải giọng mặc định của gói.** Gói không có giọng mặc định cứng (`GOOGLE_TTS_VOICE=""`).
>
> **Cách chia giọng:** cả hai gói gọi cùng `voices.list`, rồi lọc theo token thứ 3 của `name` (`vi-VN-<model>-…`):
> ```
> voices.list vi-VN (40 giọng)
>    ├─ token[2] == "Chirp3"                         → gói VIP       (30 giọng: Achernar … Zubenelgenubi)
>    └─ token[2] == "Standard"                          → gói Bình dân  (4 giọng: Standard-A..D)
>    (Neural2 / Wavenet bị bỏ: cùng audio với Standard nhưng Neural2 đắt gấp 4 — 🧪 §1.9 google_cloud_tts.md)
> ```
> Loại khác mà Google có ở ngôn ngữ khác (`Chirp-HD` đời cũ, `Studio`, `Polyglot`…) không khớp gói nào nên không hiện, có chủ đích: mỗi gói chỉ chứa loại giọng đã chốt giá.
> 💻 = code đã có sẵn, **không sửa**. 🆕 = code mới trong `google_cloud.py`.
> Số dòng tính theo commit `85c41ccf`.

### 1.1 Khái niệm cần nắm trước

| Khái niệm | Là gì | Ở đâu |
|---|---|---|
| **Câu / segment** | 1 dòng lời dub, gồm `text`, `filename` (đường dẫn `.wav` đích), `start_time`, `end_time` | item trong `queue` truyền vào `engine()` |
| **Luồng (thread)** | Công nhân chạy song song trong 1 job. Adapter tạo `min(TTS_CONCURRENCY, 8, số câu)` luồng | 💻 `adapter.py:65`, `:144`, `:153` |
| **Pacer / cổng** 🆕 | Bộ đếm **chung cho cả gói** (mọi job, mọi luồng): câu sau chỉ được gửi sau câu trước `60/RPM` giây. VIP 0.33s, Bình dân 0.067s | `_Pacer` (§3.2), class attribute của provider |
| **Request đang mở** | Đã gửi lên Google, đang chờ response. **Chỉ lúc này mới tốn RAM** (khoảng 1 MB/request: audio base64 khoảng 400 KB + luồng + socket) | 🧪 đo: 150 request mở cùng lúc thì +144 MB |
| **Đồng bộ** | 1 `POST` giữ kết nối khoảng 1.2s, response **chứa luôn audio**. Không có id, không poll, không tải link | 📄 [Response body](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/v1/text/synthesize#response-body) |

**Điều quan trọng nhất:** số luồng (8) ≠ số request đang mở. Phần lớn thời gian các luồng **ngủ ở cổng pacer**, nên số request thật sự đang mở chỉ khoảng **RPM ÷ 60 × 1.2s**, tức khoảng 3–4 với VIP (🧪 đo được tối đa 3–4, RAM +5 MB).

### 1.2 Sơ đồ tổng

```
Studio bấm "Lồng tiếng" (200 câu)
│
▼
studio_nodes.run_tts()                                    💻 studio_nodes.py:261
│  engine = create_tts_engine_callback(                   💻 studio_nodes.py:352, adapter.py:24
│      provider_name="google_vip", voice="vi-VN-Chirp3-HD-Aoede", strict=True)
│  engine(queue = 200 câu, language = "vi")               💻 studio_nodes.py:360
▼
adapter.engine()                                          💻 adapter.py:182
│
├─ BƯỚC 1  Lọc cache: câu đã có .wav thì bỏ qua; câu trùng file thì giữ 1   💻 adapter.py:190-215
├─ BƯỚC 2  Bulk pass: provider không có synthesize_srt → BỎ QUA            💻 adapter.py:234
├─ BƯỚC 3  Pass 1: ThreadPoolExecutor(8 luồng) chia 200 câu               💻 adapter.py:262, :153
│            │
│            │   luồng 1   luồng 2   ...   luồng 8      ← mỗi luồng lấy 1 câu, xong lấy câu tiếp
│            │      ▼         ▼               ▼
│            │   _synthesize_one(câu)                    💻 adapter.py:81
│            │      │  (cache check lần nữa, rồi gọi provider với đường dẫn .mp3)
│            │      ▼
│            │   GoogleVipTTSProvider.synthesize()       🆕
│            │      ├─ (a) text ≤ 5000 bytes?  giọng thuộc gói VIP?
│            │      ├─ (b) pacer.wait()   ← ⛩ CỔNG chung: cứ 0.33s cho 1 câu qua
│            │      ├─ (c) POST Google  ~1.2s  → {"audioContent": base64 WAV}
│            │      └─ (d) ghi seg_XXX.mp3  (nội dung là WAV, xem §5)
│            │      ▼
│            │   convert_to_wav → seg_XXX.wav 48 kHz stereo   💻 adapter.py:112
│            │   → luồng rảnh, lấy câu tiếp theo
│            │
├─ BƯỚC 4  Pass 2: câu lỗi chạy lại với 4 luồng (8 // 2)    💻 adapter.py:272-291
└─ BƯỚC 5  Kiểm đếm: thiếu ≥ 1 câu → TTSError, fail cả job   💻 adapter.py:295-330
```

### 1.3 Trace từng bước, kiểu debug

Log có 💻 là log đang có sẵn trong adapter; log có 🆕 là log sẽ thêm vào provider. Mốc thời gian lấy theo test thật (🧪 `burst_test.py B`: 260 câu Chirp3-HD, RPM 180, câu thứ 200 xong ở giây 67.5).

#### BƯỚC 1: Lọc cache (t = 0.00s)
```
💻 TTS engine start: total=200 cached=0 pending=200 provider=google_vip workers=8
```
- Adapter duyệt 200 câu (💻 `adapter.py:190-215`):
  - Text rỗng → bỏ.
  - File `.wav` đích đã tồn tại và có độ dài > 0 (`_is_ready`, 💻 `adapter.py:72`) → tính `cached`, **không gọi Google, không tốn tiền**.
  - Hai câu có cùng `filename` (cùng text + giọng + tham số) → chỉ giữ câu đầu.
- Lần đầu chạy thì `pending=200`. **Chạy lại** sau khi sửa 5 câu thì `cached=195 pending=5`, chỉ 5 câu bị gửi đi.

#### BƯỚC 2: Bulk pass (t = 0.00s)
- 💻 `adapter.py:234`: `bulk = getattr(tts, "synthesize_srt", None)`. Provider Google không có method này, nên `None` và **bỏ qua**.
- (Vibi dùng bước này để gửi cả SRT trong 1 request; Vbee dùng để bắn song song rồi chờ webhook. Google không cần, vì đã test là Google không có cơ chế bulk; xem [`google_cloud_tts.md`](google_cloud_tts.md) mục 1.)

#### BƯỚC 3: Pass 1, 8 luồng lấy việc (t = 0.00s)
```
💻 TTS pass1: segments=200 workers=8 provider=google_vip
```
- 💻 `adapter.py:153`: `ThreadPoolExecutor(max_workers=8)` nhận cả 200 câu. 8 luồng bắt đầu, **192 câu còn lại nằm trong hàng đợi của pool**, mỗi câu chỉ là 1 dict text (vài trăm byte).
- Cả 8 luồng lập tức chạy tới cổng pacer. Cổng xếp giờ xuất phát:
```
luồng 1 (câu 1): đi lúc t=0.00
luồng 2 (câu 2): đi lúc t=0.33   → ngủ 0.33s
luồng 3 (câu 3): đi lúc t=0.67   → ngủ 0.67s
...
luồng 8 (câu 8): đi lúc t=2.33   → ngủ 2.33s
🆕 GoogleTTS vip waited=0.00s text='Hôm nay chúng ta…'
🆕 GoogleTTS vip waited=0.33s text='Anh ấy mở cửa…'
...
(provider không biết số thứ tự câu vì SpeechRequest chỉ có text/language/voice,
 nên log in 30 ký tự đầu của text; số câu nằm ở log 💻 [BE TTS synthesis check] ngay trước đó)
```
- Luồng đang ngủ ở cổng thì **chưa gửi gì**, gần như không tốn RAM.

#### Bên trong 1 câu: câu 1 (t = 0.00 → khoảng 1.3s)
```
💻 [BE TTS synthesis check] line=1 cache_file=seg_001.wav text='Hôm nay chúng ta...' cache_hit=False   (adapter.py:94)
💻 adapter gọi tts.synthesize(SpeechRequest(text, "vi", voice), seg_001.mp3)                     (adapter.py:101)

🆕 (a) kiểm tra:
       text.encode("utf-8") = 96 bytes ≤ 5000 ✔        (quá thì TTSError ngay, không gọi API)
       voice "vi-VN-Chirp3-HD-Aoede" → token[2]="Chirp3" ∈ models của VIP ✔
🆕 (b) pacer.wait() → tới lượt ngay
🆕 (c) POST https://texttospeech.googleapis.com/v1/text:synthesize
         header X-Goog-Api-Key, body {input.text, voice{languageCode:"vi-VN", name}, audioConfig{LINEAR16}}
       ← request MỞ: bắt đầu giữ khoảng 1 MB
       ... khoảng 1.2s ...
       ← 200 {"audioContent": "UklGR..."}   (khoảng 400 KB base64)
🆕 (d) base64 decode → ghi seg_001.mp3 (khoảng 300 KB, nội dung WAV 24 kHz)
       ← request ĐÓNG: RAM trả lại
🆕 GoogleTTS vip ok took=1.21s bytes=301524

💻 convert_to_wav(seg_001.mp3 → seg_001.wav 48 kHz stereo, cắt khoảng lặng hai đầu)   (adapter.py:112)
💻 xoá seg_001.mp3
```
- Luồng 1 rảnh, lấy **câu 9** từ hàng đợi pool. Câu 8 đã đặt lượt 2.33, nên câu 9 được đi lúc **2.67**.

#### Nhịp ổn định (t khoảng 2s → 66s)
```
t=10.0s  →  3–4 câu đang ở trên Google (đã đo: tối đa 3–4)
            4–5 luồng còn lại ngủ ở cổng
            khoảng 27 câu đã xong
💻 TTS progress: 10/200 … 20/200 … 30/200        (adapter.py:179, cứ 10 câu log 1 lần)
```
- Mỗi giây có đúng **3 câu được gửi** (180/phút), và cũng khoảng 3 câu xong.
- RAM đứng yên khoảng **+5 MB** (🧪 đo với 8 luồng, RPM 180).
- Thanh tiến độ trên UI cập nhật sau mỗi câu xong, qua `on_progress` (💻 `adapter.py:163-168`).
- Google **không trả 429**, vì mình gửi dưới quota 200/phút của họ.

#### Câu cuối (t khoảng 66–68s)
```
câu 200 được đi lúc 199 × 0.33 = 66.3s → xong khoảng 67.5s
💻 TTS progress: 200/200
```

#### BƯỚC 4: Khi có câu lỗi (bình thường không xảy ra)
Có 2 lớp thử lại:
```
Lớp 1 — trong provider 🆕 (§3.3), tối đa 2 lần:
   503 / lỗi mạng  → ngủ 2s  → thử lại (vẫn qua cổng pacer)
   429             → ngủ 60s → thử lại (chỉ xảy ra khi có process/máy khác dùng chung key)
   400/401/403/404 → KHÔNG thử lại (giọng sai, text quá dài, key sai: thử nữa cũng vô ích)
   hết lượt        → TTSError(câu chung, không có tên vendor)

Lớp 2 — adapter 💻:
💻 TTS failed pass1 segment (Câu thứ 57...): <lỗi>        (adapter.py:173)
💻 TTS pass2 retry: 1 segment(s)                           (adapter.py:274)
   → chạy lại câu 57 với max(1, 8 // 2) = 4 luồng             (adapter.py:284)
```

#### BƯỚC 5: Kiểm đếm (💻 `adapter.py:295-330`)
```
✔ đủ 200 file .wav  → 💻 TTS engine done: 200/200 ok
✘ thiếu ≥ 1 câu      → 💻 "TTS thiếu 1/200 đoạn (fail_ratio=…): <đầu câu>" → TTSError
                        → run_tts map lại câu thiếu cho UI đánh dấu   (studio_nodes.py:361-)
```
Studio luôn chạy `strict=True` (💻 `studio_nodes.py:357`): **thiếu 1 câu là fail cả job**, không có chuyện âm thầm mất câu. Vì vậy Lớp 1 phải thử lại cho chắc.

### 1.4 Nhiều job cùng lúc

Pacer là **class attribute**: mọi instance của cùng một gói dùng chung. Điều này bắt buộc, vì 💻 `provider_for()` tạo instance mới cho mỗi job (`tts_providers/__init__.py`).

```
Job A (VIP): 8 luồng ─┐
                      ├──► ⛩ cổng VIP (180/phút) ──► Google quota Chirp3 (200/phút)
Job B (VIP): 8 luồng ─┘

Job C (Bình dân): 8 luồng ──► ⛩ cổng Bình dân (900/phút) ──► Google quota chung `RequestsPerMinutePerProject` (1000/phút)
```
- A và B chia nhau 180 câu/phút (mỗi job khoảng 90, nên chậm hơn), nhưng **tổng không vượt quota**, và vẫn chỉ 3–4 request mở.
- C có cổng riêng, không bị A/B làm chậm, vì Google tính quota riêng theo loại giọng (🧪 lúc Chirp3 bị 429 thì giọng loại khác vẫn 200).
- Cổng chỉ có hiệu lực **trong 1 process**. Đủ, vì TTS chạy trong 1 process uvicorn:
  - 💻 `Dockerfile:89` chạy `uvicorn` không có `--workers`.
  - 💻 `workers/project_queue.py` chạy 1 thread `project-worker` trong chính process đó.
  - 💻 `COMPUTE_SERVICES` không có TTS.
  - Nếu sau này có nhiều process, hoặc dev và prod dùng chung 1 key, thì quota bị chia và lớp retry 429 là lưới đỡ; xem §8.

### 1.5 Bảng số liệu

| | VIP (RPM 180) | Bình dân (RPM 900) | Nguồn |
|---|---|---|---|
| Khoảng cách giữa 2 request | 0.33s | 0.067s | 60 ÷ RPM |
| Request mở cùng lúc | 3–4 | khoảng 8 (bị giới hạn bởi 8 luồng) | 🧪 đo VIP; Bình dân ⚠️ ước tính |
| RAM tăng thêm | khoảng +5 MB | khoảng +10 MB ⚠️ | 🧪 đo VIP (8 luồng) |
| 200 câu mất | khoảng 67s | khoảng 20s ⚠️ (8 luồng × khoảng 1.2s/câu mới là giới hạn thật, không phải RPM) | 🧪 `burst_test.py B` (VIP) |
| 1 request | khoảng 1.2s (p95 1.35s) | 0.3–0.6s | 🧪 mục 1.8 của `google_cloud_tts.md` |

⚠️ Với gói Bình dân, 8 luồng × (1 ÷ khoảng 0.5s) ≈ 16 câu/giây ≈ 960/phút, nên thực tế sát trần 900. Giới hạn nào tới trước thì cái đó quyết định tốc độ.

### 1.6 Hỏi nhanh (cho người hoặc agent đọc lại)

| Câu hỏi | Trả lời |
|---|---|
| Có poll / gọi history như Vbee, Vibi không? | **Không.** Response của `POST` chứa luôn audio. |
| Có bao giờ mở 200 request cùng lúc không? | **Không.** Tối đa 8 luồng/job, và cổng pacer chỉ cho 3–4 request mở với VIP. |
| Câu đang chờ có tốn RAM không? | Không đáng kể. Nó chỉ là 1 dict text trong hàng đợi pool, hoặc 1 luồng đang `sleep` ở cổng. |
| Vì sao provider nhận đường dẫn `.mp3` mà ghi WAV? | Adapter luôn đặt tên `.mp3` (💻 `adapter.py:99`); ffmpeg đọc theo nội dung nên vẫn chạy (🧪 §5). |
| Muốn nhanh hơn? | Tăng `GOOGLE_TTS_VIP_RPM`, nhưng **phải dưới quota** (200). Muốn cao hơn thì xin tăng quota trong Console trước. |
| Thấy 429 trong log? | Có process hoặc máy khác đang dùng chung key/project. Provider tự chờ 60s rồi thử lại; nếu lặp lại thường xuyên thì giảm RPM hoặc tách key. |
| Thấy "Giọng không thuộc gói này"? | FE gửi giọng Chirp3 kèm gói `economy` (hoặc ngược lại). Chặn có chủ đích, vì giá hai gói khác nhau. |
| Job fail "TTS thiếu N/M đoạn"? | Có câu lỗi cả 2 lớp thử lại. Xem log `TTS failed pass1/pass2 segment` để biết lỗi gốc. |


---

## 2. File thay đổi

| File | Việc | Mẫu tham chiếu |
|---|---|---|
| `backend/app/core/config.py` | +4 setting | khối `vibi_*` (💻 `config.py:387-409`) |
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
Base URL để hằng số trong provider, không đưa ra env (không có nhu cầu đổi).

`.env` / `.env.example`, thêm vào khối Google đã có:
```env
GOOGLE_TTS_VIP_RPM=180        # gói VIP (Chirp3-HD), quota Google 200/phút/project
GOOGLE_TTS_ECONOMY_RPM=900    # gói Bình dân (Standard), quota 1000/phút/project
```

### 3.2 `google_cloud.py`: cấu trúc

```python
_URL = "https://texttospeech.googleapis.com/v1"
_MAX_TEXT_BYTES = 5000            # 📄 quotas#content_limits, không tăng được
_SAMPLE_URL = "https://docs.cloud.google.com/static/text-to-speech/docs/audio/{}.wav"
_BUSY = "Hệ thống giọng đọc đang quá tải, vui lòng thử lại sau ít phút."   # message lên FE, không tên vendor


class _Pacer:
    """Request sau cách request trước ít nhất 60/rpm giây, chung cho mọi thread."""
    def __init__(self, rpm_setting: str):
        self._rpm_setting, self._lock, self._next = rpm_setting, threading.Lock(), 0.0

    def wait(self) -> float:
        """Ngủ tới lượt mình; trả về số giây đã ngủ (để log)."""
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next)
            self._next = start + 60 / getattr(settings, self._rpm_setting)
        time.sleep(start - now)
        return start - now


class GoogleCloudTTSProvider(BaseTTSProvider):   # KHÔNG @register_provider — chỉ là base
    models: tuple[str, ...]      # token thứ 3 của voice name: vi-VN-<Chirp3>-HD-Aoede
    pacer: _Pacer

    def synthesize(self, request, output_path, attempts=2) -> Path: ...
    def list_voices(self, language_code=None) -> list[dict]: ...


@register_provider
class GoogleVipTTSProvider(GoogleCloudTTSProvider):
    name = "google_vip"
    models = ("Chirp3",)
    pacer = _Pacer("google_tts_vip_rpm")


@register_provider
class GoogleEconomyTTSProvider(GoogleCloudTTSProvider):
    name = "google_economy"
    models = ("Standard",)
    pacer = _Pacer("google_tts_economy_rpm")
```

- `pacer` là **class attribute**: mọi instance cùng gói dùng chung một nhịp. Chỗ này quan trọng, vì 💻 `provider_for()` tạo instance mới mỗi lần gọi.
- RPM đọc từ `settings` mỗi lần, nên test chỉ cần monkeypatch setting.
- `# ponytail: pacer trong process — đủ vì TTS chạy 1 process uvicorn; nhiều process thì chuyển sang limiter dùng Redis/DB.`

### 3.3 `synthesize()`

1. `text = request.text.strip()`. Rỗng thì `TTSError("Text rỗng…")`, giống 💻 `vibi.py:162`.
2. `len(text.encode("utf-8")) > _MAX_TEXT_BYTES` → `TTSError("Đoạn văn bản quá dài…")`, **không gọi API** (🧪 5.200 ký tự = 7.360 bytes → Google trả 400).
3. `voice = (request.voice or "").strip() or settings.google_tts_voice`. Rỗng thì `TTSError("Chưa chọn giọng")`.
4. **Kiểm tra giọng đúng gói:** `voice.split("-")[2] in self.models`, nếu không thì `TTSError("Giọng không thuộc gói này")`.
   Lý do: hai gói giá khác nhau ($30 so với $4–16 / 1M ký tự, 📄 [pricing](https://cloud.google.com/text-to-speech/pricing)). Nếu không kiểm tra, một request `economy` + giọng Chirp3 sẽ tiêu tiền VIP nhưng chỉ bị tính giá Bình dân.
5. Thiếu `settings.google_tts_api_key` → `log.error(...)` + `TTSError(_BUSY-like "…chưa sẵn sàng")`, giống 💻 `vibi.py:514-516`.
6. `languageCode = "-".join(voice.split("-")[:2])` (`vi-VN-Chirp3-HD-Aoede` → `vi-VN`; `cmn-CN-…` → `cmn-CN`). 📄 [định dạng tên](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd#how_do_i_access_voices_in_supported_languages)
7. Vòng lặp tối đa 2 lần:
   - `waited = self.pacer.wait()` (`wait()` trả về số giây đã ngủ) → `log.info("GoogleTTS %s waited=%.2fs text=%r", tier, waited, text[:30])`
   - `requests.post(f"{_URL}/text:synthesize", headers={"X-Goog-Api-Key": key}, json={"input": {"text": text}, "voice": {"languageCode": lc, "name": voice}, "audioConfig": {"audioEncoding": "LINEAR16"}}, timeout=settings.tts_timeout)`
   - **200:** `output_path.write_bytes(base64.b64decode(body["audioContent"]))`. Nếu rỗng thì `TTSError`. Ghi `log.info("GoogleTTS %s ok took=%.2fs bytes=%d", …)` rồi return.
   - Mọi nhánh lỗi ghi `log.warning("GoogleTTS %s HTTP %s: %s", tier, status, body[:200])`, có tên vendor vì log chỉ dev đọc. `tier` = `"vip"` / `"economy"`.
   - Các dòng log này là thứ được dẫn trong trace §1.3.
   - **400/401/403/404:** fatal, không retry. `log.error` ghi body gốc; `TTSError` đưa lên FE dùng câu chung, không tên vendor. 🧪 Key sai và text quá dài đều trả **400**.
   - **429:** `sleep(60)` rồi thử lại. 🧪 Không có `Retry-After`, quota hồi sau khoảng 55–60s. Pacer đã chặn trước nên nhánh này chỉ là lớp dự phòng.
   - **5xx / lỗi mạng:** `sleep(2)` rồi thử lại.
   - Hết lượt → `TTSError(_BUSY)`.

**Message lên FE:** lỗi TTS hiện ở màn Studio (💻 commit `c2140b61` "show detail error studio"). Mọi `TTSError` trong file này **không chứa chữ Google/Chirp/Cloud**. Chi tiết gốc chỉ ghi vào `log`, theo đúng pattern 💻 `vibi.py:303-312`.

### 3.4 `list_voices(language_code)`

```python
params = {"languageCode": language_code} if language_code else {}
# 🧪 Google nhận mã ngắn: "vi" → 40 giọng vi-VN, "zh" → cmn-CN + cmn-TW, "en" → 260 giọng
GET f"{_URL}/voices"  (header key, timeout=settings.tts_timeout)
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
("google_vip", "vip", "VIP"),
("google_economy", "economy", "Bình dân"),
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
| Số request mở cùng lúc | RPM 180 thì tối đa 3; adapter cũng giới hạn ≤ 8 luồng/job | 🧪 đo peak in-flight · 💻 `adapter.py:65` |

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
| `test_pacer_spaces_requests` | RPM=600, 5 lần `wait()` với sleep giả → tổng thời gian chờ ≈ 0.4s |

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
   - Dub 1 project ngắn bằng mỗi gói; log có `pacer`, không có 429
5. FE: i18n + 2 file wallet → verify: `npm run build`; mở Studio thấy 2 gói, bấm nghe thử phát được file mẫu.
6. Dừng. **Không commit**: user tự đọc diff rồi commit.

---

## 8. Còn mở (không chặn code)

- Giá credits cho `tts.google_vip` / `tts.google_economy`: admin đặt sau khi deploy, mặc định 0.
- Preview riêng thay cho file mẫu Google (D4), user làm sau.
- Nhiều process hoặc nhiều môi trường dùng chung 1 key → cân nhắc limiter dùng chung (Redis) hoặc xin tăng quota ([Console › Quotas](https://console.cloud.google.com/iam-admin/quotas?service=texttospeech.googleapis.com)).
