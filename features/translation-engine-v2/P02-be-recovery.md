# P02: Backend: recovery có giới hạn + adaptive split, bỏ fallback cũ

> Spec: §8, §9, §20, §8.3 Case C. Phụ thuộc: P01.

**Mục tiêu:** một hàm `translate_batch_with_recovery(items)` là đường dịch duy nhất, luôn dừng, chỉ retry đúng câu lỗi. Bỏ hẳn luồng "retry cả batch × 3 → `translate_one()` toàn batch".

**File:** `backend/app/pipeline/translator.py`, test mới `backend/tests/test_translation_recovery.py`

## Checklist

### Hàm recovery (§20)
- [ ] `translate_batch_with_recovery(items)` → `(valid: {id: text}, failed: [id])`, đúng pseudo ở §20
- [ ] `attempt(items)`: 1 lần gọi LLM qua prompt P01 + validator P01; malformed → `valid = {}`, `bad = items`
- [ ] Size 1, hoặc không item nào hợp lệ → thử lại cùng size **đúng 1 lần**
- [ ] Lỗi ≤ `SMALL_RETRY_THRESHOLD` (5) và nhỏ hơn request → retry đúng nhóm lỗi
- [ ] Còn lại → `split(bad)` theo ladder
- [ ] Size 1 vẫn lỗi → trả về trong `failed`
- [ ] Lần retry gửi kèm lý do lỗi lần trước (thay `last_error_msg` hiện có, `translator.py:223`)

### Split ladder (§9.2)
- [ ] `next_smaller_batch_size(size)`: 40 → 20 → 10 → 5 → 1 (pseudo §9.2)
- [ ] `split(items)` cắt thành các khúc dài `next_smaller_batch_size(len(items))`

### Lỗi provider (§8.3 Case C)
- [ ] **Không** bắt `LLMError` trong recovery: để nó bay lên, operation fail như hiện tại (`studio_operations.py:2309`). Không split, không retry thêm (SDK đã tự retry 2 lần).

### Bỏ code cũ (§8.4)
- [ ] Bỏ vòng `attempts = 3` + fallback `[translate_one(t) ...]` trong `_translate_batch()` (`translator.py:195-235`)
- [ ] Bỏ `_repair_unspeakable()` (`translator.py:238-257`): unspeakable giờ là lỗi của validator, retry qua recovery
- [ ] Bỏ `_extract_json_array()` (`translator.py:33`) nếu không còn chỗ dùng
- [ ] **Giữ** `translate_one()`: `translation_review.py:43` đang dùng
- [ ] **Giữ** `is_speakable()`: `studio_shorten.py:162` đang dùng
- [ ] Grep xác nhận batch path không còn gọi `translate_one`

## Test (`tests/test_translation_recovery.py`, mock `get_localization_backend().chat`)
- [ ] §21.2 missing: A B C D → nhận A C D → chỉ B được gửi lại, A/C/D không bị gọi lại
- [ ] §21.6 adaptive split: size ≥ 20 trả malformed, size ≤ 10 trả đúng → chuỗi call 40, 40, 20, 20, 20, 20, 10×4 (tổng 10), đủ 40 ID
- [ ] §21.7 partial invalid: 38 valid + 1 rỗng + 1 copy-through → retry đúng 2, 38 giữ nguyên
- [ ] Luôn malformed → dừng, toàn bộ vào `failed`, số call ≤ 110 cho batch 40
- [ ] Size 1 lỗi 2 lần → vào `failed`
- [ ] `LLMError` ở lần gọi đầu → raise ra ngoài, không gọi thêm
- [ ] Unspeakable 1 item → retry item đó, `translate_one` không được gọi (§21.14)

### Test cũ cần sửa theo contract mới
- [ ] `tests/test_llm_2pass_translate.py` (`_translate_batch` mock trả array, dòng 171-187)
- [ ] `tests/test_translate_latency_diagnostics.py`
- [ ] `tests/test_translate_progress.py` (patch `_translate_batch`)

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_recovery.py tests/test_translation_validator.py tests/test_llm_2pass_translate.py tests/test_translate_progress.py tests/test_translate_latency_diagnostics.py tests/test_localization_service.py
```

## Xong khi
Test trên pass. Theo dõi copy-through: nếu tên riêng/số hay bị tính failed sai thì ghi lại và báo user (việc để mở trong README).
