# P4: Backend: render chữ bằng file ASS riêng

> Plan: §4 (A2), §5.5. Phụ thuộc: P1.

**Mục tiêu:** lệnh render nhận thêm nội dung ASS của chữ chèn. Worker burn nó **sau phụ đề, trước ảnh**. Chữ của user không còn vẽ bằng Pillow (tránh burn 2 lần). Watermark chữ free-tier giữ nguyên.

**File:**
- `backend/app/models/schemas.py` (validator options)
- `backend/app/application/studio_operations.py`
- `backend/app/compute_services/render/run.py`
- `backend/app/nodes/render/__init__.py`
- `backend/app/pipeline/editor.py`

## Checklist

### Options của lệnh render (`schemas.py`)
- [ ] Thêm `"text_overlay_ass"` vào tập key cho phép của `"render"` (`schemas.py:132-140`)
- [ ] ⚠️ Sửa điều kiện `set(self.options) - {"canvas"}` (`schemas.py:~206`) thành `- {"canvas", "text_overlay_ass"}`
  - Hiện tại có **bất kỳ** key nào khác `canvas` là bị bắt kèm đủ bộ audio mix. Không sửa thì render không lồng tiếng + có chữ sẽ bị 422.
- [ ] Validate `text_overlay_ass`: là `str`, có `[Script Info]` và `Dialogue:`, dài ≤ 256 KB. Chuỗi rỗng coi như không gửi.

### Dispatch (`_create_render_job`, `studio_operations.py:1356`)
- [ ] Có `text_overlay_ass` trong options → `render_config["text_overlay_ass"] = …`
- [ ] Bỏ vùng `type == "text"` **của user** khỏi `logo_regions` trước khi gán vào `render_config`. Làm **trước** `free_tier.add_watermark`, để watermark chữ free-tier vẫn được thêm và vẽ bằng Pillow.
- [ ] Đường render chạy trực tiếp trên Main (`run_operation`, nhánh `operation.node == "render"`, `studio_operations.py:1906`): lọc chữ giống vậy và truyền `text_overlay_ass` xuống `render_kwargs`

### Worker (`compute_services/render/run.py:198`)
- [ ] Đọc `text_overlay_ass` từ config → ghi `text_overlay.ass` (UTF-8) vào thư mục làm việc của job → truyền đường dẫn xuống node render
- [ ] Không có key → không tạo file, không truyền gì

### Node + editor
- [ ] `nodes/render/__init__.py:133`: thêm tham số `text_overlay_path: Optional[str] = None`, truyền xuống editor
- [ ] `pipeline/editor.py`, ngay sau khối phụ đề (`:1243-1250`), trước `_append_logo_regions` (`:1251`):
  - có `text_overlay_path` → `_ensure_fontconfig()`, thêm `ass='…':fontsdir='…'` (y như phụ đề) → nhãn `[vtext]`
- [ ] Không có `text_overlay_path` → filter graph **y hệt** như trước

### Ghi chú deploy
- [ ] Ghi vào plan: deploy **compute worker cùng lúc hoặc trước Main**. Worker cũ bỏ qua `text_overlay_ass`, nên video xuất ra sẽ thiếu chữ.

## Test
- [ ] `tests/test_options.py` (hoặc test schema tương ứng):
  - [ ] render chỉ có `canvas` + `text_overlay_ass` → hợp lệ
  - [ ] render có audio mix + `text_overlay_ass` → hợp lệ
  - [ ] `text_overlay_ass` sai kiểu hoặc quá 256 KB → 422
- [ ] `tests/test_studio_render_compute_dispatch.py`:
  - [ ] `render_config` có `text_overlay_ass`
  - [ ] vùng chữ user bị bỏ, vùng ảnh giữ
  - [ ] tài khoản free vẫn có watermark (chữ hoặc ảnh)
- [ ] `tests/test_render_worker_process.py`: worker ghi file `.ass` và truyền đường dẫn
- [ ] Test editor (file mới `tests/test_editor_text_overlay.py`, theo mẫu `test_editor_hflip.py`):
  - [ ] graph có 2 filter `ass=` theo thứ tự phụ đề → chữ → overlay ảnh
  - [ ] không có overlay → graph giống hệt trước

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_options.py tests/test_studio_render_compute_dispatch.py tests/test_render_worker_process.py tests/test_editor_text_overlay.py tests/test_editor_hflip.py tests/test_editor_canvas.py tests/test_free_tier.py
```

## Xong khi
Test pass. Render tay trên local với một file ASS chữ viết tay: chữ nằm trên phụ đề, dưới ảnh.
