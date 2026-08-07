# Day 6 — Task cards (checklist)

Narrative đầy đủ: `Day_6.md`.

---

## Task 6.1 — Audit + edit model  
**Estimate:** 0.5h · **P0**

- [ ] Xác nhận `StudioSegmentsTable` props + `StudioSegment` fields
- [ ] Chốt: original → `updateSegments`
- [ ] Chốt: translated → overrides map (page state ± localStorage)
- [ ] Không backend mới

**Done when:** model edit 1 đoạn rõ trong `Day_6.md`.

---

## Task 6.2 — Polish UI table  
**Estimate:** 1.5h · **P0**  
**File:** `StudioSegmentsTable.tsx`

- [ ] Sticky header, contrast dark
- [ ] Start/End mono
- [ ] Text clamp + title full
- [ ] Active row border (giữ)
- [ ] Footer count
- [ ] i18n labels nếu hardcode

**Done when:** table đọc ổn 0/N segments, không Actions fake.

---

## Task 6.3 — Click row seek / highlight  
**Estimate:** 1h · **P0**

- [ ] Click row → `seekToTime(seg.start)` (video + playhead)
- [ ] Play → active row theo `currentTime` + scrollIntoView
- [ ] Enter/Space trên row → seek
- [ ] Không seek khi đang inline-edit

**Done when:** table ↔ video ↔ timeline highlight khớp.

---

## Task 6.4 — Inline edit original  
**Estimate:** 2.5h · **P0**

- [ ] Double-click hoặc pencil → edit `text`
- [ ] Enter save / Esc cancel / blur save-if-dirty
- [ ] `updateSegments` map by id
- [ ] Reject empty (giữ text cũ)
- [ ] stopPropagation
- [ ] Timeline block + overlay cập nhật

**Done when:** sửa original không cần rời Studio; persist localStorage.

---

## Task 6.5 — Inline edit translated  
**Estimate:** 2h · **P0**

- [ ] Chỉ khi `translateDone`
- [ ] Overrides `Record<id, string>` (+ optional LS)
- [ ] Cùng keyboard UX 6.4
- [ ] Overlay dùng override
- [ ] Chưa translate: không edit

**Done when:** sửa bản dịch thấy trên table + overlay.

---

## Task 6.6 — A11y + QA  
**Estimate:** 0.5h · **P0**

- [ ] `PencilIcon` SVG
- [ ] aria-label edit
- [ ] tsc + lint
- [ ] Manual QA (`Day_6.md`)
- [ ] Tick checklist docs

**Done when:** QA script pass.

---

## Parking lot

- [ ] Edit start/end numeric in table
- [ ] Add / delete / split segment
- [ ] Speaker dropdown API
- [ ] Inspector style (Day 7)
- [ ] Full transcript tab
