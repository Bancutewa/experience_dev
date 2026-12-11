# Plan: Xoá luồng Localization (workflow `localize`)

> Ngày: 2026-12-11 · Nhánh đề xuất: `refactor/remove-localization` (tách từ `refactor/clean-codebase-studio`)
> Repo: `tool-reup-video`. Plan trước: `../CleanCodebase/plan.md`.

## 1. Kết luận rà soát: còn luồng nào dùng không?

**Không còn luồng nào tạo mới project localize.**

- **Không tạo được project localize mới.** `application/create_project.reject_legacy_workflow` trả `legacy_workflow_unsupported` cho mọi `workflow_type` khác `None`. Điều này áp dụng cho cả tạo từ URL, upload và direct-upload. Project mới luôn có `workflow_type = "manual"` (Studio).
- **AddSourceModal và Studio không gửi `workflow_type`.** Studio dùng `services/projects/studio/` và không gọi module localization nào.
- **AI Studio không dùng** model `Output` / `Highlight` / `Localization*` (đã grep `from app.models.project import`).
- **Phần còn sống chỉ phục vụ project localize CŨ đã có trong DB:**
  - 6 route `POST /api/projects/{id}/localization/*`;
  - các route `/api/localization-variants/*`, `/api/localization-segments/*` và `/api/voice-timing-segments/localization/*` trong `api/projects/legacy.py`;
  - job queue `translate`, `rewrite`, `prepare_localization`;
  - phía frontend: các nhánh `isLocalize` trong `pages/ProjectDetail.tsx` (route `/projects/:id` vẫn mở, `RecentDownloads` vẫn link tới trang này).

**Code dùng chung, phải GIỮ:**

| Thứ | Ai dùng | Xử lý |
|---|---|---|
| `TranscriptSegment` (đang nằm trong `models/localization.py`) | Studio document, `project_ingest`, workflow highlight | Dời sang `models/transcript.py`, giữ bảng `transcript_segments` |
| `core/localization_presets.py` | `pipeline/translator.py`, `script_rewriter.py`, `translation_batch_planner.py` (Studio translate đi qua đây) | Giữ, không đổi tên ở đợt này |
| `pipeline/translator.py`, `script_rewriter.py` | Studio `operations/runner.py`, `studio/nodes.py` | Giữ |
| `pipeline/project_orchestrator.py`, `orchestration/highlight.py`, `api/projects_outputs.py`, `Output`/`Highlight` | Workflow highlight (cũng đã khoá tạo mới) | Giữ ở đợt này, chỉ cắt nhánh localize |

## 2. Quyết định cần chốt trước khi làm

1. **Phạm vi.** Đề xuất: chỉ làm `localize`, đúng yêu cầu.
   - Workflow `highlight` cũng đã bị khoá tạo mới và dính chung `project_orchestrator`, `projects_outputs`, `legacy.py`, `ProjectDetail`.
   - Xoá nốt highlight là một plan riêng, sau plan này.
2. **Dữ liệu cũ trong DB.** Đề xuất làm 2 nhịp:
   - **Nhịp 1 (plan này):** xoá code, giữ nguyên bảng `localization_variants` / `localization_segments` và cột `outputs.localization_variant_id`. Project localize cũ vẫn mở được và vẫn xoá được, nhưng không chạy tiếp được nữa: retry, rerun và resume trả lỗi `legacy_workflow_unsupported`.
   - **Nhịp 2 (sau khi kiểm prod):** migration Alembic xoá project localize cũ (hoặc chỉ xoá file), drop 2 bảng và cột FK. Trước đó cần owner đếm `SELECT count(*) FROM projects WHERE workflow_type='localize'` trên prod.

## 3. Danh sách xoá

### Backend: xoá hẳn file (~3.900 dòng)

- `app/api/projects_localization.py` (6 route `/localization/*`), bỏ khỏi `api/projects/__init__.py`
- `app/services/localization.py`; bỏ re-export trong `app/application/__init__.py`
- `app/application/`: `_localization_helpers.py`, `localization_render.py`, `source_review.py`, `translation_review.py`, `voice_prepare.py`
- `app/orchestration/localize.py`; bỏ re-export trong `orchestration/__init__.py`
- `app/pipeline/`: `localization_workflow.py`, `localization_translate.py`, `localization_alignment.py`, `localization_second_pass.py`, `localization_render.py`
- `app/nodes/tts/adaptive.py` (chỉ `localization_workflow` / `project_orchestrator` dùng; cần kiểm lại nhánh highlight trong `project_orchestrator` trước khi xoá)
- `app/domain/localization_text.py`
- `app/models/localization.py`: bỏ `LocalizationVariant`, `LocalizationSegment` (bảng giữ ở nhịp 1, xem §2). `TranscriptSegment` dời sang `models/transcript.py`

### Backend: cắt nhánh trong file giữ lại

- **`nodes/align`, `nodes/render`, `nodes/translate`:** bỏ `run_localization_alignment`, `render_localization_output` / `_project`, `run_translate_project` / `run_rewrite_project`.
- **`nodes/tts/__init__.py`:** bỏ export `prepare_adaptive_segments`, `voice_content_hash`.
- **`api/projects/legacy.py`:** bỏ 6 route localization (`voice-timing-segments/localization`, `localization-variants/*` ×3, `localization-segments/*` ×2) và `/background-audio` (nếu chỉ localize dùng; cần kiểm).
- **`api/_utils.py`:** bỏ `owned_localization_variant` / `owned_localization_segment`.
- **`services/projects/legacy_view.py`:** bỏ `localization_segment_status_json`.
- **`application/project_lifecycle.py`:** bỏ các nhánh `WorkflowType.LOCALIZE`, `requeue_localization_voice`, `_invalidate_localization_alignment`, rerun bước `content` / `voice`. Project localize cũ khi retry/rerun/resume trả `legacy_workflow_unsupported`.
- **`workers/project_queue.py`:** bỏ action `translate`, `rewrite`, `prepare_localization` và các status map tương ứng. `collect_pending` phải bỏ qua project localize, nếu không lúc khởi động nó sẽ enqueue action không còn tồn tại.
- **`services/project_retention.py`** và **`project_lifecycle` (activity clock):** bỏ query `LocalizationVariant` đang chạy.
- **`pipeline/project_orchestrator.py`:** bỏ nhánh gọi `render_localization_*`.
- **`domain/workflows.py`:** bỏ `WorkflowType.LOCALIZE`. Còn `ContentMode` / `AudioStrategy`: kiểm Studio có dùng không rồi mới bỏ.
- **`schemas/projects/projects.py`:**
  - bỏ `ProjectLocalizationVariantItem`, `ProjectLocalizationSegmentItem`, field `localization_variants` khỏi `ProjectResponse`;
  - bỏ request schema của source-review, translation-review, retranslate, audio-fallback, strategy-preview.
- **`project_view.project_response`:** bỏ block `localization_variants`.
- **`models/project.py`:** bỏ relationship `Project.localization_variants`, `Output.localization_variant`. Cột FK giữ tới nhịp 2.
- **`storage/project_files.py`:** bỏ `localization_dir`, `invalidate_localization_alignment` (nếu không còn ai gọi).
- **`docs/api/openapi.json`:** xuất lại. `docs/architecture/*`: bỏ phần localize.

### Backend: test

- **Xoá:**
  - `test_localization_pipeline.py`, `test_localization_render.py`, `test_localization_service.py`;
  - `test_xr003_full_localize_pipeline.py`, `test_second_pass_workflow.py`;
  - `test_adaptive_voice_pipeline.py`, `test_replace_all_audio_strategy.py`, `test_content_mode_rewrite.py` (kiểm lại từng file: chỉ xoá test chỉ nhắm localize).
- **Sửa** test có fixture tạo `LocalizationVariant` hoặc gọi route `/localization/*`. 48 file có nhắc tới; lọc từng file: `conftest.py`, `test_projects_api.py`, `test_project_rerun.py`, `test_project_pause.py`, `test_project_queue.py`, `test_project_retention.py`, `test_recovery.py`, `test_be04x/05x`, `test_s3_*`, `test_nodes_package.py`…
- **Thêm** test: project localize cũ khi GET vẫn 200; retry/rerun/resume trả `legacy_workflow_unsupported`; `collect_pending` bỏ qua nó.

### Frontend

- **Xoá:** `components/VoiceReviewPanel.tsx` (+ test), `FullDubPreview.tsx`, `VoicePrepareProgress.tsx` (kiểm `ProjectDetail` còn dùng cho highlight không).
- **`api/projects.ts`:** bỏ `renderLocalization`, `audioFallback`, `createStrategyPreview`, `strategyPreviewUrl`, `patchLocalizationSpoken`, `regenerateLocalizationVoice`, `localizationSegmentVoiceUrl`, `localizationVariantVoicePreviewUrl`, `submitSourceReview`, `submitTranslationReview`, `retranslateSegment`, `projectBackgroundAudioUrl` (nếu bỏ route).
- **`api/types.ts`:** `WorkflowType = 'highlight'`; bỏ `LocalizationVariantDto` và các body type `/localization/*`; bỏ `localization_variants` khỏi `ProjectDto`.
- **`pages/ProjectDetail.tsx`:** bỏ nhánh `isLocalize` và rerun `content` / `voice`. Project localize cũ chỉ hiện thông báo "workflow không còn hỗ trợ" kèm nút xoá.
- **Fixture test Studio / Projects** (~30 file có `localization_variants: []`): bỏ field.
- **i18n:** bỏ key chỉ localize dùng (cả `vi` và `en`).
- **Giữ:** phần marketing (`ProductHome` "localization-journey", `OutcomeCapabilities.localize`) là nội dung giới thiệu tính năng dịch của Studio, không phải workflow cũ.

## 4. Các bước

| Bước | Việc | Kiểm tra |
|---|---|---|
| 0 | Baseline: snapshot Studio, OpenAPI, danh sách test đỏ sẵn của nhóm liên quan | — |
| 1 | Dời `TranscriptSegment` sang `models/transcript.py`, sửa import | Test Studio document + ingest |
| 2 | Backend: chặn chạy tiếp project localize cũ (lifecycle, `project_queue.collect_pending`), thêm test mới | Test lifecycle / queue / recovery |
| 3 | Backend: xoá route, service, application, orchestration, pipeline, node, domain theo §3; cắt nhánh trong file giữ lại | `python -c "import app.main"`, test boundaries, test nhóm project/legacy/queue |
| 4 | Schema / DTO: bỏ `localization_variants`, các request schema; xuất lại OpenAPI | Diff OpenAPI: chỉ mất các path / schema localization |
| 5 | Xoá + sửa test backend | Nhóm test liên quan không có lỗi mới so với baseline |
| 6 | Frontend: api, types, ProjectDetail, component, fixture, i18n | `npm run build`, vitest các file đã sửa |
| 7 | Docs (`backend.md`, `frontend.md`, `compute-plane.md` nếu nhắc) | — |
| 8 | (Nhịp 2, plan riêng) Migration: xoá dữ liệu localize cũ, drop `localization_variants`, `localization_segments`, `outputs.localization_variant_id` | Chạy migration trên DB test + `./scripts/migration.sh` |

## 5. Rủi ro

| Rủi ro | Cách chặn |
|---|---|
| Project localize cũ đang `queued_for_voice`… lúc deploy thì worker enqueue action đã xoá | Bước 2: `collect_pending` và `_dispatch` bỏ qua `workflow_type='localize'` |
| Studio ngầm dùng một hàm nằm trong file localization | Trước khi xoá mỗi file, grep importer (đã làm ở §1); `import app.main` + test Studio |
| `adaptive.py` / `localization_text` còn được nhánh highlight dùng | Kiểm `project_orchestrator` trước bước 3; nếu còn dùng thì dời hàm cần thiết sang chỗ khác thay vì xoá |
| SQLAlchemy lỗi khi bỏ relationship mà cột FK còn | Giữ `Column` FK ở `Output`, chỉ bỏ `relationship` |
| Frontend `ProjectDto` đổi kiểu làm vỡ nhiều test | Bước 6 sửa fixture một lượt, chạy vitest đúng các file đó |
