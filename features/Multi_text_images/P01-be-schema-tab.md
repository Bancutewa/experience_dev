# P1: Backend: tên tab mới + field style chữ

> Plan: §5.1, §5.2. Phụ thuộc: P0.

**Mục tiêu:** backend chấp nhận 2 tab mới và lưu được style chữ đầy đủ, không lặng lẽ bỏ field.

**File:** `backend/app/models/schemas.py`, test trong `backend/tests/`

## Checklist

### Tên tab
- [x] `STUDIO_TOOLS` (`schemas.py:26`): thêm `"text"`, `"image"`. **Giữ `"logo"`** (có comment) để document cũ vẫn đọc được.

### `StudioLogoRegion` (`schemas.py:533`)
Hiện có `extra: "ignore"`, nên field nào không khai báo sẽ **bị bỏ mà không báo lỗi**.
- [x] Thêm field style chữ, alias camelCase, lấy ràng buộc từ `StudioSubtitleStyle` (`schemas.py:422-443`):
  - [x] `is_bold / isBold`, `is_italic / isItalic`, `is_underline / isUnderline` (bool, mặc định False)
  - [x] `text_case / textCase`: `Literal["none","uppercase","lowercase","capitalize"]`
  - [x] `outline_color / outlineColor` (max 16), `outline_width / outlineWidth` (0–50)
  - [x] `background_color / backgroundColor` (max 16), `background_opacity / backgroundOpacity` (0–100, mặc định 0)
  - [x] `character_spacing / characterSpacing` (-20–50)
  - [x] `align`: `Literal["left","center","right"]`, mặc định `"left"`
  - [x] `preset_style / presetStyle` (max 64)
- [x] Thêm `style_version / styleVersion: int = 1` (`ge=1`). Vùng chữ mới do FE tạo mang `2`. Đây là **dấu hiệu để FE normalize đơn vị đúng 1 lần** (xem P5).
- [x] `font_size`: đổi sang `float`, nới `ge=1`, giữ `le=300`. Code render cũ vẫn `int(...)` được (`editor.py:753`).
- [x] `text`: nới `max_length` 200 → 500.
- [x] **Giữ** `stroke_color`, `stroke_width` để đọc dữ liệu cũ (có comment).
- [x] Export lại `docs/api/openapi.json` (`python -m scripts.export_openapi`). Đã **bỏ** một thay đổi mô tả không liên quan mà lệnh export kéo theo (endpoint voice sample preview, docstring sửa từ trước nhưng chưa export).

## Test (`tests/test_studio_logo.py`, thêm 7 test)
- [x] `test_subtitle_styled_text_keeps_every_field`: đủ field mới → `model_dump(by_alias=True)` giữ nguyên từng field
- [x] `test_old_text_logo_still_validates_as_style_version_1`: region cũ validate được, `styleVersion == 1`, nền tắt, `align == "left"`
- [x] `test_text_style_is_bounded_like_the_subtitle`: 8 giá trị vượt giới hạn đều bị chặn
- [x] `test_draft_accepts_the_insert_tabs_and_the_old_logo_tab[text|image|logo]`: `StudioDraftPatch` nhận cả 3
- [x] `test_draft_rejects_an_unknown_tab`: tab lạ bị chặn đúng ở `active_tool`
- [x] `test_logo_json_round_trips_the_text_style`: `save_draft` → `logo.json` → `read_logo_regions` giữ đủ field mới

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_studio_logo.py tests/test_studio_profiles_api.py
```

## Xong khi
Test trên pass. Không test nào khác so với baseline bị fail thêm.

## Kết quả (2026-09-30) ✅
- `test_studio_logo.py` + `test_studio_profiles_api.py` + `test_studio_profile_logo_assets.py` + `test_free_tier.py`: **76 passed**.
- Full suite BE: 42 failed + 35 errors (baseline 50 + 68). So với baseline có 31 mục "mới" (project_activity_clock, project_analysis, project_delete_storage, s3_media_access, …), không mục nào liên quan logo/schema. **Chạy lại riêng: 80/80 pass**, tức là nhiễu do thứ tự chạy.
- File đổi: `backend/app/models/schemas.py`, `backend/tests/test_studio_logo.py`, `docs/api/openapi.json`.
