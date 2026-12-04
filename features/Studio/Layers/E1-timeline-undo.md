# E1: Timeline mới + Undo/Redo + Phím tắt (FE)

> Plan: §2.1, §2.4, §3.6. Phụ thuộc: không.
> Mục tiêu: thay `@xzdarcy/react-timeline-editor` bằng timeline tự viết theo OpenReel, **giữ nguyên mọi tính năng đang có**. Chưa có layer, chưa đổi contract.

**Code hiện tại:** `frontend/src/features/studio/StudioTimelineEditor.tsx`, `timelineAdapters.ts`.
**Tham khảo OpenReel:** `apps/web/src/components/editor/timeline/*`, `packages/core/src/actions/action-history.ts`.

## T1.0 Chuẩn bị
- [x] Nhánh mới, chạy baseline `npx vitest run` + `npm run build`, ghi số test fail sẵn.
- [x] Liệt kê đủ tính năng timeline hiện có (đọc `StudioTimelineEditor.tsx`) thành checklist để nghiệm thu T1.7.

**Kết quả T1.0**
- Nhánh `feat/studio-timeline-v2` tạo từ `develop` (a4f16cdb). Brief ghi `main` nhưng `main` chậm 703 commit, user đã chốt dùng `develop`. 9 file Windows-only giữ nguyên.
- Baseline vitest (`NODE_OPTIONS=--no-experimental-webstorage`): **13 test fail / 2717 pass**, 7 file fail: `App.lazyRoutes`, `App`, `LegalDocument` (2), `readVideoFps`, `AiStudioRoutes`, `seoCrawlFiles` (2, CRLF), `publicA11y` (9).
- Baseline `npm run build`: **fail sẵn ở `tsc`, 3 lỗi**, cùng ở `src/features/ai-studio/enhance/readVideoFps.ts` (máy local thiếu module `mp4box`).

**Checklist tính năng timeline cũ (nghiệm thu ở T1.7)**
1. Nút phát/dừng. Nếu đang ở cuối video thì quay về 0 rồi phát. Đầu phát nằm ngoài màn hình thì cuộn tới.
2. Nút tách + Ctrl/Cmd+B (đang tắt bằng `TIMELINE_SPLIT_ENABLED=false`): ưu tiên tách phụ đề, rồi mới tới dub; vị trí tách lấy từ đầu phát thật.
3. Nút lật ngang (flip), nút khung hình (`StudioCanvasControl`), nút tốc độ phát (`StudioSpeedControl`).
4. Đồng hồ: thời gian hiện tại (10 Hz, không render lại timeline) / tổng thời lượng.
5. Zoom 1–32x: nút −/+ (bước 2^0.25), thanh trượt log2, nút "Vừa"/`Nx` để về vừa màn hình. Ctrl/Cmd+lăn chuột zoom quanh vị trí chuột. Nút zoom giữ đầu phát làm tâm (nếu đang thấy), nếu không thì giữ giữa màn hình. Đổi kích thước khung thì giữ điểm giữa.
6. Tên hàng: "Phụ đề"; "Lồng tiếng" (đang tắt bằng `DUB_AUDIO_LAYER_ENABLED=false`).
7. Chưa có phụ đề thì hiện chữ trống.
8. Thước thời gian: vạch lớn có nhãn `formatTimelineScale`, mỗi khoảng chia 10 vạch nhỏ. Độ dài track đúng bằng video (không có đuôi trống). Cuộn không vượt quá cuối.
9. Đầu phát chạy theo video (sai số 0,05s), cập nhật trực tiếp không qua React. Không đồng bộ khi đang kéo đầu phát hoặc kéo clip.
10. Tự cuộn: lúc phát, đầu phát chạm mép phải (40px) hoặc ra sau mép trái thì cuộn để đầu phát ở 15%. Lúc dừng mà tua ra ngoài màn hình (±30px) thì cuộn để ở 30%. Bấm phát khi đầu phát ngoài màn hình thì cuộn tới.
11. Kéo đầu phát để tua. Bấm thước để tua và bỏ chọn. Bấm vùng trống của hàng để tua và bỏ chọn.
12. Bấm clip để chọn (phụ đề: tô sáng + `onSelectSegment`; dub: `onSelectVoice`). Bấm đúp để chọn, tua về đầu clip và cuộn tới.
13. Bắt đầu phát thì bỏ chọn clip đã bấm tay (đầu phát dẫn đường).
14. Kéo clip: không chồng lên clip khác, nằm trong [0, thời lượng]. Kéo mép trái/phải: tối thiểu 0,05s, không lấn clip bên cạnh, nằm trong thời lượng. Bắt đầu kéo thì dừng phát. Thả chuột thì ghi qua `onSegmentsChange`/`onDubSegmentsChange`, chỉ khi thời gian thật sự đổi. Đổi độ dài clip dub sẽ đổi `speedRatio` (adapter).
15. Hiển thị clip: chữ (hoặc `#id`), tooltip là chữ + khoảng thời gian. Phụ đề tô sáng khi được chọn hoặc là `activeSegmentId`. Clip dub hiện nhãn `fit`/`over`/trạng thái. Ở tab Dịch, clip dub đang focus hoặc đang phát được làm nổi (`raised`).
16. Clip đang chọn có tay nắm `||` để kéo đổi độ dài, rê chuột vào tay nắm thì đổi màu.
17. Cuộn ngang bằng thanh cuộn hoặc trackpad.

## T1.1 Khung timeline + store
- [x] `timelineStore` (Zustand hoặc context sẵn có): zoom 1–32x, cuộn ngang, pixel/giây.
- [x] Component: `TimeRuler`, `Playhead` (dùng `translateX`), `TrackLane`, `ClipItem`.
- [x] Ctrl+lăn chuột để zoom, lăn chuột để cuộn.

**Kết quả T1.1**
- File mới trong `frontend/src/features/studio/timeline/`: `timelineStore.ts`, `timelineGeometry.ts`, `TimeRuler.tsx`, `Playhead.tsx`, `TrackLane.tsx`, `ClipItem.tsx`.
- Repo không có Zustand nên `timelineStore` là một hook: zoom giữ trong state React (vì đổi layout), còn vị trí cuộn là `scrollLeft` của khung cuộn (không re-render). Vẫn dùng lại `getTimelineMetrics` / `timelineMaxScroll` / `timelineScrollFor*` trong `studioUtils.ts`.
- Lắng nghe wheel bằng listener native (`passive: false`): Ctrl/Cmd+lăn thì zoom quanh vị trí chuột, lăn dọc thì cuộn ngang.
- Test: `timeline/timelineGeometry.test.ts` 6/6 pass.

## T1.2 Đồng bộ với video
- [x] Đầu phát chạy theo `currentTime` của video, bấm ruler để tua.
- [x] Tự cuộn khi đầu phát ra khỏi màn hình lúc đang phát.

**Kết quả T1.2**
- `StudioTimelineEditor.tsx` được viết lại. Đầu phát đăng ký `playhead.subscribe` và ghi thẳng `transform: translateX()`, không render lại. Bấm hoặc kéo trên thước, hay kéo tay nắm đầu phát, đều tua (dùng pointer capture).
- Giữ nguyên luật tự cuộn cũ: lúc phát dùng neo 15% khi đầu phát chạm mép phải 40px hoặc ra sau mép trái. Lúc dừng mà tua ra ngoài ±30px thì neo 30%. Bấm phát khi đầu phát ngoài màn hình thì cuộn tới.
- Test: `StudioTimelineEditor.test.tsx` (case bấm thước tua đúng giây) pass.

## T1.3 Hai hàng cũ (phụ đề / dub)
- [x] Đổ segment phụ đề và clip dub vào 2 hàng như hiện tại (dùng lại `timelineAdapters.ts`).
- [x] Chọn segment, màu theo trạng thái giọng, kéo/resize segment như cũ.
- [x] Kéo/resize chạy bằng `requestAnimationFrame`, thả chuột mới ghi state.

**Kết quả T1.3**
- `timelineAdapters.ts` tự khai báo `TimelineAction` / `TimelineRow`, không lấy từ thư viện nữa. Các hàm chuyển đổi giữ nguyên, hàng dub vẫn bật/tắt theo `DUB_AUDIO_LAYER_ENABLED`.
- Luật kéo/resize chép đúng như cũ vào `timelineGeometry.ts` (`dragClipRange`): không chồng clip, tối thiểu 0,05s, nằm trong thời lượng. Vượt luật thì clip đứng ở vị trí hợp lệ cuối cùng.
- Trong lúc kéo chỉ ghi `left`/`width` lên DOM mỗi frame rAF. Thả chuột thì gọi `onSegmentsChange` đúng 1 lần. Bấm mà không di chuột (dưới 3px) thì tính là chọn. Bấm đúp thì chọn và tua.
- CSS: bỏ các rule `.timeline-editor-*` trong `global.css`, thay bằng `.studio-timeline-ruler/lane/clip/playhead`, chỉ dùng token `--studio-tl-*`.
- Test: `StudioTimelineEditor.test.tsx` 5/5 pass (kéo = 1 lần ghi, chặn chồng clip, bấm = chọn, Delete, thước). `timelineAdapters.dubLeadIn.test.ts` pass.

## T1.4 Undo/Redo
- [x] `history`: `undoStack` / `redoStack` trong RAM, tối đa 100 bước.
- [x] Mỗi bước: `{ label, edits: [{ target, before, after }] }`, kéo một lần = 1 bước.
- [x] Undo áp `before`, redo áp `after`, rồi lưu như một lần sửa bình thường (sửa câu thoại → `segmentUpdates` đúng câu đó).
- [x] Không đưa vào lịch sử: chạy dịch / TTS / tải file.
- [x] Bấm Ctrl+Z nhanh nhiều lần: mỗi lần lùi 1 bước trên state FE, lần lưu gom theo debounce.

**Kết quả T1.4**
- File mới `studioEditHistory.ts` (theo cách của `action-history.ts` OpenReel): `createEditHistory(100)`, `diffById`, `applyEdits`. `target = { list: 'transcript' | 'translate' | 'dub', id }`.
- `StudioContext.tsx`: các hàm `updateSegments` / `updateTranslatedSegments` / `updateTranslatedSegment` / `updateDubSegments` tự ghi bước khi có phần tử đổi. Thêm `undoEdit()` / `redoEdit()`. Lịch sử được xóa khi đổi project. Truyền `{ history: false }` thì không ghi.
- Không ghi lịch sử với: kết quả dịch / TTS / tải file (các luồng này set state trực tiếp, không qua hàm trên), dub seed `asGenerated`, và rút gọn câu trong luồng TTS (`Studio.tsx`, truyền `{ history: false }`).
- Lưu: undo/redo gọi lại các hàm update như một lần sửa thường, nên bản dịch đi qua `listChanges` và chỉ gửi `segmentUpdates` của đúng câu đó. Transcript có thêm một guard: bỏ qua snapshot đã cũ (giống guard của bản dịch), nên Ctrl+Z dồn dập không bắn mỗi lần một PATCH. Bản dịch và dub vẫn dùng debounce có sẵn.
- Test: `studioEditHistory.test.ts` 9/9 pass. `StudioContext.undo.test.tsx` 4/4 pass (undo/redo gửi đúng 1 câu, undo một lần xóa, 3 lần Ctrl+Z nhanh chỉ ra 1 PATCH, `history:false` thì không undo được).

## T1.5 Phím tắt
- [x] Space (phát/dừng), Ctrl+Z / Ctrl+Y (Ctrl+Shift+Z), Delete, ←/→ (1 khung hình).
- [x] Bỏ qua khi đang gõ trong ô nhập. Cập nhật `StudioShortcutHelp.tsx`, chữ qua `t()`.

**Kết quả T1.5**
- `Studio.tsx`, trong handler phím có sẵn (đã bỏ qua INPUT/TEXTAREA/contentEditable): thêm Ctrl/Cmd+Z (undo), Ctrl/Cmd+Y và Ctrl/Cmd+Shift+Z (redo), ←/→ (dừng phát rồi tua ±1/30s; hệ thống chưa có fps của video nên tạm lấy 30 fps). Phím đã bị overlay blur/logo xử lý (`defaultPrevented`) thì bỏ qua.
- `StudioTimelineEditor.tsx`: phím Delete xóa phân đoạn phụ đề người dùng đã bấm chọn trên timeline, qua prop mới `onDeleteSegment` (tab Transcript xóa ở `segments`, các tab khác xóa ở bản dịch), có ghi undo.
- `StudioShortcutHelp.tsx` thêm 4 dòng. Thêm key `studio.shortcuts.{undo,redo,delete,frameStep}` và `*Keys` vào `vi.json` / `en.json`.
- Ctrl+B (tách) vẫn tắt theo `TIMELINE_SPLIT_ENABLED=false`, vì việc bật lại chưa được chốt cho E1.

## T1.6 Gỡ thư viện cũ
- [x] Xóa `@xzdarcy/react-timeline-editor` khỏi `package.json` và mọi import.

**Kết quả T1.6**
- Chạy `npm uninstall @xzdarcy/react-timeline-editor @xzdarcy/timeline-engine`: `package.json` bỏ 2 dòng, `package-lock.json` bỏ các gói phụ thuộc kéo theo (interactjs, react-virtualized…).
- Xóa import CSS của thư viện trong `Studio.tsx` và file `src/types/timeline-engine.d.ts`. `themeTokens.test.ts` không còn kiểm tra prop `gridSnap`/`dragLine` nữa mà kiểm tra không còn `@xzdarcy` trong code timeline và `package.json`.
- `grep xzdarcy src package.json`: chỉ còn trong chính assertion vừa sửa. `tsc -p tsconfig.app.json`: chỉ còn 3 lỗi baseline (`readVideoFps.ts`).

## T1.7 Nghiệm thu (chuyển sang làm cùng T3.8 của E3, user chốt 2026-12-04)
- [x] Checklist T1.0 chạy đủ trên Chrome. `tsc`, vitest, build pass, không thêm test fail so với baseline.
- [x] Test undo/redo: kéo, resize, sửa chữ, undo/redo nhiều lần liên tiếp.

**Kết quả T1.7**
- Vitest toàn bộ: **2801 pass / 14 fail**. Sau khi sửa `Studio.autoShorten.test.tsx` (giờ assert thêm `{ history: false }`), các fail còn lại đều nằm trong danh sách baseline: `LegalDocument` (2), `seoCrawlFiles` (2), `publicA11y` (9). Không có fail mới. Sau lần sửa cuối: nhóm test Studio/styles **998/998 pass**.
- `npm run build`: **pass**. Baseline fail 3 lỗi `mp4box` chỉ vì `node_modules` local thiếu gói này; `npm uninstall` ở T1.6 đã cài bù gói còn thiếu, `package.json` không đổi gì ngoài 2 dòng bị gỡ. Vì vậy `App`, `App.lazyRoutes`, `readVideoFps`, `AiStudioRoutes` cũng hết fail. `tsc -p tsconfig.app.json`: 0 lỗi.
- Chạy trên trình duyệt (Browser pane, `localhost:5173/projects/1/studio`, 69 phân đoạn):
  - Đạt: zoom bằng nút −/+, Ctrl+lăn (giữ thời điểm dưới chuột), Fit (về 1x, cuộn về 0), lăn dọc để cuộn ngang. Bấm thước để tua. ←/→ = ±1/30s. Chọn clip (viền + tay nắm `||`), bấm đúp để chọn và tua. Kéo clip, kéo mép trái/phải, kéo vượt sang clip kế bên thì dừng ở vị trí hợp lệ cuối. Phát: đầu phát chạy theo video, chạm mép phải thì cuộn về 15%, bấm phát khi đầu phát ngoài màn hình thì cuộn tới. Dừng mà tua ra ngoài màn hình thì cuộn vào. Bảng phím tắt hiện 5 dòng mới.
  - Undo/redo đạt: kéo → Ctrl+Z → Ctrl+Y → Ctrl+Z → Ctrl+Shift+Z. Sửa chữ trong bảng → Ctrl+Z/Ctrl+Y (đang ở trong ô nhập thì Ctrl+Z là undo gốc của trình duyệt). Delete → Ctrl+Z khôi phục. 4 lần Ctrl+Z dồn dập đưa về đúng trạng thái gốc mà chỉ ra 2 PATCH, tải lại trang thấy dữ liệu đã lưu đúng.
  - **Lỗi đã sửa khi chạy thật:** sau khi kéo, cờ "đang kéo" chờ frame rAF mới tắt. Tab ẩn thì không chạy frame, nên cờ kẹt và chặn đồng bộ (undo đổi bảng nhưng clip đứng yên). Giờ cờ tắt ngay khi thả chuột; có thêm test hồi quy trong `StudioTimelineEditor.test.tsx` (6/6 pass).
  - Giới hạn môi trường: trang trong pane ở trạng thái `hidden` nên rAF không chạy. Phần kiểm tra lúc phát phải tạm thay rAF bằng `setTimeout` ngay trong tab; code không đổi gì cho việc này.
- Sửa sau vòng duyệt của user:
  - **Clip bị đè lên nhau, không bo góc.** Thân clip có `padding 0 10px` + viền nên rộng tối thiểu ~22px, tràn qua clip ngắn bên cạnh. Giờ `.studio-timeline-clip` có `overflow: hidden`, `min-width: 3px`, bo 6px. Thân clip `inset: 0 1px` (khe 2px giữa 2 clip liền nhau), bo 6px. Padding chuyển vào nhãn (`ClipItem.tsx`). Đo lại trên trình duyệt: thân luôn hẹp hơn khung 2px. Ảnh chụp ở mức Fit và zoom cao: clip tách rời, bo góc như bản cũ.
  - **Đồng hồ không cập nhật sau lần ←/→ cuối.** `usePlayheadValue` (`playheadStore.ts`) giờ giữ giá trị bị bỏ trong cửa sổ throttle và giao nó bằng `setTimeout` khi cửa sổ đóng. Timer bị hủy khi hủy đăng ký. Thêm test `shows the last value of a burst once the window closes`. Trên trình duyệt: 7 lần → thì đồng hồ hiện `00:00.23` (= 7/30s).
  - **Phím `?`:** không phải lỗi app. Công cụ tự động gửi `shift+slash` với `key`/`code` rỗng. Gửi `?` thật thì bảng phím tắt mở đúng. Không đổi code.
  - Sau khi sửa: nhóm test Studio/styles **999/999 pass**, `tsc -b` sạch, `npm run build` pass. Cảnh báo `TimeoutOverflowWarning` trong vitest có từ trước (bản HEAD của `playheadStore.ts` cũng ra 128 dòng y vậy).
- Chạy lại trên Chrome (Claude in Chrome) cùng T3.8 của E3, với timeline theo layer: đủ 17 mục checklist T1.0, undo/redo liên tiếp đều đạt. Chi tiết ở "Kết quả T3.8" trong `E3-fe-layers.md`.

## Xong khi
Timeline mới chạy đủ tính năng cũ, undo/redo và phím tắt đúng, thư viện cũ đã gỡ.
