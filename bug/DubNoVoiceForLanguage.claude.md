# Ngôn ngữ không có giọng mà nút "Tạo lồng tiếng" vẫn sáng

> Trạng thái: **đã sửa FE, chỉ khoá nút, BE không chặn** (2026-10-30).
> Đã sửa: nút Tạo lồng tiếng desktop (`StudioDubConfig`) + mobile (`MobileDubControls`),
> nút "Thêm video" ở modal Thêm video khi bật lồng tiếng (`StudioVoicePicker` báo
> `onNoVoicesChange` → `AddSourceModal` khoá submit). Key i18n `studio.dub.noVoicesForLanguage`.
> Không xoá giọng đã chọn. Đợt 2 (sau test Chrome): khoá nút phụ ở chế độ nhiều giọng,
> lỗi tải giọng có câu dễ hiểu + nút Thử lại, modal nhân vật báo đúng khi rỗng. Xem cuối file.

## Hiện tượng

Ở Studio, chọn một ngôn ngữ mà nhà cung cấp TTS đang chọn không có giọng nào
(VD Lào với Phổ Biến/Vbee, hoặc ngôn ngữ hiếm với 4kstudio). Ô giọng hiện trống,
nhưng nút **Tạo lồng tiếng** vẫn bấm được. Bấm thì bị lỗi.

## Vì sao danh sách giọng trống được

Cả 5 provider đang có trên picker đều **lọc giọng theo ngôn ngữ ở phía hãng**,
ngôn ngữ nào hãng không có thì trả `[]` (không báo lỗi):

| Picker (id công khai) | Hãng | Lọc ở đâu |
|---|---|---|
| `standard` (Phổ Biến) | vbee | `vbee.py` `list_voices` → `languageCode` gửi lên Vbee |
| `community` (Cộng Đồng) | vbee_community | chỉ có `vi`; ngôn ngữ khác rơi về kho stock của Vbee → vẫn có thể rỗng |
| `4kstudio` | vibi | `vibi.py` `_capcut_voices` → `language` gửi lên CapCut |
| `economy` / `vip` | google_economy / google_vip | `google_cloud.py` → `languageCode` theo `_GOOGLE_LOCALES` |

`/api/tts/voices` (`backend/app/api/projects.py:135`) chỉ chuyển tiếp kết quả này,
nên FE nhận mảng rỗng là chuyện bình thường, không phải lỗi mạng.

## Lỗi nằm ở đâu (FE)

File: `frontend/src/features/studio/StudioDubConfig.tsx`
(bản mobile `mobile/MobileDubControls.tsx` copy y logic, bị y như vậy).

1. **Giọng cũ không bị xoá khi danh sách rỗng** — dòng 365:

   ```ts
   useEffect(() => {
     if (availableVoices.length === 0) return   // ← thoát luôn, giữ nguyên `voice` cũ
     ...
   ```

   Đổi ngôn ngữ từ `vi` sang ngôn ngữ không có giọng → `voices = []` nhưng state
   `voice` vẫn là giọng tiếng Việt cũ (VD `vi-VN-Standard-A`).

2. **Nút không xét danh sách giọng** — dòng 398:

   ```ts
   disabled={!canGenerate || controlsDisabled || generateBusy || !quotesReady}
   ```

   Không có điều kiện "đang tải giọng" hay "không có giọng nào". Mobile: dòng 364, giống hệt.

3. **Báo giá vẫn chạy và trả `ready`** — `ttsQuoteParams` (dòng ~166) gửi `voice`
   cũ lên quote. Quote tính tiền theo ký tự/task, không kiểm tra giọng có thuộc
   ngôn ngữ không → `quotesReady = true` → nút sáng.

4. `VoiceSelectDropdown` tự khoá khi `voices.length === 0` (dòng 70) nên ô chọn
   giọng trông "trống/xám", nhưng nút Tạo ở ngoài thì không biết chuyện đó.

## BE cũng không chặn

`backend/app/models/schemas.py:208` chỉ kiểm tra `voice` là chuỗi không rỗng ≤ 200 ký tự.
Không có chỗ nào so `voice` với `language` / catalog của provider. Nên request
đi tới worker với cặp (ngôn ngữ X, giọng tiếng Việt) → hãng trả lỗi
(Google: voice không khớp languageCode; Vbee/CapCut: giọng không đọc được ngôn ngữ đó)
→ operation `failed`. Tiền đã giữ chỗ thì được nhả lại, nhưng user mất một lượt
và thấy thông báo lỗi khó hiểu.

## Chế độ nhiều giọng (multi)

Đỡ hơn nhưng vẫn lọt:

- `useCastCatalog` (`StudioCastParts.tsx:116`) có cờ `loaded`, nút bị khoá trong
  lúc tải (`generateBusy={isMultiVoice && !castVoicesLoaded}`, `Studio.tsx:3637`).
- Tải xong mà rỗng thì `castReadiness` (`dubVoices.ts`) cố tình **không** báo
  `voice_unavailable` khi catalog rỗng ("empty catalog cannot call a voice unavailable"),
  và các câu rơi về giọng mặc định `dubVoice` — cũng là giọng cũ của ngôn ngữ khác.
  → Nút vẫn sáng, lỗi y như chế độ 1 giọng.

## Hướng sửa đề xuất (chưa làm)

Nhỏ nhất, chỉ FE, 2 file desktop + mobile:

1. Tính `noVoices = !isLoadingVoices && availableVoices.length === 0`.
2. Thêm vào điều kiện disabled của nút: `|| isLoadingVoices || noVoices`
   (multi: dùng `castVoicesLoaded && castVoices.length === 0`).
3. Khi `noVoices`, hiện dòng chữ thay cho hint mặc định, VD
   "Nhà cung cấp này chưa có giọng cho {ngôn ngữ} — chọn nhà cung cấp khác".
   Cần thêm 1 key i18n (vi/en).
4. Không gọi quote khi `noVoices` (thêm vào guard của effect `requestStudioQuote('tts', …)`),
   để khỏi hiện giá cho một lượt không chạy được.

Tuỳ chọn thêm, cần chốt:

- Có xoá `voice` về rỗng khi danh sách rỗng không? Xoá thì gọn nhưng làm mất giọng
  user đã chọn khi họ chỉ lỡ bấm qua ngôn ngữ khác rồi quay lại. Chỉ khoá nút thì đủ.
- BE có nên chặn (so voice với `list_voices`) không? Tốn 1 lần gọi API hãng mỗi
  lượt tạo; đề xuất **không**, FE khoá là đủ.
- Chuỗi automation chạy ở backend (BE-511) với profile cũng có thể gặp cặp
  ngôn ngữ/giọng lệch — ngoài phạm vi bug này, chỉ ghi lại.

## Test nên có khi sửa

- `StudioDubConfig.test.tsx`: mock `listTtsVoices` trả `[]` → nút Tạo `disabled`
  và hiện dòng báo không có giọng.
- Mock trả `[]` rồi đổi lại ngôn ngữ có giọng → nút sáng lại.
- Bản mobile tương tự.

## Đợt 2 — test Chrome 2026-10-30 (project 189, tài khoản Admin)

Số giọng thật theo API: Lào = 0 ở mọi nhà cung cấp; Phổ Biến/Cộng Đồng không có ja/ko/th/hi/fr…

Đã qua (desktop + mobile qua iframe 390px + modal Thêm video):
- ngôn ngữ có giọng → nút sáng, có báo giá; Lào → khoá + cảnh báo, không gọi báo giá TTS
- quay lại ngôn ngữ cũ → sáng lại, giữ giọng cũ (Lorenzo)
- đang tải (API chậm 4–8s) → khoá, không hiện cảnh báo nhầm; đổi nhà cung cấp liên tục → không lệch
- modal Thêm video: Lào → khoá submit + cảnh báo; bỏ tích lồng tiếng / tắt transcript → mở; Hindi → mở, tự chọn giọng

Lỗi tìm ra và đã sửa:
1. Nhiều giọng: nút tạo lại 1 câu / rút gọn / banner "Tạo lại giọng N câu" vẫn bấm được, báo giá
   `lang=lo` + `voice=it-IT-Chirp3-HD-Achird`. Sửa: `castNoVoices` trong `Studio.tsx` →
   `ttsDone` và `useRevoiceRetry.enabled`.
2. Lỗi tải giọng: hiện chữ thô "Failed to fetch", nằm khuất dưới khung cuộn, không có cách thử lại.
   Sửa: câu tiếng Việt ở đầu panel + nút Thử lại (`voicesReload`) ở StudioDubConfig,
   MobileDubControls, StudioVoicePicker. Key `voicesLoadFailed`, `retryLoadVoices`.
3. Modal nhân vật: danh sách rỗng ghi "Không tìm thấy giọng phù hợp" (câu của ô tìm kiếm).
   Sửa: `StudioCastVoiceTab` nhận `loading`, rỗng thì báo `noVoicesForLanguage`.

Chưa sửa (nhỏ):
- Footer modal nhân vật vẫn ghi giọng mặc định bằng id thô của ngôn ngữ cũ khi catalog rỗng.
- Modal Thêm video: nút khoá nhưng lý do nằm ở trên, phải cuộn mới thấy.
- Khoảng ~1 frame ngay sau khi đổi provider (trước khi effect chạy) nút chưa khoá — người bấm không kịp.
