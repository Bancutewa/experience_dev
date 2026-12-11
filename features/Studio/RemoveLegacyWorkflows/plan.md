# Plan: Xoá workflow Project cũ (localize + highlight) và hệ Job cũ

> Ngày: 2026-12-11 · Nhánh đề xuất: `refactor/remove-legacy-workflows` (tách từ `refactor/clean-codebase-studio`)
> Repo: `tool-reup-video`. Plan trước: `../CleanCodebase/plan.md`.
> Thay cho plan "RemoveLocalization" (cùng ngày): owner chốt xoá luôn highlight luồng cũ.

## 1. Kết luận rà soát

### 1.1. Workflow Project cũ (`localize`, `highlight`) không còn luồng nào dùng

- **Không tạo được project workflow mới.** `reject_legacy_workflow` (PR #164, 2026-09-24) trả `legacy_workflow_unsupported` cho mọi `workflow_type`. Project mới luôn là `manual` (Studio).
- **Prod không còn dữ liệu localize** (owner xác nhận 2026-12-11). Project highlight cũng bị job tự xoá sau 24 giờ không hoạt động (PR #149) dọn như localize. **Trước khi chạy migration vẫn đếm lại** (§5).
- **Chỉ trang `ProjectDetail` gọi** retry/rerun/pause/resume project. Studio "retry" chỉ load lại project. Backend `resume_project` từ chối project Studio; `retry_project` với project Studio sẽ enqueue `analyze`, tức là bug của luồng cũ.
- **`project_queue` chỉ phục vụ workflow cũ.** Project Studio đi qua `_start_automation` và compute plane, không bao giờ vào queue này.

### 1.2. Highlight mới (AI Studio) độc lập với highlight cũ

| | Highlight cũ | Highlight mới |
|---|---|---|
| Vào từ | `POST /api/projects` có `workflow_type=highlight` (đã khoá) | `POST /api/ai-studio/jobs`, `features/ai-studio/highlight/` |
| Model | `Highlight`, `Output`, `OutputVoiceSegment` (bảng `highlights`, `outputs`, `output_voice_segments`) | Model AI Studio riêng (`ai_job_outputs`…) |
| Chạy | `workers/project_queue` → `pipeline/project_orchestrator` → `nodes/highlight` | `services/ai_studio/tools/highlight/` |
| Frontend | `pages/ProjectDetail.tsx`, `api/projects.ts` | `api/aiStudio.ts` (`AiJobOutputDto`) |

- **Chỗ dùng chung duy nhất:** `pipeline/highlights.py`. `services/ai_studio/tools/highlight/select.py` import từ đó `parse_candidates`, `parse_score_breakdown`, `compute_total_score`, `SCORE_TIE_MARGIN`, `HIGHLIGHT_JSON_MAX_*`. **Giữ file này**, chỉ bỏ phần riêng luồng cũ (`analyze()` và các helper chỉ nó dùng), sau khi grep xác nhận AI Studio không gọi.
- Highlight mới không import `models.project.Highlight` / `Output`, `nodes.highlight`, `project_orchestrator`, `project_queue`.

### 1.3. Hệ Job cũ (`legacy_jobs/`) cũng không dùng

- **`api/jobs.py` không được mount** trong `main.py` (gỡ ở PR #267), nên không có route nào tạo Job.
- **Model `Job` (bảng `jobs`) chỉ được dùng trong** `api/jobs.py` và `legacy_jobs/*`. Không có FK nào trỏ tới `jobs`. Hệ download dùng model riêng.
- **Vẫn còn chạy lúc khởi động:** `main.py` gọi `worker.start_workers()` + `worker.requeue_pending()` (`workers/queue.py`).

### 1.4. Code dùng chung, phải GIỮ

| Thứ | Ai dùng |
|---|---|
| `TranscriptSegment` (đang ở `models/localization.py`) | Studio document. Dời sang `models/transcript.py` |
| `pipeline/highlights.py` (phần parse/score) | AI Studio highlight |
| `core/localization_presets.py`, `pipeline/translator.py`, `script_rewriter.py`, `translation_batch_planner.py` | Studio translate |
| `nodes/subtitle`, `pipeline/editor.py`, `workers/run_registry.py`, `domain/pause.py` | Studio, compute |
| `application/ancillary_persistence.py` | Studio logo, poster |
| `GET /projects/{id}/poster`, `DELETE`, `PATCH`, bulk-delete, retention | Trang Projects, Studio |

## 2. Quyết định đã chốt

1. **Phạm vi:** xoá cả `localize` lẫn `highlight` luồng cũ, cùng hệ Job cũ (`legacy_jobs`). Làm theo thứ tự Phần A rồi Phần B (§4), mỗi phần là một commit riêng.
2. **Xoá một lần, cả code lẫn bảng.** Prod localize đã sạch. Highlight và `jobs` thì đếm lại trước khi chạy migration (§5).
3. **Route `/projects/:id` (frontend)** chuyển hướng sang `/projects/:id/studio`. Link trong `RecentDownloads` đổi thẳng sang `/studio`. Redirect `/legacy/projects/{id}` ở `main.py` trỏ tới `/projects/{id}/studio`.

## 3. Danh sách xoá

### Phần A: workflow Project cũ

**Backend: xoá hẳn file**

- **API:**
  - `api/projects_localization.py`, `api/projects_outputs.py`, `api/projects/legacy.py`;
  - bỏ include trong `api/projects/__init__.py`.
- **Application:**
  - `_localization_helpers.py`, `localization_render.py`, `source_review.py`, `translation_review.py`, `voice_prepare.py`, `highlights_render.py`, `video_persistence.py`;
  - bỏ re-export trong `application/__init__.py`.
- **Services:**
  - `services/localization.py`, `services/voice_timing.py`;
  - `services/projects/legacy_view.py`.
- **Orchestration:** cả folder `orchestration/` (`highlight.py`, `localize.py`).
- **Pipeline:**
  - `project_orchestrator.py`, `project_ingest.py`, `metadata.py` (kiểm: `legacy_jobs` cũng dùng, mà nó cũng bị xoá);
  - `localization_workflow.py`, `localization_translate.py`, `localization_alignment.py`, `localization_second_pass.py`, `localization_render.py`.
- **Nodes:**
  - `nodes/highlight/`, `nodes/tts/adaptive.py`, `nodes/render/segment_adapter.py`;
  - bỏ entrypoint localize trong `nodes/align`, `nodes/render`, `nodes/translate`, `nodes/tts/__init__.py`.
- **Domain:** `domain/localization_text.py`.
- **Workers:** `workers/project_queue.py`. `main.py` bỏ `project_queue.start()` / `requeue_pending()`.
- **Models:**
  - `models/localization.py`: `TranscriptSegment` dời đi, phần còn lại xoá;
  - `models/voice_timing.py` (`OutputVoiceSegment`);
  - bỏ `Highlight`, `Output` trong `models/project.py`, cùng relationship `Project.highlights`, `outputs`, `localization_variants`.

**Backend: cắt trong file giữ lại**

- **`application/project_lifecycle.py`:**
  - xoá `retry_project`, `rerun_project`, `pause_project`, `resume_project` và các helper chỉ chúng dùng (`requeue_*`, `_invalidate_localization_*`, `QUEUE_WAIT_STATUSES`, `PAUSEABLE_STATUSES`…);
  - giữ `delete_project_and_storage`, `delete_projects`, `has_active_work`, đồng thời bỏ phần đọc `LocalizationVariant` / `Output` trong các hàm này.
- **`api/projects/projects.py`:**
  - bỏ route `retry`, `rerun`, `pause`, `resume`, `download.zip`;
  - bỏ `project_media.download_zip`;
  - schemas `RerunRequest`, `ProjectStatusResponse`.
- **`application/create_project.py`:**
  - bỏ nhánh `workflow_type is not None` (dispatch `analyze`, `resolve_preset`, diarization theo workflow) và `reject_legacy_workflow`;
  - field `workflow_type` của request: **giữ và vẫn trả 4xx** nếu client gửi giá trị, để không đổi contract. Có thể bỏ ở đợt sau.
- **`services/projects/project_view.py`:**
  - bỏ `highlights`, `outputs`, `transcript_segments` (kiểm Studio có đọc từ `ProjectResponse` không), `localization_variants`, `cover_output_id`, `background_audio_url`;
  - `_cover_url` chỉ còn tầng poster.
  - Cập nhật `ProjectResponse` / `ProjectListItem` tương ứng.
- **`services/project_retention.py`:** bỏ điều kiện `LocalizationVariant` / `Output` đang chạy.
- **`api/_utils.py`:** bỏ `owned_localization_*`, `owned_output`, `owned_highlight`… (chỉ route cũ dùng).
- **`domain/workflows.py`:** bỏ `WorkflowType`. `ContentMode`, `AudioStrategy`, `TTSProvider`: kiểm Studio dùng gì thì giữ.
- **`domain/options.py`, preset channel:** kiểm, bỏ phần chỉ workflow cũ dùng.
- **`pipeline/highlights.py`:** bỏ `analyze()` + helper riêng của nó, giữ phần AI Studio import.
- **`storage/project_files.py`:** bỏ `localization_dir`, `invalidate_localization_alignment` và đường dẫn output/highlight cũ (nếu không còn ai gọi).

**Migration** (`./scripts/migration.sh create "drop_legacy_workflow_tables"`, viết tay)

- **`upgrade`:**
  - `DELETE FROM projects WHERE workflow_type IN ('localize','highlight')`. Nên là no-op vì prod đã sạch; cần cho staging/dev.
  - Drop theo thứ tự FK: `output_voice_segments` → `outputs` → `localization_segments` → `localization_variants` → `highlights`.
- **`downgrade`:** tạo lại bảng, index, FK như `0001_postgres_baseline.py`; không khôi phục dữ liệu.
- **Giữ:** `transcript_segments` và cột `projects.workflow_type` (Studio ghi `manual`).
- **Cột `projects.*` chỉ workflow cũ dùng** (`preset`, `resolved_options`, `voice_review_mode`, `audio_separation_status`, `background_audio_path`, `failed_stage`…): không drop ở đợt này. Ghi thành việc sau, sau khi kiểm Studio.

**Frontend**

- **Xoá:**
  - `pages/ProjectDetail.tsx`;
  - `components/VoiceReviewPanel.tsx`, `FullDubPreview.tsx`, `VoicePrepareProgress.tsx`, `VoiceTimingPanel.tsx`, cùng các component chỉ `ProjectDetail` dùng (lọc bằng grep import);
  - kèm test của những file trên.
- **`App.tsx`:** `projects/:id` → `<Navigate to="/projects/:id/studio">` (dùng component nhỏ đọc `useParams`).
- **`components/RecentDownloads.tsx`:** link sang `/projects/${id}/studio`.
- **`api/projects.ts`:** bỏ mọi hàm của route cũ: highlight, render, output, voice-timing, localization, retry/rerun/pause/resume, `projectZipUrl`, `projectBackgroundAudioUrl`. Hàm `toProjectListItem` kiểm lại.
- **`api/types.ts`:** bỏ `WorkflowType`, `HighlightDto`, `OutputDto`, `LocalizationVariantDto`, body type liên quan; `ProjectDto` bỏ các field đã bỏ ở backend.
- **Fixture test** Studio / Projects (~30 file có `localization_variants: []`, `outputs: []`, `highlights: []`): bỏ field.
- **i18n:** bỏ key `project.*` chỉ `ProjectDetail` dùng (`vi`, `en`).
- **Giữ:** marketing (`ProductHome` "localization-journey", `OutcomeCapabilities.localize`) là giới thiệu tính năng dịch của Studio.

**Test backend**

- **Xoá** test chỉ nhắm luồng cũ:
  - `test_localization_*`, `test_xr003_full_localize_pipeline`, `test_second_pass_workflow`;
  - `test_adaptive_voice_pipeline`, `test_replace_all_audio_strategy`, `test_content_mode_rewrite`;
  - `test_project_rerun`, `test_project_pause`, `test_project_queue`, `test_be042/045/052/063`, `test_project_review`, `test_project_diarization`…
  - Lọc từng file: test nào có phần Studio thì chỉ xoá phần cũ.
- **Sửa:** `conftest.py` (factory `Output` / `Highlight`), `test_projects_api.py`, `test_project_list_api.py`, `test_project_retention.py`, `test_recovery.py`, `test_s3_*`, `test_nodes_package.py`, `test_api_import_boundaries.py`, `test_compute_services_import_boundaries.py`.
- **Thêm:** test `GET /api/projects/{id}` của project Studio vẫn đủ field Studio cần; migration upgrade/downgrade chạy được.

### Phần B: hệ Job cũ

- **Xoá:** `legacy_jobs/` (cả `LEGACY.md`), `api/jobs.py`, `app/service.py`, `workers/queue.py`, `pipeline/orchestrator.py`, `models/job.py`, schema `JobOut`… trong `models/schemas.py` (kiểm phần còn lại của file này).
- **`main.py`:** bỏ `worker.start_workers()` / `requeue_pending()` và setting `worker_count` (nếu không ai khác dùng).
- **Migration** `drop_jobs_table`: drop `jobs`.
- **Test:** xoá `test_be070_legacy_jobs_tts.py`, `test_legacy_jobs_no_model.py`; sửa `test_spa_cutover.py`, `test_compute_jobs_create.py` (lọc phần Job cũ).
- **Docs:** `CLAUDE.md` bỏ dòng `workers/`, `orchestration/`, `legacy_jobs/` trong bảng "Architecture quick ref".

## 4. Các bước

| Bước | Việc | Kiểm tra |
|---|---|---|
| 0 | Baseline: snapshot Studio, OpenAPI, danh sách test đỏ sẵn của nhóm liên quan; đếm prod (§5) | — |
| A1 | Dời `TranscriptSegment` sang `models/transcript.py` | Test Studio document |
| A2 | Frontend trước: redirect `/projects/:id`, sửa `RecentDownloads`, xoá `ProjectDetail` + component + api + types + i18n + fixture | `npm run build`, vitest file đã sửa |
| A3 | Backend: xoá route, application, service, orchestration, pipeline, node, worker queue (§3 Phần A) | `python -c "import app.main"`, test boundaries |
| A4 | Cắt `project_lifecycle`, `create_project`, `project_view`, retention, `_utils`, `domain`, `pipeline/highlights` | Test nhóm project / Studio / AI Studio highlight |
| A5 | Model + migration `drop_legacy_workflow_tables` | `migration.sh run` → `revert` → `run` trên DB test; `alembic check` không còn diff |
| A6 | Schema / DTO + xuất lại OpenAPI | Diff OpenAPI: chỉ mất path/schema/field cũ; path Studio không đổi |
| A7 | Xoá + sửa test backend, snapshot Studio | Snapshot 50/50 trùng; test liên quan không có lỗi mới |
| A8 | Docs (`backend.md`, `frontend.md`, `compute-plane.md`, `CLAUDE.md`) + commit Phần A | — |
| B1 | Hệ Job cũ: xoá file, `main.py`, migration `drop_jobs_table`, test, docs + commit Phần B | `import app.main`, migration run/revert/run, test liên quan |

Mỗi bước chỉ chạy test file import, patch hoặc gọi đúng module vừa sửa, không chạy full suite.

## 5. Kiểm trước khi deploy (prod, staging)

```sql
SELECT workflow_type, count(*) FROM projects GROUP BY workflow_type;  -- chỉ còn 'manual'
SELECT count(*) FROM highlights;
SELECT count(*) FROM outputs;
SELECT count(*) FROM localization_variants;
SELECT status, count(*) FROM jobs GROUP BY status;
```

Nếu còn row thì báo owner trước, không tự chạy migration.

## 6. Rủi ro

| Rủi ro | Cách chặn |
|---|---|
| Studio ngầm đọc field cũ của `ProjectResponse` (`outputs`, `transcript_segments`, `cover_output_id`…) | Trước A4, grep frontend Studio / Projects đọc field nào; field còn dùng thì giữ |
| AI Studio highlight gọi hàm bị xoá khỏi `pipeline/highlights.py` | Chỉ xoá hàm mà grep `app/` không còn ai gọi; chạy test `test_ai_studio_*highlight*` |
| Bỏ `project_queue` làm mất bước khởi động mà Studio cần | §1.1: Studio không đi qua queue này. Sau A3 vẫn chạy `import app.main` + test startup / recovery |
| Bookmark `/projects/:id` cũ | Redirect sang `/studio` (A2) |
| Staging / dev còn row cũ | Migration xoá project workflow cũ trước khi drop bảng; chạy §5 trước deploy |
| Model và DB lệch sau khi bỏ model | A5 chạy `alembic check` / autogenerate để chắc không còn diff |

## 7. Kết quả thực hiện (2026-12-11)

Đã làm Phần A và Phần B trong một lượt, chưa commit repo code. Khác plan:

- **Không có migration** (owner chốt: chỉ xoá code). Bảng cũ vẫn còn trong DB, nên giữ model ORM `Job`, `Highlight`, `Output`, `OutputVoiceSegment`, `LocalizationVariant`, `LocalizationSegment` cùng relationship, kèm docstring "schema only". Đăng ký chúng trong `app/models/__init__.py`, vì không còn code nào import. `TranscriptSegment` để nguyên chỗ cũ (bỏ bước A1).
- **Xoá thêm, ngoài danh sách:** `pipeline/script_rewriter.py`, `pipeline/second_pass_timing.py`, `pipeline/llm_provider.py` (facade), `application/transcript_persistence.py`. Sau khi gỡ luồng cũ, các file này không còn ai import (§1.4 ghi nhầm `script_rewriter` là Studio dùng). Gỡ thêm các hàm/hằng thành code chết: `ancillary_persistence` (output thumbnail, voice preview, subtitle, strategy preview, alignment bundle), `asset_keys.final_key`, `domain/options.resolve_preset`, `domain/pause` (`resume_target_for_status`, `raise_if_paused`, `QUEUE_WAIT_STATUSES`), `models/schemas` (request cũ), `source_entitlements.entitlement_for_project`, `project_titles` (title theo metadata) và vài hàm khác.
- **`workflow_type` của request** vẫn giữ, gửi giá trị thì trả 422 `legacy_workflow_unsupported` như cũ.
- **`ProjectResponse`** vẫn giữ `transcript_segments` và các field diarization; `workflow_type` chuyển thành string.
- **`workers/run_registry.py`** vẫn giữ: pipeline (whisper, demucs, ffmpeg, OCR) còn gọi. Nhưng `begin_run` / `end_run` giờ không ai gọi, nên `current_project_id()` luôn `None` và cơ chế dừng theo project không còn tác dụng. Việc sau: gỡ hẳn hoặc nối lại cho Studio.

Test (2026-12-11, Windows):

- **Backend:** full suite `-n 4`. Còn lại toàn lỗi có sẵn trong baseline hoặc lỗi flaky / cạn port (10048) ở nhóm download / identity / publish. Các file liên quan chạy lại riêng đều xanh, trừ `test_list_item_keys_match_exact_set`, cũng đã có trong baseline.
- **Frontend:** `npm run build` qua. `vitest run` (cần `NODE_OPTIONS=--no-experimental-webstorage` trên Node 26) cho kết quả 3013/3028. 15 fail nằm ở legal / seo (CRLF) / themeTokens / a11y, đều ở file không bị sửa.
