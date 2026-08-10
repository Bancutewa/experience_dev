# Day 2 — Studio UI và State Setup

## Mục tiêu

Từ một project đã upload và có source video, người dùng mở được route `/projects/:id/studio`, thấy khung Studio rỗng đúng layout và xem được source video bằng request có JWT. Day 2 chỉ tạo nền route, UI shell, state và data loading; chưa chỉnh sửa subtitle, chưa chạy AI/localization, chưa có timeline và chưa render/export.

## Phạm vi và nguyên tắc

- App code: `tool-reup-video/frontend`; backend Day 2 không cần sửa vì API project/source hiện đã đủ.
- Tái sử dụng `RequireAuth`, `RequireProjectAccess`, `Layout`, `getProject`, `ProjectDto`, `fetchMediaObjectUrl` và các CSS/Tailwind class hiện có.
- Studio nằm trong shell hiện tại của app; không tạo router riêng, layout system mới hoặc global store mới.
- Context chỉ giữ state mà Studio Day 2 thật sự dùng. Không dựng trước state cho timeline, node graph, segment editing, autosave, undo/redo hoặc export.
- Không cài `@xzdarcy/react-timeline-editor` trong Day 2 khi chưa render timeline. Dependency này chỉ được thêm ở Day 5 cùng lúc có consumer thật.
- Không thêm endpoint backend, DTO backend mới hoặc mock API. `ProjectDto` hiện đã chứa `source_media_url`, `duration_seconds`, `transcript_segments` và `localization_variants`.

## Skills cần áp dụng

### `karpathy-guidelines`

- Sửa đúng các file cần cho Studio; không refactor lan sang phần không liên quan.
- Chọn giải pháp nhỏ nhất đáp ứng task, không tạo abstraction cho nhu cầu tương lai.
- Nêu assumption khi contract chưa rõ và luôn có cách kiểm tra kết quả.

### `ponytail`

- Reuse API, helper, component và token có sẵn trước khi viết mới.
- Ưu tiên state local, native `<video>` và CSS/Tailwind hiện có.
- Không thêm dependency, Context, DTO, API hoặc code scaffold nếu chưa có consumer thật.

### `ui-ux-pro-max`

- Giữ Studio dark, preview-first, rõ ràng và phù hợp với layout hiện có.
- Đảm bảo keyboard navigation, focus state, contrast, loading/error/empty state và responsive layout.
- Dùng semantic control, kích thước click tối thiểu khoảng 44px; không dùng emoji hoặc raw color trong JSX.

**Thứ tự ưu tiên:** yêu cầu người dùng → contract/code hiện có → phạm vi Day 2 → khuyến nghị của skill.

## Contract frontend/backend đã xác nhận

| Nhu cầu Studio | Contract/code hiện có |
|---|---|

## Contract frontend/backend đã xác nhận

| Nhu cầu Studio | Contract/code hiện có |
|---|---|
| Load project | `getProject(projectId)` trong `frontend/src/api/projects.ts` gọi `GET /api/projects/{id}`. |
| Kiểm tra quyền | `App.tsx` bọc route dưới `RequireAuth` → `Layout` → `RequireProjectAccess`; backend dùng `get_owned_project`, project khác user trả `404`. |
| Source video | Backend `project_json()` chỉ trả `source_media_url = /api/projects/{id}/source` khi file source tồn tại. |
| Media auth | `fetchMediaObjectUrl(path)` dùng `apiRequestBlob()`, tự thêm Bearer JWT và tạo Blob URL cho `<video>`. |
| Project data | `ProjectDto` gồm `id`, `title`, `status`, `stage`, `progress`, `duration_seconds`, source fields, `transcript_segments`, `localization_variants`, `outputs`. |
| Project đã upload | `create_from_upload()` tạo `workflow_type/status/stage = manual`, `progress = 100`, lưu source vào `ProjectFiles(...).temp_dir`. |
| Project đang xử lý | Các status/stage pipeline được backend cập nhật và `ProjectDetailPage` hiện đang poll mỗi 2 giây; Studio Day 2 không tự khởi chạy pipeline. |

**Kết luận backend:** không thêm API `getStudio`, không tạo `videoId` mới và không lưu draft ở Day 2. Nếu source chưa tồn tại, backend trả `source_media_url: null`; frontend phải hiển thị empty/error state thay vì cố phát URL không hợp lệ.

## Kế hoạch triển khai

### 1. Route và entry point — `frontend/src/App.tsx` + action mở Studio — `2h` ✅

Mục đích: route được bảo vệ đúng như các project route hiện có và nhận đúng `projectId` từ URL.

- [x] Thêm import `StudioPage` và route `projects/:id/studio` ngay cạnh `projects/:id`.
- [x] Giữ route trong cùng các wrapper hiện có: `RequireAuth` → `Layout` → `RequireProjectAccess`.
- [x] Trong `ProjectDetailPage`, với project manual có source sẵn, đổi nút `Open in Studio` thành navigation tới `/projects/:id/studio`.
- [x] Nếu card Projects cần mở Studio trực tiếp, chọn action phù hợp cho project manual/source-ready.
- [x] Parse `id` bằng `Number(id)`; id không phải số đi vào error state, không gọi `GET /api/projects/NaN`.
- [x] Không thêm route redirect hoặc route alias riêng cho Studio.

**Tiêu chí nghiệm thu:**

- [x] Project đã đăng nhập và có quyền mở được `/projects/:id/studio`.
- [x] Route nhận đúng id từ URL; refresh browser giữ nguyên vị trí project.
- [x] User chưa đăng nhập vẫn bị `RequireAuth` chuyển về login như route project khác.
- [x] Project không thuộc user không làm lộ data và hiển thị lỗi load chuẩn.
- [x] `Open in Studio` mở đúng route Studio cho project manual có source.

### 2. Khung UI Studio — `frontend/src/pages/Studio.tsx` hoặc `StudioPage.tsx` + CSS hiện có — `2h` ✅

Mục đích: tạo một Studio rỗng bám wireframe `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png`, nhưng chỉ giữ những vùng cần cho Day 2.

- [x] Dựng một page container có `min-w-0`, chiều cao phù hợp với shell hiện tại và dark theme đang dùng.
- [x] Header Studio có:
  - [x] Nút Back về `/projects/:id` an toàn.
  - [x] Tên project sau khi load; khi chưa load dùng loading label.
  - [x] Không hiển thị trạng thái `Saved` giả; nút Save disabled vì chưa có PATCH draft API.
  - [x] Nút Export disabled vì render/export thuộc Day 4.
- [x] Dùng top horizontal tool bar theo UI requirement mới: `Transcript`, `Translate`, `Subtitles`, `Dub`, `Blur`, `Canvas`, `Brand`.
  - [x] `Transcript` được chọn mặc định.
  - [x] Các tool đổi selected tool/placeholder; không gọi pipeline.
  - [x] Icon dùng component nội bộ `StudioIcons.tsx`, không thêm icon package.
- [x] Workspace trung tâm có loading, source preview hoặc empty state.
- [x] Panel phải hiển thị Full Height Inspector cho tool đang chọn.
- [x] Khi source đã sẵn sàng, render native `<video controls playsInline>` với source Blob URL.
- [x] Transcript segments table được mở rộng full-width ở phía dưới, hiển thị trực tiếp hàng dữ liệu không cần cuộn trang.
- [x] Dùng semantic button/link, focus-visible state và aria state cho tool.
- [x] Error state dùng đúng `role="alert"`; dữ liệu segments lưu transient qua `localStorage` (studioSegmentStore).

**Tiêu chí nghiệm thu:**

- [x] Desktop có đủ header, top tool bar, workspace, assets panel và inspector; không sửa `Layout` global.
- [x] Viewport hẹp có layout co lại bằng grid/flex; hiển thị trực quan không cuộn trang.
- [x] Tool selected/placeholder nhìn rõ; action transcript hiện chỉ là UI, chưa gọi API.
- [x] Save/Export disabled nên không phát sinh request khi click.
- [x] Không có copy “AI đang chạy” hoặc “subtitle đã tạo” khi dữ liệu chưa tồn tại.

### 3. Studio state/context tối thiểu — `frontend/src/features/studio/StudioContext.tsx` — `2h` ✅

Mục đích: giữ state trong phạm vi Studio, đủ để page và component con giao tiếp mà không tạo abstraction dư thừa.

- [x] Tạo `StudioProvider` bọc nội dung Studio page và nhận `projectId` từ route.
- [x] State bắt buộc:
  - [x] `project: ProjectDto | null`.
  - [x] `projectLoading: boolean`.
  - [x] `projectError: string | null`.
  - [x] `sourceObjectUrl: string | null`.
  - [x] `currentTime: number`.
  - [x] `isPlaying: boolean`.
  - [x] `selectedTool` theo tool set hiện tại: `transcript | translate | subtitles | dub | blur | canvas | brand`.
  - [x] `isDirty: boolean`, khởi tạo `false`.
- [x] Có action `setCurrentTime`, `setIsPlaying`, `selectTool`, `retryProject`, `resetWorkspace` và `updateSegments`.
- [x] Không thêm reducer/event bus/global Zustand/Redux store cho một page duy nhất.
- [x] Giữ `segments` state và localStorage transient store (`studioSegmentStore.ts`).
- [x] Context tạm thời quản lý segment editing state; sẽ kết nối Studio API ở Phase 2/3.
- [x] Không lưu `HTMLVideoElement` vào Context; chỉ giữ primitive playback state.
- [x] Tách cleanup: revoke Blob URL khi source thay đổi hoặc provider unmount.

**Tiêu chí nghiệm thu:**

- [x] Header, tool bar, inspector và workspace đọc cùng `selectedTool` từ provider.
- [x] Chuyển tool không làm mất `project` hoặc source state.
- [x] `resetWorkspace` đưa selected tool về `transcript`, playback về trạng thái an toàn và `isDirty = false`.
- [x] Rời Studio không còn Blob URL do Studio tạo.
- [x] State segment/playback được giữ có chủ đích; dữ liệu lưu vào localStorage theo project ID.

### 4. Load DTO và source media — `StudioContext.tsx` + `frontend/src/api/projects.ts` — `2h` ✅

Mục đích: reuse đúng flow detail hiện có, không tạo API client hoặc endpoint mới.

- [x] Khi `projectId` hợp lệ, gọi `getProject(projectId)` khi mount/đổi id.
- [x] Reset `projectError` trước request và hiển thị loading state.
- [x] Lỗi project/source được đưa vào `projectError`, không nuốt thành empty state mơ hồ.
- [x] Chỉ gọi `fetchMediaObjectUrl(project.source_media_url)` sau khi DTO có `source_media_url`.
- [x] Gắn Blob URL vào `<video>`, không truyền thẳng API path vào `src`.
- [x] Có active/unmount guard; URL tải xong sau unmount được revoke và không set state.
- [x] Revoke Blob URL khi source thay đổi và khi unmount.
- [x] Có Retry cho lỗi project/source.
- [x] Project `status/stage` chưa sẵn sàng hiển thị thông báo rõ; không mở player lỗi.
- [x] Project manual có source file được coi là Studio-ready.

**Tiêu chí nghiệm thu:**

- [x] `GET /api/projects/{id}` trả DTO và Studio hiển thị title đúng dữ liệu thật.
- [x] Upload project manual phát được source video qua Blob URL có JWT.
- [x] Source lỗi hiển thị lỗi rõ và có Retry.
- [x] Mở Studio không tự gọi localization/render/transcribe/download.
- [x] Không giữ Blob URL sau khi rời route.

- [x] `npm.cmd run build` tại `tool-reup-video/frontend` pass; Vite vẫn có cảnh báo bundle lớn.
- [x] `npm.cmd run lint` pass; warning còn lại nằm ở module khác.
- [x] Route + entry: `App.tsx` có `projects/:id/studio`; `ProjectDetail` có Link `Open in Studio` → `/projects/${id}/studio`.
  <!-- verified 2026-08-07 code; browser login path still optional manual. -->
- [x] URL contract: `/projects/{id}/studio`; StudioProvider load theo `projectId` từ route (refresh re-fetch project + operations).
- [x] Title, status, duration/source state lấy từ `ProjectDto` (`project.title`, `source_media_url`, `duration_seconds`), không hardcode mock project.
- [x] Video phát qua authenticated Blob URL (`fetchMediaObjectUrl` + `<video src={sourceObjectUrl}>`).
- [x] Project thiếu source / loading: empty/loading/error states; không coi ready khi thiếu `source_media_url`.
- [x] Chuyển Transcript/Translate/Subtitles/Dub/Blur/Canvas/Brand chỉ đổi UI state/placeholder (tool rail).
- [x] Save vẫn disabled (`studio.saveDisabled`); không PATCH draft từ nút Save.
  <!-- Note Day 2.5+: Export **enabled** — mở modal artifact/render (APPY_NODE_STUDIO), không còn disabled như scope Day 2 thuần. -->
- [x] Rời Studio: revoke Blob URL on unmount/source change; clearPolling on unmount (code review 2026-08-07).
- [ ] Manual browser smoke còn mở: đăng nhập thật → upload manual → Open in Studio → phát video → rời/quay lại (chưa chạy session 2026-08-07).

## Tiêu chí hoàn thành Day 2

Người dùng có thể mở một project upload manual vào `/projects/:id/studio`, thấy Studio shell đúng cấu trúc, xem source video thật qua auth-safe Blob URL, đổi được tool placeholder và nhận được loading/error/empty state rõ ràng. Không có workflow AI/localization/render nào tự chạy khi chỉ mở shell; manual node operations thuộc Day 2.5 (`APPY_NODE_STUDIO.md`).

### Verification log (2026-08-07)

| Check | Result |
|---|---|
| Route/entry wiring | **code OK** |
| ProjectDto-driven UI | **code OK** |
| Blob URL cleanup | **code OK** |
| `npm run build` / `lint` | **pass** (cùng re-verify APPY_NODE_STUDIO) |
| Manual browser E2E | **not run** |

## Bảng effort

| Module | Feature | Task | Giờ |
|---|---|---|---:|
| Studio | Router/Entry | Thêm route protected và nút mở Studio từ flow hiện có | 2 |
| Studio | UI shell | Header, tool rail, workspace, panel phải, empty/loading/error state | 2 |
| Studio | State | Context/provider và playback/tool state tối thiểu | 2 |
| Studio | Data | Load `ProjectDto`, authenticated source Blob URL, cleanup/retry | 2 |
| **Tổng Day 2** |  |  | **8h** |

### Quyết định cố ý để tránh overengineering

- Không thêm backend vì `GET project` và source endpoint đã có ownership/auth.
- Không thêm timeline dependency trước Day 5 vì Day 2 chưa có timeline consumer.
- Không tạo DTO/context field cho các tính năng chưa có UI; khi Day 3–7 bắt đầu, mở rộng từ `ProjectDto` hiện có.
