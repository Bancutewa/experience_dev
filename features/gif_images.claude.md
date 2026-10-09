claude --resume dd7ae788-d099-4c81-9399-48b0229b61b7
# Ảnh GIF động ở tab Chèn ảnh — Studio

Cho phép tải ảnh **GIF** lên tab **Chèn ảnh** (và lưu trong Setting Profile). Video xuất ra có GIF **chạy chuyển động** trong khoảng thời gian của vùng ảnh, không đứng hình.

Trạng thái: **plan đã chốt (2026-10-08), chưa code**. Mở rộng tính năng [Multi_text_images](Multi_text_images/README.md).
Repo `tool-reup-video`. **Không commit**: xong mỗi phase thì dừng, user đọc diff rồi tự commit.

---

## 1. Hiện trạng (đã đọc code)

GIF bị chặn ở 5 chỗ. Gỡ chặn upload thôi thì render vẫn sai (mục 2).

| # | Chỗ | Hiện trạng |
|---|---|---|
| 1 | FE `features/studio/StudioImagePanel.tsx:95`, `features/studio/mobile/MobileLogoPanel.tsx:126` | `accept="image/png,image/jpeg,image/webp"` |
| 2 | i18n `vi.json:600`, `en.json:593` (`studio.logo.uploadHint`) | "PNG, JPG, WEBP" |
| 3 | BE `api/projects_studio.py:736` `upload_studio_logo_image` | Đuôi khác `.png/.jpg/.jpeg/.webp` → 400 |
| 4 | BE `storage/asset_keys.py:158` `LOGO_ARTIFACT_NAMES` | Không có `logo.gif` → `logo_image_key` ném `ObjectKeyError` (nằm ngoài `try` của `persist_studio_logo_image`, endpoint chỉ bắt `AncillaryPersistenceError` → 500) |
| 5 | BE `storage/profile_assets.py:46-51` `_MAGIC` / `_EXTENSIONS` | Không nhận ra GIF → `copy_profile_logo_to_project` (`:207`) lỗi `KeyError`, bị nuốt, trả `None` → **vùng GIF bị bỏ im lặng** khi tạo project từ profile / chọn profile |

Không cần sửa:
- `EXTENSION_ALLOWLIST` (`asset_keys.py:124`) đã có `gif`.
- `mimetypes` ra `image/gif` cho `persist_studio_logo_image` và `_image_mime_type` (`compute_services/render/dispatch.py`).
- Worker (`compute_services/render/run.py:467`) chỉ copy bytes, không xét loại ảnh.
- `domain/brand.py:19` có `.gif` nhưng là Brand kit của pipeline cũ, Studio không dùng.

## 2. Vì sao render hiện tại làm GIF đứng hình

Với ffmpeg, mọi ảnh dán lên đều là **một lớp video chồng lên video gốc**. PNG là lớp 1 frame, GIF là lớp nhiều frame có đồng hồ riêng bắt đầu từ 0s.

`_append_logo_regions` (`pipeline/editor.py:715`) nạp ảnh bằng `-i path` thường. Khi lớp chồng hết frame, `overlay` giữ frame cuối tới hết video:
- PNG: giữ frame duy nhất suốt video → đúng ý.
- GIF: ffmpeg mặc định **bỏ qua cờ lặp** trong file, chạy 1 lần từ **giây 0 của video**, rồi giữ frame cuối.

Đã thử với video thật `1.mp4` (27.8s) + GIF 24 frame / 1.44s, vùng ảnh 2s–20s: bản theo code hiện tại ra cùng một frame ở 3s / 10s / 19.9s (GIF đã chạy xong trước khi vùng hiện ra).

## 3. Đã đo bằng ffmpeg (2026-10-08)

Video nền 5s, 3 loại GIF: lặp vô hạn (cờ NETSCAPE = 0, loại phổ biến nhất), chạy 1 lần (không có cờ), lặp 2 lần.

| GIF | `-ignore_loop 0` + `shortest=1` | `-ignore_loop 0`, không `shortest` | **`-stream_loop -1` + `shortest=1`** |
|---|---|---|---|
| Lặp vô hạn | ✅ 5s, lặp | ❌ encode **chạy mãi** (tới khi bị `-t 60` chặn) | ✅ 5s, lặp |
| Chạy 1 lần | ❌ **video bị cắt còn 1s** | ✅ 5s, đứng frame cuối | ✅ 5s, lặp |
| Lặp 2 lần | ❌ **video bị cắt còn 2s** | ✅ 5s, đứng frame cuối | ✅ 5s, lặp |

Thêm:
- `-ignore_loop 0` truyền cho file PNG → ffmpeg dừng với lỗi `Option ignore_loop not found` (exit 8).
- `-stream_loop -1` + `setpts=PTS-STARTPTS+2/TB` + `enable=between(t,2,4.5)`: GIF bắt đầu từ frame đầu lúc 2s, lặp đều (2.5 vòng trong 2.5s), video đủ 5s.
- Video thật 27.8s (720×1280) + 1 GIF: encode ~2.5s.

→ Chọn **`-stream_loop -1` + `shortest=1`**: an toàn với mọi loại GIF, không cần biết độ dài video. (Câu A mục 6.)

## 4. Thiết kế

### 4.1 Render (`pipeline/editor.py`, nhánh `logo_type == "image"` của `_append_logo_regions`)

Chỉ khi file là GIF thì thêm 3 thứ. PNG/JPG/WEBP giữ **y nguyên** filter graph hiện tại.

| Thêm | Ở đâu | Để làm gì |
|---|---|---|
| `-stream_loop -1` | tuỳ chọn input, trước `-i` | GIF lặp vô hạn |
| `setpts=PTS-STARTPTS+{start}/TB` | chain của lớp GIF, cạnh `scale` | frame đầu GIF rơi đúng `startTime` của vùng |
| `:shortest=1` | cuối `overlay=` | dừng khi video gốc hết (thiếu → encode chạy mãi) |

**Nhận GIF bằng 6 byte đầu** (`GIF87a` / `GIF89a`), không bằng đuôi: worker stage ảnh dưới tên không có đuôi (`s3_asset_12`, qua `logo_asset_name`).

Phác thảo:

```python
_GIF_MAGIC = (b"GIF87a", b"GIF89a")


def _is_gif(path: Path) -> bool:
    with path.open("rb") as fh:
        return fh.read(6) in _GIF_MAGIC

# trong nhánh image:
gif = _is_gif(image_path)
lg_input_idx = (
    add_input_fn(str(image_path), ["-stream_loop", "-1"]) if gif else add_input_fn(str(image_path))
)
scale_filter = f"scale={logo_w}:-1,"
if gif:
    scale_filter += f"setpts=PTS-STARTPTS+{start:.3f}/TB,"
# ...
overlay_f = f"overlay=x='{x_expr}':y='{y_expr}'{enable_expr}" + (":shortest=1" if gif else "")
```

- Type hint `add_input_fn: Callable[[str], int]` → `Callable[..., int]`. `add_input` của `transform` (`editor.py:1162`) đã nhận sẵn `pre`.
- Chỉ truyền `pre` khi là GIF: test cũ fake `add_input(path)` một tham số (`tests/test_studio_logo.py:499`).
- Watermark ảnh free-tier (`watermarkUrl`) là PNG → không đổi.

**Thời điểm kết thúc (`endTime`) vẫn giữ nguyên cách cũ:** GIF lặp vô hạn chỉ là lớp nguồn. Việc hiện hay ẩn do `enable='between(t,start,end)'` của overlay quyết định, y như PNG. Qua `endTime` thì GIF biến mất, lớp GIF vẫn chạy ngầm tới hết video rồi `shortest=1` dừng nó. `endTime = 0` (hiện tới hết video) thì không có `enable`, GIF lặp tới cuối. Đã đo: vùng 2s–20s trên video 27.8s → 1s và 21s không có GIF, 3s / 10s / 19.9s là 3 frame khác nhau, video đủ 27.8s.

### 4.2 Upload và lưu trữ (BE)

- `projects_studio.py:736`: thêm `.gif`; sửa câu lỗi (`:739`) và docstring (`:734`) thành "PNG, JPG, WEBP hoặc GIF".
- Giữ kiểm tra theo đuôi như hiện tại, không thêm kiểm tra nội dung: render tự nhận GIF bằng bytes, nên đổi đuôi sai cũng không làm hỏng render.
- Dung lượng: giữ `LIMIT_LOGO_BYTES` chung 10 MB (Câu D).
- `asset_keys.py:158`: thêm `"logo.gif"`, sửa comment "four names" → "five".

### 4.3 Profile (`storage/profile_assets.py`)

- `_MAGIC` thêm `(b"GIF8", "image/gif")`, `_EXTENSIONS` thêm `"image/gif": "gif"`. Sửa docstring "three formats".
- `store_profile_logos` copy bytes nguyên trạng → không đổi.

### 4.4 Frontend

- `accept` thêm `image/gif` ở 2 panel (desktop + mobile).
- i18n `studio.logo.uploadHint` vi/en thêm GIF.
- **Preview giữ `<img>`** (`LogoImage`, `StudioVideoPlayer.tsx:1629`, `LogoOverlay.tsx:306`): trình duyệt tự cho GIF chạy, không cần sửa. Giới hạn (Câu C):
  - GIF chạy theo đồng hồ của trình duyệt, không theo video: dừng video thì GIF vẫn chạy, tua video thì GIF không nhảy theo.
  - Frame GIF ở preview không khớp từng frame với video xuất ra. Vị trí, cỡ, thời gian hiện vẫn khớp.
  - GIF "chạy 1 lần" (hiếm): preview chạy 1 lần rồi đứng, video xuất ra thì lặp (Câu A).

## 5. Danh sách việc

| Việc | File | Độ khó |
|---|---|---|
| Nhận `.gif` khi upload, sửa câu lỗi | `api/projects_studio.py` | Rất nhỏ |
| `logo.gif` vào `LOGO_ARTIFACT_NAMES` | `storage/asset_keys.py` | Rất nhỏ |
| Nhận header GIF khi copy ảnh profile | `storage/profile_assets.py` | Rất nhỏ |
| Render GIF lặp: `_is_gif`, `-stream_loop -1`, `setpts`, `shortest=1` | `pipeline/editor.py` | Nhỏ |
| `accept` + i18n | `StudioImagePanel.tsx`, `mobile/MobileLogoPanel.tsx`, `i18n/locales/{vi,en}.json` | Rất nhỏ |
| Test BE + FE, render thật | xem phase | Nhỏ |

## 6. Đã chốt (user trả lời 2026-10-08)

| # | Câu hỏi | Chốt |
|---|---|---|
| A | GIF luôn lặp vô hạn, hay theo cờ lặp trong file? | **Luôn lặp vô hạn** (`-stream_loop -1`). Vẫn ẩn đúng lúc `endTime` (mục 4.1). Lý do không theo cờ: phải bỏ `shortest=1` (cắt video, mục 3) và tự tính độ dài đọc GIF cho từng vùng; chỉ khác ở GIF "chạy 1 lần", loại rất hiếm. |
| B | GIF bắt đầu từ frame đầu lúc vùng ảnh hiện ra? | **Có** (`setpts`). |
| C | Preview: chấp nhận GIF chạy theo đồng hồ trình duyệt (mục 4.4)? | **Chấp nhận.** Không làm khớp từng frame. |
| D | Dung lượng tối đa GIF? | **Giữ 10 MB chung** với ảnh (`LIMIT_LOGO_BYTES`). |

## 7. Phase

Backend trước UI. Mỗi phase xong thì dừng cho user review.

### P1: BE upload, lưu trữ, profile

✅ Xong 2026-10-08, đã commit.

- [x] `projects_studio.py:736` nhận `.gif`, câu lỗi + docstring
- [x] `asset_keys.py:158` thêm `logo.gif`
- [x] `profile_assets.py` `_MAGIC` / `_EXTENSIONS` thêm GIF

Test (viết trước, fail đúng chỗ rồi mới sửa code):
- [x] `test_studio_logo.py::test_upload_studio_logo_accepts_a_gif`: upload `.gif` → 201, asset key đuôi `/logo.gif`, mime `image/gif`, đọc lại đúng bytes; `.bmp` vẫn 400. Trước khi sửa: 400.
- [x] `test_studio_profile_logo_assets.py::test_applying_a_profile_copies_a_gif_as_a_gif`: lưu profile có vùng GIF → áp profile vào project → asset key đuôi `/logo.gif`, bytes giữ nguyên. Trước khi sửa: `KeyError: 'application/octet-stream'`, vùng GIF bị bỏ.
- [x] ~~Test riêng `logo_image_key(..., extension="gif")`~~: test upload đã kiểm key đuôi `/logo.gif` (đi qua `logo_image_key`), không viết thêm.
- [x] 20 file test đụng `asset_keys` / `profile_assets` / upload / profile: **512 passed**.

```bash
cd backend && POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q tests/test_studio_logo.py tests/test_studio_profile_logo_assets.py tests/test_s3_user_subtitle_logo.py tests/test_s3_durable_artifacts.py
```

### P2: BE render GIF lặp

✅ Xong 2026-10-08, chưa commit.

- [x] `editor.py`: `_GIF_MAGIC`, `_is_gif`, nhánh image thêm 3 thứ khi là GIF (mục 4.1)
- [x] Type hint `add_input_fn: Callable[..., int]`

Test (file mới `tests/test_editor_gif_logo.py`, viết trước, fail đúng chỗ rồi mới sửa code):
- [x] Vùng GIF `startTime=2, endTime=20` → `add_input` nhận `["-stream_loop", "-1"]`; chain có `setpts=PTS-STARTPTS+2.000/TB`; overlay có cả `enable='between(t,2.00,20.00)'` lẫn `shortest=1`
- [x] Vùng GIF `endTime=0` → overlay không có `enable`, vẫn có `shortest=1`
- [x] Nhận theo bytes, không theo tên: file `s3_asset_12` có header GIF → xử lý GIF; file `logo.gif` mà bytes PNG → xử lý như PNG
- [x] PNG: filter graph y hệt trước (so nguyên chuỗi; test cũ `test_append_logo_regions_*` pass, không sửa fake `add_input`)
- [x] Render thật: video đen 3s + GIF **chạy 1 lần**, 10 frame xám, frame n sáng ~25n, vùng từ 1s tới hết → video đủ 3s; độ sáng vùng GIF ở 0.5s ≈ 0 (chưa hiện), 1.3s ≈ 75 (frame 3), 2.8s ≈ 200 (frame 8, đã lặp). Bỏ phần sửa `editor.py` thì fail: 0.5s đã sáng 124 (GIF chạy từ giây 0).
  - Lần đầu dùng GIF từ `testsrc` 60×60: các frame gần giống nhau nên không phân biệt được chạy hay đứng → đổi sang GIF xám theo bậc.
- [x] 14 file test editor / render / logo / profile: **177 passed**.
- [x] Chạy qua `editor.transform` thật với `1.mp4` + GIF Monsters Inc (stage tên `s3_asset_99`, không đuôi), vùng 2s–20s: encode 2.9s, video đủ 27.83s, còn tiếng; 1s và 21s không có GIF, 3s / 10s / 19.9s là 3 frame khác nhau. File: `C:\project\tool-cutclip\test_gif_p2_editor.mp4`.

```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_studio_logo.py tests/test_editor_gif_logo.py tests/test_editor_text_overlay.py tests/test_free_tier.py tests/test_render_logo_asset_name.py
```

### P3: FE

P1 + P2 đã commit `84b7eba1`. P3 ✅ xong 2026-10-08, chưa commit.

- [x] `StudioImagePanel.tsx:95`, `mobile/MobileLogoPanel.tsx:126`: `accept` thêm `image/gif`
- [x] `vi.json:600`, `en.json:593`: "PNG, JPG, WEBP, GIF"
- [x] `StudioImagePanel.test.tsx` (+1, viết trước, fail đúng chỗ): input file có `accept` chứa `image/gif`; chọn file `.gif` → gọi `uploadStudioLogoImage`, thẻ nhận `imageName: 'hug.gif'`
- [x] `Studio.mobileShell.test.tsx:1027` (FE-511) ghi cứng `accept` cũ → cập nhật thêm `image/gif`
- [x] `tsc -b --noEmit` sạch; vitest `src/features/studio src/pages/Studio src/components/projects`: **868 passed** (89 file)

```bash
cd frontend && npx tsc -b --noEmit && npx vitest run src/features/studio
```

### P4: Nghiệm thu (local, Chrome + render thật)

✅ Xong 2026-10-09, project test 75 + 76 (từ `1.mp4`, 27.83s). Lưu ý local: compute worker không `--reload`, sửa `editor.py` xong phải tắt bật lại worker, không thì render vẫn chạy code cũ (GIF đứng hình).

- [x] Desktop: upload GIF ở tab Chèn ảnh → thẻ hiện `hug.gif`, preview GIF chạy (3 lần chụp ra 3 frame khác nhau)
- [x] Mobile (khung 400px): `accept` có `image/gif`, upload lưu thành `logo.gif` / `image/gif`
- [x] Vùng GIF 2s–20s: lệch so với video gốc ~2 (không có GIF) ở 1s và 1.9s, 66–148 từ 2.1s đến 19.9s, ~2 ở 20.2s và 21s; frame 3s / 10s / 19.9s khác nhau; video 27.83s, còn tiếng
- [x] GIF "chạy 1 lần" (testsrc 2s, vùng từ 5s tới hết): video **không bị cắt**; dò frame: 5.05s → frame 0, 6.35s → 13, 7.15s → 1, … 26.55s → 15, đúng `(t-5) mod 2`
- [x] 2 GIF (2–20s, 5s–hết) + 1 PNG (8–15s) + watermark → mỗi ảnh hiện đúng khoảng của nó
- [x] PNG: graph ffmpeg của PNG / watermark / chữ giống hệt code trước P2 (so `_append_logo_regions` cũ với mới). Chưa render riêng project chỉ có PNG
- [x] Profile: lưu thì GIF chép nguyên byte; project 76 tạo từ profile nhận `logo.gif` / `image/gif`, thời gian 0/0; chọn profile trong Studio project 75 → bản sao mới; render → 3 ảnh hiện suốt video, GIF chạy tới cuối, `once.gif` khớp frame từ 0s

## 8. Bẫy

1. **`shortest=1` + `-ignore_loop 0` cắt cụt video** khi GIF không lặp vô hạn (đo ở mục 3). Dùng `-stream_loop -1`.
2. **Thiếu `shortest=1`** thì lớp GIF vô hạn làm encode chạy mãi, job render treo (chú thích ở `editor.py:435` cảnh báo đúng chuyện này với ảnh mask).
3. Tuỳ chọn riêng của GIF (`-ignore_loop`) truyền cho PNG thì ffmpeg chết. `-stream_loop` thì PNG chịu được nhưng giải mã lại ảnh mỗi frame → vẫn chỉ áp cho GIF.
4. Nhận GIF bằng **bytes**: tên file stage trên worker không có đuôi.
5. `_MAGIC` của profile thiếu GIF → ảnh mất **im lặng** (lỗi bị nuốt), không có lỗi nào hiện ra.
6. Thiếu `logo.gif` trong `LOGO_ARTIFACT_NAMES` → upload trả **500**, không phải 400.

## 9. Ngoài phạm vi

- WEBP động, APNG.
- Preview khớp từng frame với video xuất ra.
- Đổi GIF sang video (mp4/webm) lúc upload.
- Giới hạn số frame / kích thước khung GIF (ngoài trần dung lượng).

## 10. Deploy

Compute worker (P2) lên **cùng lúc hoặc trước** Main + FE (P1, P3). Worker cũ không crash nhưng render GIF đứng hình như hiện nay. Đã gặp thật ở local 2026-10-09: worker chạy từ trước lúc sửa → `full_output_2.mp4` GIF chạy ~1s rồi đứng.
