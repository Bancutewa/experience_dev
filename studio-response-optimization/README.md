# Tối ưu API Studio — đọc file này trước

Nhánh code: `refactor/studio-partial-payload` (repo `tool-reup-video`), PR #284 → `develop`.

## Thư mục có gì

| File | Đọc khi nào |
|---|---|
| `README.md` (file này) | Luôn đọc trước: API hiện tại, trạng thái, việc tiếp theo, quy tắc code. |
| `history.md` | Muốn biết đã làm gì, vì sao chọn cách đó, commit nào. |
| `open-issues.md` | Chọn việc tiếp theo: lỗi/việc còn mở, đã phân tích nguyên nhân và hướng sửa. |
| `pr-284-walkthrough.html` | Thuyết trình PR #284 (flow, sequence diagram, giải thích code). |

Các file plan/tasks cũ (`implementation-plan.md`, `patch-input-plan.md`, `studio-data-issues.md`, `translation-voice-state-*.md`, `translated-overrides-removal-*.md`) đã gộp vào `history.md`. Bản gốc còn trong git (commit `445d2a5` của repo `tian-context`).

## Dữ liệu nằm ở đâu

`<STORAGE_DIR>/projects/<id>/studio/`:

| File | Chứa | Ai ghi |
|---|---|---|
| `translate.json` | Câu dịch hiện tại (`text` là nguồn duy nhất) | PATCH, translate xong, import |
| `tts_manifest.json` | Dub: audio, timing, `text` = text lúc đọc giọng | TTS xong, PATCH dub (giữ `text` cũ) |
| `transcript.json` | Lời thoại gốc | PATCH, whisper xong |
| `subtitle.json` | Style phụ đề | PATCH style |

DB `studio_documents`: tracks, inspector, cast, `revision`.

## API Studio hiện tại (sau PR #284)

| Thao tác | Request | Response / ghi chú |
|---|---|---|
| Vào trang, F5 | `GET /studio?tab=translate` | `translateSegments[]` mỗi câu kèm `dub` (không `text`), `needsRevoiceIds`. Không có `dubSegments`, `translatedOverrides`. |
| Đổi tab | Không request (tab đã tải). Lần đầu vào tab Lời thoại: `GET ?tab=transcript`. | |
| Sửa câu | `PATCH {base_revision, segmentUpdates: [câu đã sửa]}` | `{status, revision, needsRevoiceIds}`. Không GET sau đó. |
| Thêm/xóa/tách câu, kéo timeline | `PATCH {document: {translateSegments | dubSegments: cả mảng}}` | `{status, revision}`. Còn gửi cả mảng → `open-issues.md` #1. |
| Tạo giọng xong | Poll `GET /studio/operations/{id}` | `output.dubSegments` (không `text`) + `output.needsRevoiceIds`. Không GET studio, không PATCH. |
| Operation khác xong (translate, separate, render…) | Poll, rồi `GET ?tab=…` | Tải lại tab vì dữ liệu file đã đổi. |
| Sai revision | PATCH → 409 | FE GET bản mới rồi gửi lại. |

`needsRevoiceIds` = câu có dub `ready` + có `file`, và `trim(câu.text) != trim(dub.text)`. BE tính (`studio_document.needs_revoice_ids`), FE chỉ hiển thị.

## Trạng thái

| Đợt | Nội dung | Trạng thái |
|---|---|---|
| 1 | GET theo tab, revision check trước khi ghi, PATCH trả gọn | Xong, đã push |
| 2 | Gộp câu + dub, `needsRevoiceIds` ở BE, `segmentUpdates`, không GET sau TTS/đổi tab | Xong, đã push |
| 3 | Bỏ `translatedOverrides` | BE đã commit (`210a01bd`); FE xong + test tay xong, **chưa commit** |

## Việc tiếp theo (thứ tự đề xuất)

Chi tiết từng việc: `open-issues.md`.

1. Commit OV-FE (đợt 3).
2. #1 Thêm/xóa/tách câu chỉ gửi phần thay đổi (đã chốt thiết kế).
3. #6 Lỗi "chưa chọn chế độ dịch" bị ẩn (nhỏ, người dùng gặp thật).
4. #2 Chỉnh tốc độ rồi tạo lại giọng (người dùng báo, chưa điều tra).
5. #3 Output TTS chở cả manifest; #4 request TTS gửi cả danh sách dub (cùng hướng "chỉ gửi phần cần").
6. Chưa test tay: dịch lại toàn bộ, nhiều giọng, rút gọn nhiều câu; `./scripts/test-all.sh`.

## Quy tắc khi code

- Chạy với `/karpathy-guidelines` + `/ponytail`: sửa đúng phạm vi, cách đơn giản nhất, không abstraction thừa.
- Tên biến/hàm đủ nghĩa; comment giải thích *vì sao*.
- Plan + task ghi vào docs trước khi code; làm từng task, có test và checklist.
- Commit chỉ khi được yêu cầu; không thêm dòng `Co-Authored-By`.

## Lệnh test (máy local)

BE (Postgres test trong Docker, cổng 5433 — bật Docker Desktop trước):

```bash
cd backend
export POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test"
.venv/Scripts/python.exe -m pytest -q tests/<file>.py -p no:cacheprovider --basetemp=C:/project/test/pytest
```

FE (Node 26 phải tắt webstorage):

```bash
cd frontend
NODE_OPTIONS=--no-experimental-webstorage npx vitest run <file>
npm run build
```

Test đỏ có sẵn, không liên quan: BE `test_generate_subtitle_persists_s3_asset_and_survives_local_delete`, `test_studio_operation_create_normalizes_tts_options`, `test_vibi_srt_timing` (2), `test_localization_service` retry; `test_local_tts_thread_start_failure_releases_reservation` thỉnh thoảng đỏ khi chạy song song. FE `DownloadSingle.quote`; `WalletPackages` chập chờn khi máy bận.
