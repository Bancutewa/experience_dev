# P04b: Backend: chốt danh xưng/xưng hô trong global context theo phong cách dịch

> Spec: §10.1 (global context). Phụ thuộc: P03. Thêm ngày 2026-10-02, sau khi user thấy "lão đại" chỗ này "đại ca" chỗ khác.

**Mục tiêu:** cả video dùng **một** cách gọi cho mỗi người, và cách gọi đó hợp với phong cách dịch đã chọn.

**File:** `backend/app/pipeline/translator.py` (`extract_global_context`, `build_translation_messages`, `translate_segments`), `backend/tests/test_translation_address_terms.py`, `backend/tests/test_llm_2pass_translate.py`

## Đo trước khi sửa (2026-10-02, Gemini `gemini-3.5-flash-lite`, style mặc định)

Transcript thử 160 câu (4 batch), 2 kịch bản × 3 lần dịch (`scratchpad/exp_address_*.py`):
- 老大 luôn vào glossary và **nhất quán trong một lần dịch** (6/6). Bản dịch bám glossary rất chặt.
- Giữa các lần dịch thì khác nhau: đại ca / lão đại / "đại đại" (sai).
- Tone có chữ "hoặc" ở 5/6 lần ("xưng 'em' hoặc 'tôi'", "lão đại / đại ca") → chỗ mở cho xưng hô bị đổi.
- Lỗi "lão đại rồi đại ca" mà user thấy, khả năng cao đến từ fallback cũ `translate_one` (dịch từng câu, không glossary), mà P02 đã bỏ.

Hai nguyên nhân còn lại cần sửa:
1. Prompt cho phép tone chốt nhiều cách ("hoặc").
2. **Bước trích context không biết phong cách dịch**, nên glossary chốt một giọng, rồi bước dịch lại bị style kéo sang giọng khác: hai chỉ dẫn đánh nhau.

## Checklist

### `extract_global_context`
- [x] Thêm tham số `translate_style: str | None = None`, đưa phong cách vào prompt (rỗng thì dùng `DEFAULT_TRANSLATE_STYLE`)
- [x] Glossary gồm cả **danh xưng/cách gọi người** (老大, 大哥, 师父, 老板…), chọn hợp phong cách; mỗi mục một dạng, **không dùng "hoặc" hay "/"**
- [x] `tone_and_pronouns` (vẫn là chuỗi) ghi theo cặp: "A xưng X, gọi B là Y", mỗi cặp một cách, không "hoặc"; không rõ nhân vật thì chốt người nói chính xưng gì, gọi khán giả là gì
- [x] Không đổi cấu trúc 3 trường → `studio_shorten` và các chỗ đọc `global_context` không phải sửa

### `translate_segments`
- [x] Truyền `translate_style` vào `extract_global_context`

### `build_translation_messages`
- [x] Glossary bắt buộc cho "tên riêng **và danh xưng**"
- [x] Tone & Pronouns: "giữ đúng cách xưng hô đã chốt cho mọi câu, không đổi giữa các câu"

### Không làm
- Không đổi `tone_and_pronouns` sang JSON có cấu trúc.
- Không thêm bước code kiểm tra tone rồi gọi lại LLM.
- Không bật global context cho video 1 batch.
- Lỗi glossary chốt sai (kiểu "đại đại") là vấn đề chất lượng riêng, chưa xử lý.

## Test
- [x] Bỏ `xfail` ở 3 test trong `test_translation_address_terms.py` (prompt extract có "danh xưng", có câu cấm "hoặc"; prompt dịch bắt buộc glossary cho danh xưng)
- [x] Test mới: style có trong prompt extract; style rỗng → dùng style mặc định
- [x] Test `translate_segments` truyền style xuống extract
- [x] Sửa assert câu chữ glossary cũ trong `test_llm_2pass_translate.py`

## Đo sau khi sửa
- [x] Thử nghiệm 老大 × 3 style (`concise`, `wuxia`, `gen_z`). Tiêu chí:
  - tone không có "hoặc";
  - danh xưng nhất quán trong mỗi lần dịch;
  - đại từ tự xưng (em/tôi…) nhất quán trong mỗi lần dịch;
  - style khác nhau thì danh xưng hợp style.
- [x] Dịch lại project 30, so với `p30_result.json`: chất lượng không tụt

## Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_translation_address_terms.py tests/test_llm_2pass_translate.py tests/test_translation_recovery.py tests/test_translation_validator.py
```

## Kết quả (2026-10-02) ⏸ chờ user chốt bước tiếp

**Code + test:** xong. Nhóm translate **160 passed**; 3 test trước là `xfail` giờ pass thật, thêm 3 test style.

**Project 30 (review ẩm thực, style mặc định):** tốt lên rõ.
- Tone cũ: "Xưng hô: 'tôi' **hoặc** 'mình'…" → tone mới: "Lạp Lạp tự xưng là mình, gọi khán giả là các bạn."
- Đếm tự xưng trong 279 câu: "tôi" 3 → **0**, "mình" 35 → 39. Không dòng rỗng, không chữ Hán, 0 failed.

**Thử nghiệm 老大 × 3 style × 2 lần** (`scratchpad/exp_address_styles.py`):

| | Đạt? | Ghi chú |
|---|---|---|
| Danh xưng theo style | ✅ | wuxia: "Đại Đương Gia", "Sư Tôn", tự xưng "ta"/"đệ tử"; gen_z: "sếp", "mấy ô dề"; concise: "đại ca", "sư phụ" |
| Tone không có "hoặc" / "/" | ❌ chỉ đạt 2/6 | model (flash-lite) vẫn viết "cậu hoặc anh em", "ta hoặc tiểu nhân", "ngài/đại ca/sư phụ" |
| Nhất quán trong 1 lần dịch | ❌ | gen_z run 1: glossary chốt "đại ca" nhưng tone ghi "gọi là sếp" → bản dịch lẫn "sếp" (4 câu) và "đại ca" (1 câu). 您 lúc "ngài" lúc "cậu"/"ngươi" (concise run 2, wuxia run 2) |

**Kết luận:** biết style thì chọn đúng giọng; nhưng chỉ sửa prompt thì **chưa đủ** để chốt một cách gọi với `gemini-3.5-flash-lite`. Model không tuân lệnh cấm "hoặc", và tone có thể mâu thuẫn với glossary.

**Phát hiện phụ:** gen_z run 2 có câu "老大我已经办好了您放心" → "đại ca cứ" (dịch cụt). Validator không bắt được vì câu vẫn có chữ, không rỗng, không trùng nguồn. Đây là lỗ hổng riêng (chưa có kiểm độ dài/độ đủ ý).

### Hướng tiếp (chờ user chọn)
1. **Tone phải dùng đúng danh xưng trong glossary** (thêm 1 câu prompt) — chữa đúng ca gen_z "sếp" vs "đại ca". Rẻ, nhưng vẫn là prompt.
2. **Kiểm tone trong code:** tone còn "hoặc"/"/" thì gọi lại bước trích context 1 lần. Thêm tối đa 1 call/video.
3. **Dùng model mạnh hơn riêng cho bước trích context** (chỉ 1 call/video, ảnh hưởng cả video) — vd Gemini flash thường hoặc DeepSeek.
4. Dịch cụt: tách task riêng (vd so tỉ lệ độ dài bản dịch/nguồn).

## Hướng 1 đã làm (2026-10-02): tone phải dùng đúng danh xưng trong glossary

- [x] Prompt trích context thêm: `Danh xưng nhắc trong "tone_and_pronouns" phải trùng đúng "target" trong glossary.`
- [x] Test `test_extract_prompt_ties_tone_address_terms_to_glossary`. Nhóm address + 2pass: **20 passed**.

Đo lại 3 style × 2 lần (`scratchpad/exp_address_styles_v2.json`):

| | Trước hướng 1 | Sau hướng 1 |
|---|---|---|
| Danh xưng trong tone trùng glossary | gen_z: glossary "đại ca", tone "sếp" | ✅ 5/5 lần có context ("gọi đại ca là đại ca", "Lão Đại", "Sư Tôn") |
| 老大 nhất quán trong 1 lần dịch | ❌ gen_z lẫn "sếp"/"đại ca" | ✅ 6/6 |
| Tone không có "hoặc" | 2/6 | 3/5 (còn "hạ thần hoặc tại hạ", "anh em hoặc các bạn") |
| Tự xưng nhất quán | ❌ | ❌ còn lệch: wuxia "hạ thần"/"tại hạ" (tone cho phép), gen_z "em"/"tôi"/"tui" |

Ghi nhận thêm:
- gen_z run 2: bước trích context trả rỗng (không có glossary/tone, hành vi fallback có sẵn), dịch vẫn chạy. Video đó không có gì để chốt xưng hô.
- Lại gặp dịch cụt: "我马上去安排" → "tui". Củng cố hướng 4 (task riêng kiểm độ đủ ý).

**Kết luận hướng 1:** chữa xong mâu thuẫn tone ↔ glossary, danh xưng giờ nhất quán. **Còn lại: đại từ tự xưng** vẫn lệch khi tone còn "hoặc" hoặc khi trích context thất bại.

## Chốt (2026-10-02) ✅

User chốt dừng ở hướng 1: tự xưng không cần nhất quán 100% ("hạ thần"/"tại hạ" đều được), giữ đúng ý là đủ. **Không làm** hướng 2 (gọi lại khi tone còn "hoặc") và hướng 3 (model riêng cho bước trích context). Dịch cụt (hướng 4) ghi vào việc để mở trong README.

> **Cập nhật P04c (2026-10-03):** tone "X/Y", "X hoặc Y" giờ được code làm sạch (giữ X, `_one_pronoun_form`), vẫn không gọi lại LLM. Xem [P04c](P04c-be-toi-uu-prompt-dich.md).
