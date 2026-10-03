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
- [x] `schemas.py`: node translate nhận option `target_segment_ids`
- [x] Báo giá (`resolve_studio_billing` → `_translate_quantity`): có `target_segment_ids` thì quantity = ký tự nguồn của đúng các câu đó; id không có trong transcript → lỗi 400. Ghi id vào metadata quote như TTS, nên billing từ chối operation có id khác quote (`quote_input_mismatch`)
- [x] `create_operation` đọc `target_segment_ids` cho cả translate (trước chỉ tts)
- [x] `_run_node`: có `target_segment_ids` thì `_translate_retry_seed` tạo `checkpoint` gồm **mọi dòng không được chọn** với chữ đang có trong draft (kể cả dòng sửa tay, dòng trống khác) + `global_context` của lần dịch trước. Translator (cơ chế P07) bỏ qua các dòng đó và chỉ gửi đúng câu được chọn, vẫn có 5 câu trước / 3 câu sau làm ngữ cảnh. Không sửa translator
- [x] Output vẫn đủ danh sách → draft được ghi lại như cũ, chỉ các dòng được chọn đổi. Operation dịch cũ bị xoá như mọi lần dịch thành công (không mất dữ liệu vì output đầy đủ)
- [x] Câu vẫn lỗi → nằm trong `failed_segment_ids` mới
- [x] Lần dịch lại không dùng checkpoint resume của P07 (khoá của cả transcript)
- [x] Dịch cả video (không truyền id) không đổi gì

## Test
- [x] pytest: dịch lại câu #2 → báo giá đúng 2 ký tự, LLM chỉ nhận câu "2", không trích lại context, draft `["Xin chào", "Cảm ơn", "Tạm biệt (sửa tay)"]`
- [x] pytest: id không tồn tại → `AppError`
- [x] Lần dịch đầu có câu failed vẫn settle đủ (code billing của lần đầu không đổi)
- [x] Nhóm studio + automation + translate + billing (9 file): **271 passed**

### Thử thật (2026-10-02, project 30, Gemini, gọi API thật của server từ Chrome bằng phiên Admin)
Chuẩn bị: draft xoá trắng #5, #100 (giả câu lỗi), sửa tay #6 = "SỬA TAY - TEST P08".

| Ca | Kết quả |
|---|---|
| Báo giá id `999` | ✅ 400 `target_segment_ids không tồn tại trong transcript hiện tại.` |
| Báo giá `["5","100"]` | ✅ quantity **8** (5 + 3 ký tự nguồn); dịch cả video = 1676 |
| Quote 2 câu → tạo operation 1 câu | ✅ 400 `quote_input_mismatch` |
| Quote 2 câu → tạo operation cả video | ✅ 400 `quote_input_mismatch` |
| Quote 2 câu → tạo operation đúng 2 câu | ✅ `done` sau **1,75 giây** (dịch cả video ~30 giây) |

Sau khi chạy:
- Chỉ dòng **#5, #100** thay đổi: `正宗老广位 → "chuẩn vị Quảng Xưa"`, `好香哦 → "thơm quá đi"`. 277 dòng còn lại y nguyên, **#6 vẫn "SỬA TAY - TEST P08"**.
- `global_context` của operation mới **giống hệt** lần dịch trước (dùng lại, không trích). `failed_segment_ids = []`.
- Charge `settled` (giá translate local đang 0 credit).
- Sau test: đã trả chữ mọi dòng về như trước test (giữ phần đầu file trỏ tới operation mới).

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/ -k "translat or studio_operation"
```

## Xong khi
Test pass, không fail thêm so với baseline.
