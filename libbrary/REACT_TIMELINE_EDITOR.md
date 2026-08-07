# Research: React Timeline Editor

> **Ngày research:** 2026-08-07  
> **Mục đích:** Chuẩn bị Day 5 — thay/đồng bộ custom timeline + player trong Studio bằng thư viện timeline editor.  
> **Docs chính (user link):** [react-timeline-editor-flax.vercel.app/docs/timeline-editor](https://react-timeline-editor-flax.vercel.app/docs/timeline-editor)  
> **Repo / fork docs:** [keplar-404/react-timeline-editor](https://github.com/keplar-404/react-timeline-editor)  
> **Gốc (upstream):** [@xzdarcy/react-timeline-editor](https://github.com/xzdarcy/react-timeline-editor) · demo cũ: [zdarcy.com](https://zdarcy.com/)  
> **Studio hiện tại:** `tool-reup-video/frontend/src/features/studio/StudioVideoPlayer.tsx` + `StudioTimeline.tsx`

---

## 1. Thư viện là gì?

**React Timeline Editor** là component React để dựng **timeline animation / video editor**: nhiều track (row), action block kéo–resize, ruler zoom, playhead, và **playback engine** tách riêng.

Có **hai dòng package** liên quan:

| | Package UI | Package engine | Ghi chú |
|---|---|---|---|
| **Upstream** | `@xzdarcy/react-timeline-editor` | (gộp trong package) | Bản gốc, API “classic” |
| **Fork (docs Vercel)** | `@keplar-404/react-timeline-editor` | `@keplar-404/timeline-engine` | **Mở rộng**: row drag, cross-row drag, cut/blade, TransportBar, LoopZone, `useTimelinePlayer` |

**Khuyến nghị Day 5:** dùng **fork `@keplar-404/*`** vì:

1. URL docs team đang đọc là bản fork.  
2. Có sẵn Transport controls + cut + loop — sát NLE-lite.  
3. Engine tách package → sync video `<video>` / Audio dễ hơn.  
4. Plan `STUDIO_SUBTITLE_BREAKDOWN` ghi `@xzdarcy/...` — **cùng họ API**, fork là superset; nếu cài xzdarcy thuần sẽ **thiếu** Cut/Transport/Loop.

> Ghi rõ trong PR: “base xzdarcy architecture; runtime package = keplar-404 fork”.

---

## 2. Cài đặt

```bash
# Từ tool-reup-video/frontend
npm install @keplar-404/react-timeline-editor @keplar-404/timeline-engine
```

Import CSS (bắt buộc nếu muốn style mặc định):

```ts
import '@keplar-404/react-timeline-editor/dist/react-timeline-editor.css'
```

**Peer:** React 18+. TypeScript types đi kèm.

---

## 3. Mô hình dữ liệu (core)

Ba type chính (từ engine):

### 3.1 `TimelineRow` — một track

```ts
interface TimelineRow {
  id: string
  actions: TimelineAction[]
  classNames?: string[]
  selected?: boolean
  flexy?: boolean   // chiều cao linh hoạt
}
```

### 3.2 `TimelineAction` — một block trên track

```ts
interface TimelineAction {
  id: string
  start: number      // giây
  end: number        // giây
  effectId: string   // trỏ vào effects map
  movable?: boolean  // default true — kéo ngang
  flexible?: boolean // default true — resize left/right
  minStart?: number
  maxEnd?: number
  style?: CSSProperties
  className?: string
  data?: any         // payload custom (text segment, segmentId, ...)
}
```

### 3.3 `TimelineEffect` — “loại” action + lifecycle playback

```ts
interface TimelineEffect {
  id: string
  name: string
  source?: {
    start?:  (p: EffectSourceParam) => void  // play khi đã đứng trong range
    enter?:  (p: EffectSourceParam) => void  // playhead vào range
    update?: (p: EffectSourceParam) => void  // mỗi frame trong range
    leave?:  (p: EffectSourceParam) => void  // ra khỏi range
    stop?:   (p: EffectSourceParam) => void  // pause trong range
  }
}
```

| Hook | Khi nào | Use-case Studio |
|---|---|---|
| `start` | Bắt đầu play **đang** trong block | Resume audio đúng offset |
| `enter` | Playhead **vào** block | Highlight segment / show subtitle |
| `update` | Mỗi tick trong block | Sync frame (lottie, …) |
| `leave` | Playhead **ra** block | Clear highlight |
| `stop` | Pause trong block | Pause media phụ |

---

## 4. Component chính: `<Timeline />`

### 4.1 Minimal

```tsx
import { useState } from 'react'
import {
  Timeline,
  type TimelineRow,
  type TimelineEffect,
} from '@keplar-404/react-timeline-editor'
import '@keplar-404/react-timeline-editor/dist/react-timeline-editor.css'

const effects: Record<string, TimelineEffect> = {
  subtitle: { id: 'subtitle', name: 'Subtitle segment' },
}

export function BasicTimeline() {
  const [data, setData] = useState<TimelineRow[]>([
    {
      id: 'subtitle-track',
      actions: [
        { id: 'seg-1', start: 0, end: 2.5, effectId: 'subtitle', data: { text: 'Hello' } },
        { id: 'seg-2', start: 2.5, end: 5, effectId: 'subtitle', data: { text: 'World' } },
      ],
    },
  ])

  return (
    <Timeline
      editorData={data}
      effects={effects}
      onChange={setData}
      autoScroll
      gridSnap
    />
  )
}
```

### 4.2 Props quan trọng (tóm tắt)

#### Bắt buộc

| Prop | Type | Ý nghĩa |
|---|---|---|
| `editorData` | `TimelineRow[]` | Tracks + actions |
| `effects` | `Record<string, TimelineEffect>` | Map effect |

#### Scale / layout

| Prop | Default | Ý nghĩa |
|---|---:|---|
| `scale` | `1` | Số **giây** mỗi vạch scale lớn |
| `scaleWidth` | `160` | px mỗi vạch |
| `scaleSplitCount` | `10` | Số ô con / vạch (snap = `scale / scaleSplitCount`) |
| `minScaleCount` | `20` | Số vạch tối thiểu (kéo dài ruler) |
| `maxScaleCount` | `∞` | Trần vạch |
| `startLeft` | `20` | Lề trái ruler (px) |
| `rowHeight` | `32` | Cao 1 track (px) |

#### Tương tác

| Prop | Default | Ý nghĩa |
|---|---:|---|
| `gridSnap` | `false` | Snap grid |
| `dragLine` | `false` | Snap theo edge block khác |
| `autoScroll` | `false` | Auto-scroll khi drag gần mép |
| `disableDrag` | `false` | Khóa mọi drag action |
| `hideCursor` | `false` | Ẩn playhead |
| `autoReRender` | `true` | Re-render khi data/cursor đổi |
| `enableRowDrag` | `false` | Kéo đổi thứ tự track |
| `enableCrossRowDrag` | `false` | Kéo block sang track khác |
| `enableGhostPreview` | `true` | Ghost khi cross-row drag |
| `getGhostPreview` | — | Custom ghost UI |
| `engine` | built-in | Inject `ITimelineEngine` custom |

#### Render custom

| Prop | Ý nghĩa |
|---|---|
| `getActionRender(action, row)` | UI trong block (text segment, màu…) |
| `getScaleRender(scale)` | Label ruler (`0:00`, `0:05`…) |

#### Callbacks (edit)

| Prop | Ý nghĩa |
|---|---|
| `onChange(editorData)` | Sau move/resize/row-drag; return `false` → **không** sync engine |
| `onActionMoveStart/Moving/MoveEnd` | Kéo block; Moving return `false` chặn |
| `onActionResizeStart/Resizing/ResizeEnd` | Resize; dir `'left' \| 'right'` |
| `onClickRow` / `onClickAction` / `onClickActionOnly` | Click (Only = không kèm drag) |
| `onDoubleClickRow` / `onDoubleClickAction` | Double-click |
| `onContextMenuRow` / `onContextMenuAction` | Right-click |
| `onCursorDragStart/Drag/DragEnd` | Kéo playhead |
| `onClickTimeArea(time, e)` | Click ruler; return `false` chặn seek |
| `onRowDragStart` / `onRowDragEnd` | Đổi thứ tự track |
| `onScroll` | Sync scroll ngang/dọc (overlay Cut/Loop) |
| `getAssistDragLineActionIds` | Chọn block nào tham gia drag-line |

### 4.3 Ref: `TimelineState`

```ts
const ref = useRef<TimelineState>(null)

ref.current?.play({ autoEnd: true })
ref.current?.pause()
ref.current?.setTime(3.5)
ref.current?.getTime()
ref.current?.setPlayRate(1.5)
ref.current?.setScrollLeft(0)
ref.current?.setScrollTop(0)
ref.current?.reRender()
ref.current?.listener.on('setTimeByTick', ({ time }) => { ... })
```

| Method | Mô tả |
|---|---|
| `play({ toTime?, autoEnd?, runActionIds? })` | Phát; có thể giới hạn action |
| `pause()` | Dừng |
| `setTime` / `getTime` | Seek / đọc (giây) |
| `setPlayRate` / `getPlayRate` | Tốc độ |
| `reRender` | Gọi `update` effect tại thời điểm hiện tại |
| `setScrollLeft` / `setScrollTop` | Scroll programmatic |
| `listener` | Emitter events engine |
| `isPlaying` / `isPaused` | Cờ trạng thái |

---

## 5. Playback engine (`@keplar-404/timeline-engine`)

Engine **không phụ thuộc React**. Timeline UI có engine built-in; có thể tạo riêng:

```ts
import { TimelineEngine } from '@keplar-404/timeline-engine'

const engine = new TimelineEngine()
engine.effects = { /* ... */ }
engine.data = [ /* rows */ ]

engine.on('setTimeByTick', ({ time }) => { /* sync video */ })
engine.play({ autoEnd: true })
engine.pause()
engine.setTime(12)
```

### Events

| Event | Khi | Hủy bằng `return false`? |
|---|---|---|
| `setTimeByTick` | Mỗi frame khi play | Không |
| `beforeSetTime` / `afterSetTime` | Trước/sau `setTime` | before: **có** |
| `beforeSetPlayRate` / `afterSetPlayRate` | Đổi rate | before: **có** |
| `play` / `paused` / `ended` | Lifecycle | Không |

**Pattern production (docs):** effect `source` gắn Howler audio / Lottie — tương tự có thể gắn **HTMLVideoElement.currentTime**.

---

## 6. Tính năng fork (không có / kém trên xzdarcy thuần)

### 6.1 Transport bar + `useTimelinePlayer`

```tsx
import { Timeline, TransportBar, useTimelinePlayer, formatTime, type TimelineState } from '@keplar-404/react-timeline-editor'

const timelineRef = useRef<TimelineState>(null)
const { play, pause, toggle, seek, state } = useTimelinePlayer(timelineRef, {
  loop: { enabled: true, start: 0, end: 10 },
})

// hoặc UI sẵn:
// <TransportBar timelineRef={timelineRef} />
// <Timeline ref={timelineRef} editorData={...} effects={...} />
```

### 6.2 Cut / Blade (`CutOverlay` + `splitActionInRow`)

- Overlay **sibling** của `<Timeline>` trong wrapper `position: relative`.  
- Geometry props (`scale`, `scaleWidth`, `startLeft`, `rowHeight`, …) **phải khớp** Timeline.  
- `splitActionInRow(data, rowId, actionId, cutTime)` → data immutable mới.  
- Thường `disableDrag={isCutMode}` khi bật blade.  
- Modifier phím (vd. giữ `c` / `Shift`) qua `config.keyboardModifier`.

### 6.3 Loop zone (`LoopZoneOverlay`)

- Overlay sibling; cần `scrollLeft` từ `onScroll` của Timeline.  
- Kết hợp `useTimelinePlayer({ loop: { enabled, start, end } })` để play lặp.

### 6.4 Row drag / Cross-row drag

- `enableRowDrag` — đổi thứ tự track.  
- `enableCrossRowDrag` + ghost — kéo subtitle block sang track khác (Day 5 có thể **tắt** nếu chỉ 1 track subtitle).

---

## 7. Grid snap

```
snapInterval = scale / scaleSplitCount
```

Ví dụ: `scale=1`, `scaleSplitCount=10` → snap **0.1s**.  
Phù hợp segment subtitle (độ chính xác 100ms).

`dragLine` bổ sung snap theo biên block khác (alignment multi-track).

---

## 8. Map sang Studio tool-reup-video (Day 5)

### 8.1 Hiện trạng

| Thành phần | File | Vai trò |
|---|---|---|
| Video | `StudioVideoPlayer.tsx` | Native `<video>` + subtitle overlay |
| Timeline DIY | `StudioTimeline.tsx` | Playhead + block pills click seek |
| Segments | `StudioSegmentsTable.tsx` + `StudioSegment` | `id, start, end, text, speaker` |
| State | `StudioContext` | `currentTime`, `isPlaying`, `setCurrentTime` |

### 8.2 Mapping dữ liệu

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
    data: { text: seg.text, speaker: seg.speaker, studioId: seg.id },
  }
}

function segmentsToEditorData(segments: StudioSegment[]): TimelineRow[] {
  return [{
    id: 'subtitle-track',
    actions: segments.map(segmentToAction),
  }]
}

// onChange → map ngược start/end (và order) về StudioSegment[]
```

**Effects gợi ý Day 5:**

```ts
const effects: Record<string, TimelineEffect> = {
  subtitle: {
    id: 'subtitle',
    name: 'Subtitle',
    // optional: enter/leave để sync activeSegment highlight
  },
  // sau: 'video' track full duration (immovable) nếu muốn track video
}
```

### 8.3 Đồng bộ video ↔ timeline engine

**Hướng A — Timeline là master khi play:**

```ts
// ref Timeline
useEffect(() => {
  const state = timelineRef.current
  if (!state) return
  const onTick = ({ time }: { time: number }) => {
    setCurrentTime(time)
    if (videoRef.current && Math.abs(videoRef.current.currentTime - time) > 0.05) {
      videoRef.current.currentTime = time
    }
  }
  state.listener.on('setTimeByTick', onTick)
  // cursor drag
  // onCursorDrag / onClickTimeArea → setCurrentTime + video.currentTime
  return () => state.listener.offAll() // hoặc off handler cụ thể
}, [])
```

**Hướng B — Video native controls master (hiện tại):**  
`onTimeUpdate` → `timelineRef.current?.setTime(t)` — **cẩn thận loop**: chỉ setTime khi delta lớn, hoặc pause engine khi user scrub video.

**Khuyến nghị Day 5 MVP:**  
- Dùng **engine play** + ẩn native controls video (hoặc disable) khi timeline play.  
- Giữ `StudioVideoPlayer` API; bên trong có thể `controls={false}` khi timeline owns transport.  
- `TransportBar` / `useTimelinePlayer` thay play button trên `StudioTimeline` hiện tại.

### 8.4 Thay thế component nào?

| Giữ | Thay / bọc |
|---|---|
| `StudioVideoPlayer` (API props ổn) | Nội bộ có thể bỏ custom playhead UI |
| `StudioSegmentsTable` | Vẫn; click row → `timelineRef.setTime` + `onChange` highlight |
| **`StudioTimeline` DIY** | **Thay bằng** wrapper `StudioTimelineEditor` dùng `<Timeline />` |
| Context `currentTime` / `isPlaying` | Vẫn là source of truth app; sync 2 chiều với engine |

### 8.5 Scope Day 5 hợp lý (đề xuất)

| Ưu tiên | Việc | Ghi chú |
|---|---|---|
| P0 | Cài package + CSS, 1 track subtitle từ segments | `onChange` → update segments start/end |
| P0 | Sync playhead ↔ `currentTime` ↔ video | `setTimeByTick` + cursor drag |
| P0 | `getActionRender` hiện text ngắn segment | Dark theme match shell |
| P1 | `gridSnap`, `autoScroll`, scale theo duration | `minScaleCount` đủ cover video length |
| P1 | Click action → select segment table | `onClickActionOnly` |
| P2 | CutOverlay split segment | Map `splitActionInRow` → split StudioSegment |
| P2 | TransportBar | Thay nút play DIY |
| P3 | Multi-track (video/audio), loop, row drag | Ngoài MVP Day 5 |

**Công thức scale theo duration (gợi ý):**

```ts
// Muốn ~ N vạch trên timeline width ~ W px
// scaleWidth cố định 100; scale (giây/vạch) ≈ duration / minScaleCount
const minScaleCount = 20
const scale = Math.max(0.5, durationSeconds / minScaleCount)
```

---

## 9. Checklist tích hợp code (Day 5)

```text
[ ] npm i @keplar-404/react-timeline-editor @keplar-404/timeline-engine
[ ] Import CSS global (main.tsx hoặc Studio entry)
[ ] Tạo features/studio/StudioTimelineEditor.tsx bọc <Timeline />
[ ] segmentsToEditorData / editorDataToSegments
[ ] onChange → updateSegments (StudioContext)
[ ] ref TimelineState + listener setTimeByTick → setCurrentTime + video
[ ] onCursorDrag / onClickTimeArea → seek video
[ ] getActionRender hiển thị text
[ ] Dark theme: override CSS variables / class
[ ] Tắt enableRowDrag / enableCrossRowDrag nếu 1 track
[ ] Thay StudioTimeline DIY trong pages/Studio.tsx
[ ] Manual: drag resize segment → table update; play → video + overlay
```

---

## 10. Rủi ro & lưu ý

1. **Hai package line (xzdarcy vs keplar-404)** — đừng mix import. Chọn 1.  
2. **Controlled data:** luôn `useState` + `onChange`; không mutate `editorData` in-place.  
3. **Geometry overlay:** Cut/Loop **phải** cùng `scale`, `scaleWidth`, `startLeft`, `rowHeight`.  
4. **Sync video:** naive 2-way dễ jitter; dùng threshold delta (0.05–0.2s) như Studio hiện tại.  
5. **Performance:** nhiều segment (100+) — lib claim scale tốt; vẫn virtualize-friendly; tránh `getActionRender` nặng.  
6. **CSS conflict:** Tailwind + CSS lib — bọc class scope `.studio-timeline-root`.  
7. **SSR:** Vite SPA OK; không SSR timeline DOM.  
8. **Beta fork:** README ghi beta một số advanced; core API ổn. Pin version trong package.json.  
9. **Thời gian là giây (number)** — Studio cũng dùng giây; không cần đổi ms.  
10. **`onChange` return false** chặn engine sync — dùng khi batch update từ ngoài.

---

## 11. So nhanh: DIY hiện tại vs lib

| | `StudioTimeline` DIY | React Timeline Editor |
|---|---|---|
| Drag/resize segment | Không | Có |
| Multi-track | Không | Có |
| Zoom/snap | Không | Có |
| Playhead scrub | Click bar | Cursor drag + click ruler |
| Engine playback | Video DOM | Engine + optional Transport |
| Cut / loop | Không | Fork có |
| Effort Day 5 | — | Thay bar DIY + wire data |

---

## 12. Link tham chiếu

| Nguồn | URL |
|---|---|
| Docs intro (Vercel) | https://react-timeline-editor-flax.vercel.app/docs/timeline-editor |
| Install | https://react-timeline-editor-flax.vercel.app/docs/timeline-editor/getting-started/installation |
| Landing | https://react-timeline-editor-flax.vercel.app/ |
| Fork GitHub | https://github.com/keplar-404/react-timeline-editor |
| Docs source (guide) | `packages/document/docs/en/guide/` trong repo fork |
| Props type source | `packages/timeline/src/interface/timeline.ts` |
| Upstream xzdarcy | https://github.com/xzdarcy/react-timeline-editor |
| npm UI | https://www.npmjs.com/package/@keplar-404/react-timeline-editor |
| npm engine | https://www.npmjs.com/package/@keplar-404/timeline-engine |
| Plan Day 5 | `tian-context/features/localization/STUDIO_SUBTITLE_BREAKDOWN.md` |

---

## 13. Kết luận research

- Thư viện **đúng fit Day 5**: multi-action timeline, drag/resize, scale, playhead, engine sync media.  
- **Nên dùng fork `@keplar-404`** (đúng docs đã mở) + pin version; coi xzdarcy là gốc kiến trúc.  
- Day 5 MVP: **1 track subtitle** + sync video + `onChange` timing; Cut/Transport/Loop là P2.  
- Giữ `StudioVideoPlayer` public API; thay `StudioTimeline` DIY bằng wrapper lib.  
- Map `StudioSegment` ↔ `TimelineAction` qua `data` + `start`/`end`.

Khi bắt đầu code Day 5: cài package → `StudioTimelineEditor.tsx` → wire `Studio.tsx` → sync video.
