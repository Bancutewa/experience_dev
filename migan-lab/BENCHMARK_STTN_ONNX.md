# MI-GAN vs STTN ONNX — source (2).mp4, 15 giây

Đo trên NVIDIA RTX 3060 12 GB, i5-12400F. Đoạn **0–15 giây**, 1280×720, 30 FPS, 450 frame. Mỗi model/cấu hình được chạy preview để nạp và làm nóng session trước khi đo video; thời gian nạp vẫn được ghi riêng trong JSON.

Giữ chung ROI **X=40, Y=592, W=1200, H=62**, context `[trái=40, trên=112, phải=40, dưới=66]` (crop toàn khung ngang, Y=480–720), feather=0, CRF=18/preset=fast. MI-GAN chia 3 tile 512 px/overlap 64; STTN dùng crop 640×120, float32, batch=50, lân cận ±5, ngưỡng cảnh=25. Các cấu hình STTN đều dùng cùng file ONNX đã xác minh SHA-256.

| Cấu hình | Tổng (s) | Xử lý (FPS) | Tham chiếu TB thực tế | RAM backend đỉnh (MiB) | VRAM **toàn GPU** đỉnh (MiB) |
|---|---:|---:|---:|---:|---:|
| MI-GAN | 69.666 | 6.50 | — | 957 | 4845 |
| STTN tối đa 4, cách 10 | 47.106 | 9.65 | 3.56 | 1990 | 10439 |
| STTN tối đa 4, cách 20 | 42.084 | 10.81 | 2.18 | 1929 | 9885 |
| STTN tối đa 2, cách 10 | 42.358 | 10.74 | 1.98 | 1826 | 8953 |

VRAM là số đo `nvidia-smi` toàn GPU 0, có thể gồm ứng dụng khác, không phải lượng riêng của model. Lấy mẫu khoảng 1 giây nên có thể bỏ qua đỉnh rất ngắn. Số liệu là một lượt thử mỗi cấu hình, không phải trung bình nhiều lần; chênh vài phần trăm có thể dao động. MI-GAN baseline giữ nguyên code/cấu hình, được dùng lại sau khi tối ưu workspace của STTN. Thời gian xử lý bao gồm decode, resize, model và ghi pipe FFmpeg; tổng còn gồm nạp model/flush encode.

## Chất lượng quan sát

Đã xem ảnh so sánh cùng frame ở 5, 8, 12 và 14.5 giây:

- MI-GAN xoá được chữ nhưng tái tạo sai dải nền: xuất hiện vệt/đường ngang giả, phần vải và thanh ngang bị biến dạng rõ.
- STTN giữ hình dạng nền quanh chỗ chữ tốt hơn trên các mẫu này. Vùng xoá vẫn có độ mềm/nhòe; không phải phục hồi hoàn hảo.
- Ba cấu hình STTN khá gần nhau ở các frame đã xem; chưa thấy khác biệt lớn đủ để khẳng định 4 tham chiếu tốt hơn 2 trên đoạn này.

Không có video nền sạch làm ground truth, nên không tính PSNR/SSIM và không xem độ khác giữa hai kết quả như điểm chất lượng. Ảnh tĩnh chưa đủ kết luận độ nhấp nháy trên toàn clip; video so sánh được xuất để người dùng xem chuyển động trực tiếp.

**Cấu hình khởi đầu đề xuất cho đoạn này:** STTN tối đa **2 tham chiếu**, khoảng cách **10**, lân cận **5**, batch **50**. Gần bằng tốc độ cấu hình cách 20 nhưng VRAM quan sát thấp hơn. Cảnh khó/chuyển động khác cần thử lại. STTN ONNX float32 trong app này dùng VRAM nhiều hơn MI-GAN và không tương đương hiệu năng bản STTN_AUTO PyTorch FP16 đã chạy trước.

## Mở kết quả

- [Video so sánh ROI: gốc + bốn cấu hình](benchmarks/source2_15s/comparison_roi.mp4)
- [Ảnh cùng frame ở giây 5](benchmarks/source2_15s/quality_05.0s.png)
- [Ảnh cùng frame ở giây 12](benchmarks/source2_15s/quality_12.0s.png)
- [MI-GAN](benchmarks/source2_15s/migan.mp4)
- [STTN 4/cách 10](benchmarks/source2_15s/sttn_ref4_stride10.mp4)
- [STTN 4/cách 20](benchmarks/source2_15s/sttn_ref4_stride20.mp4)
- [STTN 2/cách 10](benchmarks/source2_15s/sttn_ref2_stride10.mp4)
- [Báo cáo JSON của bốn lượt](benchmarks/source2_15s/summary.json)

## Kiểm tra hoạt động

- Bốn video đều 450 frame / 30 FPS / 15 giây, có audio cùng thời lượng.
- Kiểm tra trình duyệt: đổi model bật/tắt đúng trường tham số; chạy cả hai bằng CUDA; lịch sử A/B giữ cùng đầu vào; phát đồng thời; preview temporal; huỷ job; viewport 390 px không tràn; không có JavaScript page error.
- Ảnh PNG STTN giữ nguyên pixel ngoài ROI. Preview so với frame đầu của clip ở cùng cấu hình: sai khác trung bình ~0.0004/255, tối đa 1/255 do tính toán float32; cùng cửa sổ thời gian.
- Bộ chọn tham chiếu có test cho giới hạn số lượng, bước lấy mẫu, loại trùng lân cận và cảnh quá ngắn. API ngữ cảnh cũ vẫn hoạt động.

Đây là adapter dùng model ONNX của VideoWipe, thêm cap số tham chiếu và crop theo khung kéo thả của app; không phải benchmark nguyên bản VideoWipe CLI. Xem `THIRD_PARTY.md` về nguồn model và license.
