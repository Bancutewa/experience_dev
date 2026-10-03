# P05b: Backend: automation dừng lồng tiếng khi còn câu chưa dịch

> Spec: §12.2. Phụ thuộc: P05.

**Mục tiêu:** luồng tự chạy dịch → lồng tiếng cư xử giống nút ở Studio. Còn câu chưa dịch thì dừng, có báo. Không bỏ qua im rồi vẫn tạo giọng.

## Hiện trạng

`studio_automation_runner._build_dub_segments` đọc `studio/translate.json`. Dòng `text` rỗng bị `continue`, các dòng còn lại vẫn đi vào TTS. Không ai bị báo.

`translate.json` là nguồn thật của bước này (output operation dịch không được lưu riêng vào DB). Dòng failed của P04 là dòng có câu nguồn mà `text` rỗng. Dòng user tự xoá trắng cũng vậy. Cả hai đều không tạo giọng được.

Draft có hai tên field câu nguồn: `original_text` (node dịch ghi) và `originalText` (autosave của Studio).

## Chốt (2026-10-02)

Còn ít nhất một dòng có câu nguồn không rỗng mà bản dịch rỗng:

- dừng ở bước `dub`;
- không dispatch TTS, không dispatch Separate;
- ghi lỗi automation, câu báo trùng Studio: `Còn N câu chưa có bản dịch. Điền bản dịch cho các câu này trước khi tạo lồng tiếng.`
- dòng nguồn cũng rỗng thì không tính;
- user điền xong rồi Resume thì bước dub chạy lại.

Không còn dòng trống thì luồng y như hiện tại.

## Checklist

- [x] Đếm dòng chưa dịch trước khi tạo segment lồng tiếng: `_untranslated_count` (nguồn `original_text` hoặc `originalText` không rỗng, `text` rỗng). Đọc cùng nguồn với `_build_dub_segments` qua hàm tách ra `_translate_rows`
- [x] Có dòng chưa dịch (và TTS chưa chạy) thì `record_pricing_failure(step="dub", code="automation_input_missing", message=...)`, không tạo operation TTS/Separate. Dùng lại mã lỗi có sẵn; FE hiện thẳng `last_error_message`
- [x] pytest: 1/3 câu dịch rỗng → automation `failed` ở `dub`, đúng câu báo, không có operation tts/separate
- [x] pytest: câu nguồn cũng rỗng → không tính, vẫn dispatch tts + separate như cũ
- [x] Test cũ `test_translate_success_advances_to_dub_when_enabled` vẫn pass (dịch đủ → dispatch như cũ)

## Kết quả (2026-10-02) ✅
- File đổi: `backend/app/application/studio_automation_runner.py` (+44/−8), `backend/tests/test_studio_automation.py` (2 test + helper).
- Nhóm automation + studio + translate (5 file): **211 passed**.
- Không thử qua UI: không project local nào bật automation, và câu "chưa dịch" thật trong automation khó tạo (automation dispatch lồng tiếng ngay sau khi dịch xong, câu lỗi thật hiếm). Runner đã được test với DB thật qua pytest.
