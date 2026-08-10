# Studio API — Manual Editing Boundary

> **Ngày:** 2026-08-06  
> **Phạm vi:** thiết kế API riêng cho Studio manual editing  
> **Không bao gồm:** triển khai endpoint, schema migration hoặc workflow runner trong tài liệu này

## 1. Quyết định

Nên có API boundary riêng cho Studio, nhưng không tạo endpoint mới chỉ để mở trang Studio.

Route hiện tại:

```text
/projects/:id/studio
```

chỉ là frontend navigation. Studio có thể reuse `GET /api/projects/{id}` và source-media endpoint trong giai đoạn shell/read-only.

Khi Studio bắt đầu lưu draft, asset, segment timing hoặc thao tác thủ công, phải dùng module API riêng:

```text
/api/projects/{project_id}/studio/...
```

Lý do: Project API hiện tại mô tả project và workflow/pipeline state; Studio cần mô tả manual document, asset references, edit revision và operation state. Không nên biến `ProjectDto` thành một object khổng lồ chứa cả hai execution model.

## 2. Ranh giới trách nhiệm

| Module | Trách nhiệm | Không làm |
|---|---|---|
| Project API | Ownership, title, source media, project metadata, existing transcript/localization/output data và workflow status | Không lưu mọi state UI của Studio |
| Studio API | Manual draft, asset/track references, edit revision, user-triggered operation và operation status | Không tự chạy pipeline khi người dùng chỉ mở Studio |
| Node/application service | Thực thi subtitle, translate, dub, render operation dùng chung | Không nhân bản node riêng cho Studio |
| Workflow API | Chạy chuỗi operation tự động theo workflow | Không ép Studio thành stage-based workflow |

Mô hình execution:

```text
Manual Studio  ──┐
                 ├── shared application operation ── existing nodes/pipeline
Workflow        ──┘
```

Khác nhau nằm ở trigger, quyền chỉnh sửa, revision và orchestration; không nằm ở việc copy lại node implementation.

## 3. Những gì đã có và phải reuse

- `GET /api/projects/{id}` qua `getProject()` đã có `ProjectDto`, source fields, transcript segments, localization variants và outputs.
- `GET /api/projects/{id}/source` đã có ownership check qua `get_owned_project`.
- `fetchMediaObjectUrl()` đã xử lý Bearer JWT → Blob URL cho media.
- Backend có các application/pipeline node hiện hữu cho localization, subtitle, voice/timing và render; Studio không tạo bản sao.
- `Project.assets` hiện là JSON asset của project/brand flow, không tự coi đó là Studio document.
- API `/api/jobs` hiện tại không đủ để làm Studio operation vì route cũ chưa owner-scoped và model `Job` phục vụ flow legacy; không dùng trực tiếp cho Studio nếu chưa bổ sung ownership/relationship.

## 4. API đề xuất — MVP từng bước

### Phase 0 — Read-only shell

Chưa cần endpoint mới.

Studio dùng:

```text
GET /api/projects/{project_id}
GET /api/projects/{project_id}/source
```

Mục tiêu: dựng route, video preview và empty state trước. Mở Studio không được tạo operation/job.

### Phase 1 — Studio document/state

```http
GET /api/projects/{project_id}/studio
```

Response tối thiểu:

```json
{
  "project_id": 123,
  "revision": 3,
  "active_tool": "subtitle",
  "active_asset_id": null,
  "document": {
    "tracks": [],
    "selected_segment_id": null,
    "inspector": {}
  },
  "updated_at": "2026-08-06T00:00:00Z"
}
```

Quy tắc:

- `project_id` là owner boundary; mọi route dùng `get_owned_project` hoặc dependency tương đương.
- Không đưa `currentTime`, `isPlaying`, video DOM state hoặc transient hover/focus state vào database.
- Chỉ lưu state cần khôi phục giữa các lần mở Studio.
- `document` chỉ chứa references/config của Studio; canonical transcript/localization data vẫn ở model hiện hữu.
- Nếu chưa có Studio document, trả empty document thay vì tạo dữ liệu giả ở frontend.

### Phase 2 — Save draft

```http
PATCH /api/projects/{project_id}/studio
```

Request tối thiểu:

```json
{
  "base_revision": 3,
  "active_tool": "subtitle",
  "active_asset_id": 42,
  "document": {
    "tracks": [],
    "selected_segment_id": 7,
    "inspector": {}
  }
}
```

Response trả document đã lưu và `revision` mới.

Rules:

- `base_revision` không khớp → `409 studio_revision_conflict`, không âm thầm ghi đè draft mới hơn.
- Validate payload ở trust boundary; không nhận object tùy ý không giới hạn kích thước.
- Save thủ công trước; không thêm autosave cho tới khi có nhu cầu và telemetry rõ.
- Không dùng `PATCH /api/projects/{id}` cho Studio document.

### Phase 3 — Manual operations

```http
POST /api/projects/{project_id}/studio/operations
```

Request nên dùng allowlist operation type:

```json
{
  "operation": "subtitle",
  "input_asset_id": 42,
  "options": {
    "language": "vi"
  },
  "client_request_id": "uuid-from-client"
}
```

Response async:

```json
{
  "id": 9001,
  "project_id": 123,
  "operation": "subtitle",
  "status": "queued",
  "progress": 0,
  "stage": "queued"
}
```

Status:

```http
GET /api/projects/{project_id}/studio/operations/{operation_id}
```

Operation types ban đầu chỉ thêm khi có UI + application service thật, ví dụ:

- `subtitle`
- `translate`
- `dub`
- `render`

Không mở một endpoint arbitrary kiểu `run-any-node`. Backend map operation allowlist → application service → existing node. Operation phải kiểm tra project ownership và input asset ownership.

## 5. Data model tối thiểu

Không tạo một bảng cho mọi nút ngay từ đầu.

### StudioDocument

```text
id
project_id (unique, owner relationship)
revision
document_json hoặc các field đã được chốt schema
created_at
updated_at
```

`document_json` chỉ phù hợp cho phần UI document còn thay đổi nhanh. Khi subtitle segment/timing trở thành dữ liệu canonical, chuyển phần đó sang model typed riêng; không để JSON trở thành nơi duy nhất chứa dữ liệu chỉnh sửa quan trọng.

### StudioOperation

```text
id
project_id
studio_document_id (nullable nếu operation chỉ tạo asset)
operation_type (allowlist)
status
stage
progress
input_json
output_json
error_code
error_message
client_request_id
created_at
updated_at
```

Asset output nên reference tới existing `Output`/media abstraction khi phù hợp. Chỉ tạo `StudioAsset` riêng khi asset đó không thể biểu diễn bằng model hiện hữu.

## 6. Không nên làm trong phiên bản đầu

- Không tạo endpoint cho từng nút UI nếu chưa có use-case thật.
- Không tạo generic node registry API public.
- Không lưu playback cursor, hover, panel width, temporary selection cùng canonical edit document nếu chưa cần resume.
- Không copy `ProjectDto` thành `StudioProjectDto` đầy đủ khi chỉ cần một phần data.
- Không dùng legacy `/api/jobs` trực tiếp khi chưa có ownership và project relationship.
- Không thêm collaboration, undo/redo server-side, revision history hoặc autosave trong MVP.
- Không cho mở Studio tự động gọi subtitle/translate/dub/render.

## 7. Thứ tự triển khai đề xuất

| Task | Nội dung | Điều kiện bắt đầu | Verify |
|---|---|---|---|
| S0 | Route + Project List mở Studio | Đã có route frontend | Build/lint + deep-link smoke |
| S1 | Read-only Studio shell dùng Project API hiện có | Route ổn định | Auth media + empty/error state |
| S2 | `StudioDocument` + `GET/PATCH /studio` | Có UI field cần lưu | Owner test, validation, revision conflict |
| S3 | `StudioOperation` + POST/status | Có một operation UI thật | Allowlist, owner test, idempotency, operation status |
| S4 | Nối operation vào existing nodes | S3 API contract ổn | Scoped backend tests + frontend smoke |

## 8. Tiêu chí quyết định API mới đã cần chưa

Tạo API Studio khi ít nhất một điều sau đúng:

- Người dùng cần mở lại Studio và khôi phục edit state sau refresh.
- State/document lớn hơn mức hợp lý để nhét vào local state hoặc URL.
- Một thao tác thủ công cần chạy background và có progress/error.
- Asset tạo ra cần ownership, version hoặc được dùng lại ở lần mở sau.

Nếu chưa có các nhu cầu trên, tiếp tục reuse `GET /api/projects/{id}` và chỉ giữ state transient trong frontend. Đây là điểm dừng đơn giản nhất, không khóa thiết kế tương lai.

## 9. Kết luận

Nên có module Studio API riêng cho phần persistent state và manual operations. Không nên tạo endpoint mới cho navigation hoặc copy nguyên Project API.

Boundary được chốt:

```text
/api/projects/{id}                    = project/workflow-facing data
/api/projects/{id}/studio             = manual Studio document
/api/projects/{id}/studio/operations  = user-triggered node execution
```

Mọi endpoint Studio phải owner-scoped, version-aware khi ghi draft, allowlist operation và reuse existing application/nodes. Workflow trong tương lai có thể gọi cùng application operation nhưng vẫn giữ orchestration riêng.
