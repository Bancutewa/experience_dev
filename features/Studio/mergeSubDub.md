# Gộp tab "Dịch" + "Lồng tiếng" thành một tab duy nhất

> Trạng thái: **ĐÃ TRIỂN KHAI** (chưa commit — xem `git diff`). Phạm vi: Frontend-only.
> Backend, worker `run_translate`/`run_tts`, 2 file `translate.json` + `tts_manifest.json`
> không đụng.

## Đã làm (5 bước)

| Bước | Nội dung | File |
|---|---|---|
| 1 | `DialogueRow` + `useDialogueRows` (join thuần, memo) + test | `dialogueRows.ts`, `dialogueRows.test.ts` |
| 2 | `StudioDialoguePanel` (Gốc + ô Dịch chung + dải lồng tiếng, **không ô text dub**) + test; thay `StudioTranslateSegmentsTable` trong tab `translate` | `StudioDialoguePanel.tsx`, `.test.tsx`, `Studio.tsx` |
| 3 | §4.6 showstopper: `generateDub` → `createDubSegments(fromTranslate)`; `generateSingleDub` → `.map` chỉ dòng target; automation bỏ `mergePreservedDubEdits`; **xoá hàm** `mergePreservedDubEdits` | `Studio.tsx`, `studioSegmentStore.ts`, `Studio.ttsGenerate.test.tsx` |
| 4 | `StudioTool` bỏ `'dub'`; rail bỏ tab, nhãn "Dịch & Lồng tiếng"; `StudioInspector` bỏ nhánh dub; `StudioDubConfig` (cấu hình giọng + nút Generate + quote tts/separate + audio mixer) render trong tab `translate`; `StudioTimelineEditor` 3 guard (`isDialogueTab`, `targetVoice`/`targetSubtitle`, split subtitle-first); `StudioExportModal` chặn khi `needsRevoice` | nhiều |
| 5 | Xoá `StudioDubPanel.tsx` + `.quote.test.tsx` + `StudioTranslateSegmentsTable.tsx`; sửa `vi.mock` trong 4 test page; `StudioDubConfig.test.tsx`; build xanh | — |

**Kiểm tra:** `tsc -b` sạch, `vite build` sạch, `oxlint` 0 error (1 warning
`exhaustive-deps` cố ý, y hệt `StudioDubPanel` cũ). Test: 658/660 pass (2 fail
`seoCrawlFiles` là pre-existing, không liên quan). **Smoke test tay trên project 47**
(claude-in-chrome): tab gộp render OK; sửa Dịch → phụ đề đổi + `needsRevoice` + banner +1;
reload giữ nguyên; export bị chặn khi có `needsRevoice`; regen 1 câu (2 bước) + regen toàn
bộ đều clear cảnh báo; export mở lại sau khi clear. ✅

## 2 bug phát hiện & sửa khi smoke test

1. **Regen 1 câu chết hẳn.** `startBillableStudioOperation("ttsTarget", …)` cần quote
   `ttsTarget` đã `ready` sẵn (đọc `studioQuotesRef.current`), nhưng tôi đã bỏ effect xin
   quote đó ⇒ click nút "Tạo lại câu" no-op im lặng.
   **Fix:** bê flow 2 bước vào `StudioDialoguePanel` — click 1 = target + `requestStudioQuote('ttsTarget', {…, target_segment_ids:[id]})`; nút đổi thành
   "… · N credit"; click 2 (khi quote ready) = dispatch. Cần props `dubSegments` +
   `dubProvider` để dựng payload khớp `generateSingleDub`.
2. **`needsRevoice` không bao giờ tắt sau regen.** Hydrate-after-TTS (`Studio.tsx`) giữ
   `text: segment.text` thay vì lấy text đã tổng hợp từ manifest ⇒ `dub.text` không đổi ⇒
   so với `translatedText` vẫn lệch mãi.
   **Fix:** hydrate lấy `item.text` từ `ttsResult.segments` (`text: item.text ?? segment.text`),
   và `alreadyFromManifest` / `changed` bổ sung so text.

## UX fix sau smoke: segmented control cho cấu hình

**Vấn đề:** khối "DỊCH" + "GIỌNG ĐỌC" xếp chồng dọc chiếm ~60% chiều cao sidebar → bảng câu
thoại bị bóp còn khe nhỏ.

**Fix:** thêm state `configMode: 'translate' | 'dub'` (`Studio.tsx`, mặc định `translate`).
`StudioInspector` block `translate` render 1 **segmented pill** `[ Dịch | Lồng tiếng ]` ở
trên cùng; chỉ hiện cấu hình translate khi `configMode === 'translate'`. `StudioDubConfig`
chỉ render khi `configMode === 'dub'` (bỏ `border-t` + heading thừa). Bỏ banner
"Dịch hoàn tất" (redundant với bảng ngay bên dưới). Kết quả: config ~215–290px thay vì
~470px; bảng có thêm ~250px, xem được 2–3 dòng cùng lúc. Smoke test lại: ✅ cả 2 segment.

Test: mock `StudioInspector` trong `Studio.ttsGenerate.test.tsx` tự set `configMode='dub'`
qua `useEffect` để `StudioDubConfig` mount.

**Lag khi toggle 2 segment → fix:** conditional-render `StudioDubConfig` khiến nó
unmount/remount mỗi lần đổi segment → fetch lại `tts/providers` + `tts/voices` (2 network
round-trip = lag). Sửa: giữ **mounted, ẩn bằng `hidden`** thay vì bỏ render — cả
`StudioDubConfig` (wrap `<div hidden={configMode !== "dub"}>` trong `Studio.tsx`) lẫn block
translate của `StudioInspector`. Verify qua network: 3 lần toggle → **0** request `/api/tts/*`.
Nút "Đặt lại lồng tiếng" đã gỡ khỏi `StudioDubConfig` (theo yêu cầu — trong thiết kế gộp
nó chỉ còn reset speed, gần vô dụng).

**Nút không đồng nhất + bảng "thụt lên thụt xuống" → fix:**
- **Nút**: "Dịch lại" và "Tạo giọng đọc" giờ dùng chung công thức với nút "Tạo lại" của tab
  Lời thoại: `btn h-8 text-[12px] font-bold` + `btn-soft` khi đã có kết quả (thay vì `h-9
  text-xs font-semibold rounded-lg shadow-sm` luôn `btn-primary`). "Bộ trộn âm thanh" cũng
  đưa về `h-8`.
- **Lệch margin + jump**: `StudioDialoguePanel` bỏ scroll riêng (`h-full flex-1
  overflow-y-auto pr-2`) → chạy theo dòng trong **1 scroll container chung** với khối cấu
  hình. Kết quả: bảng thẳng lề với select phía trên (không còn gutter `pr-2`), 1 scrollbar,
  toggle segment chỉ reflow mượt. Thanh segmented pill `sticky top-0`.

**Vòng 2 (2 tab vẫn lệch):** nút action ở "Lồng tiếng" nằm **dưới** config còn "Dịch" nằm
**trên** → khác vị trí + bảng nhảy. Fix:
- `StudioDubConfig`: chuyển nút "Tạo giọng đọc" lên **trên cùng** (ngay dưới pill, cùng vị
  trí "Dịch lại"); "Bộ trộn âm thanh" thu thành icon `[⚙]` cạnh nút chính; bỏ dòng status
  "Lồng tiếng sẵn sàng." (đã có `btn-soft` báo trạng thái); gộp Ngôn ngữ + Nhà cung cấp 1
  hàng, Giọng 1 hàng.
- Cả 2 segment giờ = pill(sticky) + 1 hàng nút + 2 hàng field ⇒ `#1` của bảng chênh
  ~10px giữa 2 tab (trước ~55–80px), gần như không nhảy.

**Vòng 3 (chốt):**
- **Margin nút**: "Dịch lại", "Tạo giọng đọc", đều là `btn w-full ...` phẳng, cùng
  `left/right/width` (đo: 1076→1471, 395px cả 3). Bỏ layout `[flex-1][⚙]` gây lệch mép.
- **Bảng luôn 1 vị trí (0px jump)**: cả 2 khối cấu hình (`StudioInspector` block translate +
  `StudioDubConfig` root) đặt `h-[12rem]` **cố định** + `overflow-y-auto` → khối config luôn
  cao 192px bất kể segment. `<div hidden={configMode!=='dub'}>` wrap `StudioDubConfig` thêm
  `mt-2` để bù đúng 8px `gap-2` mà nhánh translate có → `#1` đo **393px ở MỌI mode**. Dư
  ~28px khoảng trắng dưới config (đối xứng 2 bên) — giá của "luôn cùng vị trí".
- **"Bộ trộn âm thanh"** → nút icon `[⚙]` 32×32 nằm cạnh nút "Tạo lại lồng tiếng" (`flex`
  row: nút chính `flex-1` + `[⚙] shrink-0`). Không tốn thêm hàng ⇒ config vẫn khớp `h-[12rem]`,
  bảng vẫn 0px jump (đo `#1` = 393px ở mọi mode).

**Vòng 4 — regen giọng per-line luôn khả dụng:** trước đây nút "Tạo lại câu" chỉ hiện khi
`needsRevoice` (text đổi). Đổi `speedRatio` KHÔNG làm `needsRevoice` (speed là time-stretch
lúc render, không cần synth lại) ⇒ user không có cách regen 1 câu nếu chỉ đổi tốc độ / muốn
lấy take mới. Fix: mỗi dòng có dub luôn hiện nút **"Tạo lại giọng"** ở dải điều khiển (cạnh
tên file wav), không phụ thuộc `needsRevoice`. 2 bước: click → xin quote `ttsTarget` → nút
đổi "Xác nhận tạo lại · N credit" + `✕`. Khi `needsRevoice` thì nút tô vàng + thêm dòng
thông báo "Đã đổi bản dịch — cần tạo lại giọng" phía trên. i18n mới:
`studio.dialogue.regenVoice` / `regenVoiceConfirm`.
- **Icon dropdown Giọng**: `VoiceSelectDropdown` đổi `▼` (ký tự tam giác) → SVG chevron
  `m6 9 6 6 6-6` giống `AppSelect`.

## Vòng 5 — "dub không đúng với sub" khi thêm/xoá segment

Kiểm tra `translate.json` + `tts_manifest.json` của project 50: **khớp hoàn toàn** (75=75
đoạn, id trùng kể cả gap 21–28/35/37, text + timing khớp). ⇒ state đã lưu không hỏng; bug
là transient lúc edit, tự khỏi sau khi gen lại giọng. 2 nguyên nhân:

1. **2 nút thùng rác / dòng**, cùng tooltip "Xóa đoạn": nút header xoá cả đoạn (sub+dub),
   nút ở dải lồng tiếng chỉ xoá **giọng** → bấm nhầm nút dưới = sub còn, dub mất. **Fix:**
   gỡ nút thùng rác ở dải lồng tiếng (+ prop `onDeleteDub` + handler `deleteDubSegment`).
   Trong mô hình gộp, giọng bám theo dòng — không xoá riêng.
2. **Race persist:** `onDeleteRow` gọi `flushDubSegments()` ngay (ghi `tts_manifest.json`
   tức thì) trong khi `translate.json` đợi hết debounce 3s ⇒ cửa sổ 3s đĩa có ít dub hơn
   translate; đóng tab trong lúc đó = mismatch trên đĩa. **Fix:** bỏ `flushDubSegments()` eager
   — cả 2 dùng chung debounce 3s (`DUB_PERSIST_DEBOUNCE_MS == SUBTITLE_PERSIST_DEBOUNCE_MS ==
   3000`), persist cùng nhau.

3. **Voiceover artifact lỗi thời sau xoá:** render tự dựng lại `voiceover.wav` từ danh sách
   dub hiện tại (`run_build_custom_voiceover`) nên MP4 xuất ra ĐÚNG — nhưng file
   `voiceover.wav` cũ trong tts op / ZIP export vẫn còn đoạn đã xoá cho tới khi bấm "Tạo
   giọng đọc". **Fix (trigger):** cờ `dubSetChanged` = so id-set của `dubSegments` với
   `ttsResult.segments` (manifest lần gen gần nhất). Khác ⇒ banner vàng trong
   `StudioDialoguePanel`: "Đã thêm/xoá câu thoại từ lần tạo giọng — bấm Tạo giọng đọc để
   đồng bộ". Không chặn export (render vẫn đúng). i18n: `studio.dialogue.dubSetChanged`.

## Vòng 6 — banner `dubSetChanged` giữ ở đầu bảng

Thử dời banner lên khu cấu hình (sticky trong `StudioInspector`, rồi vào 2 div config
`h-[12rem]`) để user không phải cuộn — đều không ưng. **Chốt:** revert hết, banner về vị trí
cũ ở đầu `<section>` của `StudioDialoguePanel` (ngay trước banner `needsRevoice`). Prop
`dubSetChanged` chỉ còn ở `StudioDialoguePanel`; `StudioInspector` + `StudioDubConfig` sạch.
`dubSetChangedSinceGen` (useMemo trong `Studio.tsx`) giữ nguyên, truyền thẳng cho panel.

## Vòng 7 — nút thêm đoạn ở đầu video

Lúc merge, `StudioDialoguePanel` chỉ port nút "+" chèn-sau-dòng + chèn-cuối, **sót** nút
chèn ở đầu (khoảng chết `0 → segment #1`) — `StudioSegmentsTable` (tab Bản ghi) vẫn có.
Handler `onAddSegment` trong `Studio.tsx` đã sẵn nhánh `afterId === -1` (tạo
`{start:0, end:min(1, first.start)}` rồi prepend). **Fix:** thêm nút "+" phía trên `rows[0]`
trong panel, hiện khi `rows[0].start >= 0.49`, gọi `onAddSegment(-1)` — đúng pattern
`StudioSegmentsTable.tsx:136`. +2 test (`StudioDialoguePanel.test.tsx`).

## Lệch so với plan (deferred, không blocking)

- **Timeline split: subtitle-first** trên tab gộp thay vì phân giải theo
  `action.effectId === VOICE_EFFECT_ID`. Split dub lẻ chỉ khi playhead không nằm trên
  subtitle nào. Đủ cho v1 (dub 1:1 với subtitle).
- `DUB_AUDIO_LAYER_ENABLED = false` toàn project ⇒ nút ▶ play per-row ẩn (giống panel cũ).
- **`dubSetChanged` chỉ sống trong phiên.** `ttsResult` (mốc "đã gen") đóng băng trong RAM,
  nhưng F5 hydrate lại từ `studio/{op_id}/tts_manifest.json` — file này bị `write_dub_segments`
  ghi đè mỗi lần persist edit/xoá ⇒ sau F5 id-set khớp, banner tắt. Chấp nhận tạm: cảnh báo
  soft, render vẫn đúng. Fix thật cần chạm BE (bản manifest per-op chỉ `run_tts` được ghi,
  hoặc lưu riêng `generated_segment_ids` / mtime `voiceover.wav`) — ngoài scope FE-only.
  `needsRevoice` (sửa text) KHÔNG dính lỗi này vì so `translate.json` ↔ `tts_manifest.json`,
  hai bản text độc lập cùng nằm trên đĩa.

---

> Phạm vi: **Frontend-only**. Backend, worker `run_translate`/`run_tts`, và 2 file
> `storage/projects/{id}/studio/translate.json` + `tts_manifest.json` **giữ nguyên**.

---

## 1. Mục tiêu

Vấn đề: người dùng bấm Dịch → bấm Lồng tiếng. Sau đó muốn đổi bản dịch thì phải sửa **hai
chỗ**: ô câu dịch (tab Dịch) *và* ô text lồng tiếng (tab Lồng tiếng). Rất lằng nhằng.

Giải pháp: **một ô text duy nhất** cho mỗi dòng — vừa là phụ đề, vừa là text đem đi lồng
tiếng. Bảng chỉ còn **2 cột**:

| Cột | Nội dung | Sửa trực tiếp |
|---|---|---|
| 1. Gốc | `original_text` (tiếng nguồn) | Không (read-only) |
| 2. Dịch | `translate.json.segments[].text` (fold `translatedOverrides`) — **dùng chung cho phụ đề + lồng tiếng** | Có |

Kèm dưới ô Dịch là **dải điều khiển lồng tiếng** (play thử, speed, badge fit, nút "Tạo lại
câu"), nhưng **không có ô text lồng tiếng riêng**.

### Luồng đồng bộ (mục đích chính của việc gộp)

1. Sửa ô **Dịch** → ghi `translate.json` (+ `translatedOverrides`).
2. Bấm **"Tạo giọng đọc"** (hoặc "Tạo lại câu") → TTS tổng hợp bằng đúng text đang có →
   `tts_manifest.text` được ghi = text dịch hiện tại.
3. Nếu sau đó sửa ô Dịch nữa → dòng đó **cảnh báo "cần tạo lại giọng"** (vì
   `tts_manifest.text` ≠ text dịch hiện tại). Người dùng bấm tạo lại → cảnh báo tắt.

**Không mục tiêu** (YAGNI): không đổi pipeline, không thêm endpoint, không file thứ 3 trên
đĩa; **không cho text lồng tiếng khác text phụ đề**; không gộp `subtitle` style vào đây;
không đụng timeline track; không đụng dub `start/end/speedRatio` (giữ là control riêng của
dải lồng tiếng như hiện tại).

---

## 2. Quyết định kiến trúc — vì sao FE-only

- `GET /projects/{id}/studio` (`_studio_document_response`, `projects_studio.py`) **đã** trả
  cùng một lượt: `translateSegments`, `dubSegments`, `translatedOverrides`, cùng mọi field
  lineage (`translateSourceOperationId`, `dubSourceOperationId`, `targetLanguage`,
  `dubProvider`, `dubVoice`, `dubLanguage`, `dubVoiceover`).
- Auto-save debounce cho **cả hai** mảng đã có và chạy độc lập trong `StudioContext`
  (`debouncedDubSegments` / `DUB_PERSIST_DEBOUNCE_MS`; nhánh persist `translatedResult`).
- Hàm sẵn có: `createDubSegments` (dựng dub array từ translate), `translatedTextAt`
  (lấy text dịch cuối cùng cho 1 id, đã fold `translatedOverrides`).

⇒ Việc còn lại thuần FE: một component + một hook `useMemo` join, gộp phần "Generate" của 2
tab, **cắt đường sửa `dub.text` trong UI**, và **xoá `mergePreservedDubEdits`** (§4.6).
Không chạm backend.

### Vì sao trước đây có `mergePreservedDubEdits` / `prev.text || next.text`

Cũ: 2 ô text riêng ở 2 tab. User sửa text bên tab Lồng tiếng cho ngắn lại để đọc kịp. Khi
dịch lại, phải giữ text-dub-user-gõ (`prev.text`) khỏi bị text dịch mới (`next.text`) đè.
Đó là toàn bộ lý do tồn tại của hàm đó.

Nay 1 ô text dùng chung ⇒ "text là text". Không còn text-dub riêng để bảo vệ ⇒ hàm này
**hết việc, xoá**. (Nó cũng không carry `speedRatio`/`start` — chỉ `text` + `start` +
`status`; xem §4.6 cho cách thay.)

### Điểm mấu chốt khiến đồng bộ tự hoạt động

- `dub.text` = "text đã **tổng hợp** ở lần TTS thành công gần nhất". Nó **chỉ** được cập nhật
  bởi hydrate-after-TTS (đọc từ `ttsResult` mà worker vừa ghi). UI **không bao giờ** gọi
  `updateDubSegment(id, {text})`, và **không** ghi đè `dub.text` trước khi TTS chạy xong
  (§4.6 — ghi đè sớm thì `needsRevoice` tắt trước khi audio mới tồn tại, TTS fail là mismatch
  bị nuốt im lặng).
- So `dub.text` với text dịch hiện tại → biết dòng nào cần gen lại. Tính runtime trong hook,
  **không persist** (cả 2 vế đã nằm trên đĩa: `tts_manifest.json` + `translate.json`, reload
  vẫn đúng).
- Seed lần đầu (`createDubSegments` + `translatedTextAt`) set `dub.text` = text dịch nhưng
  `status: 'draft'` (chưa audio) → hiện nút "Tạo giọng", chưa so text.

> ⚠️ **Backend đọc text từ mảng `dubSegments` FE gửi lên, KHÔNG từ `translate.json`**
> (`studio_operations.py::_dub_segments` → `run_tts` đọc `segment["text"]` verbatim). Do đó
> mỗi lần dispatch TTS, FE **phải** nạp text dịch mới nhất vào mảng gửi đi — xem §4.6.

---

## 3. Thay đổi cấu trúc tab

### 3.1 `StudioTool` union (`StudioContextValue.ts`)

Hiện: `'transcript' | 'translate' | 'subtitles' | 'dub' | 'blur' | 'logo'`
Mới: `'transcript' | 'translate' | 'subtitles' | 'blur' | 'logo'` — gộp vào `'translate'`,
bỏ `'dub'`.

> Xoá `'dub'` khỏi type **trước** → `tsc` sẽ liệt kê mọi chỗ còn tham chiếu.

### 3.2 `StudioToolRail.tsx`

`toolTabs`: xoá dòng `{ key: 'dub', ... }`. Đổi nhãn dòng `translate` →
`t('studio.tools.translateDub')` ("Dịch & Lồng tiếng").

> Không có `?tool=` URL param (`selectedTool` là state nội bộ, khởi tạo `'transcript'`,
> `selectTool` chỉ là setter) → **không cần** alias deep-link.

### 3.3 Guard `selectedTool === 'dub'` → `'translate'`

**`pages/Studio.tsx`**
| Dòng (~) | Hiện tại | Xử lý |
|---|---|---|
| ~660 | seed dub: `if (selectedTool !== "dub") return` | → `!== "translate"` |
| ~1154 | automation dub step: `selectTool("dub")` | → `selectTool("translate")`. **Giữ nguyên** `step === "dub"` (đó là `automation_state.current_step` từ BE, không phải tab) |
| ~1414 | `isTranscript = selectedTool === "transcript"` trong `splitSegment` | giữ (nhánh else đã dùng `translatedSegments` — đúng) |
| ~1869 / ~1890 | nhánh `"dub"` trong handler timeline | → `"translate"` |
| ~2000 | `{selectedTool === "dub" ? <StudioDubPanel/> : null}` | gộp vào nhánh `"translate"` (xem §5.1) |
| ~2195 | `{selectedTool === "translate" && <StudioTranslateSegmentsTable/>}` | thay bằng `<StudioDialoguePanel/>` |
| ~834 / ~1804 / ~1814 / ~2045 | các guard `=== "transcript"` | không liên quan, giữ |

**`StudioInspector.tsx`**
- Block `if (selectedTool === 'translate')`: giữ, **bổ sung** khối cấu hình lồng tiếng (§5.2).
- `if (selectedTool === 'dub') return null`: xoá.
- 2 `useEffect` quote `translate`: giữ. Quote `tts`/`separate`: xem §5.4.

**`StudioTimelineEditor.tsx`** — 3 chỗ hardcode `'dub'` (KHÔNG "không đụng" như bản trước):
| Dòng (~) | Hiện tại | Xử lý |
|---|---|---|
| ~626 | `const isDubTab = selectedTool === 'dub'` (raise/highlight track Voice) | → `selectedTool === 'translate'` |
| ~676 | `if (selectedTool !== 'dub') return null` (tìm `targetVoice` để split) | tab gộp có **cả** track Voice lẫn Subtitle → không thể gate bằng tab. Phân giải theo **`action.effectId === VOICE_EFFECT_ID`**: click/split trên action Voice → nhắm dub; trên action Subtitle → nhắm translate |
| ~687 | `if (selectedTool === 'dub') return null` (tìm `targetSubtitle` để split) | tương tự — bỏ gate tab, gate bằng `effectId !== VOICE_EFFECT_ID` |

`dubIdAtPlayhead`, `voiceTimelineMeta` — tính vô điều kiện, không đụng.

---

## 4. Logic layer

### 4.1 Row model — `features/studio/dialogueRows.ts`

```ts
export interface DialogueRow {
  id: number                    // = translate segment id = index+1 từ BE. Khóa join + key React.
  start: number
  end: number
  originalText: string
  text: string                  // text dịch đã fold translatedOverrides — DÙNG CHUNG
  dub: {
    id: string                  // "dub_{id}"
    status: 'draft' | 'ready' | 'stale' | 'failed'
    needsRevoice: boolean       // status==='ready' && dub.text !== text → cảnh báo gen lại
    file?: string
    rawDuration?: number
    speedRatio: number
    slotEnd: number             // = start dòng kế tiếp (hoặc row.end nếu cuối)
    fitsSlot: boolean
    speech: ReturnType<typeof evaluateSegmentSpeechRate>
  } | null
}
```

Char-count để hiển thị (`text.length`, `origSpeed`, `transSpeed`) — component tự tính inline
như `StudioTranslateSegmentsTable` cũ, không nhét vào model.

### 4.2 Hook join — `useDialogueRows`

```ts
function useDialogueRows(args: {
  translatedSegments: StudioTranslateSegmentDto[]
  dubSegments: StudioDubSegment[]
  translatedOverrides: Record<number, string>
  ttsOperation: StudioOperationDto | null
}): DialogueRow[]
```

`useMemo`:

1. `dubById = new Map(dubSegments.map(d => [d.sourceSegmentId ?? Number(String(d.id).replace('dub_','')), d]))`
2. Duyệt `translatedSegments` sort theo `start`, `i` = index:
   - `text = translatedOverrides[seg.id] ?? seg.text ?? ''`
   - `d = dubById.get(seg.id)`; nếu không có → `row.dub = null`.
   - `nextStart = sorted[i+1]?.start ?? seg.end`
   - `status`: `d.status === 'stale'` → `'stale'`; `ttsOperation?.status === 'failed'` →
     `'failed'`; `'done'` → `'ready'`; else `d.status` (`'draft'` khi chưa gen)
   - `needsRevoice = status === 'ready' && (d.text ?? '').trim() !== text.trim()`
     — `d.text` chỉ đổi ở hydrate-after-TTS (§4.4), nên so sánh này luôn phản ánh
     "translate đã đổi từ lần synth".
   - `slotEnd = nextStart`
   - `fitsSlot = d.rawDuration ? d.rawDuration / (d.speedRatio || 1) <= (slotEnd - seg.start) + 0.05 : true`
   - `speech = evaluateSegmentSpeechRate(text, Math.max(0.1, slotEnd - seg.start))` — dùng
     `text` (dịch hiện tại) để cảnh báo phản ánh cái người dùng đang gõ.
3. **Dub mồ côi** (không khớp dòng translate): bỏ khỏi bảng, `console.warn` 1 lần.

Bảng render trực tiếp từ mảng này. **Không** `useState`.

> Bỏ fallback `rawDuration` từ `ttsResult` (bản trước có): sau hydrate-after-TTS và sau
> reload, `dubSegments[].rawDuration` luôn có. Chỉ hụt đúng 1 render tick giữa "tts done" và
> "hydrate chạy" — không đáng thêm 1 param + `.find()`/row.

### 4.3 Ánh xạ thao tác → hàm ghi

| Thao tác | Gọi | Nguồn |
|---|---|---|
| Sửa **ô Dịch** | `setTranslatedOverrides(p => ({...p,[id]:text}))` + `updateTranslatedSegment(id, text)` | bê từ `onUpdateTranslatedText` hiện tại |
| Sửa **timing dòng** (start/end) | `updateTranslatedSegments(nextSorted)` | bê từ `onUpdateSegmentTiming` |
| Thêm / Xoá dòng | `updateTranslatedSegments(...)` (+ xoá override + `updateDubSegments(filter)` + `flushDubSegments()`) | bê nguyên `onAddSegment` / `onDeleteSegment` |
| **Play thử** | `getStudioTtsSegmentsPack(projectId, ttsOperation.id)` → `new Audio(dataUrl)` | bê nguyên khối audio `StudioDubPanel` |
| Chỉnh **speed** | `updateDubSegment(dub.id, { speedRatio, end, rawDuration })` | bê `handleSpeedChange` |
| **Tạo lại câu** | `generateSingleDub(dub.id, dubOptions)` — **phải sửa**, xem §4.6 | hàm local sẵn có |
| Xoá riêng 1 dub | `deleteDubSegment(dub.id)` | hàm local sẵn có |
| **Dịch toàn bộ** | `generateTranslation()` | nút inspector |
| **Tạo giọng đọc toàn bộ** | `generateDub(dubOptions)` — **phải sửa**, xem §4.6 | nút inspector |
| Reset dub | `resetDubSegments()` | `canResetDub` sẵn có |

**XOÁ hẳn**:
- Thao tác "sửa text lồng tiếng" — không gọi `updateDubSegment(id,{text})` ở đâu.
- Thao tác "sửa dub timing riêng" (`saveTiming` cũ của `StudioDubPanel`) — v1 bỏ. Dub
  `start` = translate `start` của dòng nguồn (đúng như `createDubSegments` seed), `end` suy
  từ `start + rawDuration/speedRatio`. Nudge clip lẻ → YAGNI (§9).

### 4.4 Seed / hydrate / staleness

- **Seed** (`Studio.tsx` ~677, seed tab-open): đổi điều kiện tab `"dub"` → `"translate"`.
  Đã dùng `createDubSegments` trực tiếp — giữ nguyên.
- **Hydrate-after-TTS** (~590-657): không phụ thuộc tab, giữ nguyên. Đây là **nơi duy nhất**
  `dub.text` được cập nhật = text vừa tổng hợp ⇒ `needsRevoice` tắt.
- **`mergePreservedDubEdits` — xoá hẳn.** Caller duy nhất là automation bootstrap
  (`Studio.tsx:1185`), nơi nó gần như no-op (first-gen: `dubSegments` rỗng hoặc vừa seed
  bằng chính text dịch). Đổi dòng đó thành `segmentsForTts = bootstrapped;`, bỏ import
  (`Studio.tsx:57`), xoá hàm trong `studioSegmentStore.ts`.

### 4.5 Trạng thái progressive

| Điều kiện | Bảng |
|---|---|
| `!whisperDone` | banner "cần transcript", bảng rỗng |
| `whisperDone`, chưa dịch | render từ `segments` transcript: cột Gốc + ô Dịch trống ("— chưa dịch —"). CTA = nút "Dịch" ở inspector. Dải lồng tiếng ẩn |
| `translateDone`, chưa/đang có dub `draft` (chưa `ttsOperation.done`) | cột Gốc + ô Dịch đầy đủ, sửa được. Dải lồng tiếng: chip mờ "Chưa có giọng đọc", `status: draft`, chưa play/speed. CTA = "Tạo giọng đọc" ở inspector |
| `ttsOperation.status === 'done'` | full: play, speed, badge fit, "Tạo lại câu"; dòng `needsRevoice` hiện cảnh báo vàng |
| TTS đang chạy | dải lồng tiếng disabled; progress bar ở inspector |

### 4.6 Nạp text dịch mới nhất TRƯỚC mỗi lần dispatch TTS (Showstopper)

**Vấn đề:** `studio_operations.py::_dub_segments(db, pid, requested)` — FE gửi `dubSegments`
thì worker dùng **verbatim**, `run_tts` đọc `segment["text"]` trực tiếp, **không** re-derive
từ `translate.json`. UI mới không sửa `dub.text` ⇒ mảng `dubSegments` trong state luôn mang
text **cũ**. Bấm "Tạo lại câu" → worker đọc lại text cũ → `dub.text` không đổi → cảnh báo
vàng **không bao giờ tắt**. (Hôm nay không lỗi vì user sửa text ngay trong Dub panel.)

**Hai đường, khác nhau — không dùng chung 1 helper:**

| Nút | Payload `dubSegments` | Vì sao |
|---|---|---|
| **Tạo giọng đọc** (all, `generateDub` ~1469) | `createDubSegments(source, (seg,i) => translatedTextAt(translatedResult, i, translatedOverrides, seg.id))` với `source` = `translatedSegments` map sang `{id,start,end,text,...}` | Re-synth **tất cả** → mọi dòng lấy text dịch hiện tại; nhặt được cả dòng translate mới thêm. `speedRatio` bị bỏ → worker tự auto-fit lại (đằng nào regen cũng re-fit). = đúng những gì automation bootstrap đang làm. |
| **Tạo lại câu** (1 câu, `generateSingleDub` ~1514) | `dubSegments.map(d => d.id === targetId ? { ...d, text: translatedTextAt(translatedResult, idxOf(d), translatedOverrides, d.sourceSegmentId) } : d)` | Worker chỉ synth dòng target, **copy audio cũ** các dòng khác. Nếu blast text mới cho dòng khác → manifest ghi text mới nhưng audio vẫn cũ → `needsRevoice` tắt sai (mismatch im lặng). ⇒ **chỉ** đổi text dòng target, dòng khác giữ nguyên `dub.text` = mốc stale còn đúng. |

Cả hai: gửi mảng vào **cả** `dubSegments` lẫn `options.dubSegments` của payload (đã có sẵn),
`flushDubSegments()` trước đó (đã có).

**KHÔNG** `updateDubSegments(...)` **trước** dispatch. Nếu ghi `dub.text = text mới` ngay,
`needsRevoice` thành `false` **trước khi audio mới tồn tại**; TTS fail → row xanh `ready`
phát audio **cũ**, mất cảnh báo. `dub.text` chỉ đổi ở hydrate-after-TTS. Mảng gửi lên là
input dùng-một-lần.

Automation dub bootstrap (`Studio.tsx:1156-1190`): `dubSegments` đường "all" → dùng đúng
`createDubSegments` như trên, bỏ `mergePreservedDubEdits` (§4.4).

---

## 5. UI / UX layer

### 5.1 Bố cục — thay 2 nhánh render bằng 1

```tsx
{selectedTool === "translate" && (
  <>
    <hr className="border-border my-2" />
    <StudioDialoguePanel
      rows={dialogueRows}
      translateRunning={translateRunning}
      translateDone={translateDone}
      ttsOperation={ttsOperation}
      separateOperation={separateOperation}
      projectId={project?.id}
      activeSegmentId={activeSegmentId}
      currentTime={currentTime}
      dubOptions={dubOptions}            // {language, provider, voice} — nâng lên state Studio.tsx
      selectedSegmentId={focusedDubId}
      onSelectSegment={setFocusedDubId}   // giữ highlight timeline ↔ row (v2 làm rớt)
      onSeekSegment={seekToSegment}
      onUpdateText={...}                 // §4.3 ô Dịch
      onUpdateRowTiming={...}
      onAddSegment={...}
      onDeleteRow={...}
      onChangeDubSpeed={...}
      onRegenerateOne={(dubId) => void generateSingleDub(dubId, dubOptions)}
      onDeleteDub={(dubId) => void deleteDubSegment(dubId)}
      onPauseVideo={() => setIsPlaying(false)}
    />
  </>
)}
```

Xoá khối `{selectedTool === "dub" ? <StudioDubPanel .../> : null}`.

### 5.2 `StudioInspector` — gộp cấu hình

Trong block `selectedTool === 'translate'`, giữ header + nút "Dịch", **thêm dưới**:

```
┌─ DỊCH & LỒNG TIẾNG ─────────────────────┐
│ Phong cách dịch  [concise ▾]            │
│ Ngôn ngữ đích    [Tiếng Việt (vi) ▾]    │
│                        [ ↔ Dịch (–3💎) ]│
│ ─────────────────────────────────────── │
│ GIỌNG ĐỌC                               │
│ Ngôn ngữ [vi▾]   Nhà cung cấp [vbee▾]   │
│ Voice    [VoiceSelectDropdown........]  │
│ Chi phí: TTS –N💎 · Tách nhạc –M💎       │
│              [ 🎙 Tạo giọng đọc (–N💎) ] │
│              [ ⚙ Trộn âm thanh ]         │
└─────────────────────────────────────────┘
```

- `language/provider/voice` (`dubOptions`): nâng từ `StudioDubPanel` lên 3 `useState` trong
  `Studio.tsx` — nút Generate ở inspector, nút "Tạo lại câu" trong panel cùng dùng.
- Nút "Tạo giọng đọc" disabled khi `!translateDone || rows.length === 0`.
- "Trộn âm thanh" mở `StudioAudioMixer` modal — bê nguyên.

### 5.3 `StudioDialoguePanel` — cấu trúc 1 dòng

Ghép card của `StudioTranslateSegmentsTable` (Gốc + Dịch) + **dải điều khiển** lấy từ phần
dưới card của `StudioDubPanel` (bỏ ô textarea text dub):

```
┌───────────────────────────────────────────────────────────────┐
│ #3 • 00:07.78 → 00:08.96 ✎ • 1180ms            [＋] [🗑]       │  header: timing translate (sửa = updateTranslatedSegments)
├───────────────────────────────────────────────────────────────┤
│ GỐC                       chars 12 · 10.2 c/s                  │
│ 你怎么这么健康?                                                  │  read-only, line-clamp-3
├───────────────────────────────────────────────────────────────┤
│ DỊCH ✎                    chars 27 · 5.1 c/s                   │
│ Sao bạn lại khỏe mạnh thế này?                                 │  dbl-click sửa → override + updateTranslatedSegment
│ ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈ dải lồng tiếng ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈ │
│ [▶]  speed [-] 1.20 [+]   ● ready   ✅ Vừa khe                 │
│ ⚠ Đã đổi bản dịch — cần tạo lại giọng     [↻ Tạo lại câu]     │  chỉ hiện khi needsRevoice
│ 5/6 từ · 2.1 từ/s                       segment_0003.wav       │
└───────────────────────────────────────────────────────────────┘
```

Dải lồng tiếng (bê từ `StudioDubPanel`, giữ class/hành vi):
- **▶ / ⏸**: bật khi `segmentAudioUrls[dub.id]` có. Phát thì `onPauseVideo()`.
- **speed [-]/[+]/input**: `DUB_SPEED_MIN..MAX`; disabled khi `running` hoặc chưa `rawDuration`.
- **badge trạng thái**: draft(xám)/ready(xanh)/stale(vàng)/failed(đỏ).
- **badge fit**: "Vừa khe"(xanh) / "Tràn slot"(đỏ) từ `fitsSlot`, recompute theo speed.
- **cảnh báo `needsRevoice`**: dòng vàng "Đã đổi bản dịch — cần tạo lại giọng" + nút "Tạo
  lại câu" nổi bật. Đây là điểm cốt lõi của feature.
- **speech-rate**: `x/y từ · z từ/s`; viền card vàng/đỏ khi `speech.level` vàng/đỏ.
- **tên wav**: `dub.file || t('studio.waitingForWav')`.
- **"Tạo lại câu"**: `ttsOperation?.status === 'done'` mới hiện; gọi `onRegenerateOne`.

Banner đầu bảng: "N câu cần tạo lại giọng" (vàng, đếm `needsRevoice`) + "N câu tràn slot"
(đỏ) — bê từ `StudioDubPanel`.

### 5.4 Quote `tts` / `separate`

`StudioInspector` **đã** có sẵn khuôn mẫu quote cho `whisper` + `translate` (2 cặp
`useEffect`: một để `markStudioQuoteStale`, một để `requestStudioQuote`). Bê thêm 2 cặp
tương tự cho `tts` và `separate` vào ngay đó — cùng file, cùng pattern, đọc kết quả qua
`studioQuotes.tts` / `studioQuotes.separate`.

`ttsTarget` (chi phí regen 1 câu): bê phần này từ `StudioDubPanel` vào `StudioDialoguePanel`,
gắn với row đang được target regen.

Không tạo hook mới, không mount ẩn `StudioDubPanel`.

### 5.5 Guard export khi có `needsRevoice`

`_render_dub_segments` (BE) khi export **không** nhận `dubSegments` từ FE ở nhánh thường →
đọc `tts_manifest.json` trên đĩa. Vì §4.6 chủ trương **không persist** text mới trước synth,
file trên đĩa vẫn text cũ = khớp manifest ⇒ BE **không** báo lỗi, render ra **video giọng cũ
+ phụ đề mới** (mismatch im lặng).

⇒ Chặn ở FE: `StudioExportModal` disable + hiện cảnh báo khi
`rows.some(r => r.dub?.needsRevoice)`. Key i18n: `studio.dialogue.exportBlockedRevoice`.

### 5.6 i18n — key mới (`i18n/locales/*.json`, dưới `studio.*`)

| Key | vi |
|---|---|
| `studio.tools.translateDub` | `Dịch & Lồng tiếng` |
| `studio.dialogue.hint` | `Dịch, phụ đề và lồng tiếng dùng chung một câu thoại` |
| `studio.dialogue.dubConfigTitle` | `Giọng đọc` |
| `studio.dialogue.noDubYet` | `Chưa có giọng đọc` |
| `studio.dialogue.notTranslatedYet` | `— chưa dịch —` |
| `studio.dialogue.needsRevoice` | `Đã đổi bản dịch — cần tạo lại giọng` |
| `studio.dialogue.needsRevoiceBanner` | `{{count}} câu cần tạo lại giọng` |
| `studio.dialogue.generateAllDub` | `Tạo giọng đọc` |
| `studio.dialogue.exportBlockedRevoice` | `Còn {{count}} câu chưa tạo lại giọng — hãy tạo giọng đọc trước khi xuất` |

Tái dùng: `studio.original`, `studio.translated`, `studio.speed`, `studio.statusFit`,
`studio.statusOverlaps`, `studio.words`, `studio.wordsPerSecond`,
`studio.regenerateSingleSegment`, `studio.generateVoiceover`, `studio.audioMixer`,
`studio.deleteSegment`, `studio.addSegment`, `studio.waitingForWav`,
`studio.redDubSegmentsBanner`, `studio.dubNeedTranslate`.

---

## 6. Các bước triển khai (mỗi bước xanh `tsc` + `eslint` + test trước khi sang bước sau)

**Bước 1 — `dialogueRows.ts`: model + `useDialogueRows`.**
→ `dialogueRows.test.ts`: 3 dòng translate + 2 dub (1 chưa dub → `dub:null`; 1 có `d.text`
lệch `text` + `ttsOperation.done` → `needsRevoice:true`); dub mồ côi → không xuất hiện +
`console.warn` 1 lần; `slotEnd` = next start / dòng cuối = `row.end`.

**Bước 2 — `StudioDialoguePanel`: render + nối toàn bộ handler.** Ghép card
`StudioTranslateSegmentsTable` (Gốc + ô Dịch + timing + add/delete) với dải lồng tiếng của
`StudioDubPanel` (play, speed, badge, "Tạo lại câu", delete dub) — **bỏ ô text dub**. Thay
2 nhánh render trong `Studio.tsx` bằng `<StudioDialoguePanel>`; xoá
`<StudioTranslateSegmentsTable>` + `<StudioDubPanel>` khỏi `Studio.tsx`.
→ test: sửa ô Dịch → `setTranslatedOverrides` + `updateTranslatedSegment`; xoá dòng → đủ 3
chỗ; speed → `updateDubSegment({speedRatio,end,rawDuration})`; **không đường nào** gọi
`updateDubSegment({text})`; `dub===null` → chip "Chưa có giọng đọc".

**Bước 3 — Nạp text mới trước dispatch TTS + xoá `mergePreservedDubEdits` (§4.6, showstopper).**
- `generateDub` (~1469): payload `dubSegments` = `createDubSegments(fromTranslate, translatedTextAt)`.
- `generateSingleDub` (~1514): payload = `dubSegments.map(d => d.id===target ? {...d, text: translatedTextAt(...)} : d)` (**chỉ** dòng target).
- Automation (~1185): `segmentsForTts = bootstrapped`, bỏ `mergePreservedDubEdits`.
- Xoá import (`Studio.tsx:57`) + hàm `mergePreservedDubEdits` trong `studioSegmentStore.ts`.
- **Không** `updateDubSegments` trước dispatch.
→ test: sửa text dịch dòng 1+2, "Tạo lại câu" dòng 2 → payload dòng 2 = text mới, **dòng 1
= text cũ** (mốc stale còn nguyên); "Tạo giọng đọc" all → mọi dòng text mới; `dubSegments`
state chưa đổi `.text` trước hydrate.

**Bước 4 — Inspector + tab + timeline + export guard.**
- `StudioInspector`: thêm khối "Giọng đọc" (§5.2) + 2 cặp `useEffect` quote `tts`/`separate`
  (§5.4); xoá `if(===‘dub’) return null`.
- `StudioToolRail`: bỏ tab `dub`, đổi nhãn. `StudioTool`: bỏ `'dub'` (→ `tsc` ép chỉ ra
  chỗ sót). `selectTool("dub")` → `"translate"` (~1154).
- `StudioTimelineEditor`: 3 chỗ (§3.3) — `isDubTab` → `=== 'translate'`; 2 chỗ split gate
  bằng `action.effectId === VOICE_EFFECT_ID` thay vì tab.
- `StudioExportModal`: disable + `exportBlockedRevoice` khi `rows.some(r => r.dub?.needsRevoice)`.
→ test: rail 5 tab; "Tạo giọng đọc" disabled khi chưa dịch; split action Voice cắt track
Voice, action Subtitle cắt track Subtitle; `needsRevoice` → nút render disabled.

**Bước 5 — Dọn + smoke.** Grep import: xoá `StudioDubPanel.tsx` /
`StudioTranslateSegmentsTable.tsx` + test riêng nếu không còn ai dùng. Đổi điều kiện seed
effect sang `'translate'`.
→ `eslint` no-unused; `Studio.*.test.tsx` xanh. Chạy tay: video mới → transcript → dịch →
"Tạo giọng đọc" → dải có audio → sửa 1 câu Dịch → `needsRevoice` (banner +1) → "Tạo lại câu"
→ chờ done → cảnh báo tắt, audio đúng text mới. Sửa text → export bị chặn → regen → export chạy.

---

## 7. Test plan

**Unit (Vitest)**
- `dialogueRows.test.ts`: join, `needsRevoice`, orphan dub, `slotEnd`, `fitsSlot` theo speed.
- `StudioDialoguePanel.test.tsx`: 4 trạng thái progressive (§4.5); mỗi handler gọi đúng chữ
  ký; khẳng định **không** có đường sửa `dub.text`.

**Tích hợp (`pages/Studio.*.test.tsx`)** — port:
- `Studio.ttsGenerate.test.tsx`: nút Generate ở inspector; §4.6 showstopper — sửa text dịch
  dòng 1+2, "Tạo lại câu" dòng 2 → payload dòng 2 text mới / dòng 1 text cũ; `dubSegments`
  state chưa đổi `.text` trước hydrate; sau hydrate dòng 2 `needsRevoice`=false, dòng 1 vẫn true.
- `Studio.autoTranscript.test.tsx` / `automationState.test.tsx`: assert `selectedTool`
  `'dub'` → `'translate'`; automation vẫn `selectTool('translate')` + dispatch như cũ.
- Thêm: xoá dòng ở bảng gộp → dub tương ứng biến mất, `flushDubSegments` gọi.
- Thêm: `needsRevoice` → `StudioExportModal` render nút disabled (§5.5).

**Regression thủ công**: Blur / Logo / Subtitles / Transcript không đổi; timeline: split
trên action Voice vs Subtitle ở tab gộp nhắm đúng track; render sau regen ra đúng giọng mới.

---

## 8. Rủi ro & rollback

| Rủi ro | Giảm thiểu |
|---|---|
| **Showstopper §4.6**: regen đọc lại text cũ (BE dùng `dubSegments` verbatim) | Nạp text mới trước dispatch: all → `createDubSegments`; single → `.map` chỉ dòng target |
| Regen-1-câu blast text mới cho dòng khác → manifest lệch audio → `needsRevoice` tắt sai | `generateSingleDub` **chỉ** đổi `text` dòng target, dòng khác giữ `dub.text` cũ |
| `needsRevoice` tắt sớm nếu persist text mới trước synth → TTS fail = mismatch im lặng | **Không** `updateDubSegments` trước dispatch; `dub.text` chỉ đổi ở hydrate |
| Sót guard `=== 'dub'` (kể cả `StudioTimelineEditor`) | Xoá `'dub'` khỏi type trước → `tsc` liệt kê hết |
| Timeline split sai track ở tab gộp | Phân giải theo `action.effectId === VOICE_EFFECT_ID`, không theo tab |
| Quên regen → export lệch giọng/phụ đề | Guard FE ở `StudioExportModal` (§5.5) — không dựa BE 400 |
| Quote `tts/separate` mất khi rời `StudioDubPanel` | Bê 2 cặp `useEffect` vào `StudioInspector` theo pattern `translate` sẵn có |

**Rollback**: toàn FE. Revert commit → 2 tab cũ trở lại; đĩa không đổi.

---

## 9. Ngoài phạm vi (YAGNI)

- **Cho text lồng tiếng khác text phụ đề** (vd phụ đề đầy đủ, lồng tiếng rút gọn cho vừa
  slot). Hiện: ép dùng chung. Nếu cần sau này → thêm toggle "tách text lồng tiếng" mỗi dòng,
  khi bật mới hiện lại ô text riêng + quay về so `dub.text` do user nhập.
- **Sửa dub timing per-clip** (`saveTiming` cũ). v1 bỏ. Thêm lại khi có yêu cầu thật.
- Merge endpoint / row shape canonical ở BE (chỉ cần khi có consumer thứ 2).
- Kéo `start` dòng dịch tự dời `start` dub.
- UI quản lý "dub mồ côi".
- Gộp tab `subtitles` (style) vào đây.
