# Tasks: Chèn nhiều chữ & nhiều ảnh (thay tab Logo)

> Plan đầy đủ (lý do, thiết kế, bẫy): [`Multi_Texts_Images.claude.md`](Multi_Texts_Images.claude.md).
> Repo `tool-reup-video`, làm tiếp trên nhánh `feat-drag-drop-subtitles-and-rm-logo-tab` (đã có commit kéo phụ đề `2f41c4f0`).
> **Không commit**: làm xong mỗi phase thì dừng, user đọc diff rồi tự commit.
> **Backend trước UI**: P1–P4 đổi contract, xong rồi mới sang FE.
> Số dòng tham chiếu tính theo commit `2f41c4f0`.

## Tiến độ

Ký hiệu: ⬜ chưa làm · 🔄 đang làm · ✅ xong · ⏸ chờ user

| Phase | Nội dung | Phụ thuộc | Verify chính | Trạng thái |
|---|---|---|---|---|
| [P0](P00-chuan-bi.md) | Chuẩn bị: nhánh, baseline test | — | có số test fail sẵn BE/FE | ✅ |
| [P1](P01-be-schema-tab.md) | BE: tên tab mới + field style chữ | P0 | pytest schema/document | ✅ đã commit |
| [P2](P02-be-profile-nhieu-anh-copy.md) | BE: profile lưu nhiều ảnh + copy ảnh sang project (+ endpoint chọn profile trong Studio) | P1 | pytest profile/apply | ✅ đã commit |
| [P3](P03-be-migration-anh-profile.md) | ~~BE: script copy ảnh profile vào project cũ~~ | — | — | ❌ không làm (user bỏ, 2026-09-30) |
| [P4](P04-be-render-chu-ass.md) | BE: render chữ bằng file ASS riêng | P1 | pytest editor/dispatch/worker + render thật | ✅ đã commit |
| [P5](P05-fe-du-lieu-context-tab.md) | FE: dữ liệu, context, 2 tab trên thanh công cụ | P1 | tsc + vitest studio | ✅ đã commit |
| [P6](P06-fe-preview-anh.md) | FE: preview + kéo thả nhiều ảnh, hiện theo thời gian | P5 | vitest + Chrome | ✅ đã commit |
| [P7](P07-fe-preview-chu.md) | FE: preview + kéo thả nhiều chữ (style + wrap như phụ đề) | P5 | vitest + Chrome | ✅ đã commit |
| [P8](P08-fe-panel-chen-anh.md) | FE: panel Chèn ảnh (danh sách thẻ) | P6 | vitest + Chrome | ✅ đã commit |
| [P9](P09-fe-panel-chen-chu.md) | FE: panel Chèn chữ (style đầy đủ như phụ đề) | P7 | vitest + Chrome | ✅ đã commit |
| [P10](P10-fe-ass-chu-va-render.md) | FE: dựng ASS chữ, gửi kèm render, chặn ảnh thiếu file | P4, P9 | vitest + render thật | ✅ (đã render thật ở P12) |
| [P11](P11-fe-setting-profile-mobile.md) | FE: modal Setting Studio + mobile | P2, P8, P9 | vitest + Chrome | ✅ (luồng profile đã thử ở P12) |
| [P12](P12-nghiem-thu.md) | Nghiệm thu toàn bộ, dừng cho user review | P0–P11 | checklist cuối | ✅ ⏸ (3 mục ⚠️: mobile thật, watermark free, xoá profile) |

Thứ tự gợi ý: P0 → P1 → P2 → P3 → P4 → P5 → P6 → P7 → P8 → P9 → P10 → P11 → P12.

⚠️ **Deploy:** P5 tới P11 (toàn bộ FE) phải lên production **cùng một lần**. P5 đổi cỡ chữ sang đơn vị mới; preview đúng lại ở P7, video xuất ra đúng lại ở P10, và P11 mới gọi endpoint copy ảnh khi chọn profile.
P2/P3 và P4 độc lập với nhau (cùng phụ thuộc P1). P6 và P7 độc lập với nhau (cùng phụ thuộc P5).

## Quyết định đã chốt (tóm tắt, chi tiết ở plan §1 và §8)

- 2 tab trên thanh công cụ trên cùng: **Chèn chữ** (`text`) / **Chèn ảnh** (`image`), thay tab Logo.
- Nhiều vùng mỗi loại, như blur. Mỗi vùng (chữ **và** ảnh) có khoảng thời gian riêng.
- Chữ có style đầy đủ như phụ đề và xuống dòng như phụ đề (khung 90% canvas, wrap balance). Ô nội dung: Enter để lưu, Ctrl/Alt+Enter để xuống dòng (chốt 2026-09-30).
- Chữ render bằng **file ASS riêng**, không gộp vào ASS phụ đề. Ảnh giữ ffmpeg `overlay`.
- Profile lưu nhiều chữ + nhiều ảnh, mỗi ảnh một key ngẫu nhiên `studio-profiles/{pid}/logo_{token}`.
- Tạo project từ profile (hoặc chọn profile trong Studio) thì **copy** ảnh thành asset của project.
- **Không** migrate, **không** tương thích ảnh profile kiểu cũ `studio-profiles/{id}/logo` (user chốt 2026-09-30, ưu tiên code đơn giản). Profile/project cũ lỗi ảnh thì upload lại.
- FE chặn render khi có ảnh chưa có file, báo đúng "Ảnh #n".
- Dữ liệu vẫn là **một mảng `logoRegions` / `logo.json`**, lọc theo `type`.

## Baseline test (P0, 2026-09-30, commit `2f41c4f0`)

| Bộ test | Kết quả trước khi sửa |
|---|---|
| BE `python -m pytest -q -n auto` | **50 failed + 68 errors**, 4943 passed, 48 skipped (4 phút). Không có cái nào trong nhóm logo/profile. Nhiều nhất: `test_payment_settings` (20E+2F), `test_roi_preview` (16E+1F), `test_s3_media_access` (15E), `test_s3_worker_workspace` (9F), `test_asset_cache_verified` (8F), `test_demucs_worker_process` (7F). |
| FE `npx vitest run` | **2 failed** / 1672 passed: `src/lib/seoCrawlFiles.test.ts` (robots.txt, sitemap.xml; CRLF trên Windows) |
| FE `npm run build` | ✅ pass (chỉ cảnh báo chunk > 500 kB có sẵn) |

**Cách chạy BE trên máy này:**
- Postgres docker nghe ở cổng **5433**, còn URL test mặc định là 5432 (ở 5432 là một Postgres khác, sai mật khẩu). Phải đặt:
  ```bash
  POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider
  ```
- Venv trước đó thiếu `pytest-xdist` (có trong `requirements-dev.lock`). Đã cài đúng bản lock: `uv pip install --python .venv/Scripts/python.exe pytest-xdist==3.8.0 execnet==2.1.2`.
- Danh sách fail baseline: `scratchpad/be-baseline-failed.txt` (so bằng `comm` sau mỗi phase).
