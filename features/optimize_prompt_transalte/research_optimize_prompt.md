claude --resume fb3123ee-860f-4285-a1fe-7b4d31363d94
# Tối ưu prompt dịch lồng tiếng — tổng hợp & kế hoạch sửa

- **Ngày chốt:** 2026-10-06
- **Nguồn:** research ChatGPT (phụ lục cuối file) + đối chiếu trực tiếp code `tool-reup-video/backend`
- **Provider dịch đang dùng:** Gemini (`LOCALIZATION_PROVIDER=gemini`, `gemini-2.5-flash` qua endpoint OpenAI-compat)
- **Trạng thái:** đã chốt, chưa code (segment toàn rác: phương án A)

## Tóm tắt 1 phút

Kiến trúc dịch → TTS → timing đã ổn, **không đụng**. Chỉ prompt dịch đang tự mâu thuẫn nên model đôi khi dịch cứng hoặc tự bịa. Sửa:

1. **P1** Luật 2: cấm thêm *thông tin*, không cấm từ; tiểu từ được dùng khi câu gốc có ngữ khí đó.
2. **P2** Câu gốc cụt → dịch cụt.
3. **P3** Chữ rác Whisper: rác bỏ, chắc thì sửa, không chắc đừng bịa; câu toàn rác vẫn dịch gần đúng, không để trống.
4. **P5** Thứ tự ưu tiên khi luật xung đột (giữ id + JSON là luật tuyệt đối, ngoài list).
5. **P6** Preset `concise` → "câu gọn, dễ nói, đủ ý".
6. **P7** Cho đổi trật tự trong một câu; vẫn cấm chuyển ý giữa các id.
7. **P8** Bỏ luật cấm `.` `,` khỏi prompt — BE tự xoá sau khi LLM trả.

**Rủi ro:** luật 1 và 2 được thêm ngày 2026-10-02/03 sau khi đo lỗi thật (thêm ý, chữ chạy sang câu bên — `translation-engine-v2/P04c`). Nghiệm thu bắt buộc chạy lại bộ đo 5 video của P04c, so trước/sau.

**Để sau chưa làm phase này:** thử mức thinking Gemini; `json_schema` thay `json_object` (xem log trước); đồng bộ `translate_one`.

## 1. Code hiện tại đã có gì (đừng đề xuất lại)

| Thứ | Ở đâu | Ghi chú |
|-----|-------|---------|
| Prompt dịch lõi (7 luật + JSON) | `app/pipeline/translator.py` `build_translation_messages` (~dòng 264) | Chỗ cần sửa chính |
| Phong cách dịch (12 preset) | `app/domain/translate_styles.py` | "Ngắn gọn… phụ đề ngắn" là preset `concise` (mặc định), **không phải** luật lõi |
| Bản sao text preset mặc định | `translator.py:213` `DEFAULT_TRANSLATE_STYLE` | Dùng luôn `concise` mặc định đi |
| FE preset | `frontend/src/features/studio/translatePresets.ts` | Chỉ còn id + labelKey, không giữ text prompt → không cần sửa |
| Phân tích toàn video (summary/glossary/tone) | `extract_global_context` | **Chỉ chạy khi ≥ 2 batch** — video ngắn không có Tone & Pronouns |
| Kiểm tra output | `validate_translation_response` | Thiếu / trùng id, rỗng, sót chữ Hán, copy nguyên văn → retry 3 vòng |
| Slot lồng tiếng | `app/services/studio_nodes.py:506` | slot = `start câu sau − start câu này`; lead-in ≤ 0,4s, mượn ≤ 0,3s, tempo trần 2.0x — **không có bug** |
| Rút gọn câu quá dài sau TTS | `application/studio_shorten.py` + `duration_adapter.shorten_segments` | Bước 3 chuỗi auto-fit, có context + glossary + câu trước/sau |
| JSON mode | `llm/gemini.py:145` `response_format: json_object` | Chỉ ép JSON hợp lệ, **không ép tên field** |
| Mức thinking Gemini | `llm/gemini.py:50` `reasoning_effort: "low"` | Docstring đầu file ghi "none" là lỗi thời |
| Dịch lại 1 câu (màn review) | `translator.translate_one` ← `application/translation_review.py:43` | Prompt riêng, ngắn, không có 7 luật |

## 2. Đề xuất của research bị loại

| Đề xuất | Kết luận | Lý do |
|---------|----------|-------|
| Tách MODE subtitle / dubbing | Không làm | Một `text` dùng cho cả phụ đề burn lẫn TTS |
| Thêm `subtitle_text` riêng | Không làm | Như trên, gấp đôi độ phức tạp |
| Đưa duration / tốc độ nói vào prompt dịch | Không làm | Timing do backend lo (slot + tempo + rút gọn) |
| Sửa công thức timing | Không cần | Code đã dùng `next.start − current.start` |
| LLM rút gọn câu quá dài sau TTS | Đã có | `studio_shorten` |
| Lớp validation | Đã có | Kiểm số/phủ định cần LLM, không đáng |
| Glossary thêm `type` / `exact` | Không làm | Đã so khớp chuỗi con có chủ đích (`translator.py:253`) |
| speaker / listener từng câu | Không làm | Whisper không trả speaker; cần diarization |
| Đổi số sang chữ cho TTS | Không làm | Suy đoán; làm phụ đề hiện "mười chín". Chỉ làm khi nghe thấy TTS đọc sai |
| Bỏ luật cấm `.` `,` | Giữ luật | Chưa có bằng chứng; dấu câu thêm ngắt nghỉ → câu dài → tăng tốc nhiều hơn |
| Bỏ mẫu JSON khỏi prompt | Giữ mẫu | `json_object` không ép field; lần retry cuối tắt JSON mode |
| Bước "TTS normalization" cắt chữ sau khi dịch (vd bỏ "thật sự") | Không làm | Bỏ "thật sự" là bỏ nghĩa của 真的; một text dùng cho cả phụ đề + TTS; câu quá dài đã có bước rút gọn |
| Hướng dẫn tiếng Trung quá kỹ gây suy diễn | Chưa làm | Chưa có bằng chứng: lỗi suy diễn đến từ luật 1/2/7. Ví dụ 万/亿 sửa lỗi số đã đo (project 36). Muốn rút ví dụ thì đo lại bằng bộ P04c |
| Xưng hô dự phòng (P4 cũ) | Tách khỏi đây | User đã có plan riêng |

## 3. Vấn đề còn lại cần sửa

| # | Vấn đề | Bằng chứng | Hướng sửa |
|---|--------|-----------|-----------|
| P1 | Luật 2 "không thêm không bớt" + cấm "nhé, chứ, nào, luôn, đấy, nữa" đá với luật 3 "tự nhiên" và với preset Gen Z / Hài / Vlog | 老板 không được thành "Chủ quán ơi"; 这就是 → "Đây ạ" (model vẫn tự thêm "ạ") | "Không thêm **thông tin**"; tiểu từ chỉ dùng khi tái hiện ngữ khí có trong câu gốc; được làm rõ đại từ / chủ ngữ bị lược |
| P2 | Câu cụt: luật 1 nói "kể cả khi bị cắt" nhưng không nói dịch thành câu cụt | 这就是 → "Đây ạ" | Câu gốc cụt thì bản dịch cũng cụt, không tự hoàn thiện |
| P3 | Lỗi nhận dạng giọng nói (ASR): luật 4 chỉ có "đoán rồi dịch", không có nhánh bỏ rác / không chắc | 卜, HOP, Ap, P, 不止夕 | 3 nhánh: rác → bỏ; chắc → sửa; không chắc → dịch sát, không sáng tác |
| P5 | Không có thứ tự ưu tiên khi các luật xung đột | — | Một dòng ưu tiên; giữ id (1 id = 1 clip TTS) và JSON đứng **ngoài** danh sách (luật tuyệt đối) |
| P6 | Preset `concise` mặc định mang tư duy phụ đề, đá với "không bớt ý" | "lược bỏ từ thừa, tối ưu độ dài cho phụ đề ngắn" | Đổi thành "câu gọn, dễ nói, đủ ý" |
| P7 | Luật 1 bắt "ý đi theo thứ tự câu gốc" kể cả trong một câu → dễ ra tiếng Việt kiểu dịch máy | Lỗi đã đo ở P04c là chuyển *sang câu bên*, không phải đảo *trong câu* | Cho đổi trật tự trong câu cho đúng ngữ pháp; vẫn cấm chuyển ý giữa các id |
| P8 | Luật cấm `.` `,` nằm trong prompt — thêm một việc cho LLM, mà BE làm chắc hơn | `translator.py:291` | Bỏ luật khỏi prompt; BE xoá `.` `,` (trừ số thập phân) sau khi nhận bản dịch. Giữ `?` `!` |

> P4 cũ (xưng hô dự phòng khi không có Tone & Pronouns) tách ra plan riêng của user.

### Text đề xuất (bản nháp, đưa thẳng vào prompt)

**Luật 1 (thay):**
> 1. Đọc ngữ cảnh để hiểu đúng ý, nhưng mỗi id chỉ dịch đúng nội dung của chính câu đó: không chuyển chữ hay ý sang câu trước hoặc câu sau. Câu gốc bị cắt giữa chừng thì bản dịch cũng là câu cụt tương ứng, không tự hoàn thiện bằng nội dung của câu khác. Trong một câu được đổi trật tự từ cho đúng ngữ pháp và tự nhiên.

**Luật 2 (thay):**
> 2. Giữ đúng nghĩa, không thêm thông tin hay ý mà câu gốc và ngữ cảnh không có, không bỏ ý của câu gốc. Được thêm từ ngữ pháp cần cho câu đúng và tự nhiên. Tiểu từ (nhé, chứ, à, ơi, đấy…) chỉ dùng khi tái hiện ngữ khí có trong câu gốc (吧, 呢, 啊, 嘛, câu gọi, câu hỏi, câu trách), không thêm chỉ để câu nghe mượt. Được làm rõ đại từ hoặc chủ ngữ bị lược theo ngữ cảnh (咱 giữa hai vợ chồng -> "vợ chồng mình"), không thêm chi tiết mới (咱 -> "gia đình nghèo của mình" là sai).

**Luật 4 (thay):**
> 4. Câu gốc là chữ do máy nhận dạng giọng nói, có thể sai chữ đồng âm hoặc lẫn ký tự rác (卜, HOP, Ap): ký tự rác không mang nghĩa thì bỏ; cụm sai mà âm đọc và ngữ cảnh chỉ ra rõ một từ đúng thì sửa rồi dịch nghĩa; không chắc thì dịch sát chữ đang có, không tự sáng tác nội dung, không phiên âm cụm vô nghĩa. Cả câu chỉ có ký tự rác thì vẫn trả bản dịch gần nhất theo âm đọc và ngữ cảnh, không để trống.

**Luật dấu câu (xoá khỏi prompt):** câu "Không dùng dấu câu chấm (.) và phẩy (,)… vẫn được dùng ? và !" bỏ hẳn; BE xoá sau (P8).

**Dòng ưu tiên (thêm sau luật 7):**
> Khi các yêu cầu trên xung đột, ưu tiên theo thứ tự: (1) đúng nghĩa, (2) đúng số, phủ định, tên riêng và glossary, (3) đúng xưng hô, (4) tự nhiên khi nói, (5) ngắn gọn. Định dạng JSON và luật id bên dưới là bắt buộc, không thuộc thứ tự này.

**Preset `concise` (thay):**
> Phong cách: Câu gọn, dễ nói, đủ ý. Ưu tiên cách diễn đạt ngắn nhưng không bỏ thông tin hay sắc thái của câu gốc.

## 4. Đã chốt: segment toàn rác → phương án A

Câu chỉ toàn rác (vd "卜"): model vẫn trả bản dịch gần nhất, không để trống (câu cuối luật 4). Lý do: nếu trả `""` thì validator báo `EMPTY_TRANSLATION` → retry 3 vòng → câu lỗi → cả lần dịch `TranslationIncomplete`. Phương án B (cho phép rỗng) bị loại vì phải sửa validator và kiểm lại phụ đề / TTS / auto-fit với dòng rỗng.

## 5. Kế hoạch sửa

### Phạm vi

- **IN:** luật 1, 2, 4 + dòng ưu tiên, bỏ luật dấu câu trong `build_translation_messages`; text preset `concise` + `DEFAULT_TRANSLATE_STYLE`; BE xoá `.` `,` sau khi nhận bản dịch; cập nhật test ghim text.
- **OUT:** timing / TTS / duration / glossary / `extract_global_context` / các preset khác / luật số / xưng hô dự phòng (plan riêng).
- **LATER:** thử `reasoning_effort` Gemini; `json_schema` thay `json_object`; đồng bộ `translate_one`.
- Không đụng tiền / auth / webhook / xoá dữ liệu.

### Bảng task

| ID | Mục tiêu | Phụ thuộc | Cỡ |
|----|----------|-----------|----|
| BE-PROMPT-1 | Sửa P1, P2, P3, P5, P6, P7 trong prompt dịch + preset `concise` | — | S |
| BE-PROMPT-2 | P8: BE xoá `.` `,` khỏi bản dịch, bỏ luật dấu câu khỏi prompt | — | S |
| BE-PROMPT-3 *(later)* | Thử `reasoning_effort` Gemini `low` vs `medium`, đo chất lượng + latency | 1, 2 | S |
| BE-PROMPT-4 *(later)* | Gemini `json_schema` thay `json_object` — chỉ làm nếu log cho thấy `MALFORMED_JSON` / `MISSING_SEGMENTS` hay xảy ra | — | M |
| BE-PROMPT-5 *(later)* | Đưa luật mới tương ứng vào `translate_one` (màn review) | 1, 2 | S |

### BE-PROMPT-1 — Gỡ mâu thuẫn trong prompt dịch

- **Goal:** prompt dịch không còn luật đá nhau; câu cụt / chữ rác có hướng xử lý rõ.
- **File:** `backend/app/pipeline/translator.py` (`build_translation_messages`, `DEFAULT_TRANSLATE_STYLE`), `backend/app/domain/translate_styles.py` (`concise`).
- **Acceptance criteria:**
  - [ ] System prompt chứa luật 1, 2, 4 và dòng ưu tiên đúng text mục 3.
  - [ ] Không còn "không thêm không bớt ý", danh sách cấm "nhé, chứ, nào…", và "cho ý đi theo thứ tự câu gốc".
  - [ ] `TRANSLATE_STYLE_PROMPTS["concise"]` và `DEFAULT_TRANSLATE_STYLE` mang text mới, khớp nhau (trừ tiền tố "Phong cách:").
  - [ ] Test ghim text cũ được cập nhật: `tests/test_translate_styles.py:15`, `tests/test_studio_operations.py:1999`, `tests/test_studio_automation.py:505`, `tests/test_translation_address_terms.py:204` (giữ assert "không chuyển chữ hay ý sang câu trước hoặc câu sau").
  - [ ] Bộ đo P04c (project 34, 36, 38, 39, 41) dịch lại: không tái phát lỗi "thêm ý" / "chữ chạy sang câu bên" so với bản hiện tại.
  - [ ] Video tiếng Trung mẫu ở phụ lục: 这就是 không còn thành "Đây ạ"; rác 卜 / HOP / Ap không lọt vào bản dịch; không câu nào lỗi `EMPTY_TRANSLATION` sau 3 vòng.
- **Validation:**
  ```bash
  cd tool-reup-video/backend
  python -m pytest -q tests/test_translate_styles.py tests/test_translation_address_terms.py tests/test_translation_validator.py tests/test_llm_2pass_translate.py
  python -m pytest -q tests/test_studio_operations.py tests/test_studio_automation.py -k "style or translate"
  ```
  Rồi dịch lại thật bằng `translate_segments` (Gemini) trên 5 project P04c + video mẫu, so từng id trước / sau. Script đo cũ của P04c nằm ở scratchpad phiên trước — mất thì dựng lại.

### BE-PROMPT-2 — BE xoá dấu chấm, phẩy

- **Goal:** bản dịch không còn `.` `,` mà không cần dặn LLM.
- **Cách làm:** một helper trong `translator.py` xoá `.` `,` `…` (và `，` `。`) không nằm giữa hai chữ số, gộp khoảng trắng; áp lên từng câu trong `validate_translation_response` trước khi đưa vào `valid` (để checkpoint lưu bản đã sạch, và câu chỉ còn dấu câu bị bắt là `EMPTY_TRANSLATION`). Xoá câu "Không dùng dấu câu chấm (.) và phẩy (,)…" khỏi `build_translation_messages`.
- **Acceptance criteria:**
  - [ ] `"Xin chào, bạn khỏe không."` → `"Xin chào bạn khỏe không"`; `"2,34 tỷ"`, `"3.5 kg"` giữ nguyên; `?` `!` giữ nguyên.
  - [ ] Prompt dịch không còn luật dấu câu.
  - [ ] Test mới cho helper + một test `validate_translation_response` trả text đã xoá dấu.
- **Validation:** `python -m pytest -q tests/test_translation_validator.py tests/test_translation_address_terms.py`
- **Lưu ý:** `translate_one` và bước rút gọn (`shorten_segments`) không đi qua helper này — câu rút gọn hiện cũng không bị cấm dấu câu. Nếu muốn đồng nhất thì gộp vào BE-PROMPT-5.

---

# Phụ lục: research gốc (hội thoại ChatGPT)

mục tiêu của tôi đang làm một ứng dụng dịch video từ ngôn ngữ A-B. tôi đang dùng LLM để dịch đây là prompt của tôi. bạn hãy phân tích những điểm chưa được tối ưu trong prompt này  


Tôi đã đọc toàn bộ prompt và cả output mẫu. Nhìn tổng thể, prompt của bạn khá mạnh về việc ép LLM tuân thủ format và giữ alignment theo id, nhưng chưa tối ưu cho một hệ thống dịch video + TTS/lồng tiếng vì có nhiều luật chồng chéo, một số luật mâu thuẫn nhau và thiếu những thông tin quan trọng để xử lý thời lượng.

1. Vấn đề lớn nhất: bạn đang trộn “dịch phụ đề” và “dịch lồng tiếng”

Prompt nói:

người xem chỉ nghe bản dịch vẫn hiểu đúng toàn bộ nội dung video

Đây là mục tiêu của lồng tiếng/dubbing.

Nhưng ngay sau đó lại yêu cầu:

ngắn gọn, súc tích, lược bỏ từ thừa, tối ưu độ dài cho phụ đề ngắn

Đây là mục tiêu của subtitle.

Hai mục tiêu này không hoàn toàn giống nhau.

Ví dụ:

中文:
我觉得咱日子现在过得太难了

Subtitle có thể dịch:

Em thấy cuộc sống bây giờ khó khăn quá

Dubbing có thể cần:

Em thấy cuộc sống của mình dạo này khó khăn quá

Bản thứ hai dài hơn nhưng tự nhiên khi nói.

Vấn đề

LLM không biết ưu tiên:

ngắn nhất hay tự nhiên nhất khi nói.

Nên sửa

Tách thành 2 chế độ:

MODE = SUBTITLE
MODE = DUBBING

Subtitle tối ưu:

ngắn
dễ đọc
giữ ý chính

Dubbing tối ưu:

tự nhiên khi nói
dễ đọc thành tiếng
giữ cảm xúc
độ dài gần với thời lượng nói

Đây là thay đổi quan trọng nhất về mặt kiến trúc prompt.

2. Luật “mỗi ID chỉ dịch đúng nội dung của nó” đang quá cứng

Bạn viết:

mỗi id chỉ dịch đúng nội dung của chính câu đó
không chuyển chữ hay ý sang câu trước hoặc câu sau

Ý tưởng này đúng về alignment, nhưng có vấn đề với transcript ASR.

Ví dụ input:

3: 这就是
4: 能给我接杯水吗卜

Output hiện tại:

3: Đây ạ
4: Cho tôi xin cốc nước nhé

这就是 về nghĩa cơ bản là:

Đây chính là...

hoặc

Đây là...

Nhưng model lại biến nó thành:

Đây ạ

Đây là dấu hiệu rõ ràng rằng model đang cố làm câu riêng lẻ trở nên hoàn chỉnh, trong khi câu nguồn là fragment.

Gốc vấn đề

Bạn đang yêu cầu đồng thời:

Không lấy ý từ câu khác

và:

Đọc context để hiểu đúng ý

Hai điều này có thể xung đột.

Nên đổi thành

Không phải:

mỗi ID chỉ dịch nội dung của chính câu đó

mà là:

Sử dụng context để xác định nghĩa, người nói, đại từ và hàm ý của segment. Tuy nhiên không được chuyển hoặc lặp lại nội dung ngữ nghĩa thuộc segment khác vào segment hiện tại.

Điểm khác biệt rất quan trọng:

Context được phép dùng để hiểu, nhưng không được dùng để ăn cắp nội dung của segment khác.

3. Prompt đang ép “không thêm không bớt” nhưng lại yêu cầu “dịch tự nhiên”

Bạn có:

Giữ đúng nghĩa, không thêm không bớt ý

và:

Dịch theo ý, nói tự nhiên như người bản ngữ

Đây là một trade-off thực sự.

Tiếng Trung và tiếng Việt khác nhau rất nhiều về:

chủ ngữ
đại từ
trợ từ
cấu trúc câu
mức độ lược chủ thể

Ví dụ:

我给他了

Dịch literal:

Tôi đưa cho anh ấy rồi

Nhưng trong hội thoại Việt:

Em đưa cho cậu ấy rồi

Ở đây em không nằm trong câu Trung Quốc.

Model buộc phải thêm từ ngữ pháp để câu tiếng Việt tự nhiên.

Do đó không nên nói:

không thêm từ

Mà nên nói:

Không thêm thông tin hoặc ý nghĩa mới không được hỗ trợ bởi nguồn/context. Được phép thêm từ ngữ pháp tối thiểu để câu tiếng Việt tự nhiên.

Đây là cách viết chính xác hơn.

4. “Ngắn gọn, lược bỏ từ thừa” rất dễ làm model làm mất sắc thái

Bạn đang yêu cầu:

lược bỏ từ thừa, tối ưu độ dài

Nhưng LLM không có định nghĩa chính xác về:

“từ thừa” là gì?

Ví dụ:

你管别人吃没吃饭呢

Có thể:

Em còn lo người ta có ăn hay chưa làm gì

hoặc rút mạnh:

Em lo người ta ăn làm gì

Bản sau ngắn hơn nhưng mất sắc thái trách móc.

Tốt hơn

Đừng dùng:

lược bỏ từ thừa

Hãy dùng:

Ưu tiên câu ngắn nhưng không được loại bỏ:
- thông tin
- quan hệ nhân quả
- sắc thái cảm xúc
- mức độ
- ý mỉa mai/trách móc
- thông tin về chủ thể
5. Phần xử lý ASR có ý tưởng đúng nhưng đang “trao quá nhiều quyền” cho LLM

Bạn viết:

gặp cụm vô nghĩa thì đoán từ đúng theo âm đọc và ngữ cảnh rồi dịch nghĩa

Đây là thứ rất hữu ích trong pipeline video, nhưng cực kỳ nguy hiểm nếu không có giới hạn.

Input của bạn thực tế chứa rất nhiều noise:

能给我接杯水吗卜
能给我接杯水吗 HOP
饮料送你们的啊Ap
不用这么客气啊P
不止外卖
不止夕

Một số artifact đã được model tự động loại bỏ, điều này tốt.

Nhưng quy tắc hiện tại có thể khiến model:

không hiểu → tự đoán → tự sửa → dịch

Và nếu đoán sai thì bạn sẽ không biết nó đã sửa nguồn.

Nên có 3 mức
1. Rõ ràng là ASR noise → bỏ
2. Có khả năng sai ASR nhưng context xác định rất rõ → sửa theo context
3. Không chắc → giữ nghĩa gần nguyên bản, không tự sáng tác

Tức là:

Chỉ sửa lỗi ASR khi có bằng chứng mạnh từ âm đọc hoặc context. Không được thay thế bằng nội dung chỉ vì câu hiện tại nghe không tự nhiên.

Điều này sẽ giảm hallucination rất nhiều.

6. Phần đại từ/xưng hô tốt về ý tưởng nhưng thiếu “fallback”

Bạn yêu cầu:

xác định ai đang nói và nói với ai ... rồi xưng hô đúng cặp đó

Đây là đúng hướng.

Nhưng runtime context hiện tại lại là:

Tone & Pronouns: Không có

Vậy model phải tự suy luận.

Ví dụ output:

22: Em không giận anh đâu
24: Hai vợ chồng đầu tắt mặt tối kiếm ít tiền

Hai vợ chồng không nằm trực tiếp trong source:

咱起早贪黑赚点钱

Model suy ra quan hệ từ context. Có thể đúng, nhưng prompt lại đồng thời nói:

không thêm không bớt ý

Nên quy định fallback

Ví dụ:

Nếu quan hệ giữa người nói và người nghe đã rõ → dùng xưng hô phù hợp.

Nếu chưa đủ bằng chứng:
- không tự xác định giới tính
- không tự xác định quan hệ thân mật
- ưu tiên cách xưng hô trung tính và an toàn.
7. Quy tắc “thứ tự câu gốc” đang quá cứng đối với tiếng Việt

Bạn yêu cầu:

ý đi theo thứ tự câu gốc

Điều này có lý do vì bạn muốn giữ alignment giữa subtitle segment.

Nhưng thứ tự từ và thứ tự semantic unit không nên bị đánh đồng.

Ví dụ tiếng Trung:

妈妈做的 | 红烧肉 | 最好吃

Tiếng Việt tự nhiên:

Mẹ làm | món thịt kho | là ngon nhất

Nhưng nếu câu phức tạp hơn, việc ép thứ tự source có thể tạo:

tiếng Việt rất “dịch máy”.

Bạn nên yêu cầu:

Được phép thay đổi trật tự từ bên trong segment để đúng ngữ pháp tiếng Việt.
Không được di chuyển nội dung ngữ nghĩa giữa các ID.

Cái bạn thực sự cần bảo vệ là segment alignment, không phải word order alignment.

8. Quy tắc punctuation hiện tại chưa tối ưu cho TTS

Bạn viết:

Không dùng dấu câu chấm và phẩy để giọng đọc TTS tự nhiên

Điểm này tôi khuyên bạn xem lại.

Punctuation đôi khi chính là tín hiệu cho TTS:

ngắt câu
nhấn
đổi ngữ điệu

Nếu bạn xóa toàn bộ dấu phẩy và dấu chấm, bạn đang bắt TTS phải tự đoán prosody.

Kiến trúc tốt hơn

Đừng bắt translator chịu trách nhiệm hoàn toàn cho TTS.

Tách:

Translation
    ↓
Timing / segmentation
    ↓
TTS prosody

Translation chỉ cần trả:

{
  "id": "1",
  "text": "..."
}

Backend sau đó quyết định:

pause
speed
duration
prosody

Thậm chí có thể tạo SSML ở bước sau.

9. Prompt hiện tại chưa có khái niệm “độ dài mục tiêu”

Đây là điểm rất quan trọng đối với ứng dụng của bạn.

Bạn có:

tối ưu độ dài cho phụ đề ngắn

nhưng không có:

duration
start
end
target speaking rate
max characters

Ví dụ:

start = 12.0
end = 16.0
duration = 4s

LLM sẽ biết segment này tồn tại 4 giây.

Nhưng để tối ưu cho dubbing, cần thêm một mục tiêu kiểu:

target duration = 4.0s
target Vietnamese speaking speed = X characters/sec

hoặc ít nhất:

Độ dài bản dịch phải tương đối phù hợp với thời lượng segment

Nếu không, câu:

Tôi thực sự cảm thấy cuộc sống hiện tại của chúng ta quá khó khăn

có thể được LLM chọn dù câu đó dài hơn rất nhiều so với khả năng TTS trong segment.

10. Prompt chưa phân biệt “ý nghĩa bắt buộc” và “ý nghĩa có thể nén”

Đây là một vấn đề lớn đối với video.

Ví dụ:

反正我们都要关门了

Các thành phần:

反正
我们
都要
关门
了

Trong dubbing, bạn có thể nén thành:

Dù sao cũng sắp đóng cửa rồi

Không nhất thiết giữ từng thành phần literal.

Nhưng:

我们都要关门了

thì:

Chúng ta sắp đóng cửa rồi

không được rút thành:

Sắp đóng cửa rồi

nếu chủ thể chúng ta quan trọng trong context.

Prompt tốt hơn nên phân cấp:

Must preserve

ai
làm gì
với ai
khi nào
ở đâu
nguyên nhân/kết quả
phủ định
số lượng
mức độ

May compress

từ đệm
cấu trúc lặp
phần hiển nhiên
cách diễn đạt dài dòng

Đây sẽ hiệu quả hơn rất nhiều so với một câu:

lược bỏ từ thừa.

11. Glossary hiện tại tốt nhưng quá “exact match”

Bạn quy định:

chỉ dùng khi câu gốc nhắc đúng cả mục đó

Cách này tránh một lỗi phổ biến là model lấy glossary áp vào những câu không liên quan.

Nhưng lại phát sinh lỗi ngược:

glossary:
香酥鸡腿 → đùi gà chiên giòn

Nếu source:

香酥的鸡腿

hoặc biến thể:

香酥鸡腿套餐

thì exact match có thể không đủ.

Nên glossary có type

Ví dụ:

{
  "source": "香酥鸡腿",
  "target": "đùi gà chiên giòn",
  "type": "term",
  "exact": false
}

và với nhân vật:

{
  "source": "老板娘",
  "target": "bà chủ",
  "type": "title"
}

Tức là glossary không chỉ là dictionary, mà là knowledge/configuration.

12. Prompt chưa có priority khi các luật xung đột nhau

Đây là điểm tôi đánh giá là thiếu nhất về mặt thiết kế prompt.

Hiện tại có rất nhiều rule:

giữ nghĩa
dịch tự nhiên
ngắn
không thêm
không bớt
giữ thứ tự
xưng hô
ASR correction
không punctuation
Hán-Việt
giữ glossary

Nhưng không nói:

Nếu hai quy tắc xung đột thì quy tắc nào thắng?

Ví dụ:

Conflict A
Không thêm không bớt

vs

dịch tự nhiên
Conflict B
giữ thứ tự source

vs

ngữ pháp tiếng Việt
Conflict C
ngắn nhất

vs

giữ đầy đủ sắc thái
Conflict D
ASR sai → sửa

vs

không được thay đổi source

Bạn nên có một priority hierarchy.

Ví dụ:

PRIORITY
1. Meaning accuracy
2. Negation / numbers / entities
3. Speaker & relationship consistency
4. Natural Vietnamese
5. Segment alignment
6. Brevity
7. Punctuation / formatting

Khi có conflict:

ưu tiên rule có thứ tự cao hơn.

Điều này giúp prompt ổn định hơn rất nhiều.

13. JSON rule hiện tại đúng nhưng nên tách khỏi translation logic

Phần:

CHỈ trả về một JSON object...

rất rõ ràng.

Nhưng nếu API/model của bạn hỗ trợ:

JSON mode
Structured Output
JSON Schema

thì không nên bắt prompt gánh quá nhiều trách nhiệm về schema.

Prompt nên tập trung vào:

dịch như thế nào

API đảm nhận:

output phải có đúng schema

Điều này đặc biệt có ý nghĩa với pipeline DeepSeek mà bạn đang dùng.

14. Prompt đang hơi “over-constrained”

Đây là vấn đề tổng hợp.

System instruction hiện tại dài và có rất nhiều điều cấm:

không thêm
không bớt
không phiên âm
không sót
không tạo id
không bỏ câu
không gộp
không tách
không dịch context
...

Điều này nhìn có vẻ rất chặt chẽ, nhưng không đồng nghĩa với chính xác hơn.

Thực tế LLM có thể rơi vào tình trạng:

Constraint A
      ↓
Constraint B
      ↓
Constraint C
      ↓
Constraint D

và khi xử lý một câu khó, nó chọn một số rule nhưng vi phạm rule khác.

Prompt tốt không nhất thiết là prompt có nhiều luật nhất.

Prompt tốt là prompt có:

ít luật hơn nhưng mỗi luật rõ, không chồng chéo và có thứ tự ưu tiên.

15. Context hiện tại chưa đủ cho video dialogue

Bạn có:

GLOBAL CONTEXT
PREVIOUS CONTEXT
FUTURE CONTEXT

Đây là nền tảng tốt.

Nhưng nếu mục tiêu là video dialogue, context nên có thêm:

speaker
speaker_gender
listener
relationship
scene
tone

Ví dụ:

{
  "speaker": "wife",
  "listener": "husband",
  "relationship": "married",
  "tone": "frustrated"
}

thì model sẽ dịch:

咱日子现在过得太难了

thành một câu rất khác so với khi speaker là:

coworker → coworker
16. Cần một lớp “semantic validation”

Hiện tại workflow của bạn thực chất là:

source
   ↓
LLM
   ↓
translation

Tôi khuyên hệ thống nên có logic:

source
   ↓
LLM translation
   ↓
validation

Validation có thể kiểm tra:

✓ đủ số ID
✓ không mất ID
✓ không duplicate ID
✓ không có Chinese characters
✓ glossary consistency
✓ numbers preserved
✓ negation preserved
✓ no hallucinated names
✓ no accidental extra meaning

Một số rule nên để backend kiểm tra thay vì prompt.

Ví dụ:

Không bỏ ID
Không tạo ID
JSON hợp lệ

→ backend kiểm tra tốt hơn LLM.

17. Một số vấn đề cụ thể trong output hiện tại

Output mẫu cho thấy prompt đang gặp vài lỗi rất đáng chú ý.

ID 3
这就是
→ Đây ạ

Có dấu hiệu model hoàn thiện ý thay vì giữ fragment.

ID 24
咱起早贪黑赚点钱
→ Hai vợ chồng đầu tắt mặt tối kiếm ít tiền

Hai vợ chồng là thông tin được suy ra từ context chứ không có trực tiếp trong segment. Có thể đúng về mặt hội thoại, nhưng đang va chạm với rule “không thêm ý”.

ID 47
占便宜
→ chiếm hời

Đây là bản dịch khá literal và hơi không tự nhiên trong tiếng Việt hội thoại. Trong ngữ cảnh này có thể phù hợp hơn với ý:

lại đến ăn chùa
lại đến hưởng ké
lại đến ăn không

Nhưng prompt hiện tại chưa mô tả ưu tiên tương đương ngữ dụng trong hội thoại đủ mạnh.

ID 62
最干净最地道的
→ Quán này là quán sạch sẽ chuẩn vị nhất tôi từng ăn

地道 trong ngữ cảnh này không đơn giản là “chuẩn vị”; có thể liên quan đến “đúng chất”, “chất lượng”, “chuẩn”. Model phải dựa context để quyết định. Đây là ví dụ cho thấy glossary + context + phong cách cần hoạt động cùng nhau.

Tôi đánh giá prompt hiện tại thế nào?

Nếu xét riêng ép format JSON + giữ ID + quy tắc tiếng Việt, prompt của bạn khá tốt.

Nhưng nếu xét đúng mục tiêu bạn đang xây:

Video A → Transcript → LLM → Vietnamese → TTS/Dubbing

thì tôi đánh giá prompt hiện tại khoảng 6.5–7/10.

Không phải vì thiếu luật.

Ngược lại, vấn đề chính là có quá nhiều luật nhưng chưa phân tầng.

5 thứ tôi sẽ ưu tiên sửa đầu tiên

Nếu chỉ được sửa 5 thứ, tôi sẽ sửa theo thứ tự này:

1. Tách mục tiêu Subtitle và Dubbing
MODE = subtitle
MODE = dubbing
2. Thay “không thêm không bớt” bằng “không thêm thông tin mới”

Cho phép thêm từ ngữ pháp cần thiết cho tiếng Việt.

3. Thay “giữ thứ tự câu gốc” bằng “giữ semantic alignment”

Được đổi word order bên trong segment.

4. Thiết kế lại ASR correction
obvious noise → remove
high-confidence correction → correct
uncertain → don't invent
5. Thêm priority
meaning
→ entity/number/negation
→ speaker/pronoun
→ naturalness
→ timing
→ brevity
→ formatting
Và có một vấn đề kiến trúc còn quan trọng hơn prompt

Tôi nghĩ đây mới là điểm bạn nên chú ý nhất khi xây hệ thống.

Đừng bắt một prompt làm tất cả việc này:

ASR correction
+ translation
+ pronoun resolution
+ style
+ compression
+ subtitle optimization
+ dubbing optimization
+ timing
+ TTS optimization
+ JSON validation

Tốt hơn là:

              Transcript / ASR
                     │
                     ▼
            ASR Cleaning / Normalize
                     │
                     ▼
            Context + Speaker Analysis
                     │
                     ▼
                 Translation
                     │
            ┌────────┴────────┐
            ▼                 ▼
        Subtitle             Dubbing
            │                 │
            ▼                 ▼
      Re-segmentation       Timing
                              │
                              ▼
                             TTS

Đặc biệt, translation quality và timing/TTS optimization nên là hai lớp khác nhau.

Prompt hiện tại của bạn đang cố dùng câu:

“Ngắn gọn, súc tích, lược bỏ từ thừa”

để giải quyết bài toán timing. Nhưng đó chỉ là một heuristic rất thô. Nó không biết segment dài bao nhiêu giây, tốc độ nói của giọng TTS là bao nhiêu, và câu dịch đang nhanh/chậm hơn bản gốc bao nhiêu.

Đối với app dịch video của bạn, đây sẽ là bước nâng cấp có giá trị hơn việc tiếp tục nhồi thêm instruction vào prompt.

Nếu đi tiếp, tôi sẽ 
viết lại toàn bộ prompt này thành một bản production-ready ngắn hơn nhưng chặt hơn, giữ nguyên các yêu cầu id, glossary, xưng hô, ASR và JSON của bạn, đồng thời thiết kế riêng cho Chinese → Vietnamese dubbing + TTS timing.

tại sao lại chia ra thêm 1 nhánh dubbing - > timing vậy. Ý là phần dịch chưa tối ưu cho lồng tiếng á hả

Đúng, ý tôi không phải là phần dịch của bạn “chưa tối ưu” theo nghĩa dịch sai. Ý là đang có hai bài toán khác nhau:

A. Dịch câu Trung → Việt sao cho tự nhiên và đúng nghĩa
B. Sau khi có câu Việt → làm cho câu đó vừa với thời lượng video để TTS nói

Prompt hiện tại của bạn đang cố làm cả A và một phần của B thông qua:

“Ngắn gọn, súc tích, lược bỏ từ thừa, tối ưu độ dài cho phụ đề ngắn.”

Nhưng dịch tối ưu cho dubbing không hoàn toàn giống với rút ngắn câu.

Ví dụ rất dễ thấy

Giả sử video có:

start: 10s
end: 14s
Chinese:
我们下个月可能连房租都交不起了

Một bản dịch tự nhiên:

Tháng sau có khi chúng ta còn không trả nổi tiền nhà

Bản này có thể rất tốt về mặt dịch.

Nhưng TTS mất 5 giây mới nói xong, trong khi đoạn video chỉ có 4 giây.

Lúc này có hai cách:

Cách 1 — sửa câu dịch

Tháng sau có khi còn không trả nổi tiền nhà

→ TTS ngắn hơn.

Cách 2 — giữ nguyên câu dịch, xử lý timing/TTS

Translation:
"Tháng sau có khi chúng ta còn không trả nổi tiền nhà"

duration target = 4s

TTS actual = 4.8s

→ tăng tốc TTS
hoặc
→ điều chỉnh timing / segmentation

Đây là lý do tôi tách:

Translation
    ↓
Dubbing optimization
    ↓
Timing / TTS
Nhưng có một điểm tôi muốn sửa lại ý ở câu trả lời trước

Tôi không khuyên bạn nhất thiết phải tạo thành một branch riêng ngay lập tức.

Trong hệ thống của bạn, hoàn toàn có thể để LLM dịch ngay từ đầu theo mục tiêu dubbing.

Ví dụ input:

{
  "id": "123",
  "text": "我们下个月可能连房租都交不起了",
  "start": 10.0,
  "end": 14.0
}

Prompt nói:

Mục tiêu:
- giữ nguyên nghĩa
- tiếng Việt tự nhiên khi nói
- phù hợp ngữ cảnh hội thoại
- ưu tiên câu ngắn khi có thể
- độ dài bản dịch nên phù hợp với thời lượng segment

LLM có thể trả:

Tháng sau có khi còn không trả nổi tiền nhà

Như vậy translation đã được tối ưu cho dubbing ngay từ đầu.

Sau đó backend vẫn cần kiểm tra:

Target duration = 4s
        ↓
TTS thử đọc
        ↓
Actual duration = 4.6s

Lúc này mới quyết định:

4.6s / 4.0s = 1.15

Tức là cần xử lý timing/TTS.

Vậy bản chất là 2 tầng
Tầng 1 — LLM Translation

LLM quyết định:

“Câu này nên được nói bằng tiếng Việt như thế nào để tự nhiên và ngắn vừa đủ?”

Ví dụ:

Chinese:
咱日子现在过得太难了

Không nên chỉ:
Cuộc sống hiện tại của chúng ta rất khó khăn

Có thể:
Cuộc sống mình dạo này khó khăn quá

Đây chính là tối ưu phần dịch cho lồng tiếng.

Tầng 2 — Timing

Sau khi đã có câu dịch tốt nhất:

Translation:
Cuộc sống mình dạo này khó khăn quá

Video segment:
3.2s

TTS:
3.9s

LLM không nên là nơi duy nhất xử lý chuyện này.

Backend/TTS layer mới quyết định:

speed up TTS
pause
trim
re-segment
stretch/compress audio
Điểm rất quan trọng với app của bạn

Bạn từng nói một ví dụ rất đúng:

câu tiếng Trung dài 4s nhưng tiếng Việt chỉ cần khoảng 3s.

Trường hợp này:

Chinese speech: 4s
Vietnamese speech: 3s

không phải lỗi dịch.

Không cần ép LLM làm cho tiếng Việt đúng 4 giây.

Bạn có thể:

Video segment = 4s
Vietnamese TTS = 3s

rồi:

TTS 3s
███████████

Video 4s
███████████████

còn 1 giây thì:

silence
ambient audio
kéo dài phần pause
hoặc căn timing theo scene

Ngược lại:

Video = 4s
TTS = 5.2s

thì mới cần can thiệp:

5.2s → 4.5s

hoặc:

4s segment → re-segment thành phần khác
Vì vậy tôi sẽ thiết kế pipeline của bạn như này
Chinese ASR
    │
    ▼
ASR Cleaning
    │
    ▼
Context / Speaker / Pronoun
    │
    ▼
LLM Translation
    │
    │  mục tiêu:
    │  - đúng nghĩa
    │  - tự nhiên
    │  - nói tự nhiên
    │  - ngắn vừa đủ
    │
    ▼
Vietnamese Translation
    │
    ▼
TTS
    │
    ▼
Measure actual duration
    │
    ├── vừa thời lượng → OK
    │
    └── quá dài → TTS timing / compression
Và nếu muốn tối ưu tốt hơn nữa:
                    ┌── Subtitle
Translation ────────┤
                    └── Dubbing
                           │
                           ▼
                          TTS
                           │
                           ▼
                         Timing

Tức là Dubbing không nhất thiết là một “nhánh dịch khác”. Nó có thể đơn giản là một chế độ dịch với mục tiêu khác, sau đó mới đi qua một lớp timing.

Nói ngắn gọn:

Prompt của bạn có thể tối ưu phần dịch cho lồng tiếng. Nhưng dù prompt tốt đến đâu, nó vẫn không thể thay thế bước đo thời lượng TTS thực tế.

Và đây là chỗ tôi nghĩ chúng ta nên thiết kế lại prompt của bạn: đừng chỉ yêu cầu “ngắn gọn”, mà hãy định nghĩa thế nào là “ngắn gọn nhưng vẫn giữ được chất lượng dubbing”.

Backend của tôi đã xử lý luồng này
Flow chi tiết là
WHisper tách voice transcript
Đưa transcript cho LLM dịch với prompt như trên với format mỗi câu là id, text 
LLM trả về kết quả, backend ghép câu dịch theo id của LLM trả về và id của backend
Object sẽ đầy đủ ví dụ     {
      "id": 1,
      "start": 0,
      "end": 1.4,
      "text": "Hiroshi đang dọn dẹp ô dù trong nhà",
      "speaker": "",
      "original_text": "广志正在整理家里的雨伞"
    },
sau đó đưa cái text cho bên thứ 3 TTS lồng tiếng.
Sau khi có voice lồng tiếng thì sẽ đo xem  raw duration của mp3 lồng tiếng trả về và duration = start câu sau - end câu trước để lấy đúng khoảng mà duration mong muốn. sau đó sẽ tăng tốc đoạn raw voice sao cho khớp với lại duration mong muốn
sau khi lồng tiếng xong toàn bộ thì ghép lại.
thì bạn nghĩ prompt đang làm chưa tốt điểm gì và tối ưu như nào

Đúng, với flow bạn vừa mô tả thì tôi nhìn bài toán khác hẳn: backend của bạn đã chịu trách nhiệm timing, nên prompt không cần cố “gánh” việc căn thời lượng. Prompt nên tập trung vào việc tạo ra một bản dịch tiếng Việt tối ưu để được nói thành tiếng, sau đó backend/TTS mới xử lý tốc độ.

Có vài điểm tôi sẽ sửa khá mạnh.

1. Prompt hiện tại đang tối ưu cho “subtitle”, trong khi output của bạn thực tế đi thẳng vào TTS

Prompt hiện tại có:

“Ngắn gọn, súc tích, lược bỏ từ thừa, tối ưu độ dài cho phụ đề ngắn.”

Nhưng flow thực tế của bạn là:

Whisper
  ↓
LLM translation
  ↓
text tiếng Việt
  ↓
TTS
  ↓
đo raw duration
  ↓
speed-up

Vậy mục tiêu thực sự nên là:

Natural spoken Vietnamese, không phải subtitle Vietnamese.

Khác biệt này rất quan trọng.

Ví dụ:

Chinese:
咱起早贪黑赚点钱

Subtitle:

Hai vợ chồng đầu tắt mặt tối kiếm ít tiền

Dubbing:

Hai vợ chồng mình đầu tắt mặt tối kiếm tiền

Hoặc:

Hai vợ chồng mình ngày đêm vất vả kiếm tiền

Không nhất thiết câu nào ngắn nhất là câu tốt nhất. Câu tốt là câu người Việt nói ra miệng thấy tự nhiên.

2. Bạn không cần bắt LLM tối ưu “đúng duration”

Đây là điểm tôi muốn sửa lại từ câu trả lời trước.

Backend của bạn đã làm:

raw TTS
   ↓
measure duration
   ↓
speed up
   ↓
match target

Vậy LLM không cần biết chính xác phải nói trong 1.4s hay 2.8s ở bước dịch.

Bạn chỉ cần yêu cầu:

Ưu tiên cách diễn đạt gọn và dễ nói khi có thể nhưng không hy sinh ý nghĩa và sự tự nhiên chỉ để giảm số ký tự.

Tức là:

Naturalness
     >
Brevity

chứ không phải:

Brevity
     >
Naturalness
3. Nhưng có một điểm trong timing flow của bạn cần kiểm tra

Bạn nói:

duration = start câu sau - end câu trước

Công thức này thực chất là khoảng trống giữa hai segment, không phải duration của segment hiện tại.

Ví dụ:

start = 0
end   = 1.4

id="2"
start = 2.0
end   = 3.0

Thì:

id 1 duration       = 1.4 - 0 = 1.4s
gap giữa 1 và 2     = 2.0 - 1.4 = 0.6s

Nếu voice của id=1 phải nằm đúng vùng original segment thì target tự nhiên là:

target duration = end - start
                = 1.4s

Nếu bạn muốn cho voice chạy từ start hiện tại đến trước start câu kế tiếp, thì khoảng tối đa lại là:

next.start - current.start

chứ không phải:

next.start - current.end

Điểm này nằm ngoài prompt nhưng rất đáng kiểm tra vì có thể ảnh hưởng trực tiếp chất lượng dubbing.

4. Vấn đề lớn nhất trong prompt hiện tại: “dịch đúng từng ID” nhưng chưa nói rõ cách xử lý fragment

Bạn yêu cầu:

mỗi id chỉ dịch đúng nội dung của chính câu đó
không chuyển chữ hay ý sang câu trước hoặc câu sau.

Điều này rất đúng về alignment.

Nhưng Whisper thường tạo ra fragment:

这就是

và câu sau mới là:

能给我接杯水吗

Output của bạn:

这就是 → Đây ạ

cho thấy model đang cố biến fragment thành câu nghe hoàn chỉnh.

Đây không phải cách tốt nhất.

Prompt nên nói:

Context chỉ được dùng để hiểu nghĩa của segment. Không được chuyển nội dung giữa các ID. Nếu source là một fragment hoặc câu chưa hoàn chỉnh, bản dịch có thể là một fragment tự nhiên tương ứng; không cố ý thêm nội dung từ segment khác chỉ để làm câu hoàn chỉnh.

Điều này cực kỳ quan trọng cho pipeline của bạn vì:

1 source segment
1 translation segment
1 TTS segment

phải được giữ nguyên.

5. “Không thêm không bớt” nên đổi thành “không thêm thông tin mới”

Prompt hiện tại:

Không thêm không bớt ý.

Đây là rule hơi quá cứng.

Ví dụ:

我给他了

Không thể dịch thành tiếng Việt tự nhiên mà hoàn toàn không có biến đổi ngữ pháp.

Bạn cần cho phép:

thêm từ ngữ pháp
thay đổi trật tự từ
thay đổi cấu trúc câu

nhưng cấm:

thêm thông tin mới
thêm nguyên nhân
thêm nhân vật
thêm hành động
thêm mức độ

Tôi sẽ viết thành:

Không thêm thông tin hoặc ý nghĩa mới không được hỗ trợ bởi source/context. Được phép thêm hoặc thay đổi từ ngữ pháp tối thiểu để tiếng Việt tự nhiên khi nói.

Đây là một thay đổi rất đáng giá.

6. Context được dùng để hiểu, nhưng hiện tại model hơi dễ “suy diễn quá mức”

Ví dụ:

咱起早贪黑赚点钱

model trả:

Hai vợ chồng đầu tắt mặt tối kiếm ít tiền

Hai vợ chồng được suy ra từ context.

Có thể đúng, nhưng rule hiện tại chưa phân biệt:

Được phép suy luận
谁 = ai
他 = anh ấy/cậu ấy
咱 = chúng ta
Không nên tự bổ sung
“hai vợ chồng”
“người nghèo”
“một người rất tốt”

nếu source không cần thiết phải nói rõ như vậy.

Tôi sẽ chia thành:

Context dùng để:
- xác định người nói
- xác định người nghe
- xác định đại từ
- hiểu từ/cụm từ bị thiếu hoặc lỗi ASR
- hiểu nghĩa của câu

Context không được dùng để:
- thêm thông tin mới
- kể lại thông tin đã xuất hiện ở câu khác
- làm câu đầy đủ bằng cách copy nội dung từ segment khác
7. ASR correction của bạn đúng hướng nhưng cần chia mức độ chắc chắn

Bạn đã có rule:

gặp cụm vô nghĩa thì đoán từ đúng theo âm đọc và ngữ cảnh rồi dịch nghĩa.

Rất phù hợp với Whisper.

Nhưng tôi sẽ thêm:

Chỉ sửa khi confidence cao.

Nếu:
- rõ ràng là ASR noise → bỏ noise
- ngữ cảnh + âm đọc chỉ ra một cách sửa rất rõ → sửa
- có nhiều khả năng khác nhau → không tự sáng tác

Các chuỗi như:

HOP
Ap
P
不止夕

nên được coi là noise candidate, không phải nội dung cần dịch.

8. Một điểm tôi sẽ thay đổi mạnh cho TTS: số

Bạn đang yêu cầu:

Số viết bằng chữ số.

Điều này rất hợp với subtitle.

Nhưng text của bạn sau đó được đưa thẳng vào TTS.

Ví dụ:

19号外卖

bạn hiện muốn:

Đơn 19

Nhưng text này cuối cùng được đọc thành tiếng.

Tùy TTS, đôi khi:

19

có thể được đọc tốt, nhưng để kiểm soát phát âm hoàn toàn, bản TTS-friendly thường nên là:

Đơn mười chín

Tương tự:

3.5万

thì text cho TTS có thể cần:

ba mươi lăm nghìn

thay vì:

35 nghìn

Đây là vấn đề kiến trúc rất đáng chú ý

Bạn hiện chỉ có:

{
  "id": 1,
  "text": "..."
}

Nếu text vừa dùng cho subtitle vừa dùng cho TTS thì hai mục tiêu sẽ va nhau.

Một thiết kế tốt hơn về sau có thể là:

{
  "id": 1,
  "text": "Đơn mười chín",
  "subtitle_text": "Đơn 19"
}

Hoặc đơn giản hơn:

translation text
   ↓
TTS normalization
   ↓
TTS text

Không nhất thiết phải sửa ngay, nhưng đây là điểm tôi sẽ để ý khi hệ thống lớn lên.

9. Quy tắc punctuation của bạn đang hơi ngược với mục tiêu TTS

Bạn đang cấm:

dấu . và ,

Tôi hiểu tại sao bạn làm vậy: muốn tránh TTS đọc theo kiểu quá “văn viết”.

Nhưng về mặt prompt thì tôi không khuyên cấm tuyệt đối.

Ví dụ:

Anh biết không nếu cứ như thế này chúng ta sẽ không sống nổi

so với:

Anh biết không nếu cứ như thế này chúng ta sẽ không sống nổi

Punctuation có thể được dùng như tín hiệu ngắt/ngữ điệu.

Tôi sẽ đổi thành:

Chỉ dùng dấu câu khi nó giúp biểu đạt ngữ điệu hoặc ngắt nghỉ tự nhiên. Không thêm dấu câu chỉ để trang trí. Không bắt buộc phải có dấu chấm ở cuối mỗi segment.

Tức là:

Subtitle formatting
≠
TTS prosody

Đây là hai việc khác nhau.

10. Bạn nên cho phép “khẩu ngữ”, nhưng cấm “văn dịch”

Đây là thứ tôi nghĩ prompt của bạn còn thiếu.

Hiện tại bạn nói:

Dịch theo ý, nói tự nhiên như người bản ngữ.

Nên cụ thể hóa thành:

Ưu tiên tiếng Việt khẩu ngữ tự nhiên khi nói.

Tránh:
- văn viết
- cấu trúc quá trang trọng
- từ ngữ dịch máy
- cách diễn đạt Hán-Việt không cần thiết
- câu quá đầy đủ nếu hội thoại không cần

Ưu tiên:
- câu người Việt thực sự sẽ nói
- cấu trúc ngắn
- từ thông dụng
- nhịp nói tự nhiên

Ví dụ:

占便宜

Output hiện tại:

chiếm hời

Có thể hiểu được, nhưng trong hội thoại Việt có những lựa chọn khẩu ngữ tự nhiên hơn tùy context như:

ăn chùa
hưởng ké
ăn không

LLM cần được hướng đến ngữ dụng, không chỉ “nghĩa từ điển”.

11. Đặc biệt: đừng bảo LLM “ngắn nhất”, hãy bảo nó “ít từ nhất nhưng đủ ý”

Tôi sẽ thay:

lược bỏ từ thừa

bằng:

Dùng cách diễn đạt ngắn gọn nhất mà vẫn giữ:
- nội dung
- phủ định
- mức độ
- cảm xúc
- chủ thể
- đối tượng
- quan hệ nguyên nhân/kết quả
- sắc thái hội thoại

Câu này phù hợp trực tiếp với hệ thống của bạn.

Vì backend đã có:

raw duration
→ speed adjustment

nên bạn không cần hy sinh nghĩa chỉ vì tiết kiệm vài từ.

12. Tôi sẽ thêm “emotion / speech act”

Ví dụ:

老板

không chỉ là:

Chủ quán

mà trong hội thoại có thể mang sắc thái gọi:

Chủ quán ơi

Nhưng prompt hiện tại lại nói:

không thêm từ đệm/từ cảm thán.

Rule này có thể làm mất speech act.

Bạn nên phân biệt:

Không được tự thêm cảm xúc không có trong source.

Nhưng phải giữ hoặc chuyển đổi tương đương:
- gọi
- hỏi
- trách
- ngạc nhiên
- van nài
- mỉa mai
- thúc giục
- nhẹ nhàng

Ví dụ:

老板

tùy context có thể là:

Chủ quán

hoặc:

Chủ quán ơi

Không phải lúc nào ơi cũng là “thêm ý”; nó có thể là cách tái hiện chức năng gọi người trong tiếng Việt.

13. Prompt của bạn đang có quá nhiều luật ngang hàng

Phần đầu hiện có rất nhiều rule:

nghĩa → tự nhiên → ASR → số → glossary → xưng hô → punctuation → Hán-Việt → JSON...

Tôi sẽ đưa chúng vào priority.

Ví dụ:

PRIORITY

1. Giữ đúng ý nghĩa
2. Không làm sai phủ định / số / tên riêng / thuật ngữ
3. Giữ đúng speaker và quan hệ
4. Dịch đúng sắc thái hội thoại
5. Tiếng Việt tự nhiên khi nói
6. Ngắn gọn và dễ nói
7. Tuân thủ format

Khi hai rule xung đột, model biết phải hy sinh cái nào.

14. Với flow của bạn, tôi sẽ thiết kế prompt theo nguyên tắc này
                  SOURCE
                     │
                     ▼
            Understand context
                     │
                     ▼
            Fix obvious ASR noise
                     │
                     ▼
             Preserve meaning
                     │
                     ▼
          Natural spoken Vietnamese
                     │
                     ▼
        Compact but not over-compressed
                     │
                     ▼
                 JSON
                     │
                     ▼
                   TTS
                     │
                     ▼
             measure duration
                     │
                     ▼
             backend speed-up

LLM không chịu trách nhiệm:

❌ chính xác 1.4 giây
❌ speed TTS
❌ kéo dài audio
❌ cắt audio
❌ ghép audio

LLM chỉ cần chịu trách nhiệm:

✅ “Câu này nếu một người Việt nói ra thì nên nói thế nào?”

Đó mới là mục tiêu prompt của bạn.

Tôi sẽ sửa prompt của bạn theo hướng này

Đây là phần instruction cốt lõi tôi nghĩ phù hợp hơn với pipeline hiện tại:

System Instruction đề xuất cho LLM dịch dubbing

Bạn là biên dịch viên chuyên nghiệp cho nội dung lồng tiếng tiếng Việt.

Mục tiêu chính: tạo ra bản dịch tiếng Việt chính xác về nghĩa, tự nhiên khi nói thành tiếng và phù hợp với hội thoại đời thường. Bản dịch sẽ được đưa trực tiếp vào hệ thống TTS.

[1. ĐỘ CHÍNH XÁC]

Giữ nguyên ý nghĩa của câu nguồn.

Không thêm thông tin, sự kiện, hành động, nhân vật hoặc cảm xúc mới không được hỗ trợ bởi câu nguồn hoặc ngữ cảnh.

Được phép thay đổi cấu trúc và thứ tự từ để câu tiếng Việt tự nhiên.

Được phép thêm từ ngữ pháp tối thiểu cần thiết cho tiếng Việt, nhưng không được tạo thêm nội dung mới.

Phải giữ chính xác:

phủ định
số lượng
thời gian
tên riêng
thuật ngữ
quan hệ nguyên nhân/kết quả
mức độ và sắc thái quan trọng của câu

[2. SEGMENT ALIGNMENT]

Mỗi ID đầu vào tương ứng với đúng một bản dịch đầu ra.

Không gộp, tách, bỏ hoặc tạo ID.

Chỉ dịch nội dung thuộc segment đó.

Có thể sử dụng câu trước và câu sau để hiểu nghĩa, xác định đại từ, người nói, người nghe và sửa lỗi ASR.

Không được chuyển hoặc lặp lại nội dung thuộc segment khác vào segment hiện tại.

Nếu câu nguồn là một fragment hoặc câu bị cắt giữa chừng, giữ nguyên tính chất fragment đó nhưng diễn đạt bằng tiếng Việt tự nhiên. Không tự thêm nội dung từ segment khác chỉ để tạo thành một câu hoàn chỉnh.

[3. KHẨU NGỮ / DUBBING]

Ưu tiên cách nói mà người Việt thực sự sử dụng khi giao tiếp.

Tránh văn dịch, cấu trúc quá trang trọng hoặc cách diễn đạt mang tính dịch từng chữ.

Thành ngữ, tiếng lóng và cách nói cố định phải được chuyển sang cách diễn đạt tương đương về ngữ dụng trong tiếng Việt.

Giữ đúng sắc thái giao tiếp của câu:

hỏi
gọi
yêu cầu
trách móc
tức giận
ngạc nhiên
mỉa mai
thân mật
lịch sự
thuyết phục

Không cố làm mọi câu thành câu văn hoàn chỉnh hoặc trang trọng.

[4. ĐỘ DÀI]

Ưu tiên cách diễn đạt ngắn gọn và dễ nói nhưng không hy sinh ý nghĩa hoặc sắc thái.

Không cố rút ngắn câu chỉ để giảm số ký tự.

Khi phải lựa chọn giữa một câu ngắn nhưng thiếu sắc thái và một câu dài hơn nhưng tự nhiên và đầy đủ, ưu tiên câu tự nhiên và đầy đủ.

[5. ASR]

Transcript có thể chứa lỗi nhận dạng giọng nói.

Nếu một từ hoặc cụm từ rõ ràng là lỗi ASR hoặc noise:

bỏ noise nếu chắc chắn không mang nội dung
sửa theo âm đọc và ngữ cảnh nếu cách sửa có độ chắc chắn cao

Nếu có nhiều cách sửa hợp lý và không đủ bằng chứng, không tự sáng tác nội dung mới.

Không phiên âm một cụm ASR vô nghĩa thành tiếng Việt.

[6. ĐẠI TỪ VÀ XƯNG HÔ]

Xác định người nói và người nghe bằng ngữ cảnh và dữ liệu Tone & Pronouns.

Sử dụng đại từ tiếng Việt phù hợp với quan hệ giữa họ.

Không dùng đại từ ngôi thứ ba trong transcript ASR để tự suy ra giới tính khi thông tin nhân vật đã được cung cấp ở nơi khác.

Nếu không đủ thông tin để xác định quan hệ hoặc giới tính, sử dụng cách xưng hô an toàn và tự nhiên thay vì tự suy đoán.

[7. GLOSSARY]

Nếu source chứa đúng tên riêng, danh xưng hoặc thuật ngữ được glossary quy định, ưu tiên target tương ứng.

Không áp dụng glossary cho từ chỉ trùng một phần nếu glossary không cho phép biến thể đó.

Không tự thay đổi target đã được chốt.

[8. TTS FRIENDLINESS]

Viết tiếng Việt dễ phát âm thành tiếng.

Không tạo chuỗi ký tự, cách viết hoặc cấu trúc bất thường khiến câu khó đọc thành tiếng.

Dấu câu chỉ được dùng khi giúp thể hiện ngữ điệu hoặc ngắt nghỉ tự nhiên. Không thêm dấu câu chỉ vì hình thức.

Tên riêng và thuật ngữ phải tuân thủ quy tắc phiên chuyển đã được cung cấp.

[9. NGÔN NGỮ]

Kết quả phải là tiếng Việt chuẩn, có đầy đủ dấu thanh và ký tự tiếng Việt.

Không để sót chữ Hán, Nhật, Hàn, Thái hoặc Nga trong bản dịch, trừ trường hợp đã được glossary quy định phải giữ nguyên dạng Latin.

[10. OUTPUT]

Chỉ trả về JSON object:

{
"translations": [
{
"id": "...",
"text": "..."
}
]
}

Mỗi input ID phải xuất hiện đúng một lần trong translations.

Không thêm giải thích hoặc bất kỳ nội dung nào ngoài JSON.

15. Và có một nâng cấp rất đáng làm sau prompt này

Không nên bắt mọi câu phải cực kỳ ngắn từ đầu.

Hãy để pipeline hoạt động kiểu:

LLM dịch tự nhiên
       ↓
TTS
       ↓
raw_duration / target_duration
       ↓

Chỉ khi có một số câu quá dài đến mức speed-up quá nhiều, backend mới yêu cầu LLM rút gọn riêng câu đó.

Ví dụ:

target = 2.0s
raw TTS = 2.8s
ratio = 1.40

Thay vì bắt toàn bộ 107 câu phải ngắn ngay từ đầu, backend có thể:

if ratio > threshold:
    retranslate_with_compression()

LLM lần 2 nhận:

Original translation:
"Cuộc sống của chúng ta bây giờ thực sự khó khăn quá"

Instruction:
Rút ngắn khoảng 15-20% nhưng giữ nguyên nghĩa và sắc thái

→

Cuộc sống mình dạo này khó khăn quá

Cách này theo tôi tốt hơn rất nhiều so với việc nhét “tối ưu độ dài” thật mạnh vào prompt chính.

Kết luận

Với kiến trúc hiện tại của bạn, tôi sẽ không thêm nhánh Dubbing → Timing vào prompt nữa.

Tôi sẽ định nghĩa lại trách nhiệm rất rõ:

LLM
= hiểu + dịch + khẩu ngữ hóa + giữ semantic alignment

TTS
= biến text thành giọng nói

Backend
= đo duration + speed-up + ghép audio

Và 4 thứ tôi cho là cần sửa nhất trong prompt hiện tại là:

“phụ đề ngắn” → “spoken Vietnamese”
“không thêm không bớt” → “không thêm thông tin mới”
“giữ câu hoàn chỉnh” → “giữ fragment nếu source là fragment”
“ngắn nhất” → “ngắn gọn nhưng tự nhiên và đủ ý”

Ngoài ra, quy tắc số và punctuation cũng nên xem lại vì text của bạn đi thẳng vào TTS. Đây là hai điểm mà prompt hiện tại đang mang tư duy subtitle nhiều hơn là dubbing.

Meet Codex in the desktop app
A coding agent that helps you build and ship with AI, included for free in your ChatGPT plan.
Download the app
Learn more