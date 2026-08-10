# Day 5 — Timeline Integration

Thay custom `StudioTimeline` bằng **`@keplar-404/react-timeline-editor`** để kéo/thả và resize đoạn subtitle trên timeline, đồng bộ với video player.

## Documents

| File | Nội dung |
|---|---|
| [Day_5.md](./Day_5.md) | Mục tiêu, scope, map wireframe, kế hoạch 5.1–5.6, rủi ro, QA |
| [TASKS.md](./TASKS.md) | Checklist task card ngắn khi code |

## Inputs

- Research: `../../libbrary/REACT_TIMELINE_EDITOR.md`
- Plan gốc: `../localization/STUDIO_SUBTITLE_BREAKDOWN.md` (Ngày 5; drag gộp từ Ngày 7)
- Wireframe: `../../../tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png`

## Outcome

User chỉnh **timing subtitle** trên timeline (move/resize), playhead sync video, segments state cập nhật. Text edit table = Day 6; style inspector = Day 7+.

## Status (2026-08-07)

| Task | Status |
|---|---|
| 5.1 Install packages | ✅ |
| 5.2 Adapters | ✅ |
| 5.3 StudioTimelineEditor shell | ✅ |
| 5.4 Playhead / video sync | ✅ |
| 5.5 Drag & resize | ✅ |
| 5.6 Integrate + theme + QA | ✅ |

**Code:** `tool-reup-video/frontend` — `StudioTimelineEditor`, `timelineAdapters`, CSS `.studio-timeline-root`. DIY `StudioTimeline.tsx` removed.
