# Day 2.5 — Studio API: Draft Persistence và Manual Node Operations

> **Mục tiêu:** cho phép người dùng chạy từng node trong Studio theo thứ tự thủ công:
> Whisper → Translate → Subtitle → Render.
>
> **Phạm vi:** Studio user-facing flow, owner-scoped, dùng dữ liệu project thật.
>
> **Không làm:** workflow tự động, gọi trực tiếp admin API từ frontend, generic
> node registry public, TTS/dubbing, collaboration, autosave hoặc timeline editor.

## A. Studio document draft persistence — phần nền tảng đã hoàn thành

Phần này là nội dung cũ của `Day_2_5.md`, được giữ lại trong cùng plan để Day 2.5
không còn bị tách thành hai tài liệu. Đây là state manual draft của Studio, độc lập
với `StudioOperation` và workflow project.

### Contract

```text
GET   /api/projects/{project_id}/studio
PATCH /api/projects/{project_id}/studio
```

- GET dùng `get_owned_project`, trả document rỗng deterministic với `revision=0`
  nếu project chưa có draft; GET không tạo DB row và không chạy job.
- PATCH nhận `base_revision`, `active_tool`, `active_asset_id`, `document`.
- Lần lưu đầu tiên yêu cầu `base_revision=0` và tạo revision `1`.
- Lần lưu tiếp theo chỉ thành công nếu `base_revision` khớp revision hiện tại;
  conflict trả `409 studio_revision_conflict` và không ghi đè dữ liệu mới hơn.
- `StudioDocumentBody` giới hạn tracks/inspector và serialized JSON 256 KiB;
  envelope dùng `extra="forbid"`.

### Boundary và files

- Canonical transcript/localization vẫn nằm trong các bảng project hiện có; draft
  chỉ lưu UI/reference state cần khôi phục sau refresh.
- Không lưu `currentTime`, `isPlaying`, DOM video state, hover/focus, panel width,
  raw media, workflow status hoặc mock transcript vào draft.
- Implementation: `models/studio.py`, `models/project.py`, `models/schemas.py`,
  `application/studio_document.py`, `api/projects_studio.py`,
  `api/project_presenters.py`.
- Test: `tests/test_studio_api.py`; DB registration dùng `init_db()` + `create_all()`;
  không thêm migration framework hoặc repository abstraction.

### Trạng thái

Draft GET/PATCH, revision conflict, owner boundary, validation và không enqueue
workflow đã được triển khai/test. Phần operation ở các task bên dưới là extension
manual chạy từng node do user bấm; không tự động nối vào draft hoặc project workflow.

## 1. Quyết định contract bắt buộc

### 1.1 Admin node API chỉ là implementation reference

Backend hiện có các route:

```text
POST /api/admin/tools/localization-nodes/{node}/jobs
GET  /api/admin/tools/localization-nodes/jobs/{job_id}
GET  /api/admin/tools/localization-nodes/jobs/{job_id}/artifact
```

Các route này có global `require_admin`, lưu job dưới admin storage và không có
`project_id`. Studio không được gọi trực tiếp các route trên.

### 1.2 Studio operation API

Tạo boundary mới:

```text
POST /api/projects/{project_id}/studio/operations
GET  /api/projects/{project_id}/studio/operations/{operation_id}
GET  /api/projects/{project_id}/studio/operations/{operation_id}/artifact
```

Mọi route phải dùng `get_owned_project`.

### 1.2.1 API này sinh ra để làm gì?

Ba endpoint này là lớp API trung gian giữa Studio UI và các node backend. Chúng
cho phép Studio chạy từng node độc lập, theo dõi job bất đồng bộ và lấy kết quả
đúng project owner.

| API | Mục đích | Khi nào gọi |
|---|---|---|
| `POST .../operations` | Tạo một operation mới và bắt đầu chạy node được allowlist | Khi user bấm `Generate transcript`, `Translate`, `Generate subtitle` hoặc `Render` |
| `GET .../operations/{operation_id}` | Đọc trạng thái và output của operation | Poll mỗi 1.5–2 giây khi operation đang `queued/running`; đọc lại sau refresh |
| `GET .../operations/{operation_id}/artifact` | Tải file binary do operation tạo ra | Khi Subtitle đã tạo `.ass` hoặc Render đã tạo `.mp4` |

Các endpoint này không tự chạy chuỗi node. `POST whisper` xong chỉ tạo Whisper
operation; backend không tự gọi Translate. User phải chuyển tab và bấm bước tiếp
theo sau khi đọc được `status=done`.

### 1.2.2 `POST /api/projects/{project_id}/studio/operations`

#### Vai trò

Tạo một operation thuộc về một project cụ thể. API này nhận “muốn chạy node
nào” và các option/dependency an toàn; backend tự lấy source media hoặc output
của operation trước đó.

Frontend không upload lại source video và không gửi admin token. Backend dùng
`project.source_path` sau khi `get_owned_project` xác nhận quyền truy cập.

#### Request mẫu: Whisper

```http
POST /api/projects/123/studio/operations
Authorization: Bearer <user-token>
Content-Type: application/json
```

```json
{
  "node": "whisper",
  "input_operation_id": null,
  "options": {}
}
```

Dùng khi user bấm `Generate transcript`. Backend sẽ:

1. Kiểm tra user có quyền với project `123`.
2. Kiểm tra source media tồn tại.
3. Tạo operation `queued`.
4. Chạy lại `app.nodes.asr.run_transcribe()` ở background.
5. Lưu transcript result vào operation output.

#### Request mẫu: Translate

```json
{
  "node": "translate",
  "input_operation_id": "whisper-operation-id",
  "options": {
    "target_lang": "vi"
  }
}
```

Dùng sau khi Whisper operation đã `done`. Backend đọc `segments` từ Whisper
operation cùng project, rồi gọi `run_translate_segments()`; frontend không cần
gửi lại toàn bộ transcript.

#### Request mẫu: Subtitle

```json
{
  "node": "subtitle",
  "input_operation_id": "translate-operation-id",
  "options": {
    "resx": 1080,
    "resy": 1920
  }
}
```

Nếu user muốn dùng transcript gốc thay vì bản dịch, `input_operation_id` có thể
trỏ tới Whisper operation đã `done`.

#### Request mẫu: Render

```json
{
  "node": "render",
  "input_operation_id": "subtitle-operation-id",
  "options": {}
}
```

Dùng riêng sau khi Subtitle operation đã tạo ASS artifact. Backend lấy source
video của project và ASS artifact cùng project để tạo MP4.

#### Response mẫu

```http
202 Accepted
```

```json
{
  "id": "op_abc123",
  "project_id": 123,
  "node": "whisper",
  "status": "queued",
  "stage": "queued",
  "progress": 0,
  "input_operation_id": null,
  "output": null,
  "artifact": null,
  "error_code": null,
  "error_message": null
}
```

Frontend phải lưu `id` này vào Studio state và bắt đầu polling status. POST chỉ
xác nhận operation đã được tạo, không có nghĩa node đã chạy xong.

### 1.2.3 `GET /api/projects/{project_id}/studio/operations`

#### Vai trò

Liệt kê tối đa 100 operation gần nhất của project theo thứ tự mới nhất trước. Frontend
dùng danh sách này để khôi phục Assets và xác định đủ năm file trong modal Export sau
khi reload trang. API chỉ đọc metadata/path đã có, không chạy node và không lưu thêm
nội dung artifact vào database.

Mỗi item dùng cùng response shape với API status bên dưới. `artifact` là URL tải file
đã được owner-check, không phải đường dẫn file nội bộ.

### 1.2.4 `GET /api/projects/{project_id}/studio/operations/{operation_id}`

#### Vai trò

Đọc trạng thái của một operation cụ thể. Đây là API polling, không chạy lại node
và không tạo operation mới.

#### Request mẫu

```http
GET /api/projects/123/studio/operations/op_abc123
Authorization: Bearer <user-token>
```

#### Khi operation đang chạy

```json
{
  "id": "op_abc123",
  "project_id": 123,
  "node": "whisper",
  "status": "running",
  "stage": "running",
  "progress": 0,
  "output": null,
  "artifact": null,
  "error_code": null,
  "error_message": null
}
```

#### Khi Whisper hoàn thành

```json
{
  "id": "op_abc123",
  "project_id": 123,
  "node": "whisper",
  "status": "done",
  "stage": "completed",
  "progress": 100,
  "output": null,
  "artifact": "/api/projects/123/studio/operations/op_abc123/artifact",
  "error_code": null,
  "error_message": null
}
```

Whisper và Translate ghi JSON ra file project-owned và chỉ trả URL artifact. Frontend
đọc URL này khi cần hiển thị segments; database không lưu toàn bộ JSON result.

#### Khi operation thất bại

```json
{
  "id": "op_abc123",
  "project_id": 123,
  "node": "whisper",
  "status": "failed",
  "stage": "failed",
  "progress": 0,
  "output": null,
  "artifact": null,
  "error_code": "node_failed",
  "error_message": "Không thể đọc source media."
}
```

Frontend dừng polling, hiển thị lỗi và cho phép user bấm retry để tạo operation
mới. Không tự retry vô hạn và không ghi đè operation cũ.

#### Quy tắc bảo mật

- Project khác user → `404`.
- Operation không thuộc `project_id` trên URL → `404`.
- Operation ID không tồn tại → `404`.
- GET chỉ đọc status/output; không thay đổi project workflow status.

### 1.2.5 `GET /api/projects/{project_id}/studio/operations/{operation_id}/artifact`

#### Vai trò

Serve file mà node tạo ra, với owner check theo project. API này không trả JSON job
status. Nó phục vụ JSON của Whisper/Translate, ASS của Subtitle và MP4 của Render.

#### Subtitle artifact

Sau khi Subtitle operation `done`, status API trả metadata:

```json
{
  "artifact": {
    "kind": "subtitle",
    "filename": "original_subtitle.ass hoặc translated_subtitle.ass",
    "media_type": "text/plain"
  }
}
```

Frontend có thể gọi:

```http
GET /api/projects/123/studio/operations/subtitle-op/artifact
Authorization: Bearer <user-token>
```

để tải hoặc preview file ASS.

#### Render artifact

Sau khi Render operation `done`, cùng API trả file MP4:

```http
GET /api/projects/123/studio/operations/render-op/artifact
Authorization: Bearer <user-token>
```

Frontend dùng `apiRequestBlob()`/authenticated object URL để preview video, hoặc
download file. Không gắn absolute filesystem path vào JSON.

#### Quy tắc artifact

- Chỉ `subtitle` và `render` được phép có artifact ở phiên bản đầu.
- Path phải nằm trong project-owned storage và được kiểm tra bằng `ProjectFiles.owns()`.
- Project khác user → `404`.
- Operation chưa `done` hoặc chưa có file → `404`.
- Không dùng `/api/admin/tools/.../artifact` từ Studio.

### 1.2.5 Chuỗi gọi API trong UI

```text
Transcript tab
  POST operations {node: whisper}
  GET  operations/{whisper_id}  ← poll
  done → render output.segments

Translate tab
  POST operations {
    node: translate,
    input_operation_id: whisper_id,
    options: {target_lang: "vi"}
  }
  GET operations/{translate_id}  ← poll
  done → render source/translated rows

Subtitle tab
  POST operations {
    node: subtitle,
    input_operation_id: translate_id,
    options: {resx: 1080, resy: 1920}
  }
  GET operations/{subtitle_id}  ← poll
  done → GET operations/{subtitle_id}/artifact

Render action
  POST operations {
    node: render,
    input_operation_id: subtitle_id
  }
  GET operations/{render_id}  ← poll
  done → GET operations/{render_id}/artifact
```

Mỗi POST tạo một operation mới. GET status dùng để theo dõi operation đã tạo.
GET artifact chỉ dùng sau khi status đã là `done` và node thực sự tạo file.

### 1.3 Node allowlist

Chỉ mở các node có UI consumer thật:

```text
whisper | translate | subtitle | render
```

Không nhận tên node tùy ý từ client và không expose `RUNNERS` thành public
registry.

## 2. Execution flow

```text
Project.source_path
       │
       ▼
Whisper operation
       │ result.segments
       ▼
Translate operation (optional, target language)
       │ result.segments
       ▼
Subtitle operation
       │ original_subtitle.ass hoặc translated_subtitle.ass
       ▼
Render operation
       │ full_output.mp4
       ▼
Project-owned artifact
```

Mỗi bước là một request do người dùng bấm. Không tự enqueue bước kế tiếp.

Dependency rules:

- Whisper không cần operation trước, chỉ cần project có source media.
- Translate cần một Whisper/Translate operation cùng project ở trạng thái `done`.
- Subtitle cần một Whisper/Translate operation cùng project ở trạng thái `done`.
- Render cần source media và subtitle operation cùng project ở trạng thái `done`.
- Operation khác project hoặc chưa `done` phải trả lỗi, không chạy node.

## 3. Task 0 — Baseline và contract test trước khi code

**Estimate:** 0.5h

### Files đọc/đối chiếu

- `backend/app/api/admin/localization_nodes.py`
- `backend/app/services/admin_localization_nodes.py`
- `backend/app/services/admin_nodes/runner.py`
- `backend/app/services/admin_nodes/whisper.py`
- `backend/app/services/admin_nodes/translate.py`
- `backend/app/services/admin_nodes/subtitle.py`
- `backend/app/services/admin_nodes/render.py`
- `backend/app/nodes/asr/__init__.py`
- `backend/app/nodes/translate/__init__.py`
- `backend/app/nodes/subtitle/__init__.py`
- `backend/app/storage/project_files.py`

### Checklist

- [x] Xác nhận route admin yêu cầu admin JWT.
- [x] Xác nhận Whisper trả result JSON trong `job.output.result`, không có artifact bắt buộc.
- [x] Xác nhận Translate nhận `target_lang` + `segments[]` inline.
- [x] Xác nhận node Subtitle gốc tạo ASS, không tạo MP4; Studio đặt tên artifact theo source.
- [x] Xác nhận Render mới là bước burn ASS vào MP4.
- [x] Chốt response/status shape trước khi viết router.

### Verify

- [x] Viết contract examples trong test hoặc fixture.
- [x] Không thay đổi admin node API.

## 4. Task 1 — `StudioOperation` model và project-owned storage

**Estimate:** 2h

### Files

- `backend/app/models/studio.py`
- `backend/app/models/project.py`
- `backend/app/core/db.py`
- `backend/app/storage/project_files.py` nếu cần helper path nhỏ

### Model tối thiểu

```text
StudioOperation
  id
  project_id
  node                  whisper | translate | subtitle | render
  status                queued | running | done | failed
  stage                 queued | running | completed | failed
  progress              0..100
  input_operation_id    nullable
  input_json            JSON
  output_json           JSON nullable
  artifact_path         nullable, project-relative path
  error_code            nullable
  error_message         nullable
  created_at
  updated_at
```

### Rules

- `project_id` foreign key, indexed.
- Không lưu raw media bytes trong DB.
- Không lưu absolute path trả trực tiếp cho frontend.
- Artifact phải nằm dưới `ProjectFiles(project_id)` và phải qua `owns()` trước khi serve.
- Không tạo bảng riêng cho từng node.
- Không thêm `StudioAsset` khi artifact có thể biểu diễn bằng `StudioOperation`.

### Verify

- [x] DB tạo được bảng mới trên DB mới.
- [x] Startup idempotent trên DB cũ.
- [x] Project delete không để lại operation orphan.
- [x] Unique/index/foreign-key kiểm tra được bằng migration/schema test.

## 5. Task 2 — Pydantic request/response schemas

**Estimate:** 1h

### Files

- `backend/app/models/schemas.py`
- `backend/app/api/project_presenters.py` hoặc DTO module Studio riêng nếu cần

### Request

```json
{
  "node": "whisper",
  "input_operation_id": null,
  "options": {}
}
```

Node-specific options:

```text
whisper: {}
translate: { target_lang: string }
subtitle: { resx?: int, resy?: int }
render: { subtitle_operation_id: string/int }
```

### Rules

- Envelope `extra="forbid"`.
- Node là allowlist Literal/Enum.
- `target_lang` required cho Translate, normalized lowercase.
- `resx/resy` có giới hạn hợp lý, không nhận số âm/khổng lồ.
- Không cho client gửi arbitrary `segments` nếu đã có `input_operation_id`.
- Giới hạn JSON input/output.

### Response shape

```json
{
  "id": "operation-id",
  "project_id": 123,
  "node": "whisper",
  "status": "queued",
  "stage": "queued",
  "progress": 0,
  "input_operation_id": null,
  "output": null,
  "artifact": null,
  "error_code": null,
  "error_message": null
}
```

### Verify

- [x] Unknown node → validation error (FastAPI will expose `422` in Task 4).
- [x] Missing target language → validation error (FastAPI will expose `422` in Task 4).
- [x] Negative dimensions → validation error (FastAPI will expose `422` in Task 4).
- [x] Extra fields → validation error (FastAPI will expose `422` in Task 4).

## 6. Task 3 — Node adapter và worker execution

**Estimate:** 3h

### Files

- `backend/app/services/studio_nodes.py`
- `backend/app/application/studio_operations.py`
- Có thể reuse `backend/app/services/admin_nodes/*` nhưng không gọi admin storage/service.

### Adapter mapping

| Studio node | Existing implementation | Input | Output |
|---|---|---|---|
| Whisper | `app.nodes.asr.run_transcribe` | project source path | JSON result với language/text/segments |
| Translate | `app.nodes.translate.run_translate_segments` | source operation segments + target lang | translated segments |
| Subtitle | `app.nodes.subtitle.run_build_ass` | selected segments + dimensions | project-owned `.ass` |
| Render | existing render logic/runner | project source + `.ass` | project-owned `.mp4` |

### Execution rules

- Tạo operation row trước khi bắt đầu background execution.
- Set `queued` rồi mới start worker/thread để frontend không polling race.
- Khi bắt đầu: `running`.
- Thành công: `done`, `stage=completed`, `progress=100`.
- `AppError`/exception: `failed`, lưu code/message ngắn gọn.
- Không gọi `project_queue.enqueue`.
- Không cập nhật `Project.status` thành workflow status.
- Không chạy operation kế tiếp tự động.
- Không để exception làm chết worker chung.

### Input resolution

1. Load project đã owner-check.
2. Nếu Whisper: dùng `project.source_path`, kiểm tra file tồn tại và thuộc project.
3. Nếu Translate/Subtitle: load `input_operation_id`, kiểm tra cùng project + done.
4. Nếu Render: load source + subtitle operation, kiểm tra artifact ownership.
5. Chỉ sau validation mới tạo/start runner.

### Verify

- [x] Whisper adapter gọi đúng `run_transcribe`.
- [x] Translate giữ timestamps và tạo translated `text`.
- [x] Subtitle tạo ASS thật.
- [x] Render tạo MP4 thật khi ffmpeg sẵn sàng.
- [x] Failure được persist, không mất operation row.
- [x] Hai request không làm chạy trùng cùng input nếu UI đang disable button.
  <!-- verified 2026-08-07: Studio.tsx disables Generate/Translate/Subtitle/Render while
       queued/running (transcriptRunning, translateRunning, subtitleRunning, renderRunning).
       Backend still allows concurrent create if forced; product guard is UI-level as specified. -->

## 7. Task 4 — Owner-scoped operation API

**Estimate:** 2h

### Files

- `backend/app/api/projects_studio.py`
- `backend/app/application/studio_operations.py`
- `backend/app/api/project_presenters.py`
- `backend/app/api/projects.py`

### Endpoints

#### Create

```http
POST /api/projects/{project_id}/studio/operations
```

- Dependency: `get_owned_project`.
- Validate dependency trước khi insert.
- Trả `202` với operation queued.
- Không expose admin job ID nếu operation wrapper có internal runner ID.

#### Status

```http
GET /api/projects/{project_id}/studio/operations/{operation_id}
```

- Project khác owner hoặc operation khác project → `404`.
- Trả status/progress/output/error.
- Whisper/Translate result JSON trả từ operation status khi done.

#### Artifact

```http
GET /api/projects/{project_id}/studio/operations/{operation_id}/artifact
```

- Chỉ cho node có artifact (`subtitle`, `render`).
- Kiểm tra path nằm trong `ProjectFiles`.
- Whisper/Translate không dùng artifact endpoint nếu chỉ có JSON output.

### Verify

- [x] OpenAPI có đúng 3 endpoint.
- [x] Unauthenticated → `401`.
- [x] Foreign project/operation → `404`.
- [x] Invalid dependency → `409` hoặc `422` theo contract đã chốt.
- [x] Create operation không enqueue workflow.

## 8. Task 5 — Frontend API client và polling

**Estimate:** 2h

### Files

- `frontend/src/api/studio.ts`
- `frontend/src/api/types.ts`
- `frontend/src/features/studio/StudioContext.tsx`

### Client functions

```text
createStudioOperation(projectId, body)
getStudioOperation(projectId, operationId)
studioOperationArtifactUrl(projectId, operationId)
```

### Polling rules

- Poll `queued/running` mỗi 1.5–2 giây.
- Stop khi `done/failed`.
- Clear interval khi đổi tab, đổi project hoặc unmount.
- Không tạo polling loop cho operation đã terminal.
- Không tự chạy node kế tiếp khi operation done.
- Disable duplicate button trong lúc operation đang chạy.

### Context state tối thiểu

```text
whisperOperation
translateOperation
subtitleOperation
renderOperation
transcriptResult
translatedResult
operationError
```

Không đưa HTMLVideoElement, polling timer hoặc transient hover state vào DB.

### Verify

- [x] Polling cleanup không còn request sau unmount.
  <!-- verified 2026-08-07 code review: StudioContext clearPolling on unmount, projectId change,
       selectedTool change; interval 1800ms stops on done/failed. -->
- [x] Failed operation hiển thị error/retry.
  <!-- verified 2026-08-07: operationErrors + Retry transcript/translation/subtitle in Studio.tsx. -->
- [x] Refresh có thể đọc operation reference/result nếu backend đã persist.
  <!-- verified 2026-08-07: listStudioOperations + hydrateOperation (artifact JSON), not sessionStorage. -->

### Implementation status

- [x] Frontend client gọi đúng POST/status/artifact routes.
- [x] Context lưu state theo whisper/translate/subtitle/render và result/error.
- [x] Poll queued/running mỗi 1.8 giây, dừng terminal, cleanup tab/project/unmount.
- [x] Refresh khôi phục operation reference qua `GET .../studio/operations` (list) + hydrate artifact; đọc status/result đã persist.
- [x] `npm.cmd run build` (2026-08-07 re-verify: pass; chunk size warning only).
- [x] `npm.cmd run lint` (2026-08-07: 0 errors, 19 warnings pre-existing ngoài Studio).
- [ ] Manual smoke qua UI browser (login → project → Studio full flow) — chưa chạy trong session verify này.

## 9. Task 6 — Transcript tab

**Estimate:** 2h

### UI behavior

- Nút `Generate transcript` gọi Whisper Studio operation.
- Source media lấy từ project hiện tại; không upload lại.
- Hiển thị queued/running/done/failed.
- Khi done, map result thật:
  - `language`
  - segment count
  - `segments[].start`
  - `segments[].end`
  - `segments[].text`
- Render segments table và timeline blocks.
- Click row/segment → seek video.
- Assets panel hiển thị transcript JSON chỉ khi backend đã persist result/artifact thật.

### Không hiển thị

- Speaker nếu Whisper result không có speaker.
- Confidence nếu result không có confidence.
- File size giả.
- Status `Edited` tự gán cho toàn bộ segment.
- Mock segments khi transcript chưa tồn tại.

### Files

- `frontend/src/pages/Studio.tsx` hoặc `components/studio/`
- `frontend/src/features/studio/studioSegmentStore.ts`

### Verify

- [x] Không có transcript → empty state, không mock.
  <!-- verified 2026-08-07: segments.length === 0 → "No transcript yet…"; no DEFAULT_MOCK_SEGMENTS. -->
- [x] Done → segment count và rows khớp result thật.
  <!-- verified 2026-08-07: mapWhisperTranscript from operation.output.segments; table rows + count. -->
- [x] Timeline dùng đúng timestamp Whisper.
  <!-- verified 2026-08-07: segment.start/end drive timeline block widths and active highlight. -->
- [x] Whisper failed → error + retry.
  <!-- verified 2026-08-07: transcriptFailed + Retry transcript button. -->

### Implementation status

- [x] Removed `DEFAULT_MOCK_SEGMENTS` and fake transcript metadata.
- [x] Generate button calls Whisper Studio operation without re-uploading media.
- [x] Real Whisper output maps language, timestamps, text, table rows, and timeline blocks.
- [x] Segment click seeks the real video; missing speaker/confidence stays undisplayed.
- [x] Empty, queued/running, done, and failed/retry states are rendered.
- [x] Assets shows transcript JSON only after persisted Whisper output is done.
- [x] Video time highlights and scrolls the active segment; row/block click seeks video.
- [x] Table renders every segment in one scrollable list; timeline widths follow real timestamps without forced overlap.
- [x] Removed Transcript options unsupported by the current Whisper operation contract.
- [x] `npm.cmd run build` and `npm.cmd run lint` pass (2026-08-07 re-verify).
- [ ] Manual browser smoke handoff still open (same as Task 12).

## 10. Task 7 — Translate tab

**Estimate:** 1.5h

### UI behavior

- Target language select lấy từ supported language contract hiện có.
- Disabled nếu chưa có Whisper result done.
- Gửi `input_operation_id`, không gửi lại video.
- Hiển thị source text và translated text thành hai cột.
- Giữ nguyên start/end.
- Cho chọn result làm input subtitle.

### Backend truth

`translate_segments()` thay `text` trong từng segment. Adapter phải lưu source
result riêng để UI không mất original text.

### Verify

- [x] Chưa có Whisper → nút Translate disabled + lý do rõ ràng.
  <!-- verified 2026-08-07: disabled={!whisperDone || translateRunning}; copy explains need transcript. -->
- [x] Translate done → rows có source/translated text.
  <!-- verified 2026-08-07: Original column + translatedTextAt(translatedResult, idx). -->
- [x] Translation fail → retry không làm mất Whisper result.
  <!-- verified 2026-08-07: whisperOperation kept; only translateOperation/errors update on fail. -->
- [x] Không enqueue localization workflow.
  <!-- verified 2026-08-07 test_create_and_get_operation_is_owner_scoped_and_does_not_enqueue. -->

### Implementation status

- [x] Translate tab uses supported `vi`, `en`, `zh` target language codes.
- [x] Translate operation sends the completed Whisper operation id and target language only.
- [x] Translate process has queued/running/done/failed/retry states.
- [x] Segments table keeps Original text and adds a real Translate comparison column.
- [x] Whisper source segments and timestamps remain unchanged after translation.

## 11. Task 8 — Subtitle và Export

**Estimate:** 1.5h

### Subtitle

- Chọn source segments hoặc translated segments.
- Gọi Subtitle operation.
- Hiển thị ASS preview/download khi artifact có thật.
- Không gọi tên hành động là “render video” ở bước ASS.

### Export

- Nút Export ở header mở modal riêng, không đặt thao tác render trong tab Subtitle.
- Hiển thị năm lựa chọn: full video, phụ đề gốc, phụ đề dịch, văn bản gốc và văn bản dịch.
- Mỗi lựa chọn dùng artifact URL owner-scoped của operation tương ứng; file chưa sinh phải
  hiển thị trạng thái unavailable và disable nút tải.
- Chỉ cho tạo full video sau khi Subtitle operation done; gửi subtitle operation reference,
  poll Render operation rồi cho tải MP4 thật.

### Tên artifact chuẩn

- Whisper: `transcript_output.json`.
- Translate: `translate_output.json`.
- Subtitle từ Whisper: `original_subtitle.ass`.
- Subtitle từ Translate: `translated_subtitle.ass`.
- Render: `full_output.mp4`.

### Verify

- [x] Subtitle tạo artifact ASS.
  <!-- verified 2026-08-07: test_subtitle_adapter_writes_real_ass + artifact endpoint ASS serve. -->
- [x] Render không chạy nếu thiếu subtitle artifact.
  <!-- verified 2026-08-07: create_operation validates subtitle dependency; UI disables Generate full without subtitleDone. -->
- [x] Cả năm artifact được serve owner-scoped và tải đúng tên file.
  <!-- verified 2026-08-07: artifact FileResponse + export modal filenames; foreign project 404 tests. -->
- [x] Không tự render sau Subtitle nếu user chưa bấm Render.
  <!-- verified 2026-08-07: no auto-chain after subtitle done; only Export modal button starts render. -->

### Implementation status

- [x] Subtitle tab cho chọn transcript gốc hoặc translated segments làm input.
- [x] Generate subtitle tạo riêng `subtitle` operation và hiển thị queued/running/done/failed.
- [x] ASS artifact có preview text, download và xuất hiện trong Assets.
- [x] Render chỉ enable sau khi Subtitle operation hoàn thành và chỉ chạy khi user bấm nút.
- [x] Render được chuyển khỏi tab Subtitle sang modal Export ở header.
- [x] Modal Export có đủ năm lựa chọn và disable rõ ràng khi artifact chưa tồn tại.
- [x] GET operation history khôi phục các artifact sau reload mà không lưu nội dung file vào database.
- [x] Artifact mới dùng tên `transcript_output.json`, `translate_output.json`, `original_subtitle.ass`, `translated_subtitle.ass`, `full_output.mp4`.
- [x] MP4 artifact có authenticated download và xuất hiện trong Assets.
- [x] Backend Studio operation/API regression: **42 tests pass** (2026-08-07: studio_api + operations + schemas + model + contract + asset_import).
- [x] `npm.cmd run build`; `npm.cmd run lint` chỉ còn warning có sẵn ngoài Task 8.
- [ ] Manual smoke trên video thật: Subtitle → ASS → Render → MP4 (chưa chạy browser E2E trong session này).

## 12. Task 9 — Tests và smoke verification

**Estimate:** 2h

### Backend tests

> **Re-verify 2026-08-07:** `pytest` studio suite **42 passed**  
> (`test_studio_api`, `test_studio_operations`, `test_studio_operations_api`,  
> `test_studio_operation_model`, `test_studio_operation_schemas`,  
> `test_studio_contract`, `test_studio_asset_import`).

- [x] Create Whisper operation owner-scoped.
  <!-- test_create_and_get_operation_is_owner_scoped_and_does_not_enqueue -->
- [x] Foreign project trả `404`.
  <!-- test_foreign_project_and_operation_return_404 -->
- [x] Translate thiếu Whisper dependency bị reject.
  <!-- test_create_rejects_missing_dependency_before_insert → 409 -->
- [x] Subtitle dùng Translate result đúng.
  <!-- test_translate_subtitle_and_render_use_project_owned_dependencies -->
- [x] Render thiếu ASS bị reject.
  <!-- create_operation dependency validation for subtitle; missing → 409 -->
- [x] Operation failure được persist.
  <!-- test_failed_node_keeps_operation_row; test_failed_operation_status_exposes_error_details -->
- [x] Artifact không đọc được từ project khác.
  <!-- test_foreign_project_and_operation_return_404; artifact owns() checks -->
- [x] Không gọi `project_queue.enqueue`.
  <!-- test_create_and_get_operation_is_owner_scoped_and_does_not_enqueue (enqueued == []) -->
- [x] Runner/node được monkeypatch để test không phụ thuộc Whisper/LLM/ffmpeg thật.
  <!-- studio_nodes.run_* monkeypatched in test_studio_operations.py -->

### Frontend checks

- [x] `npm.cmd run build` — pass 2026-08-07 (chunk size warning only).
- [x] `npm.cmd run lint` — 0 errors / 19 pre-existing warnings 2026-08-07.
- [ ] Manual smoke: upload → Studio → Generate transcript → polling → segments.
- [ ] Manual smoke: Translate → rows source/translated.
- [ ] Manual smoke: Subtitle → ASS → Render → MP4.
- [x] Refresh/unmount không để lại polling timer.
  <!-- code review: clearPolling on unmount / project change / selectedTool; no automated browser timer proof. -->

## 13. Estimate tổng

| Nhóm | Giờ |
|---|---:|
| Backend operation boundary/model/API | 8.5 |
| Frontend client/state/Transcript UI | 4 |
| Translate/Subtitle/Render UI | 3 |
| Tests/build/smoke | 2 |
| Operation extension | **17.5h** |
| Phase A draft persistence | **4h** |
| **Tổng nếu triển khai cả hai phase** | **21.5h** |

Operation extension là phần manual node sau Phase A draft persistence. Nếu chỉ
triển khai Whisper + hiển thị transcript, có thể cắt scope extension còn khoảng
7–8h.

## 14. Definition of Done

- [x] Studio document GET/PATCH lưu draft, revision conflict và owner boundary.

- [x] Studio không gọi trực tiếp admin node API.
  <!-- verified 2026-08-07: Studio uses /api/projects/{id}/studio/* only;
       admin localization-nodes only in LocalizationNodeLab (admin tools), not Studio page. -->
- [x] Mỗi operation owner-scoped theo project.
  <!-- get_owned_project + project_id filter; foreign → 404 tests. -->
- [x] Người dùng chạy từng bước bằng button, không có workflow tự động.
  <!-- no auto-chain between whisper→translate→subtitle→render. -->
- [x] Whisper result thật hiển thị trong Assets, segments và timeline.
  <!-- UI + mapWhisperTranscript + assets list when done. -->
- [x] Translate dùng đúng result Whisper trước đó.
  <!-- input_operation_id = whisperOperation.id; dependency validation. -->
- [x] Subtitle tạo ASS artifact thật.
  <!-- test_subtitle_adapter_writes_real_ass. -->
- [x] Render là bước riêng để tạo MP4 burn subtitle.
  <!-- Export modal Generate full; test_render_adapter_writes_real_mp4. -->
- [x] Mọi operation có queued/running/done/failed và retry.
  <!-- status machine + UI states + retry buttons. -->
- [x] Không còn mock transcript/confidence/file size trong UI đã tích hợp.
  <!-- no DEFAULT_MOCK_SEGMENTS; empty state when no transcript. -->
- [x] Backend/frontend tests được ghi nhận trung thực (automated).
- [ ] Full manual browser smoke (login → real video → full node chain) — **chưa** trong session 2026-08-07.

---

## 15. Verification log (2026-08-07)

| Check | Result |
|---|---|
| Backend studio pytest suite | **42 passed** |
| `npm.cmd run build` | **pass** (large-chunk warning only) |
| `npm.cmd run lint` | **0 errors**, 19 pre-existing warnings |
| Code review: Studio → admin node API | **none** |
| Code review: polling cleanup | **clearPolling** on unmount/project/tool |
| Code review: UI disable while running | **yes** (no backend dedupe) |
| Extra beyond original plan | import assets POST, delete operation, export-zip |
| Manual browser E2E smoke | **not run** — left unchecked above |

### Remaining open (honest)

1. Manual smoke end-to-end on real video/UI (Tasks 5/6/8/9/14).
2. Optional hardening: backend-side reject concurrent duplicate operations if product requires it beyond UI disable.
