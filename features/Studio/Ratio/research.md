claude --resume 82830bfd-1619-4568-8492-6fb5a165d02d
# Ratio / Canvas cho Studio — tổng hợp nghiên cứu

> **Ngày:** 2026-09-28
> **Trạng thái:** Nghiên cứu xong, đã chốt các quyết định chính. **Chưa code** — bước tiếp theo là viết kế hoạch chi tiết.
> **Tham chiếu:** CapCut desktop → thanh player → nút **Ratio**
> **Code app:** `tool-reup-video/frontend` + `tool-reup-video/backend`

---

## 1. Mục tiêu

Biến video ngang thành video dọc 9:16:

- **Canvas** = khung sẽ được render. Video chỉ là một lớp đặt giữa canvas.
- Phần canvas không có video được lấp bằng **nền đen** hoặc **nền blur**.
- Sub, logo, text đặt được **ở bất kỳ đâu trên canvas**, kể cả trên dải nền.

---

## 2. CapCut làm thế nào

Menu Ratio: `Original`, `Custom`, 16:9, 4:3, 2.35:1, 2:1, 1.85:1, 9:16, 3:4, 5.8-inch, 1:1.

CapCut có **2 lớp riêng**:

| Lớp | Render ra không? |
|---|---|
| **Vùng xám** quanh khung (viewport) | Không, chỉ là chỗ để xem |
| **Khung canvas** theo ratio đã chọn | Có, render hết, kể cả phần nền đen bên trong |

Đổi ratio là đổi canvas, video giữ nguyên. Video thu vừa khung, đặt giữa, phần trống lấp bằng nền (màu hoặc blur).

---

## 3. Hiện trạng Studio (vì sao phần đen chỉ có tác dụng ở preview)

| Chỗ | Hiện tại |
|---|---|
| Preview | `studio-video-surface` tô `bg-black` (`StudioVideoPlayer.tsx:1177-1178`). Hộp video bên trong theo đúng tỉ lệ nguồn (`:1193`). → Phần đen là **viewport**, không phải canvas. |
| Render Studio | `studio_nodes.py:705` truyền `aspect=""` → giữ nguyên khung nguồn. |
| `editor.py` | `ASPECT_DIMS` chỉ có 9:16 / 16:9 / 1:1. `_build_video_filter` làm kiểu **phóng to + cắt mất 2 bên** (cover crop), không phải kiểu thu vào + lấp nền. |
| Luồng localization | `localization_render.py:343` hardcode `aspect="9:16"` (cover crop). |
| Export modal | `StudioExportModal.tsx:382` ghi chú: contract render chưa có `aspect_ratio`. |

Viewport đang dùng màu đen, trùng với màu "nền đen thật" → người dùng không phân biệt được. Khi làm: **viewport phải là màu trung tính (xám)**, canvas vẽ rõ bên trong.

---

## 4. Quyết định đã chốt

| # | Nội dung | Chốt |
|---|---|---|
| 1 | Danh sách ratio | **Original + 9:16**. Code phải dễ mở rộng thêm (1:1, 16:9…) sau này. |
| 2 | Lưu ở đâu | **Theo từng project** (giống flip), không vào Studio profile. |
| 3 | Độ mờ nền blur | **Có thanh kéo**. |
| 4 | Độ phân giải canvas 9:16 | **1080×1920** cố định. |
| 5 | Kiểu nền | 2 kiểu: **đen** / **blur**. |
| 6 | Sub, logo, text | Đặt được trên **toàn bộ canvas**, với cả 2 kiểu nền. |

---

## 5. Hai kiểu nền

### 5.1. Nền đen

Một lớp đen 9:16 bên dưới, video thu vừa khung rồi đặt giữa.

```
scale=1080:1920:force_original_aspect_ratio=decrease,setsar=1,
pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black
```

### 5.2. Nền blur

**Nhìn:** chính video đó phóng to phủ kín khung rồi làm mờ, video gốc đặt giữa ở trên. Đây đúng là thứ CapCut "Canvas blur" và Facebook đang làm (nền chuyển động theo video).

**Làm:** **không** phóng to lên full-res rồi mới blur. Làm theo thứ tự **cắt vùng 9:16 trên nguồn → thu rất nhỏ → blur nhẹ → kéo lên 1080×1920**. Blur mạnh thì chi tiết mất hết, nên tính ở kích thước nhỏ cho ra kết quả giống hệt (SSIM 0.995) mà nhẹ hơn nhiều.

- **Tái dùng `level_blur_filter`** (`editor.py:249`), là mẹo code đã dùng cho blur vùng.
- Không cần mask, viền mềm hay nhiều mức như blur vùng: chỉ blur nguyên khung một lần.
- Thanh kéo dùng chung quy ước với `blur_sigma` (`editor.py:158`): độ mạnh là px tại 1080p.

Filter đã chạy trong benchmark (sigma 40):

```
[v]split[cb][cf];
[cb]crop='min(iw,ih*1080/1920)':'min(ih,iw*1920/1080)',
    scale=40:72:flags=area,gblur=sigma=1.500:steps=1,scale=1080:1920:flags=bilinear,setsar=1[cbg];
[cf]scale=1080:1920:force_original_aspect_ratio=decrease,setsar=1[cfg];
[cbg][cfg]overlay=(W-w)/2:(H-h)/2[vcanvas]
```

**Phương án dự phòng** (chỉ dùng khi sau này render thực sự chậm): nền là ảnh tĩnh 1 frame đã blur, hoặc nền chỉ cập nhật 6 lần/giây. Cả hai rẻ hơn nhưng xấu hơn (xem §8.1).

---

## 6. Toạ độ và thứ tự render

```
video → flip → blur vùng (che sub gốc) → đặt vào canvas + nền đen/blur → burn sub ASS → logo/text → encode
        └──────── toạ độ theo VIDEO ────────┘                            └─── toạ độ theo CANVAS ───┘
```

| Theo **video** | Theo **canvas** |
|---|---|
| flip, blur vùng, ROI OCR, lane sub gốc tự phát hiện | sub, logo, text |

**Dữ liệu hiện tại đã sẵn:** sub/logo/text đều lưu vị trí theo % khung, cỡ chữ theo chiều cao khung. Chỉ cần đổi "khung" từ video sang canvas, công thức giữ nguyên:

- **Sub:** `studioAssBuilder.ts:204-207` đang tính `PlayResX = 1920 × tỉ lệ video` → đổi sang tỉ lệ canvas. Cỡ chữ theo chiều cao khung, xuống dòng ở 90% bề rộng khung. 4 quy tắc khớp libass/CSS không đổi (chúng là về font, không phải về khung).
- **Logo/text:** `x`/`y` 0..1 theo khung, logo ảnh rộng = `scale ×` bề rộng khung, chữ scale theo `displayHeight/1080` (`LogoOverlay.tsx:207`). Backend: `frame_dims()` phải trả kích thước canvas, overlay logo chạy sau bước canvas.
- **Preview:** hiện mọi overlay nằm chung trong hộp video (`StudioVideoPlayer.tsx:1193`). Phải tách thành **hộp canvas chứa hộp video**: sub/logo ở hộp canvas, blur vùng ở hộp video. Kéo thả logo giới hạn theo canvas.
- **Project cũ:** Original ⇒ canvas trùng video ⇒ không đổi gì.
- **Nguồn đã đúng tỉ lệ canvas** (vd video dọc vào 9:16): bỏ qua hẳn bước canvas, không tốn thêm gì.

**Chỗ bắt buộc quy đổi:** tự đặt sub đè lên lane sub gốc (`subtitle_region_apply.py:154`) lấy `positionY` = giữa lane, tính theo **video**. Với canvas 9:16:

```
y_canvas = (mép trên của video + y_video × chiều cao video) / chiều cao canvas
```

---

## 7. Preview nền blur

- **Không** dùng thẻ `<video>` thứ hai: phải decode 2 lần, dễ lệch sync.
- Dùng một **`<canvas>` nhỏ**, vẽ lại từ chính thẻ `<video>` mỗi frame (`requestVideoFrameCallback`), CSS kéo giãn và thêm `filter: blur()`. Cùng nguyên lý với ffmpeg nên preview dễ khớp render.
- **Flip:** render lật video trước khi tách lớp nền → canvas nền ở preview cũng phải lật theo.
- **Lệch đã biết:** blur vùng ở preview là lớp CSS `backdropFilter` phủ lên (`StudioVideoPlayer.tsx:1316`), không nằm trong pixel video. Canvas vẽ lại từ `<video>` sẽ không có nó → nền blur ở preview còn **vệt sub gốc mờ**, còn render thì không (vì blur vùng áp trước khi tách lớp nền).

---

## 8. Benchmark

### 8.1. Vòng 1 — so sánh các cách làm nền

`test3.mp4` 1280×720, 30s → 1080×1920. x264 veryfast crf 23, không audio, không blur vùng, 12 luồng.

| Cách làm nền | Thời gian | File | Nhận xét |
|---|---|---|---|
| Không canvas (như hiện tại) | 2.2s | 8.4 MB | khung 720p nhỏ hơn |
| Nền đen | 3.3s | 6.6 MB | |
| Blur kiểu "phóng to rồi blur" (`gblur` 40) | 6.7s | 10.3 MB | |
| Blur bằng `boxblur` (công thức hay gặp trên mạng) | 10.9s | 10.2 MB | chậm nhất |
| Blur ở kích thước nhỏ (135×240) | 5.3s | 10.6 MB | SSIM 0.9955 so với blur thật |
| **Tái dùng `level_blur_filter` (40×72)** | **5.0s** | 11.0 MB | SSIM 0.9949 |
| Không blur: thu còn 18×32 rồi kéo lên | 5.0s | 12.2 MB | vỡ khối, file to hơn |
| Màu trung bình mỗi frame | 4.2s | 7.0 MB | nền xám phẳng, xấu |
| Ảnh tĩnh 1 frame đã blur | 4.4s | 6.6 MB | nền đứng im, lệch cảnh |
| Blur nhỏ, nền cập nhật 6 lần/giây | 4.1s | 8.7 MB | nền giật nhẹ |

Chỉ đo phần filter (không encode, 1 luồng filter): decode 1.31s · nền đen 1.32s · **blur nhỏ 1.55s** · blur phóng to 4.06s · boxblur 9.45s.

**Kết luận vòng 1:** blur làm ở kích thước nhỏ gần như không tốn gì. Chi phí thêm so với nền đen chủ yếu là do **x264 phải encode một nền đang chuyển động**. Các mẹo "không blur thật" không tiết kiệm được gì. Chỉ rẻ hơn được khi cho nền đứng im hoặc ít chuyển động, mà như vậy thì xấu hơn.

### 8.2. Vòng 2 — pipeline render thật + blur vùng

- Chạy đúng lệnh ffmpeg do `editor.transform` sinh ra (qua hook `ffmpeg_fn`), gồm **mask blur vùng thật**: 2 vùng chạy suốt video (dải sub `y=0.80 h=0.12` + watermark góc trên), độ mạnh 15.
- Bước canvas chèn ngay sau blur vùng, đúng vị trí khi làm thật.
- Nguồn: `4.mp4` là video dọc 720×1280 → cắt dải 16:9 ở giữa, phóng lên 1280×720. Dài 23.2s, 696 frame, có audio.
- Mỗi trường hợp chạy 3 lần, lấy trung vị. Chưa có burn sub, lồng tiếng, logo.

| Trường hợp | Máy mạnh (12 luồng) | CPU yếu (x264 2 luồng, filter 1 luồng) |
|---|---|---|
| Video dọc gốc, không blur vùng | 2.05s | 3.85s |
| Video dọc gốc + blur vùng | 4.07s | 7.71s |
| Ngang, hiện tại, không blur vùng | 2.12s | 4.19s |
| **Ngang, hiện tại + blur vùng** | **4.60s** | **8.78s** |
| Canvas nền đen | 3.92s | 5.74s |
| Canvas nền blur | 4.92s | 9.24s |
| Blur vùng + canvas nền đen | 5.63s | 9.61s |
| **Blur vùng + canvas nền blur** | **6.96s** | **10.59s** |
| Blur vùng + nền blur kiểu phóng to rồi blur | 9.27s | 15.05s |

**Đọc bảng:**

1. **Blur vùng hiện tại đúng là nặng:** +2.5s / +4.6s, gấp đôi thời gian render.
2. **Nền blur chỉ thêm +1.3s / +1.0s so với nền đen** (khi đã có blur vùng), bằng khoảng ¼–½ chi phí của blur vùng.
3. **Phần lớn chi phí của canvas không phải do blur:** chỉ riêng nền đen đã +1.8s, vì khung 1080×1920 có số pixel gấp 2.25 lần 1280×720. Đây là cái giá của việc xuất 1080×1920.
4. **Làm kiểu phóng to rồi blur là nặng thật:** +3.6s / +5.4s so với nền đen, gấp 3–5 lần cách thu nhỏ.

**Tổng:** so với render hiện tại có blur vùng, thời gian tăng **+51%** trên máy mạnh (4.60s → 6.96s) và **+21%** trên CPU yếu (8.78s → 10.59s). CPU yếu tăng ít hơn vì ffmpeg chạy filter và encode song song: blur vùng làm filter thành chỗ nghẽn, phần encode thêm cho nền được chạy lấp vào thời gian chờ. Render thật có thêm sub/lồng tiếng/logo nên % tăng thực tế còn thấp hơn.

### 8.3. Chạy lại benchmark

Script: `bench_real.py` (cùng thư mục). Đường dẫn video trong script đang hardcode, sửa lại nếu đổi máy.

```bash
# 1. Tạo clip ngang từ 4.mp4 vào thư mục BENCH
ffmpeg -i "C:/Users/trann_578w/Videos/4.mp4" \
  -vf "crop=720:405:0:(ih-oh)/2,scale=1280:720:flags=lanczos,setsar=1" \
  -c:v libx264 -preset medium -crf 16 -c:a copy "$BENCH/L_4_landscape.mp4"
mkdir -p "$BENCH/tmp"

# 2. Chạy từ tool-reup-video/backend (mode: full | low)
PYTHONPATH=. .venv/Scripts/python.exe <đường dẫn>/bench_real.py "$BENCH" full 3
```

---

## 9. Câu hỏi còn mở (kèm đề xuất mặc định)

| # | Câu hỏi | Đề xuất |
|---|---|---|
| 1 | Đổi Original → 9:16 thì sub/logo đang có sẽ ra sao? | **Giữ nguyên % nhưng tính theo canvas**: sub ở 90% tự rơi xuống dải dưới, logo góc trên lên dải trên. Phương án khác: quy đổi để giữ nguyên chỗ trên video. | -> phần này làm đơn giản nhất có thể, không cần tính toán nhiều
| 2 | Tự đặt sub khi canvas là 9:16 | Đè lên lane sub gốc (quy đổi toạ độ như §6) hay đặt thẳng xuống dải dưới? | tương tự làm đơn giản, cứ đặt thẳng xuống dải dưới
| 3 | Vệt sub gốc lộ mờ trên nền blur ở preview (render không có) | Chấp nhận lệch nhẹ hay xử lý? | chấp nhận lệch nhẹ, không cần xử lý, chỉ hiện ở preview, render không có

Hệ quả của đề xuất #1: cỡ chữ tính theo chiều cao canvas, nên trên canvas 1920 sub trông to hơn so với phần video, nhưng giữ đúng tỉ lệ so với màn hình điện thoại. Bề rộng xuống dòng 90% canvas nên hẹp hơn, nhiều dòng hơn.

---

## 10. Bẫy khi code

- **`overlay` lấy fps theo input đầu tiên.** Lúc benchmark, nền `fps=6` đặt làm input đầu → output tụt còn 6fps (182 frame thay vì 900) mà ffmpeg không báo lỗi gì. Nếu làm nền ít cập nhật thì phải `fps=30` lại trước overlay.
- **`boxblur` chậm hơn `gblur` khoảng 2.3 lần.** Đừng chép công thức `boxblur` trên mạng.
- **Đừng phóng to nền lên full-res trước khi blur.** Cắt vùng 9:16 trên nguồn trước, rồi mới thu nhỏ.
- **Flip và blur vùng phải chạy trước bước canvas**, sub và logo chạy sau.

---

## 11. File liên quan

| File | Vai trò |
|---|---|
| `frontend/src/features/studio/StudioVideoPlayer.tsx` | Surface preview (`:1177-1178`), hộp video (`:1193`), blur vùng CSS (`:1316`) |
| `frontend/src/features/studio/studioAssBuilder.ts` | `PlayResX/Y`, vị trí và cỡ chữ sub (`:204-220`) |
| `frontend/src/features/studio/LogoOverlay.tsx` | Scale logo/text theo chiều cao khung (`:207`) |
| `frontend/src/features/studio/StudioExportModal.tsx` | Ghi chú contract render chưa có aspect (`:382`) |
| `backend/app/pipeline/editor.py` | `ASPECT_DIMS` (`:38`), `blur_sigma` (`:158`), `level_blur_filter` (`:249`), `_build_video_filter` (`:1045`), `transform` (`:1068`) |
| `backend/app/services/studio_nodes.py` | Render Studio truyền `aspect=""` (`:705`) |
| `backend/app/application/subtitle_region_apply.py` | Tự đặt `positionY` theo lane sub gốc (`:154`) |
| `backend/app/pipeline/localization_render.py` | Hardcode `aspect="9:16"` (`:343`) |
