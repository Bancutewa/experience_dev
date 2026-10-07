# CI02: Backend: module KB, hằng số và validator dữ liệu

> Spec: §6.1–§6.5, §27.3, §28, §30.1. Phụ thuộc: CI01. Size: M.

**Làm gì:** tạo `backend/app/pipeline/translation_knowledge.py` với các hằng version/ngưỡng và hàm `validate_knowledge_response()` cho các trường toàn cục: `summary`, `characters`, `relationships`, `address_rules`, `fixed_terms`.

**Đạt được gì:** mọi chỗ dùng KB về sau nhận dữ liệu đã sạch: id nhân vật tham chiếu đúng, giới tính chỉ 3 giá trị, confidence trong 0..1. KB thiếu một phần vẫn dùng được phần hợp lệ.

## Checklist

### Hằng số (một chỗ duy nhất, §6.4)
- [ ] `SCHEMA_VERSION = 1`, `ANALYSIS_VERSION = "character-intelligence-v1"`
- [ ] `HARD_CONFIDENCE = 0.85`, `SOFT_CONFIDENCE = 0.60` (chỉnh theo số đo CI01 nếu cần)
- [ ] `MIN_KB_SEGMENTS = 5`

### `validate_knowledge_response(data, target_lang) -> dict | None`
- [ ] Không phải object, hoặc không còn phần nào hợp lệ → `None`.
- [ ] `characters`: bắt buộc `id`, `canonical_name`, `source_names` (list chuỗi không rỗng), `gender`.
  - Gender ngoài `male` / `female` / `unknown` → `unknown`.
  - Trùng `id` → bỏ bản sau.
  - Tuỳ chọn: `gender_confidence`, `age_group`, `roles`, `traits`, `speech_style`, `evidence`.
- [ ] `relationships`: `from_character_id`, `to_character_id`, `type`, `confidence`; tham chiếu id không có → bỏ mục.
- [ ] `address_rules`: `speaker_id`, `addressee_id`, `self_form`, `address_form`, `source_forms`, `confidence`.
  - Tham chiếu id không có → bỏ mục.
  - Mỗi trường một dạng: có "/" hoặc "hoặc" thì giữ dạng đầu (giống `_one_pronoun_form`, `translator.py:199`).
- [ ] `fixed_terms`: `source_forms`, `target`, `kind`, `confidence`. Target còn chữ hệ khác khi đích là chữ Latin → bỏ (giống `_glossary_pairs`, `translator.py:214`).
- [ ] Confidence không phải số hoặc ngoài 0..1 → bỏ mục đó.
- [ ] `evidence` chỉ giữ `segment_id` + `type`, không chép câu (§28).
- [ ] Trường ngoài schema → bỏ.

## Không làm
- Chưa có `contextual_terms` (CI09) và `segment_semantics` (đã bỏ, D4 = c).
- Không gọi LLM, không đụng DB, không sửa `translator.py`.

## Test (`backend/tests/test_translation_knowledge.py`)
- [ ] Object hợp lệ → giữ nguyên các trường đúng.
- [ ] Không phải object / list rỗng hết → `None`.
- [ ] Trùng id nhân vật → còn 1.
- [ ] Gender lạ → `unknown`.
- [ ] Confidence 1.3 / -0.1 / "cao" → mục bị bỏ.
- [ ] `address_rules` / `relationships` trỏ tới id không có → mục bị bỏ, phần khác giữ.
- [ ] `address_form` "chị/đại tỉ" → "chị".
- [ ] Fixed term target còn chữ Hán khi đích `vi` → bỏ.
- [ ] KB chỉ có `characters` (thiếu các phần khác) → vẫn trả về (§27.3).

## Nghiệm thu
- [ ] Test file mới pass.
- [ ] Mỗi luật trong checklist có ít nhất 1 test.
- [ ] Không file nào khác trong repo thay đổi.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py
```

## Kết quả
_(chưa làm)_
