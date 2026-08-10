# Day 6 — Subtitle Table & Inline Text Edit

> **Ngày plan:** 2026-08-07  
> **Estimate:** 8 giờ / 1 developer  
> **Wireframe UI:** `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png`  
> **Plan gốc:** `tian-context/features/localization/STUDIO_SUBTITLE_BREAKDOWN.md` (Ngày 6)  
> **Phụ thuộc:** Day 5 done — timeline drag/resize + `updateSegments` + active segment  
> **Code app:** `tool-reup-video/frontend`

---

## Mục tiêu

Hoàn thiện **bảng segments** trong Studio để user có thể:

1. **Đọc** đầy đủ cột: #, Start/End, Original text, Translated text, Speaker (và status nếu có).  
2. **Click dòng** → seek video + highlight timeline block (đã có một phần; chốt 2 chiều).  
3. **Sửa text inline** (original và/hoặc translated) → `updateSegments` / state dịch → overlay & timeline text cập nhật.  
4. UX table gần wireframe: edit affordance (icon bút), focus, keyboard.

**End-value Day 6:** mở Studio → click dòng table seek đúng đoạn → double-click / icon edit → sửa phụ đề → play lại thấy chữ mới trên video + block timeline.

---

## Ý tưởng sản phẩm (scope)

| Trong Day 6 | Ngoài Day 6 |
|---|---|
| UI table segments (polish wireframe) | Add segment / Auto split (wireframe footer) |
| Click row → seek + highlight | Inspector Style/Position/Animation (Day 7+) |
| Inline edit **original text** (`StudioSegment.text`) | Multi-select rows |
| Inline edit **translated text** (nếu `translateDone`) | Speaker/voice dropdown thật (API voice) |
| Bridge highlight table ↔ timeline | Undo/redo |
| Keyboard: Enter save, Esc cancel | Backend PATCH draft UI (Day 4 deferred) |

**Điều chỉnh so plan gốc:** table UI **đã có** (`StudioSegmentsTable`). Day 6 **không dựng lại từ zero** — polish + **inline edit** + chốt bridge seek/highlight. Phân bổ giờ dồn vào edit UX.

---

## Phạm vi và nguyên tắc

- App code: `tool-reup-video/frontend`. **Không** sửa backend Day 6 (trừ khi bắt buộc contract — hiện không).  
- Reuse: `StudioSegment`, `updateSegments`, `translatedTextAt`, `activeSegmentId`, `seekToTime` / `onSeekSegment`.  
- **Không** invent segment store mới; edit → `updateSegments` (localStorage + `isDirty` như Day 5).  
- Translated text: hiện nằm trong `translatedResult` (operation output), **không** field trên `StudioSegment`. Day 6 cần quyết định model (xem dưới).  
- Table click không conflict với inline edit (stopPropagation khi edit).  
- Ponytail: contentEditable hoặc `<input>`/`<textarea>` controlled đơn giản — không cài rich-text lib.

---

## Skills

### `karpathy-guidelines`

- Chỉ file table + Studio wire + adapter translated nếu cần.  
- Không refactor Export / timeline lại.

### `ponytail`

- Reuse table hiện có; tối thiểu abstraction.  
- Stdlib React state cho `editingCell`.

### `ui-ux-pro-max`

- Focus ring, contrast dark, hit target edit ≥ 32px.  
- Không emoji; icon SVG (reuse StudioIcons).  
- Esc/Enter semantics rõ.

---

## Hiện trạng code (điểm xuất phát sau Day 5)

| Thành phần | File | Day 6 |
|---|---|---|
| Table | `StudioSegmentsTable.tsx` | Polish + inline edit |
| Segments | `studioSegmentStore.ts` → `StudioSegment` | Có thể thêm field optional **hoặc** giữ text only |
| Context | `updateSegments` | Commit original text |
| Translate | `translatedResult` in Studio page | Commit bản dịch — model TBD |
| Timeline | `StudioTimelineEditor` | Chỉ đọc `text` trong block; auto update khi segments đổi |
| Page | `Studio.tsx` | Pass `onSegmentTextChange` / handlers |

```ts
// Hiện tại
interface StudioSegment {
  id: number
  start: number
  end: number
  text: string      // original / display transcript
  speaker: string
  status: string
}
```

### Quyết định model bản dịch (chốt Day 6 plan)

**Khuyến nghị (MVP — ponytail):**

| Field | Nguồn edit | Persist |
|---|---|---|
| Original | `StudioSegment.text` | `updateSegments` → localStorage |
| Translated | Overlay state map `Record<segmentId, string>` **hoặc** mutate bản copy của `translatedResult.segments[i].text` trong page state | localStorage key riêng `studio_translated_v1_${projectId}` **hoặc** chỉ memory session |

**Đơn giản nhất có end-value:**  
- Edit original → `updateSegments`.  
- Edit translated → nếu có `translatedResult`, clone segments array trong page state (`localTranslated` / `setLocalTranslated`) + render table/overlay từ đó; optional persist localStorage.

**Không** bắt buộc schema backend mới trong Day 6.

---

## Map wireframe → task

Wireframe cột table:

| # | Start/End | Original text [✎] | Translated text [✎] | Speaker / Voice | Actions |

Day 6:

| Wireframe | Implement |
|---|---|
| Cột thời gian | Giữ `formatTime`; **không** bắt buộc edit số tay (timeline Day 5 đã làm) |
| Original + pencil | Inline edit `seg.text` |
| Translated + pencil | Inline edit khi `translateDone` |
| Speaker dropdown | **Hiển thị only** (disabled / badge) — edit speaker P2 |
| Actions (reset, more) | **Ẩn hoặc disabled** — ngoài scope |
| Add segment / Auto split | Footer **disabled** hoặc không làm |
| Tabs Segments / Full transcript | Giữ 1 tab Segments; Full transcript placeholder optional |

---

## Kế hoạch triển khai (chi tiết task)

Tổng **~8h**. Thứ tự 6.1 → 6.6.

---

### 6.1 — Audit table + contract edit — `0.5h`

**Mục đích:** chốt field nào editable, data flow commit.

**Việc:**

- [x] Ghi nhận props hiện tại `StudioSegmentsTable`.  
- [x] Chốt: original → `updateSegments`; translated → local page state (khuyến nghị).  
- [x] List empty/error states (no transcript, translating).  
- [x] Không đổi backend.

**Nghiệm thu:** 1 paragraph “Edit model Day 6” trong `Day_6.md` (section này) — dev không mơ hồ.

---

### 6.2 — Polish UI table (wireframe-lite) — `1.5h`

**Mục đích:** table đọc được, gần wireframe, không full chrome Actions.

**File:** `StudioSegmentsTable.tsx` (+ icons nếu cần)

**Việc:**

- [x] Header sticky giữ; contrast dark đủ.  
- [x] Cột Start/End mono, không wrap.  
- [x] Original / Translated: multi-line clamp 2–3 dòng + title full text (hoặc line-clamp).  
- [x] Active row: border-l primary (đã có) — giữ.  
- [x] Affordance edit: icon pencil SVG cạnh text (hover/focus hiện) — **chưa** bắt buộc mở editor ở task này nếu gộp 6.3.  
- [x] Footer: `N segments` (đã có); bỏ copy giả nếu có.  
- [x] i18n keys en/vi cho label trống / edit nếu hardcode EN.

**Nghiệm thu:**

- [ ] 0 / nhiều segment render ổn.  
- [ ] Active row scroll-into-view vẫn hoạt động.

---

### 6.3 — Click row → seek + highlight (chốt 2 chiều) — `1h`

**Mục đích:** table ↔ timeline ↔ video nhất quán.

**Files:** `StudioSegmentsTable.tsx`, `Studio.tsx` (có thể chỉ props)

**Việc:**

- [x] Click row (ngoài vùng edit) → `onSeekSegment(seg.start)` (đã có).  
- [x] Đảm bảo `seekToTime` seek video kể cả khi playing (Day 5 đã có).  
- [x] Active id từ `currentTime` (đã có) — **không** duplicate selectedId trừ khi cần sticky selection khi pause giữa 2 segment.  
- [x] Optional: khi click row, scroll timeline playhead jump (đã có jump on play; optional `jumpToPlayhead` expose — **không bắt buộc** Day 6).  
- [x] Keyboard Enter/Space trên row → seek (đã có).

**Nghiệm thu:**

- [x] Click dòng 3 → video + overlay + timeline block active đúng.  
- [x] Play qua segment → table auto-highlight + scroll nearest.

---

### 6.4 — Inline edit original text — `2.5h`

**Mục đích:** sửa `StudioSegment.text` tại chỗ.

**Files:** `StudioSegmentsTable.tsx`, `Studio.tsx`, có thể `studioUtils.ts`

**UX:**

1. Double-click cell **hoặc** click icon pencil → vào edit mode.  
2. `<textarea>` hoặc `<input>` controlled, autofocus, select all optional.  
3. **Enter** (không Shift) → save; **Shift+Enter** → newline nếu textarea.  
4. **Esc** → cancel, restore old.  
5. Blur → save (hoặc cancel — **chốt: save on blur** nếu dirty).  
6. `stopPropagation` trên cell edit để không seek.

**Data:**

```ts
onUpdateSegmentText: (id: number, text: string) => void
// Studio.tsx:
onUpdateSegmentText={(id, text) => {
  updateSegments(segments.map(s => s.id === id ? { ...s, text: text.trim() || s.text } : s))
}}
// empty trim: giữ text cũ hoặc cho phép empty? → không cho empty: fallback old
```

**Việc:**

- [x] State `editing: { id, field: 'original' } | null`.  
- [x] Render textarea khi editing.  
- [x] Commit → `updateSegments`.  
- [x] Timeline block text + overlay (nếu tool subtitles) cập nhật theo.  
- [x] Focus-visible, aria-label “Edit original text”.

**Nghiệm thu:**

- [x] Sửa text → table + timeline label đổi.  
- [x] Refresh page → localStorage còn (cùng path `saveStudioSegments`).  
- [x] Esc không lưu.  
- [x] Enter lưu; không vô tình seek.

---

### 6.5 — Inline edit translated text — `2h`

**Mục đích:** sửa bản dịch khi đã có translate result.

**Model (khuyến nghị):**

```ts
// Studio.tsx
const [translatedOverrides, setTranslatedOverrides] = useState<Record<number, string>>({})
// display: overrides[seg.id] ?? translatedTextAt(translatedResult, idx)
// overlay: prefer override when active segment
```

**Việc:**

- [x] Chỉ enable edit translated khi `translateDone` và có text/slot.  
- [x] Cùng UX Enter/Esc/blur như 6.4.  
- [x] `field: 'translated'`.  
- [x] Overlay video dùng text dịch đã override nếu đang ở chế độ hiển thị dịch (logic hiện tại `translateDone ? translated : original` — inject override).  
- [x] Optional: `localStorage` key `studio_translated_overrides_v1_${projectId}`.  
- [x] Không mutate operation DTO server.

**Nghiệm thu:**

- [x] Sửa dòng dịch → table + overlay (khi translateDone) đúng.  
- [x] Chưa translate: cell `—` / Translating, không edit.  
- [x] Refresh: nếu có persist override thì còn; không thì document “session only”.

---

### 6.6 — Polish, a11y, QA — `0.5h`

**Việc:**

- [x] Icons pencil trong `StudioIcons.tsx` (SVG).  
- [x] Không conflict click seek vs edit.  
- [x] `tsc` + lint green.  
- [x] Manual QA script (dưới).  
- [x] Cập nhật checklist `TASKS.md`.

**Nghiệm thu tổng Day 6:** xem Manual QA.

---

## Phân bổ giờ

| # | Task | Giờ |
|---|---|---:|
| 6.1 | Audit + chốt edit model | 0.5 |
| 6.2 | Polish UI table | 1.5 |
| 6.3 | Click row seek / highlight 2 chiều | 1.0 |
| 6.4 | Inline edit original | 2.5 |
| 6.5 | Inline edit translated | 2.0 |
| 6.6 | A11y + QA + docs tick | 0.5 |
| **Tổng** | | **8.0** |

---

## Out of scope

| Hạng mục | Ghi chú |
|---|---|
| Edit Start/End bằng số trong table | Timeline Day 5 đủ; optional P2 |
| Add / delete / split segment | Wireframe; Day 7+ hoặc sau |
| Speaker / voice API | Badge only |
| Inspector Style panel | Day 7 |
| Backend studio draft Save UI | Day 4 deferred |
| Collaboration / undo stack | Không |

---

## Rủi ro

| Rủi ro | Mitigation |
|---|---|
| Click row seek khi đang edit | `stopPropagation` + editing guard |
| Empty text wipe segment | Reject empty commit; keep previous |
| Translated chỉ trong operation output | Overrides map local; không PATCH operation |
| Nhiều re-render table | State editing 1 cell; không re-mount toàn table |
| Timeline text cũ sau edit | `segments` prop đổi → signature sync editorData (đã có Day 5) |

---

## Checklist tích hợp (copy khi code)

```text
[x] Chốt model original vs translated
[x] Polish StudioSegmentsTable columns
[x] onSeekSegment stable (seekToTime)
[x] editing state { id, field }
[x] Inline edit original → updateSegments
[x] Inline edit translated → overrides (+ optional LS)
[x] Overlay đọc text đã sửa
[x] Pencil icon + keyboard Enter/Esc
[x] stopPropagation khi edit
[x] tsc / lint / manual QA
```

---

## Manual QA script

1. Project có transcript → table N dòng.  
2. Click dòng k → video seek `start`, row active, timeline block active.  
3. Play → highlight chạy theo segment.  
4. Double-click Original → sửa → Enter → text table + timeline block đổi.  
5. Esc khi edit → không lưu.  
6. (Có translate) edit Translated → overlay hiện bản mới khi `translateDone`.  
7. Refresh → original còn (localStorage); translated theo quyết định persist.  
8. Export path Day 4 không vỡ.

---

## Liên kết

| Tài liệu | Path |
|---|---|
| Plan gốc | `features/localization/STUDIO_SUBTITLE_BREAKDOWN.md` |
| Day 5 (xong) | `features/Day5/` |
| Wireframe | `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png` |
| Table hiện tại | `tool-reup-video/frontend/src/features/studio/StudioSegmentsTable.tsx` |
| Segment type | `studioSegmentStore.ts` |

---

## Kết luận Day 6

Day 6 **không** dựng table từ đầu — **edit text tại chỗ** + polish + bridge seek. Timing vẫn thuộc timeline (Day 5). Inspector style = Day 7.
