# P4: Backend: render chữ bằng file ASS riêng

> Plan: §4 (A2), §5.5. Phụ thuộc: P1.

**Mục tiêu:** lệnh render nhận thêm nội dung ASS của chữ chèn. Worker burn nó **sau phụ đề, trước ảnh**. Chữ của user không còn vẽ bằng Pillow khi đã có ASS (tránh burn 2 lần). Watermark chữ free-tier giữ nguyên.

**File:**
- `backend/app/models/schemas.py` (validator options)
- `backend/app/application/studio_operations.py`
- `backend/app/compute_services/render/run.py`
- `backend/app/nodes/render/__init__.py`
- `backend/app/pipeline/editor.py`

## Checklist

### Options của lệnh render (`schemas.py`)
- [x] Thêm `"text_overlay_ass"` vào tập key cho phép của `"render"`
- [x] ⚠️ Sửa điều kiện audio mix `set(self.options) - {"canvas"}` thành `- {"canvas", "text_overlay_ass"}`. Trước đây có bất kỳ key nào khác `canvas` là bị bắt kèm đủ bộ audio mix.
- [x] Validate `text_overlay_ass`: là `str`, có `[Script Info]` và `Dialogue:`. **Không có trần riêng** (user chốt 2026-09-30 bỏ trần 256 KB): kích thước dùng chung trần 2 MB của toàn bộ `options` (`validate_studio_operation_json`, `STUDIO_ASSET_IMPORT_MAX_BYTES`), cùng mức với file ASS phụ đề gốc khi import. **Khác plan:** chuỗi rỗng bị từ chối (422) chứ không bỏ qua; FE không có chữ thì không gửi key.

### Dispatch (`_create_render_job`)
- [x] Có `text_overlay_ass` → `render_config["text_overlay_ass"] = …`
- [x] Bỏ vùng `type == "text"` của user khỏi `logo_regions`, **chỉ khi có `text_overlay_ass`**, và làm trước `free_tier.add_watermark` nên watermark chữ vẫn vẽ bằng Pillow.
  - **Khác plan (có chủ đích):** request không có ASS (FE cũ) thì chữ vẫn đi Pillow như trước. Theo quy tắc "Backend trước UI", backend deploy trước FE; bỏ chữ vô điều kiện thì video xuất ra sẽ mất chữ cho tới khi FE mới lên.
- [x] ~~Đường render chạy trực tiếp trên Main (`run_operation`, nhánh `render`)~~: **không sửa**. Đây là code chết từ #183 "studio dispatch only": `run_operation` chỉ được gọi từ `_run_background`, mà `create_operation` dispatch render sang worker rồi return trước khi tới đó. Nhánh này cũng chưa từng truyền `hflip`/`canvas`. Có thể xoá trong một PR dọn dẹp riêng.

### Worker (`compute_services/render/run.py`)
- [x] Có `text_overlay_ass` trong config → ghi `text_overlay.ass` (UTF-8) vào work dir của job → `kwargs["text_overlay_path"]`
- [x] Không có key → không tạo file, không truyền gì

### Node + editor
- [x] `nodes/render/__init__.py` `render_transform`: tham số `text_overlay_path`, truyền xuống `transform`
- [x] `pipeline/editor.py` `transform(text_overlay_path=None)`: khối burn phụ đề thành vòng lặp `(subtitle_path, "[vsub]"), (text_overlay_path, "[vtext]")`. Hai lớp dùng chung cách dựng `ass='…':fontsdir='…'` và `_ensure_fontconfig()`. Burn trước `_append_logo_regions`.
- [x] Không có `text_overlay_path` → filter graph **y hệt** trước

### Ghi chú deploy
- [x] Deploy **compute worker cùng lúc hoặc trước Main**: worker cũ bỏ qua `text_overlay_ass`, mà Main thì đã bỏ vùng chữ khỏi `logo_regions`, nên video sẽ thiếu chữ. Đã ghi ở plan §7 bẫy 16; P12 nhắc lại.

## Test
- [x] `tests/test_studio_operation_schemas.py`:
  - [x] nhận `text_overlay_ass` một mình, kèm `canvas`, kèm audio mix
  - [x] từ chối: rỗng, thiếu `[Script Info]`, thiếu `Dialogue:`, số, null
  - [x] ASS vượt 2 MB bị chặn bởi trần chung của `options` ("options must not exceed")
- [x] `tests/test_studio_render_compute_dispatch.py`:
  - [x] có script → `config.text_overlay_ass`, vùng chữ user bị bỏ, vùng ảnh giữ (role `logo`)
  - [x] không có script → vùng chữ vẫn trong `logo_regions`
  - [x] tài khoản free + script → vẫn có watermark chữ
- [x] `tests/test_render_worker_process.py`: worker ghi `text_overlay.ass` đúng nội dung; không có key thì không truyền
- [x] mới `tests/test_editor_text_overlay.py`:
  - [x] 2 filter `ass=` theo thứ tự phụ đề `[vsub]` → chữ `[vtext]` → overlay ảnh
  - [x] chỉ có chữ, không có phụ đề → map `[vtext]`
  - [x] không có chữ → graph như cũ

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_editor_text_overlay.py tests/test_studio_operation_schemas.py tests/test_render_worker_process.py tests/test_studio_render_compute_dispatch.py tests/test_editor_hflip.py tests/test_editor_canvas.py tests/test_free_tier.py tests/test_studio_logo.py
```
→ **163 passed** (sau khi bỏ trần 256 KB: nhóm schema/dispatch/worker/editor **96 passed**).

**Render thật** (ffmpeg local, video xám 360×640, ASS viết tay, logo xanh đè lên):
- giây 0.5: phụ đề + logo, **chưa có** chữ chèn (chữ hiện từ giây 1 tới 3) → khoảng thời gian đúng
- giây 2: chữ chèn đỏ nằm **trên** hộp phụ đề, logo xanh nằm **trên** chữ chèn → thứ tự lớp phụ đề → chữ → ảnh đúng

**Full suite BE** (chạy một mình): 43 failed + 107 errors. Cụm ERROR lớn (project_*, s3_*) có cùng một nguyên nhân: `connection to 127.0.0.1:5433 failed: Address already in use (10048)`, tức Windows hết cổng TCP tạm do chạy test liên tục trong ngày, không liên quan code. **108 mục "mới" so với baseline, chạy riêng: 112/112 pass.**

## Xong khi ✅ (2026-09-30)
Test pass. Render tay trên local với một file ASS chữ viết tay: chữ nằm trên phụ đề, dưới ảnh.
