# CI03: Backend: `analyze_transcript()` ra KB

> Spec: §8.1–§8.3, §9, §26, §27.1–§27.2, §28. Phụ thuộc: CI02. Size: M.

**Làm gì:** thêm `analyze_transcript(segments, target_lang, ) -> dict | None` vào `translation_knowledge.py`: gửi segment kèm id, nhận JSON, chạy validator của CI02.

**Đạt được gì:** từ transcript ra KB có cấu trúc (tóm tắt, nhân vật, quan hệ, cặp xưng hô, thuật ngữ cố định), đủ để thay `extract_global_context`. Lỗi thì trả `None`, không bao giờ trả KB rỗng như thể thành công.

## Checklist

### Input / gọi model
- [ ] User message là JSON `{"target_language", "segments": [{"id", "text"}]}` (§8.2), không dùng `"\n".join(texts)` nữa.
- [ ] `json_mode=True`, `temperature=0` (glossary là bảng tra, cần ổn định giữa các lần chạy, như hiện nay).
- [ ] Transcript dài: 1 call, **không** có `segment_semantics` (D4 = c). Spike CI01: 1014 câu không bị cắt (22k token vào, ~1–2k ra) nhưng 1/2 lần JSON hỏng ở `contextual_terms` → trả `None` như đã nêu, caller dịch tiếp không KB; cân nhắc thử lại 1 lần khi JSON hỏng (hỏi user).

### Prompt
- [ ] Tiếng Anh, đặt thẳng trong hàm, sát lề trái (giống prompt dịch hiện tại, để log Gemini không hiện thành khối code).
- [ ] Nguyên tắc §9: 1–4, 6–7, 12–15 (không đoán; `unknown` hơn sai; không đưa danh từ thường vào fixed; quan hệ có chiều; cặp xưng hô có speaker + addressee; gộp alias cùng người; id nhân vật ổn định).
- [ ] Giữ các luật đã đo của prompt extract hiện tại (`translator.py:149–172`):
  - đọc âm ("am") cho tên phiên âm;
  - chữ ASR viết sai của cùng một từ → cùng target;
  - 他/她 trong transcript có thể sai, không dùng để đoán giới tính;
  - mỗi mục một dạng, không "hoặc", không "/".
- [ ] Danh xưng cố định (老大 → đại ca) vẫn vào `fixed_terms` với kind `title` (giữ P04b). Role-title không rõ giới tính (老板, 老师) chỉ vào khi luôn chỉ cùng một người đã biết giới tính (luật 5 hiện tại).
- [ ] `summary`, `self_form`, `address_form`, `target` viết bằng ngôn ngữ đích.
- [ ] **Không nhận style** (D1 = a: KB không phụ thuộc style, đổi style không phân tích lại). Prompt analyzer không có mục `TRANSLATION STYLE`; `self_form` / `address_form` chọn theo giới tính, tuổi, quan hệ, không theo giọng. Việc bước dịch chọn từ ngữ theo style khi KB đã chốt một cách gọi cần xử lý ở CI05 (xem Cần chốt trong README).

### Lỗi và log
- [ ] Lỗi provider → log warning `translation.knowledge.analysis_failed`, trả `None` (§27.1).
- [ ] JSON hỏng hoặc validator trả `None` → `None` (§27.2).
- [ ] Thành công → log `translation.knowledge.analysis_completed` kèm số nhân vật / cặp xưng hô / fixed term và thời gian.
- [ ] Không log transcript hay cả KB (§26, §28).

## Không làm
- Chưa nối vào `translate_segments` (CI05) hay Studio (CI06).
- Chưa có `contextual_terms`, `segment_semantics`.

## Test (thêm vào `tests/test_translation_knowledge.py`)
- [ ] User message chứa id của từng segment.
- [ ] Gọi với `json_mode=True`, `temperature=0`.
- [ ] Lỗi provider → `None`; JSON hỏng → `None`; transcript rỗng → `None`, không gọi model.
- [ ] Response có phần sai → trả phần hợp lệ.

## Đo
- [ ] `do-luong/run_analyzer.py` trên 5 transcript × 2 lần, so với spike CI01.

## Nghiệm thu
- [ ] pytest pass.
- [ ] `daitunhanxung`: chủ quán nữ, chồng nam, shipper nam ở cả 2 lần; `fixed_terms` không có 老板 / 老师.
- [ ] Project 52: trả KB hợp lệ, không bị cắt; ghi thời gian vào mục Kết quả.

## Verify
```bash
cd backend && POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q tests/test_translation_knowledge.py
```

## Kết quả
_(chưa làm)_
