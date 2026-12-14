# Plan: Đưa `develop` mới vào nhánh refactor Studio

> Ngày: 2026-12-11. Chưa làm, chỉ là plan.
> `develop` = `5c0e0b02` (#353). Nhánh refactor = `origin/refactor/clean-codebase-studio` (`80d7f5bc`).
> Điểm tách chung = `4673f887` (#339). Nhánh refactor đi trước 65 commit, `develop` đi trước 9 commit.

## 1. Vì sao conflict

- **#348 "studio no audio ocr"** thêm `has_audio` / `provider` vào đúng những file mà refactor đã xoá, đổi tên hoặc tách nhỏ (gây ra 11 file conflict).
- **#353, #345** sửa `Toast.tsx` và `global.css`, mà `feat/studio-timeline-v2` cũng sửa (gây ra 2 file conflict). Hai conflict này đã có sẵn giữa timeline-v2 và develop, không do refactor gây ra.

## 2. Chọn cách merge

Owner chốt (2026-12-11): nhánh refactor kiểu gì cũng PR vào timeline-v2, nên **gộp conflict ngay trên nhánh refactor**:

1. `git merge origin/develop` vào `refactor/clean-codebase-studio`, gộp cả 13 file trong một merge commit.
2. Push, rồi mở **một** PR `refactor/clean-codebase-studio` → `feat/studio-timeline-v2`. PR sẽ gồm cả 9 commit của develop, và timeline-v2 cũng được cập nhật develop luôn.

Làm trong một `git worktree` riêng, để không đụng 8 file Windows-only đang skip-worktree ở checkout chính.

## 3. Cách gộp từng file

### A. File refactor đã xoá, develop lại sửa → chuyển code #348 sang vị trí mới, rồi `git rm` file cũ

| File cũ | Code #348 | Chuyển sang |
|---|---|---|
| `api/project_presenters.py` | (1) `studio_operation_json`: `provider` = `"visual_ocr"` hoặc `"whisper"` cho node whisper (đọc `input_json["provider"]`). (2) `project_json`: `source_has_audio` = `source_metadata["has_audio"]` nếu là bool, ngược lại None. | (1) `services/projects/studio/operations/queries.py::operation_response`. (2) `services/projects/project_view.py::project_response` (cạnh `source_vcodec`). |
| `application/studio_operations.py` | `_validate_create`, nhánh `whisper/separate`: whisper không phải OCR và `has_audio is False` → `AppError("no_speech_audio")` | `services/projects/studio/operations/inputs.py::_validate_create` (dòng ~434). `_is_visual_ocr` đã có sẵn ở cùng file. |
| `pipeline/project_ingest.py` | ghi `has_audio` vào `source_metadata` | **Bỏ**. Chỉ `project_orchestrator` (luồng legacy, đã xoá) gọi file này. Luồng Studio đã ghi `has_audio` qua `direct_upload.py`, `pipeline/source.py`, `downloader.py`, `ai_studio_handoff.py`; mấy file này git tự gộp được. |

**Lưu ý DTO:** refactor trả DTO, nên field không khai báo trong schema sẽ **bị rơi mất mà không báo lỗi**. Phải thêm:

- `provider: str | None = None` vào `StudioOperationResponse` ở `schemas/projects/studio/operations.py` (develop thêm vào `models/schemas.py`).
- `source_has_audio: bool | None = None` vào `ProjectResponse` ở `schemas/projects/projects.py`.

### B. Cùng sửa một đoạn code

- **`backend/app/main.py`:**
  - Startup: giữ khối `try: start_commerce_fulfillment_timer() except …` của develop, sau đó là `roi_preview_uc.cleanup_stale_scratch()` (dùng tên của refactor).
  - Router: chỉ thêm `app.include_router(downloads_api.router)`. Bỏ 3 dòng `studio_profiles/speakers/translation_context`, vì refactor đã include chúng trong `api/projects/studio/__init__.py`.
  - Route `/video` và import `downloads_api` git tự gộp được, chỉ cần kiểm tra lại.
- **`backend/app/models/schemas.py`:** lấy bản của refactor (file chỉ còn request cũ). Field `provider` chuyển sang schema mới như trên.
- **`frontend/src/api/types.ts`:** giữ `workflow_type: string` của refactor và thêm `source_has_audio?: boolean | null`. Kiểm tra `provider?` có ở `StudioOperation` không.

### C. Test

| File | Cách gộp |
|---|---|
| `test_studio_automation.py`, `test_studio_operations.py` (phần import) | Giữ import của refactor, thêm `from app.domain.errors import AppError`. Test mới của #348 (+88 dòng): đổi `app.api.project_presenters.studio_operation_json` → `operation_response(...).model_dump()`, đổi `app.models.schemas` → `app.schemas.projects.studio.operations`, đổi patch `app.application.studio_operations.*` → module mới. |
| `test_source_codec_dto.py` | Giữ cách gọi `project_response(project).model_dump()` của refactor. Viết lại 4 test `source_has_audio` của #348 theo cách gọi đó. |
| `test_direct_upload_complete.py` | Refactor đã xoá test luồng workflow (`workflow_type="highlight"`), nên bỏ test đó. Giữ test mới `test_complete_records_has_audio_false_for_video_only`, và chuyển assert `has_audio is True` sang test happy path Studio còn lại. |
| `test_direct_upload_ingest.py` | Bỏ phần #348 thêm (`_FAKE_PROBE`, `_FakeS3Storage`, test `ensure_source_and_transcript`), vì những test này chỉ kiểm tra `project_ingest` đã bị xoá. |

### D. Frontend style (conflict sẵn có giữa timeline-v2 và develop)

- **`Toast.tsx`:** giữ phần sửa của timeline-v2 (#351) và thêm prop `tone: 'success' | 'error'` của #353 (đổi `border-success/text-success` → `border-danger/text-danger` khi là error).
- **`global.css`:** develop thêm +2388 dòng (#345 highlight tab, #353 home v6), timeline-v2 có 15 commit sửa. Gộp từng đoạn: thường là cả hai bên cùng thêm block mới ở cùng chỗ nên giữ cả hai, nhưng cần kiểm tra trùng token trong `:root` / `@theme`.

## 4. Kiểm tra sau khi gộp

1. `grep` không còn import `app.api.project_presenters`, `app.application.studio_operations`, `app.pipeline.project_ingest`.
2. `python -m scripts.export_openapi`: diff với develop chỉ được khác ở những chỗ đã biết của refactor, và phải có `provider` / `source_has_audio`.
3. Test #348 trên cấu trúc mới: `test_studio_operations.py -k "audio or ocr or provider"`, `test_source_codec_dto.py`, `test_direct_upload_complete.py`, `test_ai_highlight_studio_handoff.py`, `test_download_media_facts.py`, `test_chinese_asr_engine_switch.py`, `test_whisper_worker_process.py`, `test_render_logo_asset_name.py`.
4. Full suite `-n 4` và so với danh sách lỗi có sẵn.
5. Frontend: `npm run build` + `NODE_OPTIONS=--no-experimental-webstorage npx vitest run`, đặc biệt `StudioInspector.noAudio.test.tsx` và `Studio.mobileTranscript.test.tsx`.

## 5. Đã kiểm tra trước

Các file develop sửa mà git tự gộp được (`ai_studio_handoff.py`, `direct_upload.py`, conftest, …) đều đã import theo đường dẫn mới. Không file nào còn trỏ tới module refactor đã xoá, ngoài các file conflict nêu ở trên.
