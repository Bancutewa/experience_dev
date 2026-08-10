# Day 8 — Task checklist

Narrative và contract đầy đủ: `Day_8.md`.

> Trạng thái được reset ngày 2026-08-10 sau khi đối chiếu code. Backend render/import, modal Export và ZIP đã tồn tại; cầu nối từ edited Studio state sang ASS/render chưa được triển khai.

---

## Baseline đã có — không làm lại

- [x] `POST /api/projects/{id}/studio/assets` import ASS thành completed subtitle operation.
- [x] `POST /api/projects/{id}/studio/operations` tạo background render operation từ subtitle operation.
- [x] Backend burn ASS bằng `render_transform(..., aspect="", subtitle_path=...)` và tạo `full_output.mp4`.
- [x] Frontend poll operation, download artifact có auth, hiển thị năm lựa chọn Export và Download All (ZIP).

## Task 8.1 — ASS snapshot builder — `2.0h` · P0

- [x] Tạo `frontend/src/features/studio/studioAssBuilder.ts` không thêm dependency.
- [x] Build original/translated text đúng với preview và translated override.
- [x] Map timing + các style có ASS equivalent sang ASS v4.00+.
- [x] Escape ASS text và xử lý segment invalid/rỗng an toàn.
- [x] Không mutate/sắp xếp trực tiếp React state.
- [x] Thêm runnable self-check và xác nhận FFmpeg/libass đọc được output.
- [x] Chặn `lineSpacing != 0` thay vì âm thầm render sai vì ASS chuẩn không có line-height.

**Done when:** file ASS phản ánh chính xác state hiện tại và FFmpeg/libass đọc được.

## Task 8.2 — Snapshot-before-render flow — `1.5h` · P0

- [x] Dùng `importStudioAsset` trong `Studio.tsx`.
- [x] Dùng `subtitleInputOperation` làm source of truth chung cho preview và export mode.
- [x] Upload ASS snapshot với lineage whisper/translate đúng.
- [x] Chờ import trả về rồi render bằng chính `createdSubtitleOperation.id`.
- [x] Không render bằng `subtitleOperation` cũ hoặc tìm “latest” gián tiếp.
- [x] Chặn double submit, thiếu source operation và không có segment hợp lệ.
- [x] Dùng cùng snapshot builder cho Generate subtitle và Generate full.
- [x] Cho phép Generate full trực tiếp khi source sẵn sàng, không bắt buộc tạo ASS thủ công trước.
- [x] Hiển thị lỗi build/import/render trong Subtitle inspector hoặc Export modal.

**Done when:** mỗi render operation luôn phụ thuộc ASS snapshot vừa tạo.

## Task 8.3 — Export state polish — `1.0h` · P1

- [x] Hiển thị tuần tự `Preparing subtitle…` → `Rendering…` → ready/failed.
- [x] Không hiển thị/download MP4 cũ như bản current khi ASS snapshot mới chưa render xong.
- [x] Download chỉ bật khi artifact tồn tại và tiếp tục dùng authenticated helper.
- [x] Operation mới cập nhật đúng Assets panel và năm dòng Export.
- [x] Giữ ZIP là download artifact, không dùng ZIP để kích hoạt render.

## Task 8.4 — Backend regression — `0.5h` · P0

- [x] Test import translated ASS → render bằng operation vừa import.
- [x] Assert `run_render` nhận đúng source/ASS và output tên `full_output.mp4`.
- [x] Không đổi backend contract nếu regression hiện tại vẫn đúng.

## Task 8.5 — Verification — `1.0h` · P0

- [ ] `npm.cmd run build`.
- [ ] `npm.cmd run lint`.
- [ ] Backend Studio tests.
- [ ] `git diff --check` trong nested repo.
- [ ] Manual original edit/timing/add-delete/style → MP4 đúng.
- [ ] Manual translated override → MP4 dùng text mới.
- [ ] Reload → artifact/history/download vẫn đúng.

## Không nằm trong Day 8

- [ ] Không làm Save/autosave Studio draft.
- [ ] Không thêm subtitle player/dependency mới.
- [ ] Không làm FFmpeg progress phần trăm, multi-track hoặc subtitle animation.
