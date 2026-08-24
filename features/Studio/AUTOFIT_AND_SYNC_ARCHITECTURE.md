# Kiến Trúc Tự Đồng Bộ & Khớp Lồng Tiếng (Subtitle & Dub Sync Architecture)

Tài liệu này tổng hợp toàn bộ kiến trúc, luồng dữ liệu, các nguồn dữ liệu gốc (Source of Truth), thuật toán Autofit và ma trận xử lý khi Thêm/Sửa/Xóa phụ đề trong Studio.

---

## 1. Các Nguồn Dữ Liệu Gốc (Source of Truth - SoT)

| File / Bảng lưu trữ | Vai trò & Trách nhiệm |
| :--- | :--- |
| **`storage/projects/{id}/studio/transcript.json`** | **SoT Lời thoại gốc** (do Whisper tạo). Chỉ dùng làm dữ liệu đầu vào để tạo bản dịch (`translate.json`). Không can thiệp trực tiếp vào tiến trình Dub. |
| **`storage/projects/{id}/studio/translate.json`** | **SoT Phụ đề dịch** (`start`, `end`, `text`). Đây là nguồn duy nhất cung cấp nội dung chữ và khung thời gian cho hệ thống Lồng tiếng. |
| **`studio_documents` (SQLite DB)** <br> *(cột `dub_segments`)* | **SoT Trạng thái Lồng tiếng người dùng đang chỉnh** (`id`, `sourceSegmentId`, `start`, `end`, `speedRatio`, `status`, `rawDuration`). |
| **`storage/projects/{id}/studio/tts_manifest.json`** | **SoT Kết quả TTS từ Backend** (chứa danh sách file `segment_xxxx.wav`, thời lượng audio gốc `raw_duration`, trạng thái `ready/failed`). |
| **`storage/projects/{id}/studio/tts-raw-cache-v1/`** | **Bộ nhớ đệm (Cache) file audio raw**. Giúp tái sử dụng audio đã đọc, không gọi AI đọc lại những câu không đổi chữ (tiết kiệm credit/thời gian). |
| **`storage/projects/{id}/studio/translated_subtitle.ass`** | **File phụ đề ASS hoàn chỉnh** dùng để ghép cứng vào video khi xuất MP4. |

---

## 2. Luồng Dữ Liệu Tổng Thể (End-to-End Data Flow)

```mermaid
flowchart TD
    A[Video Gốc] --> B[Whisper: transcript.json]
    B --> C[LLM Dịch: translate.json]
    C -->|Cung cấp khung Subtitle & Text dịch| D[Studio Context: translatedSegments]
    
    D -->|1. Khởi tạo danh sách Dub & sourceSegmentId| E[Lồng tiếng TTS: tts_manifest.json]
    E -->|2. Sinh file WAV & đo raw_duration| F[Audio Clips: segment_xxxx.wav]
    
    F --> G[Giao diện Studio Dub Panel & Timeline]
    
    subgraph "Xử lý Lồng tiếng (Dub)"
        G --> H[Nút 'Tự động khớp': So sánh với translatedSegments để ép tốc độ]
        G --> I[Chỉnh tốc độ +/-: Tính toán actualDuration và kiểm tra va chạm]
        I -->|Audio dài hơn Sub hoặc đè câu sau| J[Hiển thị nhãn ĐỎ: Tràn khung / Overlaps]
        I -->|Audio nằm gọn trong khung| K[Hiển thị nhãn XANH: Khớp tốt / Fit]
    end
```

---

## 3. Cơ Chế Quản Lý ID & Định Vị Thời Gian (Time-based Positioning)

### A. Cách gán và ánh xạ ID
1. **Trong `translate.json`**: Mảng segments không bắt buộc có ID cố định.
2. **Khi nạp vào Frontend (`StudioContext.tsx`)**: Hàm `setTranslatedResult` chuẩn hóa và gán `id = item.id ?? (index + 1)`.
3. **Khi tạo Dub (`createDubSegments`)**: Mỗi đoạn Dub được gán `id = "dub_" + sub.id` và lưu trường **`sourceSegmentId = sub.id`** để liên kết cố định với câu Subtitle dịch.

### B. Nguyên lý hiển thị: Dựa vào mốc thời gian (`start`, `end`), không phụ thuộc thứ tự ID
Dù bạn chèn thêm một câu mới có ID dạng timestamp (ví dụ `1724891234567`) nằm giữa câu `1` và câu `2`:
* **Trên Timeline (`StudioTimelineEditor.tsx`)**:
  * Tọa độ khối được tính bằng: $\text{Position X} = \text{start} \times \text{pixelsPerSecond}$.
  * Độ rộng khối: $\text{Width} = (\text{end} - \text{start}) \times \text{pixelsPerSecond}$.
  * Các khối luôn xếp thẳng hàng theo đúng trục thời gian thực từ trái sang phải.
* **Trên VideoPlayer (`StudioVideoPlayer.tsx`)**:
  * Tại mỗi thời điểm `currentTime`, Player quét tìm câu có: `currentTime >= segment.start && currentTime < segment.end`.
  * Phụ đề và audio của câu mới chèn sẽ bật/tắt chính xác khi đầu đọc chạy qua khoảng thời gian `start -> end` của nó.
* **Khi Xuất Video (FFmpeg Render)**:
  * Backend tự động sort toàn bộ sự kiện theo `start` tăng dần và áp dụng bộ lọc trễ âm thanh `adelay` đúng mili-giây.

---

## 4. Thuật Toán Tự Động Khớp (Autofit Algorithm)

Hàm `autofitDubSegments` trong `studioSegmentStore.ts`:
1. Tra cứu Subtitle tương ứng qua `sourceSegmentId`: `sub = subById.get(dub.sourceSegmentId)`.
2. Lấy thời lượng khung Subtitle: `slot = sub.end - sub.start`.
3. Lấy thời lượng đọc thực tế của audio: `rawDuration`.
4. Tính tỷ lệ tốc độ cần thiết: `ratio = rawDuration / slot`.
5. Kẹp tốc độ vào giới hạn cài đặt:
   $$\text{speedRatio} = \max(\text{minSpeed}, \min(\text{maxSpeed}, \text{ratio}))$$
6. **Tính thời điểm kết thúc thực tế của đoạn Dub**:
   $$\text{actualDuration} = \frac{\text{rawDuration}}{\text{speedRatio}}$$
   $$\text{dub.end} = \text{dub.start} + \text{actualDuration}$$

> **Lưu ý quan trọng**: Nếu `speedRatio` chạm trần `maxSpeed` (ví dụ 1.5x) mà audio vẫn dài hơn khung Subtitle, `dub.end` sẽ kéo dài vượt quá khung Sub và hệ thống sẽ kích hoạt cảnh báo **Tràn khung (Overlaps)**.

---

## 5. Logic Kiểm Tra Trạng Thái: Khớp Tốt (Fit) vs Tràn Khung (Overlaps)

Một đoạn Lồng tiếng bị coi là **Tràn khung (Overlaps)** khi rơi vào 1 trong 2 trường hợp:
1. **Vượt quá khung Subtitle**: Thời lượng audio thực tế $\frac{\text{raw}}{\text{speed}} > (\text{sub.end} - \text{sub.start}) + 0.05\text{s}$.
2. **Đè lên đoạn lồng tiếng kế tiếp**: Thời điểm audio kết thúc vượt qua mốc bắt đầu của câu sau:
   $$\text{segment.start} + \frac{\text{raw}}{\text{speed}} > \text{nextSegment.start} + 0.05\text{s}$$

* **Khi thỏa mãn cả 2 điều kiện an toàn**: Hiển thị nhãn xanh **`Khớp tốt`** (hoặc `fit` trên timeline).
* **Khi vi phạm 1 trong 2 điều kiện**: Hiển thị nhãn đỏ **`Tràn khung`** (hoặc `over` trên timeline).

---

## 6. Ma Trận Xử Lý 4 Trường Hợp Thêm / Sửa / Xóa

| Trường hợp | Tác động tới SoT | Tác động tới Lồng tiếng (Dub) | Cần gọi AI đọc lại? | Cần bấm Autofit? |
| :--- | :--- | :--- | :---: | :---: |
| **1. Sửa chữ Subtitle** | Cập nhật `translate.json` | Chuyển trạng thái Dub thành `stale` (vàng cam). | **CÓ** (chỉ câu bị sửa, các câu khác lấy từ cache) | Tùy chọn |
| **2. Sửa giờ Subtitle** | Cập nhật `start`, `end` trong `translate.json` | Giữ nguyên file audio. Nếu khung bị thu hẹp, tự động báo đỏ `Tràn khung`. | **KHÔNG** | **NÊN BẤM** (để tự ép tốc độ vừa khung mới) |
| **3. Thêm mới Subtitle** | Thêm phần tử mới vào `translate.json` với ID mới | Khi bấm Tạo lại Lồng tiếng, hệ thống tạo Dub mới và chỉ gọi AI đọc thêm câu mới này. | **CÓ** (chỉ câu mới) | Tự động khi tạo |
| **4. Xóa Subtitle** | Xóa phần tử trong `translate.json` | Khi bấm Đồng bộ (`syncSubtitlesToDub`), tự động xóa đoạn Dub tương ứng. | **KHÔNG** | **KHÔNG** |

*(Lưu ý: Xóa câu ở bảng Transcript gốc không làm ảnh hưởng đến Dub).*
