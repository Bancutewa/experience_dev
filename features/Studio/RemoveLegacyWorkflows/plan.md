# Plan: Xoá luồng Localization (workflow `localize`)

> Ngày: 2026-12-11 (sửa: xoá một lần, prod đã sạch) · Nhánh đề xuất: `refactor/remove-localization` (tách từ `refactor/clean-codebase-studio`)
> Repo: `tool-reup-video`. Plan trước: `../CleanCodebase/plan.md`.

## 1. Kết luận rà soát: còn luồng nào dùng không?

**Không còn luồng nào dùng. Prod cũng không còn dữ liệu localize** (owner xác nhận 2026-12-11). Tạo project localize đã bị khoá từ 2026-09-24 (PR #164), và job tự xoá project không hoạt động sau 24 giờ (PR #149, 2026-09-22) đã dọn hết project cũ.

- **Không tạo được project localize mới.** `application/create_project.reject_legacy_workflow` trả `legacy_workflow_unsupported` cho mọi `workflow_type` khác `None`. Điều này áp dụng cho cả tạo từ URL, upload và direct-upload. Project mới luôn có `workflow_type = "manual"` (Studio).
- **AddSourceModal và Studio không gửi `workflow_type`.** Studio dùng `services/projects/studio/` và không gọi module localization nào.
- **AI Studio không dùng** model `Output` / `Highlight` / `Localization*` (đã grep `from app.models.project import`).
- **Phần code còn lại chỉ để phục vụ project localize cũ, mà prod không còn project nào như vậy:**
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

## 2. Quyết định đã chốt

1. **Phạm vi: chỉ `localize`.**
   - Workflow `highlight` cũng đã khoá tạo mới nhưng dính chung `project_orchestrator`, `projects_outputs`, `legacy.py`, `ProjectDetail`.
   - Xoá highlight để một plan riêng.
2. **Xoá một lần, cả code lẫn bảng** (prod đã sạch).
   - Migration drop `localization_segments`, `localization_variants` và cột `outputs.localization_variant_id` (FK + index).
   - Không cần màn "workflow không còn hỗ trợ" cho project cũ.
   - Không cần chặn `collect_pending`: không còn row nào để enqueue.

## 3. Danh sách xoá

### Backend: xoá hẳn file (~3.900 dòng)

- `app/api/projects_localization.py` (6 route `/localization/*`), bỏ khỏi `api/projects/__init__.py`
- `app/services/localization.py`; bỏ re-export trong `app/application/__init__.py`
- `app/application/`: `_localization_helpers.py`, `localization_render.py`, `source_review.py`, `translation_review.py`, `voice_prepare.py`
- `app/orchestration/localize.py`; bỏ re-export trong `orchestration/__init__.py`
- `app/pipeline/`: `localization_workflow.py`, `localization_translate.py`, `localization_alignment.py`, `localization_second_pass.py`, `localization_render.py`
- `app/nodes/tts/adaptive.py` (chỉ `localization_workflow` / `project_orchestrator` dùng; cần kiểm lại nhánh highlight trong `project_orchestrator` trước khi xoá)
- `app/domain/localization_text.py`
- `app/models/localization.py`: xoá file. `TranscriptSegment` dời sang `models/transcript.py`, còn `LocalizationVariant` và `LocalizationSegment` bị xoá

### Backend: cắt nhánh trong file giữ lại

- **`nodes/align`, `nodes/render`, `nodes/translate`:** bỏ `run_localization_alignment`, `render_localization_output` / `_project`, `run_translate_project` / `run_rewrite_project`.
- **`nodes/tts/__init__.py`:** bỏ export `prepare_adaptive_segments`, `voice_content_hash`.
- **`api/projects/legacy.py`:** bỏ 6 route localization (`voice-timing-segments/localization`, `localization-variants/*` ×3, `localization-segments/*` ×2) và `/background-audio` (nếu chỉ localize dùng; cần kiểm).
- **`api/_utils.py`:** bỏ `owned_localization_variant` / `owned_localization_segment`.
- **`services/projects/legacy_view.py`:** bỏ `localization_segment_status_json`.
- **`application/project_lifecycle.py`:** bỏ các nhánh `WorkflowType.LOCALIZE`, `requeue_localization_voice`, `_invalidate_localization_alignment`, rerun bước `content` / `voice`.
- **`workers/project_queue.py`:** bỏ action `translate`, `rewrite`, `prepare_localization` và các status map tương ứng.
- **`services/project_retention.py`** và **`project_lifecycle` (activity clock):** bỏ query `LocalizationVariant` đang chạy.
- **`pipeline/project_orchestrator.py`:** bỏ nhánh gọi `render_localization_*`.
- **`domain/workflows.py`:** bỏ `WorkflowType.LOCALIZE`. Còn `ContentMode` / `AudioStrategy`: kiểm Studio có dùng không rồi mới bỏ.
- **`schemas/projects/projects.py`:**
  - bỏ `ProjectLocalizationVariantItem`, `ProjectLocalizationSegmentItem`, field `localization_variants` khỏi `ProjectResponse`;
  - bỏ request schema của source-review, translation-review, retranslate, audio-fallback, strategy-preview.
- **`project_view.project_response`:** bỏ block `localization_variants`.
- **`models/project.py`:** bỏ relationship `Project.localization_variants`, `Output.localization_variant` và cột `Output.localization_variant_id`.
- **Migration mới** (`./scripts/migration.sh create "drop_localization_tables"`, viết tay):
  - `upgrade`: drop index + FK + cột `outputs.localization_variant_id`, drop `localization_segments`, drop `localization_variants`.
  - `downgrade`: tạo lại đúng như `0001_postgres_baseline.py` (bảng, index, FK), không khôi phục dữ liệu.
  - Không đụng `transcript_segments`.
  - Cột `projects.*` chỉ localize dùng (`audio_separation_status`, `background_audio_path`, `voice_review_mode`…): **không drop ở đợt này**, vì cần kiểm Studio/highlight trước. Ghi lại thành việc sau.
- **`storage/project_files.py`:** bỏ `localization_dir`, `invalidate_localization_alignment` (nếu không còn ai gọi).
- **`docs/api/openapi.json`:** xuất lại. `docs/architecture/*`: bỏ phần localize.

### Backend: test

- **Xoá:**
  - `test_localization_pipeline.py`, `test_localization_render.py`, `test_localization_service.py`;
  - `test_xr003_full_localize_pipeline.py`, `test_second_pass_workflow.py`;
  - `test_adaptive_voice_pipeline.py`, `test_replace_all_audio_strategy.py`, `test_content_mode_rewrite.py` (kiểm lại từng file: chỉ xoá test chỉ nhắm localize).
- **Sửa** test có fixture tạo `LocalizationVariant` hoặc gọi route `/localization/*`. 48 file có nhắc tới; lọc từng file: `conftest.py`, `test_projects_api.py`, `test_project_rerun.py`, `test_project_pause.py`, `test_project_queue.py`, `test_project_retention.py`, `test_recovery.py`, `test_be04x/05x`, `test_s3_*`, `test_nodes_package.py`…
- **Thêm** test: migration upgrade/downgrade chạy được trên DB test (nếu repo có kiểu test migration; nếu không thì chạy tay `migration.sh run` / `revert` / `run`).

### Frontend

- **Xoá:** `components/VoiceReviewPanel.tsx` (+ test), `FullDubPreview.tsx`, `VoicePrepareProgress.tsx` (kiểm `ProjectDetail` còn dùng cho highlight không).
- **`api/projects.ts`:** bỏ `renderLocalization`, `audioFallback`, `createStrategyPreview`, `strategyPreviewUrl`, `patchLocalizationSpoken`, `regenerateLocalizationVoice`, `localizationSegmentVoiceUrl`, `localizationVariantVoicePreviewUrl`, `submitSourceReview`, `submitTranslationReview`, `retranslateSegment`, `projectBackgroundAudioUrl` (nếu bỏ route).
- **`api/types.ts`:** `WorkflowType = 'highlight'`; bỏ `LocalizationVariantDto` và các body type `/localization/*`; bỏ `localization_variants` khỏi `ProjectDto`.
- **`pages/ProjectDetail.tsx`:** bỏ nhánh `isLocalize` và rerun `content` / `voice`.
- **Fixture test Studio / Projects** (~30 file có `localization_variants: []`): bỏ field.
- **i18n:** bỏ key chỉ localize dùng (cả `vi` và `en`).
- **Giữ:** phần marketing (`ProductHome` "localization-journey", `OutcomeCapabilities.localize`) là nội dung giới thiệu tính năng dịch của Studio, không phải workflow cũ.

## 4. Các bước

| Bước | Việc | Kiểm tra |
|---|---|---|
| 0 | Baseline: snapshot Studio, OpenAPI, danh sách test đỏ sẵn của nhóm liên quan | — |
| 1 | Dời `TranscriptSegment` sang `models/transcript.py`, sửa import | Test Studio document + ingest |
| 2 | Backend: xoá route, service, application, orchestration, pipeline, node, domain theo §3; cắt nhánh trong file giữ lại | `python -c "import app.main"`, test boundaries, test nhóm project/legacy/queue |
| 3 | Model + migration: bỏ `LocalizationVariant` / `LocalizationSegment` / `Output.localization_variant_id`, viết migration drop | `migration.sh run` → `revert` → `run` trên DB test; `alembic check` không còn diff model/DB |
| 4 | Schema / DTO: bỏ `localization_variants`, các request schema; xuất lại OpenAPI | Diff OpenAPI: chỉ mất các path / schema localization |
| 5 | Xoá + sửa test backend | Nhóm test liên quan không có lỗi mới so với baseline |
| 6 | Frontend: api, types, ProjectDetail, component, fixture, i18n | `npm run build`, vitest các file đã sửa |
| 7 | Docs (`backend.md`, `frontend.md`, `compute-plane.md` nếu nhắc) | — |

## 5. Rủi ro

| Rủi ro | Cách chặn |
|---|---|
| Prod còn sót row localize lúc chạy migration | Owner đã kiểm (0 row). Migration vẫn drop theo thứ tự FK: cột `outputs` → `localization_segments` → `localization_variants` |
| Môi trường khác (staging, dev) còn row localize | Migration xoá luôn bảng; trước khi deploy, chạy 2 câu đếm như ở prod |
| Studio ngầm dùng một hàm nằm trong file localization | Trước khi xoá mỗi file, grep importer (đã làm ở §1); `import app.main` + test Studio |
| `adaptive.py` / `localization_text` còn được nhánh highlight dùng | Kiểm `project_orchestrator` trước bước 3; nếu còn dùng thì dời hàm cần thiết sang chỗ khác thay vì xoá |
| Model và DB lệch sau khi bỏ cột | Bước 3 chạy `alembic check` / autogenerate để chắc không còn diff |
| Frontend `ProjectDto` đổi kiểu làm vỡ nhiều test | Bước 6 sửa fixture một lượt, chạy vitest đúng các file đó |
