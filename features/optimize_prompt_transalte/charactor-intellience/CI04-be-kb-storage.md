# CI04: Backend: bảng `translation_knowledge_bases` + migration + load/save

> Spec: §4.5, §7.1–§7.3, §14.2, §28. Phụ thuộc: CI00. Làm song song được với CI02/CI03. Size: M.
> Mẫu: [P06 checkpoint storage](../../translation-engine-v2/P06-be-checkpoint-storage.md).

**Làm gì:** model + migration `0006` cho bảng `translation_knowledge_bases`, và module `backend/app/application/translation_knowledge.py` với `load_knowledge` / `save_knowledge` / `delete_stale_knowledge`.

**Đạt được gì:** KB lưu được trong PostgreSQL, khóa theo nội dung transcript, không mất khi dịch xong, tự xoá theo project.

## Checklist

### Model + migration
- [x] `TranslationKnowledgeBase` trong `backend/app/models/studio.py`, cạnh `TranslationCheckpoint`:
  - `id`, `project_id` (FK `projects.id`, `ondelete="CASCADE"`)
  - `source_revision_hash`, `target_lang`, `analysis_version`, `schema_version`
  - `knowledge_json` (JSON), `created_at`, `updated_at`
- [x] Unique `(project_id, source_revision_hash, target_lang, analysis_version)` (không có style, D1 = a).
- [x] Migration `backend/migrations/versions/0006_translation_knowledge_bases.py`; downgrade xoá bảng.

### Đọc / ghi
- [x] Hash dùng lại `translation_checkpoint.source_revision_hash` (`translation_checkpoint.py:21`), không viết hàm mới.
- [x] `load_knowledge(db, project_id, *, source_revision_hash, target_lang) -> dict | None`. `analysis_version` / `schema_version` lấy từ hằng CI02; `schema_version` khác → coi như không có (§7.2).
- [x] `save_knowledge(...)`: upsert một câu lệnh (`INSERT ... ON CONFLICT DO UPDATE`), tự commit, transaction ngắn, không đọc row rồi lưu đè.
- [x] `delete_stale_knowledge(db, project_id, *, keep_hash, target_lang)`: xoá KB cùng project + ngôn ngữ nhưng khác hash/version (transcript đã sửa). Gọi sau khi save.
- [x] Không lưu transcript trong KB (§28).

## Không làm
- Chưa nối vào luồng dịch (CI06).

## Test (`backend/tests/test_translation_knowledge_storage.py`)
- [x] Save rồi load ra đúng dữ liệu.
- [x] Khác hash / ngôn ngữ / `analysis_version` → `None`; đổi style → vẫn trả KB cũ.
- [x] Save 2 lần cùng khóa → 1 row, dữ liệu là lần sau.
- [x] `schema_version` cũ trong DB → load ra `None`.
- [x] `delete_stale_knowledge` chỉ xoá row khác hash, giữ row hiện tại.
- [x] Xoá project → KB bị xoá theo.
- [x] Migration up/down (`test_alembic_migrations.py`).

## Nghiệm thu
- [x] Hai file test trên pass.
- [x] `./scripts/migration.sh` đưa DB local lên `0006`.
- [x] Chưa có chỗ nào trong luồng dịch gọi tới module này.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge_storage.py tests/test_alembic_migrations.py
./scripts/migration.sh
```

## Kết quả
**Xong 2026-10-07.** 9 test mới pass; cùng `test_translation_checkpoint.py`, `test_translation_knowledge.py`, `test_alembic_migrations.py`: 49 pass. DB local đã ở revision `0006`. Chưa commit.

- Sửa: `backend/app/models/studio.py` (thêm `TranslationKnowledgeBase`). Mới: `backend/migrations/versions/0006_translation_knowledge_bases.py`, `backend/app/application/translation_knowledge.py`, `backend/tests/test_translation_knowledge_storage.py`.
- Khóa duy nhất `(project_id, source_revision_hash, target_lang, analysis_version)`, **không có style** (D1 = a). `schema_version` không nằm trong khóa: row cũ schema khác thì `load` trả `None`, `save` ghi đè lại lên đúng row đó.
- `load_knowledge` dùng `populate_existing()`: test bắt được lỗi `save` (SQL upsert) rồi `load` cùng session trả bản cũ đang giữ trong bộ nhớ.
- `delete_stale_knowledge` xoá row cùng project + ngôn ngữ mà khác hash hoặc khác `analysis_version`; không đụng project khác hay ngôn ngữ khác.
- Chưa có chỗ nào trong luồng dịch gọi module này (grep sạch). CI06 mới nối.
