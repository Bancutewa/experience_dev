# Day 5 — Timeline Integration (react-timeline-editor)

> **Ngày plan:** 2026-08-07  
> **Estimate:** 8 giờ / 1 developer  
> **Wireframe UI:** `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png`  
> **Research lib:** `tian-context/libbrary/REACT_TIMELINE_EDITOR.md`  
> **Plan gốc:** `tian-context/features/localization/STUDIO_SUBTITLE_BREAKDOWN.md` (Ngày 5)  
> **Code app:** `tool-reup-video/frontend`

---

## Mục tiêu

Thay `StudioTimeline` DIY (chỉ click seek + pill tĩnh) bằng **React Timeline Editor** để user có thể:

1. **Thấy** track subtitle trên timeline (khối màu theo segment), ruler thời gian, playhead.  
2. **Kéo** (move) đoạn sub trên trục thời gian.  
3. **Resize** mép trái/phải để chỉnh `start` / `end`.  
4. **Đồng bộ** playhead ↔ video player ↔ `currentTime` trong Studio Context.  
5. Click block → seek video + highlight segment (bridge với table hiện có).

**End-value Day 5:** mở Studio → timeline hiển thị segment thật → play video thì playhead chạy → kéo/resize block → bảng segments & subtitle overlay phản ánh timing mới.

---

## Ý tưởng sản phẩm (scope của bạn)

> “Thêm thư viện này để **kéo thả đoạn sub trên timeline**, chỉnh timing sub — không phải full NLE.”

| Trong Day 5 | Ngoài Day 5 |
|---|---|
| 1 track **Subtitle (CC)** + drag/resize | Multi-track audio/blur/brand |
| Ruler + playhead scrub | Filmstrip thumbnail thật từng frame (có thể stub track video) |
| Sync video native | Cut/blade, loop zone |
| `onChange` → `updateSegments` | Inline text edit trong table (Day 6) |
| Theme dark match wireframe | Inspector Style/Position/Animation (Day 7+) |
| Select block ↔ active segment | Split/merge segment, undo stack |

**Gộp so với plan gốc:** plan `STUDIO_SUBTITLE_BREAKDOWN` để **drag/resize ở Day 7**. Vì lý do cài lib chính là kéo/chỉnh sub, Day 5 **gồm luôn drag + resize** (P0). Day 7 chuyển sang polish + Inspector, không lặp lại drag cơ bản.

---

## Phạm vi và nguyên tắc

- App code: `tool-reup-video/frontend`. **Không** sửa backend Day 5.  
- Package: **`@keplar-404/react-timeline-editor` + `@keplar-404/timeline-engine`** (fork — đúng docs research; **không** mix `@xzdarcy/*`).  
- Giữ public API `StudioVideoPlayer` ổn định; chỉ chỉnh sync seek/play nếu cần.  
- Thay consumer của `StudioTimeline` DIY bằng wrapper mới; có thể xóa/deprecate DIY sau khi wire xong.  
- State segment vẫn qua `StudioContext.updateSegments` + `StudioSegment[]` hiện có — **không** invent store timeline riêng.  
- Controlled data: `editorData` từ `useState`/`useMemo` + `onChange`; không mutate in-place.  
- 1 track subtitle MVP: `enableRowDrag={false}`, `enableCrossRowDrag={false}`.  
- Không cài CutOverlay / LoopZone / TransportBar full NLE nếu chưa cần — play/pause có thể giữ nút hiện có hoặc `useTimelinePlayer` tối thiểu.

---

## Skills cần áp dụng

### `karpathy-guidelines`

- Sửa đúng file Studio liên quan; không refactor Export / Operations.  
- Solution nhỏ nhất: 1 wrapper + 2 mapper functions + wire `Studio.tsx`.  
- Assumption rõ (package fork, master play) + tiêu chí verify thủ công.

### `ponytail`

- Reuse `StudioSegment`, `updateSegments`, `formatTime`, `currentTime` / `isPlaying`.  
- Không abstraction “TimelineService / ActionFactory”.  
- Không multi-track “sẵn cho tương lai”.

### `ui-ux-pro-max`

- Dark shell, block sub màu purple/indigo như wireframe, playhead rõ.  
- Focus/keyboard: click block, scrub ruler; hit target resize đủ dùng.  
- Không emoji trong JSX; contrast text trên block.

**Thứ tự ưu tiên:** ý user (kéo/chỉnh sub) → wireframe → research lib → plan 8h → skill.

---

## Hiện trạng code (điểm xuất phát)

| Thành phần | File | Day 5 làm gì |
|---|---|---|
| DIY timeline | `features/studio/StudioTimeline.tsx` | **Thay** bằng wrapper lib |
| Video | `StudioVideoPlayer.tsx` | Giữ API; sync `currentTime` 2 chiều |
| Segments | `studioSegmentStore.ts` → `StudioSegment` | Map ↔ `TimelineAction` |
| Context | `StudioContext` / `updateSegments` | Source of truth timing |
| Page | `pages/Studio.tsx` | Đổi import + props timeline |
| Table | `StudioSegmentsTable.tsx` | Day 5 chỉ bridge select/seek; **không** inline edit |

```ts
// StudioSegment (giữ nguyên shape)
interface StudioSegment {
  id: number
  start: number   // giây
  end: number
  text: string
  speaker: string
  status: string
}
```

---

## Map wireframe → implementation

Wireframe vùng timeline (dưới video player):

```
┌─────────────────────────────────────────────────────────────┐
│  00:00  00:05  00:10  00:15 ... 01:15          ← ruler     │
│  ▶|  [filmstrip thumbnails .............]      ← video row │
│  CC  [▓▓][▓▓▓▓][▓▓][▓▓▓▓▓▓][▓▓]...             ← sub row   │
│           ↑ playhead                                        │
└─────────────────────────────────────────────────────────────┘
```

| UI wireframe | Lib / code Day 5 |
|---|---|
| Ruler `00:00`, `00:05`… | `<Timeline scale / scaleWidth / getScaleRender>` |
| Playhead tam giác + line | Built-in cursor; `onCursorDrag` + `setTime` |
| Track video + filmstrip | **P1 optional:** 1 row `video` immovable full duration *hoặc* bỏ filmstrip, chỉ 1 row sub |
| Track CC + block tím | Row `subtitle-track` + `getActionRender` purple pills + text truncate |
| Kéo / resize block | `movable` + `flexible` + `onChange` |
| Transport play (trên player) | Giữ controls video **hoặc** sync engine; không bắt buộc `TransportBar` |

---

## Mapping dữ liệu

```ts
// StudioSegment → TimelineAction
function segmentToAction(seg: StudioSegment): TimelineAction {
  return {
    id: String(seg.id),
    start: seg.start,
    end: seg.end,
    effectId: 'subtitle',
    flexible: true,
    movable: true,
    data: {
      text: seg.text,
      speaker: seg.speaker,
      status: seg.status,
      studioId: seg.id,
    },
  }
}

function segmentsToEditorData(segments: StudioSegment[]): TimelineRow[] {
  return [
    {
      id: 'subtitle-track',
      actions: segments.map(segmentToAction),
    },
  ]
}

// onChange: merge start/end (và order) về StudioSegment[] — giữ text/speaker/status
function editorDataToSegments(
  rows: TimelineRow[],
  prev: StudioSegment[],
): StudioSegment[] {
  const byId = new Map(prev.map((s) => [String(s.id), s]))
  const actions = rows.find((r) => r.id === 'subtitle-track')?.actions ?? []
  return actions.map((a, index) => {
    const old = byId.get(a.id)
    return {
      id: old?.id ?? Number(a.id) || index + 1,
      start: a.start,
      end: a.end,
      text: old?.text ?? String(a.data?.text ?? ''),
      speaker: old?.speaker ?? '',
      status: old?.status ?? '',
    }
  })
}
```

**Effects tối thiểu:**

```ts
const effects: Record<string, TimelineEffect> = {
  subtitle: { id: 'subtitle', name: 'Subtitle' },
}
```

(Optional P1: `enter`/`leave` sync `activeSegmentId` highlight.)

---

## Kế hoạch triển khai (chi tiết task)

Tổng **~8h**. Làm theo thứ tự 5.1 → 5.6.

---

### 5.1 — Cài package & CSS — `0.5h`

**Mục đích:** dependency sẵn, import style 1 lần, pin version.

**Files:**

- `tool-reup-video/frontend/package.json`
- Entry CSS: `main.tsx` **hoặc** import trong wrapper timeline (ưu tiên scope Studio)

**Việc:**

- [ ] Từ `tool-reup-video/frontend`:
  ```bash
  npm install @keplar-404/react-timeline-editor @keplar-404/timeline-engine
  ```
- [ ] **Không** cài `@xzdarcy/react-timeline-editor` song song.
- [ ] Pin version trong `package.json` (tránh floating beta).
- [ ] Import CSS:
  ```ts
  import '@keplar-404/react-timeline-editor/dist/react-timeline-editor.css'
  ```
- [ ] Bọc root timeline class `studio-timeline-root` để override dark theme sau.

**Nghiệm thu:**

- [ ] `npm run build` / dev không lỗi resolve package.
- [ ] CSS load, không 404 asset.

---

### 5.2 — Data adapter pure functions — `0.75h`

**Mục đích:** map 2 chiều `StudioSegment[]` ↔ `TimelineRow[]` testable, không dính React.

**Files (gợi ý):**

- `features/studio/timelineAdapters.ts` (mới)  
  **hoặc** nhét đầu file `StudioTimelineEditor.tsx` nếu muốn ít file (ponytail).

**Việc:**

- [ ] `segmentToAction` / `segmentsToEditorData`.
- [ ] `editorDataToSegments(rows, prevSegments)` — **không** mất `text`/`speaker` khi chỉ đổi timing.
- [ ] Guard: `end >= start`; clamp `start >= 0`; optional clamp `end <= duration` nếu có `timelineDuration`.
- [ ] Id action = `String(seg.id)` ổn định.

**Nghiệm thu:**

- [ ] Round-trip: segments → editorData → segments giữ nguyên text/id khi chỉ đổi start/end.
- [ ] Segment rỗng → `actions: []`, không crash.

---

### 5.3 — Component `StudioTimelineEditor` (shell + render block) — `2h` ✅

**Mục đích:** bọc `<Timeline />`, 1 track subtitle, nhìn gần wireframe (ruler + block tím + text).

**File mới:** `features/studio/StudioTimelineEditor.tsx`  
**Status:** Done — wired vào `Studio.tsx` để hiển thị; playhead 2-way full → 5.4.

**Props gợi ý (tối thiểu):**

```ts
type StudioTimelineEditorProps = {
  segments: StudioSegment[]
  currentTime: number
  timelineDuration: number
  isPlaying: boolean
  activeSegmentId: number | null
  onSegmentsChange: (segments: StudioSegment[]) => void
  onSeek: (time: number) => void
  onTogglePlay: () => void
  onSelectSegment?: (id: number | null) => void
}
```

**Việc:**

- [ ] `useState`/`useMemo` `editorData` từ `segments`; khi `segments` đổi từ ngoài (table/context) → sync editorData (tránh loop: so sánh start/end/id).
- [ ] `<Timeline editorData={...} effects={...} onChange={...} />`.
- [ ] Scale theo duration (gợi ý research):
  ```ts
  const minScaleCount = 20
  const scale = Math.max(0.5, timelineDuration / minScaleCount)
  const scaleWidth = 100 // hoặc 160
  const scaleSplitCount = 10 // snap  scale/10
  ```
- [ ] `gridSnap`, `autoScroll` bật.
- [ ] `getActionRender(action)`: pill purple/indigo, text truncate `action.data?.text`, highlight nếu `Number(action.id) === activeSegmentId`.
- [ ] `getScaleRender`: format `M:SS` / `MM:SS` (reuse `formatTime` nếu fit).
- [ ] `rowHeight` ~ 28–36px; `startLeft` đủ chỗ label track nếu có.
- [ ] Tắt `enableRowDrag`, `enableCrossRowDrag`.
- [ ] Empty state: không segment → timeline ruler vẫn hiện, message nhỏ “Chưa có subtitle segment”.
- [ ] (Optional P1) Row thứ 2 `video-track`: 1 action full `[0, duration]`, `movable: false`, `flexible: false`, render strip xám/placeholder “Video” — **không** bắt buộc filmstrip canvas.

**Nghiệm thu:**

- [ ] Project có transcript: các block xuất hiện đúng tỉ lệ thời gian.
- [ ] Text segment đọc được trên block (hoặc tooltip).
- [ ] Dark theme không “trắng chói” default lib (override cơ bản OK).

---

### 5.4 — Đồng bộ playhead ↔ video ↔ context — `2h` ✅

**Mục đích:** play/seek nhất quán; không jitter 2 chiều.  
**Status:** Done — video master khi play (rAF); seek một chiều từ timeline; `onEnded` pause.

**Files:**

- `StudioTimelineEditor.tsx` (ref `TimelineState`)
- `pages/Studio.tsx` (đã có `videoRef`, `setCurrentTime`, `setIsPlaying`)
- `StudioVideoPlayer.tsx` chỉ khi cần `controls` / imperative seek helper

**Pattern khuyến nghị (MVP):**

| Nguồn | Hành vi |
|---|---|
| User play video native | `onTimeUpdate` → `setCurrentTime` → `timelineRef.setTime(t)` nếu `\|Δ\| > 0.05–0.1s` |
| User kéo playhead / click ruler | `onCursorDrag` / `onClickTimeArea` → `setCurrentTime` + `video.currentTime = t` |
| User click block | seek tới `action.start` (giống `onSeekSegment`) |
| Engine tick (nếu dùng `play()` engine) | `listener.on('setTimeByTick')` → sync video |

**Việc:**

- [ ] `timelineRef = useRef<TimelineState>(null)`.
- [ ] Khi `currentTime` đổi từ video: `timelineRef.current?.setTime(currentTime)` với threshold chống loop.
- [ ] `onCursorDrag` / `onCursorDragEnd` / `onClickTimeArea` → `onSeek(time)`.
- [ ] Ở `Studio.tsx`: `onSeek` đã set state; đảm bảo `videoRef.current.currentTime = time` (hiện DIY `setCurrentTime` — **kiểm tra** đã seek video chưa; nếu chưa thì bổ sung 1 chỗ duy nhất).
- [ ] Play/pause: giữ nút DIY trên timeline **hoặc** dựa native controls player; đồng bộ `isPlaying`.
- [ ] Không gọi `setTime` mỗi frame nếu delta nhỏ (tránh giật).

**Nghiệm thu:**

- [ ] Play video → playhead chạy mượt.
- [ ] Kéo playhead → video seek đúng giây.
- [ ] Click ruler → seek.
- [ ] Click block sub → video nhảy `start`, overlay sub đúng đoạn.
- [ ] Không ping-pong `currentTime` (console log không spam set).

---

### 5.5 — Drag + Resize → cập nhật segments — `1.75h` ✅

**Mục đích:** đúng ý “kéo thả / chỉnh sub trên timeline”.  
**Status:** Done — onChange → updateSegments; min duration; snap ~0.1s; no re-sync mid-drag.

**Việc:**

- [ ] `onChange={(data) => { const next = editorDataToSegments(data, segments); onSegmentsChange(next) }}`.
- [ ] `onSegmentsChange` = `updateSegments` từ context → `isDirty` + localStorage path hiện có.
- [ ] Action `movable: true`, `flexible: true`.
- [ ] (Optional) `onActionMoveEnd` / `onActionResizeEnd` log hoặc force re-sync table.
- [ ] Snap: `gridSnap` ~ 0.1s (với scale split) — đủ chỉnh sub.
- [ ] Chặn overlap **không bắt buộc** Day 5 (ponytail); nếu dễ: chỉ soft allow overlap.
- [ ] Sau drag: `StudioSegmentsTable` hiển thị `start/end` mới (table đang đọc `segments` props → tự update).
- [ ] Subtitle overlay trên video vẫn theo `currentTime` + segments đã sửa.

**Nghiệm thu:**

- [ ] Kéo block sang phải → `start/end` tăng; table cập nhật.
- [ ] Resize mép phải → `end` đổi; play qua đoạn thấy overlay đúng cửa sổ mới.
- [ ] Refresh: nếu segments persist localStorage/context path hiện có vẫn giữ (không regress).
- [ ] Không mất text khi chỉ move/resize.

---

### 5.6 — Wire `Studio.tsx` + theme + QA — `1h` ✅

**Mục đích:** thay DIY, dọn props, verify end-to-end theo wireframe tối thiểu.  
**Status:** Done — `StudioTimelineEditor` wired; DIY `StudioTimeline.tsx` deleted; dark purple theme; seek helper.

**Files:**

- `pages/Studio.tsx` — `StudioTimelineEditor` + `seekToTime`
- ~~`StudioTimeline.tsx`~~ — **deleted**
- `styles/global.css` — `.studio-timeline-root` overrides

**Việc:**

- [x] Wire `StudioTimelineEditor` (segments, currentTime, seek, play/pause, updateSegments).
- [x] Click action/row/ruler → seek frame.
- [x] Dark theme: action `#7c5cff`, active primary, grab/ew-resize cursors.
- [x] Height timeline compact (~88px + transport); table vẫn thấy.
- [x] Không đụng Export modal / operations.
- [x] Xóa DIY timeline.

**Nghiệm thu tổng Day 5:**

- [x] Layout: player trên, timeline giữa, segments table dưới.
- [x] Ruler + playhead + block sub hiển thị.
- [x] Drag/resize hoạt động và state đồng bộ.
- [x] Play/seek đồng bộ video.
- [x] Build/lint pass.

---

## Phân bổ giờ (tóm tắt)

| # | Task | Giờ |
|---|---|---:|
| 5.1 | Cài package + CSS + pin | 0.5 |
| 5.2 | Adapter `StudioSegment` ↔ `TimelineRow` | 0.75 |
| 5.3 | `StudioTimelineEditor` shell + render + scale | 2.0 |
| 5.4 | Sync playhead ↔ video ↔ context | 2.0 |
| 5.5 | Drag / resize → `updateSegments` | 1.75 |
| 5.6 | Wire Studio.tsx + theme + QA | 1.0 |
| **Tổng** | | **8.0** |

---

## Out of scope (cố ý)

| Hạng mục | Ghi chú |
|---|---|
| Inline edit text trong table | Day 6 |
| Inspector Font/Style/Position/Animation | Wireframe panel phải — Day 7+ |
| Cut / blade split segment | P2 research; không chặn MVP |
| Loop zone, TransportBar full | Optional sau |
| Filmstrip thumbnail generator | Nặng; stub track video là đủ |
| Multi-track drag cross-row | Tắt |
| Backend PATCH studio draft UI | Day 4 deferred |
| Undo/redo timeline | Chưa |
| `@xzdarcy` package | Không dùng |

---

## Rủi ro & mitigation

| Rủi ro | Mitigation |
|---|---|
| Mix xzdarcy + keplar | Chỉ 1 package line keplar-404 |
| Jitter sync video/timeline | Threshold Δt 0.05–0.1s; một hướng master rõ |
| CSS lib đè Tailwind | Scope `.studio-timeline-root` |
| `onChange` làm mất text | `editorDataToSegments` merge từ `prev` |
| Controlled loop segments ↔ editorData | Compare serialized start/end/ids trước `setState` |
| Nhiều segment (80+) | `getActionRender` nhẹ; không heavy React tree trong mỗi block |
| Fork beta | Pin version; core drag/resize API ổn theo research |

---

## Checklist tích hợp (copy khi code)

```text
[x] npm i @keplar-404/react-timeline-editor @keplar-404/timeline-engine  (5.1, pin 1.0.11)
[x] Import CSS  (main.tsx)
[x] timelineAdapters  (timelineAdapters.ts)
[x] StudioTimelineEditor.tsx  (5.3)
[x] getActionRender (purple + text)
[x] scale / gridSnap / autoScroll theo duration
[x] ref TimelineState + setTime sync  (5.4 video master + threshold)
[x] onCursorDrag / onClickTimeArea / onClickRow → seek video  (5.4)
[x] onChange → updateSegments  (5.5 drag/resize commit)
[x] onClickActionOnly → seek frame
[x] Thay StudioTimeline trong Studio.tsx  (5.6)
[x] Dark theme scoped  (#7c5cff blocks, primary active)
[x] Xóa DIY StudioTimeline.tsx
[x] Manual: drag, resize, play, click block, table timing
[x] Build / tsc pass
```

---

## Manual QA script

1. Mở project có `transcript_segments` → Studio.  
2. Timeline hiện N block tương ứng N segment.  
3. Play video → playhead chạy; sub overlay vẫn đúng.  
4. Pause → kéo playhead → video + time label đổi.  
5. Kéo 1 block sang phải ~2s → table Start/End đổi; play lại đoạn đó overlay đúng.  
6. Resize mép trái block → start mới; không mất text.  
7. Click block → video seek đầu segment; row table active (nếu đã wire active id).  
8. Project không segment → empty state, không crash.  
9. Export path cũ vẫn mở được (không regress Day 4).

---

## Liên kết

| Tài liệu | Path / URL |
|---|---|
| Research lib | `tian-context/libbrary/REACT_TIMELINE_EDITOR.md` |
| Plan tổng | `tian-context/features/localization/STUDIO_SUBTITLE_BREAKDOWN.md` |
| Wireframe | `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png` |
| Docs fork | https://react-timeline-editor-flax.vercel.app/docs/timeline-editor |
| DIY hiện tại | `tool-reup-video/frontend/src/features/studio/StudioTimeline.tsx` |
| Segment type | `tool-reup-video/frontend/src/features/studio/studioSegmentStore.ts` |

---

## Kết luận Day 5

Day 5 **không** chỉ “vẽ block tĩnh lên lib”, mà chốt **tương tác timeline subtitle**: install keplar-404 → map data → render track → sync video → **drag/resize ghi lại segments**. Table text edit và inspector style để ngày sau. Filmstrip/cut/loop là bonus, không chặn done.
