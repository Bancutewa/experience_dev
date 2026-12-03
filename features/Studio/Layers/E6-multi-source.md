# E6: Chèn nhiều nguồn (video / mp3 / ảnh)

> Plan: §3.5 (render), §5 (11, 13, 14). Phụ thuộc: E5.
> Mục tiêu: thả file video / mp3 / ảnh vào timeline thành layer mới, upload ngay, tính credit, xuất ra đúng.

**Đã chốt:**
- Định dạng: những gì hệ thống đang hỗ trợ (video: `ALLOWED_UPLOADS` trong `pipeline/source.py`; ảnh: như endpoint logo-image).
- Dung lượng tối đa: theo gói user (`entitlement.max_file_bytes`).
- Credit: key `source.storage` (`application/upload_billing.py`), quote → reserve → settle/release. **Hỏi xác nhận mỗi lần thêm file.**
- ⚠️ `ALLOWED_UPLOADS` hiện chỉ có video, **chưa có mp3**: phải hỏi user danh sách định dạng âm thanh trước T6.1.

## Backend trước

### T6.1 Upload file chèn thêm
- [ ] Endpoint khởi tạo upload cho project: kiểm tra định dạng + dung lượng gói, trả báo giá `source.storage`.
- [ ] User xác nhận → reserve credit → presign multipart lên R2 (dùng lại `application/direct_upload.py`).
- [ ] Upload xong: probe file (`probe_media`), tạo asset `s3:asset:{id}`, settle. Lỗi / hủy: release.
- [ ] Ảnh: dùng lại endpoint logo-image hiện có.

### T6.2 Dọn asset mồ côi
- [ ] Asset chèn thêm bị xóa cùng project (`PROJECT_RETENTION_HOURS`).
- [ ] ⏸ **Cần chốt:** có xóa sớm asset không còn clip nào trỏ tới không (lưu ý undo/redo vẫn cần file).

### T6.3 Render nhiều nguồn
- [ ] Video chèn: `trim`, `setpts=PTS-STARTPTS+start/TB`, scale/crop, `overlay=…:enable='between(t,start,end)'`, theo `order`.
- [ ] mp3: `atrim`, `adelay=start`, `volume`, `amix` cùng tiếng gốc + dub.
- [ ] Layer tắt / tắt tiếng thì bỏ.
- [ ] Worker tải asset từ R2 trước khi render.

### T6.4 Test BE
- [ ] pytest: định dạng sai, vượt dung lượng, thiếu credit, hủy giữa chừng (release), render overlay + mp3.

## Frontend

### T6.5 Thả / chọn file
- [ ] Nút "+" thêm Video / Âm thanh, và kéo file thẳng vào timeline.
- [ ] Hiện hộp xác nhận credit **mỗi lần**; user hủy thì không upload.
- [ ] Preview ngay bằng blob URL; thanh tiến độ upload trên clip.
- [ ] Upload xong mới ghi clip vào `tracks` (layer mới, nằm trên cùng).
- [ ] Upload lỗi: báo lỗi, bỏ clip tạm.

### T6.6 Modal + preview
- [ ] Modal Video chèn: như E5 (transform, crop, độ mờ, tắt tiếng).
- [ ] Modal Âm thanh: âm lượng, cắt `in`/`out`.
- [ ] Preview phát video chèn và mp3 đúng thời gian.

### T6.7 Undo/Redo
- [ ] Upload không vào lịch sử. Undo thêm clip thì file vẫn trên R2; redo gắn lại, không upload lại, không trừ credit.

### T6.8 Nghiệm thu
- [ ] Chrome: chèn video, mp3, ảnh; hủy xác nhận; upload lỗi; xuất file thật.
- [ ] Credit trừ đúng theo dung lượng.

## Xong khi
Chèn được video / mp3 / ảnh, xuất ra đúng, credit trừ đúng và có hỏi trước.
