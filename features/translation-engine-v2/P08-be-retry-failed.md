# P08: Backend: operation dịch lại riêng các câu failed

> Spec: §12.3, §22 Phase 3. Phụ thuộc: P04.

**Mục tiêu:** user dịch lại đúng các câu failed mà không đụng các câu đã tốt (kể cả câu user đã sửa tay).

**File:** `backend/app/application/studio_operations.py`, `backend/app/models/schemas.py`, `backend/app/application/studio_document.py`

## Checklist

### Hỏi user trước khi làm
- [ ] Cách gọi: đề xuất **mirror `target_segment_ids` của TTS** (`studio_operations.py:162`, `_normalize_target_segment_ids`), tức là tạo operation translate với `options.target_segment_ids`. Ghi quyết định: ____
- [ ] Tính phí: chỉ tính ký tự của các câu được dịch lại? (Hiện `_translate_quantity` tính toàn transcript, `studio_operations.py:200`.) Ghi quyết định: ____

### Thực hiện
- [ ] Nhận `target_segment_ids`, kiểm tra id có trong transcript hiện tại
- [ ] Chỉ dịch các id đó qua cùng `translate_segments` / recovery, context lấy từ draft hiện tại (previous kèm bản dịch đang có)
- [ ] Dùng lại `global_context` của lần dịch trước (output operation translate trước), không trích lại
- [ ] Merge kết quả vào draft `studio/translate.json`: chỉ ghi đè đúng các dòng đó, giữ nguyên dòng user đã sửa
- [ ] Câu vẫn failed → giữ trong `failed_segment_ids` mới
- [ ] Không xoá operation translate cũ theo kiểu dịch lại toàn bộ (`studio_operations.py:2096-2116`) nếu làm vậy mất dữ liệu; xác nhận khi làm

## Test
- [ ] Dịch lại 2 id → chỉ 2 dòng đổi, dòng khác giữ nguyên (kể cả dòng đã sửa tay)
- [ ] Id không tồn tại → lỗi `_invalid`
- [ ] Vẫn failed → còn trong `failed_segment_ids`
- [ ] Phí đúng theo quyết định ở trên

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/ -k "translat or studio_operation"
```

## Xong khi
Test pass, không fail thêm so với baseline.
