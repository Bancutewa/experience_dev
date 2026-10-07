# CI11: Backend: người nói của từng câu, lấy ngay trong bước dịch (gộp CI10)

> ✅ Xong 2026-10-08, user đã thấy `speaker` trong `translate.json` của project 55 (186/233 câu). Thay CI10 + CI11 cũ. User chốt cuối: dùng trường `speaker` có sẵn (không thêm trường mới), bỏ call phân tích riêng.
> Spec: §11.2, §24 (TTS về sau). Phụ thuộc: CI05, CI06. Mục đích: lồng tiếng nhiều giọng sau này (mỗi nhân vật một giọng).

**Làm gì:** mỗi batch dịch trả thêm `speaker` cho từng câu (id nhân vật trong hồ sơ), translator ghi vào trường `speaker` có sẵn của câu dịch.

**Đạt được gì:** mỗi câu của bản dịch biết nó thuộc nhân vật nào trong hồ sơ, không tốn thêm call phân tích, và AI thấy câu trước/sau cùng người nói trước đó khi đoán.

## Đã làm

- **Prompt dịch** (chỉ khi hồ sơ có nhân vật): danh sách nhân vật in kèm id (`char_1: Lâm (female, ...)`), luật 8 "speaker là id nhân vật, hoặc null khi không chắc, không đoán, không đổi cách dịch", mẫu trả về thêm `"speaker"`. Không có hồ sơ thì prompt giữ nguyên.
- **Câu trước** (previous context) mang theo `speaker` của các câu đã dịch, để AI thấy lượt nói qua lại.
- **Kiểm tra:** id không thuộc hồ sơ, null, hay sai kiểu chỉ là không ghi, **không bao giờ làm câu bị tính lỗi dịch hay gây vòng thử lại**. Không có hồ sơ thì bỏ qua `speaker` của model.
- **Bản dịch:** ghi id nhân vật vào trường `speaker` có sẵn của câu dịch (ví dụ `"speaker": "char_wife"`). Không thêm trường mới, không sửa schema, **không sửa giao diện**. Chỉ ghi khi AI trả id có trong hồ sơ; nhãn cũ (vd `SPEAKER_00` từ transcript) không bị đè nếu AI không xác định được người nói.
- **Dịch lại riêng một số câu (P08):** `_translate_retry_seed` lấy `speaker` của các câu **không** dịch lại từ bản nháp, đưa vào translator (chỉ ở bộ nhớ), để câu trước của câu dịch lại vẫn có người nói.
- **Không lưu người nói trong checkpoint** (user chốt đơn giản, bỏ cột `speakers` và migration 0007). Hậu quả: dịch bị đứt giữa chừng rồi chạy tiếp thì các câu đã dịch trước chỗ đứt có `speaker` trống; muốn đủ người nói thì dịch lại cả video.

## Không làm

- Không có call phân tích riêng theo đoạn (CI10 bỏ).
- Chưa tạo giọng cho từng nhân vật, chưa chọn giọng theo nhân vật: việc của tính năng lồng tiếng nhiều giọng (Phase 5 của spec).
- Chưa cho người dùng sửa nhân vật của từng câu trên giao diện.
- Giao diện chưa hiển thị mã nhân vật trong `speaker` (nó là chuỗi như `char_wife`, có thể hiện lạ ở nơi đang hiện `speaker`; chưa thấy chỗ nào của Studio dịch hiển thị nó).

## Test

- Backend: 10 test mới `tests/test_translation_speaker.py` (prompt chỉ có `speaker` khi hồ sơ có nhân vật; câu có `speaker`; id lạ/null/sai kiểu không ghi và không gây thử lại; lượt trước mang người nói; người nói của câu không dịch lại), 1 test mới trong `test_studio_operations.py` (seed dịch lại). Test nhóm nhóm translate/studio/shorten/migration pass.
- Giao diện không đổi nên không có test mới.

## Rủi ro cần xem khi bạn test trên web

- **Lệch id:** mỗi câu trả về dài hơn, mà lệch id là lỗi đã biết. Chưa đo lại trên project 52.
- **Người nói sai nếu hồ sơ sai:** ví dụ hồ sơ ghi 老板 là người chồng (nam) thì các câu 老板 vẫn gán cho người chồng.
- **Mỗi batch tự đoán:** cùng một nhân vật có thể bị gán khác nhau giữa các batch; đã giảm bằng cách đưa người nói của câu trước vào context.
- Hồ sơ cũ trong DB (trước khi sửa prompt) vẫn dùng được, chỉ không có thay đổi gì ở nhân vật.

## Việc cho user thử trên web

1. Dịch một project có hồ sơ, xem output dịch: mỗi câu có `speaker` là id nhân vật (vd `char_wife`) hay trống.
2. Dịch lại riêng câu lỗi: câu giữ nguyên người nói.
