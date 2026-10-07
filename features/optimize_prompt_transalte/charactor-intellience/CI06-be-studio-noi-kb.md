# CI06: Backend: Studio load / phân tích / lưu KB và truyền vào dịch

> Spec: §8.1, §14.2, §16, §21, §22, §26, §27, §30.2, §30.7. Phụ thuộc: CI03, CI04, CI05. Size: L.

**Làm gì:** trong operation dịch của Studio: tính hash → load KB → chưa có thì phân tích (ngoài DB transaction) rồi lưu → truyền `knowledge` vào dịch → output ghi tham chiếu KB. Retry P08 và resume checkpoint dùng lại KB.

**Đạt được gì:**
- dịch lại, retry, resume không phân tích lại;
- sửa transcript thì phân tích lại;
- video 1 batch cũng có dữ liệu nhân vật;
- analyzer lỗi thì vẫn dịch xong.

## Checklist

### Luồng (block translate, `studio_operations.py:1494–1626`)
- [ ] Dùng chung hash đã tính cho checkpoint (`:1565`).
- [ ] Load KB qua short session (`_bound_session_factory`, như checkpoint `:1563`).
- [ ] Không có KB và số câu không rỗng ≥ `MIN_KB_SEGMENTS`:
  - `db.commit()` trước (giữ BE-613, `:1587–1592`);
  - gọi `analyze_transcript` (LLM ngoài transaction);
  - hợp lệ → `save_knowledge` + `delete_stale_knowledge` (short session); `None` → không lưu gì.
- [ ] Truyền `knowledge=` vào `studio_nodes.run_translate`.
- [ ] Ít hơn `MIN_KB_SEGMENTS` câu → dịch không KB (§16).
- [ ] Analyzer lỗi → dịch tiếp theo D2, log warning (§27.1). Không lưu KB rỗng.

### Retry P08 và resume
- [ ] `_translate_retry_seed` (`:229`): KB load theo hash như trên, thôi lấy `global_context` từ output cũ (theo D2).
- [ ] Resume checkpoint: KB lấy từ DB, analyzer không chạy lại (§30.7).
- [ ] Dịch xong: xoá checkpoint, **giữ KB** (§14.2).

### Output và tiến độ
- [ ] Output thêm `"knowledge_base": {"source_revision_hash", "analysis_version"}` (§22), không chép cả KB.
- [ ] Bước phân tích chiếm một phần thanh tiến độ, như extract hiện chiếm 10% (`translator.py:615`).

### Log (§26)
- [ ] `translation.knowledge.cache_hit` / `cache_miss` / `analysis_started` / `analysis_completed` / `analysis_failed`.
- [ ] Không log transcript hay cả KB.

## Không làm
- Không sửa automation runner: dùng chung operation dịch, chỉ chạy lại test để chắc.
- Không đổi billing.

## Test (`tests/test_studio_operations.py` hoặc file mới `tests/test_studio_translate_knowledge.py`)
- [ ] §30.2: cùng transcript → lần 2 không gọi analyzer; sửa chữ → gọi lại; đổi thứ tự câu → gọi lại; đổi ngôn ngữ → gọi lại; đổi style → **vẫn hit** (D1 = a).
- [ ] §30.7: dừng sau batch 2 → chạy lại dùng checkpoint + KB, analyzer không gọi.
- [ ] Retry P08 → analyzer không gọi, KB được truyền vào.
- [ ] Analyzer lỗi → dịch vẫn xong, không có row KB.
- [ ] Transcript 3 câu → analyzer không gọi.
- [ ] Không DB session nào mở trong lúc gọi analyzer (giống test BE-613 hiện có).
- [ ] Output có `knowledge_base`.

## Nghiệm thu
- [ ] Bấm Dịch thật trên local 2 lần cùng project: lần 1 log `cache_miss` + `analysis_completed`; lần 2 `cache_hit`; bảng có đúng 1 row.
- [ ] Sửa 1 câu transcript rồi dịch → `cache_miss`, row cũ bị xoá.
- [ ] Nhóm test translate + studio_operations + automation pass, full suite không có fail mới so `be-baseline-failed.txt`.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_studio_operations.py tests/test_studio_automation.py tests/test_translation_checkpoint.py
```

## Kết quả
_(chưa làm)_
