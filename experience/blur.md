# Kinh nghiệm: Studio Blur Layer

Ghi lại những gì đã va phải khi làm vùng mờ trên Studio: tọa độ %, dirty/debounce, preview vs FFmpeg, và crash thật trên máy.

**SoT tọa độ:** `storage/projects/{id}/studio/blur.json`  
**Không** gửi `blur_regions` trong options của operation `render` — worker tự đọc file. Gửi key đó → API 422.

---

## 1. Tọa độ là % khung hình, không phải pixel player

Player nhỏ hơn video gốc. **Không lưu px trên màn hình.** Mỗi số là tỉ lệ `0–1` của cả khung:

| Field | Nghĩa | Ví dụ `0.05 / 0.82 / 0.90 / 0.14` |
|---|---|---|
| `x` | Cách mép trái / chiều rộng | 5% từ trái |
| `y` | Cách mép trên / chiều cao | 82% từ trên |
| `width` | Phần chiều rộng | rộng 90% |
| `height` | Phần chiều cao | cao 14% |

Gốc `(0,0)` = trên-trái. `(1,1)` = dưới-phải.

### FE — `%` trên ô video đã fit

Ô overlay nằm **trong hộp video đã letterbox**, không tính viền đen.

```ts
left:   `${region.x * 100}%`
top:    `${region.y * 100}%`
width:  `${region.width * 100}%`
height: `${region.height * 100}%`
```

Trình duyệt tự nhân với kích thước hộp đang hiện (vd. cao 520px):

```
top    = 0.82 × 520 = 426px
height = 0.14 × 520 =  73px
```

### BE — cùng % nhân kích thước video gốc

FFmpeg không biết player cao bao nhiêu. Cùng 4 số, nhân `iw`/`ih` (crop) và `W`/`H` (overlay):

Video `1080×1920`:

```
x      = 0.05 × 1080 =   54px
y      = 0.82 × 1920 = 1574px
width  = 0.90 × 1080 =  972px
height = 0.14 × 1920 =  269px
```

```
crop=w=iw*0.90:h=ih*0.14:x=iw*0.05:y=ih*0.82
overlay=x=W*0.05:y=H*0.82
```

Tỉ lệ “cách mép trên” giống nhau: `426/520 = 1574/1920 = 0.82`. Player nhỏ **không** làm vùng lệch chỗ.

---

## 2. Độ mờ (`blurStrength`) — khác chuyện vị trí

Vị trí = `%`. Độ mờ = **px tham chiếu tại 1080p**, rồi scale theo chiều cao thật.

```
preview:  blurStrength × (displayHeight / 1080)     → CSS blur(Npx)
export:   blurStrength × (sourceHeight / 1080)      → gblur sigma
```

Ví dụ strength `15`, preview cao `520`, nguồn cao `1920`:

| | Công thức | Kết quả |
|---|---|---|
| Preview | `15 × 520/1080` | `~7px` trên khung nhỏ |
| Export | `15 × 1920/1080` | `sigma=27` trên file gốc |
| Xem file thu về 520px | `27 × 520/1920` | `~7` — khớp mắt |

Cả hai phía cộng lớp kính mờ **đen 25%**:
- FE: `rgba(0, 0, 0, 0.25)` trên cùng div `backdrop-filter`
- BE: `drawbox=...:color=black@0.25:t=fill` sau `gblur`

Hằng số dùng chung: `BLUR_STRENGTH_REF_HEIGHT = 1080`, `BLUR_OVERLAY_ALPHA = 0.25`  
(`frontend/.../studioBlur.ts` và `backend/app/pipeline/editor.py`).

CSS `blur()` và `gblur` **không bit-exact**. So bằng mắt.

---

## 3. Hai lớp trên player — không dùng canvas

Không crop từng frame ra canvas / rAF.

| Layer | Z | Vai trò |
|---|---|---|
| `<video>` | 0 | Nguồn |
| `div` kính mờ | 5 | `backdrop-filter` + đen 25%. Chỉ hiện khi `currentTime` trong `[start, end]` |
| Phụ đề Studio | 10 | Phụ đề mới (không phải chữ cứng nguồn) |
| `BlurOverlay` | 20 | Handle kéo/thả. Chỉ khi tab Blur **và** đang pause |

Không tái sử dụng `RoiOverlay`: ROI không có start/end, không nhiều box, không kính mờ.  
`selectedTool === 'blur'` → BlurOverlay; transcript/OCR → RoiOverlay.

Thứ tự encode giống player: **blur trước, burn ASS sau**.

---

## 4. Dirty / debounce / flush

### Dirty là gì?

- `dirty = false`: màn hình = dữ liệu đã lưu.
- `dirty = true`: user vừa sửa (kéo box, đổi strength) mà chưa ghi server.

### Vì sao bắt buộc `blurDirtyRef`?

Studio poll `getStudioDocument()` khi Whisper / TTS / Demucs chạy nền. Không có dirty:

1. User đang kéo box (chưa đủ 3s debounce).
2. Job nền xong → FE reload document.
3. Server trả `blur.json` cũ → **đè mất nét vừa kéo**.

Có dirty: `if (!blurDirtyRef.current) setBlurRegions(fileBlur)` — chặn poll khi đang sửa.

Dùng `useRef` không `useState`: gán xong là có ngay, không re-render, không stale closure trong debounce/poll.

### Vòng đời

```
[1] Load server          dirty = false
[2] Kéo / sửa            dirty = true  → khóa poll
[3] Ngừng 3s (debounce)  PATCH → blur.json
[4] 200 OK               dirty = false
```

### Flush trước export

Debounce 3s. Bấm Generate ngay sau khi kéo → worker đọc file cũ.

**Bắt buộc** `await flushBlurRegions()` trước khi tạo subtitle snapshot + start render (cùng kiểu `flushDubSegments`).

---

## 5. Persist & render path

```
BlurOverlay / panel
    → updateBlurRegions() (state + dirty)
    → debounce 3s hoặc flush
    → PATCH /api/projects/{id}/studio  { blurRegions }
    → studio/blur.json

Generate full
    → flushBlurRegions()
    → tạo ASS snapshot
    → POST render  (options = {} hoặc audio mix — KHÔNG blur_regions)

Worker
    → read_blur_regions(project.id)
    → editor.transform(..., aspect="", blur_regions=...)
```

`endTime <= 0` = suốt video (không gắn `:enable=`).  
`end > start` → `enable='between(t,start,end)'`.

---

## 6. Filter FFmpeg đúng (đừng copy bản cũ)

**Sai (đã crash trên máy thật):**

```
crop=...,boxblur=31:2
overlay=x=iw*...:y=ih*...     # overlay KHÔNG có iw/ih
```

**Đúng:**

```
[vin]split=2[v_main][v_src]
[v_src]crop=w=iw*W:h=ih*H:x=iw*X:y=ih*Y,gblur=sigma=S:steps=2,drawbox=x=0:y=0:w=iw:h=ih:color=black@0.25:t=fill[b]
[v_main][b]overlay=x=W*X:y=H*Y[:enable='between(t,s,e)'][vout]
```

- `split`: mỗi pad chỉ dùng một lần (an toàn khi ≥ 2 vùng).
- `overlay` chỉ có `W`/`H` (frame chính) và `w`/`h` (overlay). Dùng `iw` →  
  `Undefined constant ... 'iw*0.0000'`.
- `gblur`, không `boxblur`: vùng mỏng + strength lớn →  
  `Invalid chroma_param radius value 31, must be >= 0 and < 20` (chroma yuv420p bằng ½).
- `sigma = blur_sigma(strength, frame_height)`; Studio `aspect=""` nên `frame_height` = probe height nguồn (có tính rotate 90/270).

---

## 7. Crash / lệch thật đã gặp (app.db project 17)

| Log | Nguyên nhân | Sửa |
|---|---|---|
| `overlay` / `iw*0.0000` | Overlay không có `iw`/`ih` | `W`/`H` |
| `boxblur` chroma radius 31 | Vùng cao ~6–10%, radius > trần chroma | `gblur` |
| Export mờ yếu hơn preview | Sigma thô trên 1920px, preview blur trên ~640px, thiếu đen 25% | Scale `height/1080` + `drawbox` |
| Export thiếu vùng vừa kéo | Debounce 3s, không flush | `flushBlurRegions()` |

Đừng chẩn đoán nhầm: lệch “đơn vị blurStrength” **không** làm job fail. Job fail là filter graph. Lệch hình là sigma + lớp tối.

`KeyError voice_operation_id` khi render có blur, không dub: **không** phải crash đã gặp. FE gửi `{}` hoặc full mix. Worker đọc blur từ file. Vẫn nên check `options.get("voice_operation_id")` thay vì `if options:`.

---

## 8. Edge cases

- **Nhiều vùng:** nối tuần tự `[v] → split/crop/overlay → [v_blur_i]`. Layer sau đè layer trước nếu chồng nhau.
- **Ra ngoài khung:** FE `clamp01()`; schema `x+width ≤ 1.001`. `1.001` có thể làm crop ffmpeg lệch 1px / hiếm khi fail — nếu gặp, clamp `x+w ≤ 1` trước khi build filter.
- **Dọc / ngang:** `%` theo từng trục; không cần công thức riêng. Chỉ `blurStrength` mới scale theo height.
- **end < start:** Pydantic từ chối khi `endTime > 0 && endTime < startTime`.
- **CSS vs gblur:** gần 1:1, không PSNR.

---

## 9. File chính

| File | Việc |
|---|---|
| `frontend/.../BlurOverlay.tsx` | Kéo, resize, Xong/Xóa |
| `frontend/.../StudioBlurPanel.tsx` | List, strength, start/end |
| `frontend/.../studioBlur.ts` | Công thức preview = export |
| `frontend/.../StudioVideoPlayer.tsx` | Lớp kính mờ live |
| `frontend/.../StudioContext.tsx` | dirty, debounce, flush |
| `backend/.../schemas.py` | `StudioBlurRegion` |
| `backend/.../studio_document.py` | Đọc/ghi `blur.json` |
| `backend/.../studio_operations.py` | Render đọc file |
| `backend/.../editor.py` | Filter graph |

---

## 10. QA nhanh

1. Tab Blur → tạo vùng đáy mặc định → Play ẩn handle.
2. Thêm vùng 2, strength/start-end khác.
3. Kéo box rồi Export **ngay** (không đợi 3s) — file phải ra vùng mới.
4. Export không Dub (chỉ subtitle + blur) không đòi `voice_operation_id`.
5. Video 1080×1920, strength 15: so frame cùng timestamp với player.

Preview phụ đề / font custom là chuyện khác (ASS `fontsdir`, text preview luôn lấy bản dịch) — không gộp vào bug Blur.
