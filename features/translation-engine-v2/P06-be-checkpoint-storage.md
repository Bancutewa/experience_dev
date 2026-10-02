# P06: Backend: bảng checkpoint + migration + update atomic

> Spec: §11.2–§11.5. Phụ thuộc: P04.

**Mục tiêu:** có chỗ lưu checkpoint trong PostgreSQL, khóa theo nội dung, ghi từng phần mà không đè dữ liệu khác.

**File:** `backend/app/models/studio.py` (hoặc model mới), `backend/migrations/versions/0003_*.py`, `backend/app/application/` (module checkpoint mới)

## Checklist

### Hỏi user trước khi làm
- [x] Lưu ở đâu? Đề xuất: **bảng mới `translation_checkpoints`**, unique theo `(project_id, source_revision_hash, target_lang, translate_style_hash)`. Phương án khác: cột JSON trên `studio_documents`. Ghi quyết định: **bảng mới** (2026-10-02). Cột JSON không khóa được theo nội dung và không ghi từng cột riêng.

### Model + migration
- [x] Cột (§11.3): `project_id` (FK, xoá theo project), `source_revision_hash`, `target_lang`, `translate_style_hash`, `global_context` (JSON), `translations` (JSON `{id: text}`), `failed_segment_ids` (JSON), `updated_at`
- [x] **Không** có `operation_id` trong khóa: mỗi lần chạy lại là operation mới
- [x] Migration `0003_translation_checkpoints.py` theo `docs/dev/setup.md`. Đã `alembic upgrade head` trên DB local (`0002 -> 0003`)
- [x] Downgrade xoá bảng (`test_alembic_migrations` downgrade về base rồi upgrade lại)

### Hash
- [x] `source_revision_hash` = hash của danh sách `(id, text)` nguồn theo thứ tự
- [x] `translate_style_hash` = hash của style hiệu lực (`effective_style`, `studio_operations.py:1733`)

### Ghi/đọc (§11.5)
- [x] `load_checkpoint(project_id, keys)` → checkpoint hoặc `None`
- [x] `save_checkpoint(...)`: upsert atomic (`INSERT ... ON CONFLICT DO UPDATE`), transaction ngắn, **không** đọc row cũ rồi lưu đè cả row. Field không truyền vào thì giữ nguyên
- [x] `delete_checkpoint(project_id, keys)`
- [x] Không giữ transaction trong lúc chờ LLM (giữ pattern BE-613: commit trước khi gọi, transaction ngắn khi ghi). Hàm save/delete tự commit. Chưa nối vào luồng dịch

## Test
- [x] Save rồi load ra đúng dữ liệu
- [x] Khác 1 trong 3 khóa (source/lang/style) → load ra `None` (§21.10)
- [x] Save 2 lần liên tiếp → lần sau ghi đè đúng, không nhân bản row
- [x] §21.11: ghi progress của operation song song với ghi checkpoint → không field nào bị reset
- [x] Xoá project → checkpoint bị xoá theo
- [x] Migration up/down chạy được trên DB test

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_checkpoint.py
./scripts/migration.sh   # upgrade trên DB local
```

## Xong khi
Test pass, migration chạy được. Chưa nối vào luồng dịch (P07 làm).

## Kết quả (2026-10-02) ✅
- pytest `test_translation_checkpoint.py` + `test_alembic_migrations.py`: **16 passed**.
- DB local đã ở revision `0003`.
- Chưa gọi từ `translate_segments` / Studio. P07 mới đọc checkpoint này.
