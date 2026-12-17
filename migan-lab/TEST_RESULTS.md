# Kiểm tra thực tế — 15/12/2026

Đã cài `.venv` và model trong chính thư mục `migan-lab` của repo đích, tách khỏi môi trường 4K Studio.

- **Smoke test model thật:** API validation, output 5 FPS/6 frame/1.2 giây; ảnh PNG ngoài ROI giữ nguyên pixel; byte-range video trả HTTP 206 để seek.
- **GPU thật:** NVIDIA RTX 3060, ONNX Runtime 1.23.2, cuDNN 9.10.2.21. Đã chạy inference, không chỉ kiểm tra nạp session. Tắt runtime fallback để GPU lỗi sẽ không âm thầm chạy CPU.
- **Test qua trình duyệt:** mở `source (2).mp4`, vẽ ROI bằng chuột, nhập lại ROI chính xác, lấy mốc 5 giây, preview frame, xuất video, xem ảnh ROI và huỷ job kế tiếp.
- **Thông số lượt thử:** ROI X=40 Y=592 W=1200 H=62; context X=64 Y=96; tile=512 overlap=64; feather=0; output=10 FPS; đoạn 5.0–6.2 giây; CRF=18/preset=fast.
- **Kết quả lượt chạy sau khi model đã nạp:** 12 frame, 3 tile/frame; 2.315 giây tổng; 2.015 giây xử lý; 1.691 giây ONNX; 5.95 FPS xử lý. RAM backend đỉnh ~953 MiB; VRAM **toàn GPU** đỉnh ~3292 MiB, có thể gồm app khác.
- **Video/audio:** MP4 đầu ra có video và audio cùng thời lượng 1.2 giây; video 10 FPS, 12 frame.
- **Giao diện:** không có JavaScript page error; viewport 390 px không tràn chiều ngang sau khi canvas cập nhật.

Đây là kiểm tra hoạt động trên đoạn ngắn, không phải đánh giá chất lượng trên toàn video. MI-GAN không dùng frame tham chiếu và có thể nhấp nháy khi chạy video. Thời gian lượt đầu nạp model/CUDA sẽ khác lượt chạy đã nạp model.

Test server dùng cổng 18765 đã dừng sau kiểm tra. Chạy `run.cmd` để tự mở app ở cổng 8765.

## Cập nhật kéo thả hai khung

Đã kiểm tra trên trình duyệt với video thật: di chuyển/resize/vẽ lại ROI; giới hạn khung trong ảnh; kéo cạnh và góc của context độc lập; di chuyển context giữ nguyên ROI; context không co vào trong ROI; Escape khôi phục thao tác đang kéo; số pixel cập nhật theo chuột. Preview CUDA thành công với `context_padding=[20,110,30,40]`, báo cáo nhận đúng bốn cạnh; API từ chối cạnh âm. Giao diện 390 px không tràn ngang, không có JavaScript page error.

## React/Vite + Uvicorn reload

- Frontend đã chuyển sang React, Vite dev server 5173, Fast Refresh. Backend Uvicorn 8080, `--reload --reload-dir backend`.
- Đã build production thành công bằng `npm run build`.
- Kiểm tra browser với `source (2).mp4`: kéo/resize ROI, chỉnh cạnh context, chạy clip MI-GAN và STTN ONNX bằng CUDA, lịch sử A/B và phát đồng bộ.
- `/api` proxy chuyển video byte range đúng HTTP 206.
- Đã sửa thật `App.jsx` và CSS khi job GPU đang chạy: UI cập nhật, giữ video/currentTime/ROI/tham số/lịch sử, tiếp tục polling cùng job, không tạo job trùng. Sau kiểm tra khôi phục toàn bộ nội dung file.
- Đã sửa thật Python khi job đang chạy: Uvicorn huỷ job qua lifespan shutdown, khởi động worker mới; Vite và launcher vẫn sống. Trên Windows các server dùng console nền tách biệt để tín hiệu Ctrl+C của reloader không làm dừng cả launcher.
- Không có JavaScript page error; viewport 390 px không tràn ngang.
- Đã dừng cả hai dev server sau kiểm tra; `run.cmd` bật lại cả hai. Restart backend reset nguồn/job trong RAM, cần mở lại video.


## STTN_DET Yao (2026-12-15)

7 unittest qua; Playwright kiểm tra DET/AUTO, mask preview, full/preview PNG khớp, color-only và A/B/mobile qua. Lõi khớp pixel mã upstream trên6frame/3window. Xem [BENCHMARK_STTN_DET.md](BENCHMARK_STTN_DET.md) cho thông số, kết quả và giới hạn.


## STTN_AUTO Yao PyTorch
13 unittest passed. CUDA FP16 parity with the former AutoEngine: 10 frames, max pixel difference 0. Playwright: preset/crop, FP16 15s clip (450 frames, 1280x720, audio), manual and auto-band previews identical to first clip frame, model switching, persistent history and mobile390 passed. Results: benchmarks/yao_auto_source2_15s/. Timing overlaps CPU regression tests and is not an isolated performance benchmark.



## Compact report and time_model exports
16 unittest passed. Report/FPS units, missing legacy GPU statistics, time_model folder/video/TXT, legacy folder recovery and ID checks passed. Browser test passed six main cards, collapsed technical details, real90-frame CUDA clip with GPU mean/peak, TXT filename, reload history, video Range and mobile390. Artifacts: benchmarks/compact_report/.



## VideoWipe ONNX FP16
19 unittest passed. CUDA smoke validates all3graph FP16 inputs/outputs and finite predictions. Sequential6s/180frame warm runs: FP32 15.946s/11.29FPS; FP16 10.411s/17.29FPS. Encoded ROI difference MAE1.228/255,p995/255 (not ground truth). Playwright passed model switching without parameter changes, CPU disabled for FP16, CUDA preview within1/255 of same clip first frame, history and mobile390. Artifact set: benchmarks/onnx_fp16/. Preview decoder batch differs and can cause one-level FP16 rounding; full pipeline otherwise identical to FP32. See BENCHMARK_ONNX_FP16.md for memory scope and limits.

