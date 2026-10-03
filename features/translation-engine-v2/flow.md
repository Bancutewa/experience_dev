# Flow dịch V2 — từ đầu tới cuối

> Giải thích cho người mới: code đi qua những hàm nào, input/output từng hàm.
> Code: `backend/app/pipeline/translator.py` (sau P02, 2026-10-02). Thuật toán chốt ở spec §20.

Ví dụ xuyên suốt: transcript 4 câu, dịch sang tiếng Việt.

```python
segments = [
  {"id": 1, "start": 0.0, "end": 1.5, "text": "你好"},
  {"id": 2, "start": 1.5, "end": 3.0, "text": "我不知道"},
  {"id": 3, "start": 3.0, "end": 4.0, "text": "   "},        # câu nguồn trống
  {"id": 4, "start": 4.0, "end": 6.0, "text": "鲲鹏来了"},
]
```

---

## Bước 0: Từ nút bấm tới translator

User bấm **Dịch** trong Studio. Lời gọi đi qua mấy lớp mỏng, lớp nào cũng chỉ chuyển tiếp:

```
studio_operations._run_node()          ← đọc transcript, lấy style, gắn callback progress
  → studio_nodes.run_translate()
    → nodes/translate.run_translate_segments()
      → translator.translate_segments()   ← việc thật bắt đầu ở đây
```

---

## Bước 1: `translate_segments(segments, "vi", ...)` là "người điều phối"

**Input:** danh sách câu như trên, ngôn ngữ đích, phong cách dịch và các callback (progress, context).
**Output:** danh sách câu y hệt input (đủ số câu, đúng thứ tự), chỉ khác là `text` đã được dịch.

Hàm làm 5 việc theo thứ tự.

**1a. Gắn ID cho từng câu**
```python
ids = ["1", "2", "3", "4"]      # str(seg["id"]); thiếu id hoặc id trùng thì dùng vị trí 0,1,2…
```
ID là "thẻ tên" của từng câu. Lát nữa LLM trả bản dịch kèm ID, code nhìn ID là biết bản dịch thuộc câu nào, không cần tin vào thứ tự.

**1b. Bỏ câu nguồn trống**
```python
items = [{"id": "1", "text": "你好"}, {"id": "2", "text": "我不知道"}, {"id": "4", "text": "鲲鹏来了"}]
```
Câu 3 toàn khoảng trắng nên không gửi đi. Kết quả của nó sẽ là `""`.

**1c. Chia batch**
Mỗi batch tối đa 40 câu, và tổng chữ không vượt `MAX_TOKENS_PER_BATCH`. Ví dụ này chỉ có 3 câu nên ra **1 batch**.

**1d. Global context (chỉ khi có từ 2 batch trở lên)**
Gọi LLM một lần để đọc cả transcript, trả về:
```python
{"summary": "...", "glossary": [{"src": "鲲鹏", "am": "côn bằng", "target": "Côn Bằng"}], "tone_and_pronouns": "..."}
```
Đây là "bảng tra" chung cho cả video: tên riêng dịch thế nào, xưng hô ra sao. Gọi với `temperature=0`; tone còn "X/Y" hay "X hoặc Y" thì code giữ X (`_one_pronoun_form`). `am` (âm Hán-Việt từng chữ) chỉ để model chọn target đúng, không gửi sang bước dịch (P04c). Ví dụ chỉ có 1 batch nên bỏ qua, `global_context = {}`.

**1e. Dịch từng batch**
```python
valid, batch_failed = _translate_batch(batch, "vi",
                                       transcript=items,   # toàn bộ câu theo thứ tự
                                       done=done,          # bản dịch đã có {id: text}
                                       global_context=...,
                                       translate_style=...)
```
`transcript` và `done` để `_translate_batch` tự lấy ngữ cảnh quanh mỗi request (xem 3a):
- **Previous context:** 5 câu liền trước câu đầu tiên của request, kèm bản dịch nếu đã có.
- **Future context:** 3 câu nguồn liền sau câu cuối của request.

---

## Bước 2: `_translate_batch(items, ...)` là "3 vòng"

**Input:** 1 batch các `{id, text}`.
**Output:** `(valid, failed)`:
- `valid` = `{id: bản_dịch}` cho các câu dịch được;
- `failed` = `[id, …]` cho các câu sau 3 vòng vẫn lỗi.

Bên trong có một hàm con `attempt(round_no, group, reasons)`, tức "một lần gọi LLM". Hàm `_translate_batch` gọi nó theo 3 vòng:

```
Vòng 1: attempt(1, cả batch)                       → giữ câu đúng
Vòng 2: attempt(2, nhóm câu lỗi, kèm lý do lỗi)     → giữ câu đúng
Vòng 3: attempt(3, [từng câu còn lỗi], kèm lý do)   → vẫn lỗi thì vào failed
```

Bước 3 bên dưới mở ra xem một lần `attempt` làm gì.

---

## Bước 3: Bên trong một `attempt()`: 4 hàm nối nhau

```
build_translation_messages → LLM chat → parse_translation_response → validate_translation_response
```

### 3a. `build_translation_messages(group, "vi", ...)` dựng prompt

**Input:** các câu cần dịch, cùng context và style.
**Output:** list 2 message gửi cho LLM:

```python
[
 {"role": "system", "content":
    "Bạn là dịch giả phụ đề lồng tiếng... 7 luật (P04c): dịch đúng câu mình, không thêm ý,
     dịch theo ý, chữ ASR sai thì đoán theo âm, số viết chữ số + đổi 万/亿, glossary, xưng hô
     KHÔNG dùng dấu . và , ...
     [luật hệ chữ: chữ Hán → âm Hán-Việt, vd 鲲鹏 → Côn Bằng]
     CHỈ trả về JSON object dạng {"translations": [{"id": "...", "text": "..."}]}...
     Không bỏ câu, không gộp câu, không tách câu...
     [PHONG CÁCH DỊCH] ... [GLOBAL CONTEXT] ...   ← glossary chỉ gồm mục có src xuất hiện trong request/ngữ cảnh (P04c)
     [PREVIOUS CONTEXT] [{"source": "原文", "translation": "Bản dịch"}, ...]   ← 5 câu ngay trước
     [FUTURE CONTEXT]   ["câu nguồn sau 1", "câu nguồn sau 2", "câu nguồn sau 3"]"},
 {"role": "user", "content":
    'Dịch các câu sau sang tiếng Việt:\n{"segments": [{"id":"1","text":"你好"}, {"id":"2",...}, {"id":"4",...}]}'}
]
```

Nếu đây là lần thử lại (vòng 2 hoặc 3), `attempt()` **nối thêm 1 message** vào cuối. **`_RETRY_HINTS` dùng ở đúng chỗ này**: mỗi mã lỗi được đổi thành một câu tiếng Việt, các id cùng lý do được **gộp chung một dòng**:
```python
{"role": "user", "content": "Lần trước có câu bị lỗi, hãy dịch lại: còn chữ không đọc được, phải dịch/phiên âm theo luật hệ chữ: id 4. Mỗi id đúng một item trong translations."}
```
Nhiều câu lỗi thì kiểu như `bị thiếu: id 5, 12; bản dịch rỗng: id 3`. JSON hỏng thì cả batch chỉ 1 dòng `response không phải JSON object hợp lệ: id 0, 1, 2, …`.

### 3b. Gọi LLM

```python
out = get_localization_backend().chat(messages, max_tokens=65536, json_mode=True)
```
**Output:** một chuỗi text thô do model trả về, ví dụ:
```
{"translations": [{"id": "1", "text": "Xin chào"}, {"id": "2", "text": "Tôi không biết"}, {"id": "4", "text": "鲲鹏 tới rồi"}]}
```
`json_mode=True` bảo provider ép model trả JSON object. Nếu provider lỗi (sai key, 429, timeout…) thì nó ném `LLMError`. Code **không bắt lỗi này**, để nó bay lên làm operation fail.

### 3c. `parse_translation_response(out)` đọc JSON

**Input:** chuỗi text thô.
**Output:** list `translations`, hoặc `None` nếu đọc không được.

```python
[{"id": "1", "text": "Xin chào"}, {"id": "2", "text": "Tôi không biết"}, {"id": "4", "text": "鲲鹏 tới rồi"}]
```
Không phải JSON object, hoặc thiếu key `translations` → `None` (gọi là "malformed").

### 3d. `validate_translation_response(parsed, group, "vi")` chấm điểm từng câu

**Input:** list vừa parse, các câu đã gửi đi, ngôn ngữ đích.
**Output:** `(valid, bad, reasons)`.

Với mỗi câu đã gửi, hàm kiểm tra theo thứ tự này:

| Kiểm tra | Nếu sai → mã lỗi |
|---|---|
| Có bản dịch cho id này không? | `MISSING_SEGMENTS` |
| Id này có bị trả 2 lần không? | `DUPLICATE_SEGMENTS` |
| Bản dịch có rỗng không? | `EMPTY_TRANSLATION` |
| Dịch sang vi/en mà không có chữ Latin nào, hoặc còn lẫn chữ Hán/kana/hangul/Thái/Cyrillic? | `UNSPEAKABLE_OUTPUT` |
| Bản dịch y hệt câu nguồn? | `COPY_THROUGH` |

Ngoài ra: id lạ (model tự bịa) thì bỏ qua và ghi log. `parsed = None` thì mọi câu đều mang mã `MALFORMED_JSON`.

Trong ví dụ, "鲲鹏 tới rồi" có chữ Latin nhưng còn lẫn chữ Hán nên **không qua** (P04c thêm; trước đó câu lẫn kiểu "cảm察" lọt qua, TTS đọc sai):

```python
valid   = {"1": "Xin chào", "2": "Tôi không biết"}
bad     = [{"id": "4", "text": "鲲鹏来了"}]
reasons = {"4": "UNSPEAKABLE_OUTPUT"}
```

---

## Bước 4: Quay lại `_translate_batch` xử lý theo vòng

```
Vòng 1: valid = {1, 2}, bad = [4], reasons = {4: UNSPEAKABLE_OUTPUT}
        → có câu lỗi nên sang vòng 2

Vòng 2: attempt(2, [câu 4], reasons)
        prompt = prompt chỉ có câu 4
               + hint "còn chữ không đọc được, phải dịch/phiên âm theo luật hệ chữ: id 4"
        model trả {"id": "4", "text": "Côn Bằng tới rồi"} → hợp lệ
        → valid = {1, 2, 4}, bad = [] → không cần vòng 3

return valid = {"1": "Xin chào", "2": "Tôi không biết", "4": "Côn Bằng tới rồi"}, failed = []
```

Nếu vòng 2 câu 4 vẫn lỗi, vòng 3 gửi riêng câu 4 thêm một lần nữa, kèm lý do lỗi **của vòng 2**. Vẫn lỗi thì `failed = ["4"]`.

Có một trường hợp đặc biệt: vòng 2 không cứu được câu nào. Khi đó code ghi log `translation.batch.round2_all_failed`, dấu hiệu batch có thể đang quá to.

---

## Bước 5: Quay lại `translate_segments` gom kết quả

```python
done = {"1": "Xin chào", "2": "Tôi không biết", "4": "Côn Bằng tới rồi"}
```

- Còn câu `failed`:
  - caller có truyền `on_failed` (Studio) → gọi `on_failed([id gốc của câu lỗi])`, các dòng đó `text = ""`, các câu khác vẫn giữ;
  - caller không truyền (luồng localize, orchestrator, admin node) → raise `TranslationIncomplete`, project/job fail. Không bao giờ âm thầm trả câu rỗng.
- Không còn câu failed → ghép lại theo đúng thứ tự gốc:

```python
[
  {"id": 1, "start": 0.0, "end": 1.5, "text": "Xin chào"},
  {"id": 2, "start": 1.5, "end": 3.0, "text": "Tôi không biết"},
  {"id": 3, "start": 3.0, "end": 4.0, "text": ""},              # câu trống giữ rỗng
  {"id": 4, "start": 4.0, "end": 6.0, "text": "Côn Bằng tới rồi"},
]
```

Timestamp và các field khác giữ nguyên, chỉ `text` đổi.

---

## Bước 6: Studio lưu kết quả

`_run_node` gắn thêm `original_text` (câu gốc) vào từng dòng, rồi trả về output của operation:
```python
{"target_language": "vi", "translate_style": ..., "global_context": ...,
 "failed_segment_ids": [],   # id các câu vẫn lỗi sau 3 vòng (dòng đó text rỗng)
 "segments": [...]}
```
Output này được ghi vào `translate_output.json` và `studio/translate.json`, rồi hiện lên bảng dịch trong Studio.

---

## Tóm tắt một dòng cho từng hàm

| Hàm | Vai trò | Input → Output |
|---|---|---|
| `translate_segments` | Điều phối: gắn ID, chia batch, gom kết quả | segments → segments đã dịch |
| `_translate_batch` | Chạy 3 vòng cho 1 batch | `[{id,text}]` → `(valid, failed)` |
| `attempt` (hàm con) | 1 lần gọi LLM, kèm hint nếu là lần thử lại | câu cần dịch (+ lý do lỗi) → `(valid, bad, reasons)` |
| `build_translation_messages` | Dựng prompt | câu + context → messages |
| `parse_translation_response` | Đọc JSON model trả về | text thô → list hoặc `None` |
| `validate_translation_response` | Chấm điểm từng câu | list + câu đã gửi → `(valid, bad, reasons)` |
| `_RETRY_HINTS` | Đổi mã lỗi thành lời nhắc cho model ở vòng 2, 3 | `"MISSING_SEGMENTS"` → `"bị thiếu"` |

---

## Ghi chú

- **Câu chưa dịch (P05 + P05b, đã làm):** dòng có câu nguồn mà bản dịch rỗng. Studio hiện "Chưa dịch N" và khoá nút Tạo lồng tiếng; automation dừng ở bước lồng tiếng với lỗi "Còn N câu chưa có bản dịch…" (`_start_dub` trong `studio_automation_runner.py`). Không bỏ qua im.
- **Checkpoint (P07, đã làm):** Studio tính khoá `project + hash nguồn + ngôn ngữ + hash style`, load checkpoint (nếu có) rồi truyền `checkpoint` vào `translate_segments`. Có checkpoint thì bỏ qua câu đã dịch, dùng lại `global_context` (không trích lại), thanh tiến độ bắt đầu từ chỗ cũ. Sau bước context và sau mỗi batch, `on_checkpoint` lưu toàn bộ trạng thái vào bảng `translation_checkpoints` (session riêng). Dịch xong thì xoá checkpoint.
