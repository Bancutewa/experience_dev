claude --resume db0a337a-b905-4c19-9484-8ba39cd74231
# Chèn nhiều chữ & nhiều ảnh (thay tab Logo) — Studio

Thay tab **Logo** (chỉ được 1 logo, bấm qua lại giữa Chữ/Ảnh) bằng **2 tab trên thanh công cụ**: **Chèn chữ** và **Chèn ảnh**. Mỗi tab thêm được **nhiều vùng**, giống cách thêm nhiều vùng Làm mờ. Mỗi vùng có khoảng thời gian hiển thị riêng. Setting Profile lưu được nhiều chữ và nhiều ảnh. Project tạo từ profile **copy** ảnh sang project, không trỏ thẳng vào ảnh của profile nữa.

Trạng thái: **plan đã chốt hết, chưa code** (2026-09-30). Task chia theo phase có checklist: [`README.md`](README.md) (P00–P12 cùng thư mục).

---

## 1. Đã chốt (user trả lời 2026-09-30)

| # | Chốt |
|---|---|
| 1 | 2 tab nằm **trên thanh công cụ trên cùng**, thay tab Logo. Tên do Claude đề xuất (mục 5.2). |
| 2 | Mỗi chữ có **khoảng thời gian hiển thị** giống blur (bắt đầu / kết thúc, nút ⏱ lấy thời điểm đang phát). |
| 3 | Setting Profile **lưu nhiều ảnh và nhiều chữ**. |
| 4 | Thẻ chữ có **đủ tuỳ chỉnh như phụ đề**: font, cỡ, đậm/nghiêng/gạch chân, kiểu chữ hoa/thường, màu chữ, màu + độ dày viền, **màu nền + độ mờ nền**, giãn chữ, mẫu có sẵn, độ mờ, nút căn chỉnh. |
| 5 | Context bỏ giới hạn 1 logo, `addLogoRegion` nối thêm vào mảng. |
| 6 | Đồng ý các việc FE còn lại: chia overlay theo tab, đo khung theo `id`, đổi tên tab, modal Setting, mobile, test. |
| 7 | **Profile có ảnh → khi tạo project mới thì copy ảnh sang project đó.** Sửa hoặc xoá profile không làm project khác mất hay đổi ảnh. (Đảo ngược quyết định 2026-09-22 "trỏ thẳng url của profile".) |
| 8 | Vùng ảnh chưa có file: **chặn ngay ở FE** trước khi render, báo rõ ảnh nào (`Ảnh #n`) chưa có file. Backend vẫn giữ kiểm tra làm chốt chặn cuối (xem 2.2). |
| 9 | Chữ chèn render qua **file ASS riêng** (cách A2, mục 4), không gộp vào ASS phụ đề. |
| 10 | Tên tab: **Chèn chữ** / **Chèn ảnh** (mục 5.2). |
| 11 | **Ảnh cũng hiển thị theo khoảng thời gian** như chữ. |
| 12 | Chữ dài **xuống dòng y như phụ đề**: khung tối đa 90% canvas, tự wrap kiểu balance, hộp nền theo đúng quy tắc của phụ đề; vẫn tự xuống dòng được (Ctrl/Alt+Enter; Enter là lưu, như sửa câu ở tab Dịch & Lồng tiếng). |
| 13 | ~~Chạy migration 1 lần~~ → **Không migrate, không tương thích ảnh profile kiểu cũ** (đổi quyết định 2026-09-30, xem 5.6 và P3). |

---

## 2. Trả lời lại các ý user hỏi

### 2.1 "Lưu theo `/id/logo/region_id` thì mỗi lần chỉnh vị trí lại lưu theo region_id mới à?"

**Không.** `id` của vùng được tạo **một lần** lúc bấm "+ Thêm" (`logo_${Date.now()}`, `studioLogo.ts:223`). Kéo, đổi cỡ, đổi chữ, đổi thời gian đều giữ nguyên `id`, chỉ đổi `x/y/scale/...`. Nên "lưu theo region_id" thực chất là lựa chọn 1 của user (id ngẫu nhiên, cố định theo vùng).

Tuy vậy, **chốt dùng token ngẫu nhiên riêng cho mỗi ảnh**: `studio-profiles/{profile_id}/logo_{token}`, cùng kiểu với ảnh upload trong project (`logo_{uuid8}`). Lý do:
- Theo quyết định copy (mục 1, #7), không còn project nào trỏ vào ảnh của profile. Key ảnh profile vì vậy không cần "cố định mãi mãi". Đổi ảnh thì ghi key mới và xoá key cũ.
- **Không dùng số thứ tự (#1, #2…).** `#` chỉ là vị trí trong mảng: xoá #1 thì #2 thành #1, key bị dời hoặc đè lên nhau, sinh đúng lỗi "ảnh sau đè ảnh trước" đang có.

### 2.2 "Vùng ảnh chưa có ảnh mà bấm render thì báo lỗi rồi, có gì không ổn?"

Luồng thật hiện nay:

1. Frontend **không** tự kiểm tra. Bấm render thì `renderSubtitleVideo` (`Studio.tsx:2063`) lưu logo, dựng ASS rồi gửi lệnh render.
2. Backend tạo operation render và **giữ tiền** (reserve) trước.
3. `_create_render_job` gặp vùng `type: 'image'` không có `imageFile` thì `raise _invalid("Logo image không hợp lệ.")` (`studio_operations.py:1418`).
4. `_dispatch_compute` bắt lỗi rồi gọi `_fail_dispatch`: operation bị đánh `failed` và **tiền được trả lại** (`studio_operations.py:1128`).
5. Frontend hiện câu lỗi mà backend trả về.

→ **Không có gì hỏng**: không mất tiền, không ra video lỗi. Hai điểm chưa tốt:
- Mỗi lần như vậy lịch sử có thêm một operation render `failed`.
- Khi có **nhiều** ảnh, câu "Logo image không hợp lệ." không nói **ảnh nào** chưa có file.

**Chốt:** FE kiểm tra trước khi render (trước cả bước lưu và dựng ASS trong `renderSubtitleVideo`). Nếu có vùng ảnh chưa có `imageFile`/`imageUrl` thì:
- dừng, không gửi lệnh render (không tạo operation failed);
- báo lỗi dạng "Ảnh #2, #4 chưa có file" (số `#` là thứ tự trong tab Chèn ảnh, đúng như nhãn trên thẻ);
- chọn luôn thẻ ảnh đầu tiên bị thiếu.

Backend giữ nguyên kiểm tra ở `studio_operations.py:1418` làm chốt chặn cuối.

---

## 3. Hiện trạng (nghiên cứu code)

### 3.1 Logo đang chạy thế nào

- **Một object chứa cả 2 bộ field** (`StudioLogoRegion`, FE `api/types.ts:859`, BE `schemas.py:530`):
  - chung: `id, enabled, type, x, y, opacity, startTime, endTime`;
  - ảnh: `imageFile, imageUrl, imageName, scale`;
  - chữ: `text, fontFamily, fontSize, color, strokeColor, strokeWidth`.
- Nút Chữ/Ảnh trong panel chỉ đổi `type` (`StudioLogoPanel.tsx:159-179`). Mọi nơi vẽ đều `if type === 'image' … else …`.
- Lưu ở file riêng `storage/.../studio/logo.json` (`studio_document.py:474`), không nằm trong `document_json`.
- **Preview:**
  - `LogoOverlay`: kéo/resize được, bật khi `selectedTool === "logo" && !isPlaying`.
  - Preview thụ động (`StudioVideoPlayer.tsx:1533`): các tab khác.
  - Cỡ chữ = `fontSize × chiều cao video hiển thị / 1080`.
  - Ảnh rộng `scale × khung`.
- **Render** (`pipeline/editor.py:706 _append_logo_regions`):
  - Ảnh: `scale=W*scale:-1`.
  - Chữ: **Pillow** vẽ ra PNG trong suốt (chỉ có font, cỡ, màu, viền; không có nền, đậm, nghiêng…) (`editor.py:628`).
  - Cả hai sau đó đi chung: `colorchannelmixer` (độ mờ) → `overlay`, cộng thêm `enable=between(t,start,end)` nếu `endTime > 0`.
- **Thứ tự lớp khi render:** lật → blur → canvas → phụ đề (ASS) → logo → watermark free-tier.

### 3.2 Những phần đã hỗ trợ nhiều vùng (không phải sửa)

| Tầng | Bằng chứng |
|---|---|
| Dữ liệu | `logoRegions` là mảng, BE cho tối đa 50 (`schemas.py:604`). |
| Dispatch | Lặp qua mọi vùng ảnh để resolve (`studio_operations.py:1413`). |
| Worker stage ảnh | Ghép ảnh thứ i với vùng ảnh thứ i (`render/run.py:432`). Ảnh project có tên riêng (`s3_asset_12`, `s3_asset_13`). |
| ffmpeg | Mỗi vùng là một input cộng một `overlay`. PNG chữ đặt tên theo `idx`. |
| Watermark free-tier | Chỉ nối thêm một vùng vào cuối mảng (`services/free_tier.py:89`). |
| `LogoOverlay` | Đã `map` nhiều vùng, có `selectedLogoId`, nhãn `#n`, kéo/resize theo `id`. |
| Mobile | `MobileLogoPanel` đã sửa theo vùng đang chọn, có đếm số vùng. |
| Timeline | Không có track cho blur/logo, không phải đụng tới. |
| Automation BE | Chỉ chạy whisper, translate, tts, separate, subtitle_region. **Không chạy bước subtitle hay render.** File ASS và lệnh render luôn đi ra từ Studio (FE). |

### 3.3 Những chỗ đang khoá "1 logo" hoặc sẽ vỡ khi có nhiều vùng

| Chỗ | Vấn đề |
|---|---|
| `StudioContext.tsx:1653` `addLogoRegion` | `if (length > 0) return`: chỉ cho 1 vùng. |
| `StudioLogoPanel.tsx:54` | Chỉ đọc `logoRegions[0]`. |
| `LogoOverlay.tsx:181` `registerLogoBoxMeasure` | Chỉ đo vùng đầu tiên, nên nút căn chỉnh của các vùng khác tính sai. |
| `profile_assets.py` `profile_logo_key` | **Mỗi profile đúng 1 key** `studio-profiles/{id}/logo`. `store_profile_logos` ghi mọi ảnh vào key đó, ảnh sau đè ảnh trước. |
| `logo_asset_name` | Mọi key profile đều stage ra **cùng tên file `logo`** (đã chạy thử: `['logo', 'logo', 's3_asset_12', 's3_asset_13']`). |
| `_profile_logo_artifact` | Tải về đúng 1 file `profile_{id}`. |
| `schemas.py:26` `STUDIO_TOOLS` | Chưa có key tab mới. Lưu document với `active_tool` lạ sẽ bị 422. |
| `schemas.py:530` `StudioLogoRegion` | `extra: "ignore"`: **field mới gửi lên sẽ bị lặng lẽ bỏ đi** nếu không khai báo. |

---

## 4. Vì sao chữ phải chuyển sang render bằng libass (ASS) thay cho Pillow

"Chữ đầy đủ như phụ đề" gồm: nền bo góc + độ mờ nền, đậm/nghiêng/gạch chân, chữ hoa/thường, giãn chữ, mẫu có sẵn (có bóng, glow…). Pillow hiện chỉ vẽ được chữ + viền.

- **Mở rộng Pillow:** phải tự vẽ hộp nền, cần file font đậm/nghiêng riêng, tự làm bóng/preset. Quan trọng hơn là **khó khớp với preview CSS**. Phụ đề mất nhiều công mới đo ra 4 quy tắc để libass khớp Chrome (cỡ chữ theo `unitsPerEm/(winAscent+winDescent)`, line-height, wrap, hộp nền), và Pillow không dùng được mấy quy tắc đó.
- **Dùng lại đường của phụ đề (đề xuất):**
  - Preview chữ dùng đúng `studioSubtitleTextStyle` (CSS của phụ đề).
  - Render dựng thêm các dòng `Dialogue` trong ASS bằng đúng `studioAssBuilder` (đo chữ bằng canvas, hộp nền `\p1` bo góc, preset effect, `studioAssFontSize`).
  - Mỗi vùng chữ có Style riêng, `\an7\pos(x,y)` và `Start/End` = khoảng thời gian của vùng.
  - libass render y như phụ đề, nên preview khớp render mà không phải đo lại.
- **Điều kiện đã có sẵn:** mỗi lần render, FE gọi `createSubtitleSnapshot()` **dựng lại ASS từ state hiện tại ngay trước khi render** (`Studio.tsx:2078`). Chữ vừa sửa luôn có mặt trong lần render đó. Automation BE không render, nên không cần dựng ASS ở Python.

**Đã chốt: A2, file ASS riêng cho chữ.** Hai cách từng cân nhắc:

| Cách | Làm gì | Ưu | Nhược |
|---|---|---|---|
| **A1. Gộp vào ASS phụ đề** | `buildAssFromStudioState` nhận thêm danh sách chữ và nối thêm `Dialogue` (Layer cao hơn phụ đề). | Gần như không sửa BE (render vốn đã burn file ASS này). | File **ASS tải về** (panel Assets, `ProjectDetail`) sẽ chứa luôn chữ chèn. Tắt phụ đề (`enabled=false`) thì builder phải vẫn xuất chữ. |
| **A2. File ASS riêng cho chữ (✅ chốt)** | FE dựng ASS thứ 2 lúc render, gửi kèm trong `options` của lệnh render (text, vài KB). Dispatch đưa vào `render_config`. Worker ghi ra file tạm, `editor.py` thêm một filter `ass=` sau phụ đề. | File phụ đề tải về vẫn chỉ có phụ đề. Tắt phụ đề không ảnh hưởng chữ. | Thêm việc BE: schema options render, dispatch, `render/run.py`, `editor.py`. |

**Luồng A2:**
1. `renderSubtitleVideo` (FE) dựng ASS phụ đề như cũ (`createSubtitleSnapshot`), và dựng thêm **ASS chữ** từ các vùng `type: 'text'` bằng builder dùng chung logic với phụ đề.
2. Nội dung ASS chữ gửi kèm trong `options` của lệnh render (text, vài KB). Không có vùng chữ nào thì không gửi.
3. BE validate options render (thêm field vào schema options), dispatch đưa vào `render_config`.
4. Worker ghi ra file tạm. `editor.py` thêm một filter `ass=` (cùng `fontsdir`) **ngay sau phụ đề, trước ảnh**.

**Bỏ vẽ chữ của user bằng Pillow**, nếu không chữ sẽ bị burn 2 lần. Chỉ giữ Pillow cho **watermark chữ free-tier** (`FREE_TEXT_REGION`).

---

## 5. Thiết kế

### 5.1 Dữ liệu

- **Giữ một mảng `logoRegions` / file `logo.json`**, không tách thành 2 mảng. Tách mảng phải sửa schema, file lưu, dispatch, worker, profile và migrate dữ liệu, mà không được thêm gì.
- `type` của vùng **cố định từ lúc tạo** (không còn nút đổi Chữ/Ảnh). Tab Chèn chữ lọc `type === 'text'`, tab Chèn ảnh lọc `type === 'image'`.
- **Vùng chữ thêm bộ style như phụ đề:** `isBold, isItalic, isUnderline, textCase, outlineColor, outlineWidth, backgroundColor, backgroundOpacity, characterSpacing, align, presetStyle` (tên field lấy theo `SubtitleStyle`). Giữ `text, fontFamily, fontSize, color, opacity, x, y, startTime, endTime`.
  - BE `StudioLogoRegion` phải **khai báo đủ field mới** (vì `extra: "ignore"`).
  - `text` cho phép tự xuống dòng bằng Ctrl/Alt+Enter (Enter là lưu); dòng dài **tự wrap như phụ đề** (mục 5.4).
- **Vị trí:** giữ `x, y` = góc trên-trái (0–1 của canvas) như logo hiện tại, để dùng lại code kéo, căn chỉnh và kẹp biên.
- **Dữ liệu cũ, không cần migrate schema:**
  - Vùng `type: 'text'` cũ hiện ở tab Chèn chữ, vùng `type: 'image'` cũ hiện ở tab Chèn ảnh.
  - Chữ cũ phải **đổi đơn vị** khi đọc (normalize ở FE): `fontSize` logo tính theo khung cao 1080, còn phụ đề tính theo canvas preview cao 640. Đổi `fontSize_mới = fontSize_cũ × 640/1080`, `strokeWidth → outlineWidth` cùng hệ số, `strokeColor → outlineColor`, nền mặc định tắt.
  - Thêm field **`styleVersion`** (cũ = 1, mới = 2) để normalize **đúng một lần**. Không có dấu này thì mỗi lần mở project chữ lại nhỏ đi ×0.59.
  - BE `font_size` đổi sang `float`, nới `ge=1` (đơn vị mới nhỏ hơn), giữ `le=300` cho dữ liệu cũ.
- Thêm vùng mới: `endTime = độ dài video` (như blur).

### 5.2 Hai tab trên thanh công cụ

| | Chữ | Ảnh |
|---|---|---|
| Tên vi (đề xuất) | **Chèn chữ** | **Chèn ảnh** |
| Tên en | Text | Image |
| Key `StudioTool` / `STUDIO_TOOLS` | `text` | `image` |
| Icon | lucide `Type` | lucide `ImageIcon` (đã dùng trong `LogoOverlay`) |

- Lý do chọn "Chèn chữ": không trùng nghĩa với tab "Phụ đề", và nói rõ đây là hành động thêm vào video.
- BE `STUDIO_TOOLS` thêm `text`, `image`, **giữ `logo`** để document cũ vẫn validate. FE không đọc lại `active_tool` khi mở project (chỉ gửi lên lúc lưu), nên không cần map `logo` → `text`.
- Vị trí tab: sau "Làm mờ", đúng chỗ "Logo" cũ (desktop `StudioToolRail`, mobile `MobileStudioToolRail`).

### 5.3 Panel (copy khung `StudioBlurPanel`)

**Chung cho 2 tab:**
- Header gồm tên tab, số đếm và nút "+ Thêm".
- Chưa có vùng nào thì hiện empty state.
- Danh sách thẻ `#1 #2…`: bấm thẻ thì chọn vùng và tua tới `startTime`; nút xoá trên mỗi thẻ.
- Mỗi thẻ có **Bắt đầu / Kết thúc + nút ⏱** và báo lỗi thời gian (vượt độ dài video, kết thúc < bắt đầu), dùng lại `exceedsDuration`, copy từ blur.

**Thẻ chữ:**
- Ô nội dung (textarea).
- Bộ tuỳ chỉnh **dùng lại các khối của `StudioSubtitleStyleForm`**: font, cỡ, B/I/U, TT/tt/Tt, màu chữ, viền (màu + độ dày), nền (bật/tắt + màu + độ mờ), giãn chữ, mẫu có sẵn.
- Riêng cho chữ chèn: **độ mờ** và **căn chỉnh X/Y** (6 nút như logo hiện tại).
- Không có mục "Bố cục & Vị trí" của phụ đề, vì vị trí đã có kéo thả + căn chỉnh.

**Thẻ ảnh:** thumbnail, nút đổi ảnh / upload, `scale`, độ mờ, căn chỉnh X/Y.

"+ Thêm ảnh" giữ cách hiện tại: tạo thẻ rỗng có nút upload (xem 2.2).

### 5.4 Preview trên video

- **Tab Chèn chữ:** chỉ vùng chữ kéo được; vùng ảnh hiện nhưng chỉ để xem. Tab Chèn ảnh ngược lại. Các tab khác thì tất cả chỉ để xem.
- **Chữ vẽ trong một lớp scale giống phụ đề** (`canvasWidth × 640`, `transform: scale`) bằng `studioSubtitleTextStyle`, để khớp render libass. Khung kéo thả dùng lại cách đã làm cho phụ đề: khung nằm ngoài lớp scale, đo theo chữ, style giống vùng blur.
- **Xuống dòng y như phụ đề:**
  - Mỗi vùng chữ đặt góc trên-trái tại `(x, y)`, rộng tối đa **90% canvas** (`TEXT_AREA_RATIO`).
  - Chữ tự wrap kiểu `text-wrap: balance`, căn trong khung theo `align`.
  - Hộp nền theo quy tắc của phụ đề: khi đã xuống dòng thì hộp rộng hết khung.
  - Builder ASS chữ dùng lại đúng các hàm đo và wrap của phụ đề (`studioSubtitleLayout.ts`, bám 4 quy tắc libass ↔ CSS đã đo), chỉ khác điểm neo: góc trên-trái của vùng thay cho `positionX/positionY`.
  - Chữ wrap làm khung rộng hơn, nên `clampLogoPosition` tự kéo `x` vào trong để vùng không tràn khỏi canvas.
- **Ảnh** giữ cách hiện tại (`LogoImage`, rộng `scale × khung`).
- **Theo thời gian:** preview thụ động chỉ hiện vùng có `startTime ≤ t ≤ endTime` (như blur live preview kiểm tra `isActive`). Trong tab đang sửa thì hiện hết để còn chỉnh, giống `BlurOverlay`.
- Resize chữ (kéo góc) đổi `fontSize` theo **đơn vị mới** (sửa `applyLogoPointerDelta`).

### 5.5 Render

- **Ảnh:** giữ nguyên `_append_logo_regions`.
- **Chữ:** qua file ASS riêng (A2, mục 4). `_append_logo_regions` bỏ qua vùng chữ của user; watermark chữ free-tier vẫn dùng Pillow.
- **Thời gian:** cả chữ lẫn ảnh đều hiện theo `startTime/endTime`. Chữ dùng `Start/End` của `Dialogue`, ảnh dùng `enable=between(t,start,end)` (đã có sẵn).
- **Thứ tự lớp mới:** phụ đề → chữ chèn (ASS) → ảnh chèn (overlay) → watermark. Ảnh luôn nằm trên chữ; không có tuỳ chọn đổi thứ tự lớp.

### 5.6 Setting Profile: nhiều ảnh + chữ, copy khi tạo project

**Lưu profile** (`store_profile_logos`, `profile_assets.py:146`):
- Mỗi vùng ảnh chưa nằm dưới prefix `studio-profiles/{pid}/` thì copy bytes lên key **mới, ngẫu nhiên** `studio-profiles/{pid}/logo_{token}` và ghi key đó vào `imageFile` trong config của profile.
- Vùng đã nằm trên key của chính profile này thì để nguyên (lưu lại mà không đổi ảnh).
- **Bỏ `_repoint_source_project`.** Project nguồn giữ asset riêng của nó, không trỏ sang profile nữa.
- Sau khi lưu, **xoá các object dưới prefix profile không còn vùng nào dùng** (đổi hoặc xoá ảnh trong profile).
- Thời gian: giữ quyết định cũ, profile **luôn lưu full video** (`startTime=0, endTime=0`), vì thời gian gắn với từng video (`StudioSettingsModal.tsx:237`).

**Tạo project từ profile** (`apply_profile_layers`, `studio_profile_apply.py:67`, cả 3 đường tạo project đều đi qua):
- Mỗi vùng ảnh trỏ vào key profile thì đọc bytes từ profile → tạo **asset `logo_image` mới của project** (dùng lại `persist_studio_logo_image` với token mới) → ghi lại `imageFile = s3:asset:{id}`, `imageUrl = /api/projects/{pid}/assets/s3:asset:{id}`.
- Copy lỗi thì bỏ vùng đó và log (giống cách hiện tại bỏ vùng không resolve được), không làm hỏng việc tạo project.
- Vùng chữ copy thẳng (không dính file).
- Kết quả: **sửa hoặc xoá profile không ảnh hưởng project đã tạo.** Render của project mới đi đường asset thường (`_require_s3_asset`), không cần `_profile_logo_artifact`.

**Chọn profile trong Studio cho project đang mở** (phát hiện khi làm P2):
- Modal Setting Studio có nút chọn profile, hiện gán thẳng `config.logo` (key ảnh profile) vào project (`StudioSettingsModal.tsx:261`). Sau khi profile tự dọn ảnh cũ, project đó sẽ mất ảnh.
- Đã thêm endpoint `POST /api/projects/{id}/studio/profile-logos` `{profile_id}`: copy ảnh y như lúc tạo project, ghi `logo.json`, trả `logoRegions` (P2 §2.6).
- FE gọi endpoint này ở P11.

**Không tương thích ngược, không migration** (user chốt 2026-09-30, ưu tiên code đơn giản; chi tiết ở P3):
- Chỉ một dạng key `studio-profiles/{pid}/logo_{token}`, chỉ một route `GET /api/studio-profiles/{pid}/logo/{name}`.
- Đường render bỏ hẳn phần xử lý key profile (`_profile_logo_artifact` đã xoá). Mọi logo là asset của project.
- Profile cũ có ảnh ở key `…/logo`: ảnh không hiện, tạo project thì vùng ảnh bị bỏ. Project cũ còn trỏ key profile (tối đa ~24h vì project tự xoá sau 24h không hoạt động): render báo lỗi. Người dùng upload lại ảnh là xong, app không crash.

---

## 6. Danh sách việc

### Backend

| Việc | File | Độ khó |
|---|---|---|
| Thêm `text`, `image` vào `STUDIO_TOOLS` (giữ `logo`) | `models/schemas.py` | Rất nhỏ |
| Khai báo field style chữ mới trong `StudioLogoRegion` (+ alias camelCase, nới `text` max_length nếu cần) | `models/schemas.py` | Nhỏ |
| Profile: key ảnh ngẫu nhiên theo từng ảnh, bỏ repoint, dọn object thừa, endpoint `GET …/logo/{name}` (bỏ route cũ) | `storage/profile_assets.py`, `api/studio_profiles.py` | Vừa |
| Copy ảnh profile thành asset project lúc tạo project + endpoint chọn profile trong Studio | `application/studio_profile_apply.py`, `api/projects_studio.py` | Vừa |
| Gỡ xử lý key profile ở đường render | `application/studio_operations.py` (`_render_logo_input`, `_local_logo_assets`) | Nhỏ |
| Bỏ vẽ Pillow cho chữ của user (giữ watermark) | `pipeline/editor.py` hoặc lọc ở dispatch | Nhỏ |
| Nhận ASS chữ trong options render, truyền xuống worker, thêm filter `ass=` thứ 2 (sau phụ đề, trước ảnh) | `models/schemas.py` (render options), `studio_operations.py`, `compute_services/render/run.py`, `nodes/render/__init__.py`, `pipeline/editor.py` | Vừa |

### Frontend

| Việc | File | Độ khó |
|---|---|---|
| `StudioTool` thêm `text`/`image`, bỏ `logo` (FE không đọc lại `active_tool` nên không cần map) | `StudioContextValue.ts`, `StudioContext.tsx` | Nhỏ |
| Tool rail desktop + mobile, icon, i18n vi/en, analytics | `StudioToolRail.tsx`, `mobile/MobileStudioToolRail.tsx`, `StudioIcons.tsx`, `i18n/locales/*`, `analytics/events.ts` | Nhỏ |
| `addLogoRegion(type)` nối thêm, không giới hạn 1 | `StudioContext.tsx`, `studioLogo.ts` | Nhỏ |
| Panel Chèn chữ (list thẻ + form style như phụ đề + thời gian) | mới `StudioTextPanel.tsx`, tách khối từ `StudioSubtitleStyleForm.tsx` | Lớn |
| Panel Chèn ảnh (list thẻ + upload + scale + thời gian) | mới `StudioImagePanel.tsx` (thay `StudioLogoPanel.tsx`) | Vừa |
| `StudioInspector` + `Studio.tsx` (3 chỗ `selectedTool === "logo"`) | `StudioInspector.tsx`, `pages/Studio.tsx` | Nhỏ |
| Overlay chia theo tab, **gộp `onChange` về mảng đầy đủ**, preview thụ động theo thời gian | `StudioVideoPlayer.tsx`, `LogoOverlay.tsx` | Vừa |
| Lớp chữ scale như phụ đề + khung kéo | `StudioVideoPlayer.tsx` | Vừa |
| Đo khung theo `id` cho nút căn chỉnh | `studioLogo.ts`, `LogoOverlay.tsx` | Nhỏ |
| Resize chữ theo đơn vị mới; normalize chữ cũ (×640/1080) | `studioLogo.ts`, `StudioContext.tsx` | Nhỏ |
| Builder ASS riêng cho chữ (dùng chung đo/wrap/hộp nền/preset với phụ đề, neo góc trên-trái, `Start/End` theo vùng) + gửi kèm `options` lệnh render | `studioAssBuilder.ts` (tách phần dùng chung), `studioSubtitleLayout.ts`, `pages/Studio.tsx` | Vừa–Lớn |
| Modal Setting Studio: 2 mục Chữ / Ảnh, preview, chip đếm | `StudioSettingsModal.tsx`, `api/studioProfiles.ts` | Vừa |
| Mobile: panel chữ/ảnh gọn (list + sửa cơ bản, style nâng cao để desktop như hiện tại) | `mobile/MobileLogoPanel.tsx`, `mobile/MobileRegionReview.tsx` | Vừa |
| Chặn render ở FE khi có ảnh chưa có file: báo "Ảnh #n chưa có file", chọn thẻ đó, không gửi lệnh render | `pages/Studio.tsx` (`renderSubtitleVideo`), i18n | Nhỏ |

---

## 7. Bẫy cần tránh

1. **Mất vùng của loại kia:** `LogoOverlay` gọi `onChange(regionsRef.current.map(...))` với danh sách nó **nhận được**, và hiệu ứng tự kẹp vị trí (`LogoOverlay.tsx:191-205`) cũng vậy. Truyền danh sách đã lọc theo tab mà không gộp lại thì **xoá sạch vùng của tab kia**.
2. Preview thụ động hiện đang tắt hẳn khi `logoInteractive`. Phải đổi thành "vẽ các vùng không thuộc tab đang mở".
3. BE `StudioLogoRegion` có `extra: "ignore"`: quên khai báo field style mới thì lưu xong mất style mà không báo lỗi.
4. Chữ burn 2 lần nếu vừa đi ASS vừa đi Pillow.
5. Watermark chữ free-tier (`FREE_TEXT_REGION`) vẫn phải đi Pillow, đừng bỏ nhầm.
6. Chữ cũ đổi đơn vị cỡ chữ (1080 → 640). Không normalize thì chữ cũ to gấp ~1.7 lần.
7. ~~Key cũ `studio-profiles/{pid}/logo`~~: không còn áp dụng, đã bỏ tương thích (5.6).
8. ~~Tên file stage của key profile~~: không còn áp dụng, render không nhận key profile nữa.
9. `STUDIO_TOOLS` thiếu key mới thì PATCH document trả 422 khi đang đứng ở tab mới.
10. Chữ trong ASS: tên font phải dùng `familyName` trong file `.ttf` (như builder phụ đề đang làm), nếu không libass âm thầm dùng font khác.
11. Wrap chữ chèn phải đi **đúng hàm đo/wrap của phụ đề** (4 quy tắc đã đo: cỡ chữ ASS ≠ px, line-height của Chrome, `text-wrap: balance`, hộp nền rộng hết khung khi xuống dòng). Tự viết lại cách wrap là preview lệch render.
12. Builder ASS chữ **tách khỏi** ASS phụ đề: tắt phụ đề (`enabled=false`, builder phụ đề không xuất cue và có thể throw khi không có chữ) không được làm mất hay chặn ASS chữ.
13. Kiểm tra "ảnh chưa có file" ở FE phải chạy **trước** `flush…` / `createSubtitleSnapshot`, để không tạo subtitle snapshot thừa khi render bị chặn.
14. Validator `options` của render (`schemas.py:~206`) có `set(self.options) - {"canvas"}`: **bất kỳ key nào khác `canvas`** đều bị bắt kèm đủ bộ audio mix. Thêm `text_overlay_ass` mà không sửa dòng này thì render không lồng tiếng + có chữ sẽ bị 422.
15. ~~Đường render chạy trực tiếp trên Main (`run_operation`, nhánh `render`)~~: kiểm tra ở P4 thì đây là **code chết** từ #183 (render luôn dispatch sang worker; nhánh này cũng chưa từng truyền `hflip`/`canvas`), nên không sửa.
16. Deploy compute worker **cùng lúc hoặc trước Main**: worker cũ bỏ qua `text_overlay_ass`, video xuất ra sẽ thiếu chữ.
17. Thiếu `styleVersion` thì normalize chữ cũ chạy lại ở mỗi lần mở project (xem 5.1).

---

## 8. Các câu mở đã chốt (vòng 2, 2026-09-30)

| # | Câu hỏi | Chốt |
|---|---|---|
| A | Chữ nằm trong ASS phụ đề hay file ASS riêng? | **File ASS riêng** (A2). |
| B | Tên tab? | **Chèn chữ / Chèn ảnh.** |
| C | Ảnh có khoảng thời gian không? | **Có**, như chữ và blur. |
| D | Chữ dài có tự xuống dòng không? | **Xử lý như phụ đề**: wrap balance trong khung 90% canvas, vẫn cho Enter. |
| E | Migration copy ảnh profile vào project cũ? | ~~Có~~ → **Không** (đổi 2026-09-30: project tự xoá sau 24h, lỗi thì upload lại ảnh; bỏ luôn tương thích key cũ). |
| F | Chặn render ở FE khi ảnh chưa có file? | **Có**, báo đúng ảnh nào (`Ảnh #n`). |

Không còn câu mở. Chờ lệnh để bắt đầu code.

---

## 9. Test / nghiệm thu dự kiến

**Backend**
- `test_studio_profiles_api.py`: lưu profile có 2 ảnh + 2 chữ ra 2 key khác nhau. Đổi 1 ảnh thì key cũ bị xoá, key còn lại giữ nguyên.
- Tạo project từ profile: ảnh thành asset **của project** (`s3:asset:{id}`). Xoá hoặc sửa profile thì project vẫn render đúng ảnh cũ.
- Region còn trỏ key profile → render báo lỗi rõ ràng, không crash.
- `StudioLogoRegion` giữ đủ field style mới sau khi lưu rồi đọc lại.
- Render: 3 ảnh cùng lúc, mỗi ảnh đúng vị trí và thời gian. Chữ không bị burn 2 lần. Watermark chữ free-tier vẫn có.
- Worker nhận ASS chữ và burn sau phụ đề, trước ảnh; không có ASS chữ thì graph ffmpeg y như cũ.
- Ảnh có `startTime/endTime` chỉ hiện trong khoảng đó.

**Frontend**
- Thêm 3 chữ + 2 ảnh. Kéo trong tab Chèn chữ không làm mất ảnh, và ngược lại.
- Bấm render khi ảnh #2 chưa có file: báo "Ảnh #2 chưa có file", thẻ #2 được chọn, **không** có request render hay subtitle snapshot nào được gửi.
- Chữ dài tự wrap giống phụ đề; builder ASS chữ ra cùng số dòng và cùng bề rộng hộp nền như preview (test builder với `measureText` giả, như test phụ đề).
- Tắt phụ đề vẫn render ra chữ chèn.
- Căn chỉnh X/Y đúng cho vùng không phải vùng đầu tiên.
- Preview thụ động ẩn/hiện theo thời gian của từng vùng.
- Chữ cũ (logo text) mở ra đúng cỡ sau normalize.
- Document cũ có `active_tool: "logo"` mở vào tab Chèn chữ.
- Modal Setting: lưu và áp profile nhiều chữ/ảnh.

**Thật trên Chrome + render thật:**
- So preview với video xuất ra cho chữ có nền, đậm, viền, preset.
- Vị trí và thời gian của từng chữ/ảnh.

---

## Nghiệm thu (30/09/2026)

Làm trên dữ liệu test riêng, không đụng project 18: project **21** "P12 nghiem thu A (h264)" (nguồn H.264 720×1280, 22,8s), project **22** tạo từ profile, project **20** (nguồn HEVC, dùng cho chọn profile trong Studio và chữ kiểu cũ), profile **"P12 profile"** (id 6).

| Test case | Kết quả |
|---|---|
| Thanh công cụ | ✅ Có "Chèn chữ", "Chèn ảnh"; không còn "Logo" |
| Thêm 3 chữ + 3 ảnh, thời gian khác nhau | ✅ Chữ 0–8s / 5–15s / 12s–hết; ảnh 0–10s / 6–18s / 14s–hết. Upload ảnh vào thẻ nào thì chỉ thẻ đó nhận |
| Kéo / resize / kéo dãn | ✅ Kéo chữ #3 xuống; có 6 ô kéo (4 góc + trái/phải); kéo 2 cạnh → khung 121→200px, chữ căn phải nằm sát mép phải khung. Sửa ảnh không làm mất chữ |
| Style chữ như phụ đề | ✅ Hộp đen, truyện tranh (viền, chữ dài tự xuống 3–4 dòng), hộp vàng |
| Tua ở tab khác | ✅ 3s/7s/13s/16s/20s: đúng chữ và ảnh đang trong khoảng thời gian |
| Căn X/Y cho vùng không phải vùng đầu | ✅ Ảnh #2 căn phải: mép phải 0,999, tâm Y 0,5; ảnh #3 căn trái, tâm Y 0,5 |
| Ảnh trống rồi bấm render | ✅ "Ảnh #3 chưa có file.", thẻ #3 được chọn, **0 request API** sau khi bấm |
| Chữ kiểu cũ (v1, 54px / khung 1080) | ✅ Mở ra 32px (= 54 × 640/1080), viền 3 → 1,8; lưu thành v2 32; mở lại lần 2 vẫn 32px |
| Tab Phụ đề | ✅ Khung kéo phụ đề vẫn có, con trỏ `move` |
| Console | ✅ Không lỗi |
| Mobile | ✅ (P11, iframe 390px) 2 tab mới hiện đúng panel. ⚠️ Chưa thử thêm/sửa/kéo trên mobile thật; có test tự động |
| Render thật | ✅ Request render có `text_overlay_ass`. So preview với khung hình video xuất ra ở 3s/7s/13s/16s: chữ và ảnh khớp vị trí, cỡ, style, xuống dòng, thời gian ([ảnh](p12-preview-vs-render.png)) |
| Thứ tự lớp | ✅ Phụ đề → chữ → ảnh (IMG2 đè lên chữ #2 ở cả preview lẫn video) |
| Tắt phụ đề vẫn ra chữ | ✅ Render lần 2 không phụ đề, còn đủ chữ + ảnh ([ảnh](p12-render-subtitle-off.png)) |
| Watermark tài khoản free | ⚠️ Không thử được (tài khoản admin, không tạo tài khoản mới). Test BE P4 phủ nhánh này |
| Lưu profile 3 chữ + 3 ảnh | ✅ 3 key khác nhau `studio-profiles/6/logo_{token}`, chữ lưu thời gian 0/0 |
| Project nguồn | ✅ Project 21 vẫn trỏ asset của nó (`projects/21/artifacts/...`), không trỏ key profile |
| Tạo project từ profile | ✅ Modal thêm video tóm tắt "3 chữ · 3 ảnh · style phụ đề"; project 22 nhận 3 asset riêng (`projects/22/artifacts/...`), chữ giữ `boxWidth` |
| Sửa ảnh trong profile | ✅ Profile ra 3 key mới, 3 key cũ bị xoá; 3 asset của project 22 không đổi, vẫn còn |
| Xoá profile | ⚠️ Không bấm xoá (thao tác xoá vĩnh viễn, để user làm). Ý tương đương đã thấy ở dòng trên: key profile cũ biến mất mà project 22 không mất ảnh |
| Chọn profile trong modal Setting | ✅ Gọi `POST /projects/20/studio/profile-logos` (200); ảnh là asset của project 20 (`s3:asset:196–198`) |
| Test tự động | ✅ BE 42F + 26E (baseline 50F + 68E); các test "mới" chạy riêng đều pass trừ 1 test demucs có sẵn trong baseline → **không lỗi mới**. FE 1725 pass, 2 fail `seoCrawlFiles` có sẵn. `npm run build` pass |

**Phát hiện khi nghiệm thu (chưa sửa):**
- Trong thẻ chữ có **hai bộ nút cùng tên** "Căn trái" / "Căn phải": một bộ căn các dòng chữ (`studio.subtitleStyle.align*`), một bộ căn vị trí trên video (`studio.logo.align.*`). Người dùng trình đọc màn hình không phân biệt được.
- Phụ đề trong video xuất ra mảnh hơn và xuống dòng khác preview: lỗi asset font Montserrat (bản Thin) đã biết, không thuộc tính năng này.
- Tiện ích Chrome: tab chạy nền thì video không tải (trình duyệt hoãn media), và sau vài lần chụp màn hình bị treo thì khung trang có thể kẹt ở cỡ nhỏ. Mở tab mới là hết.

**Các test fail có sẵn, không liên quan:** 2 test `seoCrawlFiles` (CRLF trên Windows); BE baseline như bảng ở README.

**Dọn sau nghiệm thu (user tự làm):** project 20, 21, 22 và profile "P12 profile" là dữ liệu test. `storage/temp/p12/` (video + 3 ảnh thử, nằm trong `.gitignore`).

## Lưu ý deploy

- **Worker (P4) deploy cùng lúc hoặc trước Main.** Worker cũ không biết `text_overlay_ass`, nên chữ chèn sẽ không được burn.
- **FE P5 → P11 lên production cùng một lần** (đổi đơn vị cỡ chữ ở P5, preview đúng lại ở P7, video đúng lại ở P10, endpoint copy ảnh dùng ở P11).
