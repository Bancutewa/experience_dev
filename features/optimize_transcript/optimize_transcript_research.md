Luồng automation: có ảnh hưởng, 2 lỗi chắc chắn

1. Bước Dub không bao giờ hoàn tất.
- Dub chỉ hoàn tất khi active_operation_ids.dub ghi đủ cả id tts lẫn id separate, và cả hai đều done (studio_automation.py:302-314).
- Nhưng _start_dub thấy đã có separate done thì bỏ qua (studio_automation_runner.py:402), nên không bao giờ ghi id separate vào đó.
- Kết quả: TTS xong, automation vẫn treo ở running / dub mãi.
- Sửa: trong _start_dub, nếu đã có separate done thì ghi id của nó vào dub_ids.

2. separate chạy trước Whisper làm hỏng state.
- separate được gắn với step dub (studio_operations.py:370).
- Nếu nó chạy dưới quyền automation_plan:
  - Khi tạo, validate_automation_authorization sẽ chặn vì đang ở step transcript, không phải dub.
  - Nếu lọt qua, khi xong record_operation_completed sẽ nhảy state sang current_step=dub trong lúc transcript còn đang chạy. Nếu lỗi thì automation báo lỗi ở bước Dub.
- Sửa: đánh dấu separate chạy trước Whisper (ví dụ input_json.purpose = "transcript") và cho nó bỏ qua toàn bộ việc ghi automation state. Kết quả của nó vẫn được Dub dùng lại bình thường.

3 chỗ phải thêm ngoài "chèn node"
  -
    1. Người dùng bấm tách lời thoại bằng whisper lần đầu tiên -> seperate chạy trước -> có kết quả -> whisper tách transcript bằng file vocal ở bước trước -> nếu bấm lồng tiếng thì không chạy lại seperate
  -
    2. Người dùng bấm tách lời thoại bằng whisper lần thứ 2 -> đã có các file từ lần seperatr trước đó rồi -> đưa vào whisper tách luôn -> luồng như 1
  -
    3. Người dùng bấm tách lời thoại bằng OCR -> seperate không cần chạy -> đến bước lồng tiếng thì không có các file nên nó sẽ chạy node seperate, luồng như codebase hiện tại
       Như vậy thì code sẽ đơn giản, chỉ cần thêm cái node seperate trước w cũ không ảnh hưởng gì. check xem cả luồng auto có ảnh hưởng gì không nếulàm như thế

  Searched for 2 patterns, read 5 files

Đang rà luồng automation và billing của separate. Còn vài chỗ cần kiểm trthị và cách FE chọn separateOperation.

  Searched for 8 patterns, read 3 files

Luồng này làm được, nhưng không chỉ là "thêm một node trước Whisper". Automation sẽ bị kẹt nếu làm thẳng, và có thêm 3 chỗ phải sửa kèm. Tôi chưa sửa code gì.

Luồng automation: có ảnh hưởng, 2 lỗi chắc chắn

1. Bước Dub không bao giờ hoàn tất.
- Dub chỉ hoàn tất khi active_operation_ids.dub ghi đủ cả id tts lẫn id sstudio_automation.py:302-314).
- Nhưng _start_dub thấy đã có separate done thì bỏ qua (studio_automation_runner.py:402), nên không bao giờ ghi id separate vào đó.
- Kết quả: TTS xong, automation vẫn treo ở running / dub mãi.
- Sửa: trong _start_dub, nếu đã có separate done thì ghi id của nó vào du

2. separate chạy trước Whisper làm hỏng state.
- separate được gắn với step dub (studio_operations.py:370).
- Nếu nó chạy dưới quyền automation_plan:
  - Khi tạo, validate_automation_authorization sẽ chặn vì đang ở step tra
  - Nếu lọt qua, khi xong record_operation_completed sẽ nhảy state sang current_step=dub trong lúc transcript còn đang chạy. Nếu lỗi thì automation báo lỗi ở bước Dub.
- Sửa: đánh dấu separate chạy trước Whisper (ví dụ input_json.purpose = "transcript") và cho nó bỏ qua toàn bộ việc ghi automation state. Kết quả của nó vẫn được Dub dùng lại
  bình thường.

3 chỗ phải thêm ngoài "chèn node"

3. Whisper phải chờ separate.
- Hiện mọi node gửi job compute ngay khi tạo, không có cơ chế node này chờ node kia.                                                                                         Cần thêm:
  - Whisper ở trạng thái queued, stage separating (stage này đã có sẵn trong WORKER_PROGRESS_STAGES).
  - Khi separate xong (studio_map._map_separate_completed), tìm Whisper đang chờ và gửi job với asset vocal.                                                                 - Gửi job này trên thread riêng, giống launch_subtitle_region, để khôngit.
                                                                                                                                                                              FE không biết đã có separate, nên sẽ chạy lại.
- separateOperation ở FE chỉ được nạp khi mở trang (refreshOperations) hoặc khi chính FE tạo operation.
- separate do backend tự tạo thì FE không thấy. Bấm lồng tiếng lúc đó, needsSeparate vẫn là true, và startSeparate() sẽ tạo thêm một separate mới. Đây đúng là điều bạn muốn tránh.
- Sửa: khi Whisper chuyển sang done thì FE gọi lại refreshOperations, khoảng một dòng trong applyOperation.

5. Khi separate lỗi.
- Đề xuất: Whisper vẫn chạy trên audio gốc như hiện tại, không làm hỏng t chạy separate lại như luồng cũ.

Đúng như bạn nói

- OCR (luồng 3): không đụng gì. Rẽ nhánh ở studio_operations.py:1416 trướ
- Lần 2 trở đi (luồng 2): lấy separate done mới nhất. Whisper worker không cần đổi, vì job chỉ nhận input_asset_id.
- Render và preview mix vẫn dùng separate_operation_id như cũ.
- transcriber.py:424 là luồng legacy (run_registry), không liên quan Studio.

Cần bạn quyết định

1. Phí của separate chạy trước Whisper. Giá mặc định audio.separate đang là 0 credit/phút (0002_seed_default_usage_pricing.py:60), nên hiện chưa ai mất thêm tiền. Nếu admin đặt giá sau này thì chọn:
   - (a) miễn phí khi chạy cho transcript;
   - (b) thu như bình thường. Khi đó quote Whisper ở FE phải hiển thị thê
2. Thời gian bóc lời sẽ lâu hơn đúng bằng thời gian Demucs chạy, và chỉ ở lần đầu.
3. Restart server khi Whisper đang chờ: Whisper bị đánh failed (server_reác. separate vẫn chạy xong và được dùng lại ở lần bấm sau. Tôi thấy chấpnhận được.

Nếu bạn đồng ý (mặc định chọn 1a và fallback về audio gốc), tôi sẽ làm theo thứ tự: backend (3, 1, 2, 5), rồi FE (4), rồi test.