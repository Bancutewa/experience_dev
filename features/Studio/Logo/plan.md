# Kế hoạch phát triển: Tính năng Chèn Logo / Watermark (Studio)

Tài liệu thiết kế chi tiết, luồng xử lý, data contract và checklist triển khai cho tính năng **Logo / Watermark (Chữ & Hình ảnh)** trong Studio Editor.

---

## 1. Tổng quan & Ý tưởng thiết kế (Kế thừa từ Blur Layer)

Tính năng Logo có nguyên lý hình học và vòng đời rất tương đồng với **Blur Layer** ([`blur.md`](file:///c:/project/tool-cutclip/tian-context/experience/blur.md)), với cơ chế hiển thị dạng layer đè lên video và tọa độ chuẩn hóa `% (0.0 -> 1.0)`.

| Đặc điểm | Blur Layer (`blur.md`) | Logo / Watermark Layer |
| :--- | :--- | :--- |
| **Bản chất Layer** | `backdrop-filter` che mờ một vùng video | Layer đè nội dung (Ảnh PNG/JPG hoặc Text Styled) |
| **Không gian tọa độ** | `%` chuẩn hóa `(0.0 -> 1.0)` trên khung video | `%` chuẩn hóa `(0.0 -> 1.0)` trên khung video |
| **Tương tác trên Player** | Kéo di chuyển + 8 handle resize box | Kéo di chuyển vị trí + Tùy chỉnh kích thước (Scale / Font size) |
| **Xử lý kích thước** | `blurStrength` scale theo chiều cao (ref 1080p) | `fontSize` / `scale` scale theo kích thước video (ref 1080p) |
| **FFmpeg Filter** | `split -> crop -> gblur -> drawbox -> overlay` | `scale -> colorchannelmixer (alpha) -> overlay` |
| **Lưu trữ (SoT)** | `storage/projects/{id}/studio/blur.json` | `storage/projects/{id}/studio/logo.json` + `logo_asset.*` |

---

## 2. Thiết kế Data Contract & Schema

### 2.1. Backend Schema (`backend/app/models/schemas.py`)

Cấu trúc lưu dạng mảng `regions` có `id` để tương thích mở rộng cho phép nhiều logo / nhiều mốc thời gian trong tương lai, giai đoạn hiện tại xử lý 1 logo chính chạy suốt video.

```python
class StudioLogoRegion(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    enabled: bool = Field(default=True)
    type: Literal["text", "image"] = Field(default="text")

    # Tọa độ % chuẩn hóa (0.0 -> 1.0) so với khung hình video
    x: float = Field(ge=0.0, le=1.0, default=0.05)
    y: float = Field(ge=0.0, le=1.0, default=0.05)
    opacity: int = Field(ge=0, le=100, default=100)       # 0% - 100%

    # Cấu hình riêng cho Logo Hình ảnh (Image)
    image_file: str | None = Field(default=None, alias="imageFile")  # Tên file trong storage/studio/ (vd: logo_abc.png)
    scale: float = Field(ge=0.05, le=1.0, default=0.25)             # % chiều rộng video (vd: 0.25 = 25% width)

    # Cấu hình riêng cho Logo Chữ (Text)
    text: str | None = Field(default="ToolReup", max_length=200)
    font_family: str = Field(default="Arial", alias="fontFamily")
    font_size: int = Field(default=24, ge=10, le=150, alias="fontSize")  # Tham chiếu px tại 1080p
    color: str = Field(default="#ffffff")                               # Màu chữ HEX
    stroke_color: str = Field(default="#000000", alias="strokeColor")   # Màu viền HEX
    stroke_width: int = Field(default=1, ge=0, le=20, alias="strokeWidth") # Độ dày viền px

    # Timing (tương tự Blur)
    start_time: float = Field(default=0.0, ge=0.0, alias="startTime")
    end_time: float = Field(default=0.0, ge=0.0, alias="endTime")        # 0 = suốt video

    model_config = {"extra": "forbid", "populate_by_name": True}
```

### 2.2. Frontend Types (`frontend/src/api/types.ts` & `StudioContextValue.ts`)

```typescript
export type LogoType = 'text' | 'image'

export type LogoPositionPreset =
  | 'top-left'      // Góc trên - Trái (x: 0.05, y: 0.05)
  | 'top-right'     // Góc trên - Phải (x: 0.75, y: 0.05)
  | 'bottom-left'   // Góc dưới - Trái (x: 0.05, y: 0.85)
  | 'bottom-right'  // Góc dưới - Phải (x: 0.75, y: 0.85)
  | 'center'        // Chính giữa      (x: 0.40, y: 0.45)
  | 'custom'        // Tùy chỉnh do người dùng kéo thả trên player

export interface StudioLogoRegion {
  id: string
  enabled: boolean
  type: LogoType
  x: number
  y: number
  opacity: number
  imageFile?: string | null
  imageUrl?: string | null     // URL preview tạm thời trên client
  scale: number
  text?: string
  fontFamily: string
  fontSize: number
  color: string
  strokeColor: string
  strokeWidth: number
  startTime: number
  endTime: number
}

// Preset cấu hình lưu nhanh G1, G2, G3 (lưu ở LocalStorage hoặc Code)
export interface LogoPresetItem {
  id: string
  label: string // 'G1' | 'G2' | 'G3'
  config: Omit<StudioLogoRegion, 'id'>
}
```

> [!IMPORTANT]
> **Vị trí hiển thị (Position Preset):** Không lưu enum riêng trong file JSON/DB. Dropdown trên UI chỉ là shortcut tính nhanh `(x, y)`. Khi chọn "Góc trên - Trái", FE set `x = 0.05, y = 0.05`. Khi user kéo chuột, vị trí cập nhật trực tiếp vào `x, y` và dropdown tự chuyển thành `Tùy chỉnh (custom)`.

---

## 3. Vòng đời chi tiết (Lifecycle): Khởi tạo → Update → Xoá → Render

```mermaid
flowchart TD
    A[1. KHỞI TẠO STUDIO] -->|Đọc studio/logo.json| B[Nạp vào StudioContext State<br>logoDirtyRef = false]
    B --> C[2. CHỈNH SỬA & LIVE PREVIEW]
    C -->|Kéo box / Đổi slider / Đổi text| D[Cập nhật State FE tức thì<br>logoDirtyRef = true]
    C -->|Upload ảnh logo| E[POST /api/projects/id/studio/logo-image<br>Lưu file logo_asset.png]
    E --> D
    D -->|Ngừng 3s - Debounce| F[PATCH /api/projects/id/studio<br>Ghi file logo.json]
    F -->|200 OK| G[logoDirtyRef = false]
    
    B --> H[3. PRESET & TẮT / XOÁ]
    H -->|Bấm G1 / G2 / G3| D
    H -->|Tắt checkbox Bật logo| D
    
    D --> I[4. EXPORT & RENDER VIDEO]
    I -->|Bấm Export| J[BẮT BUỘC: await flushLogoRegions]
    J --> K[POST /api/projects/id/studio/operations node=render]
    K --> L[Backend Worker đọc studio/logo.json]
    L --> M[FFmpeg Filter Graph overlay logo<br>Encode final MP4]
```

### 3.1. Khởi tạo (Init)
- **Logo Chữ:** Mặc định sinh `id = "logo_default"`, `enabled = false`, `text = "ToolReup"`, `type = "text"`. Không cần tải asset.
- **Logo Ảnh:** Khi user bấm "Chọn file ảnh...", client gửi file multipart lên server để lưu vào `storage/projects/{id}/studio/logo_asset.{ext}`. Server trả về `{ imageFile: "logo_asset.png" }`.

### 3.2. Cập nhật (Live Preview & Dirty Tracking)
- Tương tự Blur Layer, Studio liên tục poll `getStudioDocument()` khi Whisper/TTS/Demucs đang chạy ngầm.
- **`logoDirtyRef` (useRef):** Ngăn chặn dữ liệu poll từ backend đè mất vị trí logo người dùng đang kéo thả.
- **Debounce 3 giây:** Tự động lưu `logo.json` sau khi người dùng ngừng thao tác 3 giây.

### 3.3. Xóa / Tắt / Đổi Preset
- Checkbox "Bật chèn logo/watermark vào video" -> cập nhật `enabled = false/true`.
- Nhóm phím Preset `G1, G2, G3, +, x`:
  - `G1 / G2 / G3`: Nạp nhanh bộ thông số đã lưu.
  - `+`: Lưu cấu hình hiện tại thành preset mới.
  - `x`: Xóa preset đang chọn (hoặc reset về mặc định).

### 3.4. Export & Render
- **Flush bắt buộc:** Khi bấm Generate / Export, FE chạy `await flushLogoRegions()` để đồng bộ ngay lập tức dữ liệu mới nhất lên server, không phụ thuộc vào bộ đếm 3s debounce.
- Worker backend đọc trực tiếp `studio/logo.json` để dựng filter graph FFmpeg.

---

## 4. Chi tiết giải pháp kỹ thuật

### 4.1. Frontend Player Layer (`StudioVideoPlayer.tsx` & `LogoOverlay.tsx`)
- Tọa độ `%` nằm trọn trong ô video đã letterbox (`fitStudioVideo`).
- **Khi Video đang Play:** Hiển thị layer thuần (không có handle viền) với CSS `left: ${x * 100}%`, `top: ${y * 100}%`, `opacity: ${opacity / 100}`.
- **Khi Video Pause & Tab = 'logo':** Hiển thị `LogoOverlay` với khung viền bo nét đứt/liền, hỗ trợ kéo thả chuột di chuyển tự do (`clamp01(x, y)`) và phím mũi tên bàn phím.

### 4.2. Backend & FFmpeg Filter Pipeline (`backend/app/pipeline/editor.py`)

#### A. Đối với Logo Hình ảnh (Image):
```bash
# [logo_in] là input file ảnh (-i storage/projects/{id}/studio/logo_asset.png)
# Scale logo theo % chiều rộng video: scale=W*scale:-1
[1:v]scale=W*{scale}:-1,format=rgba,colorchannelmixer=aa={opacity/100}[logo_layer];
[v_main][logo_layer]overlay=x=W*{x}:y=H*{y}[:enable='between(t,{start},{end})'][v_out]
```

> [!CAUTION]
> **Kinh nghiệm từ Blur:** Trong filter `overlay`, video chính là `W` và `H` (viết hoa), overlay layer là `w` và `h` (viết thường). **Tuyệt đối không dùng `iw`/`ih` trong filter `overlay`** vì sẽ gây crash `Undefined constant iw`.

#### B. Đối với Logo Chữ (Text):
**Khuyên dùng: Dùng Python Pillow tạo ảnh PNG trong suốt `logo_rendered.png` tạm thời:**
1. Backend dùng Pillow `ImageDraw` vẽ text với font, cỡ chữ (`fontSize * height / 1080`), màu sắc và viền nét (stroke).
2. Lưu ra file PNG trong suốt `logo_rendered.png`.
3. Áp dụng chính xác 100% cùng 1 chuỗi filter overlay như Logo Hình ảnh.
- **Ưu điểm vượt trội:** Chữ render bit-exact 100% giống web canvas, hỗ trợ đầy đủ font Unicode tiếng Việt, không phụ thuộc vào fontfile nội tại của hệ thống FFmpeg trên máy chủ.

---

## 5. Checklist triển khai từng công đoạn

### Giai đoạn 1: Backend Foundation & Storage
- [x] **1.1. Models & Schemas (`backend/app/models/schemas.py`):**
  - Thêm schema `StudioLogoRegion`.
  - Thêm `logo_regions: list[StudioLogoRegion]` vào `StudioDocumentBody` và `StudioDraftPatch`.
- [x] **1.2. Storage Layer (`backend/app/application/studio_document.py`):**
  - Viết `logo_file_path(project_id) -> Path` (`storage/projects/{id}/studio/logo.json`).
  - Viết `read_logo_regions(project_id)` và `write_logo_regions(project_id, regions)`.
  - Cập nhật `save_draft()` và `_document_body_without_files()` để xử lý `logoRegions`.
- [x] **1.3. Upload Asset API (`backend/app/api/projects_studio.py`):**
  - Thêm endpoint `POST /api/projects/{project_id}/studio/logo-image` nhận file upload `(PNG, JPG, WEBP)`.
  - Lưu vào `storage/projects/{id}/assets/{safe_filename}` và phục vụ qua `GET /api/projects/{id}/assets/{filename}`.
- [x] **1.4. FFmpeg Engine (`backend/app/pipeline/editor.py`):**
  - Viết hàm `_render_text_logo_to_png(...)` bằng Pillow (hỗ trợ font, color, stroke).
  - Viết `_append_logo_regions(...)` xây dựng filter graph `scale -> colorchannelmixer -> overlay`.
  - Tích hợp vào hàm `transform(...)`.
- [x] **1.5. Pipeline & Nodes (`studio_nodes.py`, `studio_operations.py`):**
  - Cập nhật `run_render(...)` nhận `logo_regions` đọc từ `studio/logo.json`.
- [x] **1.6. Backend Tests:**
  - Viết test schema validation, test lưu/đọc `logo.json`, test upload ảnh logo, test filter graph build (`tests/test_studio_logo.py`).

---

### Giai đoạn 2: Frontend State & Context
- [x] **2.1. API Types (`frontend/src/api/types.ts`):**
  - Thêm interface `StudioLogoRegion` và trường `logoRegions?: StudioLogoRegion[]` trong `StudioDocumentBodyDto`.
- [x] **2.2. Studio Context Value (`frontend/src/features/studio/StudioContextValue.ts`):**
  - Thêm `'logo'` vào `StudioTool`.
  - Thêm `logoRegions`, `selectedLogoId`, `updateLogoRegions`, `addLogoRegion`, `deleteLogoRegion`, `setSelectedLogoId`, `flushLogoRegions`.
- [x] **2.3. Studio Context Implementation (`frontend/src/features/studio/StudioContext.tsx`):**
  - Quản lý `logoRegions`, `logoDirtyRef`, `persistLogoRef`, `lastPersistedLogoJsonRef`.
  - Thêm debounce auto-save 3s (`LOGO_PERSIST_DEBOUNCE_MS`), `flushLogoRegions()`, `updateLogoRegions()`, `addLogoRegion()`, `deleteLogoRegion()`.
  - Đồng bộ `logoRegions` từ draft API trong `syncStudioDocumentData()` mà không đè mất nét chỉnh sửa dở dang.
- [x] **2.4. API Upload Helper (`frontend/src/api/studio.ts`):**
  - Viết hàm `uploadStudioLogoImage(projectId, file)`.

---

### Giai đoạn 3: Canvas Overlay & Live Drag
- [x] **3.1. Logo Overlay Component (`frontend/src/features/studio/LogoOverlay.tsx`):**
  - Khung bao logo kèm live drag (kéo thả vị trí `x, y` trực tiếp trên video).
  - Tự động nhận diện 9 vị trí preset và hiển thị tooltip `(X%, Y%)`.
  - Hỗ trợ bàn phím: Mũi tên (Shift x5), Delete/Backspace, Escape.
- [x] **3.2. Live Passive Preview (`frontend/src/features/studio/StudioVideoPlayer.tsx`):**
  - Hiển thị logo chữ / logo ảnh trên video khi đang phát hoặc xem preview (ngay cả khi không ở tab Logo).
  - Tự động scale font chữ & stroke width theo chiều cao màn hình `(displayHeight / 1080)`.
- [x] **3.3. Tích hợp Player trong `Studio.tsx`:**
  - Truyền state `logoRegions`, `selectedLogoId`, `updateLogoRegions`, `deleteLogoRegion` và `logoInteractive`.

---

### Giai đoạn 4: Sidebar Panel & Tool Rail
- [x] **4.1. Icon Logo (`frontend/src/features/studio/StudioIcons.tsx`):**
  - Thêm icon `LogoIcon`.
- [x] **4.2. Tool Rail (`frontend/src/features/studio/StudioToolRail.tsx`):**
  - Thêm tab `logo` vào thanh công cụ bên trái (`label: 'Logo'`).
- [x] **4.3. Logo Panel Component (`frontend/src/features/studio/StudioLogoPanel.tsx`):**
  - **Header:** Switch Bật/Tắt logo (`enabled`), nút thêm logo mới (`addLogoRegion`), nút xóa (`deleteLogoRegion`).
  - **Tabs Loại Logo:** "Văn bản (Text)" vs "Hình ảnh (Image)".
  - **Text Settings:** Text input, Font Family, Font Size Slider (10 -> 120px), Color Picker màu chữ & viền, Stroke Width Slider (0 -> 8px).
  - **Image Settings:** Nút tải ảnh (`uploadStudioLogoImage`), preview thumbnail & nút đổi ảnh, Image Scale Slider (5% -> 80%).
  - **Common Settings:** Dropdown 9 vị trí preset (`LOGO_POSITION_OPTIONS`) + nhận diện Custom khi kéo trên video, Opacity Slider (10% -> 100%), Hẹn giờ Bắt đầu / Kết thúc kèm nút Ghim thời gian hiện tại.
- [x] **4.4. Mount Panel vào `StudioInspector.tsx` & đa ngôn ngữ (`vi.json`, `en.json`):**
  - Render `<StudioLogoPanel />` khi `selectedTool === 'logo'`.
  - Đầy đủ bản dịch tiếng Việt & tiếng Anh.
- [x] **4.5. Export Flush Integration (`frontend/src/pages/Studio.tsx`):**
  - Gọi `await flushLogoRegions()` trước khi render video.