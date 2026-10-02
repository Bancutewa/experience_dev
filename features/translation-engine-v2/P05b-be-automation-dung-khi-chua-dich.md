# P05b: Backend: automation dừng lồng tiếng khi còn câu chưa dịch

> Spec: §12.2. Phụ thuộc: P05. Chưa code.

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

- [ ] Đếm dòng chưa dịch trước khi tạo segment lồng tiếng
- [ ] Có dòng chưa dịch thì `record_pricing_failure` ở step `dub`, không tạo operation TTS/Separate
- [ ] pytest: draft còn 1 câu trống → status failed, message đúng, không có operation tts/separate
- [ ] pytest: draft dịch đủ → vẫn dispatch dub như cũ
