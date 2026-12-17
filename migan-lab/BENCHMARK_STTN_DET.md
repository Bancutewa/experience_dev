# So sánh STTN_DET Yao và STTN_AUTO ONNX

Nguồn `source.mp4`, 15 giây đầu, 852×480, 30 FPS, 450 frame; ROI x0/y375/w852/h70; RTX3060 12GB, driver610.88, CUDA FP32; batch50, lân cận±5, tham chiếu cách10; H.264 CRF17/fast. Có warm-up trước từng phép đo; thời gian tổng gồm xử lý, tạo mask và xuất video, không gồm warm-up. Chạy tuần tự trong cùng worker.

DET: toàn bộ ứng viên (thực tế3–4/window), dải full-width432×240, mask OCR + trắng/cyan, nở3px, ngưỡng190, bộ lọc legacy đúng nguồn; không tách cảnh. AUTO: tối đa2tham chiếu, crop ngữ cảnh y240:480 resize640×120, tách cảnh ngưỡng27. Hai cấu hình để so sánh lựa chọn thực tế, không phải phép đo cùng kiến trúc/tham số hoàn toàn.

| Chế độ | Tổng giây | FPS xử lý | Giây mạng | Giây mask | RAM đỉnh MiB | VRAM toàn GPU MiB |
|---|---:|---:|---:|---:|---:|---:|
| STTN_DET Yao + OCR/màu | 72.514 | 6.23 | 45.368 | 24.328 | 1817 | 11330 |
| STTN_AUTO ONNX | 38.36 | 11.83 | 33.367 | 0 | 2640 | 8381 |

VRAM lấy mẫu toàn GPU0 khoảng1giây/lần, gồm CUDA context và ứng dụng khác; không phải lượng cấp phát riêng model. Đỉnh VRAM thay đổi đáng kể giữa hai lượt đo, nên không dùng số này để xếp hạng mức nhẹ của model. RAM là tiến trình backend, có thể còn bộ nhớ runtime sau khi chuyển model. Số liệu một lần chạy trên máy hiện tại, không đại diện mọi GPU/video. `report.json` của từng bản giữ đầy đủ tham số và cửa sổ tham chiếu.

## Quan sát chất lượng

- Mốc5giây: DET xoá chữ và giữ phần áo/ghế bên ngoài nét chữ rõ hơn AUTO. Chi tiết dây/trang trí bị chữ che vẫn có thể bị tái tạo sai; bản3tile cũ giữ một số chi tiết tốt hơn.
- Mốc8giây: cả hai xoá câu chữ cyan, nhưng phần váy dưới chữ vẫn có biến dạng; DET giới hạn ảnh hưởng tốt hơn nhờ mask.
- Mốc12giây không có phụ đề: DET giữ nguyên nền trước encode; AUTO vẫn có thể tái tạo ROI và làm mờ tay/nồi dù không có chữ.
- Không có video nền sạch làm ground truth, nên không dùng PSNR/SSIM để khẳng định chất lượng xoá chữ. Cần xem video để tự đánh giá nhấp nháy; batch độc lập và cảnh cắt có thể gây thay đổi giữa frame.

Các file local trong `benchmarks/sttn_det_source_15s/`: `yao_sttn_det.mp4`, `sttn_auto_onnx.mp4`, `comparison_roi.mp4` (4 hàng: gốc / STTN3tile cũ / DET Yao / AUTO), ảnh tại1/5/8/12/14.5giây, report JSON và ảnh UI.

## Kiểm tra triển khai

- 7 kiểm thử unittest qua, gồm MI-GAN inference thật, ROI/context, chọn references, mask màu/ROI, tuỳ chọn màu vàng và validation.
- Playwright qua: ba lựa chọn model, preset cũ, clip DET CUDA, mask preview, preview khớp PNG frame đầu clip, bỏ OCR, giới hạn refs, lịch sử A/B, viewport390px; không lỗi JavaScript.
- Đối chiếu bằng cách chạy chính hàm `inpaint`, `get_ref_index`, `Stack`, `ToTorchFormatTensor` lấy từ mã Yao với cùng mạng/trọng số:6frame,3cửa sổ chồng lấn, sai khác pixel lớn nhất0 sau cùng bước ghép native-mask của app. Mask rỗng giữ nguyên ảnh; ngoài mask giữ nguyên pixel trước encode.
- Hai video đầu ra đủ450frame/30FPS/15giây. Build Vite thành công. Checkpoint có sẵn tại máy được kiểm tra SHA-256; chưa thử lại đường tải Google Drive trên môi trường mới.

Lõi: [Yao STTN_DET](https://github.com/YaoFANGUK/video-subtitle-remover/blob/main/backend/inpaint/sttn_det_inpaint.py). Các mở rộng app: mask riêng từng frame, native-mask guard và giới hạn tham chiếu tuỳ chọn. Không phải pipeline3tile đã tạo `source_STTN_15s.mp4` cũ.
