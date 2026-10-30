# Bug: Vùng mờ trên Studio (FE) che chữ kín hơn file MP4 xuất ra

Ngày: 2026-10-29 · Project test: `184` (`852×480`, 68s) · File xuất: `Downloads/184.mp4`

---

## 1. Vấn đề

Cùng một vùng mờ (`blurStrength: 15`, đặt trên chữ cứng tiếng Trung):

- Studio: chữ bị nhoè thành mảng, **không đọc được**.
- MP4 xuất: chữ mờ nhưng **vẫn đọc ra** (`阵阵妖风吹得好凄凉`, `每次出门我都被盯上`).

---

## 2. Không phải lệch vị trí / thời gian

| Kiểm tra | Kết quả |
|---|---|
| Khung video FE `860.9×485`, `object-fit: contain`, video `852×480` | Không có viền đen, `%` nhân đúng khung |
| Ô mờ FE `left: calc(21.7587% …) top: calc(82.11% …)` | Đúng `blur.json` |
| Trừ pixel `source.mp4` (MinIO `projects/184/sources/upload/source.mp4`) với `184.mp4` | Vùng bị đổi ≈ region + viền mờ |
| Frame 31.8–33.5s của MP4 | Khớp FE ở 32.35s |
| Vệt mờ góc trên-trái trong screenshot MP4 | Nhoè chuyển động có sẵn trong video gốc |

---

## 3. Nguyên nhân thật: `gblur steps=1` không ra hình Gaussian

### 3.1 Hai bên mờ **rộng** bằng nhau

Đo trên một cạnh đen/trắng thuần (sigma = độ rộng vùng chuyển):

| | Đặt | Đo được |
|---|---|---|
| Chrome `backdrop-filter: blur(7px)` | 7 | **6.97** |
| Chrome canvas `filter: blur(7px)` | 7 | **6.93** |
| FE cũ: 2 lớp `blur(2px)` + `blur(7px)` chồng nhau | √(2²+7²) | **≈ 7.28** |
| BE graph thật (`_append_blur_regions`, strength 15, `852×480`) | 7 | **≈ 7.4** |

→ Chrome blur **chính xác**, độ rộng hai bên gần như bằng nhau.

### 3.2 Nhưng BE giữ lại nhiều **chi tiết cỡ nét chữ** hơn hẳn

Đưa sọc sin chu kỳ P px qua từng bộ lọc, đo biên độ còn lại (1 = giữ nguyên, 0 = xoá sạch). Chữ cao ~40px có nét/chi tiết cỡ 12–24px:

| Bộ lọc (cùng sigma 7) | P=12 | P=16 | P=20 | P=24 | Cạnh |
|---|---|---|---|---|---|
| `gblur steps=6` (gần Gaussian thật) | 0.015 | 0.055 | 0.135 | 0.225 | 6.96 |
| `gblur steps=3` | 0.035 | 0.085 | 0.175 | 0.265 | 6.99 |
| **`gblur steps=1`** | **0.135** | **0.215** | **0.295** | **0.375** | 6.92 |
| **BE hiện tại** (thu nhỏ → `gblur sigma=1.5 steps=1` → phóng to) | **0.150** | **0.220** | **0.295** | **0.365** | 7.44 |
| BE, chỉ đổi phần nhỏ sang `steps=3` | 0.065 | 0.115 | 0.190 | 0.275 | 7.46 |
| BE, phần nhỏ `steps=6` | 0.035 | 0.085 | 0.155 | 0.245 | 7.50 |

`gblur` của FFmpeg là bộ lọc đệ quy (IIR) **xấp xỉ** Gaussian; `steps` = số lần lặp. Với `steps=1`, kernel có đỉnh nhọn và đuôi dài: tổng độ rộng vẫn ~7 (nên đo cạnh thấy đúng) nhưng **không dập được chi tiết tầm trung** — ở chu kỳ 12px nó giữ lại gấp ~9 lần Gaussian thật. Đó chính là nét chữ, nên chữ vẫn đọc ra.

CSS `blur()` thì là Gaussian thật → xoá sạch nét chữ.

Bước thu nhỏ/phóng to **không phải** thủ phạm: `gblur steps=1` ở full size cũng rò y như vậy.

### 3.3 Kiểm chứng trên frame thật (giây 5, so khớp với Gaussian sigma N)

| | Khớp Gaussian sigma |
|---|---|
| BE graph hiện tại, không encode | ≈ 6.5 (sai số 3.5 — hình dạng không giống Gaussian) |
| MP4 đã encode | ≈ 6.5 |
| BE graph thay bằng `gblur steps=3` thường | **7.0** (sai số 1.09 — khớp gần hoàn hảo) |
| FE cũ (screenshot Chrome) | ≈ 7.75 (gồm cả ~1 độ mềm sẵn của video trong trình duyệt) |

### 3.4 Nguồn gốc

`backend/app/pipeline/editor.py` → `level_blur_filter`: đã tối ưu tốc độ bằng cách thu nhỏ crop, `gblur ... :steps=1`, phóng to lại. Comment ghi đo bằng **SSIM 0.985 trong vùng mờ** — SSIM không bắt được việc chữ đọc ra hay không, nên lỗi lọt qua. Đường legacy (`_append_blur_regions_legacy`) vẫn dùng `steps=3`.

---

## 4. Kết luận sai trước đó (đã bỏ)

Bản đầu của file này kết luận "Chrome `blur(Npx)` mạnh hơn `gblur` ~10%" và sửa FE (bỏ làm tròn + nhân `CSS_BLUR_PER_GBLUR_SIGMA = 0.9`). **Sai**: kết luận đó đến từ thước đo gradient trên video, mà thước đo này bị lệch bởi chính hình dạng kernel ở mục 3.2. Đo cạnh thuần thì Chrome chính xác. Sửa FE kiểu đó chỉ làm preview nhạt đi để giống một bộ lọc rò chi tiết. Cần **revert** thay đổi FE.

Ngoài ra, giữa lúc phân tích, `blur.json` của 184 bị đổi `blurStrength` 15 → 35 (14:53). Mọi số ở đây là đo với 15.

---

## 5. Giải pháp

### Đề xuất: sửa BE, revert FE

1. Revert thay đổi trong `frontend/src/features/studio/studioBlur.ts` (`CSS_BLUR_PER_GBLUR_SIGMA`, bỏ `Math.round`).
2. `editor.py` → `level_blur_filter`: `gblur` ở bước ảnh nhỏ đổi `steps=1` → `steps=3`. Nhánh `factor <= 1.0` (sigma nhỏ, chạy full size) cũng là `steps=1` → đổi luôn cho thống nhất.

Kỳ vọng: chi tiết P=12 giảm từ 0.15 → 0.065, frame thật khớp Gaussian ~7, MP4 che chữ giống preview.

Chi phí: `steps=3` ≈ 3× công gblur, nhưng chỉ chạy trên ảnh đã thu nhỏ (vd. `135×36` thay vì `632×170`) → phần thêm rất nhỏ so với encode. Cần đo lại thời gian render 1 video thật trước/sau.

Lưu ý `steps=6` sạch hơn nữa (0.035), nhưng `steps=3` đã khớp đường legacy và đủ gần Gaussian.

### Không đề xuất

| Phương án | Vì sao không |
|---|---|
| Nhân hệ số cho FE (đã làm rồi revert) | Chrome không sai; ép preview giống kernel rò chi tiết |
| Tăng sigma BE | Rộng hơn nhưng vẫn rò chi tiết; vùng mờ loang ra ngoài |
| Bỏ hẳn thu nhỏ, `gblur` full size | Chậm lại như trước tối ưu; không cần thiết vì lỗi ở `steps` |

---

### Chốt cuối (2026-10-29, sau cùng)

- BE giữ `steps=1`.
- `blurStrength` mặc định vùng mới **15 → 20** (FE: `BlurOverlay`, `MobileBlurPanel`, `StudioContext`; BE: `AUTO_BLUR_STRENGTH`). Fallback `|| 15` giữ nguyên.
- FE bắt chước render bằng cách đơn giản nhất: lớp mờ trong cùng `opacity = BLUR_TOP_LAYER_OPACITY = 0.85` (`studioBlur.ts`, 1 dòng style trong `StudioVideoPlayer`). Lộ ra 15% lớp mờ nhẹ bên dưới ≈ phần chi tiết mà `gblur steps=1` để lọt.
- Fit trên 4 frame × strength 10/15/20/32 so với output BE: sai số **3.06** (FE gốc 6.07; chỉ giảm độ mờ theo tỉ lệ: 4.97; bản 2 lớp Gaussian phức tạp: 2.45 — đã bỏ vì khó hiểu).

### (Đã bỏ) Thử: giữ BE `steps=1`, sửa FE bắt chước BE

Đo render thật (project 174, 6.5 phút, 720p): `steps=3` chỉ thêm ~1.6s phần blur (~3%), nhưng user chốt **không đổi thời gian render** → BE giữ nguyên.

FE: kernel BE có cùng hình dạng ở mọi sigma (đo sigma 2→20), nên vẽ lớp trong cùng thành **2 lớp Gaussian**:
`41% × Gaussian(0.52σ) + 59% × Gaussian(1.26σ)` — lớp nhẹ opacity 1, lớp mạnh `opacity 0.59` đè lên.

- Hằng số `RENDER_BLUR_SHARP_SIGMA / RENDER_BLUR_WIDE_SIGMA / RENDER_BLUR_WIDE_SHARE` trong `studioBlur.ts`; `previewBlurLevels` trả 3 lớp (thêm field `opacity`); `StudioVideoPlayer` gắn `opacity`.
- Fit trực tiếp trên frame thật (4 frame × strength 10/15/32) so với output BE: sai số trung bình **2.45** (Gaussian thuần như FE cũ: 5.44). Fit theo sọc sin lần đầu (0.38/0.38/1.18) để lọt nét mảnh quá nhiều → bỏ.
- Nếu sau này BE đổi `steps`, `BLUR_FULL_SIZE_SIGMA` hay cách thu nhỏ → phải fit lại 3 hằng số này.

## 6. Cách kiểm tra

1. **Cạnh thuần**: ảnh đen/trắng 1 cạnh, chạy qua `_append_blur_regions` → sigma ≈ 7 (strength 15, cao 480).
2. **Sọc sin**: P=12/16/20/24 qua `level_blur_filter(7, 632, 170)` → biên độ gần cột `steps=3` ở bảng 3.2.
3. **Frame thật**: frame gốc → BE graph → so khớp Gaussian, sai số ~1 (không phải ~3.5).
4. Render lại 184 với strength 15, nhìn chữ ở giây 5: phải nhoè như Studio.

---

## 7. Note cũ đã lỗi thời (chỉ báo, chưa sửa)

- `experience/blur.md` mục 2: nói FE/BE phủ thêm lớp đen 25%. Code hiện tại không còn.
- `experience/blur.md` mục 2: "CSS `blur()` và `gblur` không bit-exact. So bằng mắt" — thực ra lệch là do `steps=1`, đo được.
