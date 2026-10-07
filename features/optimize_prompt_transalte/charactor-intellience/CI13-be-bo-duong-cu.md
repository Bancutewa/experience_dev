# CI13: Backend: bỏ đường cũ `extract_global_context` / `tone_and_pronouns`

> Spec: §23, §33.12. Phụ thuộc: CI07, D2. Size: S.
> **D2 = bỏ ngay thì task này gộp vào CI05–CI07, đánh dấu ⏭ ở đây.**

**Làm gì:** bỏ `extract_global_context`, `_one_pronoun_form`, `_glossary_pairs` (nếu không còn dùng), trường `global_context` trong output dịch mới, và test của prompt extract cũ.

**Đạt được gì:** chỉ còn một nguồn context (KB); đổi prompt không phải sửa hai chỗ.

## Checklist
- [ ] Grep `extract_global_context|tone_and_pronouns|global_context|_one_pronoun_form|_glossary_pairs` trong `backend/app`: không còn chỗ dùng ngoài code đã bỏ. Hiện chỉ có `translator.py`, `studio_operations.py`, `translation_checkpoint.py`, `studio_shorten.py`, `models/studio.py`, `duration_adapter.py`.
- [ ] Caller không truyền KB (`project_orchestrator.py:388`, localization cũ) → dịch không context. Không sửa luồng localization cũ.
- [ ] Cột `translation_checkpoints.global_context`: hỏi user bỏ bằng migration `0007` hay để trống. Đề xuất: bỏ.
- [ ] Output dịch mới không còn `global_context`.
- [ ] Test: xoá / đổi test prompt extract cũ trong `test_translation_address_terms.py`, `test_llm_2pass_translate.py`, `test_translate_progress.py`, `test_translation_checkpoint.py`, `test_studio_shorten.py`.

## Không làm
- Không migrate dữ liệu output dịch cũ (memory: đừng mặc định thêm migration).

## Nghiệm thu
- [ ] Grep sạch.
- [ ] Nhóm test translate + studio pass; full suite không có fail mới.
- [ ] Bấm Dịch + rút gọn thật trên local vẫn chạy.

## Verify
```bash
cd backend && grep -rn "extract_global_context\|tone_and_pronouns" app
POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider
```

## Kết quả
_(chưa làm)_
