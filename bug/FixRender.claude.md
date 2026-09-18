claude --resume 8dfbed26-da7d-4e2a-b770-d4ce1080ffa8
# FixRender — Sửa lỗi kẹt Render khi Separate failed & Lỗi kẹt Quote không tạo được Separate mới

> Trạng thái: **APPROVED** — Root cause đã verify trên code, 4 điểm phản biện đã chốt, đang triển khai.

---

## 1. Tóm tắt vấn đề (Root Cause)

Người dùng gặp tình trạng: **Dịch (Translate) đã xong**, **Lồng tiếng (TTS) đã xong**, nhưng chỉ vì **Tách nhạc nền (Separate) bị `failed`** mà nút **Xuất video (Export/Render)** bị khóa cứng, không thể xuất được video.

Khi bấm "Tạo lại lồng tiếng", hệ thống **chỉ tạo lại TTS (mất thêm tiền TTS) nhưng KHÔNG hề tạo lại node Separate**, dẫn đến việc vừa mất tiền oan vừa không thoát được lỗi.

### Tại sao lại xảy ra hiện tượng này?

Qua trace code thực tế, có **2 vấn đề độc lập đan xen nhau**:

#### A. Điều kiện Render bị khóa ở thế "Ngõ cụt" (Dead-end)
* Tại `frontend/src/pages/Studio.tsx:842` (`canRenderFull`):
  ```typescript
  const canRenderFull =
    !isAnyOperationRunning &&
    subtitleInputReady &&              // translate done + có artifact
    translatedSegments.length > 0 &&
    videoMetadata !== null &&
    (!dubRequested || mixedAudioReady);
  ```
* Khi TTS đã từng chạy xong (`ttsOperation?.status === 'done'`) → `dubRequested` thành `true` vĩnh viễn (`dubBootstrap.ts:52`).
* Khi `dubRequested = true`, Render bắt buộc `mixedAudioReady = true` (`Studio.tsx:643`):
  ```typescript
  const mixedAudioReady =
    dubSegments.length > 0 &&
    !dubSegments.some((s) => s.status === "stale") &&
    ttsOperation?.status === "done" && Boolean(ttsOperation.artifact) &&
    separateOperation?.status === "done" && Boolean(separateOperation.artifact);
  ```
* **Điểm chết:** `separateOperation` bị `failed` (không có artifact) → `mixedAudioReady = false` → Nút Export bị disable. Cả Backend (`studio_operations.py:555-565`) cũng chặn: Render có voice thì bắt buộc phải có `separate_operation_id` thành công để mix nhạc nền.

#### B. Lỗi kẹt Quote: Bấm "Tạo lại lồng tiếng" KHÔNG tạo được Separate mới
* `separate` là node duy nhất không có nút chạy độc lập, mà được bắn kèm trong `runDubGeneration` (`Studio.tsx:1485`).
* Trong `StudioContext.tsx:720` (`startBillableStudioOperation`):
  ```typescript
  const quoteId = stored.quote.quote_id
  try {
    return await startStudioOperation(buildBody(quoteId))  // Chạy xong KHÔNG reset quote!
  } catch (err) { ... }
  ```
  Sau khi tiêu `quoteId` (ví dụ `3114`), quote này **không được đánh dấu là `stale`**.
* Trong khi đó, input key của `separate` là `{projectId, node}` (builder: `studioQuoteInputKey.ts:29`; chỗ gọi: `StudioDubConfig.tsx:117`) — **không có thành phần nào thay đổi**, nên đứng yên suốt vòng đời dự án.
* Đây không phải bug riêng của `separate`. `StudioBillingKey` có **7 key** (`whisper | tts | ttsTarget | render | translate | subtitle | separate`); mọi key có input hằng số đều one-shot. `render` thoát được chỉ vì `StudioExportModal.tsx:175` request **vô điều kiện**, không short-circuit trên `status === 'ready'`.
* Tại `StudioDubConfig.tsx:189-196`:
  ```typescript
  if (
    separateQuote.quotedInputKey === separateInputKey &&
    (separateQuote.status === 'ready' || separateQuote.status === 'insufficient')
  ) {
    return; // Luôn trúng -> Không bao giờ xin quote mới!
  }
  ```
* **Khi user bấm "Tạo lại lồng tiếng":**
  1. TTS có text/provider mới → xin quote mới → chạy được và **bị trừ tiền TTS lần 2** (ví dụ quote `3318`).
  2. Đến lượt `separate` → gửi lại quote cũ `3114` đã dùng → Backend ném lỗi `quote_already_used` (`billing_pricing.py:318`).
  3. Lỗi bị catch lại trong `generateDub` → **không có node separate mới nào được tạo ra**!
  4. Người dùng mất tiền nhưng Separate vẫn failed, Render vẫn bị khóa.

---

## 2. Giải pháp (Kế hoạch triển khai theo /ponytail)

Tối giản, giải quyết đúng gốc rễ, không thêm boilerplate hay sửa contract backend:

### Bước 1: Fix lỗi kẹt Quote tại chokepoint (`StudioContext.tsx`)
* **Hành động:** Trong `startBillableStudioOperation`, ngay sau khi `startStudioOperation` thành công, gọi `markStudioQuoteStale(key)`.
* **Hiệu quả:** Quote đã tiêu chuyển sang `stale`, effect re-quote tự lấy `quote_id` mới cho lần sau. 1 dòng, bảo vệ cả 7 billing key.
* **BẮT BUỘC success-path, KHÔNG được chuyển thành `finally`:** nhánh `catch` ở `StudioContext.tsx:727` vừa patch `status: 'insufficient'` kèm required/available/shortfall. `markStudioQuoteStale` trong `finally` sẽ đè nó thành `stale`, mất sạch thông tin thiếu bao nhiêu credit. Ghi chú này phải nằm ngay cạnh dòng code.
* **Đã verify không gây loop / không kẹt nút:**
  - Các effect `requestStudioQuote` khác (`StudioInspector.tsx:134/166`, `StudioExportModal.tsx:175`, `StudioDialoguePanel.tsx:133`) **không có `quote.status` trong deps** → markStale không retrigger; chúng refire khi gate lật (`running` → false).
  - Chỉ tts/separate trong DubConfig có `status` trong deps, và short-circuit ở `ready` → stale → request 1 lần → ready → dừng.
  - `subtitle` không có call site `requestStudioQuote` nào → luôn `idle`, mà `markStudioQuoteStale` no-op trên `idle` (`StudioContext.tsx:618`).
  - `stale` chỉ làm `studioQuoteCtaSuffix` trả `null` (`StudioQuoteSummary.tsx:23`) + nút disable tới khi quote mới về. Không đẻ banner lạ.

### Bước 2: Tách `startSeparate()` thành hàm độc lập (`Studio.tsx`)
* **Hành động:**
  * Rút đoạn gọi `startBillableStudioOperation('separate', ...)` tại `Studio.tsx:1485-1493` thành hàm `startSeparate()`.
  * Dùng lại `startSeparate()` bên trong `runDubGeneration`.
  * Truyền callback `onRetrySeparate={startSeparate}` xuống `StudioDubConfig` và `MobileDubControls`.

### Bước 3: Thêm nút "Tách nhạc nền" khi Separate failed (`StudioDubConfig.tsx` & `MobileDubControls.tsx`)
* **Hành động:**
  * Khi `separateOperation?.status === 'failed'`:
    + **KHÔNG in `separateOperation.error_message`.** Giá trị thật hiện là rác: `"
  0%|          | 0.0/801.45 [00:00<?, ?seconds/s]"`. Nguyên nhân: `audio_separator.py:91` lấy 8 dòng cuối stderr, mà `str.splitlines()` của Python split cả trên `
` nên mỗi lần tqdm redraw thành một "dòng", đẩy traceback thật ra ngoài cửa sổ. Dùng message i18n cố định `studio.separateFailed`.
    + Nút **"Thử lại tách nhạc"** (`studio.retrySeparate`) → chạy lại riêng node `separate` với quote mới.
    + `<ReservationReleaseNotice match={{ studioOperationId: separateOperation.id }} />` — giống block của TTS, để user thấy credit đã được hoàn khi separate fail.
  * Nút disable khi đang bay hoặc khi quote separate chưa `ready` (`isStudioQuoteActionEnabled`).
  * **Lợi ích:** User không cần bấm "Tạo lại lồng tiếng" → **không mất oan tiền TTS lần 2**.

### Bước 4: Thêm i18n (`vi.json`, `en.json`)
* Thêm 2 key dịch hiển thị cho nút retry separate và thông báo lỗi.

---

## 3. Danh sách file cần sửa

| STT | File | Nội dung thay đổi |
|---|---|---|
| 1 | `frontend/src/features/studio/StudioContext.tsx` | Gọi `markStudioQuoteStale(key)` sau khi start operation thành công (1 dòng). |
| 2 | `frontend/src/pages/Studio.tsx` | Tách hàm `startSeparate()`, dùng lại ở `generateDub` + `generateSingleDub`, truyền `onRetrySeparate` / `retryingSeparate` xuống panel Dub. |
| 2b | `frontend/src/features/studio/mobile/MobileTranslateDubPanel.tsx` | Thread 2 prop retry xuống `MobileDubControls`. |
| 3 | `frontend/src/features/studio/StudioDubConfig.tsx` | Hiển thị nút "Tách nhạc nền" khi `separateOperation?.status === 'failed'`. |
| 4 | `frontend/src/features/studio/MobileDubControls.tsx` | Đồng bộ hiển thị nút retry cho giao diện mobile. |
| 5 | `frontend/src/i18n/locales/{vi,en}.json` | Thêm nhãn i18n cho nút retry separate. |

---

## 4. Kế hoạch kiểm thử (Verification Plan)

1. **Unit Test Quote Lifecycle — phải viết ở `StudioContext.credit-usage.test.tsx`:**
   * **Không** viết ở `Studio.ttsGenerate.test.tsx`: file đó **mock đứt** `startBillableStudioOperation` (~dòng 420), nên bug quote hoàn toàn vô hình ở tầng đó.
   * Harness có sẵn tại `StudioContext.credit-usage.test.tsx:341` (`'executes the displayed quote_id with zero quote requests on click'`) — copy rồi mở rộng.
   * Assert: sau dispatch thành công → `studioQuotes.<key>.status === 'stale'`; dispatch lần 2 cùng input key → trả `null`, **không** gọi `createStudioOperation` lần nữa với quote_id cũ.
   * Assert `insufficient` vẫn sống: `can_afford: false` → status `'insufficient'` (chứng minh markStale không nằm ở `finally`).
2. **Component Test Dub Retry:**
   * Test `StudioDubConfig` khi `separateOperation.status === 'failed'`: nút retry xuất hiện, click gọi đúng `onRetrySeparate`, **không** kích hoạt TTS, và **không** render `error_message`.
3. **End-to-End Flow:**
   * Giả lập Separate failed trong Studio.
   * Bấm nút "Tách nhạc nền" → Node separate mới được tạo (quote_id mới).
   * Separate chuyển sang `done` → `mixedAudioReady` thành `true` → Nút Export/Render sáng lên và xuất video bình thường.
