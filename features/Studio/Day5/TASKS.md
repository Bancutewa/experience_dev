# Day 5 — Task cards (chi tiết checklist)

Dùng khi implement. Chi tiết narrative: `Day_5.md`.

---

## Task 5.1 — Install packages  
**Estimate:** 0.5h · **Priority:** P0

```bash
cd tool-reup-video/frontend
npm install @keplar-404/react-timeline-editor @keplar-404/timeline-engine
```

- [x] Chỉ dùng `@keplar-404/*` (không cài/mix `@xzdarcy/*`)
- [x] Pin version trong `package.json` (`1.0.11` exact)
- [x] Import CSS: `@keplar-404/react-timeline-editor/dist/react-timeline-editor.css` (`main.tsx`)
- [x] Dev server resolve OK / `tsc -b` pass

**Done when:** import `Timeline` trong file test/wrapper không lỗi. ✅

---

## Task 5.2 — Adapters  
**Estimate:** 0.75h · **Priority:** P0  
**File:** `features/studio/timelineAdapters.ts` (hoặc co-locate)

| Function | In | Out |
|---|---|---|
| `segmentToAction` | `StudioSegment` | `TimelineAction` |
| `segmentsToEditorData` | `StudioSegment[]` | `TimelineRow[]` (1 row `subtitle-track`) |
| `editorDataToSegments` | `TimelineRow[]` + prev segments | `StudioSegment[]` |

Rules:

- [x] `action.id = String(seg.id)`
- [x] `effectId = 'subtitle'`
- [x] `movable: true`, `flexible: true`
- [x] `data: { text, speaker, status, studioId }`
- [x] Reverse map **giữ** text/speaker/status từ prev theo id
- [x] Không mutate input arrays

**File:** `features/studio/timelineAdapters.ts`  
**Done when:** round-trip timing-only change không mất text. ✅

---

## Task 5.3 — StudioTimelineEditor shell  
**Estimate:** 2h · **Priority:** P0  
**File:** `features/studio/StudioTimelineEditor.tsx`

### Props

```ts
segments, currentTime, timelineDuration, isPlaying,
activeSegmentId, onSegmentsChange, onSeek, onTogglePlay,
onSelectSegment?
```

### Timeline props tối thiểu

| Prop | Value gợi ý |
|---|---|
| `editorData` | từ segments |
| `effects` | `{ subtitle: { id, name } }` |
| `onChange` | map → `onSegmentsChange` |
| `gridSnap` | `true` |
| `autoScroll` | `true` |
| `scale` | `max(0.5, duration/20)` |
| `scaleWidth` | `100`–`160` |
| `scaleSplitCount` | `10` |
| `rowHeight` | `32` |
| `enableRowDrag` | `false` |
| `enableCrossRowDrag` | `false` |
| `getActionRender` | purple pill + truncate text |
| `getScaleRender` | time label |

- [x] Empty segments không crash
- [x] Highlight block = `activeSegmentId`
- [x] Class root `studio-timeline-root`
- [x] `StudioTimelineEditor.tsx` + wire tạm vào `Studio.tsx` (để thấy UI)
- [x] `getActionRender` purple pill + text truncate
- [x] `getScaleRender` time label
- [x] scale / gridSnap / autoScroll / rowHeight

**Optional P1:** row `video-track` immovable full duration (không filmstrip) — deferred.

**Done when:** mở Studio thấy ruler + block sub đúng tương đối thời gian. ✅ (shell; sync playhead full = 5.4)

---

## Task 5.4 — Playhead / video sync  
**Estimate:** 2h · **Priority:** P0

- [x] `useRef<TimelineState>(null)`
- [x] Video clock → context `currentTime` → `timeline.setTime` nếu `|Δ| > 0.05` (rAF khi play; timeupdate khi pause)
- [x] `onCursorDrag` / `onClickTimeArea` / `onClickRow` → `seekToTime` + `video.currentTime`
- [x] Click action → seek đúng frame click (không re-seek về start)
- [x] Play/pause đồng bộ `isPlaying` + `onEnded` clear playing
- [x] Không infinite loop / không ghi video.currentTime mỗi frame khi play

**Done when:** play + scrub timeline + video khớp nhau. ✅

---

## Task 5.5 — Drag & resize  
**Estimate:** 1.75h · **Priority:** P0 *(ý chính của Day 5)*

- [x] Kéo ngang block → đổi `start`/`end` (movable; clamp 0…duration)
- [x] Resize left → `start`; resize right → `end` (flexible; min 0.05s)
- [x] `onChange` → `editorDataToSegments` → `updateSegments` (isDirty + localStorage)
- [x] Table Start/End cập nhật theo (cùng `segments` state)
- [x] Overlay subtitle theo timing mới (active segment từ `currentTime`)
- [x] `gridSnap` ~ 0.1s (`scaleSplitCount` theo scale)
- [x] Skip re-sync editorData giữa lúc drag/resize (`editingActionRef`)
- [x] Round timing 10ms; `minStart`/`maxEnd` bounds

**Không bắt buộc:** chống overlap, multi-select — deferred.

**Done when:** user chỉnh timing chỉ bằng timeline, không cần sửa số tay. ✅

---

## Task 5.6 — Integrate + theme + QA  
**Estimate:** 1h · **Priority:** P0

- [x] `Studio.tsx`: `StudioTimelineEditor` (đã wire từ 5.3+)
- [x] Seek helper: `seekToTime` → state + `videoRef.current.currentTime`
- [x] Dark overrides: row + action purple `#7c5cff`, active primary, cursor grab/ew-resize
- [x] Xóa DIY `StudioTimeline.tsx` (không còn ref)
- [x] Manual QA checklist trong `Day_5.md` (nghiệm thu tổng)
- [x] Build/lint green (`tsc -b`, oxlint 0 errors)

**Done when:** checklist nghiệm thu tổng trong `Day_5.md` pass. ✅

---

## Parking lot (không làm Day 5)

- [ ] CutOverlay / `splitActionInRow`
- [ ] TransportBar / LoopZone
- [ ] Filmstrip canvas
- [ ] Cross-row drag
- [ ] Inline text edit (Day 6)
- [ ] Style inspector (Day 7+)
