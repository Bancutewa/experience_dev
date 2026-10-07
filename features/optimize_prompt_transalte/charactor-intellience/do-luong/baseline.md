# Baseline (trước khi làm Character Intelligence)

Đo ngày 2026-10-07. Repo `tool-reup-video`, nhánh `optimize-prompt-translate`, HEAD `465885a2`, working tree sạch.
Provider: Gemini `gemini-3.5-flash-lite`, `reasoning_effort: low`. Style mặc định (`concise`). Ngôn ngữ đích `vi`.
Cách đo: `bash run_baseline.sh base` (gọi `translate_segments` thật, không qua Studio/DB). Token là **ước lượng** của `_estimate_tokens`, không phải số provider trả.

## 1. Test

| Bộ | Kết quả |
|---|---|
| Nhóm translate (15 file, xem README) | **251 passed**. Lần đầu 3 failed trong `test_studio_operations.py` (whisper / tts manifest / rate zero), chạy riêng từng test thì pass, không nằm trong lần full suite → flaky khi chạy chung |
| Full suite `-n auto` | **62 failed + 96 errors**, 5201 passed, 49 skipped (4m37s). Danh sách 158 dòng: `be-baseline-failed.txt`. Nhiều nhất: `test_projects_api` 27, `test_s3_durable_artifacts` 23, `test_project_delete_storage` 13, `test_s3_worker_workspace` 12, `test_project_review` 10 |

Cao hơn ghi chú cũ (~50F + 68E). Lần chạy này song song với các lần đo dịch nên có thể thêm nhiễu; không file nào thuộc luồng dịch Studio (trừ 3 error `test_projects_api::test_retranslate_segment_*` của luồng retranslate cũ). Sau mỗi task so bằng `comm` với file này; fail nghi là mới thì chạy lại riêng nó.

## 2. Số đo dịch (5 transcript × 2 lần)

| Transcript | Câu | Lần | Tổng (s) | Call LLM | Có global context | Glossary | Extract (s) | Extract token ước | Prompt token TB/batch | Failed |
|---|---|---|---|---|---|---|---|---|---|---|
| daitunhanxung | 107 | 1 | 8.4 | 1 | **không** | – | – | – | 2952 | 0 |
| daitunhanxung | 107 | 2 | 8.9 | 1 | **không** | – | – | – | 2952 | 0 |
| p44 quán ăn | 105 | 1 | 7.6 | 1 | **không** | – | – | – | 2867 | 0 |
| p44 quán ăn | 105 | 2 | 7.9 | 1 | **không** | – | – | – | 2867 | 0 |
| p48 Shin-chan | 88 | 1 | 9.3 | 1 | **không** | – | – | – | 2830 | 0 |
| p48 Shin-chan | 88 | 2 | 7.1 | 1 | **không** | – | – | – | 2830 | 0 |
| p46 tu tiên | 512 | 1 | 33.7 | 3 | có | 10 | 5.2 | 4217 | 5248 | 0 |
| p46 tu tiên | 512 | 2 | 30.6 | 4 | có | 5 | 2.9 | 3998 | 4032 | 0 |
| p52 Hell key | 1014 | 1 | 96.4 | 7 | có | 8 | 6.3 | 13068 | 6096 | 0 |
| p52 Hell key | 1014 | 2 | 80.4 | 6 | có | 6 | 5.1 | 13010 | 5885 | 0 |

Nhận xét:
- **3/5 transcript (107, 105, 88 câu) chỉ 1 batch → không có global context**, tức không có `Characters:` / `Address:`. Đây chính là chỗ spec §16 muốn sửa.
- Glossary và số call khác nhau giữa 2 lần (p46: 10 → 5 mục, 3 → 4 call): bước extract không ổn định dù `temperature=0`.
- Bước extract ngắn (3–6 s); transcript 1014 câu tốn khoảng 13 nghìn token ước lượng (input ≈ toàn transcript). Một call phân tích đủ trường như spec sẽ lớn hơn nhiều, CI01 đo.

## 3. Xưng hô: `daitunhanxung` (14 ca, `xung_ho_cases.json`)

Chấm theo mẫu chữ, `*` = ca mình suy luận từ ngữ cảnh, chưa xem video (user nên đọc lại).

| Lần | DÚNG | SAI | ĐỌC TAY |
|---|---|---|---|
| 1 | 8 | 4 | 2 |
| 2 | 8 | 3 | 3 |

Ca sai ở cả 2 lần:
- **#9** 我这有份菜你拿去吃吧 → "**Tôi** có phần thức ăn thừa này **anh** cầm lấy": chủ quán nữ xưng "tôi", gọi shipper "anh" (đúng ra: chị – em).
- **#43** 我给你做一份 → "**tôi** làm cho…" (đúng ra: chị).
- **#89*** 你们关了门我们吃啥呀 → "chúng tôi / tụi tôi", gọi vợ chồng "các anh".

Ca đúng ở cả 2 lần: #1, #28 (老板 → "Chủ quán ơi", không còn "ông chủ"), #16 (cậu ấy), #45*, #51, #52, #70.

Lưu ý: lỗi **老板 → "ông chủ" trong bài nghiên cứu không còn ở bản này** (prompt hiện đã bỏ ép "ông chủ"); lỗi còn lại là **tự xưng / gọi người nghe theo cặp người nói**, đúng thứ KB cần cải thiện. Câu #97, #106 hai lần ra hai cách xưng khác nhau ("tụi tôi" / "tụi cháu", "anh" / "bác"): không nhất quán.

## 4. Lệch id: p52 (chuẩn `chuan/52_prompt_vi.json`)

| Lần | Kết quả | Câu lệch |
|---|---|---|
| 1 | **LOCAL** | 1 |
| 2 | **LOCAL** | 1 |

Cả 2 lần LOCAL (không CHAIN): động từ "thí nghiệm" ở câu [368] bị kéo lên [366] (`Cho nên cậu ta đối với … / … / Đã tiến hành thí nghiệm` ở lần 1; lần 2 "tiến hành thí nghiệm" xuất hiện ở [366]). Handoff ghi bản hiện tại "CHAIN khoảng 1" trên 3 lần; lần này 0/2 CHAIN.

## 5. Mốc để so ở CI08 / CI11 / CI14

| Chỉ số | Baseline |
|---|---|
| Xưng hô `daitunhanxung` (DÚNG/SAI/ĐỌC TAY, 14 ca) | 8/4/2 và 8/3/3 |
| Lệch id p52 | LOCAL, LOCAL (0 CHAIN / 2) |
| Thời gian dịch p52 | 96.4 s, 80.4 s |
| Call LLM / lần dịch p52 | 7, 6 |
| Prompt token TB / batch (p52) | 6096, 5885 |
| Video 1 batch có nhân vật trong prompt | không (3/3) |
| Extract p52 | 5–6 s, ~13k token ước |
