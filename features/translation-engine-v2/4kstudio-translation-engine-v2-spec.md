# 4K Studio — Translation Engine V2

> **Scope:** Nâng độ tin cậy của pipeline dịch subtitle/transcript trong 4K Studio.  
> **Input:** Transcript/segments đã có sẵn.  
> **Out of scope:** Whisper, OCR segmentation, audio transcription, subtitle re-segmentation.  
> **Target branch context:** `develop` — current translation flow centered around `backend/app/pipeline/translator.py`.

---

## 1. Bối cảnh

Translation flow hiện tại của 4K Studio đã có một số điểm mạnh:

- Dịch theo batch.
- Có global context cho video dài:
  - `summary`
  - `glossary`
  - `tone_and_pronouns`
- Có `translate_style`.
- Có previous translated context giữa các batch.
- Có rule riêng theo target language.
- Có repair cho trường hợp output không đọc được bởi TTS.
- Global context được giữ lại để tái sử dụng cho các bước AI sau như shorten dub line.

Flow hiện tại cũng có legacy fallback: sau khi retry cả batch nhiều lần vẫn lỗi, hệ thống gọi `translate_one()` cho toàn bộ batch. Translation Engine V2 **phải loại bỏ fallback này**.

Tuy nhiên, pipeline hiện vẫn phụ thuộc khá nhiều vào việc LLM phải trả về **đúng số phần tử, đúng thứ tự và đúng mapping theo vị trí mảng**.

Đây là nguồn gây lỗi chính khi LLM:

- bỏ sót câu;
- gộp hai câu thành một;
- trả thiếu phần tử;
- trả đủ số phần tử nhưng mapping bị lệch;
- trả JSON malformed;
- trả một vài câu rỗng;
- copy nguyên source ở một số dòng;
- vi phạm script/rule ở một số dòng.

Translation Engine V2 nhằm chuyển translation từ mô hình:

> “Tin rằng output array của LLM đúng nếu đủ length”

sang mô hình:

> “Mỗi segment có identity riêng; output của LLM phải được validate, repair, retry và checkpoint trước khi được chấp nhận.”

---

# 2. Vấn đề hiện tại

## 2.1. Mapping theo vị trí array là không đủ an toàn

Hiện tại input về cơ bản là:

```json
[
  "source 1",
  "source 2",
  "source 3"
]
```

và yêu cầu LLM trả:

```json
[
  "translation 1",
  "translation 2",
  "translation 3"
]
```

Backend chỉ có thể kiểm tra:

```text
len(output) == len(input)
```

Trường hợp sau được phát hiện:

```text
Input:  40 câu
Output: 38 câu
```

Nhưng backend **không biết chính xác segment nào bị thiếu**.

Nguy hiểm hơn, trường hợp sau có thể không được phát hiện:

```text
Input:  40 câu
Output: 40 câu
```

nhưng model:

- gộp câu #12 và #13;
- bỏ #14;
- sinh thêm một câu ở vị trí khác.

Length vẫn bằng 40, nhưng mapping đã sai.

---

## 2.2. Retry hiện tại quá coarse-grained

Flow hiện tại:

```text
Batch 40
  ↓
LLM trả sai count
  ↓
Retry lại 40
  ↓
Retry lại 40
  ↓
Retry lại 40
  ↓
Fallback translate_one cho toàn bộ batch
```

Nếu chỉ có 1–2 câu lỗi thì cách này:

- tốn token;
- tăng latency;
- tăng số request;
- tăng chi phí;
- làm lại các câu đã đúng;
- vẫn có thể làm kết quả giữa các retry thiếu nhất quán.

**Quyết định V2:** bỏ hoàn toàn legacy fallback:

```text
retry whole batch × N
↓
translate_one() cho toàn bộ batch
```

V2 không được quay lại dịch lại toàn bộ batch chỉ vì một vài segment lỗi.

---

## 2.3. Contract JSON hiện tại chưa đồng nhất với provider

Translation prompt đang yêu cầu:

```text
JSON array
```

Trong khi provider JSON mode của một số backend dùng semantic kiểu:

```json
{
  "response_format": {
    "type": "json_object"
  }
}
```

Tức là contract giữa translation layer và provider layer chưa hoàn toàn khớp.

Đây là một nguồn gây:

- malformed output;
- retry không cần thiết;
- behavior khác nhau giữa provider;
- khó tận dụng structured output/schema về sau.

---

## 2.4. Context hiện mới có chiều quá khứ

Hiện translation batch có:

- global context;
- previous translated sentences.

Nhưng không có future source context.

Một số câu subtitle chỉ rõ nghĩa khi nhìn câu sau, đặc biệt:

- đại từ;
- chủ thể;
- quan hệ nhân vật;
- câu bỏ chủ ngữ;
- câu đang dang dở;
- câu hỏi/trả lời ngắn;
- tên riêng hoặc thuật ngữ xuất hiện ngay sau đó.

---

## 2.5. Không có retry theo segment identity

Khi output thiếu câu, hệ thống không thể nói:

```text
missing segment_ids = [seg_103, seg_188]
```

nên cũng không thể:

```text
retry only seg_103, seg_188
```

Đây là hạn chế kiến trúc lớn nhất của flow hiện tại.

---

## 2.6. Resume/checkpoint chưa đủ granular cho translation batch

Nếu process chết giữa translation dài, mục tiêu của V2 là:

- không dịch lại các batch đã validate;
- không tốn credit/token lại;
- không mất partial result;
- có thể tiếp tục từ checkpoint.

Checkpoint phải nằm trong kiến trúc Studio/PostgreSQL hiện tại, không dùng progress file local.

---

# 3. Mục tiêu

## 3.1. Functional goals

Translation Engine V2 phải:

1. Gắn stable identity cho từng segment trong request/response.
2. Không phụ thuộc vào vị trí array để map translation.
3. Detect chính xác:
   - missing ID;
   - duplicate ID;
   - unknown ID;
   - empty translation;
   - malformed response;
   - copy-through source;
   - unspeakable/script-invalid output.
4. Retry đúng segment lỗi thay vì retry cả batch.
5. Retry 3 vòng: cả batch → nhóm câu lỗi → từng câu riêng (§20). Lỗi provider thì abort (§8.3 Case C).
6. Giữ global context hiện tại.
8. Bổ sung previous source + translation và future source context.
9. Persist partial result/checkpoint theo batch đã validate.
10. Resume được sau crash/restart.
11. Có thể trả partial success và `failed_segment_ids`.
12. Không để một vài câu lỗi làm mất toàn bộ kết quả đã dịch thành công.

---

## 3.2. Reliability goals

- Không chấp nhận output chỉ vì `len(output) == len(input)`.
- Không để duplicate/unknown ID silently overwrite segment.
- Không dịch lại segment đã hoàn tất nếu không cần.
- Không checkpoint batch chưa validate.
- Retry phải bounded, không loop vô hạn.
- Provider failure phải có degradation path rõ ràng.

---

# 4. Non-goals

Không nằm trong scope này:

- Whisper / WhisperX.
- OCR.
- Transcript segmentation.
- Audio context.
- SRT/ASS parser.
- Gemini-native SDK migration.
- API-key rotation.
- CLI resume file.
- Thay đổi TTS pipeline.
- Thay đổi billing model ngoài việc đảm bảo retry không tính toán sai usage nếu hệ thống hiện có metering theo call/token.

---

# 5. Kiến trúc đề xuất

```text
Transcript segments
        │
        ▼
Global Context
summary / glossary / tone & pronouns
        │
        ▼
Context-aware Batch Builder
previous source + previous translation
current segments
future source
        │
        ▼
LLM Provider
DeepSeek / Gemini / compatible backend
        │
        ▼
Structured Response
{id, text}
        │
        ▼
Strict Validator
        │
        ├── valid
        │      ↓
        │   checkpoint
        │
        ├── câu lỗi (missing / invalid / malformed = lỗi cả nhóm)
        │      ↓
        │   vòng 2: gửi lại đúng nhóm câu lỗi
        │   vòng 3: câu còn lỗi → gửi riêng từng câu
        │   vẫn lỗi → failed_segment_ids
        │
        └── provider failure
               ↓
          abort operation
        │
        ▼
Merge validated results
        │
        ▼
Next batch
```

---

# 6. Data contract mới

## 6.1. Input nội bộ

Không dùng `List[str]` thuần làm contract chính.

Ví dụ:

```json
{
  "segments": [
    {
      "id": "seg_101",
      "text": "你去哪儿"
    },
    {
      "id": "seg_102",
      "text": "我不知道"
    }
  ]
}
```

`id` phải là stable segment ID đã có trong Studio flow.

Nếu source upstream hiện chưa đảm bảo string ID ở mọi path, translation layer cần normalize ID trước khi gọi LLM.

Không dùng array index làm identity dài hạn.

---

## 6.2. Output bắt buộc

```json
{
  "translations": [
    {
      "id": "seg_101",
      "text": "Bạn đi đâu vậy?"
    },
    {
      "id": "seg_102",
      "text": "Tôi không biết"
    }
  ]
}
```

LLM prompt phải ghi rõ:

- chỉ trả JSON object;
- key chính là `translations`;
- mỗi item bắt buộc có `id` và `text`;
- `id` phải giữ nguyên từ input;
- không tự sinh ID;
- không bỏ item;
- không gộp item;
- không split item;
- không đổi thứ tự logic;
- không dịch context-only segments.

---

# 7. Strict validator

Sau mỗi LLM response:

```python
expected_ids = set(input_ids)
received_ids = [...]
```

Phải validate tối thiểu:

## 7.1. Structural validation

- response parse được JSON object;
- `translations` là list;
- item là object;
- `id` là string;
- `text` là string.

## 7.2. Identity validation

Detect:

```text
missing_ids
duplicate_ids
unknown_ids
```

Rule:

- `unknown_ids`: không merge.
- `duplicate_ids`: segment đó bị coi là invalid và retry.
- `missing_ids`: retry.
- chỉ merge item có ID hợp lệ và text hợp lệ.

## 7.3. Content validation

Mỗi translation:

- không empty/whitespace-only;
- không chứa marker lỗi nội bộ;
- không copy nguyên source nếu target language khác source;
- với target Latin, không để output toàn script không speakable;
- áp dụng các language-specific rule hiện có.

Không cần reject cả batch nếu chỉ 1–2 item invalid.

---

# 8. Retry strategy

## 8.1. Retry missing/invalid only

Ví dụ:

```text
expected:
seg_1
seg_2
seg_3
seg_4

received:
seg_1
seg_3
seg_4

missing:
seg_2
```

Flow:

```text
save/keep seg_1, seg_3, seg_4
retry only seg_2
```

Không retry lại cả 4.

---

## 8.2. Retry context

Translation Engine V2 **không dùng legacy `translate_one()` như một fallback riêng**.

Mọi retry, kể cả khi cuối cùng chỉ còn 1 segment, vẫn đi qua cùng một structured translation contract và vẫn nhận đầy đủ context.

Payload retry cần:

```text
GLOBAL CONTEXT
summary
glossary
tone_and_pronouns

PREVIOUS CONTEXT
source + translated

TARGET
failed segment(s)

FOLLOWING CONTEXT
source only
```

Câu nào vẫn lỗi sau vòng retry theo nhóm thì được gửi riêng từng câu (vòng 3, §20).

Batch size `1` **không phải legacy fallback**; nó chỉ là bước cuối của cùng recovery algorithm:

```text
structured request
+ same global context
+ previous context
+ future context
+ same validator
```

Nếu single-segment attempt vẫn hết retry budget thì segment được đưa vào `failed_segment_ids`.

---

## 8.3. Retry budget

Mọi lỗi của LLM output (trừ lỗi provider) đi chung **3 vòng** ở §20. Không chia nhỏ batch theo thang.

### Case A — response parse được, một phần câu lỗi (2 câu hay 12 câu đều như nhau)

```text
vòng 1: batch 40 → 38 đúng (giữ), 2 lỗi
↓
vòng 2: gửi lại đúng 2 câu đó trong 1 request
↓
vòng 3: câu nào vẫn lỗi → gửi riêng từng câu
↓
vẫn lỗi → failed_segment_ids
```

### Case B — malformed response / mapping hỏng nặng

Không lấy được câu nào, nên cả nhóm đều là câu lỗi. Vẫn đi đúng 3 vòng:

```text
vòng 1: batch 40 → JSON hỏng
↓
vòng 2: gửi lại 40 câu (vì cả 40 đều lỗi)
↓
vòng 3: câu còn lỗi → gửi riêng từng câu
```

Vòng 3 tách được câu "độc" (câu làm hỏng/bị chặn cả response) khỏi các câu còn lại.

### Case C — lỗi provider (429 / 503 / timeout / auth)

OpenAI SDK đã tự retry 2 lần kèm backoff. Sau đó `llm/*` gói mọi lỗi thành một `LLMError` chung, nên translator không phân biệt được loại lỗi.

```text
abort operation
không retry thêm
```

Hiện tại gặp `LLMError` thì operation cũng fail, nên cách này không tệ hơn. Từ Phase 2, phần đã dịch nằm trong checkpoint. Muốn xử lý riêng timeout thì phải phân loại lỗi trong `llm/*`, để phase sau.

### Case D — unspeakable/copy-through 1–2 item

Là lỗi content, đi đúng 3 vòng như Case A.

---

## 8.4. Loại bỏ legacy fallback

V2 **MUST remove** flow cũ trong `_translate_batch()`:

```text
attempt 1: retry whole batch
attempt 2: retry whole batch
attempt 3: retry whole batch
↓
[translate_one(t) for t in texts]
```

Yêu cầu triển khai:

- không retry nguyên batch cố định 3 lần chỉ vì count/mapping sai;
- không gọi `translate_one()` cho toàn bộ batch;
- không có hai translation contract khác nhau giữa batch mode và single mode;
- recovery engine phải giữ các item valid và chỉ xử lý các item invalid;
- khi cần xuống 1 segment, dùng cùng structured `{id,text}` contract;
- single-segment request vẫn nhận global/previous/future context;
- hết retry budget thì mark failed, không tiếp tục fallback vô hạn.

Nếu hàm `translate_one()` còn được code khác sử dụng, có thể giữ lại tạm thời cho backward compatibility, nhưng **Translation Engine V2 không được gọi nó trong batch recovery path**.

Nếu muốn dọn code hoàn toàn, thay primitive cuối bằng internal function dạng:

```python
_translate_single_segment_with_context(...)
```

Function này phải dùng cùng prompt contract/validator với batch V2, không phải một prompt dịch độc lập kiểu legacy.

---

# 9. Batching

## 9.1. Default

Giữ behavior hiện tại gần nhất:

```text
max_items_per_batch = 40
token limit = MAX_TOKENS_PER_BATCH
```

Không giảm mặc định toàn hệ thống chỉ để chữa lỗi.

---

## 9.2. Không chia nhỏ batch theo thang khi retry

Đã chốt (2026-10-02): **không** dùng thang chia 40 → 20 → 10 → 5 → 1. Retry đi theo 3 vòng cố định (§20): request vòng 2 tự nhỏ đi vì chỉ chứa câu lỗi, còn vòng 3 gửi từng câu.

Lý do:

- Batch đã bị giới hạn theo token (`MAX_TOKENS_PER_BATCH`), nên câu dài thì batch tự ít câu đi. Request không bao giờ quá to, và output (`max_tokens=65536`) không bị cắt.
- Thang chia chỉ có lợi khi model hỏng **vì request quá to** ở cả vòng 1 lẫn vòng 2, mà trường hợp này hiếm.
- Code 3 vòng là một vòng lặp, số call đoán trước được; thang chia cần đệ quy, ngưỡng và gộp kết quả, khó đọc và khó test.

Nếu log hay thấy "vòng 2 vẫn hỏng toàn bộ" (§16), đặc biệt với subtitle dài, thì **hạ `MAX_TOKENS_PER_BATCH`** cho batch nhỏ lại từ đầu, chứ không thêm thang chia vào retry.

---

# 10. Context model

## 10.1. Giữ global context hiện tại

Không thay phần đang tốt:

```json
{
  "summary": "...",
  "glossary": [
    {
      "src": "...",
      "target": "..."
    }
  ],
  "tone_and_pronouns": "..."
}
```

Global context tiếp tục là source of truth cho:

- terminology;
- names;
- pronouns;
- tone;
- consistency toàn video.

---

## 10.2. Previous context mới

Thay vì chỉ gửi previous translated strings:

```json
[
  "câu đã dịch 1",
  "câu đã dịch 2"
]
```

nên gửi pair:

```json
[
  {
    "source": "原文 1",
    "translation": "Bản dịch 1"
  },
  {
    "source": "原文 2",
    "translation": "Bản dịch 2"
  }
]
```

Đề xuất:

```text
previous_context = 5 pairs
```

---

## 10.3. Future context

Thêm:

```json
[
  "câu nguồn tiếp theo 1",
  "câu nguồn tiếp theo 2",
  "câu nguồn tiếp theo 3"
]
```

Các item này:

- chỉ để tham khảo;
- **không mang `id`** (chốt 2026-10-02): `id` chỉ dùng để ghép kết quả, mà câu context không bao giờ có trong kết quả. Gửi kèm `id` giống hệt câu cần dịch thì model dễ dịch nhầm luôn. Chỉ câu cần dịch mới có `id`; previous context cũng không có `id`;
- không được đưa vào output;
- không được dịch trong batch hiện tại.

Chốt:

```text
future_context = 3 source segments
```

---

## 10.4. Prompt layout

```text
[ROLE & RULES]

[TRANSLATION STYLE]

[GLOBAL CONTEXT]
summary
glossary
tone/pronouns

[PREVIOUS CONTEXT]
source -> translation pairs

[SEGMENTS TO TRANSLATE]
id + source text

[FUTURE CONTEXT]
source only

[OUTPUT CONTRACT]
JSON object:
{
  "translations": [
    {"id": "...", "text": "..."}
  ]
}
```

---

# 11. Checkpoint / Resume

## 11.1. Mục tiêu

Sau mỗi batch đã validate:

```text
validated result
↓
atomic persist
↓
progress update
↓
next batch
```

Nếu process chết:

```text
startup: recover_orphaned_operations() đánh operation translate là failed
và release charge (code hiện có, không đổi)
↓
user/automation chạy lại translate → operation MỚI (operation_id mới)
↓
tìm checkpoint theo khóa nội dung (§11.4)
↓
skip completed IDs
↓
continue pending IDs
```

Operation bị abort vì lỗi provider (§8.3 Case C) cũng đi đúng đường này.

---

## 11.2. Không dùng local progress file

Checkpoint phải nằm trong:

- PostgreSQL;
- Studio operation architecture hiện tại.

Không dùng `.progress` file theo kiểu CLI tool.

---

## 11.3. Suggested checkpoint state

Có thể lưu ở bảng/state phù hợp với architecture hiện tại, với semantic tương đương:

```json
{
  "project_id": 123,
  "source_revision_hash": "...",
  "target_lang": "vi",
  "translate_style_hash": "...",
  "global_context": {},
  "completed_segment_ids": [],
  "translations": {},
  "failed_segment_ids": [],
  "updated_at": "..."
}
```

Không bắt buộc schema phải đúng nguyên dạng trên; đây là logical contract.

---

## 11.4. Resume validity

Checkpoint chỉ được reuse nếu:

```text
project_id match
source_revision_hash match
target_lang match
translate_style match
```

Bộ này cũng chính là khóa để tìm checkpoint. **Không dùng `operation_id`**, vì mỗi lần chạy lại là một operation mới. Khi reuse thì dùng luôn `global_context` trong checkpoint, không trích lại.

Nếu transcript/source draft đã đổi:

```text
invalidate checkpoint
```

Không merge translation cũ vào source revision mới một cách im lặng.

---

## 11.5. Concurrency safety

Do hệ thống đã chuyển PostgreSQL, checkpoint update phải:

- partial update;
- atomic;
- tránh read-old-row → save-whole-row.

Không lặp lại pattern lost update từng xảy ra ở `compute_jobs`.

Ưu tiên:

```sql
UPDATE ... SET checkpoint_json = ..., updated_at = ...
WHERE id = ...
```

hoặc optimistic/versioned update nếu state có nhiều writer.

---

# 12. Partial failure

## 12.1. Không fail toàn bộ nếu chỉ vài segment hỏng

Ví dụ:

```text
498 / 500 translated
2 failed
```

Operation vẫn thành công và giữ 498 câu. **Có từ Phase 1.** Dòng failed để `text = ""`, không copy source vào.

Contract cho caller của `translate_segments` (thêm callback `on_failed`, cùng kiểu `on_context` đang có):

- vẫn trả list đủ độ dài, đúng thứ tự;
- Studio truyền `on_failed` → ghi `failed_segment_ids` vào output operation;
- caller không truyền `on_failed` (localize workflow, `project_orchestrator`, admin node) mà có câu failed → raise `TranslationIncomplete`, không âm thầm nhận câu rỗng.

Output logical:

```json
{
  "segments": [],
  "failed_segment_ids": [
    "seg_173",
    "seg_284"
  ]
}
```

---

## 12.2. UI behavior

Studio có thể hiển thị:

```text
Dịch hoàn tất 498/500 câu

Chưa dịch được:
#173
#284

[Thử lại 2 câu]
```

Có thể reuse UX pattern hiện đã dùng cho per-row TTS failure.

Bản tối thiểu (P05, đã làm): không đọc `failed_segment_ids`. Dòng có câu nguồn mà `text` rỗng là "chưa dịch". Studio khoá nút tạo lồng tiếng và hiện "Còn N câu chưa có bản dịch…".

### Automation (chốt 2026-10-02, chưa code — P05b)

Hai luồng phải cư xử giống nhau. Automation hiện bỏ qua im các dòng `text` rỗng trong `studio/translate.json` rồi vẫn tạo giọng cho các câu còn lại (`studio_automation_runner._build_dub_segments`).

Chốt: còn ít nhất một dòng có câu nguồn (`original_text` hoặc `originalText`) mà bản dịch rỗng thì **dừng ở bước lồng tiếng**. Không dispatch TTS và Separate. Báo cùng câu với Studio:

```text
Còn N câu chưa có bản dịch. Điền bản dịch cho các câu này trước khi tạo lồng tiếng.
```

Dòng nguồn cũng rỗng thì không tính. User điền bản dịch xong rồi Resume thì bước dub chạy lại.

---

## 12.3. Retry failed operation

Retry action:

- lấy đúng `failed_segment_ids`;
- build context xung quanh;
- gọi translation core;
- merge thành công vào draft/result;
- giữ nguyên các segment đã tốt.

---

# 13. Long transcript handling

Hiện global context dùng full transcript.

Giữ behavior đó cho transcript nhỏ/trung bình.

Với transcript vượt threshold, phase sau có thể dùng hierarchical context:

```text
chunk 1 → local context
chunk 2 → local context
chunk 3 → local context
...
↓
merge
↓
global summary
global glossary
tone/pronouns
```

Không ưu tiên sampling đơn giản nếu có thể làm hierarchical extraction, vì sampling có thể bỏ mất:

- tên riêng;
- thuật ngữ;
- nhân vật;
- sự kiện chỉ xuất hiện ở một đoạn.

Đây là optimization phase sau, không block Translation Engine V2 core.

---

# 14. Provider abstraction

Core translation contract phải provider-independent.

```text
translator
↓
localization backend
↓
Gemini / DeepSeek / OpenAI-compatible / ...
```

Core chỉ yêu cầu:

```json
{
  "translations": [
    {
      "id": "...",
      "text": "..."
    }
  ]
}
```

Provider-specific optimization có thể bổ sung sau:

- Gemini response schema;
- JSON schema;
- structured output API;
- provider-specific finish reason.

Không để translation core phụ thuộc Gemini SDK.

---

# 15. Error classification

Đề xuất normalize lỗi thành các nhóm:

```text
PROVIDER_RATE_LIMIT
PROVIDER_TIMEOUT
PROVIDER_OVERLOADED
MALFORMED_JSON
INVALID_RESPONSE_SHAPE
MISSING_SEGMENTS
DUPLICATE_SEGMENTS
UNKNOWN_SEGMENTS
EMPTY_TRANSLATION
COPY_THROUGH
UNSPEAKABLE_OUTPUT
RETRY_EXHAUSTED
```

Mục đích:

- chọn retry strategy đúng;
- logging;
- observability;
- debug production;
- UI message nếu cần.

---

# 16. Observability

Log mỗi batch tối thiểu:

```text
operation_id
batch_index
batch_size
segment_ids
attempt
provider
model
response_status
missing_count
duplicate_count
invalid_count
round              (1 / 2 / 3)
retry_type
duration_ms
```

Không log full transcript nếu production privacy policy không cho phép.

Metrics hữu ích:

```text
translation.batch.success
translation.batch.retry
translation.batch.round2_all_failed   (vòng 2 vẫn hỏng toàn bộ → cân nhắc hạ MAX_TOKENS_PER_BATCH, §9.2)
translation.segment.retry
translation.segment.failed
translation.response.malformed
translation.response.missing
translation.resume.used
```

---

# 17. Billing / usage considerations

Retry missing only giúp giảm:

- token input;
- token output;
- latency;
- provider cost.

**Billing không đổi:**

- Studio translate tính phí theo số ký tự nguồn của mỗi operation (`_translate_quantity`), không theo call/token, nên retry nội bộ không ảnh hưởng phí user.
- Operation chết do restart, hoặc fail vì `LLMError`, đã được release charge. Lần chạy lại tính phí đủ như bình thường, nên user trả đúng 1 lần.
- **Không** giảm phí theo phần đã checkpoint, nếu giảm sẽ thu thiếu.

---

# 18. Suggested implementation structure

## 18.1. `backend/app/pipeline/translator.py`

Refactor thành các responsibility nhỏ hơn:

```text
build_global_context()
build_translation_batch()
build_translation_prompt()
parse_translation_response()
validate_translation_response()
_translate_batch()
retry_failed_segments()
_translate_single_segment_with_context()
translate_segments()
```

Có thể thêm internal dataclass/type:

```python
@dataclass
class TranslationItem:
    id: str
    source: str

@dataclass
class TranslationResult:
    id: str
    text: str
```

Không bắt buộc expose ra public API.

---

## 18.2. `backend/app/pipeline/llm/*`

Bảo đảm JSON object mode phù hợp với contract mới.

Optional:

```text
supports_structured_schema = True/False
```

Phase đầu chưa cần.

---

## 18.3. `backend/app/application/studio_operations.py`

Cần:

- load source segments;
- pass stable IDs;
- receive progress;
- checkpoint partial result;
- persist `global_context`;
- persist `failed_segment_ids`;
- resume nếu checkpoint valid.

Không giữ DB transaction dài trong lúc chờ LLM.

Giữ pattern hiện tại:

```text
commit/release DB
↓
LLM call
↓
short transaction để update progress/checkpoint
```

---

# 19. Pseudo-flow chi tiết

```python
def translate_segments(segments, target_lang, ...):
    context = load_or_build_global_context(...)

    completed = load_checkpoint_if_valid(...)

    pending = [
        seg for seg in segments
        if seg.id not in completed
    ]

    for batch in build_batches(pending):
        result = _translate_batch(
            batch=batch,
            global_context=context,
            previous_context=...,
            future_context=...,
        )

        # _translate_batch() đã tự xử lý:
        # - retry missing/invalid only
        # - 3 vòng: cả batch → nhóm câu lỗi → từng câu
        # - bounded retry budget
        validated = result.valid
        unresolved = result.failed

        persist_validated_results_atomic(validated)
        persist_failed_ids_atomic(unresolved)

        update_progress()

    final_failed = collect_unresolved_segments()

    return {
        "segments": merge_all_results(),
        "failed_segment_ids": final_failed,
        "global_context": context,
    }
```

---

# 20. Recovery algorithm

Pseudo:

Đã chốt (2026-10-02): **3 vòng cố định**, không đệ quy, không thang chia.

Giữ tên hàm cũ `_translate_batch()` và thay ruột bên trong (chốt 2026-10-02): hàm chỉ dùng nội bộ trong `translator.py`, tên vẫn đúng việc của nó, diff nhỏ và giữ được lịch sử git.

```python
def _translate_batch(items):
    """Trả (valid: {id: text}, failed: [id]). Đường dịch duy nhất cho cả batch lẫn từng câu."""
    # Vòng 1: cả batch
    valid, bad = attempt(items)        # 1 call, contract {id,text} + global/previous/future context
                                       # malformed ⇒ valid = {}, bad = items

    # Vòng 2: gửi lại đúng nhóm câu lỗi trong 1 request
    if bad:
        more, bad = attempt(bad)
        valid.update(more)

    # Vòng 3: câu nào vẫn lỗi → gửi riêng từng câu
    failed = []
    for item in bad:
        more, still_bad = attempt([item])
        valid.update(more)
        failed += [i.id for i in still_bad]   # vẫn lỗi → failed_segment_ids

    return valid, failed
```

- **Câu đúng giữ ngay**, không bao giờ bị gửi lại.
- **Số call luôn đoán trước được:** tối đa `2 + số câu còn lỗi sau vòng 2`. Batch 40 hỏng hoàn toàn thì tốn 42 call.
- **Malformed** không cần nhánh riêng: không lấy được câu nào thì cả nhóm là câu lỗi, vòng 2 tự gửi lại.
- **Câu "độc"** (làm hỏng hoặc bị chặn cả response) được tách ra ở vòng 3, nên chỉ câu đó failed.
- `LLMError` (lỗi provider) không bị bắt ở đây: operation abort (§8.3 Case C).

---

# 21. Test plan

## 21.1. Structured contract

Test:

- exact IDs;
- shuffled IDs;
- missing ID;
- duplicate ID;
- unknown ID;
- empty text;
- malformed JSON;
- wrong top-level shape.

---

## 21.2. Missing response

Input:

```text
A B C D
```

LLM:

```text
A C D
```

Expect:

- A/C/D được giữ;
- B được retry;
- không gọi lại A/C/D.

---

## 21.3. Duplicate ID

LLM:

```json
[
  {"id": "B", "text": "..."},
  {"id": "B", "text": "..."}
]
```

Expect:

- B invalid;
- retry B;
- không silently lấy bản cuối.

---

## 21.4. Unknown ID

LLM trả:

```text
A B X
```

Expect:

- X bị ignore/reject;
- missing IDs được retry;
- không tạo segment mới.

---

## 21.5. Same-count wrong mapping

Tạo fixture:

```text
expected IDs: A B C
received IDs: A C X
```

Count vẫn = 3.

Expect validator fail.

Đây là regression test quan trọng để chứng minh V2 tốt hơn length-check hiện tại.

---

## 21.6. Retry 3 vòng

Mock provider, 3 kịch bản:

```text
a) vòng 1: 40 câu, 12 lỗi → vòng 2: 12 câu, đúng hết
b) vòng 1: malformed      → vòng 2: 40 câu, đúng hết
c) mọi request ≥ 2 câu đều malformed, request 1 câu thì đúng
```

Expect:

- a) đúng 2 call; vòng 2 chỉ chứa 12 câu lỗi, 28 câu đúng không bị gửi lại;
- b) đúng 2 call, đủ 40 ID;
- c) đúng 42 call (1 + 1 + 40), đủ 40 ID;
- câu lỗi cả 3 vòng → vào `failed`, không có vòng thứ 4.

---

## 21.7. Partial invalid output

40 item:

- 38 valid;
- 1 empty;
- 1 copy-through.

Expect:

- 38 giữ nguyên;
- retry đúng 2.

---

## 21.8. Previous + future context

Assert prompt có:

- previous source;
- previous translation;
- current IDs;
- future source;
- future IDs không xuất hiện trong expected output contract.

---

## 21.9. Checkpoint resume

Simulate:

```text
batch 1 complete
batch 2 complete
process dies
```

Restart.

Expect:

- batch 1/2 không gọi LLM lại;
- tiếp tục batch 3.

---

## 21.10. Checkpoint invalidation

Thay:

```text
source_revision_hash
```

Expect:

- checkpoint cũ không được reuse.

---

## 21.11. PostgreSQL lost update regression

Simulate progress update concurrent với checkpoint/result update.

Expect:

- không field nào bị reset về state cũ;
- partial update không overwrite unrelated column.

---

# 22. Rollout plan

## Phase 1 — Reliability core

Ưu tiên cao nhất.

Implement:

- `{id,text}` structured input/output;
- JSON object contract;
- strict validator;
- retry missing only;
- previous source + translation;
- future source context;
- retry 3 vòng (§20);
- **remove legacy whole-batch retry + `translate_one()` fallback**;
- single-segment recovery dùng cùng structured contract/context;
- `on_failed` + `failed_segment_ids` trong output Studio (§12.1); lỗi provider → abort;
- automation dừng ở lồng tiếng khi còn câu chưa dịch, không bỏ qua im (§12.2, P05b);
- regression tests.

Không cần DB migration nếu chưa làm checkpoint.

---

## Phase 2 — Durable execution

Implement:

- translation checkpoint, khóa theo nội dung (§11.4);
- lần chạy lại tự dùng checkpoint;
- source revision validation;
- partial output persistence;
- persist `failed_segment_ids` vào checkpoint.

Có thể cần migration tùy vị trí lưu state.

---

## Phase 3 — Studio UX

Implement:

- partial translation status;
- row markers;
- `Retry failed translations`;
- navigate tới failed rows;
- error classification thân thiện.

---

## Phase 4 — Long transcript optimization

Optional:

- hierarchical global context;
- metrics-based threshold;
- provider structured schema optimization.

---

# 23. Acceptance criteria

Translation Engine V2 được xem là hoàn tất khi:

1. LLM trả thiếu 1 segment trong batch 40:
   - hệ thống biết chính xác ID nào thiếu;
   - chỉ retry segment đó.

2. LLM trả đủ 40 item nhưng có duplicate/unknown ID:
   - ID duplicate bị coi invalid và retry, ID unknown bị bỏ;
   - các item hợp lệ khác trong response vẫn được giữ (đúng §7.2).

3. Segment hợp lệ trong partial response:
   - không bị dịch lại chỉ vì segment khác lỗi.

4. JSON mode:
   - prompt và provider đều dùng JSON object contract.

5. Retry:
   - bounded;
   - không infinite loop;
   - không retry lại toàn bộ batch khi chỉ một phần lỗi;
   - không fallback sang `translate_one()` cho toàn bộ batch.

6. Legacy fallback:
   - flow `retry whole batch × N → translate_one() toàn batch` đã bị loại khỏi Translation Engine V2;
   - batch size `1` vẫn dùng cùng structured contract và context;
   - hết retry budget thì đưa segment vào `failed_segment_ids`.

7. Batch malformed:
   - vòng 2 gửi lại cả nhóm, vòng 3 gửi từng câu; tối đa 42 call cho batch 40.

7. Previous context:
   - có source + translation.

8. Future context:
   - có source;
   - không bị dịch nhầm.

9. Global context:
   - summary/glossary/tone hiện tại vẫn được giữ.

10. Crash giữa operation:
    - sau Phase 2, resume không dịch lại batch đã checkpoint.

11. Partial failure:
    - operation không mất các câu thành công;
    - expose được `failed_segment_ids`.

13. Test suite:
    - có regression test cho missing, duplicate, unknown, same-count wrong mapping, retry 3 vòng và resume.

---

# 24. Quyết định kiến trúc

## Giữ lại từ 4K Studio hiện tại

- global context;
- glossary;
- tone/pronouns;
- translate style;
- language/script rules;
- unspeakable repair;
- provider abstraction;
- reuse global context cho AI shorten;
- release DB transaction trước long LLM call.

## Học từ `gemini-srt-translator`

- structured item identity;
- strict output validation;
- gửi lại request nhỏ hơn khi lỗi (V2 làm đơn giản: nhóm câu lỗi → từng câu, không dùng thang chia);
- durable resume/checkpoint semantics.

## Học từ `Caption-Trans`

- future source context;
- retry failed segments only;
- partial translation result/UX.

## Loại bỏ khỏi translation flow hiện tại

- retry nguyên batch cố định nhiều lần chỉ vì response thiếu/mismatch;
- fallback `[translate_one(t) for t in texts]` cho toàn bộ batch;
- prompt/contract riêng cho single fallback;
- mapping translation theo array position.

## Không mang vào

- Whisper/WhisperX;
- subtitle segmentation;
- audio context ở phase này;
- CLI progress file;
- native Gemini-only architecture;
- SRT/ASS file workflow;
- API key rotation.

---

# 25. Kết luận

Translation Engine V2 không nhằm đổi model hay viết lại toàn bộ translator.

Mục tiêu chính là thay đổi cách 4K Studio **tin và xử lý output của LLM**.

Nguyên tắc mới:

```text
LLM output ≠ accepted result

LLM output
    ↓
parse
    ↓
validate identity
    ↓
validate content
    ↓
repair / retry
    ↓
checkpoint
    ↓
accepted result
```1

Khi hoàn tất, lỗi “LLM hay trả thiếu câu” sẽ không còn là lỗi làm batch thất bại mù mờ.

Hệ thống sẽ biết:

```text
câu nào thiếu
câu nào sai
câu nào đã đúng
câu nào cần retry
```

và xử lý đúng phần lỗi thay vì dịch lại toàn bộ.

**Không còn legacy fallback toàn batch.** Bước cuối của recovery chỉ là batch size `1` trong cùng engine, cùng context, cùng structured contract và cùng validator; nếu vẫn không đạt thì fail đúng segment đó.

---

## Nghiệm thu (2026-10-03)

Chi tiết: [P11-nghiem-thu.md](P11-nghiem-thu.md).

| Hạng mục | Kết quả |
|---|---|
| 13 acceptance criteria §23 | ✅ đủ, mỗi tiêu chí có regression test |
| BE full suite | 20 failed + 1 error, toàn bộ có sẵn từ baseline P00 (2 mục lệch chạy riêng pass) |
| FE vitest / build | 2 fail có sẵn (`seoCrawlFiles`, CRLF) / pass |
| Dịch thật 10 project (2.112 câu) | 73 call LLM, 1 câu failed, 0 lẫn chữ Hán, 0 `translate_one`, tone không còn "hoặc" |
| Resume checkpoint | chết sau 3 batch → resume 4 call, 0 trích context, 279/279 |
| Câu "OK" bị `COPY_THROUGH` (§7.3) | ✅ sửa: vòng 3 câu nguồn chữ Latin chép nguyên thì giữ nguyên |
| Còn mở | automation P05b chưa chạy qua UI; P10 bỏ |
