# Kế hoạch triển khai: Cơ chế chống cheat tài khoản miễn phí (Free Users)

## 1. Mục tiêu & Nguyên tắc (Ponytail & Karpathy)
- **Mục tiêu**: Ngăn chặn người dùng tạo nhiều tài khoản clone để lạm dụng 20k credits miễn phí tạo ra video thương phẩm sạch.
- **Nguyên tắc Ponytail (Lazy & Simple)**:
  - Tận dụng tối đa code, bảng DB và thư viện đã có (`PaymentOrder`, `pydub`, `ffmpeg overlay`).
  - Không thêm bảng mới, không tạo service phức tạp, không thêm dependency bên ngoài.
  - Đúng 2 hàm đơn giản cho phần âm thanh như yêu cầu: 1 hàm tính vị trí (`pick_watermark_positions`), 1 hàm chèn giọng (`overlay_brand_watermarks`).
- **Nguyên tắc Karpathy**:
  - Tác động chính xác (surgical edits) vào các điểm kiểm tra và render pipeline.
  - Rõ ràng điều kiện thành công (Verifiable Success Criteria).

---

## 2. Thiết kế chi tiết từng phần

### A. Nhận diện người dùng miễn phí (`is_free_user`)
- **Logic**: Kiểm tra trong database bảng `PaymentOrder`. Nếu user chưa từng có đơn thanh toán nào ở trạng thái `completed` (thành công) thì coi là **Free User**.
- **Vị trí**: Tạo helper ngắn gọn trong `backend/app/services/wallet_service.py` (hoặc `app/application/wallet_ops.py`):
  ```python
  def is_free_user(db: Session, user_id: int) -> bool:
      """Trả về True nếu user chưa từng có giao dịch nạp tiền thành công."""
      return not db.query(PaymentOrder.id).filter(
          PaymentOrder.user_id == user_id,
          PaymentOrder.status == ORDER_STATUS_COMPLETED,
      ).first()
  ```

---

### B. Giới hạn TTS: Chỉ cho phép dùng giọng Edge
- **Backend Enforcement** (Chống bypass qua API / Postman):
  - Trong `backend/app/application/studio_operations.py`:
    - Tại `_validate_create`: Khi `payload.node == "tts"`, nếu `is_free_user(db, project.user_id)` và `provider != "edge"`:
      ➔ Chặn ngay lập tức: Bắn lỗi `AppError("free_user_edge_only", "Tài khoản dùng thử chỉ được sử dụng giọng Cơ bản (Edge TTS). Vui lòng nạp tiền để mở khóa các giọng VIP.")`
- **Frontend UI**:
  - Hiển thị badge khóa hoặc disable các provider khác `edge` khi tài khoản chưa từng nạp tiền (kèm tooltip kêu gọi nạp tiền).

---

### C. Bắt buộc có logo 4kstudio ở giữa màn hình
- **File Asset**: Đặt file `assets/brand/logo_4kstudio.png` (ảnh PNG trong suốt).
- **Cơ chế đóng dấu**:
  - Tại bước render (`backend/app/pipeline/editor.py` trong hàm `transform`):
  - Nếu là tài khoản Free: FFmpeg tự động chèn filter overlay đặt logo ngay tại **chính giữa màn hình**:
    ```text
    overlay=(W-w)/2:(H-h)/2
    ```
  - Cấu hình độ mờ (`opacity` ~ 50-60%) và kích thước (`scale` ~ 25-30% độ rộng video).
  - Logo này được server tự động ép vào filter graph, client không thể can thiệp hay xóa bỏ trong `logo_regions`.

---

### D. Chèn Voice Background bản quyền của 4kstudio
- **File Asset**: Đặt file giọng lồng tiếng thu sẵn `assets/brand/voice_4kstudio.wav` (nội dung: *"Bạn đang sử dụng dịch và lồng tiếng bởi 4kstudio"*, dài khoảng 3 giây).
- **2 Hàm xử lý cốt lõi**:
  1. **Hàm tính vị trí chèn (`pick_watermark_positions`)**:
     - Vị trí cuối: `video_duration - watermark_duration - 0.5s` (ngay trước khi kết thúc video).
     - Vị trí giữa: Lấy ngẫu nhiên 1 segment ở giữa danh sách (trong khoảng từ 25% đến 75% video).
     - Thời điểm chèn giữa: Bắt đầu từ gần cuối segment đó (ví dụ: `segment.end - 1.0s`) như mô tả của user (đè một phần cuối segment và lan sang 2-3s tiếp theo).
     ```python
     def pick_watermark_positions(
         segments: list[dict],
         video_duration: float,
         watermark_dur: float = 3.0
     ) -> list[float]:
         positions = []
         # 1. Vị trí ở giữa (chọn random 1 segment ở khoảng 25% - 75%)
         if segments:
             mid_segments = segments[len(segments)//4 : max(len(segments)*3//4, len(segments)//4 + 1)]
             chosen = random.choice(mid_segments)
             # Chèn ở gần cuối segment (chèn trước khi segment kết thúc 1s)
             mid_pos = max(float(chosen.get("start", 0.0)), float(chosen.get("end", 0.0)) - 1.0)
             positions.append(round(mid_pos, 3))
         elif video_duration > 10.0:
             positions.append(round(video_duration / 2.0, 3))

         # 2. Vị trí ở cuối video
         end_pos = max(0.0, video_duration - watermark_dur - 0.5)
         if not positions or end_pos > positions[0] + watermark_dur + 1.0:
             positions.append(round(end_pos, 3))
         return positions
     ```
  2. **Hàm chèn giọng thương hiệu (`overlay_brand_watermarks`)**:
     - Dùng thư viện `pydub.AudioSegment` (đã có sẵn trong project):
     ```python
     def overlay_brand_watermarks(
         audio_path: str | Path,
         watermark_path: str | Path,
         positions: list[float],
         output_path: str | Path,
     ) -> str:
         base = AudioSegment.from_file(str(audio_path))
         wm = AudioSegment.from_file(str(watermark_path))
         for pos in positions:
             base = base.overlay(wm, position=int(pos * 1000))
         base.export(str(output_path), format="wav")
         return str(output_path)
     ```
- **Tích hợp vào Render Pipeline**:
  - Được gọi trong `build_custom_voiceover` (nếu có lồng tiếng) hoặc trong `run_render` (nếu chỉ dùng âm thanh gốc) trước khi mux vào video cuối cùng.

---

## 3. Các bước triển khai (Implementation Steps)

1. **Bước 1: Assets**:
   - Thêm `logo_4kstudio.png` và `voice_4kstudio.wav` vào `assets/brand/`.
2. **Bước 2: Backend Check Free User & Guard TTS**:
   - Thêm helper `is_free_user(db, user_id)` trong `app/services/wallet_service.py`.
   - Chặn provider != `edge` trong `_validate_create` của `studio_operations.py`.
3. **Bước 3: Watermark Audio & Video**:
   - Thêm `pick_watermark_positions` & `overlay_brand_watermarks` trong module render audio.
   - Ép logo giữa màn hình trong `editor.py` / render worker khi `is_free_user == True`.
4. **Bước 4: Frontend UI (Trải nghiệm người dùng)**:
   - Thêm trạng thái `is_free_user` vào context/user API để FE hiển thị:
     - Gợi ý người dùng nạp tiền để xóa logo và dùng giọng VIP.
     - Khóa các lựa chọn giọng không phải Edge trên picker giọng Studio.
5. **Bước 5: Unit Tests**:
   - Test chặn TTS nếu user chưa nạp tiền.
   - Test tính toán đúng 2 vị trí watermark âm thanh (đoạn giữa + đoạn cuối).
   - Test video render chứa watermark cho free user và sạch cho paid user.
