# CI04: Backend: bảng `translation_knowledge_bases` + migration + load/save

> Spec: §4.5, §7.1–§7.3, §14.2, §28. Phụ thuộc: CI00. Làm song song được với CI02/CI03. Size: M.
> Mẫu: [P06 checkpoint storage](../../translation-engine-v2/P06-be-checkpoint-storage.md).

**Làm gì:** model + migration `0006` cho bảng `translation_knowledge_bases`, và module `backend/app/application/translation_knowledge.py` với `load_knowledge` / `save_knowledge` / `delete_stale_knowledge`.

**Đạt được gì:** KB lưu được trong PostgreSQL, khóa theo nội dung transcript, không mất khi dịch xong, tự xoá theo project.

## Checklist

### Model + migration
- [ ] `TranslationKnowledgeBase` trong `backend/app/models/studio.py`, cạnh `TranslationCheckpoint`:
  - `id`, `project_id` (FK `projects.id`, `ondelete="CASCADE"`)
  - `source_revision_hash`, `target_lang`, `analysis_version`, `schema_version`
  - `knowledge_json` (JSON), `created_at`, `updated_at`
- [ ] Unique `(project_id, source_revision_hash, target_lang, analysis_version)` (không có style, D1 = a).
- [ ] Migration `backend/migrations/versions/0006_translation_knowledge_bases.py`; downgrade xoá bảng.

### Đọc / ghi
- [ ] Hash dùng lại `translation_checkpoint.source_revision_hash` (`translation_checkpoint.py:21`), không viết hàm mới.
- [ ] `load_knowledge(db, project_id, *, source_revision_hash, target_lang) -> dict | None`. `analysis_version` / `schema_version` lấy từ hằng CI02; `schema_version` khác → coi như không có (§7.2).
- [ ] `save_knowledge(...)`: upsert một câu lệnh (`INSERT ... ON CONFLICT DO UPDATE`), tự commit, transaction ngắn, không đọc row rồi lưu đè.
- [ ] `delete_stale_knowledge(db, project_id, *, keep_hash, target_lang)`: xoá KB cùng project + ngôn ngữ nhưng khác hash/version (transcript đã sửa). Gọi sau khi save.
- [ ] Không lưu transcript trong KB (§28).

## Không làm
- Chưa nối vào luồng dịch (CI06).

## Test (`backend/tests/test_translation_knowledge_storage.py`)
- [ ] Save rồi load ra đúng dữ liệu.
- [ ] Khác hash / ngôn ngữ / `analysis_version` → `None`; đổi style → vẫn trả KB cũ.
- [ ] Save 2 lần cùng khóa → 1 row, dữ liệu là lần sau.
- [ ] `schema_version` cũ trong DB → load ra `None`.
- [ ] `delete_stale_knowledge` chỉ xoá row khác hash, giữ row hiện tại.
- [ ] Xoá project → KB bị xoá theo.
- [ ] Migration up/down (`test_alembic_migrations.py`).

## Nghiệm thu
- [ ] Hai file test trên pass.
- [ ] `./scripts/migration.sh` đưa DB local lên `0006`.
- [ ] Chưa có chỗ nào trong luồng dịch gọi tới module này.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge_storage.py tests/test_alembic_migrations.py
./scripts/migration.sh
```

## Kết quả
_(chưa làm)_
