# P08: Backend: operation dịch lại riêng các câu failed

> Spec: §12.3, §22 Phase 3. Phụ thuộc: P04.

**Mục tiêu:** user dịch lại đúng các câu failed mà không đụng các câu đã tốt (kể cả câu user đã sửa tay).

**File:** `backend/app/application/studio_operations.py`, `backend/app/models/schemas.py`, `backend/app/application/studio_document.py`

## Checklist

### Quyết định (user chốt 2026-10-02)

**Luồng:** thông báo "N câu chưa dịch được" (P05/P09) có nút **[Dịch lại N câu]**:

```
FE bấm [Dịch lại N câu]
  → gọi API báo giá như dịch bình thường, truyền thêm mảng id N câu lỗi
  → báo giá tự tính theo số ký tự nguồn của đúng N câu đó
  → tạo operation translate cho N câu → trừ đúng số tiền đó
```

- [x] Cách gọi: dùng đúng luồng báo giá + tạo operation translate hiện có, chỉ thêm `target_segment_ids` (mirror `target_segment_ids` của TTS, `_normalize_target_segment_ids`).
- [x] **Tính phí:**
  - **Lần dịch đầu vẫn trừ đủ** theo toàn transcript, kể cả câu failed. Billing của lần đầu không đổi, đúng spec §17.
  - **Dịch lại** tính phí riêng theo ký tự nguồn của các câu được dịch lại, qua báo giá bình thường.
  - Hệ quả user chấp nhận: các câu failed bị tính 2 lần (lần đầu + lần dịch lại). Đổi lại đơn giản, và câu failed hiếm (project 30: 0/279).
- [x] **Không** làm partial settle (trừ một phần) cho lần dịch đầu.

### Thực hiện
- [ ] `resolve_studio_billing` (node `translate`): có `target_segment_ids` thì quantity = tổng ký tự nguồn của đúng các câu đó (hiện `_translate_quantity` tính cả transcript); snapshot id vào metadata quote như TTS
- [ ] `create_operation` nhận `target_segment_ids` cho translate (hiện chỉ đọc cho tts)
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
- [ ] Báo giá dịch lại 2 câu = đúng ký tự nguồn của 2 câu đó, không phải cả transcript
- [ ] Lần dịch đầu có câu failed vẫn settle đủ (không đổi)

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/ -k "translat or studio_operation"
```

## Xong khi
Test pass, không fail thêm so với baseline.
