# CI01: Spike analyzer đủ trường

Đo ngày 2026-10-07. Gemini `gemini-3.5-flash-lite`, `reasoning_effort: low`, `temperature=0`, `json_mode`, `max_tokens=65536`.
Script: `spike_analyzer.py <transcript> <tag> full` (gọi thẳng client để lấy `finish_reason` và `usage` thật). Output: `spike_out/`. Không sửa code repo.
Chi phí: 11 call (1 thử + 5 transcript × 2 lần), mỗi call 3–18 giây. **Không chạy biến thể B.**

## 1. Chạy được không, nặng bao nhiêu

| Transcript | Câu | Lần | Giây | Prompt tok | Output tok | finish | JSON | Nhân vật | Cặp xưng hô | Fixed | Contextual | Entry từng câu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| daitunhanxung | 107 | 1 | 18.4 | 2830 | **7730** | stop | ok | 3 | 3 | 0 | 2 | **101** |
| daitunhanxung | 107 | 2 | 4.7 | 2830 | 1340 | stop | ok | 3 | 3 | 0 | 1 | **10** |
| p44 quán ăn | 105 | 1 | 2.8 | 2742 | 684 | stop | ok | 3 | 2 | 0 | 1 | 0 |
| p44 quán ăn | 105 | 2 | 3.1 | 2742 | 963 | stop | ok | 3 | 3 | 0 | 1 | 3 |
| p48 Shin-chan | 88 | 1 | 2.5 | 2580 | 605 | stop | ok | 3 | 0 | 1 | 0 | 1 |
| p48 Shin-chan | 88 | 2 | 3.7 | 2580 | 834 | stop | ok | 4 | 1 | 3 | 0 | 0 |
| p46 tu tiên | 512 | 1 | 4.8 | 9348 | 1480 | stop | ok | 4 | 2 | 4 | 2 | 3 |
| p46 tu tiên | 512 | 2 | 4.3 | 9348 | 1138 | stop | ok | 3 | 2 | 5 | 3 | 1 |
| p52 Hell key | 1014 | 1 | 3.9 | 22176 | 914 | stop | ok | 7 | **0** | 2 | 1 | 0 |
| p52 Hell key | 1014 | 2 | 5.6 | 22176 | 1695 | stop | **hỏng** | – | – | – | – | – |

- Transcript 1014 câu: **không bị cắt** (cả 2 lần `finish_reason: stop`, input 22k token). Lần 2 JSON hỏng: thiếu dấu `"` ở `meaning` (dòng 149), đúng ở cuối `contextual_terms`.
- Phần nặng là `segment_semantics`: khi model chịu viết từng câu (daitunhanxung lần 1) thì 107 câu ra 7730 token, khoảng 72 token/câu → 1014 câu ước 70k token, **vượt `max_tokens` 65536**. Nhưng model hầu như không viết (xem mục 2).

## 2. Ổn định giữa 2 lần

- **`segment_semantics` không ổn định**: cùng `daitunhanxung` lần 1 ra 101 entry, lần 2 ra 10. Các transcript còn lại 0–3 entry. Prompt đã nói "bỏ qua câu không rõ", model bỏ qua gần hết. Một call duy nhất **không** cho được dữ liệu từng câu đáng tin.
- Nhân vật và gộp biến thể ASR tốt hơn dự đoán: p46 gộp được 5–6 cách viết của "Vân Huyền Thần", p52 gộp 5–6 cách viết mỗi tên, p48 gộp cả tên Misae bị ASR sai ở 4–5 dạng. Số nhân vật dao động ±1 giữa 2 lần (p48: 3 → 4; p46: 4 → 3).
- Cặp xưng hô: p52 không có cặp nào; p48 lần 1 không có cặp, lần 2 có 1; p46 giữ cặp "con → sư phụ" cả 2 lần nhưng cặp thứ hai đổi người (chú ↔ đại sư huynh).
- `fixed_terms`: p48 lần 1 chỉ 1 mục, lần 2 thêm tên người (Hiroshi, Misae, Shinnosuke); p46 4 → 5 mục, ổn định hơn.

## 3. Đúng tới đâu: `daitunhanxung`

Đáp án (bài nghiên cứu, đã xem video): chủ quán là **nữ**, chồng nam, shipper nam trẻ.

- **Sai gốc**: cả 2 lần, model cho **`char_boss` (老板) là nam** (`male`, confidence 0.9) và coi vợ (媳妇/老板娘) là một người khác. Hai lần dịch p44 (cùng video) còn tách thành "Nam chủ quán" / "Nữ chủ quán". Không có chữ nào trong transcript nói 老板 là nữ; model đọc chữ nên đoán nam.
- Lỗi gốc đó lan ra mọi câu: trên 11 câu có đáp án, lần 1 (có đủ entry) **speaker đúng 6/11, addressee đúng 4/11**; lần 2 chỉ có 5/11 câu có entry (speaker 3/5, addressee 2/5). Ví dụ #9 (chủ quán nói với shipper) bị gán cho "ông chủ"; #16, #49 (vợ nói với chồng) bị đảo thành chồng nói với vợ; #89, #97 (shipper nói với cả hai) chỉ gán cho một người.
- Cặp xưng hô: model đoán `ông chủ ↔ vợ` là `anh ↔ em` và `shipper → ông chủ` là `em → chủ quán` (nhất quán với cast sai đó). Cặp đúng phải là chủ quán nữ ↔ shipper (chị ↔ em), model **không có cặp này**.
- `fixed_terms` không có 老板/老师 (đúng); `contextual_terms` có 老板 (đúng).
- 她 trong #49–54: transcript này không còn chữ 她 (đã là 他), không đo được ý này.

## 4. Confidence có dùng làm ngưỡng được không: **không**

- Trên 101 entry (daitunhanxung lần 1): **101/101 đều `speaker_confidence = 0.9`**. Lần 2: 9 entry 0.9, 1 entry 0.8. Giới tính: luôn 0.8–0.9, kể cả khi sai (chủ quán "male 0.9").
- Nhóm 0.9 sai khoảng 45% speaker và 64% addressee; không có nhóm 0.60–0.84 hay dưới 0.60 để so (không entry nào dưới 0.7 trừ 1 cặp xưng hô 0.7). Ngưỡng 0.85 / 0.60 của spec §6.4 **không tách được đúng với sai**.

## 5. Kết luận cho D4 (user chốt)

| Phương án | Bằng chứng từ spike |
|---|---|
| (a) 1 call đủ trường | Không đạt: `segment_semantics` 101 vs 10 entry giữa 2 lần, transcript dài hầu như trống, 1/2 lần JSON hỏng ở 1014 câu |
| (b) 2 bước: KB toàn cục + `segment_semantics` theo đoạn | Sẽ tăng số entry (mỗi call chỉ lo ~200 câu). Chưa đo. Nhưng **độ đúng bị chặn bởi nhân vật sai**: cast sai (chủ quán nam) thì mọi entry đúng cú pháp vẫn sai người, confidence không báo trước |
| (c) bỏ `segment_semantics` | CI10, CI11 ⏭. Giữ `characters`, `address_rules`, `fixed_terms`, `contextual_terms` (CI02–CI09). CI12 chỉ còn `FIXED_TERM_VIOLATION` |

Nhận xét: phần có giá trị chắc chắn là nhân vật + gộp biến thể ASR + thuật ngữ cố định (p46/p48/p52). Phần "ai nói với ai" cần **bằng chứng ngoài chữ** (video, xem bài nghiên cứu Hướng 1) hoặc người dùng sửa nhân vật; chỉ nhìn chữ thì model không biết chủ quán là nữ, và không tự biết là mình không biết.
