# Watermark trên preview Studio cho user free (canvas)

User free quay màn hình preview Studio là lấy được video lồng tiếng mà không cần render (bản render có logo 4kstudio). Để chặn, preview của user free vẽ video lên một `<canvas>` có logo nằm chung lớp pixel. Thẻ `<video>` không gắn vào trang, nên xoá canvas bằng F12 là mất luôn video.

## Chốt

- **"User free"** dùng đúng định nghĩa của render: `free_tier.is_free_user`, nghĩa là chưa từng có giao dịch `topup`.
- **Backend trả cờ ở `/me`:** `is_free: bool`. Hiện chưa có API nào trả cờ này.
- **Logo:** copy `backend/app/static/brand/4kstudio-free-watermark.png` vào `frontend/src/assets/`, import thẳng. Không gọi API, không đọc `FREE_WATERMARK_URL`.
- **Vị trí logo giống render** (`FREE_LOGO_REGION`): chính giữa, rộng 35% bề ngang khung, opacity 70%, không lật theo video.
- **Chỉ đổi player khi `is_free`.** User trả phí giữ nguyên thẻ `<video>` như hiện tại.
- **Không làm:** chèn tag vào audio, chặn `export-zip`/`preview-mix`, giới hạn đăng ký theo IP. Đó là các bước khác, làm sau.

## Đo hiệu năng (06/10/2026)

Edge, Intel UHD 730, video 720×1280 30fps, khung 360px và 540px:
- Canvas tốn thêm khoảng 2% CPU tab và 1–2% CPU process GPU so với thẻ video thường.
- Vẽ mỗi frame mất 0,2–0,3ms trung bình, lâu nhất 1,4ms.
- 30fps ở cả hai cách, không rớt frame nào.

## Task

| ID | Việc | Phụ thuộc | Size |
|---|---|---|---|
| BE-1 | `/me` trả thêm `is_free` | — | S |
| FE-1 | Player vẽ video + logo lên canvas khi `is_free` | BE-1 | M |

### BE-1 — `/me` trả `is_free`

**Code**
- `backend/app/api/auth.py` → hàm `me()`: thêm `data["is_free"] = free_tier.is_free_user(db, user.id)`.
- Không đụng `user_public`, vì nó còn dùng cho response login.

**Nghiệm thu**
- [ ] User chưa top-up: `GET /api/auth/me` trả `is_free: true`.
- [ ] User đã có giao dịch `topup`: trả `is_free: false`.
- [x] Có test cho cả hai trường hợp: `tests/test_free_tier.py` (`test_me_reports_a_free_user`, `test_me_reports_a_paid_user`).

### FE-1 — Preview canvas có watermark

**Code**
- `frontend/src/assets/4kstudio-free-watermark.png`: file copy từ backend.
- `api/types.ts` → `UserDto`: thêm `is_free?: boolean`.
- `auth/AuthContext.tsx`: thêm hook `useAuthUser()`, trả user hoặc `null` mà không ném lỗi. Các test Studio render trang mà không bọc `AuthProvider`, nên `useAuth()` sẽ làm vỡ cả 13 file test.
- `pages/Studio.tsx`: `useAuthUser()?.is_free`, truyền prop `freeWatermark` vào hai chỗ dùng `<StudioVideoPlayer>` (mobile và desktop).
- `features/studio/StudioVideoPlayer.tsx`, khi `freeWatermark` bật:
  - Giữ nguyên JSX `<video>` cùng toàn bộ event, nhưng render nó qua `createPortal` vào một `<div>` tạo bằng `document.createElement` và không gắn vào trang. Nhờ vậy ref, play/pause, tua và đồng bộ audio không phải sửa gì.
  - Thêm `<canvas>` vào đúng chỗ của `<video>` trong `studio-preview-video-box`. `onClick` của canvas gọi `togglePlayPause`.
- File mới `features/studio/StudioWatermarkCanvas.tsx`: copy vòng vẽ của `StudioCanvasBackground` (`requestVideoFrameCallback`, có fallback `requestAnimationFrame`, vẽ lại khi `seeked` và `loadeddata`). Mỗi lần vẽ:
  1. vẽ video, lật bằng `ctx.scale(-1, 1)` nếu `flipHorizontal`;
  2. vẽ logo ở chính giữa, rộng `0.35 × chiều rộng khung`, `globalAlpha = 0.7`.

  Kích thước canvas bằng kích thước hiển thị × `devicePixelRatio`.
- `StudioCanvasBackground` (nền blur theo Ratio) vẫn nhận `internalVideoRef`. Thẻ video không gắn vào trang vẫn vẽ được nên không cần sửa.

**Nghiệm thu**
- [ ] User free mở Studio: preview có logo ở giữa. Trong F12 → Elements, khung preview không có thẻ `<video>`. Xoá `<canvas>` thì mất hình.
- [ ] Play/pause, tua, timeline, lồng tiếng và nhạc nền vẫn khớp như trước.
- [ ] Lật ngang: video lật, logo đọc xuôi.
- [ ] Ratio khác video (nền blur), vùng blur, phụ đề, logo của user, fullscreen đều hiển thị như cũ.
- [ ] User trả phí: DOM vẫn có thẻ `<video>`, không có canvas watermark.
- [x] Test trong `StudioVideoPlayer.canvas.test.tsx`:
  - có canvas, trong trang không có `video`, ref vẫn trỏ tới thẻ video không gắn vào trang;
  - event `play` từ thẻ video đó vẫn tới được player;
  - bấm canvas thì video play;
  - user trả phí vẫn giữ thẻ `<video>`.

## Kiểm tra

```bash
# backend (cần POSTGRES_TEST_URL cổng 5433)
cd backend && pytest tests/test_free_tier.py tests/test_auth.py -q
# frontend
cd frontend && npx vitest run src/features/studio && npm run build
```

Kiểm tra tay: chạy local, đăng nhập user chưa top-up, mở Studio một project đã lồng tiếng, làm lần lượt theo các mục nghiệm thu FE-1. Sau đó top-up cho user đó, reload trang, preview phải quay về thẻ `<video>`.

## Rủi ro

- **Safari/iPhone** có thể không vẽ ra hình từ thẻ video không gắn vào trang. Phải test thật. Nếu lỗi thì với Safari, cho portal vào một div 1px nằm ngoài màn hình, vẫn gắn vào trang.
- **Video dọc trong khung 16:9:** logo rộng 35% khung lại rộng hơn phần video, nên hai mép logo bị cắt một chút. Render vẫn vẽ logo đè lên nền blur nên không bị cắt. Chấp nhận lệch nhỏ này.
- **Logo của user** nằm trên canvas trong preview, nên về lý thuyết có thể che watermark. Render thì vẽ watermark sau cùng nên không bị che.
- **`is_free` lấy từ `/me` lúc mở app.** User vừa top-up phải reload mới mất watermark trên preview. Bản render không bị ảnh hưởng vì backend tự kiểm tra lại.
- **Người biết sửa JS vẫn gỡ được logo.** Chặn thật sự phải là bước chèn tag vào audio ở backend, làm sau.

## Render dùng ảnh có sẵn, bỏ `FREE_WATERMARK_URL` (06/10/2026)

Render từng ra logo chữ vì `FREE_WATERMARK_URL` không được đặt. Đã bỏ hẳn cơ chế URL. Render giờ luôn dùng ảnh `backend/app/static/brand/4kstudio-free-watermark.png`, giống ảnh preview đang dùng.

- **`free_tier.add_watermark`:**
  - copy ảnh vào `storage/brand/` nếu chưa có (`dispatch_render` chỉ upload được file nằm trong `storage_dir`);
  - thêm region ảnh vào cuối danh sách;
  - đưa đường dẫn file vào `logo_paths`. Main upload nó lên S3 như một logo thường.
- **Đã bỏ:**
  - `FREE_WATERMARK_URL` trong `config.py` và `.env.example`;
  - `FREE_TEXT_REGION`;
  - phần tải ảnh, logo chữ dự phòng và `_has_watermark_url_region` trong worker `render/run.py`;
  - đoạn lọc `watermarkUrl` trong `studio_operations._create_render_job`.
- **Lưu ý:**
  - Thay file PNG trong repo thì phải xoá `storage/brand/4kstudio-free-watermark.png`, vì bản cũ chỉ được copy khi chưa tồn tại.
  - Deploy Main và worker cùng lúc. Worker cũ vẫn chạy được với region ảnh, nhưng Main cũ gửi `watermarkUrl` thì worker mới không tải nữa.
