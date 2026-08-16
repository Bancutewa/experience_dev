# KIẾN TRÚC TÍNH NĂNG MULTI-TEXT / MULTI-SUB (CHÈN NHIỀU TEXT / WATERMARK / PHỤ ĐỀ ĐỘC LẬP)

> **Mục đích tài liệu:** Lưu trữ toàn bộ logic, cấu trúc dữ liệu mảng, thuật toán đồng bộ tỉ lệ (Bit-Exact Scale) và công thức FFmpeg Filter Graph để tái sử dụng khi phát triển tính năng chèn nhiều khối văn bản / phụ đề tùy biến (Multi-Text Layer) trong Studio.

---

## 1. Cấu Trúc Dữ Liệu (Data Schema)

Mỗi đoạn text/logo là một đối tượng độc lập trong mảng `textRegions: Array<StudioTextRegion>`:

```typescript
export interface StudioTextRegion {
  id: string                   // Unique ID: "text_173972...", "sub_01"
  enabled: boolean             // Bật/tắt hiển thị layer này
  text: string                 // Nội dung văn bản
  
  // Tọa độ chuẩn hóa (Normalized 0.0 -> 1.0)
  x: number                    // Tọa độ X (0.0 = mép trái, 0.5 = chính giữa, 1.0 = mép phải)
  y: number                    // Tọa độ Y (0.0 = mép trên, 1.0 = mép dưới)
  opacity: number              // Độ mờ đục: 0 -> 100%

  // Typography & Styling
  fontFamily: string           // Tên font: Arial, Roboto, Montserrat, Be Vietnam Pro...
  fontSize: number             // Cỡ font cơ sở (tham chiếu chuẩn 1080p, vd: 24, 36, 48px)
  color: string                // Mã màu HEX chữ (vd: #ffffff, #facc15)
  strokeColor: string          // Mã màu HEX viền chữ (vd: #000000)
  strokeWidth: number          // Độ dày viền stroke (0 -> 10px)

  // Timing (Độc lập cho từng đoạn text)
  startTime: number            // Giây bắt đầu xuất hiện (vd: 0.0, 5.2, 12.0)
  endTime: number              // Giây kết thúc (0 = kéo dài đến hết video)

  // Hiệu ứng / Animation (Mở rộng cho MultiSub)
  animation?: 'none' | 'fade' | 'pop' | 'typewriter'
}
```

---

## 2. Logic Hiển Thị Đa Text Trên Frontend (Canvas & Player)

### 2.1. Chuẩn Hóa Tọa Độ & Scale Font (Bit-Exact Preview)
Để đảm bảo font chữ hiển thị đồng nhất trên mọi kích thước màn hình preview (từ mobile 360px đến desktop 4K) và khớp 100% với video xuất ra từ Backend:

```typescript
// Tính scaleFactor dựa trên chiều cao hiển thị của video player
const scaleFactor = displayHeight > 0 ? displayHeight / 1080 : 0.5

// Cỡ chữ và độ dày stroke trên CSS preview
const actualFontSize = Math.max(10, Math.round(region.fontSize * scaleFactor))
const actualStrokeWidth = Math.max(0, Math.round(region.strokeWidth * scaleFactor))
```

### 2.2. Passive Live Preview (Khi đang play video hoặc ở các tab khác)
Lọc các text region đang hoạt động tại thời điểm `currentTimeState`:

```tsx
{textRegions.map((region) => {
  if (!region.enabled) return null
  
  // Kiểm tra khung thời gian hiển thị
  const isActive =
    currentTimeState >= region.startTime &&
    (region.endTime <= 0 || currentTimeState <= region.endTime)
    
  if (!isActive) return null

  return (
    <div
      key={region.id}
      className="pointer-events-none absolute"
      style={{
        left: `${region.x * 100}%`,
        top: `${region.y * 100}%`,
        opacity: region.opacity / 100,
        zIndex: 15,
      }}
    >
      <span
        style={{
          fontFamily: region.fontFamily,
          fontSize: `${actualFontSize}px`,
          color: region.color,
          WebkitTextStroke: actualStrokeWidth > 0 ? `${actualStrokeWidth}px ${region.strokeColor}` : 'none',
          textShadow: '0 2px 4px rgba(0,0,0,0.5)',
        }}
      >
        {region.text}
      </span>
    </div>
  )
})}
```

### 2.3. Interactive Overlay (Kéo thả, chọn vùng, phím tắt)
- **Kéo chuột (Mouse Drag):** Tính delta di chuyển `dx = (ev.clientX - startX) / containerWidth`, gán `x = clamp01(startRegion.x + dx)`.
- **Phím mũi tên:** `ArrowLeft/Right/Up/Down` dịch 1% (`0.01`), giữ `Shift` dịch 5% (`0.05`).
- **Phím tắt:** `Delete/Backspace` xóa region đang chọn, `Escape` bỏ chọn.

---

## 3. Logic Xử Lý & Render Đa Text Trên Backend (FFmpeg & Pillow)

### 3.1. Render Text sang PNG trong suốt (Pillow)
Văn bản được render bằng Pillow lên ảnh PNG RGBA trong suốt trước khi đưa vào FFmpeg. Tỉ lệ font được nhân chuẩn theo độ cao video gốc (`frame_height / 1080`):

```python
def _render_text_to_png(
    text: str,
    font_family: str,
    font_size: int,
    color: str,
    stroke_color: str,
    stroke_width: int,
    frame_height: int,
    output_path: Path,
) -> tuple[int, int]:
    scale_factor = frame_height / 1080.0 if frame_height > 0 else 1.0
    actual_font_size = max(10, int(font_size * scale_factor))
    actual_stroke_width = max(0, int(stroke_width * scale_factor))
    
    font = _get_font(font_family, actual_font_size)
    
    # Đo kích thước text
    bbox = font.getbbox(text, stroke_width=actual_stroke_width)
    w = (bbox[2] - bbox[0]) + actual_stroke_width * 2 + 16
    h = (bbox[3] - bbox[1]) + actual_stroke_width * 2 + 16

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text(
        (8 + actual_stroke_width, 8 + actual_stroke_width),
        text,
        font=font,
        fill=color,
        stroke_width=actual_stroke_width,
        stroke_fill=stroke_color,
    )
    img.save(output_path, "PNG")
    return w, h
```

### 3.2. Chuỗi FFmpeg Filter Graph Chèn Nhiều Text Độc Lập
Mỗi text/logo được đưa vào như một input `-i text_0.png`, `-i text_1.png`... và overlay theo thứ tự chuỗi:

```python
# Cho từng text_region (index i):
# 1. Chỉnh opacity
filter_complex.append(f"[{img_in_idx}:v]format=rgba,colorchannelmixer=aa={opacity:.2f}[txt_{i}]")

# 2. Timing enable clause
enable_clause = f":enable='between(t,{r.start_time:.3f},{r.end_time:.3f})'" if r.end_time > 0 else f":enable='gte(t,{r.start_time:.3f})'"

# 3. Overlay theo tọa độ W*x, H*y
# (LƯU Ý: Dùng W và H của video chính, KHÔNG dùng iw/ih để tránh nhận nhầm kích thước ảnh text)
filter_complex.append(f"[{prev_link}][txt_{i}]overlay=x=W*{r.x:.4f}:y=H*{r.y:.4f}{enable_clause}[v_out_{i}]")
```

---

## 4. Bảng Vị Trí Presets Chuẩn (9 Cung Vị Trí)

| Mã Preset | Tên Hiển Thị | Tọa Độ X | Tọa Độ Y |
| :--- | :--- | :--- | :--- |
| `top-left` | Góc trên - Trái | `0.05` | `0.05` |
| `top-center` | Góc trên - Giữa | `0.40` | `0.05` |
| `top-right` | Góc trên - Phải | `0.75` | `0.05` |
| `middle-left` | Giữa - Trái | `0.05` | `0.45` |
| `center` | Chính giữa (Center) | `0.40` | `0.45` |
| `middle-right` | Giữa - Phải | `0.75` | `0.45` |
| `bottom-left` | Góc dưới - Trái | `0.05` | `0.85` |
| `bottom-center` | Góc dưới - Giữa | `0.40` | `0.85` |
| `bottom-right` | Góc dưới - Phải | `0.75` | `0.85` |
| `custom` | Tự chọn (Kéo trên Video) | `x` | `y` |

---

## 5. Lưu Trữ & Đồng Bộ Manifest

- **Đường dẫn file lưu trữ:** `\storage\projects\{project_id}\studio\texts.json` (hoặc `multisub.json`).
- **Cơ chế lưu trữ:** 
  - Debounce auto-save 3 giây (`useDebounce`).
  - Dirty Ref (`textDirtyRef`) bảo vệ dữ liệu đang sửa không bị Server Polling ghi đè.
  - `flushTextRegions()` thực hiện lưu ngay lập tức khi người dùng bấm nút Export / Render Video.
