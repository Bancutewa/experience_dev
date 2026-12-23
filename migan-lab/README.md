# Inpainting Lab — MI-GAN / STTN AUTO / STTN DET

App thử xoá phụ đề bằng **MI-GAN**, **STTN_AUTO ONNX từ VideoWipe**, hoặc **STTN_DET mask nét chữ theo Yao**. Backend FastAPI/Uvicorn ở **8080**, frontend **React + Vite ở 5173**, có hot reload khi sửa code. MI-GAN/AUTO không cần PyTorch; DET dùng PyTorch và RapidOCR tuỳ chế độ mask. App dùng môi trường Python riêng.

Kết quả chạy thử cùng 15 giây: [BENCHMARK_STTN_ONNX.md](BENCHMARK_STTN_ONNX.md), kèm video và ảnh so sánh trong `benchmarks/source2_15s/` của bản local.

## Chạy trên Windows

Cần Python 3.10+ (khuyến nghị 3.12), **Node.js 22.12+** và npm, internet khi cài thư viện. GPU cần driver NVIDIA phù hợp CUDA 12; bộ CUDA/cuDNN runtime được cài bằng extras của ONNX Runtime.

```powershell
cd C:\project\tool-cutclip\tian-context\migan-lab
powershell -ExecutionPolicy Bypass -File .\setup.ps1
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Mở giao diện tại **http://127.0.0.1:5173**. Backend: **http://127.0.0.1:8080**, API docs: http://127.0.0.1:8080/docs. `run.cmd` chạy cả hai server; Ctrl+C dừng cả hai. Launcher tách console nền trên Windows để tín hiệu reload Uvicorn không làm tắt frontend, log vẫn hiện trong terminal đang chạy.

Hoặc double click `setup.cmd` rồi `run.cmd`. Chạy CPU: `setup.cmd -Device CPU`. Python không có trong PATH: `setup.cmd -Python "C:\duong-dan\python.exe"`. Đổi cổng: `run.cmd -Port 8081 -FrontendPort 5174`; launcher tự chuyển API proxy theo backend port.

## Sửa code và hot reload

- **React/JSX/CSS:** sửa file trong `frontend/src/`, Vite tự cập nhật trình duyệt. Các thay đổi JSX/CSS thông thường giữ video đang mở, ROI, tham số, lịch sử và tiếp tục polling cùng job. Thay đổi cấu trúc hooks hoặc refresh toàn trang có thể reset state.
- **Python:** Uvicorn `--reload --reload-dir backend` chỉ theo dõi mã backend, không reload vì ghi video/model/log. Sửa Python sẽ khởi động lại backend; job đang chạy được yêu cầu huỷ, danh sách nguồn/job trong RAM được reset. Mở lại video sau khi backend reload.
- Chạy riêng từng bên bằng `run-backend.cmd` và `run-frontend.cmd`, hoặc hai terminal:

```powershell
# Terminal 1: tại thư mục migan-lab
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8080 --reload --reload-dir backend

# Terminal 2
cd frontend
npm run dev
```

Vite proxy toàn bộ `/api` (kể cả upload, video Range/seek và file kết quả) sang backend 8080. Nếu chạy từng bên với backend port khác, đặt `API_PROXY_TARGET` hoặc `frontend/.env.local` theo `frontend/.env.example`.

Build bản tĩnh: `cd frontend; npm run build`. Sau đó chạy backend với `run-backend.cmd -NoReload`; Uvicorn sẽ phục vụ `frontend/dist` ở 8080 nếu thư mục build có sẵn khi backend khởi động. Khi dev/hot reload, vẫn mở **5173**. Frontend có `package-lock.json`; dùng `npm ci` để cài lại đúng dependency.

Setup tạo `.venv` riêng, không dùng môi trường 4K Studio. ONNX Runtime được cố định ở **1.23.2 / CUDA 12**, cuDNN **9.10.2.21**, để tránh tự nâng lên runtime không tương thích. Không cài `onnxruntime` CPU và `onnxruntime-gpu` cùng lúc. Setup tải model nếu chưa có. FFmpeg do `imageio-ffmpeg` cung cấp; cũng có thể đặt biến môi trường `FFMPEG_BINARY` trỏ tới bản sẵn có.

## Thử nhanh

1. Dán đường dẫn `C:\Users\trann\Videos\source (2).mp4` và bấm **Mở đường dẫn**, hoặc chọn file để upload. Đường dẫn được đọc trực tiếp, không sao chép video gốc.
2. Chọn **Vùng xoá** (đỏ) hoặc **Ảnh quanh ROI** (xanh) ở thanh ngay trên video. Kéo bên trong để di chuyển, kéo 8 tay nắm ở cạnh/góc để thay đổi kích thước. Nút **Vẽ lại khung** cho phép vẽ khung mới, **Escape** huỷ thao tác đang kéo. Các ô pixel cập nhật ngay. MI-GAN/AUTO xoá hình chữ nhật ROI; DET chỉ sửa mask nét chữ bên trong ROI.
3. Chọn thời điểm bắt đầu, độ dài mặc định **15 giây**. `Độ dài = 0` chạy từ mốc bắt đầu đến cuối.
4. Bấm **Preview 1 frame** trước. Nút này lấy frame tại `Bắt đầu`, không tự lấy vị trí playhead; bấm **Lấy mốc hiện tại** để dùng thời điểm đang xem.
5. Chỉnh vùng ảnh quanh ROI rồi chạy **Xử lý video**. Xem ảnh trước/sau, video kết quả và tải `report.json`.

Chọn model ở đầu form, giữ chung ROI/ngữ cảnh/FPS/thời gian khi đổi model. Lịch sử đọc các video hoàn tất từ report trên ổ đĩa, vẫn còn sau khi refresh hoặc khởi động lại backend. Có chọn A/B, tải video/report, xem lại ảnh và thông số từng lượt.

Ví dụ ROI đã dùng trước đây cho video 1280×720: X=40, Y=592, Rộng=1200, Cao=62. Vui lòng kiểm tra lại đúng video/frame trước khi chạy toàn bộ.

## Các thông số thực sự làm gì?

| Thông số | Hành vi |
|---|---|
| FPS | `0` giữ FPS nguồn. FPS khác tạo video đầu ra CFR ở FPS đó, mọi frame đầu ra đều được MI-GAN xử lý. Giữ tốc độ phát/thời lượng, không để nguyên các frame có phụ đề xen kẽ. |
| Ngữ cảnh trái / trên / phải / dưới | Bốn cạnh chỉnh độc lập bằng kéo thả hoặc nhập pixel. Khung xanh hiển thị tổng phạm vi quanh ROI, luôn bao hết vùng cần xoá. Khi di chuyển ROI, các khoảng mở rộng đi theo ROI; khi di chuyển khung xanh, ROI giữ nguyên và các khoảng mở rộng thay đổi. Mỗi tile lấy ngữ cảnh tương ứng, crop resize về 512×512 trước khi đưa vào model. |
| Chiều rộng tile | Chia ROI rộng thành các đoạn ngang. Mặc định 512 px nguồn; `0` chạy một vùng. Tile nhỏ có thể giữ chi tiết tốt hơn nhưng tăng số lần inference và gây khác biệt giữa tile. |
| Chồng lấn tile | Trộn kết quả giữa các tile bằng trọng số, giảm đường nối. Phải nhỏ hơn chiều rộng tile. Các phần phụ đề khác trong crop vẫn bị mask để model không học lại chữ còn bên cạnh. |
| Feather | Làm mềm mép **bên trong** ROI; 0 ghép trực tiếp. Nếu ROI sát viền chữ, feather có thể giữ lại viền chữ. |
| Frame tham chiếu tối đa | STTN_AUTO: 0–24; DET thêm -1 = mọi ứng viên. Chọn ứng viên trên lưới khoảng cách đều, bỏ frame đã thuộc nhóm lân cận, giữ các frame gần tâm nhất đến giới hạn đã đặt. Cảnh ngắn hoặc lưới thưa có thể cho số thực tế ít hơn giới hạn. `0` vẫn dùng frame lân cận. |
| Khoảng cách tham chiếu | Chỉ STTN, đơn vị **frame đầu ra**, không phải giây. Ví dụ 10 frame / 30 FPS ≈ 0.333 giây. AUTO bắt đầu lưới ở đầu cảnh trong nhóm; DET ở đầu nhóm. |
| Frame lân cận mỗi phía | STTN lấy cửa sổ ±N frame, tâm cửa sổ tiến N frame mỗi lần. Trung bình các dự đoán chồng nhau trước khi ghép ROI. |
| Frame mỗi nhóm | STTN xử lý tối đa N frame trong một lượt (mặc định 50); không đọc toàn video vào RAM. Không lấy tham chiếu vượt ranh giới nhóm. Tăng nhóm có thể giúp tìm thêm tham chiếu nhưng tốn RAM/VRAM. |
| Ngưỡng chuyển cảnh | Chỉ STTN_AUTO: so độ chênh trung bình ảnh xám 80×45 giữa hai frame liên tiếp; trên ngưỡng thì không tham chiếu qua cảnh đó. `0` tắt. Đây là heuristic, chuyển động mạnh cũng có thể bị chia cảnh. |
| Auto / CUDA / CPU | Auto thử CUDA khi nạp session và có thể chọn CPU nếu không khởi tạo được. CUDA bắt buộc provider CUDA khởi tạo được. Lỗi GPU trong khi inference sẽ báo lỗi, không tự chạy lại ngầm bằng CPU. Báo cáo ghi provider thực tế. Một số toán tử vẫn có thể chạy CPU. |
| CRF / preset | Điều khiển chất lượng và tốc độ encode H.264 bằng CPU, không thay đổi MI-GAN. |

MI-GAN vô hiệu hoá thông số thời gian; cả hai STTN vô hiệu hoá tile. MI-GAN chạy crop/tile 512×512; AUTO chạy toàn crop ngữ cảnh 640×120. Hai chế độ này ghép vào ROI đỏ. DET chạy dải từ mask 432×240 và chỉ ghép nét mask; xem hướng dẫn DET phía dưới. STTN_AUTO học xoá mẫu chữ, không nhận input mask; ROI chỉ giới hạn phần được ghép lại.

STTN preview dùng nhóm đầu của **đoạn đã chọn**, các cửa sổ transformer tương ứng frame đầu và cùng cách trung bình như chạy clip. Preview có thể đọc nhiều frame nhưng chỉ xuất một ảnh; số `frames` trong metrics là số ảnh xuất. `temporal.input_frames` ghi số frame ngữ cảnh đã đọc.

## Đầu ra và hiệu năng

- `data/<job-id>/result.mp4`: H.264/yuv420p, AAC nếu video nguồn có audio. Nếu kích thước lẻ, pad tối đa 1 px phải/dưới để encode.
- `before.png`, `after.png`: frame đầu của đoạn chạy; ảnh PNG ngoài ROI giữ nguyên pixel. Video encode lossy có thể thay đổi pixel ngoài ROI.
- `report.json`: toàn bộ thông số/model, thời gian tổng/nạp model/inference/flush encoder, tốc độ, số frame, RAM đỉnh, CPU trung bình và VRAM toàn GPU 0 (lấy mẫu khoảng 1 giây, có thể gồm ứng dụng khác). STTN có số tham chiếu thực tế min/max/trung bình, frame/window tối đa và ví dụ chỉ số frame đã dùng. Số chỉ mục trong ví dụ tính từ đầu nhóm/cảnh, có `batch_start` để quy về đầu đoạn.
- Tốc độ xử lý gồm đọc frame, crop/resize, model và đưa frame vào FFmpeg. Thời gian ONNX chỉ đo `session.run`; thời gian flush không phải tổng thời gian encode vì encoder chạy song song.
- Một worker, một job tại một thời điểm; model được cache khi giữ nguyên model/thiết bị (và các thông số cửa sổ STTN). Đổi số/khoảng cách tham chiếu hoặc kích thước nhóm STTN sẽ nạp lại session để không giữ arena VRAM của cấu hình cũ. Chuyển model giải phóng session model trước. Huỷ có hiệu lực sau lượt inference/frame hiện tại. Không nạp cả video.
- STTN ONNX chạy **float32**, không phải bản STTN_AUTO PyTorch FP16 đã thử trước đây. CUDA đặt vùng làm việc convolution tối đa 32 MiB, arena `kSameAsRequested` để giảm việc giữ VRAM. Tăng frame tham chiếu/lân cận/nhóm có thể vẫn vượt VRAM; app báo lỗi thay vì âm thầm đổi GPU sang CPU.
- Danh sách nguồn và trạng thái job ở RAM, restart phải mở lại video. File kết quả còn trên đĩa. Không tự xoá `data/`; dọn thủ công khi không cần nữa.

Đầu vào phù hợp nhất: **video CFR MP4 H.264**. Đây là app test local, chưa tối ưu VFR/HDR/10-bit, rotation metadata đặc biệt, bảo mật nhiều người dùng hay GPU đa thiết bị. MI-GAN chạy từng ảnh nên có thể nhấp nháy nền; preview một ảnh không chứng minh chất lượng video. STTN có thể biến dạng hoặc còn chữ trên cảnh khó. Chỉ bind `127.0.0.1` vì app cho phép đọc đường dẫn trên máy backend.

## Mã nguồn

API nhận `context_padding: [left, top, right, bottom]` (pixel, mỗi cạnh 0–4096). Nếu bỏ trường này, backend vẫn dùng `context_x/context_y` đối xứng như phiên bản đầu.

- `backend/engine.py`: model session, crop/mask/tiles, ghép ROI.
- `backend/sttn_onnx.py`: ba ONNX session, cửa sổ lân cận/tham chiếu, trung bình và ghép ROI.
- `backend/model_files.py`: tải sáu file STTN ONNX từ release v0.1.0, xác minh SHA-256.
- `backend/app.py`: video I/O, job/cancel, encode/audio và thống kê.
- `frontend/src/App.jsx`: React state, tham số, video, job polling.
- `frontend/src/RoiOverlay.jsx`, `geometry.js`: canvas kéo ROI/context và giới hạn hình học.
- `frontend/src/Results.jsx`: metrics, ảnh so sánh và lịch sử A/B.
- `frontend/src/styles.css`: giao diện; sửa CSS cập nhật ngay qua Vite.
- `frontend/vite.config.js`: React Fast Refresh và API proxy.
- `dev.py`, `run.ps1`: chạy/dừng Uvicorn reload và Vite cùng nhau.
- `tests/test_smoke.py`: chạy model thật, kiểm tra ROI ngoài vùng giữ nguyên, validation API và video đầu ra đúng FPS/số frame.

Chạy kiểm tra sau setup:

```powershell
.\.venv\Scripts\python.exe -m pip install httpx
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Model và giấy phép

Trọng số `migan_pipeline_v2.onnx` (~28.1 MB) từ [andraniksargsyan/migan](https://huggingface.co/andraniksargsyan/migan/tree/main), được liên kết trong [repo MI-GAN chính thức](https://github.com/Picsart-AI-Research/MI-GAN#for-developers). Input: RGB uint8 `[1,3,512,512]` và mask uint8 `[1,1,512,512]`, **0 = xoá, 255 = giữ**. Crop đã được resize về 512 để giới hạn vùng ngữ cảnh bằng tham số của app; phần crop nội bộ tối thiểu 512 của ONNX sẽ dùng toàn ảnh đó.

[LICENSE-WEIGHTS](https://github.com/Picsart-AI-Research/MI-GAN/blob/main/LICENSE-WEIGHTS) là MIT, cho phép dùng thương mại theo điều kiện giữ thông báo bản quyền/giấy phép. Bản sao kèm ở `LICENSE-MIGAN-WEIGHTS.txt`.

STTN ONNX lấy từ release của VideoWipe, có repo license GPL-3.0; xem `THIRD_PARTY.md` và `LICENSE-VIDEOWIPE.txt`. Chưa xác minh độc lập quyền thương mại của trọng số gốc. Giấy phép thư viện phụ thuộc vẫn áp dụng riêng. App này không tích hợp ProPainter.


## STTN_DET theo mã Yao

Chọn **STTN_DET · Yao · mask nét chữ**. Máy hiện tại đã có checkpoint và PyTorch CUDA. Trên máy mới, chạy `setup.cmd` rồi `setup-sttn-det.cmd` (hoặc thêm `-Device CPU`). Script cài PyTorch 2.14.1, RapidOCR 1.4.4 và tải checkpoint STTN gốc nếu thiếu; SHA-256 được kiểm tra trước khi nạp. Có thể chép checkpoint vào `models/sttn-masked/sttn.pth`. Chỉ cần nạp mạng/trọng số một lần cho các job cùng thiết bị; đổi model sẽ giải phóng cache model trước.

Trong môi trường GPU/headless, RapidOCR được cài `--no-deps`: module `onnxruntime` do `onnxruntime-gpu` cung cấp, `cv2` do `opencv-python-headless` cung cấp. Không cài chồng ORT CPU hoặc OpenCV GUI chỉ để xoá cảnh báo metadata của pip.

- Với `source.mp4` 852×480, bấm **Nạp preset source_STTN_15s**: 15 giây đầu, 30 FPS, ROI x0/y375/w852/h70, mask trắng/cyan nở 3px, ngưỡng trắng190, lân cận ±5, tham chiếu cách10, lấy tất cả ứng viên, batch50, CRF17/fast.
- **OCR + lọc màu** nhận diện vùng chữ trong ROI rồi tạo mask nét. **Chỉ lọc màu** bỏ OCR; nên bôi ROI sát chữ để tránh sửa vật thể cùng màu. Mask là phần ngoài mạng STTN, không phải mạng tự tìm chữ.
- **Preview 1 frame** hiển thị kết quả và mask đỏ của frame đầu đoạn chọn; có link tải mask. Preview dùng cùng batch ngữ cảnh đầu như chạy clip. Đổi `Bắt đầu` để kiểm tra câu khác.
- `reference_count=-1` lấy mọi ứng viên tại 0,10,20… trong nhóm, trừ frame lân cận; bỏ checkbox “Lấy tất cả” để đặt giới hạn. Khoảng cách tính theo frame đầu ra, không phải giây. FPS thay đổi số frame đầu ra và lượng công việc.
- DET tự chọn dải full-width từ mask theo helper của Yao, resize432×240. Vì thế kéo ngữ cảnh xanh, tile, feather và ngưỡng tách cảnh không áp dụng/được khoá khi chọn DET. Mỗi batch được xử lý độc lập; DET hiện không tách cảnh bên trong batch.

Lõi thực hiện mask trước encoder, transformer nhận mask, decode các frame lân cận, đổi uint8 rồi trộn chồng lấn50/50 theo [sttn_det_inpaint.py của Yao](https://github.com/YaoFANGUK/video-subtitle-remover/blob/main/backend/inpaint/sttn_det_inpaint.py). App mở rộng bằng mask riêng từng frame và chỉ ghép pixel trong mask ở độ phân giải gốc. Đây không phải bản sao toàn bộ pipeline OCR/CLI của Yao.

Preset giữ các thông số mask/thời gian quan trọng của video cũ, nhưng **không tạo lại chính xác `source_STTN_15s.mp4`**: video cũ dùng3tile432×240, chia theo cảnh và lấy trung bình các lần dự đoán; phiên bản này theo dải ảnh/trộn50/50 của Yao theo yêu cầu mới. So sánh thực tế: [BENCHMARK_STTN_DET.md](BENCHMARK_STTN_DET.md).


## Lịch sử kết quả và tài nguyên (2026-12-16)

Mỗi lượt mới ghi vào `data/MI_GAN_<job-id>/`, `data/STTN_AUTO_ONNX_<job-id>/` hoặc `data/STTN_DET_<job-id>/`. Trong đó có `result.mp4`, `report.json`, ảnh trước/sau và mask nếu dùng DET. Thư mục cũ chỉ có mã job vẫn đọc được; không đổi tên thư mục của video đang chạy.

`GET /api/history` đọc report của các video hoàn tất trên đĩa. Giao diện tự tải lịch sử khi mở, có nút tải lại, xem lại thông số, tải video/report và chọn hai video A/B. API tải artifact khôi phục được job đã lưu sau khi restart. Không tự xoá video cũ hoặc chỉ giữ6lượt. Preview một frame không xuất MP4 nên không đưa vào lịch sử video.

RAM/VRAM cập nhật độc lập với vòng xuất frame, khoảng1–3giây/lần, kể cả lúc model đang xử lý một batch dài. Hiển thị RAM backend hiện tại/đỉnh, RAM tiến trình con gồm FFmpeg, RAM app tổng/đỉnh, RAM hệ thống khả dụng và phần trăm đang dùng; VRAM toàn GPU0 hiện tại/đỉnh/tổng dung lượng và mức sử dụng GPU. Khi dùng PyTorch CUDA, hiển thị thêm bộ nhớ tensor allocated và bộ nhớ allocator reserved (reserved đã gồm allocated, không cộng hai số). Các đỉnh là số lấy mẫu, có thể bỏ lỡ đợt tăng ngắn. VRAM toàn GPU gồm ứng dụng khác, không phải lượng riêng model. Số cuối cùng được giữ trong report của lượt chạy.

Kiểm tra:9unittest qua, có inference MI-GAN thật, khôi phục lịch sử/artifact khi registry rỗng, tương thích thư mục cũ/mới và nguồn video; kiểm tra Playwright qua với lịch sử sau reload, tải video Range, RAM/VRAM hiển thị và mobile390px. Vite build qua. Đợt chạy đang hoạt động được theo dõi bên ngoài trước khi cập nhật backend để tránh reload ngắt job.


## STTN_AUTO Yao · PyTorch FP16

Chọn **STTN_AUTO · Yao · PyTorch FP16** trong Model xử lý. Đây là lựa chọn riêng với AUTO ONNX của VideoWipe và DET. Máy hiện tại đã có PyTorch CUDA và checkpoint; máy mới chạy `setup.cmd` rồi `setup-sttn-yao.cmd` (thêm `-Device CPU` nếu cần). AUTO không cần OCR. Trọng số được xác thực SHA-256 trước khi nạp.

Với video cổ trang1280×720, bấm **Nạp preset cổ trang · source (2)**:15giây đầu,30FPS, ROI X40/Y592/W1200/H62; context trái40/trên112/phải40/dưới66 tạo crop full-width Y480–720; FP16, lân cận±5, mọi tham chiếu cách10, batch50, ngưỡng chuyển cảnh25, feather0, CRF18/fast. Đổi độ dài thành0 để chạy hết. Đây là cấu hình ảnh của lần full cũ, giữ thứ tự normalize FP16 → encode → transformer → decode → uint8 → trộn50/50 → resize. Mã hoá âm thanh vẫn theo app hiện tại (AAC192k), không phải copy bitstream như script full cũ.

Mặc định model chọn **Tự tính dải full-width theo ROI** như helper Yao: chiều cao dải W×3/16, resize640×120. Chuyển sang **Dùng khung ảnh quanh ROI kéo thả** để chỉnh context; preset cũ dùng chế độ này. ROI hình chữ nhật là vùng ghép, không lọc màu chữ. Chế độ tự tính dải không dùng feather; chế độ manual có thể dùng feather của app. Tránh feather lớn vì có thể giữ lại viền chữ.

Chỉnh được FP16/FP32, số tham chiếu (-1 qua checkbox là lấy tất cả), khoảng cách tham chiếu, lân cận, kích thước nhóm và ngưỡng cảnh. CPU dùng FP32 kể cả khi yêu cầu FP16; runtime report ghi lựa chọn thực tế. Nhóm kết thúc khi đầy hoặc ngay trước cảnh mới. Tách cảnh theo chênh lệch ảnh xám160×90 ở phần phía trên ROI12px, ngưỡng25 và khoảng cách tối thiểu5frame giữa các cut, giống script full cũ. Việc tách cảnh này là phần adapter test cũ, không phải tuyên bố file wrapper hiện tại của Yao tự tách cảnh.

Video/report/ảnh và số RAM/VRAM lưu trong `data/STTN_AUTO_YAO_<job-id>/`, xuất hiện trong lịch sử A/B. Cache model được giải phóng khi chuyển model. Preview dùng đúng nhóm đầu của đoạn chọn và cùng cách trộn như chạy clip.

Kiểm tra:4unit test mới về crop và ranh giới cảnh; đối chiếu10frame CUDA FP16 với `work/source2_auto/auto_engine.py` cũ cho sai khác pixel lớn nhất0, preview khớp frame đầu clip, pixel ngoài ROI giữ nguyên trước encode. Các kết quả thử giao diện/video được ghi trong lịch sử local.


## Báo cáo gọn và tên xuất time_model

Kết quả mới dùng tên `YYYY-MM-DD_HH-mm-ss-SSS_MODEL` (giờ local của backend; SSS là mili giây). Ví dụ `2026-12-16_11-30-20-123_STTN_AUTO_YAO/` chứa video `2026-12-16_11-30-20-123_STTN_AUTO_YAO.mp4` và báo cáo dễ đọc cùng tên `.txt`. Mã job vẫn dùng trong API; lịch sử đọc ID từ report nên tương thích cả thư mục UUID cũ, MODEL_UUID và time_MODEL. Trùng timestamp sẽ thêm số thứ tự. Không tự đổi tên các kết quả cũ.

Mặc định giao diện và nút **Tải báo cáo** chỉ trình bày6mục: thời gian tổng(s), frame đã xử lý, FPS xử lý, RAM đỉnh(app+FFmpeg), GPU trung bình/đỉnh(%), VRAM toàn GPU đỉnh(GiB). FPS = số frame đã xử lý / tổng thời gian task, gồm nạp model, giải mã, suy luận và xuất video. Không phải FPS phát video. Lượt đang chạy có số RAM/VRAM/GPU hiện tại dưới ô chính. Chi tiết model, tham chiếu, CPU, GPU allocator và JSON kỹ thuật nằm trong phần thu gọn.

`report.json` tiếp tục giữ toàn bộ metadata/metrics để phục hồi lịch sử; thêm trường `summary`. `GET /api/jobs/<id>/report.txt` trả bản dễ đọc, kể cả với video cũ. Bản cũ không có GPU trung bình/đỉnh sẽ ghi “Chưa ghi nhận”, không dùng số cuối lượt để giả làm trung bình. RAM/VRAM là đỉnh lấy mẫu; GPU/VRAM toàn thiết bị có thể gồm ứng dụng khác. Bộ nhớ PyTorch riêng vẫn có trong chi tiết kỹ thuật.


## VideoWipe ONNX FP16

Chọn **STTN_AUTO ONNX · VideoWipe · FP16** để so với lựa chọn **FP32**. Máy hiện tại đã tạo sẵn3graph FP16 trong `models/sttn-videowipe-fp16/`. Cấu hình ROI/context/FPS/lân cận/tham chiếu/chia nhóm/tách cảnh/ghép ROI giống bản ONNX FP32; đổi qua lại hai lựa chọn giữ các thông số này. Chỉ precision bên trong graph thay đổi; chuẩn hoá ảnh và xử lý pixel đầu ra dùng FP32 cho cả hai. Nhận diện model riêng trong tên file `time_STTN_AUTO_ONNX_FP16` và report precision=fp16. Báo cáo gọn/lịch sử A/B vẫn hoạt động.

Bản FP16 này yêu cầu CUDA; CPU bị vô hiệu trên UI và API sẽ từ chối CPU thay vì lặng lẽ báo FP16 nhưng chạy FP32. Khi chuyển từ thiết bị CPU sang model FP16, UI đặt lại Auto. Graph không hỗ trợ hoàn toàn FP16 sẽ giữ một số operator FP32 theo block list của converter; manifest ghi đầy đủ tham số, phiên bản công cụ và checksum nguồn/đích. Ba graph đều có IO tensor(float16).

Máy mới: chạy `setup.cmd` rồi `setup-sttn-onnx-fp16.cmd` (onnx1.23.2,onnxconverter-common1.16.0). Hoặc chạy `python -m backend.onnx_fp16` trong .venv sau khi có converter. Build kiểm tra checksum tất cả graph FP32 gốc từ VideoWipe v0.1.0, chạy ONNX checker rồi lưu graph mới; inference kiểm tra bundle hash trước khi nạp. Không ghi đè graph FP32 gốc. [So sánh thực tế](BENCHMARK_ONNX_FP16.md).



run
```
cd C:\project\tool-cutclip\tian-context\migan-lab
.\run.cmd
```

stop
```
Get-NetTCPConnection -LocalPort 8080,5173 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { taskkill /PID $_.OwningProcess /T /F }
```