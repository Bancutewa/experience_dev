# CI03: Backend: `analyze_transcript()` ra KB

> Spec: §8.1–§8.3, §9, §26, §27.1–§27.2, §28. Phụ thuộc: CI02. Size: M.

**Làm gì:** thêm `analyze_transcript(segments, target_lang, ) -> dict | None` vào `translation_knowledge.py`: gửi segment kèm id, nhận JSON, chạy validator của CI02.

**Đạt được gì:** từ transcript ra KB có cấu trúc (tóm tắt, nhân vật, quan hệ, cặp xưng hô, thuật ngữ cố định), đủ để thay `extract_global_context`. Lỗi thì trả `None`, không bao giờ trả KB rỗng như thể thành công.

## Checklist

### Input / gọi model
- [x] User message là JSON `{"target_language", "segments": [{"id", "text"}]}` (§8.2), không dùng `"\n".join(texts)` nữa.
- [x] `json_mode=True`, `temperature=0` (glossary là bảng tra, cần ổn định giữa các lần chạy, như hiện nay).
- [x] Transcript dài: 1 call, **không** có `segment_semantics` (D4 = c). Spike CI01: 1014 câu không bị cắt (22k token vào, ~1–2k ra) nhưng 1/2 lần JSON hỏng ở `contextual_terms` → trả `None` như đã nêu, caller dịch tiếp không KB; cân nhắc thử lại 1 lần khi JSON hỏng (hỏi user).

### Prompt
- [x] Tiếng Anh, đặt thẳng trong hàm, sát lề trái (giống prompt dịch hiện tại, để log Gemini không hiện thành khối code).
- [x] Nguyên tắc §9: 1–4, 6–7, 12–15 (không đoán; `unknown` hơn sai; không đưa danh từ thường vào fixed; quan hệ có chiều; cặp xưng hô có speaker + addressee; gộp alias cùng người; id nhân vật ổn định).
- [x] Giữ các luật đã đo của prompt extract hiện tại (`translator.py:149–172`):
  - đọc âm ("am") cho tên phiên âm;
  - chữ ASR viết sai của cùng một từ → cùng target;
  - 他/她 trong transcript có thể sai, không dùng để đoán giới tính;
  - mỗi mục một dạng, không "hoặc", không "/".
- [x] Danh xưng cố định (老大 → đại ca) vẫn vào `fixed_terms` với kind `title` (giữ P04b). Role-title không rõ giới tính (老板, 老师) chỉ vào khi luôn chỉ cùng một người đã biết giới tính (luật 5 hiện tại).
- [x] `summary`, `self_form`, `address_form`, `target` viết bằng ngôn ngữ đích.
- [x] **Không nhận style** (D1 = a: KB không phụ thuộc style, đổi style không phân tích lại). Prompt analyzer không có mục `TRANSLATION STYLE`; `self_form` / `address_form` chọn theo giới tính, tuổi, quan hệ, không theo giọng. Việc bước dịch chọn từ ngữ theo style khi KB đã chốt một cách gọi cần xử lý ở CI05 (xem Cần chốt trong README).

### Lỗi và log
- [x] Lỗi provider → log warning `translation.knowledge.analysis_failed`, trả `None` (§27.1).
- [x] JSON hỏng hoặc validator trả `None` → `None` (§27.2).
- [x] Thành công → log `translation.knowledge.analysis_completed` kèm số nhân vật / cặp xưng hô / fixed term và thời gian.
- [x] Không log transcript hay cả KB (§26, §28).

## Không làm
- Chưa nối vào `translate_segments` (CI05) hay Studio (CI06).
- Chưa có `contextual_terms`, `segment_semantics`.

## Test (thêm vào `tests/test_translation_knowledge.py`)
- [x] User message chứa id của từng segment.
- [x] Gọi với `json_mode=True`, `temperature=0`.
- [x] Lỗi provider → `None`; JSON hỏng → `None`; transcript rỗng → `None`, không gọi model.
- [x] Response có phần sai → trả phần hợp lệ.

## Đo
- [x] `do-luong/run_analyzer.py`: chạy rút gọn theo yêu cầu user, 3 video × 1 lần (daitunhanxung, p54, p52) thay vì 5 × 2. Kết quả trong `do-luong/kb_out/`.

## Nghiệm thu
- [x] pytest pass.
- [ ] `daitunhanxung`: chủ quán nữ, chồng nam, shipper nam; `fixed_terms` không có 老板 / 老师. **KHÔNG ĐẠT** (xem Kết quả đo): 老板 gán cho người chồng (nam) và nằm trong `fixed_terms`.
- [x] Project 52: trả KB hợp lệ, không bị cắt (1014 câu, 6,5 giây). Chất lượng còn vấn đề, xem Kết quả đo.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py
```

## Kết quả
**Code + test xong 2026-10-07. ⏸ Chưa đo bằng LLM thật** (user: chỉ chạy khi được yêu cầu). Chưa commit.

- Sửa: `backend/app/pipeline/translation_knowledge.py` (thêm `build_analysis_messages`, `analyze_transcript`), `backend/tests/test_translation_knowledge.py` (thêm 8 test, tổng 24 pass, LLM giả).
- `analyze_transcript(segments, target_lang)`: bỏ câu rỗng (không còn câu → `None`, không gọi model); 1 call `json_mode`, `temperature=0`, `max_tokens=16000` (mặc định 4000 là sát với transcript dài); lỗi provider / JSON hỏng / không còn gì hợp lệ → `None` + log `analysis_failed`; thành công log `analysis_completed` (chỉ số lượng, không chép transcript / KB).
- Prompt: không có style và không có `segment_semantics`. Giữ luật đã đo của prompt cũ (đọc âm `am`, biến thể ASR cùng một target, 他/她 không dùng đoán giới tính, một dạng mỗi trường). Thêm: tên người ở `fixed_terms` dùng đúng `canonical_name`. Trường `am` bị validator bỏ (không lưu vào KB).
- Không `MIN_KB_SEGMENTS` trong hàm này: caller (CI06) kiểm.
- JSON hỏng (p52 lần 2 ở spike) hiện trả `None`, chưa thử lại. Hỏi user ở CI06 nếu muốn thử lại 1 lần.
- Script đo đã viết, **chưa chạy**: `do-luong/run_analyzer.py <transcript> <tag>` (1 call / lần; 5 transcript × 2 lần = 10 call).


## Kết quả đo thật (2026-10-07, 3 call, mỗi video 1 lần)

| Video | Câu | Giây | Nhân vật | Quan hệ | Cặp xưng hô | Thuật ngữ cố định |
|---|---|---|---|---|---|---|
| daitunhanxung | 107 | 4.2 | 3 | 2 | 3 | 2 |
| p54 (street food, mới) | 263 | 3.8 | 3 | 2 | 2 | 3 |
| p52 Hell key | 1014 | 6.5 | 6 | 3 | 1 | 0 |

**Tốt:** p54 để chủ quán nướng `unknown` (độ tin cậy 0.5) thay vì đoán, gọi đúng chị cho bà chủ quán thạch, bắt đúng 3 địa danh (Tây Xương, Cam Lạc, đường Mã Đạo). p52 gộp 6–12 cách viết sai của mỗi tên về một nhân vật, không bị cắt.

**Vấn đề (chưa sửa, chờ user quyết):**
1. **daitunhanxung: vẫn sai như spike.** 老板 gán cho người chồng (nam), trong khi chủ quán là nữ. Và 老板 nằm trong `fixed_terms` ("chủ quán", kind title), trái ý luật 6 của prompt. Nhiều khả năng do chưa có `contextual_terms` (CI09): model không có chỗ khác để đặt 老板.
2. **p52: chữ Hán lọt vào `summary`** ("nữ sinh Tr徐 Minh Thái"). Validator chưa kiểm `summary` (chỉ kiểm cách gọi và thuật ngữ). Dễ sửa: bỏ chữ hệ khác khỏi `summary` như `tone_and_pronouns` cũ đã làm.
3. **p52: tên không ổn định giữa các lần** ("Từ Minh Thái" ở spike, "Trường Minh Thái" lần này; "Giai Giai Các" / "Giai Giai Khắc"). `fixed_terms` p52 ra rỗng lần này (spike có Lucifer, Seoul); không rõ do model hay do validator, vì chưa lưu JSON thô.
4. **p52: `source_names` của một nhân vật có tên không liên quan** (`萨比乌斯`, `战尔玉龙` nằm trong "Trường Minh Thái"): gộp nhầm.
