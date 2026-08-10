# Day 6 — Task cards (checklist)

Narrative đầy đủ: `Day_6.md`.

---

## Task 6.1 — Audit + edit model  
**Estimate:** 0.5h · **P0**

- [x] Accessibility (aria-label)
- [x] Console check
- [x] TS check `StudioSegmentsTableProps` + `StudioSegment` fields
- [x] Chốt: original → `updateSegments`
- [x] Chốt: translated → overrides map (page state ± localStorage)
- [x] Không backend mới

**Done when:** model edit 1 đoạn rõ trong `Day_6.md`.

---

## Task 6.2 — Polish UI table  
**Estimate:** 1.5h · **P0**  
**File:** `StudioSegmentsTable.tsx`

- [x] Sticky header, contrast dark
- [x] Start/End mono
- [x] Text clamp + title full
- [x] Active row border (giữ)
- [x] Footer count
- [x] i18n labels nếu hardcode

**Done when:** table đọc ổn 0/N segments, không Actions fake.

---

## Task 6.3 — Click row seek / highlight  
**Estimate:** 1h · **P0**

- [x] Click row → `seekToTime(seg.start)` (video + playhead)
- [x] Play → active row theo `currentTime` + scrollIntoView
- [x] Enter/Space trên row → seek
- [x] Không seek khi đang inline-edit

**Done when:** table ↔ video ↔ timeline highlight khớp.

---

## Task 6.4 — Inline edit original  
**Estimate:** 2.5h · **P0**

- [x] Double-click hoặc pencil → edit `text`
- [x] Enter save / Esc cancel / blur save-if-dirty
- [x] `updateSegments` map by id
- [x] Reject empty (giữ text cũ)
- [x] stopPropagation
- [x] Timeline block + overlay cập nhật

**Done when:** sửa original không cần rời Studio; persist localStorage.

---

## Task 6.5 — Inline edit translated  
**Estimate:** 2h · **P0**

- [x] Chỉ khi `translateDone`
- [x] Overrides `Record<id, string>` (+ optional LS)
- [x] Cùng keyboard UX 6.4
- [x] Overlay dùng override
- [x] Chưa translate: không edit

**Done when:** sửa bản dịch thấy trên table + overlay.

---

## Task 6.6 — A11y + QA  
**Estimate:** 0.5h · **P0**

- [x] `PencilIcon` SVG
- [x] aria-label edit
- [x] tsc + lint
- [x] Manual QA (`Day_6.md`)
- [x] Tick checklist docs

**Done when:** QA script pass.

---

## Parking lot

- [ ] Edit start/end numeric in table
- [ ] Add / delete / split segment
- [ ] Speaker dropdown API
- [ ] Inspector style (Day 7)
- [ ] Full transcript tab
