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

### 1. Route và entry point — `frontend/src/App.tsx` + action mở Studio — `2h`

Mục đích: route được bảo vệ đúng như các project route hiện có và nhận đúng `projectId` từ URL.

- [ ] Thêm import `StudioPage` và route `projects/:id/studio` ngay cạnh `projects/:id`.
- [ ] Giữ route trong cùng các wrapper hiện có: `RequireAuth` → `Layout` → `RequireProjectAccess`.
- [ ] Trong `ProjectDetailPage`, với project manual có source sẵn, đổi nút `Open in Studio` đang disabled trong `DownloadActions` thành navigation tới `/projects/:id/studio`.
- [ ] Nếu card Projects cần mở Studio trực tiếp, chỉ đổi action của project manual/source-ready; không đổi hành vi card hiện tại đang mở `/projects/:id` nếu chưa có yêu cầu UX rõ ràng.
- [ ] Parse `id` bằng `Number(id)`; id không phải số phải đi vào error state, không gọi `GET /api/projects/NaN`.
- [ ] Không thêm route redirect hoặc route alias riêng cho Studio.

**Tiêu chí nghiệm thu:**

- [ ] Project đã đăng nhập và có quyền mở được `/projects/:id/studio`.
- [ ] Refresh trang vẫn lấy đúng id từ URL.
- [ ] User chưa đăng nhập vẫn bị `RequireAuth` chuyển về login như route project khác.
- [ ] Project không thuộc user không làm lộ data và hiển thị lỗi load chuẩn.
- [ ] `Open in Studio` không còn là nút giả disabled đối với project manual có source.

### 2. Khung UI Studio — `frontend/src/pages/Studio.tsx` hoặc `StudioPage.tsx` + CSS hiện có — `2h`

Mục đích: tạo một Studio rỗng bám wireframe `tool-reup-video-context/docs/design-wireframe/studio-subtitle-editor.png`, nhưng chỉ giữ những vùng cần cho Day 2.

- [ ] Dựng một page container có `min-w-0`, chiều cao phù hợp với shell hiện tại và dark theme đang dùng.
- [ ] Header Studio có:
  - [ ] Nút Back về `/projects` hoặc `-1` an toàn.
  - [ ] Tên project sau khi load; khi chưa load dùng loading label.
  - [ ] Trạng thái lưu `Not saved`/`Saved` dạng presentational; nút Save disabled vì chưa có PATCH draft API.
  - [ ] Nút Export disabled vì render/export thuộc Day 4.
- [ ] Tool rail trái chỉ có các tool thuộc scope hiện tại: `Subtitle`, `Localization`, `Highlight`.
  - [ ] `Subtitle` được chọn mặc định để workspace có ngữ cảnh rõ ràng.
  - [ ] `Localization` và `Highlight` chỉ đổi selected tool/placeholder, không gọi pipeline.
  - [ ] Không dùng icon package mới; dùng label/text và style hiện có.
- [ ] Workspace trung tâm có empty state khi source đang load, source thiếu hoặc chưa có subtitle node.
- [ ] Panel phải hiển thị inspector placeholder theo tool đang chọn; không dựng form style/timing khi chưa có state và API.
- [ ] Khi source đã sẵn sàng, render native `<video controls playsInline>` với source Blob URL.
- [ ] Không đưa timeline vào layout Day 2; vùng timeline và segment table chuyển Day 5/6.
- [ ] Dùng semantic button/link, focus-visible state và aria-label cho nút icon/back; không dùng click handler trên `div`.

**Tiêu chí nghiệm thu:**

- [ ] Desktop có đủ header, rail trái, workspace và panel phải; không làm vỡ `Layout` global.
- [ ] Viewport hẹp không tạo horizontal overflow nghiêm trọng; workspace có thể co lại.
- [ ] Tool disabled/placeholder nhìn rõ và không tạo cảm giác workflow đã chạy.
- [ ] Save/Export không phát sinh request khi click.
- [ ] Không có copy “AI đang chạy” hoặc “subtitle đã tạo” khi dữ liệu chưa tồn tại.

### 3. Studio state/context tối thiểu — `frontend/src/features/studio/StudioContext.tsx` — `2h`

Mục đích: giữ state trong phạm vi Studio, đủ để page và component con giao tiếp mà không tạo abstraction dư thừa.

- [ ] Tạo `StudioProvider` bọc nội dung Studio page; provider nhận `projectId` từ route hoặc nhận data loading do page điều phối, chọn một cách duy nhất.
- [ ] State bắt buộc:
  - [ ] `project: ProjectDto | null`.
  - [ ] `projectLoading: boolean`.
  - [ ] `projectError: string | null`.
  - [ ] `sourceObjectUrl: string | null`.
  - [ ] `currentTime: number`.
  - [ ] `isPlaying: boolean`.
  - [ ] `selectedTool: 'subtitle' | 'localization' | 'highlight'`.
  - [ ] `isDirty: boolean`, khởi tạo `false` và vẫn `false` vì Day 2 chưa có edit/save thật.
- [ ] Action tối thiểu: `setCurrentTime`, `setIsPlaying`, `selectTool`, `retryProject`, `resetWorkspace`.
- [ ] Không thêm reducer/event bus/global Zustand/Redux store cho một page duy nhất.
- [ ] Không thêm `segments` state bản sao; đọc từ `project.localization_variants[].segments` khi Day 3–6 cần dùng.
- [ ] Nếu có `HTMLVideoElement`, giữ ref ở component player; Context chỉ giữ primitive playback state, tránh lưu DOM node vào context.
- [ ] Tách cleanup thành một trách nhiệm rõ ràng: revoke Blob URL khi source thay đổi hoặc provider unmount.

**Tiêu chí nghiệm thu:**

- [ ] Component header, rail và workspace đọc được cùng `selectedTool` từ provider.
- [ ] Chuyển tool không làm mất `project`, source hoặc playback state.
- [ ] `resetWorkspace` đưa selected tool về `subtitle`, playback về trạng thái an toàn và `isDirty = false`.
- [ ] Rời Studio không còn Blob URL/listener/timer do Studio tạo.
- [ ] Context không chứa field chưa có consumer trong Day 2.

### 4. Load DTO và source media — `StudioContext.tsx` + `frontend/src/api/projects.ts` — `2h`

Mục đích: reuse đúng flow detail hiện có, không tạo API client hoặc endpoint mới.

- [ ] Khi `projectId` hợp lệ, gọi `getProject(projectId)` một lần khi mount/đổi id.
- [ ] Reset `projectError` trước request; hiển thị loading state trong page.
- [ ] Dùng lỗi từ `ApiError`/`translateError` và i18n key hiện có nếu phù hợp; không nuốt lỗi thành empty state mơ hồ.
- [ ] Chỉ gọi `fetchMediaObjectUrl(project.source_media_url)` sau khi DTO có `source_media_url`.
- [ ] Gắn Blob URL vào `<video>`, không truyền thẳng `/api/projects/{id}/source` vào `src` vì native `<video>` không tự gửi Bearer header.
- [ ] Dùng cancellation/unmount guard giống flow `ProjectDetailPage`: nếu request hoàn thành sau unmount thì revoke URL và không set state.
- [ ] Revoke URL cũ trước khi thay source mới và khi unmount.
- [ ] Có Retry cho lỗi `getProject` hoặc source; retry không tạo polling hay request song song ngoài ý muốn.
- [ ] Project `status/stage` đang `downloading`, `queued`, `analyzing` hoặc source null chỉ hiển thị “source chưa sẵn sàng”; không mở player lỗi và không tự gọi analyze/transcribe/localization.
- [ ] Project manual có source file được coi là Studio-ready; không yêu cầu `workflow_type = localize` hay localization variant để mở shell.

**Tiêu chí nghiệm thu:**

- [ ] `GET /api/projects/{id}` trả DTO và Studio hiển thị title/status đúng dữ liệu thật.
- [ ] Upload project manual phát được source video qua Blob URL có JWT.
- [ ] Source không tồn tại hoặc request 404/401 hiển thị lỗi rõ và có Retry.
- [ ] Mở Studio không gọi `POST /api/projects/{id}/localization/render`, review, retry, render, transcribe hoặc download.
- [ ] Không có Blob URL bị giữ lại sau khi refresh/rời route.

## Không nằm trong Day 2

- [ ] Không sửa backend route/model/schema/presenter; các endpoint project/source hiện có đã đáp ứng scope.
- [ ] Không cài hoặc tích hợp `@xzdarcy/react-timeline-editor`; dùng ở Day 5 khi có timeline consumer thật.
- [ ] Chưa làm custom play/pause/seek/rate/volume ngoài native video controls; đồng bộ `currentTime` đầy đủ chuyển Day 3.
- [ ] Chưa parse/render subtitle overlay; chuyển Day 3.
- [ ] Chưa load subtitle segment thành timeline node; chuyển Day 5.
- [ ] Chưa làm subtitle table, edit text, drag/resize timing; chuyển Day 6/7.
- [ ] Chưa làm Save Draft, autosave, dirty persistence, render, polling export hoặc download; chuyển Day 4.
- [ ] Chưa làm add/delete/split/merge segment, waveform, zoom, multi-track, style customization, TTS regeneration hoặc mobile parity.
- [ ] Không tạo mock project, mock segment, mock API response hoặc dữ liệu “đã dịch” để lấp UI.

## Smoke test cuối ngày

- [ ] `npm.cmd run build` tại `tool-reup-video/frontend` pass.
- [ ] `npm.cmd run lint` pass; warning có sẵn ở module khác được ghi nhận, không tạo warning mới trong Studio files.
- [ ] Đăng nhập → Projects → mở một upload manual → Project Detail → `Open in Studio`.
- [ ] URL là `/projects/{id}/studio`; refresh vẫn load đúng project.
- [ ] Title, status, duration/source state lấy từ `ProjectDto`, không hardcode.
- [ ] Video phát được bằng source Blob URL có auth.
- [ ] Project thiếu source hiển thị empty state; project đang tải không bị coi là ready.
- [ ] Chuyển Subtitle/Localization/Highlight chỉ đổi placeholder state.
- [ ] Save và Export disabled, không phát sinh network request.
- [ ] Rời Studio rồi quay lại không tạo Blob URL/listener tồn đọng.

## Tiêu chí hoàn thành Day 2

Người dùng có thể mở một project upload manual vào `/projects/:id/studio`, thấy Studio shell đúng cấu trúc, xem source video thật qua auth-safe Blob URL, đổi được tool placeholder và nhận được loading/error/empty state rõ ràng. Không có workflow AI/localization/render nào tự chạy và không có dependency timeline được thêm trước khi cần.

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
