# Plan: Tổ chức lại code Studio (backend)

> Repo code: `tool-reup-video`, branch `refactor/clean-codebase-studio`.
> Phạm vi: **chỉ tổ chức lại code, không đổi tính năng**. Mọi endpoint, request, response, status code giữ nguyên.
> Ghi lại 2026-12-10. **Tiến độ:** Bước 0 ✅, Bước 1 ✅ (commit `8b564e9c`, `845ae513`, chưa push), Bước 2 ✅ (`7ae97566`), Bước 3 ✅ (`9ec8793c`), Bước 4 ✅ (`64cc270d`). Tiếp theo: Bước 5.

## 1. Vấn đề của code (trước refactor)

Số liệu đo ngày 2026-12-10, **trước Bước 1**. Đường dẫn trong mục này là vị trí cũ. Sau Bước 3, toàn bộ file Studio trong `application/` đã nằm ở `services/projects/studio/` (bảng đối chiếu ở mục 3).

### 1.1. Router đang làm việc của service

- `api/projects_studio.py` dài **1108 dòng** và đang chứa:
  - presenter helpers: `_image_url`, `_shown_logo_regions`, `_lines_with_dub`, `_shown_tracks`, `_studio_document_response`
  - Pydantic model khai báo ngay trong file (`StudioMediaUploadInitRequest`, `StudioProjectVideoRequest`…)
  - query DB trực tiếp (`_operation_or_404`…)
  - logic nghiệp vụ: riêng endpoint `GET /operations/{id}/artifact` có khoảng 130 dòng xử lý file path, tts segment, stem, chặn path traversal
- `api/projects.py` dài **800 dòng**, trộn 4 thứ: CRUD project, TTS catalog (`/tts/*`), Studio metadata (`/studio/transcript-languages`…), và các endpoint của workflow cũ.
- So với `api/ai_studio.py` (325 dòng): mỗi endpoint ở đó chỉ nhận request, gọi service, rồi đổi exception thành HTTP code.

### 1.2. Response là dict tự build, không có DTO

- `api/project_presenters.py` dài **516 dòng** gồm các hàm `*_json()`, mỗi hàm tự ghép dict trả về.
- Toàn bộ router Studio chỉ có 6 chỗ dùng `response_model`.
- `models/schemas.py` dài **1668 dòng**, chứa schema của mọi domain. Phần Studio chiếm khoảng 30 class.

### 1.3. `application/studio_operations.py` quá lớn: 3863 dòng

- Một file gồm 23 phần: billing, translation knowledge, validate, resolve input, merge dub, dispatch RabbitMQ, render plan, chạy local, poll cancel, recovery, import, delete.
- Logic riêng của từng node viết bằng chuỗi `if node == ... elif` rải ở khoảng 11 chỗ: `_validate_create`, `resolve_studio_billing`, `create_operation`, `_run_node`, `run_operation`, `import_asset`, `delete_operation`…

### 1.4. File Studio nằm rải rác

- Trong `application/` có 15 file tiền tố `studio_*` hoặc `subtitle_region_*`, nằm lẫn với khoảng 30 file khác.
- Ngoài ra còn `services/studio_nodes.py` (879 dòng) và `api/studio_*.py`.
- Muốn sửa Studio phải mở cùng lúc 4 folder.

### 1.5. Vòng import bị né bằng lazy import

- `studio_operations` ↔ `studio_automation` ↔ `studio_automation_runner` ↔ `studio_automation_cancel`
- `studio_document` ↔ `studio_tracks`
- `studio_operations` import lazy `studio_document` khoảng 20 lần, trong khi giữa hai file này **không có vòng import**.

### 1.6. Module gọi hàm private của nhau

| Nơi gọi | Hàm private bị gọi |
|---|---|
| `studio_automation_cancel` | `studio_automation._state`, `_write_state`, `_RESUME_FROM`; `studio_automation_runner._project_dispatch_lock`; `studio_operations._release_studio_charge` |
| `studio_shorten`, `translation_context` | `studio_operations._operation_output` |
| `studio_project_import` | `studio_media_upload._extract_probe_facts` |
| `studio_operations` | `studio_nodes._voiceover_log` |

### 1.7. Code lặp

- Query "operation đang chạy" bị viết lại 5 lần: `runner._has_live_operation`, `runner._in_flight`, `cancel._live_operations`, `automation._operation_alive`, và một query inline trong `create_operation`.
- `ProjectFiles(settings.storage_dir, project_id)` được tạo tại chỗ ở hơn 13 nơi.
- `transcript.json` và `translate.json` được ghi ở cả `studio_operations.run_operation` lẫn `studio_document.write_*`. `tts_manifest.json` được ghi ở cả `studio_nodes` lẫn `studio_document`.
- `CreditBillingService()` và `PricingService()` được tạo singleton riêng trong 4 file. Logic kiểm tra số dư ví bị viết lại 3 lần.

### 1.8. Điểm đang ổn, giữ nguyên

- Tầng application **không dùng `HTTPException`**: lỗi được báo bằng `AppError(code, detail)`, router đổi sang HTTP qua `fail()`.

## 2. File tham khảo

| File | Học cái gì |
|---|---|
| `backend/app/api/ai_studio.py` | Router mỏng: request → service → map exception sang HTTP |
| `backend/app/schemas/ai_studio/` | Request/response model tách khỏi router |
| `backend/app/services/ai_studio/` | Mỗi file một việc (`files`, `jobs`, `history`, `pricing`) |
| `backend/app/services/ai_studio/tools/registry.py` | Dispatch theo loại bằng dict tĩnh (dùng cho bước "sau này") |
| [zhanymkanov/fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices) | Chia module theo domain: router, schemas (DTO), service |
| `docs/architecture/backend.md` | Quy ước tầng hiện tại, cập nhật lại sau khi refactor |

## 3. Cấu trúc đích (comment `cũ:` là vị trí trước khi dời)

```
backend/app/
├── api/projects/
│   ├── __init__.py              # gộp router: projects + studio + router workflow cũ
│   ├── projects.py              # ← api/projects.py: CRUD project, poster, download.zip, retention
│   ├── legacy.py                # ← endpoint workflow cũ còn trong api/projects.py, chuyển nguyên, không sửa
│   └── studio/
│       ├── __init__.py          # gộp router Studio
│       ├── document.py          # GET/PATCH /studio, subtitle-region mode, shorten-lines, profile-logos
│       ├── operations.py        # /studio/operations/*, artifact, segments-pack, export-zip, preview-mix
│       ├── automation.py        # automation resume / cancel
│       ├── media.py             # media-uploads/*, media-imports/*, assets/{filename}
│       ├── catalog.py           # ← api/projects.py: /tts/*, /studio/transcript-languages, target-languages, visual-ocr-defaults
│       ├── profiles.py          # ← api/studio_profiles.py
│       ├── speakers.py          # ← api/studio_speakers.py
│       ├── translation_context.py  # ← api/studio_translation_context.py
│       └── roi_preview.py       # ← api/roi_preview.py
│
├── schemas/projects/
│   ├── projects.py              # ← phần Project* trong models/schemas.py
│   └── studio/
│       ├── document.py          # StudioDocumentBody, tracks, segments, regions, DraftPatch + StudioDocumentResponse
│       ├── operations.py        # StudioOperationCreate/Response, Shorten*, PreviewMix*, ArtifactUrl*
│       └── media.py             # request model media upload/import (đang inline trong router)
│
└── services/projects/studio/
    ├── document.py              # cũ: application/studio_document.py + presenter helpers lấy từ router
    ├── tracks.py                # cũ: application/studio_tracks.py
    ├── operations/              # cũ: application/studio_operations.py (3863 dòng). Bước 3 dời thành operations.py, Bước 4 tách theo phần
    │   ├── __init__.py          # export API public: create_operation, run_operation, import_asset, delete_operation, recover_orphaned_operations…
    │   ├── service.py           # create / import / delete / recovery
    │   ├── billing.py           # charge lifecycle, quantity, resolve_studio_billing
    │   ├── inputs.py            # resolve input, dependency, merge dub, voice hash gate, validate
    │   ├── knowledge.py         # translation knowledge, dialogue analysis, speaker context
    │   ├── dispatch.py          # handoff RabbitMQ + dispatch compute theo node
    │   ├── render_plan.py       # plan_render_layers, _create_render_job
    │   └── runner.py            # _run_node, run_operation, cancel polling, persist failure
    ├── automation.py            # cũ: application/studio_automation.py
    ├── automation_runner.py     # cũ: application/studio_automation_runner.py
    ├── automation_cancel.py     # cũ: application/studio_automation_cancel.py
    ├── media_upload.py          # cũ: application/studio_media_upload.py
    ├── project_import.py        # cũ: application/studio_project_import.py
    ├── preview_mix.py           # cũ: application/studio_preview_mix.py
    ├── shorten.py               # cũ: application/studio_shorten.py
    ├── shorten_billing.py       # cũ: application/studio_shorten_billing.py
    ├── profile_apply.py         # cũ: application/studio_profile_apply.py
    ├── subtitle_region.py       # cũ: application/subtitle_region_apply.py
    └── nodes.py                 # cũ: services/studio_nodes.py
```

**Chưa làm trong plan này:** `ancillary_persistence.py` (pipeline và project cũng dùng), `pipeline/editor.py`, cùng các router và file của workflow cũ.

**Đã chốt: business logic nằm ở `services/`, giống NestJS.** Router gọi service, service gọi service của module khác (billing, wallet, storage…). Không còn tầng `application/` đứng giữa: tầng này không giữ được ranh giới (11 file trong `services/` đang import ngược `application/`, `ai_studio` cũng viết thẳng vào `services/`). Studio là phần đầu tiên rời `application/`. Phần còn lại của `application/` sẽ chuyển dần ở đợt sau.

**Luật:** service gọi nhau chỉ theo **một chiều**, không có A → B → A. Phần dùng chung giữa hai service thì tách ra service thứ ba, không dùng lazy import để né vòng import.

## 4. Các bước

Mỗi bước là một commit, và test phải xanh trước khi sang bước tiếp theo.

### Bước 0: Chụp baseline ✅

- [x] `python -m scripts.export_openapi` xuất lại từ code hiện tại. `docs/api/openapi.json` cũ đã lỗi thời (+524/−5 dòng), bản mới được commit riêng ở `8b564e9c`
- [x] Snapshot response: `tools/snapshot_studio.py` gọi 50 request (thành công + lỗi) trên project mẫu. Kết quả trên code gốc nằm ở `tools/snapshot.baseline.json`
- [x] pytest toàn bộ trên code gốc: 8338 passed, 45 failed, 4 errors (14 phút 39 giây trên Windows). Các test đỏ là lỗi có sẵn từ trước, phần lớn chỉ chạy được trên Linux (symlink, signal, process group)

### Bước 1: Tách router (chỉ dời code, không sửa logic) ✅

- [x] Tạo `api/projects/` và `api/projects/studio/`, mỗi folder có `__init__.py` gộp router
- [x] Chia `api/projects_studio.py` và `api/projects.py` sang các file đích. Thân hàm được chép nguyên bằng `tools/split_router.py`, import thừa dọn bằng `tools/prune_imports.py`
- [x] `profiles`, `speakers`, `translation_context`, `roi_preview` dời vào `api/projects/studio/`, prefix đổi sang dạng tương đối (path giữ nguyên)
- [x] `main.py`: chỉ còn `app.include_router(projects_api.router)`
- [x] Thứ tự route: `tools/route_match.py` giả lập 1596 request, kể cả các path dễ đụng nhau. Trước và sau chọn cùng một hàm
- [x] Cập nhật key `ALLOWLIST` trong `tests/test_api_import_boundaries.py`, cùng đường dẫn import/patch trong 13 file test
- [x] Diff OpenAPI bằng 0: 254 path, schema, tag, operationId giống hệt
- [x] Snapshot 50/50 trùng status và body
- [x] Test liên quan: 1206 passed, 6 failed. Cả 6 đều đỏ sẵn trên code gốc (danh sách ở mục "Ghi chú khi làm")
- [x] Commit `845ae513`

**Chỗ tạm để lại cho Bước 5:** `studio/media.py` import `_image_url` từ `studio/document.py`; `legacy.py` import `fail` từ `projects.py`.

### Bước 2: Tách schemas ✅

- [x] Chuyển các class `Studio*`, `Project*`, `Folder*`, `Automation*` từ `models/schemas.py` sang `schemas/projects/`, chép nguyên từng khối bằng script:
  - `schemas/projects/projects.py`: `ProjectCreate/Patch/BulkDelete`, `FolderCreate/Patch`, `RerunRequest`, `Automation*Plan`, `build_automation_state`, `validate_project_transcript_config`, `StudioAudioMixInput`
  - `schemas/projects/studio/document.py`: `STUDIO_TOOLS`, segment, region, track, `StudioDocumentBody`, `StudioDraftPatch`, `StudioProfileLogosApply`, `StudioSubtitleRegionModeUpdate`
  - `schemas/projects/studio/operations.py`: `STUDIO_OPERATION_NODES`, `StudioOperationCreate/Response`, `PreviewMix*`, `ArtifactUrlResponse`, `Shorten*`. Chỉ import một chiều từ `document.py` (`STUDIO_MAX_TRACKS`)
- [x] Đưa 4 Pydantic inline của router media sang `schemas/projects/studio/media.py`
- [x] Sửa import trực tiếp ở 49 file (`app/` + `tests/`). **Không cần re-export tạm**: `models/schemas.py` chỉ còn schema của workflow cũ (322 dòng)
- [x] Diff OpenAPI bằng 0
- [x] Snapshot 50/50 trùng
- [x] Test liên quan: không có lỗi mới so với baseline. Lần chạy đầu với 80 file song song bị Windows hết cổng TCP khi nối Postgres (`Address already in use`); chạy lại 14 file đó với `-n 4` thì 183/183 qua
- [x] `docs/architecture/backend.md`: thêm `schemas/` vào sơ đồ tầng, sửa chỗ đặt schema / `STUDIO_OPERATION_NODES`

**Ngoài phạm vi, để lại:** Pydantic inline trong `studio/profiles.py`, `studio/roi_preview.py`, `studio/translation_context.py` (có thể gom ở Bước 5).

### Bước 3: Dời file service Studio ✅

- [x] `git mv` 13 file Studio từ `application/` và `services/studio_nodes.py` sang `services/projects/studio/`, bỏ tiền tố (`studio_document.py` → `document.py`, `subtitle_region_apply.py` → `subtitle_region.py`, `studio_nodes.py` → `nodes.py`…). `studio_operations.py` tạm thành `operations.py`, Bước 4 mới tách folder
- [x] Bỏ facade cũ `app/services/projects.py` (chỉ re-export hàm từ `application/`, trùng tên với folder mới). 10 chỗ dùng nó (`pipeline/project_ingest.py` + test) giờ import thẳng từ `application/create_project`, `highlights_render`, `project_lifecycle`, `project_titles`
- [x] Sửa import ở 95 file bằng `tools/move_services.py`. Giữ nguyên tên biến cục bộ (`from app.services.projects.studio import document as studio_document_uc`) nên **không thân hàm nào phải sửa**. Chuỗi patch (`"app.application.studio_operations.x"`), tên logger và comment đổi theo
- [x] Sửa rule boundary của compute worker (`test_compute_services_import_boundaries.py`): trước đây rule cấm theo tên module `studio_operations`, sau khi đổi tên thì rule im lặng hết tác dụng. Giờ rule so theo đường dẫn `app.services.projects.studio.operations` và đã thử bắt được cả hai cách import
- [x] Diff OpenAPI bằng 0, snapshot 50/50 trùng
- [x] Test liên quan (134 file, `-n 6`): 2556 passed, 10 failed, cả 10 đều đỏ sẵn trên code gốc
- [x] `docs/architecture/backend.md`, `translation-dialogue-context.md`: đổi đường dẫn file Studio

### Bước 4: Tách `services/projects/studio/operations.py` (3864 dòng) thành folder `operations/` ✅

Chia theo **giai đoạn của một operation**: kiểm input → báo giá / giữ tiền → gửi worker → chạy → chốt tiền.

| File | Dòng | Chứa gì |
|---|---|---|
| `__init__.py` | ~60 | Chỉ export 17 tên public mà app/test dùng. Code gọi `operations.create_operation(...)` không phải sửa |
| `inputs.py` | 558 | `_validate_create`, `_dependency`, `operation_output`, dub segments, S3 asset refs, job config, `_bound_session_factory`, `translate_mode` |
| `knowledge.py` | 347 | `_translation_knowledge`, `dialogue_analysis_plan`, `_speaker_context` |
| `render_plan.py` | 398 | `RenderLayers`, `plan_render_layers`, `_create_render_job` |
| `billing.py` | 664 | reserve/settle/release, quantity, `resolve_studio_billing`, kiểm Automation Plan được trả cho bước nào |
| `dispatch.py` | 319 | `_handoff`, `_enqueue_publish`, `_dispatch_*`, đường lỗi khi publish |
| `runner.py` | 1052 | `run_operation`, `_run_node`, tiến độ, theo dõi huỷ, `_persist_failure` |
| `service.py` | 753 | `create_operation`, `import_asset`, `delete_operation`, `recover_orphaned_operations` |

- [x] Chia bằng `tools/split_operations.py`, chép nguyên từng khối kèm comment. Đối chiếu AST: **110/110 khối giống hệt** bản gốc (trừ 2 tên đổi public)
- [x] Import một chiều, không lazy import để né vòng: `inputs` → `knowledge` → `render_plan` → `billing` → `dispatch` → `runner` → `service` (file sau chỉ import file trước). Để được vậy, 9 hàm nhỏ "đọc / chuẩn bị input" được xếp vào `inputs.py` thay vì khối cũ của chúng (`_bound_session_factory`, `_automation_denied`, `_resolve_effective_translate_style`, `_is_visual_ocr`, `_ocr_job_config`, `_whisper_user_config`, `_whisper_job_config`, `subtitle_region_job_config`, `translate_mode`). Đồ thị kiểm bằng `tools/ops_graph.py`
- [x] Đổi tên public: `_operation_output` → `operation_output` (dùng ở `shorten`, `translation_context`), `_release_studio_charge` → `release_studio_charge` (dùng ở `automation_cancel`)
- [x] Test: `tools/retarget_tests.py` trỏ 42 chỗ monkeypatch vào **file con đang gọi tên đó** (vd `operations.service.Thread`, `operations.dispatch.RabbitJobQueue`), để patch không im lặng mất tác dụng. 60 chỗ đọc tên private trỏ vào file định nghĩa, 4 câu import, 1 chuỗi patch. Riêng `_bound_session_factory` (dùng ở 4 file) patch vào `runner` vì test nhắm `_persist_failure`
- [x] Sửa `test_asset_storage_factory.py`: danh sách đường dẫn ghép bằng `/` nên **sót từ Bước 3** (`app/application/studio_operations.py`); giờ quét cả `operations/*.py`
- [x] Diff OpenAPI bằng 0, snapshot 50/50 trùng
- [x] Test liên quan (129 file, `-n 6`): không có lỗi mới. 2 test đỏ do hết cổng TCP khi nối Postgres, chạy lại 5 file đó `-n 4`: 168/168 qua
- [x] Docs: `backend.md`, `compute-plane.md`, `translation-dialogue-context.md`

**Còn lại:** `runner.py` ~1050 dòng vì `_run_node` + `run_operation` là chuỗi `if node == ...` (~700 dòng). Muốn nhỏ hơn phải chuyển sang registry theo node (mục "Sau này"), sẽ đổi logic nên không làm ở bước này.

### Bước 5: Làm mỏng router, response trả về DTO

- [x] Đưa logic trong router (artifact, segments-pack, export-zip, `_operation_or_404`, presenter helpers) xuống service
- [x] Thay các hàm `*_json()` của Studio trong `project_presenters.py` bằng DTO trong `schemas/projects/studio/`. Service trả về DTO, router khai báo `response_model`
- [x] Mỗi endpoint chỉ còn: nhận request → gọi service → `except AppError` → `fail()` (create/import/delete vẫn dựng body lỗi tại router, như cũ)
- [x] So snapshot JSON ở bước 0, **phải trùng từng field**, kể cả field `None` và kiểu số
- [x] Diff OpenAPI: chỉ được phép đổi phần schema response

### Bước 6: Dọn dẹp

- [x] Bỏ các lazy import không còn cần, nhất là 20 chỗ import `document` (`studio_document_uc`) trong `operations`
- [x] Gom query "operation đang chạy" về một hàm (`operations.queries.node_in_flight`; các query khác điều kiện khác nên giữ)
- [ ] ~~Ghi `transcript.json`, `translate.json`, `tts_manifest.json` chỉ ở một nơi, qua `document.py`~~ — không làm: các chỗ ghi tạo nội dung file khác nhau, gộp sẽ đổi tính năng
- [x] Xoá các re-export tạm
- [x] Cập nhật `docs/architecture/backend.md`: ghi Studio đã thuộc `services/` (phần khác vẫn ở `application/` tới đợt sau), chiều import mới là `api → services → domain | nodes → pipeline`, sửa luôn mục "Thêm tính năng — sửa ở đâu"
- [x] ~~`./scripts/test-all.sh` xanh~~ → thay bằng OpenAPI + snapshot + test Studio/project (không lỗi mới)

### Bước 7: Rà soát lần 2: router mỏng, nghiệp vụ ở service, body ở schemas ✅

- [x] `catalog`: bảng câu mẫu TTS sang `const/tts_samples.py`; tạo/cache giọng mẫu sang `services/tts.voice_sample`
- [x] `api/project_presenters.py` rời khỏi `api/`: `services/projects/project_view.py` (project), `services/projects/legacy_view.py` (workflow cũ), `storage/media_types.py`
- [x] `projects`: query danh sách → `project_view.list_projects`; PATCH → `project_update.update_project`; poster 3 tầng + zip tải về → `project_media`. DTO cho project, danh sách, status, bulk-delete, retention
- [x] `profiles`, `speakers`: CRUD / đọc phân tích sang `services/projects/studio/`, DTO trong `schemas/projects/studio/`
- [x] `operations`: kiểm file import (cỡ, rỗng) + log tạo operation sang service (`import_uploaded_asset`, `create_requested_operation`); body lỗi dùng `app_error`
- [x] `media`: upload logo + tìm file asset sang `services/projects/studio/assets.py`, DTO `StudioLogoImageResponse`
- [x] `roi_preview`: registry task, luồng tải, stream token, dọn scratch sang `services/projects/studio/roi_preview.py`; router còn 3 route
- [x] Trả DTO qua `dto_response` (giữ cách mã hoá số/NaN của dict cũ; `response_model` chỉ cho OpenAPI)
- [x] Diff OpenAPI: chỉ đổi schema response (22 endpoint, 21 schema mới), đã xuất lại `docs/api/openapi.json`
- [x] Snapshot 50/50 trùng
- [x] Test: chỉ các file gọi/patch module vừa đổi; không lỗi mới so với baseline
- Không làm: `api/projects/legacy.py` + `legacy_view` vẫn trả dict (workflow cũ đóng băng); dict do `application/` trả về để đợt sau; `get_asset_storage` giữ ở router `projects` vì test patch ở đó

## 5. Rủi ro

| Rủi ro | Cách chặn |
|---|---|
| Đổi thứ tự route làm route động nuốt mất route tĩnh | Diff OpenAPI và chạy test API |
| Dùng `response_model` làm đổi JSON trả về | So snapshot response JSON ở bước 0 |
| Test patch theo string path không còn đúng sau khi dời file | Bước 3 sửa hết, chạy test liên quan (mục 6) |
| Vòng import mới phát sinh khi tách `operations/` | Giữ lazy import ở những chỗ có vòng thật (`automation` ↔ `operations` ↔ `automation_cancel`), chỉ bỏ ở bước 6 |
| `compute_services/infra/studio_map.py` import đường dẫn cũ | Nằm trong danh sách sửa ở bước 3, test compute dispatch phải xanh |

## 6. Ghi chú khi làm

**Chạy test trên máy local (Windows):**
- Postgres test dùng service của docker compose ở cổng **5433**, vì cổng 5432 đang có một Postgres khác từ chối user `clipflow_test`:
  `POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test"`
- Chạy toàn bộ suite mất khoảng 15 phút. Mỗi bước chỉ chạy test liên quan: `test_studio_*`, `test_project*`, `test_roi_preview*`, `test_s3_media_access`, `test_s3_studio*`, `test_api_import_boundaries`, `test_compute_services_import_boundaries`, cộng các file test có import/patch module vừa dời. Bước 1 chạy khoảng 2 phút.
- Không sửa file trong lúc test đang chạy (đã từng làm hỏng một lần chạy baseline).
- Chạy nhiều file song song mà gặp `Address already in use (10048)` khi nối Postgres thì do Windows hết cổng TCP, không phải lỗi code: chạy lại riêng các file đó với `-n 4`. Chạy cả nhóm thì dùng `-n 6`.

**Test đỏ sẵn trên code gốc, không phải do refactor (nằm trong nhóm test liên quan):**
- `test_studio_api::test_get_empty_studio_document_does_not_create_row`
- `test_studio_operation_schemas::test_studio_operation_create_normalizes_tts_options`
- `test_studio_operations_api::test_create_translate_automation_plan_matches_target_and_style`
- `test_project_list_api::test_list_item_keys_match_exact_set`
- `test_project_review::test_create_highlight_best_effort_preview`
- 1 test của workflow cũ

**Công cụ kiểm tra (`tools/`, chạy từ `backend/`):**

| File | Dùng để |
|---|---|
| `snapshot_studio.py` | Chụp response: `SNAPSHOT_OUT=<file> python -m pytest -p tests.conftest <path>/snapshot_studio.py -q -p no:cacheprovider --rootdir . -c pytest.ini`, rồi so với `snapshot.baseline.json` |
| `route_match.py` | `python route_match.py <backend_dir> <out.json>`: routing chọn hàm nào cho từng request. Chạy trên code trước/sau rồi so |
| `split_router.py` | Chép nguyên các hàm/class theo tên sang file mới |
| `split_operations.py`, `ops_graph.py`, `ops_usage.py`, `retarget_tests.py` | Bước 4: tách theo dải dòng + kiểm đồ thị một chiều; đo tên nào bên ngoài dùng; trỏ patch/đọc private trong test vào file con |
| `move_services.py` | Bước 3: trỏ import, chuỗi patch, đường dẫn trong comment về `services/projects/studio/`, giữ tên biến cục bộ |
| `split_schemas.py`, `rewrite_imports.py` | Bước 2: chia `models/schemas.py` theo khối dòng; trỏ `from ... import X` về module mới định nghĩa X |
| `prune_imports.py`, `check_names.py` | Dọn import thừa; báo import thừa / tên chưa định nghĩa (repo không có ruff) |

FastAPI 0.162 lồng router (`_IncludedRouter`), nên `app.routes` không còn là danh sách phẳng. Muốn kiểm thứ tự route thì dùng `route_match.py`, không đọc `app.routes`.

## 7. Sau này (ngoài plan)

- Chuyển chuỗi `if node == ...` thành registry theo node (`operations/kinds/<node>.py`), giống `services/ai_studio/tools/registry.py`
- Tách `pipeline/editor.py` (2499 dòng)
- Chuyển phần còn lại của `application/` (project, upload, download…) vào `services/<module>/`, rồi xoá folder `application/`
