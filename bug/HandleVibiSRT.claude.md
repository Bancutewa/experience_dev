# HandleVibiSRT — gửi cả file SRT cho Vibi thay vì gọi từng câu

> Trạng thái: **PLAN** — chưa code gì. Đọc xong duyệt rồi mới làm.

## Tóm tắt

Đã chạy thật cả 3 cách trên cùng 1 file (`projects/49`, 20 câu, voice CapCut
`7264854897953083905`). Số dưới đây là đo, không phải ước lượng.

| | Luồng 1<br>gọi từng câu (hiện tại) | Luồng 2<br>lấy file Vibi ghép sẵn | Luồng 3<br>lấy `turn_audios[]` tự ghép |
|---|---|---|---|
| Số request | 20 | 1 | 1 |
| Thời gian | 35.7s | ~15s | **~17s** |
| Ký tự tính tiền | 961 | 961 | 961 |
| Credits | **20** | **10** | **10** |
| Chạy được? | 20/20 ✓ | ✓ | ✓ |

**Chọn luồng 3.** Rẻ bằng nửa luồng 1, nhanh gấp đôi, chất lượng bằng luồng 1 và
hơn luồng 2. Lý do ở mục "So 3 luồng" bên dưới.

Luồng 1 tốn gấp đôi credit vì Vibi làm tròn lên từng request: 20 câu ngắn ×
`ceil` = 20 credits, gửi gộp 1 lần chỉ 10.

**Nhưng có việc gấp hơn cả tối ưu này.** Bug thiếu field `provider` đã đốt
**17,369 credits / 410 task fail**, và **vẫn đang chảy máu hôm nay** (126 task).
Đó là T1 — sửa trước, độc lập với mọi thứ còn lại.

Việc cần làm cho phần tối ưu: thêm 1 nhánh cho Vibi trong `adapter.py` — gửi 1
lần, tải audio từng câu về, rồi **để phần còn lại của pipeline chạy y như cũ**.

---

## Đã đo được gì (không phải đoán)

Test trên 2 file thật: `projects/32` (51 câu) và `projects/49` (20 câu).

| Câu hỏi | Trả lời |
|---|---|
| Vibi có endpoint riêng cho SRT không? | **Không.** Nhét cả file vào field `text` của `POST /v1/text-to-speech/{voice_id}` là xong. Server tự nhận ra, trả `is_srt: true`. |
| Trả về cái gì? | `result.audio_url` = 1 file đã gộp + `result.turn_audios[]` = audio **từng câu**, mỗi câu 1 file. |
| Tính tiền thế nào? | Chỉ đếm chữ trong lời thoại, không tính timestamp. File 3675 byte → 1268 ký tự → 13 credits. |
| Câu dài hơn ô thời gian thì sao? | **Nén tempo cho vừa, không cắt chữ.** Đo được tới 2.19x. |
| Câu ngắn hơn ô thời gian? | Giữ tốc độ thường, chèn im lặng. Không kéo giãn. |
| `turn_audios[]` đã nén chưa? | **Chưa.** Là bản tốc độ tự nhiên. Chỉ file gộp `audio_url` mới bị nén. |
| Số câu có khớp không? | Khớp: 51/51 và 20/20, có field `index`. |
| `turn_audios[i]` khác gì file render từng câu? | **Không khác gì.** sha256 trùng khít **20/20**. Luồng 3 thay nguyên chỗ luồng 1. |
| Vibi có báo nó đã nén bao nhiêu không? | **Không.** `turn_audios[i]` chỉ có `url`, `speaker`, `index`. Cả response không có field speed/tempo/duration nào. |
| `export_transcript` lấy được timing không? | **Không.** Với task SRT nó bị bỏ qua — gửi `true`, metadata trả về `false`, không có `srt_url`. |
| Auth thế nào? | `xi-api-key` là đủ để tạo voice. Bearer/JWT chỉ dùng cho 2 endpoint cấp lại chính API key. |

Muốn biết tempo Vibi đã áp thì tự suy, khớp 20/20 với đo thật (lệch ≤ 0.06x):

```
tempo[i] = max(1.0, dài(turn_audios[i]) / (end[i] - start[i]))
```

Nhưng suy được cũng phải tải `turn_audios[]` về — tức là đã có đủ dữ liệu của
luồng 3 rồi, không cần file gộp nữa.

**Bẫy đã dính:** thiếu field `provider` thì Vibi mặc định chạy ElevenLabs. Voice
CapCut sẽ fail `"The selected voice was not found."` mà **vẫn trừ credit**
(mất 1268 credits một lần vì cái này). Phải gửi `provider` + `model_id`.

### ⚠️ SRT là tính năng KHÔNG CÓ TÀI LIỆU

Đọc hết `tian-context/libbrary/vibi_api_endpoints/tts/text-to-speech.yaml`
(251 dòng): field `text` chỉ ghi *"The text to convert to speech"*. Không một chữ
nào về SRT. `turn_audios` cũng không xuất hiện ở bất kỳ file docs nào — response
mẫu chỉ có `audio_url`.

Dấu vết duy nhất trong cả 35 file docs, `tts/retry-task.yaml:8`:

> "Supports regular TTS, **SRT**, and dialogue tasks."

Nghĩa là Vibi có khái niệm "SRT task" thật (khớp field `is_srt: true` đo được),
nhưng không công bố cách tạo. **Vibi có thể đổi hoặc bỏ mà không báo trước.**
Vì vậy T3 bắt buộc phải có fallback về đường gọi từng câu.

Docs có xác nhận 2 điều: `provider` **mặc định `elevenlabs`** (đúng bug T1), và
`export_transcript` là SRT *đầu ra*, "+15% credit" — không liên quan SRT đầu vào.

---

## So 3 luồng

**Luồng 2 và 3 là CÙNG một request.** `audio_url` và `turn_audios[]` nằm trong
cùng một response — không có endpoint riêng trả từng câu nhanh hơn. Khác nhau chỉ
ở chỗ tải file nào về và ai ghép.

### Luồng 3 vs luồng 1 — giống hệt nhau, chỉ khác cách lấy

`turn_audios[i]` trùng **sha256** với file render từng câu, cả 20/20. Nên đổi
sang luồng 3 không phải đánh đổi chất lượng gì cả: cùng đầu vào cho pipeline,
cùng đầu ra, chỉ ít request hơn và rẻ hơn một nửa.

### Luồng 3 vs luồng 2 — luồng 3 nén nhẹ tay hơn

Pipeline tính slot = start câu này → **start câu KẾ TIẾP**
(`studio_nodes.py:256-261`), tức ăn được cả khoảng lặng phía sau. Vibi chỉ dùng
mốc `end` của chính câu đó.

P49 câu 1: slot Vibi 1.72s → nén **2.19x**. Slot pipeline 2.72s → chỉ **1.42x**.

19 câu còn lại gần như y hệt vì P49 chỉ có đúng 1 câu có khoảng lặng. File khác
thì chênh nhiều hơn hẳn:

| File | Số câu | Câu có khoảng lặng phía sau | Chỗ thở pipeline được thêm |
|---|---:|---:|---:|
| P49 | 20 | 1 | 1.0s |
| **P32** | 51 | **12** | **44.5s** |

### Vì sao loại luồng 2 — 3 lý do

1. **Tempo mù.** Vibi không trả về nó đã nén bao nhiêu. Muốn biết vẫn phải tải
   `turn_audios[]` về đo — mà tải rồi thì dùng luôn luồng 3.
2. **Slot hẹp hơn** (mốc `end` thay vì tới câu kế) → nén nặng tay hơn.
3. **Không có trần.** Pipeline chặn 2.0x (`studio_nodes.py:271`), Vibi nén tới
   2.19x không hỏi ai.

Và lấy file gộp làm `voiceover.wav` thì mất sạch:

- `speedRatio` user tự chỉnh trong Studio (`studio_nodes.py:275`) → vô hiệu
- `fits_slot`, `slot_duration` trong `tts_manifest.json` → thành số bịa
- không còn `segments/segment_NNNN.wav` → player + regenerate 1 câu gãy

Nói gọn: dùng SRT mode để **giảm số request**, không phải để thay bước align.

File nghe đối chiếu (đã tạo sẵn):
`storage/projects/49/studio/op_4c18569d.../so_sanh_3_luong/` —
`luong2_vibi_ghep_san.mp3` vs `luong3_turn_audios_minh_ghep.mp3`, cả hai 40.40s.
Luồng 1 không có file riêng vì nguồn trùng byte với luồng 3.

---

## Chỗ sửa

Luồng hiện tại:

```
studio_operations.py:1153  run_tts(dubSegments, …)
  studio_nodes.py:156        ghi dub_input.srt   ← SRT sinh ra ở ĐÂY
  studio_nodes.py:178        run_process_dubbing(srt_path, tts_engine=…)
    pipeline.py:~111           build_queue_tts(srt) → queue_tts
    pipeline.py:126            tts_engine(queue_dicts, language)   ← CẮM VÀO ĐÂY
    pipeline.py:~131           TtsSpeedRate.run()  ← nén tempo, ghép file
  studio_nodes.py:250-303    tính speed_ratio, ghi tts_manifest.json
  studio_nodes.py:323        run_build_custom_voiceover() → voiceover.wav
```

`engine()` ở `adapter.py:182` nhận **cả queue một lần**:

```python
def engine(queue_tts: List[dict], language: str, **kwargs) -> None:
```

Nhiệm vụ duy nhất của nó: điền `item["filename"]` = đường dẫn file wav.
Nó đã lọc sẵn cache vào list `pending` (`adapter.py:186-198`).

Nên chỉ cần: `pending` → dựng SRT → 1 request → tải `turn_audios[i]` →
ghi vào `pending[i]["filename"]`. Không đổi signature ở đâu cả.

`QueueTtsItem` (`types.py:47`) đã có sẵn `text`, `line`, `start_time`,
`end_time`, `filename` → dựng lại SRT từ `pending` được ngay, không cần
truyền thêm đường dẫn file.

---

## Task

### T1 — Sửa bug thiếu `provider` (làm trước, độc lập)

Hiện `vibi.py:133` gửi đúng 2 field:

```python
payload = {"text": text, "language_code": ...}
```

Thiếu `provider` → Vibi đoán sai engine → fail + vẫn trừ tiền.

**Bằng chứng 1 — `storage/app.db`**, 7 op tts dùng Vibi, chia đúng theo kiểu voice:

| proj | voice | kiểu | kết quả |
|---|---|---|---|
| 48, 49, 51, 52 | `hpp4J3Vq…`, `pNInz6ob…`, `CwhRBWXz…` | ElevenLabs | done |
| 40 | `s_sg_male_thientam_ytstable_vc` | CapCut | **fail 4/4 câu, 91s** |
| 59 | `7252594014782755330` | CapCut | **fail 9/9 câu, 351s** |
| 59 | `7252594014782755330` | CapCut | **fail 9/9 câu, 347s** |

**Bằng chứng 2 — lịch sử task trên Vibi**, quét toàn bộ **5,505 task**:

| | Task | Credits |
|---|---:|---:|
| Thành công | 5,095 | 127,850 |
| **Thất bại** | **410** | **17,369** |

**410/410 task fail cùng đúng một lỗi**: `"The selected voice was not found."`
Không có lỗi nào khác trong toàn bộ lịch sử. Toàn bộ voice gây lỗi là CapCut ID:
`7252594014782755330` (268 lần), `7102355709945188865` (124),
`s_sg_male_thientam_ytstable_vc` (16).

**Vẫn đang rò hôm nay:** 14/09 → 16 lần, 15/09 → 268 lần, **16/09 → 126 lần**.
17,369 credits = **11% tổng chi tiêu của tài khoản**, lẽ ra 0 nếu payload có thêm
một field.

Mỗi lần fail còn mất ~6 phút mới báo lỗi, vì `synthesize` retry 2 lượt và mỗi
lượt phải chờ hết poll timeout.

Đã xác nhận bản vá chạy được: 20 request CapCut + `provider` → **20/20 completed**
(chính là luồng 1 trong bảng so sánh).

**Làm:** thêm `provider` + `model_id` vào payload, lấy từ settings
(`VIBI_PROVIDER`, mặc định `elevenlabs` cho khớp docstring hiện tại).

**Verify:** gọi thật 1 câu ngắn với voice đang dùng → `status: completed`,
`provider` trong response đúng cái mình gửi.

> Task này đáng làm kể cả khi bỏ hết phần còn lại của plan.

---

### T2 — Thêm `synthesize_srt()` vào `VibiTTSProvider`

Một method mới, nhận list item, trả về không có gì (ghi thẳng file).

```
synthesize_srt(items, language) -> None
  1. dựng SRT từ items (dùng lại SrtItem + get_srt_from_list có sẵn
     trong app/nodes/tts — đừng viết lại parser)
  2. POST text=<srt>, provider, model_id, language_code
  3. poll /history/{id} tới completed   (dùng lại _poll_until_ready)
  4. assert len(turn_audios) == len(items), lệch thì raise
  5. tải turn_audios[i] → items[i]["filename"]
```

**Verify:** `test_tts_providers.py` — mock 1 response có 3 `turn_audios`,
check 3 file được ghi đúng tên, và check lệch số lượng thì raise.

Ghi chú:
- timestamp trong SRT gửi đi **không ảnh hưởng** `turn_audios` (đã đo: luôn
  tốc độ tự nhiên). Nhưng cứ dùng timestamp thật cho đơn giản.
- `turn_audios` trả mp3, pipeline cần wav → dùng lại `convert_to_wav`
  (`audio_utils.py:71`), đúng như `_synthesize_one` đang làm.

---

### T3 — Cắm vào `engine()`

Trong `adapter.py:182`, sau khi đã có list `pending`:

```python
bulk = getattr(tts, "synthesize_srt", None)
if bulk and len(pending) > 1:
    try:
        bulk(pending, language)
        pending = [i for i in pending if not _is_ready(Path(i["filename"]))]
    except Exception:
        log.warning("Vibi SRT bulk lỗi, quay về gọi từng câu", exc_info=True)
```

Rồi để vòng `_run_batch` cũ chạy tiếp với `pending` còn lại. Vậy là:
- bulk fail → tự động rơi về đường cũ, không gãy
- câu nào bulk trả thiếu → đường cũ nhặt nốt
- cache vẫn hoạt động y nguyên (đã lọc trước khi vào)
- `len(pending) > 1` → regenerate 1 câu vẫn đi đường cũ (bulk 1 câu vô nghĩa)

**Verify:** chạy dub thật 1 project, so `tts_manifest.json` mới với file cũ —
`raw_duration` phải xấp xỉ nhau (cùng giọng, cùng tốc độ tự nhiên).

---

### T4 — Chia lô theo giới hạn ký tự

`VIBI_MAX_TEXT_CHARS` mặc định 5000 (`config.py:338`). File SRT của P32 là
3675 byte, P49 là 2105 — video dài hơn sẽ vượt.

**Làm:** trong `synthesize_srt`, cắt `items` thành từng lô sao cho SRT của mỗi
lô ≤ giới hạn. Vòng for đơn giản, cộng dồn độ dài.

**Verify:** test với list item giả dài 12000 ký tự → check gọi POST 3 lần và
số file ghi ra vẫn đủ.

> Chưa rõ Vibi tính 5000 theo byte của cả file SRT hay chỉ chữ thoại
> (`characters_used` chỉ đếm chữ thoại). Cứ chặn theo độ dài SRT thô cho an toàn.

---

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| **SRT là tính năng không có tài liệu** — Vibi đổi/bỏ lúc nào cũng được | Fallback ở T3 là bắt buộc, không phải tuỳ chọn. Bulk hỏng thì rơi về gọi từng câu, người dùng không thấy gì |
| Bulk fail giữa chừng → mất tiền mà không có file | T3 đã có fallback; và Vibi trừ tiền kể cả khi fail nên **T1 phải xong trước** |
| Vibi đổi thứ tự `turn_audios` | T2 bước 4 assert theo `index`, lệch thì raise |
| Cache miss rải rác → lô nhỏ, lợi ít | Chấp nhận. `len(pending) > 1` đã chặn ca tệ nhất |
| Nén 2.19x nghe gấp | Không liên quan — mình dùng `turn_audios` chưa nén, tempo vẫn do pipeline quyết, cap 2.0x |

---

## ⚠️ Cần chốt trước khi code: `VIBI_API_KEY` là của tài khoản nào?

Key trong `backend/.env` và tài khoản web đang mở **không phải một**:

| | user_id | email |
|---|---|---|
| JWT lấy từ DevTools trên vibi.pro | `e6eee8fa-36dc…` | tranngoctien10304@gmail.com |
| `VIBI_API_KEY` trong `backend/.env` | `fc7ad74e-3ec5…` | 0xkira123@gmail.com |

Mọi số liệu trong tài liệu này — 174,113 credits còn lại, 5,505 task, 17,369
credits mất — đều thuộc `0xkira123@gmail.com`. Mở web bằng tài khoản kia sẽ
không thấy các task đó.

Cần xác nhận key trong `.env` đúng là key muốn dùng, hay đang lấy nhầm.

**Về auth:** không cần Bearer token. 33/35 endpoint trong docs dùng `xi-api-key`,
chỉ `GET /v1/api-keys` và `POST /v1/api-keys/regenerate` cần Bearer (vì chúng cấp
lại chính cái key đó). Trang web dùng JWT chỉ vì đó là phiên trình duyệt đã
login. Backend gọi bằng `xi-api-key` là đủ tạo voice — đã chạy 24 task xác nhận.

---

## Không làm

- **Không** dùng `result.audio_url` (file gộp) — lý do ở mục Quyết định.
- **Không** đụng `run_tts`, `TtsSpeedRate`, `run_build_custom_voiceover`.
- **Không** thêm provider mới, không thêm setting mới ngoài `VIBI_PROVIDER` ở T1.
- **Không** làm T4 nếu video thực tế luôn dưới 5000 ký tự — để đó, khi nào
  gặp file vượt thì làm.

---

## Thứ tự

```
T1  (sửa bug, độc lập, làm ngay — đang fail thật trên proj 40 & 59)
 └─ T2 (method mới + test)
     └─ T3 (cắm vào adapter + chạy thật 1 project)
         └─ T4 (chia lô — hoãn tới khi cần)
```

T1 đứng độc lập: làm xong là voice CapCut chạy được ngay, kể cả khi bỏ T2–T4.
