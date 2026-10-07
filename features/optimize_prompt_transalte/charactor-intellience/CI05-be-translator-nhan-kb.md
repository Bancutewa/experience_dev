# CI05: Backend: `translate_segments` nhận KB, lọc theo batch, đưa vào prompt

> Spec: §4.4, §11, §12.1–§12.2, §20, §29.2–§29.3, §30.8. Phụ thuộc: CI02 (đo thật cần CI03), D2. Size: M.

**Làm gì:** thêm tham số `knowledge` cho `translate_segments`. Có KB thì không gọi `extract_global_context`; mỗi batch chỉ nhận thuật ngữ có trong batch; nhân vật + cặp xưng hô được render vào prompt thay cho `Glossary` / `Tone & Pronouns`.

**Đạt được gì:** bước dịch dùng dữ liệu nhân vật có cấu trúc, kể cả video 1 batch; prompt không phình theo độ lớn KB.

## Checklist

### API
- [x] `knowledge: dict | None = None` ở `translate_segments` (`translator.py:533`), `_translate_batch` (`:407`), `build_translation_messages` (`:232`).
- [x] Truyền qua `run_translate_segments` (`nodes/translate/__init__.py:45`) và `studio_nodes.run_translate` (`services/studio_nodes.py:45`).
- [x] Có `knowledge` → không gọi `extract_global_context`, kể cả khi nhiều batch.
- [x] Không có `knowledge` → theo D2 (flow cũ, hoặc dịch không context).

### Lọc theo batch (`filter_knowledge_for_batch` trong `translation_knowledge.py`)
- [x] `fixed_terms`: chỉ mục có `source_forms` xuất hiện trong câu batch + câu trước + câu sau (như glossary hiện tại, `translator.py:247–255`).
- [x] `characters` + `address_rules`: **gửi đủ** ở task này (README, mục "Khác với spec" #4). CI11 mới lọc theo từng câu.
- [x] `address_rules`: confidence ≥ `HARD_CONFIDENCE` → ghi là bắt buộc; từ `SOFT_CONFIDENCE` tới dưới HARD → ghi là gợi ý; dưới SOFT → không gửi (§6.4).

### Prompt
- [x] Mục `[GLOBAL CONTEXT]` (`translator.py:285–288`) render từ KB: Summary, Fixed terms (`{src, target}`), Characters (tên, giới tính, vai trò), Address rules (bắt buộc / gợi ý).
- [x] Luật 5 (`:266`): fixed term đã chốt thì dùng đúng target, không tự đổi từ đồng nghĩa (§12.1); giữ ý "nhắc một phần thì dịch nghĩa thường".
- [x] Luật 6 (`:267`): cặp đã có quy tắc bắt buộc thì phải dùng đúng tự xưng / cách gọi (§12.2).
- [x] Hàm render dùng chung được cho CI07 (rút gọn câu).

### Chia batch
- [x] `_split_batches` (`:379`) tính khung prompt theo KB **đã render** (§29.3), không theo toàn bộ KB thô.

### Checkpoint
- [x] Resume giữ nguyên: KB do caller truyền vào, không lưu trong checkpoint.

## Không làm
- Không đọc/ghi DB trong translator.
- Không đổi contract `{id, text}`, validator, 3 vòng retry.

## Test
- [x] Có KB → `extract_global_context` không được gọi.
- [x] 1 batch + KB → prompt có nhân vật và cặp xưng hô (§30.8). Thay test "1 batch thì luôn không có context" (ghi tên test bị thay vào Kết quả).
- [x] Fixed term không xuất hiện trong batch → không có trong prompt.
- [x] Address rule confidence 0.9 → bắt buộc; 0.7 → gợi ý; 0.5 → vắng.
- [x] Frame token tính theo phần đã render.
- [x] Các test cũ nhóm translate vẫn pass.

## Đo
- [ ] Dịch `daitunhanxung` + project 48 với KB của CI03 (script, chưa qua Studio): chấm `grade_xung_ho.py`, so baseline.

## Nghiệm thu
- [x] pytest nhóm translate pass (trừ test được thay có chủ đích, ghi tên).
- [ ] `daitunhanxung`: số câu sai xưng hô ≤ baseline.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py tests/test_llm_2pass_translate.py tests/test_translation_address_terms.py tests/test_translation_recovery.py tests/test_translation_validator.py tests/test_translate_progress.py
```

## Kết quả
**Code + test xong 2026-10-07. Chưa đo bằng LLM thật** (user: tự test trên web, không chạy dịch hàng loạt). Chưa commit. 290 test nhóm translate + studio + migration pass.

D2 = bỏ cách cũ ngay, nên task này lớn hơn kế hoạch (bỏ luôn `extract_global_context`):
- `translator.py`: `global_context` → `knowledge` ở `build_translation_messages`, `_split_batches`, `_translate_batch`, `translate_segments`. **Xoá** `extract_global_context`, `_glossary_pairs`, tham số `on_context`, `global_context` trong checkpoint, tiến độ 10% của bước context. **Giữ** `_one_pronoun_form` (`translation_knowledge` dùng; sửa lại ghi chú của CI13 là không xoá hàm này). Luật 5 (fixed terms) và luật 6 (MANDATORY / hint) viết lại.
- `translation_knowledge.py`: thêm `render_knowledge_context(knowledge, batch_text)`. Thuật ngữ cố định lọc theo chữ gốc có trong câu + câu trước/sau (khớp theo chuỗi con, như bảng cũ); nhân vật và cách xưng hô gửi đủ; 3 mức ngưỡng: từ 0.85 bắt buộc, từ 0.60 gợi ý, dưới 0.60 bỏ. `translator` import trễ hàm này (tránh vòng import).
- `nodes/translate/__init__.py`, `services/studio_nodes.py`: `on_context` → `knowledge`.
- Test: sửa 6 file test cũ (test của hàm đã xoá bị bỏ, test dịch chuyển sang `knowledge`), thêm 14 test trong `test_translation_knowledge.py` (render, 3 mức ngưỡng, lọc thuật ngữ, prompt phân tích). Test thay có chủ đích: `test_translate_segments_skips_context_extraction_for_single_batch` → `test_translate_segments_without_knowledge_is_one_call_and_no_context` + `test_single_batch_still_uses_knowledge`.

**Hệ quả tạm thời đến khi xong CI06:** Studio dịch **không có context** (chưa ai truyền hồ sơ vào, không còn trích cũ). `studio_operations.py:1542` vẫn nhắc `on_context` nhưng kiểm theo chữ ký hàm nên tự bỏ qua; output vẫn ghi `global_context: null`.

Chưa làm (cần LLM thật): dịch `daitunhanxung` + project 48 với hồ sơ rồi chấm xưng hô.
