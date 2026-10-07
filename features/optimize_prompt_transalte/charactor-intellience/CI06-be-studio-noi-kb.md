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
- [x] Dùng chung hash đã tính cho checkpoint (`:1565`).
- [x] Load KB qua short session (`_bound_session_factory`, như checkpoint `:1563`).
- [x] Không có KB và số câu không rỗng ≥ `MIN_KB_SEGMENTS`:
  - `db.commit()` trước (giữ BE-613, `:1587–1592`);
  - gọi `analyze_transcript` (LLM ngoài transaction);
  - hợp lệ → `save_knowledge` + `delete_stale_knowledge` (short session); `None` → không lưu gì.
- [x] Truyền `knowledge=` vào `studio_nodes.run_translate`.
- [x] Ít hơn `MIN_KB_SEGMENTS` câu → dịch không KB (§16).
- [x] Analyzer lỗi → dịch tiếp theo D2, log warning (§27.1). Không lưu KB rỗng.

### Retry P08 và resume
- [x] `_translate_retry_seed` (`:229`): KB load theo hash như trên, thôi lấy `global_context` từ output cũ (theo D2).
- [x] Resume checkpoint: KB lấy từ DB, analyzer không chạy lại (§30.7).
- [x] Dịch xong: xoá checkpoint, **giữ KB** (§14.2).

### Output và tiến độ
- [x] Output thêm `"knowledge_base": {"source_revision_hash", "analysis_version"}` (§22), không chép cả KB.
- [x] Bước phân tích chiếm một phần thanh tiến độ, như extract hiện chiếm 10% (`translator.py:615`).

### Log (§26)
- [x] `translation.knowledge.cache_hit` / `cache_miss` / `analysis_started` / `analysis_completed` / `analysis_failed`.
- [x] Không log transcript hay cả KB.

## Không làm
- Không sửa automation runner: dùng chung operation dịch, chỉ chạy lại test để chắc.
- Không đổi billing.

## Test (`tests/test_studio_operations.py` hoặc file mới `tests/test_studio_translate_knowledge.py`)
- [x] §30.2: cùng transcript → lần 2 không gọi analyzer; sửa chữ → gọi lại; đổi thứ tự câu → gọi lại; đổi ngôn ngữ → gọi lại; đổi style → **vẫn hit** (D1 = a).
- [x] §30.7: dừng sau batch 2 → chạy lại dùng checkpoint + KB, analyzer không gọi.
- [x] Retry P08 → analyzer không gọi, KB được truyền vào.
- [x] Analyzer lỗi → dịch vẫn xong, không có row KB.
- [x] Transcript 3 câu → analyzer không gọi.
- [x] Không DB session nào mở trong lúc gọi analyzer (giống test BE-613 hiện có).
- [x] Output có `knowledge_base`.

## Nghiệm thu
- [ ] Bấm Dịch thật trên local 2 lần cùng project: lần 1 log `cache_miss` + `analysis_completed`; lần 2 `cache_hit`; bảng có đúng 1 row.
- [ ] Sửa 1 câu transcript rồi dịch → `cache_miss`, row cũ bị xoá.
- [x] Nhóm test translate + studio_operations + automation pass, full suite không có fail mới so `be-baseline-failed.txt`.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_studio_operations.py tests/test_studio_automation.py tests/test_translation_checkpoint.py
```

## Kết quả
**Code + test xong 2026-10-07. ⏸ Chờ user bấm Dịch thật trên web** (user tự test, không chạy dịch hàng loạt). Chưa commit. 306 test nhóm translate + studio + migration pass.

- Sửa `backend/app/application/studio_operations.py`: thêm `_translation_knowledge()` (load → chưa có thì phân tích 1 lần → lưu + xoá hồ sơ cũ), gọi sau `db.commit()` và truyền `knowledge=` vào `run_translate`. Output ghi `knowledge_base: {source_revision_hash, analysis_version}` (hoặc `null`), **bỏ `global_context`**. Retry P08 (`_translate_retry_seed`) và checkpoint không còn mang `global_context`.
- Tiến độ: phân tích xong thì đẩy thanh lên 10%.
- Test: xoá `test_translate_keeps_the_global_context_it_derived`; sửa test resume và `_retry_setup`; thêm 8 test mới trong `tests/test_studio_operations.py`: phân tích 1 lần rồi dùng lại; sửa chữ / đổi thứ tự → phân tích lại và chỉ còn 1 row; đổi ngôn ngữ → 2 row; đổi style → vẫn dùng lại; analyzer lỗi → vẫn dịch xong, không lưu row, `knowledge_base` null; transcript 4 câu → không phân tích; resume không phân tích lại; seed retry chỉ có `translations`. Analyzer chạy khi session của operation không còn transaction (đã kiểm trong test).
- Không file test mới (đưa vào `test_studio_operations.py` cho dùng chung helper).

**Tác động còn lại:** rút gọn câu lồng tiếng (`studio_shorten.load_shorten_context`) đọc `global_context` từ output dịch, giờ luôn rỗng → rút gọn tạm không có tên/xưng hô cho đến CI07. Cột `translation_checkpoints.global_context` còn trong DB (luôn `{}`), xử lý ở CI13/CI14.

**Việc cho user test trên web:** (1) Dịch project ≥ 5 câu 2 lần: log lần 1 có `cache_miss` + `analysis_completed`, lần 2 có `cache_hit`; bảng `translation_knowledge_bases` đúng 1 row. (2) Sửa 1 câu transcript rồi dịch: `cache_miss`, row cũ bị xoá. (3) Xem xưng hô trong bản dịch.
