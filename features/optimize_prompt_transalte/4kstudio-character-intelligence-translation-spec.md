claude --resume c3eb5bf7-3ff9-4c69-8908-411f911ccc0f
# 4K Studio — Character Intelligence & Translation Knowledge Base

**Status:** Proposed  
**Target branch:** `develop`  
**Reviewed baseline:** `96c987320c8605b89410d9d1d970030a96a64f18`  
**Primary scope:** Translation  
**Future consumers:** Character-based TTS / dubbing  
**Out of scope for this wave:** Whisper diarization, audio speaker identification, per-character voice UI

---

## 1. Bối cảnh

Translation Engine V2 hiện tại đã có các nền tảng tốt:

- response contract theo `{id, text}`;
- strict validator cho missing / duplicate / empty / copy-through / unspeakable output;
- retry theo failed segment;
- previous context 5 câu;
- future context 3 câu;
- global context gồm `summary`, `glossary`, `tone_and_pronouns`;
- PostgreSQL checkpoint/resume;
- retry/resume không dịch lại các segment đã hoàn thành;
- glossary được lọc theo relevance của batch;
- prompt đã bắt đầu mô tả nhân vật, giới tính, quan hệ và xưng hô.

Tuy nhiên Translation Engine hiện vẫn có một giới hạn lớn:

> Global context chủ yếu vẫn là prose + glossary dạng `src -> target`, trong khi nhiều quyết định dịch tiếng Việt phụ thuộc vào **entity, giới tính, người nói, người nghe, quan hệ và bối cảnh**.

Các lỗi điển hình:

- cùng một nhân vật lúc được gọi là `đại tỉ`, lúc `chị gái`, lúc `bạn`;
- `老板` bị khóa thành `ông chủ` dù người được nhắc tới là nữ;
- `老师` có thể cần dịch thành `thầy`, `cô`, `giáo viên`;
- `姐姐`, `哥`, `前辈`, `师父`, `老板`, `经理` không thể luôn map một-một sang tiếng Việt;
- đại từ `你`, `我`, `他`, `她` và cách xưng hô phải phụ thuộc vào đúng cặp nhân vật;
- một nhân vật có thể xưng hô khác nhau với từng người khác nhau;
- model có thể hiểu đúng ở batch này nhưng đổi cách xưng hô ở batch sau.

Đây không chỉ là vấn đề prompt. Đây là vấn đề thiếu một lớp semantic state có cấu trúc và có thể tái sử dụng.

---

# 2. Mục tiêu

Xây dựng một lớp **Character Intelligence / Translation Knowledge Base** cho mỗi transcript.

Lớp này phải:

1. Hiểu các nhân vật chính trong transcript.
2. Xác định alias, giới tính, vai trò và quan hệ giữa nhân vật.
3. Xác định cách xưng hô theo đúng **speaker -> addressee**.
4. Xác định những term cố định và những term phải resolve theo context.
5. Suy luận speaker / addressee / entity được nhắc tới cho từng segment khi có đủ bằng chứng.
6. Persist kết quả để lần dịch sau không cần phân tích lại nếu transcript không đổi.
7. Cung cấp context tối thiểu nhưng đủ dùng cho từng translation batch.
8. Cho phép consistency validator kiểm tra các rule cứng sau khi dịch.
9. Không ép model phải đoán khi không đủ dữ liệu.
10. Mở đường cho feature TTS theo từng nhân vật trong tương lai.

---

# 3. Non-goals

Wave này **không** triển khai:

- speaker diarization từ audio;
- speaker embedding;
- voice cloning;
- tự động chọn voice TTS cuối cùng;
- UI chọn voice theo character;
- sửa Whisper pipeline;
- xác định speaker từ waveform;
- series-level character memory giữa nhiều project;
- human review UI đầy đủ cho character graph;
- auto-regenerate TTS khi sửa character mapping.

Data model phải mở cho các feature này, nhưng implementation hiện tại chỉ phục vụ translation.

---

# 4. Nguyên tắc thiết kế

## 4.1 Không coi mọi từ là glossary cố định

Phải tách:

### Fixed term

Ví dụ:

```json
{
  "source": "玄天宗",
  "target": "Huyền Thiên Tông"
}
```

Đây là mapping cố định.

### Contextual term

Ví dụ:

```json
{
  "source": "老板",
  "semantic_type": "role_title",
  "meaning": "owner_or_boss"
}
```

Không được hard-code:

```text
老板 -> ông chủ
```

Vì output phụ thuộc vào entity được nhắc tới.

---

## 4.2 Xưng hô là quan hệ giữa hai nhân vật

Không model:

```text
姐姐 = đại tỉ
```

Mà model:

```text
Character A -> Character B = gọi "đại tỉ"
```

Ví dụ:

```json
{
  "speaker_id": "char_2",
  "target_id": "char_1",
  "self_form": "em",
  "address_form": "đại tỉ"
}
```

---

## 4.3 Unknown tốt hơn wrong

Nếu không đủ bằng chứng:

```json
{
  "gender": "unknown"
}
```

thay vì đoán.

Nếu không chắc speaker:

```json
{
  "speaker_id": null,
  "speaker_confidence": 0.31
}
```

Không được ép assign 100% segment.

---

## 4.4 Global understanding, local injection

Knowledge Base có thể khá giàu.

Nhưng translation batch chỉ nhận những dữ liệu liên quan.

```text
Full Transcript
      |
      v
Translation Knowledge Base
      |
      v
Relevance Filter
      |
      v
Batch-specific Context
```

Không dump toàn bộ KB vào mọi request.

---

## 4.5 Persist semantic context độc lập với checkpoint

Phải tách rõ:

### Translation Checkpoint

Dùng để resume operation đang dang dở.

- chứa partial translations;
- chứa failed ids;
- có thể xóa khi operation thành công.

### Translation Knowledge Base

Dùng để mô tả transcript.

- không phải partial execution state;
- không xóa khi translate thành công;
- reuse cho lần translate khác;
- invalidate khi transcript semantic source thay đổi.

---

# 5. Kiến trúc tổng thể

```text
Transcript
   |
   v
Knowledge Analysis
   |
   +-- Characters
   +-- Aliases
   +-- Gender / Role
   +-- Relationships
   +-- Address Rules
   +-- Fixed Terms
   +-- Contextual Terms
   +-- Story / Domain Summary
   +-- Segment Speaker Hints
   +-- Segment Addressee Hints
   +-- Mentioned Entity Hints
   |
   v
Persistent Translation Knowledge Base
   |
   +-------------------------------+
   |                               |
   v                               v
Translation Batch              Future TTS
   |                               |
   v                               v
Relevant Context              speaker_id -> voice profile
   |
   v
LLM Translation
   |
   v
Consistency Validator
   |
   +-- valid -> save
   |
   +-- violated -> retry only violated segments
```

---

# 6. Data model

## 6.1 Translation Knowledge Base

Đề xuất logical schema:

```json
{
  "schema_version": 1,
  "source_revision_hash": "...",
  "target_language": "vi",
  "analysis_version": "character-intelligence-v1",

  "summary": "...",

  "characters": [],
  "relationships": [],
  "address_rules": [],
  "fixed_terms": [],
  "contextual_terms": [],
  "segment_semantics": {}
}
```

---

## 6.2 Character

```json
{
  "id": "char_1",
  "canonical_name": "Lâm Tuyết",
  "source_names": ["林雪", "雪儿"],
  "gender": "female",
  "gender_confidence": 0.96,
  "age_group": "young_adult",
  "roles": ["older_sister"],
  "traits": ["calm"],
  "speech_style": "điềm tĩnh",
  "evidence": [
    {
      "segment_id": "123",
      "type": "relation_term"
    }
  ]
}
```

### Required

- `id`
- `canonical_name`
- `source_names`
- `gender`

### Optional

- `age_group`
- `roles`
- `traits`
- `speech_style`
- `evidence`

### Gender enum

```text
male
female
unknown
```

Không thêm giá trị suy diễn nếu chưa có use case rõ ràng.

---

## 6.3 Relationship

```json
{
  "from_character_id": "char_2",
  "to_character_id": "char_1",
  "type": "younger_sibling_to_older_sibling",
  "description": "char_2 là em của char_1",
  "confidence": 0.94
}
```

Relationship mô tả quan hệ semantic.

Không dùng relationship trực tiếp làm canonical translation rule.

---

## 6.4 Address Rule

```json
{
  "speaker_id": "char_2",
  "addressee_id": "char_1",
  "self_form": "em",
  "address_form": "đại tỉ",
  "source_forms": ["姐姐", "姐"],
  "confidence": 0.96
}
```

Đây là dữ liệu cứng nhất cho xưng hô.

### Rule

Nếu `confidence` dưới threshold:

- không inject như hard constraint;
- chỉ có thể inject như hint;
- hoặc không inject.

Đề xuất:

```text
>= 0.85 : hard
0.60 - 0.84 : soft
< 0.60 : ignored
```

Threshold phải config được trong code, không hard-code rải rác.

---

## 6.5 Fixed Term

```json
{
  "source_forms": ["玄天宗"],
  "target": "Huyền Thiên Tông",
  "kind": "organization",
  "confidence": 0.98
}
```

Các loại điển hình:

```text
person_name
place
organization
technique
product
brand
title
domain_term
```

---

## 6.6 Contextual Term

```json
{
  "source_forms": ["老板"],
  "semantic_type": "role_title",
  "meaning": "owner_or_boss",
  "rendering_rules": [
    {
      "when": {
        "referenced_gender": "male",
        "role": "shop_owner"
      },
      "target": "ông chủ"
    },
    {
      "when": {
        "referenced_gender": "female",
        "role": "shop_owner"
      },
      "target": "bà chủ"
    },
    {
      "when": {
        "role": "workplace_superior"
      },
      "target": "sếp"
    }
  ],
  "unknown_fallback": "chủ"
}
```

Wave đầu không nhất thiết phải implement một rule engine generic phức tạp.

Có thể giữ data đơn giản hơn:

```json
{
  "source": "老板",
  "type": "gender_sensitive_role",
  "meaning": "owner_or_boss"
}
```

và để translation prompt resolve bằng character metadata.

Mục tiêu quan trọng là **không đưa contextual term vào fixed glossary**.

---

## 6.7 Segment Semantics

```json
{
  "123": {
    "speaker_id": "char_2",
    "speaker_confidence": 0.93,
    "addressee_ids": ["char_1"],
    "addressee_confidence": 0.84,
    "mentions": [
      {
        "source_term": "老板",
        "entity_id": "char_3",
        "confidence": 0.91
      }
    ]
  }
}
```

Không yêu cầu tất cả segment phải có entry.

Không yêu cầu `speaker_id` luôn có giá trị.

---

# 7. Persistence

## 7.1 DB table mới

Đề xuất:

```text
translation_knowledge_bases
```

Columns:

```text
id
project_id
source_revision_hash
target_lang
analysis_version
schema_version
knowledge_json
created_at
updated_at
```

Unique key:

```text
(project_id, source_revision_hash, target_lang, analysis_version)
```

Không đưa `translate_style_hash` vào key mặc định.

Lý do:

- identity;
- gender;
- relationship;
- aliases;
- role;

không nên thay đổi chỉ vì user đổi style.

Nếu style thực sự ảnh hưởng address form, xử lý ở layer resolution / translation style, không rebuild toàn bộ entity graph.

---

## 7.2 Invalidation

Knowledge Base invalid khi:

```text
source_revision_hash thay đổi
OR target_lang thay đổi
OR analysis_version thay đổi
OR schema_version thay đổi
```

Không invalid chỉ vì:

- retry failed segment;
- rerun translate;
- application restart;
- translate operation id thay đổi.

---

## 7.3 Source revision hash

Reuse logic hiện có:

```python
source_revision_hash(segments)
```

Hash `(id, text)` theo đúng order.

Không đưa timestamp vào hash nếu thay timestamp không thay semantic text.

---

# 8. Knowledge analysis flow

## 8.1 Khi nào chạy

Hiện tại code chỉ extract global context khi có >= 2 translation batches.

Spec mới:

> Knowledge analysis không phụ thuộc số translation batch.

Nếu knowledge chưa tồn tại và transcript đủ điều kiện analysis:

```text
analyze once
```

Sau đó translation dùng KB dù chỉ có một batch.

Có thể có threshold để tránh phân tích video cực ngắn:

```text
if non_empty_segments < MIN_KB_SEGMENTS:
    skip or use inline lightweight mode
```

Đề xuất default:

```text
MIN_KB_SEGMENTS = 5
```

Nhưng đây là tuning value, không phải semantic requirement.

---

## 8.2 Input

Analyzer nhận:

```json
{
  "target_language": "vi",
  "segments": [
    {
      "id": "1",
      "text": "..."
    }
  ]
}
```

Analyzer phải được thấy segment id.

Không dùng `"\n".join(texts)` làm format duy nhất nữa.

Lý do:

- cần trả semantic mapping theo segment id;
- cần trace evidence;
- tránh ambiguity khi câu giống nhau;
- phục vụ speaker inference.

---

## 8.3 Output contract

Response bắt buộc JSON object.

Ví dụ:

```json
{
  "summary": "...",

  "characters": [
    {
      "id": "char_1",
      "canonical_name": "Lâm Tuyết",
      "source_names": ["林雪"],
      "gender": "female",
      "gender_confidence": 0.95,
      "roles": ["shop_owner"]
    }
  ],

  "relationships": [],

  "address_rules": [],

  "fixed_terms": [],

  "contextual_terms": [
    {
      "source": "老板",
      "type": "gender_sensitive_role"
    }
  ],

  "segment_semantics": {
    "101": {
      "speaker_id": "char_2",
      "speaker_confidence": 0.91,
      "addressee_ids": ["char_1"],
      "mentions": [
        {
          "source_term": "老板",
          "entity_id": "char_1",
          "confidence": 0.94
        }
      ]
    }
  }
}
```

---

# 9. Analyzer prompt requirements

Analyzer prompt phải có các nguyên tắc:

1. Không đoán khi thiếu bằng chứng.
2. `unknown` tốt hơn gender sai.
3. Không đưa danh từ thường vào fixed glossary.
4. Chỉ đưa fixed term khi target có thể giữ ổn định toàn video.
5. Các term phụ thuộc gender/role/context phải vào `contextual_terms`.
6. Quan hệ phải phân biệt hướng.
7. Address rule phải có speaker + addressee.
8. Không map một role-title gender-neutral thành một target có gender nếu chưa resolve entity.
9. Speaker inference phải có confidence.
10. Addressee inference phải có confidence.
11. Mentioned entity resolution phải có confidence.
12. Không tạo hai character chỉ vì ASR viết khác tên.
13. Alias phải merge nếu cùng entity.
14. Nếu không chắc hai alias là một người, giữ tách hoặc bỏ alias.
15. Character id phải stable trong chính response.

---

# 10. Speaker inference

## 10.1 Scope

Speaker inference từ transcript.

Không dùng audio.

Không claim đây là diarization.

---

## 10.2 Evidence

Có thể dùng:

- self-reference;
- cách nhân vật khác gọi người nói;
- hội thoại turn-taking;
- quan hệ;
- nội dung;
- vocative;
- previous/future lines;
- lời giới thiệu;
- tên được nhắc trong câu;
- role-specific speech.

Không được dựa mù vào đại từ thứ ba do ASR có thể sai.

---

## 10.3 Confidence

Mỗi assignment có score 0..1.

Ví dụ:

```json
{
  "speaker_id": "char_2",
  "speaker_confidence": 0.91
}
```

Rule:

```text
>= 0.85  : usable as hard speaker context
0.60-0.84: soft hint
< 0.60   : treat as unknown
```

---

## 10.4 Không cần resolve 100%

Ví dụ:

```text
嗯
什么
走吧
真的吗
```

Nếu không đủ tín hiệu:

```json
{
  "speaker_id": null,
  "speaker_confidence": 0.2
}
```

Không tạo false certainty.

---

# 11. Batch relevance filter

Translation request không nhận full KB.

## 11.1 Batch relevance input

Dựa trên:

- source text trong current batch;
- previous context;
- future context;
- segment semantics;
- character aliases;
- fixed term source forms;
- contextual term source forms.

---

## 11.2 Inject

Batch-specific knowledge:

```json
{
  "summary": "...",

  "characters": [
    {
      "id": "char_1",
      "name": "Lâm Tuyết",
      "gender": "female",
      "roles": ["shop_owner"]
    }
  ],

  "address_rules": [
    {
      "speaker": "char_2",
      "addressee": "char_1",
      "self": "em",
      "call": "đại tỉ"
    }
  ],

  "fixed_terms": [
    {
      "source": "玄天宗",
      "target": "Huyền Thiên Tông"
    }
  ],

  "contextual_terms": [
    {
      "source": "老板",
      "meaning": "owner_or_boss"
    }
  ],

  "segment_semantics": {
    "123": {
      "speaker": "char_2",
      "addressee": ["char_1"],
      "mentions": [
        {
          "source": "老板",
          "entity": "char_1"
        }
      ]
    }
  }
}
```

---

# 12. Translation prompt changes

## 12.1 Fixed terminology

Rule:

```text
Fixed term đã chốt thì phải dùng đúng target.
Không tự chọn synonym.
```

---

## 12.2 Address rule

Rule:

```text
Nếu speaker và addressee đã resolve với confidence đủ cao,
bắt buộc dùng self/address form tương ứng.
```

Ví dụ:

```text
speaker = char_2
addressee = char_1
self = em
address = đại tỉ
```

Model không được đổi thành:

```text
tôi / bạn
chị gái
chị
```

nếu source đang thực sự dùng quan hệ đó.

---

## 12.3 Contextual term

Rule:

```text
Không được áp fixed translation cho contextual term.
Phải resolve theo entity + gender + role + scene.
```

Ví dụ:

```text
老板 + referenced entity female + shop owner
=> bà chủ
```

Nếu entity unknown:

```text
=> ưu tiên cách neutral hợp ngữ cảnh
```

Không tự đoán gender.

---

# 13. Consistency validator

Hiện validator chỉ kiểm shape / completeness / speakability / copy-through.

Bổ sung semantic consistency validation.

## 13.1 Fixed term violation

Input:

```text
source contains 玄天宗
fixed target = Huyền Thiên Tông
```

Output không chứa canonical target khi source rõ ràng dùng term đó:

```text
FIXED_TERM_VIOLATION
```

---

## 13.2 Address rule violation

Nếu segment semantics xác định:

```text
speaker = A
addressee = B
address_form = đại tỉ
```

và source chứa một source form thuộc rule:

```text
姐姐
```

nhưng output dùng:

```text
chị gái
```

=> `ADDRESS_RULE_VIOLATION`.

Không nên attempt fuzzy linguistic validation cho mọi đại từ trong wave đầu.

Chỉ validate những rule có signal mạnh và deterministic.

---

## 13.3 Contextual term violation

Chỉ validate khi resolved rendering đủ chắc chắn.

Ví dụ KB biết:

```text
老板 -> char_owner
char_owner.gender = female
char_owner.role = shop_owner
```

Expected canonical:

```text
bà chủ
```

Nếu output:

```text
ông chủ
```

=> `CONTEXTUAL_TERM_VIOLATION`.

Nếu gender unknown:

- không fail;
- chỉ prompt hint.

---

## 13.4 Retry

Semantic violation phải đi vào retry hiện có.

Ví dụ thêm `_RETRY_HINTS`:

```text
FIXED_TERM_VIOLATION
ADDRESS_RULE_VIOLATION
CONTEXTUAL_TERM_VIOLATION
```

Retry chỉ gửi segment lỗi.

Không fallback sang `translate_one()` context-free.

---

# 14. Checkpoint và Knowledge Base

## 14.1 Existing checkpoint

Giữ nguyên vai trò:

```json
{
  "global_context": {},
  "translations": {},
  "failed_segment_ids": []
}
```

Có thể chuyển `global_context` sang reference hoặc subset trong future refactor.

---

## 14.2 Knowledge Base persistence

Flow mới:

```text
Load KB
  |
  +-- found -> reuse
  |
  +-- missing -> analyze -> save KB
```

Sau đó mới translation.

Translation thành công:

```text
delete translation checkpoint
KEEP knowledge base
```

---

# 15. Style và Knowledge Base

Không dùng `translate_style_hash` làm key của KB.

Tách:

### Semantic truth

- character identity;
- gender;
- role;
- relationship;
- aliases;
- referenced entity;
- speaker;
- addressee.

### Rendering preference

- đại tỉ vs chị;
- bổn tọa vs ta;
- hiện đại vs cổ trang;
- Gen Z vs trang trọng.

Trong wave đầu, address rule có thể được analyzer resolve theo style hiện tại.

Nhưng lâu dài nên tách:

```json
{
  "relationship": "...",
  "source_address": "姐姐",
  "semantic_relation": "older_sister"
}
```

và render:

```text
kiếm hiệp -> đại tỉ
hiện đại -> chị
```

Để đổi style không cần phân tích lại toàn transcript.

---

# 16. Single-batch translation

Behavior hiện tại:

```text
1 batch -> skip global context extraction
```

Behavior mới:

```text
1 batch vẫn có thể dùng KB
```

Nếu KB tồn tại:

```text
reuse
```

Nếu KB chưa có và transcript >= threshold:

```text
analyze once
```

Nếu quá ngắn:

```text
translation-only mode
```

---

# 17. Long transcript strategy

Wave đầu có thể vẫn dùng full transcript analysis nếu token budget cho phép.

Nhưng API phải thiết kế để sau này thay bằng hierarchical analysis.

Future strategy:

```text
Transcript
  |
  +-- chunk analysis
  |
  +-- chunk analysis
  |
  +-- chunk analysis
  |
  v
merge / deduplicate / resolve conflicts
  |
  v
final KB
```

Không để downstream phụ thuộc việc KB được tạo bằng một request hay nhiều request.

---

# 18. Conflict handling

Nếu analyzer/update phát hiện mâu thuẫn:

```text
char_1 gender female
vs
char_1 gender male
```

không silently overwrite.

Wave đầu:

```text
prefer existing high-confidence value
log conflict
```

Có thể lưu:

```json
{
  "conflicts": [
    {
      "type": "gender",
      "entity_id": "char_1",
      "existing": "female",
      "suggested": "male"
    }
  ]
}
```

Không cần UI conflict resolution trong wave này.

---

# 19. Service boundaries

Đề xuất module mới:

```text
backend/app/pipeline/translation_knowledge.py
```

Responsibilities:

```text
analyze_transcript(...)
validate_knowledge_response(...)
filter_knowledge_for_batch(...)
resolve_contextual_terms(...)
```

Persistence:

```text
backend/app/application/translation_knowledge.py
```

Responsibilities:

```text
load_knowledge(...)
save_knowledge(...)
delete_stale_knowledge(...)
```

Không nhồi toàn bộ vào `translator.py`.

---

# 20. Translator API

Đề xuất mở rộng:

```python
translate_segments(
    segments,
    target_lang,
    *,
    translate_style=None,
    knowledge=None,
    ...
)
```

Hoặc giữ internal:

```python
translate_segments(..., knowledge_context=...)
```

`translator.py` không tự query DB.

Caller `studio_operations.py` chịu trách nhiệm:

```text
load/create KB
pass KB into translator
persist checkpoint
persist operation output
```

Giữ dependency direction hiện tại.

---

# 21. Studio operation flow

Flow đề xuất trong `studio_operations.py`:

```text
1. resolve source_segments
2. resolve target_lang
3. compute source_revision_hash
4. load TranslationKnowledgeBase
5. if missing:
      commit DB transaction
      analyze transcript
      save KB in short DB session
6. load translation checkpoint
7. run translate_segments(... knowledge=kb ...)
8. save translate output
9. delete checkpoint
10. keep KB
```

Long LLM I/O vẫn phải nằm ngoài DB transaction.

---

# 22. Operation output

Translate operation output nên lưu reference/version:

```json
{
  "target_language": "vi",
  "translate_style": "...",
  "source_transcript_operation_id": "...",
  "knowledge_base": {
    "source_revision_hash": "...",
    "analysis_version": "character-intelligence-v1"
  },
  "failed_segment_ids": [],
  "segments": []
}
```

Không cần duplicate full KB vào every operation output nếu KB đã persist DB.

Có thể giữ `global_context` legacy trong giai đoạn migration.

---

# 23. Backward compatibility

Trong giai đoạn migration:

```text
if KB exists:
    use KB
else:
    existing global_context flow
```

Sau khi ổn định:

```text
remove legacy tone_and_pronouns-only path
```

Không cần big-bang migration.

---

# 24. TTS future compatibility

Wave hiện tại chưa dùng voice mapping.

Nhưng schema segment phải chuẩn bị:

```json
{
  "id": 123,
  "speaker_character_id": "char_2",
  "speaker_confidence": 0.91
}
```

Không gắn voice trực tiếp vào segment.

Future:

```text
CharacterVoice
character_id -> voice_profile_id
```

TTS:

```text
segment
 -> speaker_character_id
 -> voice profile
 -> synthesize
```

Nếu sửa speaker mapping:

```text
segment speaker changes
```

voice tự follow character mới.

---

# 25. TTS invalidation future

Không implement wave này.

Nhưng design phải support:

```text
voice của char_2 thay đổi
=> regenerate chỉ segment speaker=char_2
=> rejoin voiceover
```

Không regenerate toàn video.

---

# 26. Observability

Log events đề xuất:

```text
translation.knowledge.cache_hit
translation.knowledge.cache_miss
translation.knowledge.analysis_started
translation.knowledge.analysis_completed
translation.knowledge.analysis_failed

translation.knowledge.characters
translation.knowledge.address_rules
translation.knowledge.contextual_terms

translation.semantic_validation.failed
translation.semantic_validation.retry
```

Metrics:

```text
knowledge_analysis_latency
knowledge_cache_hit_rate
characters_per_project
speaker_resolution_rate
high_confidence_speaker_rate
address_rule_count
semantic_violation_rate
semantic_retry_success_rate
```

Không log full transcript.

---

# 27. Failure behavior

## 27.1 Knowledge analysis provider error

Không block toàn product nếu muốn graceful degradation.

Đề xuất:

```text
analysis fail
=> translation chạy V2 hiện tại
=> log warning
=> no KB
```

Không được tạo empty KB và persist như success nếu lỗi provider.

---

## 27.2 Invalid KB JSON

```text
do not persist
fallback current translation flow
```

---

## 27.3 Partial KB

Cho phép.

Ví dụ có:

```text
characters
fixed_terms
```

nhưng chưa có:

```text
speaker mapping
```

translation vẫn dùng được phần hợp lệ.

---

# 28. Security / privacy

Knowledge Base chứa text-derived semantic information.

Không lưu full transcript duplicate nếu không cần.

Evidence nên chỉ lưu segment id, không duplicate nguyên văn trừ khi cần debug.

Không log prompt/full KB ở production info log.

---

# 29. Performance

## 29.1 Cache

Mục tiêu:

```text
same transcript + same target + same analysis_version
=> no repeated knowledge analysis
```

---

## 29.2 Prompt size

Filter theo relevance.

Không inject:

- character không liên quan;
- fixed term không xuất hiện;
- contextual term không xuất hiện;
- relationship không liên quan tới active characters.

---

## 29.3 Batch splitting

`_split_batches()` phải tính token sau khi inject batch-specific knowledge.

Không dùng frame size từ full global KB nếu actual injected context nhỏ hơn.

---

# 30. Tests

## 30.1 Knowledge analysis contract

Test:

- parses valid object;
- rejects invalid shape;
- invalid character id reference;
- duplicate character id;
- invalid gender;
- confidence outside 0..1;
- segment references unknown character;
- address rule references unknown character;
- contextual term must not be duplicated as conflicting fixed term.

---

## 30.2 Cache

Test:

```text
same transcript -> hit
text changed -> miss
order changed -> miss
target changed -> miss
analysis_version changed -> miss
style changed -> still hit
```

---

## 30.3 Gender-sensitive term

Case:

```text
老板
```

Female shop owner:

```text
bà chủ
```

Male shop owner:

```text
ông chủ
```

Unknown gender:

```text
not forced to ông chủ/bà chủ
```

---

## 30.4 Address consistency

KB:

```text
A -> B = đại tỉ
```

Batch 1:

```text
大姐 -> đại tỉ
```

Batch 2 LLM trả:

```text
chị gái
```

Expected:

```text
ADDRESS_RULE_VIOLATION
retry only segment 2
```

---

## 30.5 Speaker inference

High confidence:

```text
speaker metadata injected as hard context
```

Low confidence:

```text
not hard-enforced
```

Unknown:

```text
translation still works
```

---

## 30.6 Retry

Semantic violation:

```text
only bad ids resent
```

Previous/future context vẫn giữ.

KB vẫn giữ.

Không gọi context-free `translate_one()`.

---

## 30.7 Resume

Operation abort sau batch 3:

```text
checkpoint translations reused
KB reused
knowledge analysis NOT rerun
```

---

## 30.8 Single batch

Single batch:

```text
KB exists -> use KB
```

Không còn test:

```text
single batch => always no context
```

---

# 31. Acceptance criteria

Feature đạt khi:

1. Cùng một cặp nhân vật không tự đổi cách xưng hô giữa các batch khi KB có high-confidence address rule.
2. `老板` không bị hard-map thành `ông chủ` nếu referenced owner là nữ.
3. Khi gender unknown, hệ thống không tự ép gendered rendering.
4. Retry translation không làm mất character/address context.
5. Same transcript rerun không gọi knowledge analysis lại.
6. Transcript thay đổi làm KB invalid.
7. Đổi translate style không bắt buộc rebuild semantic KB.
8. Single-batch translation có thể dùng character knowledge.
9. Speaker inference có confidence và cho phép unknown.
10. Existing Translation Engine V2 strict `{id,text}` contract vẫn giữ nguyên.
11. Existing partial retry behavior vẫn giữ nguyên.
12. Existing checkpoint recovery vẫn hoạt động.
13. Long LLM I/O không nằm trong DB transaction.
14. Không phát sinh whole-row stale update pattern.
15. Data model đủ để sau này map `character_id -> voice_profile_id`.

---

# 32. Implementation phases

## Phase 1 — Persistent KB foundation

- table `translation_knowledge_bases`;
- source hash;
- load/save;
- analyzer structured output;
- fixed terms;
- characters;
- gender;
- roles;
- summary;
- reuse cache.

Mục tiêu: thay global context prose hiện tại bằng semantic object persist được.

---

## Phase 2 — Relationship & address rules

- relationships;
- pairwise address rules;
- speaker/addressee hints;
- prompt injection;
- semantic validator;
- retry violations.

Mục tiêu: fix `đại tỉ / chị gái / bạn`.

---

## Phase 3 — Contextual terms

- contextual term classification;
- mentioned entity resolution;
- gender-sensitive role rendering;
- validator cho high-confidence resolved cases.

Mục tiêu: fix `老板 -> ông chủ/bà chủ/sếp/chủ`.

---

## Phase 4 — Speaker semantics

- segment speaker inference;
- addressee inference;
- confidence threshold;
- persist segment semantics.

Mục tiêu: segment có stable semantic speaker mapping.

---

## Phase 5 — Character TTS foundation

Future, không implement wave hiện tại:

- `character_voice_profiles`;
- Studio UI chọn voice;
- TTS resolve voice theo `speaker_character_id`;
- selective TTS regeneration.

---

# 33. Đề xuất thứ tự code change

1. Tạo model + migration cho Knowledge Base.
2. Tách analyzer khỏi `translator.py`.
3. Thay `extract_global_context()` bằng compatibility wrapper quanh analyzer mới.
4. Persist KB trong `studio_operations.py`.
5. Pass KB vào `translate_segments()`.
6. Implement relevance filter.
7. Inject characters / relationships / address rules.
8. Implement semantic validator.
9. Add contextual term classification.
10. Add segment speaker semantics.
11. Update tests.
12. Sau khi ổn định mới remove legacy `tone_and_pronouns` path.

---

# 34. Những phần nên giữ nguyên từ Translation V2 hiện tại

Không thay:

- stable segment ids;
- strict JSON response;
- partial retry;
- previous context;
- future context;
- unspeakable validation;
- copy-through validation;
- PostgreSQL checkpoint;
- short DB transactions;
- failed-segment retry;
- no context-free fallback inside batch path.

Knowledge Base là một lớp bổ sung, không phải rewrite toàn Translation Engine.

---

# 35. Ví dụ end-to-end

Input:

```text
[101] 姐 你怎么来了
[102] 我来看看你
[103] 老板今天不在吗
[104] 她今天休息
```

Knowledge analysis:

```json
{
  "characters": [
    {
      "id": "char_a",
      "canonical_name": "A",
      "gender": "male"
    },
    {
      "id": "char_b",
      "canonical_name": "B",
      "gender": "female",
      "roles": ["older_sister"]
    },
    {
      "id": "char_owner",
      "canonical_name": "Vương Mai",
      "gender": "female",
      "roles": ["shop_owner"]
    }
  ],

  "address_rules": [
    {
      "speaker_id": "char_a",
      "addressee_id": "char_b",
      "self_form": "em",
      "address_form": "đại tỉ",
      "source_forms": ["姐", "姐姐"],
      "confidence": 0.95
    }
  ],

  "contextual_terms": [
    {
      "source": "老板",
      "type": "gender_sensitive_role"
    }
  ],

  "segment_semantics": {
    "101": {
      "speaker_id": "char_a",
      "addressee_ids": ["char_b"]
    },
    "102": {
      "speaker_id": "char_b",
      "addressee_ids": ["char_a"]
    },
    "103": {
      "speaker_id": "char_a",
      "mentions": [
        {
          "source_term": "老板",
          "entity_id": "char_owner",
          "confidence": 0.91
        }
      ]
    }
  }
}
```

Expected translation:

```text
101: Đại tỉ sao chị lại đến đây?
102: Chị đến thăm em
103: Hôm nay bà chủ không có ở đây à?
104: Hôm nay bà ấy nghỉ
```

Quan trọng:

- `姐` không tự đổi thành `chị gái`;
- `老板` không mặc định thành `ông chủ`;
- xưng hô được giữ theo đúng cặp;
- output vẫn được dịch theo từng segment id;
- future/previous context hiện tại vẫn hoạt động.

---

# 36. Kết luận kiến trúc

Feature này không nên được triển khai như:

```text
thêm prompt để model xưng hô tốt hơn
```

Mà nên được triển khai như một lớp domain mới:

```text
Character Intelligence
```

với persistent semantic state:

```text
Character
Relationship
Address Rule
Term
Speaker
Addressee
Mentioned Entity
```

Translation là consumer đầu tiên.

TTS theo từng nhân vật sẽ là consumer tiếp theo.

Nếu làm đúng boundary từ đầu, 4K Studio chỉ cần hiểu transcript một lần, sau đó có thể tái sử dụng cùng semantic knowledge cho translation, retry, rewrite, dubbing và các feature character-aware sau này.
