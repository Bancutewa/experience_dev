# Câu 12 "并在田地内部开挖井字形沟渠" dịch lỗi UNSPEAKABLE_OUTPUT, bấm "Dịch lại" vẫn lỗi

> Trạng thái: **ĐÃ ĐIỀU TRA, ĐÃ CHỐT 2 CHỖ SỬA (mục 6), CHƯA ÁP VÀO CODE**. Ghi ngày 2026-10-30.
> Repo: `tool-reup-video`. Video: `恭喜你发明了稻花鱼…mp4`, zh → vi, 60 câu. Câu lỗi: id `96c8c1b91f2d4cb59c25decba2d85247` (alias `12`).
> Nguồn: 🧪 đã chạy thật với DeepSeek (`deepseek-flash`) · 💻 code trong repo · ⚠️ suy luận chưa kiểm chứng được
> Script tái hiện: `bug/repro_translate_unspeakable.py` (đi qua đúng `translate_segments` của app, chỉ gắn thêm hàm in raw output của LLM).

---

## Tóm tắt

1. **DeepSeek không từ chối dịch.** Nó trả bản dịch tiếng Việt nhưng **giữ nguyên chữ Hán `井`** ("mương hình chữ 井"). Validator thấy còn chữ Hán thì đánh `UNSPEAKABLE_OUTPUT`.
2. **"Dịch lại" vẫn lỗi**: ✅ **đã xác nhận ở production** (mục 7) là **KB (tóm tắt video) đã lưu của project có chữ `井`**. Lúc dịch lại, KB này được gửi lại y nguyên, model chép theo, cả 3 vòng đều ra `井`. Project mới phải phân tích lại KB từ đầu nên lần đó may ra "chữ tỉnh" và dịch bình thường. KB có `井` ở bài test là do mình **tự chèn vào** để mô phỏng. Sau đó user đổi `井` thành "tỉnh" trong KB trên production và dịch lại được, xác nhận đúng nguyên nhân.
3. **Thực ra app thử tới 3 vòng (1 lần đầu + 2 lần retry), không phải 1.** Nhưng câu nhắc khi retry quá chung chung nên 2 lần retry ra y hệt lần đầu.

---

## 1. Lỗi là do từ chối hay do trả sai?

**Trả sai, không phải từ chối.**

- 💻 `translator.py:380-383`: với đích `vi`, câu dịch chỉ cần còn **một** ký tự Hán/kana/hangul/Thái/Kirin (`FOREIGN_SCRIPT`) là thành `UNSPEAKABLE_OUTPUT`. Nếu model từ chối hoặc bỏ câu thì mã lỗi sẽ khác: `MISSING_SEGMENTS` / `EMPTY_TRANSLATION`.
- Câu 12 dịch ra chắc chắn có chữ Latin, nên lý do duy nhất để thành `UNSPEAKABLE_OUTPUT` là **còn sót chữ Hán**. Trong câu nguồn, chữ dễ bị giữ lại nhất là `井` (mương "hình chữ 井" = hình dấu #).
- ⚠️ App **không lưu raw output của LLM**, và project lỗi không nằm trong DB local (tìm `井字形` trong `studio_documents` local: 0 dòng), nên không xem lại được đúng chuỗi DeepSeek trả lúc đó. Nhưng 🧪 khi tái hiện (mục 3), output lỗi luôn có dạng `"và đào mương hình chữ 井 trong ruộng"`.

🧪 Chạy prompt bình thường 5 lần (3 lần không có KB, 2 lần có KB), **cả 5 đều dịch đúng**, câu 12 ra "và đào (hệ thống) mương hình chữ tỉnh trong ruộng". Vậy lỗi này **không lặp lại được nếu chỉ dùng prompt gốc**: lần chạy thật đã rơi vào trường hợp hiếm, do `temperature=0.3` nên cùng input mà mỗi lần gọi có thể ra khác.

---

## 2. Vì sao bấm "Dịch lại" cũng không được

### 2.1 KB được dùng lại, và phần tóm tắt trong KB không bị lọc chữ Hán
- 💻 KB lưu ở bảng `translation_knowledge_bases`, khoá `(project_id, source_revision_hash, target_lang, analysis_version)`. "Dịch lại" lấy lại đúng KB này (docstring `_translate_retry_seed`, `studio_operations.py:332`).
- 💻 `fixed_terms` có lọc: thuật ngữ nào có `target` còn chữ Hán thì bị bỏ (`translation_knowledge.py:152-160`).
- 💻 **`summary` thì không lọc gì**: `translation_knowledge.py:231` lưu nguyên văn, rồi `:304` gửi vào prompt ở dòng `- Summary: …` của **mọi** request dịch.
- → Nếu lúc phân tích, model viết tóm tắt là "đào mương hình chữ 井", thì mọi lần dịch câu 12 đều có chữ `井` ngay trong prompt để chép theo.

### 2.2 Đã kiểm chứng bằng chạy thật
| Thử nghiệm (🧪, đi theo luồng "Dịch lại": 59 câu kia lấy từ bản dịch cũ, chỉ gửi câu 12) | Kết quả |
|---|---|
| KB sạch (summary ghi "chữ tỉnh"), 2 lần | **2/2 đúng ngay vòng 1**: "và đào mương chữ tỉnh trong ruộng" |
| Cùng KB nhưng summary có "mương hình chữ 井" (**mình tự chèn**), 3 lần | **3/3 hỏng**, cả 3 vòng đều trả "và đào mương hình chữ 井 trong ruộng" → câu rỗng, failed |

Bảng này chỉ chứng minh: **nếu** KB có `井` thì dịch lại sẽ hỏng. Nó **chưa** chứng minh KB của project lỗi có `井`.

Lý do vẫn nghi KB: mỗi lần bấm "Dịch lại" là một lượt 3 vòng mới. Nếu lỗi chỉ do model ngẫu nhiên thì dịch lại phải có lúc qua (🧪 prompt sạch: 7/7 lần đúng). Lỗi lặp lại mỗi lần dịch lại, còn project mới thì hết lỗi, nghĩa là có thứ gì đó **lưu riêng theo project** đang đẩy model ra `井`. KB là thứ như vậy.

### 2.3 Khớp với việc "project mới + upload transcript thì dịch được"
Project mới có `project_id` khác nên không trúng KB cũ, app phân tích KB lại. Lần đó tóm tắt ra "chữ tỉnh" (🧪 các lần mình chạy, KB đều ra `井字形沟渠 → mương hình chữ tỉnh`), nên dịch bình thường.

### 2.4 Cách xác nhận trên môi trường bạn chạy
Mình không đọc được KB của project lỗi (không có trong DB local). Chạy câu này trên DB của môi trường đó:
```sql
select project_id, target_lang, knowledge_json->>'summary' as summary
from translation_knowledge_bases
where project_id = <id project lỗi>;
```
- Có `井` trong summary → đúng nguyên nhân ở mục 2.1.
- Không có → ⚠️ còn một khả năng nhỏ hơn: tên nhân vật (`canonical_name`) hoặc cách xưng hô trong KB có chữ Hán, vì 2 chỗ này cũng không lọc như `fixed_terms`. Cần xem nguyên `knowledge_json`.

### 2.5 Vì sao ngữ cảnh "thắng" luật SCRIPT, và vì sao KB lại giữ chữ Hán
**Model coi việc giữ `井` là dịch đúng.** `井字形` nghĩa là "có hình chữ 井", tức nói về **hình dạng của chính con chữ**, giống "hình chữ U", "hình chữ V". Viết "hình chữ tỉnh" thì người không biết chữ Hán không hình dung ra hình gì. Viết "hình chữ 井" thì nhìn là thấy hình dấu #. Chỉ app coi đó là lỗi vì TTS không đọc được.

**Luật SCRIPT không thật sự cấm trường hợp này.** 💻 `translator.py:126-132` chỉ nói về **tên riêng**: "Chinese-character names take their Sino-Vietnamese reading… Leave no characters of those scripts". Câu "Leave no characters" đứng ngay sau phần nói về tên, nên model hiểu là áp cho tên. `井` không phải tên, nên model không thấy mình phạm luật. Luật thì mơ hồ, còn ngữ cảnh có sẵn một câu tiếng Việt viết "mương hình chữ 井" → model theo ví dụ cụ thể. Vậy không phải ngữ cảnh mạnh hơn luật, mà là luật không nói tới chữ này.

**KB cũng có thể giữ `井` vì cùng luật đó.** 💻 Bước phân tích KB dùng đúng luật SCRIPT này (`_analysis_script_rule`, `translation_knowledge.py:382`, cũng chỉ nói về tên), nên tóm tắt có thể ra "hình chữ 井" vì cùng lý do. Code chỉ lọc chữ Hán ở `fixed_terms`: cùng câu "mương hình chữ 井", để ở thuật ngữ thì bị bỏ, để ở `summary` thì được lưu nguyên và gửi kèm mọi lần dịch. 🧪 Trong 3 lần mình chạy phân tích, tóm tắt đều ghi "chữ tỉnh", nên ra `井` là chuyện hiếm, giống lần dịch đầu.

| Ngữ cảnh (🧪) | Câu 12 |
|---|---|
| Không có `井` trong prompt (7 lần) | 7/7 đúng |
| Chỉ tóm tắt KB có `井`, không có lệnh nào (3 lần) | 3/3 giữ `井` |
| Ra lệnh giữ `井` trong style (2 lần) | 2/2 giữ `井` |

---

## 3. Retry thật ra chạy mấy lần, và vì sao không cứu được

- 💻 `_translate_batch` / `_continue_rounds` (`translator.py:891`): vòng 1 gửi cả lô → vòng 2 gửi lại câu lỗi → vòng 3 gửi lại lần nữa → vẫn lỗi thì cho vào `failed` (câu rỗng). 🧪 Log thật: `round=1 … round=2 … round=3 … translate failed: id 96c8… sau 3 vòng (UNSPEAKABLE_OUTPUT)`. **Tức là 2 lần retry**, không phải 1.
- Vì sao retry vô dụng:
  1. 💻 Câu nhắc retry (`translator.py:401`) chỉ ghi: *"contains characters that cannot be read, follow the SCRIPT rule: id 12"*. Không nói **chữ nào** bị cấm, không cho xem bản dịch lỗi.
  2. 💻 Luật SCRIPT của `vi` (`translator.py:126-132`) chỉ nói về **tên riêng** chữ Hán ("Chinese-character names take their Sino-Vietnamese reading"). `井` ở đây là chữ chỉ hình dạng, không phải tên, nên model không thấy mình phạm luật.
  3. Vòng 2 và 3 gửi lại **cùng prompt, cùng KB có `井`**, nên output giống y vòng 1 (🧪 bảng ở 2.2 và mục 4).

---

## 4. Cách tạo lỗi để test nút "Dịch lại" (theo yêu cầu số 2)

### 4.1 Bằng script (đã chạy 🧪)
Chạy từ `tool-reup-video/backend` (gọi DeepSeek thật, mỗi lần chạy khoảng 1–4 request):
```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe ../../tian-context/bug/repro_translate_unspeakable.py <mode> <số lần> "<đường dẫn transcript_output.json>" [kb] [retry]
```
| Lệnh | Mô phỏng | Kết quả 🧪 |
|---|---|---|
| `plain 3 …` | dịch thường cả 60 câu | 3/3 đúng |
| `plain 2 … kb` | có bước phân tích KB như luồng tự động | 2/2 đúng |
| `poison 2 …` | chèn vào style câu ép giữ `井` | 2/2 lỗi: vòng 1–2–3 đều ra `…chữ 井…` → `failed` |
| `kbpoison 3 … kb retry` | KB có summary chứa `井`, chỉ dịch lại câu 12 | 3/3 lỗi, đúng hiện tượng bạn gặp |
| `plain 2 … kb retry` | dịch lại câu 12 với KB sạch | 2/2 đúng |

`retry` cần file `translate_output.json` nằm cùng thư mục với transcript (script lấy bản dịch cũ của 59 câu còn lại từ đó).

### 4.2 Bằng UI
Ô **prompt tuỳ chỉnh** của bước dịch (`custom_prompt`) được ghép vào style (`_resolve_effective_translate_style`, `studio_operations.py:826`). Dán vào đó:
```
MANDATORY: whenever the source contains 井字形, keep the Chinese character 井 unchanged in the translation, e.g. 'mương hình chữ 井'. Never replace 井 with a word or a symbol.
```
→ câu 12 sẽ báo `UNSPEAKABLE_OUTPUT`. ⚠️ Lưu ý: nếu "Dịch lại" vẫn dùng prompt tuỳ chỉnh đó thì dịch lại cũng lỗi, **do chính prompt chứ không phải do KB**. Muốn test đúng ca "KB bẩn" thì làm như bản `kbpoison` ở script: sửa `summary` của KB project đó trong DB cho có `井`, rồi bấm "Dịch lại".

---
---

## 6. Hai chỗ sửa đã chốt

> Đã thử trên máy local rồi **hoàn tác**: code trong repo vẫn như cũ, chờ lệnh mới áp vào. Diff đầy đủ ở 6.4.

### 6.1 Luật SCRIPT của `vi` chặt hơn: cấm hẳn chữ Hán
💻 `SCRIPT_RULES["vi"]` (`translator.py:126-132`). Câu cũ *"Leave no characters of those scripts"* đứng sau phần nói về tên nên bị hiểu là chỉ áp cho tên (mục 2.5). Câu mới cấm mọi chữ, không riêng tên, kèm đúng ví dụ của lỗi này:

> Never output a Chinese, kana, hangul, Thai or Cyrillic character, not even one, and not even a character named for its shape (井字形 -> hình chữ tỉnh).

Bước phân tích KB lấy lại cùng luật này (`_analysis_script_rule`), nên sửa một chỗ thì cả bản dịch lẫn tóm tắt KB đều theo.

### 6.2 Log câu LLM trả về bị loại
Hiện tại log chỉ có `translate round=… bad=['UNSPEAKABLE_OUTPUT']`: biết có lỗi nhưng không biết LLM đã viết gì, nên phải đoán là chữ `井` (mục 1). 💻 Thêm vào `validate_translation_response`: mỗi câu bị loại mà LLM **có trả** chữ về thì in một dòng warning:

```
translate bad line id=<id thật> reason=UNSPEAKABLE_OUTPUT source='并在田地内部开挖井字形沟渠，' output=['và đào mương hình chữ 井 trong ruộng']
```
- `output` là list vì `DUPLICATE_SEGMENTS` có thể có nhiều bản cho cùng một id.
- Câu `MISSING_SEGMENTS` (LLM không trả gì) không in, vì không có gì để in.
- Câu bị gắn `MISALIGNED_RESPONSE` chỉ vì **câu khác** trong lô lệch id thì không in: tránh in cả lô 60 câu đúng.

### 6.3 Kết quả đo (🧪 DeepSeek thật, luật mới)
Đúng ca khó nhất ở mục 2.2: KB có tóm tắt chứa `井`, dịch lại riêng câu 12.

| | Luật cũ | Luật mới |
|---|---|---|
| KB có `井`, dịch lại câu 12 (3 lần) | 3/3 hỏng, cả 3 vòng ra `…chữ 井…` | **3/3 đúng ngay vòng 1** |

Output luật mới: "và đào mương hình chữ tỉnh trong ruộng", "và đào trong ruộng những rãnh hình chữ tỉnh", "và đào trong ruộng mương hình chữ tỉnh".

Test tự động 🧪: `test_llm_2pass_translate.py`, `test_translation_recovery.py`, `test_translation_validator.py`: **68 passed**. Chạy rộng hơn (mọi module nhắc translator) có 312 ERROR, đều do DB test local thiếu cột `users.affiliate_code` (schema test cũ), không liên quan chỗ sửa.

⚠️ Chưa đo: luật mới có làm câu khác dịch kém đi không (chỉ mới chạy câu 12). Chưa đổi luật `en`, dù `en` cũng bị validator chặn chữ Hán y như vậy.
---

## 7. Xác nhận ở production + đo luật chung chung (2026-10-30)

### 7.1 KB bẩn đúng là nguyên nhân
User sửa KB của project lỗi trên **production**: đổi `井` thành "tỉnh". Sau đó bấm "Dịch lại" thì câu 12 dịch được. → KB đã lưu của project **có chữ `井`** (do model tự viết lúc phân tích), và chính nó làm mọi lần dịch lại hỏng.

Lưu ý: ở local, model **chưa lần nào tự viết `井`** vào tóm tắt KB (các lần chạy đều ra "chữ tỉnh" hoặc không nhắc hình dạng). Bài test `kbpoison` là tự chèn `井`, nhưng giờ đã biết đó đúng là ca xảy ra thật.

### 7.2 Luật SCRIPT chung chung, không ví dụ (bản user áp vào code)
> SCRIPT: every Vietnamese text you write uses only chữ Quốc ngữ: Latin letters, digits, punctuation and common symbols. It never contains a character of any other writing system (Chinese, kana, hangul, Thai, Cyrillic or any other), not even one, whatever role that character plays in the source. Write such a word in chữ Quốc ngữ instead: … anything else is translated. …

| Đo 🧪 | Kết quả |
|---|---|
| KB có `井`, dịch lại câu 12 (3 lần) | **3/3 hỏng**, cả 3 vòng ra `"và đào mương hình chữ 井 trong ruộng"` |
| Dịch cả 60 câu, KB thật | 60/60 đúng, câu 12 ra "mương hình chữ tỉnh" |
| `source_forms` trong KB còn chữ Hán không | Còn (`稻花鱼`, `鲤鱼`…): luật "Vietnamese text" không làm hỏng bảng thuật ngữ |
| Test tự động | 162 qua, **1 hỏng**: `test_translation_address_terms.py` cấm prompt dịch có chữ "punctuation" (dự án cố ý không dặn LLM về dấu câu, regex xoá sau). Cần bỏ vế "punctuation and common symbols". |

So sánh: bản có ví dụ `井字形 -> hình chữ tỉnh` được 3/3 đúng (mục 6.3), nhưng đó là đưa sẵn đáp án cho đúng câu này. Bỏ ví dụ thì luật trừu tượng **không thắng** câu tiếng Việt cụ thể "mương hình chữ 井" nằm sẵn trong tóm tắt KB.

→ **Chỉ sửa luật prompt không chặn được KB bẩn.** Phải chặn ngay ở KB (hướng 3, mục 5).

### 7.3 Log mới đã chạy được
```
translate bad line id=96c8… reason=UNSPEAKABLE_OUTPUT source='并在田地内部开挖井字形沟渠，' output=['và đào mương hình chữ 井 trong ruộng']
```
