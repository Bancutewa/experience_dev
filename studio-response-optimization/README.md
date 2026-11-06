# Tối ưu API Studio — đọc file này trước

> **Scope đã đóng (2026-11-06).**

Nhánh code (repo `tool-reup-video`): `refactor/studio-partial-payload` (PR #284, đã merge vào `develop`); `refactor/studio-tts-partial-dubs` (`3f05940b`, chưa push).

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
| Vào trang, F5 | `GET /studio?tab=translate` | `translateSegments[]` mỗi câu kèm `dub` (không `text`), `needsRevoiceIds`, `voiceoverNeedsRebuild`. Không có `dubSegments`, `translatedOverrides`. |
| Đổi tab | Không request (tab đã tải). Lần đầu vào tab Lời thoại: `GET ?tab=transcript`. | |
| Sửa / thêm câu | `PATCH {base_revision, segmentUpdates: [câu sửa hoặc câu mới]}` | `{status, revision, needsRevoiceIds, voiceoverNeedsRebuild}`. Không GET sau đó. Câu mới chưa có dub → nằm trong `needsRevoiceIds`. |
| Xóa câu | `PATCH {base_revision, deletedSegmentIds: [id]}` | Như trên. BE xóa luôn dub của câu đó. |
| Đổi tốc độ, kéo clip giọng | `PATCH {base_revision, dubUpdates: [dub đó]}` (`deletedDubIds` để xóa dub) | Như trên. Dub cũ giữ `text`. |
| Sửa lời thoại (tab Lời thoại) | `PATCH {document: {transcriptSegments: cả mảng}}` | `{status, revision}`. Còn gửi cả mảng. |
| Tạo giọng xong | Poll `GET /studio/operations/{id}` | `output.dubSegments` (không `text`) + `output.needsRevoiceIds` + `output.voiceoverNeedsRebuild`. Không GET studio, không PATCH. |
| Operation khác xong (translate, separate, render…) | Poll, rồi `GET ?tab=…` | Tải lại tab vì dữ liệu file đã đổi. |
| Sai revision | PATCH → 409 | FE GET bản mới rồi gửi lại. |

`needsRevoiceIds` = câu cần đọc giọng (tốn credit): dub `ready` + có `file` mà `trim(câu.text) != trim(dub.text)`, hoặc câu chưa có dub trong project đã có giọng. BE tính (`studio_document.needs_revoice_ids`), FE chỉ hiển thị.

`voiceoverNeedsRebuild` = file `voiceover.wav` không còn khớp dub hiện tại (xóa câu có giọng, đổi tốc độ, kéo clip): `voice_hash` của dub hiện tại khác hash chốt lúc tạo giọng — đúng phép so render dùng để chặn. Bấm "Cập nhật lồng tiếng" dựng lại (0 credit nếu không có câu đổi text). BE tính (`studio_document.voiceover_needs_rebuild`).

## Trạng thái

| Đợt | Nội dung | Trạng thái |
|---|---|---|
| 1 | GET theo tab, revision check trước khi ghi, PATCH trả gọn | Xong, đã push |
| 2 | Gộp câu + dub, `needsRevoiceIds` ở BE, `segmentUpdates`, không GET sau TTS/đổi tab | Xong, đã push |
| 3 | Bỏ `translatedOverrides` | Xong (`210a01bd`, `f3118448`), test tay xong |
| 4 | Thêm/xóa câu + sửa dub chỉ gửi phần thay đổi; dub do BE quản lý khi thêm/xóa; `voiceoverNeedsRebuild`; "Cập nhật lồng tiếng" giữ tốc độ (`open-issues.md` #1, #1b) | Xong (`af0183e8`, `4d0a2354`, `ac94cb8d`), test tay xong |
| 5 | Response TTS bỏ manifest; render không gửi dub; TTS / rút gọn chỉ gửi dub thay đổi (`open-issues.md` #3, #4) | Xong (`3f05940b`, nhánh `refactor/studio-tts-partial-dubs`, chưa push); test tay một phần (nhiều giọng đã test) |

## Đóng scope (2026-11-06)

Không làm tiếp. Còn lại (chi tiết ở `open-issues.md`, chỉ để tra cứu):
- Test tay phần còn lại của #3 + #4: render, câu mới, xóa câu có giọng, rút gọn AI, popup rút gọn tự động.
- #6 Chưa test tay: kéo clip giọng, render sau khi dựng lại voiceover, dịch lại toàn bộ, rút gọn nhiều câu; `./scripts/test-all.sh`.
- #1c: bỏ `speaker`/`status` của câu dịch.
- Lời thoại (transcript) vẫn gửi cả mảng; dọn mảng + metadata thừa khỏi `document` của PATCH.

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
