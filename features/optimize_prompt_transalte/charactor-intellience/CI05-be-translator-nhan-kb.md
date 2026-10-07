# CI05: Backend: `translate_segments` nhận KB, lọc theo batch, đưa vào prompt

> Spec: §4.4, §11, §12.1–§12.2, §20, §29.2–§29.3, §30.8. Phụ thuộc: CI02 (đo thật cần CI03), D2. Size: M.

**Làm gì:** thêm tham số `knowledge` cho `translate_segments`. Có KB thì không gọi `extract_global_context`; mỗi batch chỉ nhận thuật ngữ có trong batch; nhân vật + cặp xưng hô được render vào prompt thay cho `Glossary` / `Tone & Pronouns`.

**Đạt được gì:** bước dịch dùng dữ liệu nhân vật có cấu trúc, kể cả video 1 batch; prompt không phình theo độ lớn KB.

## Checklist

### API
- [ ] `knowledge: dict | None = None` ở `translate_segments` (`translator.py:533`), `_translate_batch` (`:407`), `build_translation_messages` (`:232`).
- [ ] Truyền qua `run_translate_segments` (`nodes/translate/__init__.py:45`) và `studio_nodes.run_translate` (`services/studio_nodes.py:45`).
- [ ] Có `knowledge` → không gọi `extract_global_context`, kể cả khi nhiều batch.
- [ ] Không có `knowledge` → theo D2 (flow cũ, hoặc dịch không context).

### Lọc theo batch (`filter_knowledge_for_batch` trong `translation_knowledge.py`)
- [ ] `fixed_terms`: chỉ mục có `source_forms` xuất hiện trong câu batch + câu trước + câu sau (như glossary hiện tại, `translator.py:247–255`).
- [ ] `characters` + `address_rules`: **gửi đủ** ở task này (README, mục "Khác với spec" #4). Không lọc theo từng câu (đã bỏ CI11).
- [ ] `address_rules`: confidence ≥ `HARD_CONFIDENCE` → ghi là bắt buộc; từ `SOFT_CONFIDENCE` tới dưới HARD → ghi là gợi ý; dưới SOFT → không gửi (§6.4).

### Prompt
- [ ] Mục `[GLOBAL CONTEXT]` (`translator.py:285–288`) render từ KB: Summary, Fixed terms (`{src, target}`), Characters (tên, giới tính, vai trò), Address rules (bắt buộc / gợi ý).
- [ ] Luật 5 (`:266`): fixed term đã chốt thì dùng đúng target, không tự đổi từ đồng nghĩa (§12.1); giữ ý "nhắc một phần thì dịch nghĩa thường".
- [ ] Luật 6 (`:267`): cặp đã có quy tắc bắt buộc thì phải dùng đúng tự xưng / cách gọi (§12.2).
- [ ] Hàm render dùng chung được cho CI07 (rút gọn câu).

### Chia batch
- [ ] `_split_batches` (`:379`) tính khung prompt theo KB **đã render** (§29.3), không theo toàn bộ KB thô.

### Checkpoint
- [ ] Resume giữ nguyên: KB do caller truyền vào, không lưu trong checkpoint.

## Không làm
- Không đọc/ghi DB trong translator.
- Không đổi contract `{id, text}`, validator, 3 vòng retry.

## Test
- [ ] Có KB → `extract_global_context` không được gọi.
- [ ] 1 batch + KB → prompt có nhân vật và cặp xưng hô (§30.8). Thay test "1 batch thì luôn không có context" (ghi tên test bị thay vào Kết quả).
- [ ] Fixed term không xuất hiện trong batch → không có trong prompt.
- [ ] Address rule confidence 0.9 → bắt buộc; 0.7 → gợi ý; 0.5 → vắng.
- [ ] Frame token tính theo phần đã render.
- [ ] Các test cũ nhóm translate vẫn pass.

## Đo
- [ ] Dịch `daitunhanxung` + project 48 với KB của CI03 (script, chưa qua Studio): chấm `grade_xung_ho.py`, so baseline.

## Nghiệm thu
- [ ] pytest nhóm translate pass (trừ test được thay có chủ đích, ghi tên).
- [ ] `daitunhanxung`: số câu sai xưng hô ≤ baseline.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py tests/test_llm_2pass_translate.py tests/test_translation_address_terms.py tests/test_translation_recovery.py tests/test_translation_validator.py tests/test_translate_progress.py
```

## Kết quả
_(chưa làm)_
