# P04c: Backend: tối ưu prompt dịch + glossary theo lỗi đo thật

> Phụ thuộc: P04b. Thêm ngày 2026-10-02/03, sau khi user so bản dịch V2 với bản cũ trên 5 video thật và thấy: thêm ý, chữ chạy sang câu bên, lẫn chữ Hán, glossary sai/ép nghĩa, số sai.

**Mục tiêu (user chốt):** giữ xưng hô (lệch chút không sao), không ép danh từ thường theo glossary, **giữ đúng nghĩa cả đoạn**.

**File:** `backend/app/pipeline/translator.py` (`validate_translation_response`, `extract_global_context`, `_one_pronoun_form`, `_glossary_pairs`, `build_translation_messages`), `backend/tests/test_translation_validator.py`, `test_translation_address_terms.py`, `test_translation_recovery.py`, `test_llm_2pass_translate.py`

## Bộ đo

5 project thật, dịch lại bằng `translate_segments` thật (Gemini `gemini-3.5-flash-lite`), so từng câu đã biết lỗi (`scratchpad/retranslate_vN.py`, `scratchpad/eval.py`; kết quả `v3_*` … `v12_*.json`). Không ghi vào project.

| Project | Nội dung | Style |
|---|---|---|
| 34 | lương khô quân dụng vs mì tôm | mặc định |
| 36 | bún ốc Liễu Châu (nhiều số liệu) | mặc định |
| 38 | review mì gói | review ẩm thực |
| 39 | tu tiên | kiếm hiệp / cổ trang |
| 41 | nấu gà sốt tỏi | vlog nhẹ nhàng |

## Checklist

### Validator
- [x] Dịch sang vi/en mà câu còn lẫn chữ Hán/kana/hangul/Thái/Cyrillic → `UNSPEAKABLE_OUTPUT` (trước chỉ bắt câu không có chữ Latin nào; "cảm察", "đủ sức拍死" lọt qua)

### Prompt dịch (`build_translation_messages`) — 7 luật ngắn, ví dụ không lấy từ 5 video đo
- [x] 1. Mỗi id chỉ dịch nội dung của chính câu đó; thứ tự từ khác thì đổi cách nói cho ý theo thứ tự gốc (`妈妈做的 | 红烧肉 | 最好吃`)
- [x] 2. Không thêm/bớt ý, không thêm từ đệm (nhé, chứ, nào, luôn, đấy, nữa…)
- [x] 3. Dịch theo ý; thành ngữ/tiếng lóng dùng cách nói tương đương
- [x] 4. Câu gốc là chữ ASR, có thể sai chữ đồng âm: cụm vô nghĩa thì đoán theo âm + ngữ cảnh, không phiên âm cụm vô nghĩa
- [x] 5. Số viết chữ số, giữ đúng giá trị (2025年 → năm 2025; 万 = 10 000, 亿 = 100 000 000). Được dùng dấu phẩy thập phân
- [x] 6. Glossary chỉ dùng khi câu gốc nhắc đúng cả mục; nhắc một phần thì dịch nghĩa thường (香酥鸡腿 / 鸡腿)
- [x] 7. Giữ xưng hô theo Tone & Pronouns

### Prompt glossary (`extract_global_context`)
- [x] Bỏ các bước `loai`/`nghia`/target-theo-loại (user: quá cụ thể). Thay bằng 1 câu: target viết bằng ngôn ngữ đích, cách người bản ngữ quen gọi, chưa có thì dịch theo nghĩa
- [x] Ví dụ định dạng `{"src": "老大", "am": "lão đại", "target": "đại ca"}`
- [x] Trường `am` = âm đọc từng chữ (Hán-Việt); phần phiên âm trong target phải trùng `am` (ví dụ 北京烤鸭)
- [x] Chỉ nhận từ mà không chốt trước thì mỗi câu dịch một kiểu (tên, địa danh, thương hiệu, thuật ngữ chính lặp lại, danh xưng); không nhận danh từ thường
- [x] Ví dụ đúng/sai cho cấm "hoặc"/"/" trong tone

### Code (prompt không đủ)
- [x] `_glossary_pairs(glossary, target_lang)`: bỏ mục thiếu src/target hoặc target còn chữ hệ khác (v5: model để target y nguyên chữ Hán → **30 câu** project 36 bị fail)
- [x] `build_translation_messages`: chỉ gửi mục glossary có `src` nằm trong request + previous + future (v6: thấy cả bảng thì model gọi mọi 鸡排 là "gà sốt tỏi")
- [x] `_one_pronoun_form`: tone "X/Y", "X hoặc Y" → giữ X, bỏ tới dấu `, ; .` kế tiếp (prompt cấm "hoặc" từ P04b nhưng model vẫn viết ở 3/5 video)
- [x] Bước trích context gọi `temperature=0` (bước dịch giữ 0.3)

### Không làm
- Không bảng tra Hán-Việt bằng code, không đổi model.
- Không gọi lại LLM khi tone sai (vẫn như P04b), chỉ làm sạch chuỗi.

## Test
- [x] Validator: 2 test câu lẫn hệ chữ khác
- [x] Glossary: chỉ gửi src/target; lọc theo batch; bỏ mục hỏng
- [x] Tone: `_one_pronoun_form` + `extract_global_context` làm sạch tone
- [x] Prompt: luật từ đệm / chuyển ý, luật 万/亿
- [x] Sửa test cũ: `temperature=0`, nhãn glossary/tone mới, glossary fixture phải có src trong batch

```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q -n auto tests/test_llm_2pass_translate.py tests/test_translate_progress.py tests/test_translation_address_terms.py tests/test_translation_validator.py tests/test_translation_recovery.py tests/test_studio_operations.py tests/test_studio_automation.py
```
→ **178 passed** (2026-10-03).

## Kết quả (2026-10-03) ✅

Cả 10 vòng: 0 câu failed (trừ v5 trước khi có `_glossary_pairs` lọc), 0 câu lẫn chữ Hán.

| Mục tiêu | Trước (V2 trước P04c) | Sau (v11, v12) |
|---|---|---|
| Xưng hô | "tôi/mình", "các bạn hoặc các bác" | 1 cách cho mỗi cặp, mọi video |
| Ép danh từ thường | 41: mọi 鸡排 → "gà áp chảo"/"gà chiên sốt tỏi" | "miếng gà" (v12 chốt "đùi gà phi lê" — cố định nhưng không ép tên món) |
| Số | 2025 → "hai không hai lăm"; 813.1亿 → "813 phẩy 1 tỷ" (sai ×10); "vạn" | "năm 2025", "81,31 tỷ", "55 tỷ", "100 nghìn" |
| Tên riêng | 柳清丽 → "Thanh Vân"; 沙县 → "Sa Thôn" | "Liễu Thanh Lệ", "Sa Huyện" cả 2 lần |
| Thêm ý / từ đệm | 38: "chảo" thay "bát", "ngay lập tức ngay lập tức"; từ đệm 23/22/39 (38/39/41) | hết các lỗi đó; từ đệm 13–20 |
| Câu ASR sai | 39: "lộ đáy", "đệ nhị bí cảnh trắc thí" | thường ra "lộ sơ hở", "khảo nghiệm tại bí cảnh thứ hai" |

Ghi nhận khi lặp:
- Thêm `am` mà chưa có luật "target trùng am" (v8): `am` đúng ("sa huyện tiểu cật", "Liễu Thanh Lệ") nhưng target tự đổi chữ → phải thêm luật đó (v9).
- Cùng prompt, 2 lần chạy khác nhau nhiều (v9 vs v10) → hạ `temperature` bước trích context về 0.

**Còn lại (model flash-lite tự lệch, chưa xử lý):**
- Số thỉnh thoảng trượt (~1 câu/lần): 10万 → "10 nghìn", 两万年 → "hai vạn năm".
- Chữ Hán hiếm vẫn phiên âm mỗi lần một kiểu (笋丫头: "Tỉ"/"Búp Măng Non").
- 36 #60/#61 (`螺蛳粉的扩张 | 速度`) vẫn đảo chữ sang câu sau; nghĩa cả đoạn vẫn đúng.
- Glossary đôi khi còn danh từ thường (cà chua, cà ri) — vô hại vì chỉ gửi khi có trong batch.
- Muốn hết hẳn: model mạnh hơn cho bước trích context, hoặc bảng tra Hán-Việt bằng code — việc riêng.
