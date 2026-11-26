# T13c: Thanh tiến độ (%) khi đăng bài

> Phụ thuộc: T13 (giao diện 3 tab). Làm trước T13b. User yêu cầu 2026-11-13.

## Checklist

- [x] Test thật xem Facebook có cho % không (2026-11-13, xem "Đo thật")
- [x] User chốt cách hiển thị
- [x] Backend: cột `progress`, đếm byte khi tải lên, API trả `progress`
- [x] Frontend: thanh tiến độ ở tab Lịch sử
- [x] Test (pytest + vitest) + đăng thật video thường (Reels: chưa đăng thật được, không còn project ≤ 90 giây)
- [x] User duyệt (2026-11-13)

## Xong khi
Bài "Đang tải lên" có thanh % chạy thật; "Facebook đang xử lý" có thanh chạy liên tục; test pass.

## Quyết định (user chốt 2026-11-13)

- **A:** mỗi giai đoạn một thanh riêng. "Đang tải lên" có %; "Facebook đang xử lý" chỉ có % nếu Facebook cho, không thì thanh chạy liên tục.
- **B:** chỉ hiện ở tab Lịch sử (Đăng ngay xong đã tự sang tab này).
- **C:** làm đơn giản nhất: không tính % bước tải video từ kho về server, thanh đứng 0% đến khi bắt đầu gửi.

## Đo thật (2026-11-13, OnlyYasuo, hỏi Facebook trạng thái video mỗi 2 giây)

| | Reels 32 MB | Video thường 288 MB |
|---|---|---|
| Tải từ kho về server | ~2–4 s | ~2–4 s |
| Gửi lên Facebook | ~14 s | ~26 s |
| Facebook xử lý | ~30 s | ~70 s |

- Lúc gửi, Facebook chỉ trả `uploading_phase.status = "in_progress"`, **không có số byte**; `bytes_transferred` chỉ có khi đã xong → % tải lên phải tự đếm phía mình.
- Lúc xử lý, Facebook có trả `processing_progress` nhưng đứng **0** suốt (cả 2 bài) rồi nhảy sang `ready` → không có % thật, hiện thanh chạy liên tục.

## Kế hoạch

1. **Backend**
   - Migration: `publish_jobs.progress` (Integer, null).
   - `graph.py`: `_call(..., on_sent=)` đếm số byte đã gửi của body (Reels: file; video thường: body multipart của từng khúc 64 MB) — không đổi cách gửi, không đổi cỡ khúc.
   - `publish.py`: lúc bắt đầu gửi `progress = 0`; cập nhật mỗi 10% (cùng bước `PROGRESS_STEP_PERCENT` đang dùng để ghi log).
   - API `job_json` trả `progress` chỉ khi `status = uploading`, còn lại `null`. Cập nhật `docs/api/openapi.json`.
2. **Frontend** (`HistoryTab.tsx`): "Đang tải lên" → thanh + "45%"; "Facebook đang xử lý" → thanh chạy liên tục + "Thường mất 30 giây – vài phút". Dùng lại class `studio-activity-track` của Studio.
3. **Test**: pytest đếm byte + cập nhật progress; vitest thanh tiến độ; đăng thật 1 Reels + 1 video thường.

## Đã làm (2026-11-13)

- Migration `202611140000_publish_jobs_progress.py`: `publish_jobs.progress` (Integer, null). Đã chạy trên DB dev.
- `graph.py`: `_CountingBody` (body có `__len__` cho Content-Length, đếm byte mỗi lần `read`); `reels_upload(..., on_sent=)`; `page_video_transfer(..., on_sent=)` tự dựng body multipart bằng `urllib3.encode_multipart_formdata` (giống hệt requests làm) để đếm được. Cỡ khúc 64 MB giữ nguyên.
- `publish.py`: `_progress_reporter` lưu `progress` mỗi 10% (thay cho đoạn chỉ ghi log cũ); bắt đầu gửi `progress = 0`.
- `job_json`: `progress` chỉ khi `uploading`. openapi không mô tả response bài đăng (dict) nên không đổi.
- Frontend `HistoryTab.tsx`: thanh % + "Đang gửi video lên Facebook." / thanh chạy liên tục + "Facebook đang xử lý video, thường mất từ 30 giây đến vài phút."; dùng lại `studio-activity-track`. i18n vi/en.

## Kết quả

- pytest Facebook (graph, publish, link, callbacks): 140 pass (thêm: đếm byte Reels / khúc video thường, `_CountingBody`, lưu mỗi 10%, API chỉ trả `progress` khi uploading). Kiểm tra thêm bằng server HTTP cục bộ: Content-Length đúng, body nguyên vẹn, multipart đọc lại đúng.
- vitest `features/publishing`: 48 pass; `tsc -b` pass.
- Chrome, video thường 288 MB (job 13): thanh 0 → 10 → 20 → 40 → 60 → 70 → 90 → 100% → "Facebook đang xử lý" thanh chạy liên tục → "Đã đăng", thanh biến mất. DB `progress = 100`.
- Lưu ý test: DB test dựng bằng `create_all`, schema `pytest_master` đã có bảng nên phải `ALTER TABLE ... ADD COLUMN progress` tay.
- Phát hiện (chưa sửa): `publish.py` `reel_offset()` đọc `bytes_transfered` (sai chính tả), Facebook thật trả `bytes_transferred` → Reels bị đứt giữa chừng sẽ gửi lại từ đầu thay vì gửi tiếp.
