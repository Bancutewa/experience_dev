# P06: Backend: bảng checkpoint + migration + update atomic

> Spec: §11.2–§11.5. Phụ thuộc: P04.

**Mục tiêu:** có chỗ lưu checkpoint trong PostgreSQL, khóa theo nội dung, ghi từng phần mà không đè dữ liệu khác.

**File:** `backend/app/models/studio.py` (hoặc model mới), `backend/migrations/versions/0003_*.py`, `backend/app/application/` (module checkpoint mới)

## Checklist

### Hỏi user trước khi làm
- [ ] Lưu ở đâu? Đề xuất: **bảng mới `translation_checkpoints`**, unique theo `(project_id, source_revision_hash, target_lang, translate_style_hash)`. Phương án khác: cột JSON trên `studio_documents`. Ghi quyết định: ____

### Model + migration
- [ ] Cột (§11.3): `project_id` (FK, xoá theo project), `source_revision_hash`, `target_lang`, `translate_style_hash`, `global_context` (JSON), `translations` (JSON `{id: text}`), `failed_segment_ids` (JSON), `updated_at`
- [ ] **Không** có `operation_id` trong khóa: mỗi lần chạy lại là operation mới
- [ ] Migration `0003_...` theo `docs/dev/setup.md`, chạy bằng `./scripts/migration.sh`
- [ ] Downgrade xoá bảng

### Hash
- [ ] `source_revision_hash` = hash của danh sách `(id, text)` nguồn theo thứ tự
- [ ] `translate_style_hash` = hash của style hiệu lực (`effective_style`, `studio_operations.py:1733`)

### Ghi/đọc (§11.5)
- [ ] `load_checkpoint(project_id, keys)` → checkpoint hoặc `None`
- [ ] `save_checkpoint(...)`: upsert atomic (`INSERT ... ON CONFLICT DO UPDATE`), transaction ngắn, **không** đọc row cũ rồi lưu đè cả row
- [ ] `delete_checkpoint(project_id, keys)`
- [ ] Không giữ transaction trong lúc chờ LLM (giữ pattern BE-613: commit trước khi gọi, transaction ngắn khi ghi)

## Test
- [ ] Save rồi load ra đúng dữ liệu
- [ ] Khác 1 trong 3 khóa (source/lang/style) → load ra `None` (§21.10)
- [ ] Save 2 lần liên tiếp → lần sau ghi đè đúng, không nhân bản row
- [ ] §21.11: ghi progress của operation song song với ghi checkpoint → không field nào bị reset
- [ ] Xoá project → checkpoint bị xoá theo
- [ ] Migration up/down chạy được trên DB test

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_checkpoint.py
./scripts/migration.sh   # upgrade trên DB local
```

## Xong khi
Test pass, migration chạy được. Chưa nối vào luồng dịch (P07 làm).
