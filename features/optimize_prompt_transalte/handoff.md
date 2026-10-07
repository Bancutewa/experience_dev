
Handoff: tối ưu prompt dịch lồng tiếng (session fb3123ee-860f-4285-a1fe-7b4d31363d94)

Repo / nhánh: tool-reup-video, nhánh optimize-prompt-translate, chỉ có ở local, chưa push.
- Đã commit: d3d3135a fix(translate): rewrite translate prompts in English, strip punctuation in backend (15 file).
- Chưa commit: bỏ dòng thử nghiệm 1. Line alignment khỏi PRIORITY (translator.py và test_translation_address_terms.py). Message gợi ý: fix(translate): drop experimental line-alignment priority.
- Tài liệu research: tian-context/features/optimize_prompt_transalte/research_optimize_prompt.md, gồm bảng P1–P8 và phụ lục hội thoại ChatGPT.

Đã làm (đều ở backend, luồng Studio)

- Prompt dịch build_translation_messages:
  - Viết bằng tiếng Anh, đặt thẳng trong hàm, sát lề trái (để log Gemini không hiện thành khối code), không ví dụ gắn cặp ngôn ngữ.
  - Luật 1: dịch từng dòng theo thứ tự, cấm gộp/chuyển chữ giữa các id, kèm câu ví dụ trung lập "verb ở dòng cuối thì dịch ở dòng cuối".
  - Luật 2: chỉ cấm thêm thông tin; tiểu từ dùng khi tái hiện ngữ khí câu gốc.
  - Luật 7: chữ Whisper nghe sai thì dịch theo âm + ngữ cảnh, không phá luật 1.
  - PRIORITY 5 mục (Correct meaning → … → Brevity); JSON/id là luật bắt buộc nằm ngoài danh sách.
  - Bỏ luật cấm dấu . , (nó làm model bỏ nhầm dấu thanh).

❯ oke tóm tắt lại toàn bộ cuộc trò chuyện để sang session khác. đang chạy session claude --resume fb3123ee-860f-4285-a1fe-7b4d31363d94
⧉ Selected 1 lines from ..\..\tian-context\features\optimize_prompt_transalte\research_optimize_prompt.md in Antigravity IDE

Bản tóm tắt để dán sang session mới:

---

Handoff: tối ưu prompt dịch lồng tiếng (session fb3123ee-860f-4285-a1fe-7b4d31363d94)

Repo / nhánh: tool-reup-video, nhánh optimize-prompt-translate, chỉ có ở local, chưa push.
- Đã commit: d3d3135a fix(translate): rewrite translate prompts in English, strip punctuation in backend (15 file).
- Chưa commit: bỏ dòng thử nghiệm 1. Line alignment khỏi PRIORITY (translator.py và test_translation_address_terms.py). Message gợi ý: fix(translate): drop experimental line-alignment priority.
- Tài liệu research: tian-context/features/optimize_prompt_transalt, gồm bảng P1–P8 và phụ lục hội thoại ChatGPT.

Đã làm (đều ở backend, luồng Studio)

- Prompt dịch build_translation_messages:
  - Viết bằng tiếng Anh, đặt thẳng trong hàm, sát lề trái (để log Gemini không hiện thành khối code), không ví dụ gắn cặp ngôn ngữ.
  - Luật 1: dịch từng dòng theo thứ tự, cấm gộp/chuyển chữ giữa các"verb ở dòng cuối thì dịch ở dòng cuối".
  - Luật 2: chỉ cấm thêm thông tin; tiểu từ dùng khi tái hiện ngữ khí câu gốc.
  - Luật 7: chữ Whisper nghe sai thì dịch theo âm + ngữ cảnh, không phá luật 1.
  - PRIORITY 5 mục (Correct meaning → … → Brevity); JSON/id là luật.
  - Bỏ luật cấm dấu . , (nó làm model bỏ nhầm dấu thanh).
- strip_pause_punct: backend xoá . , … (giữ dấu giữa hai chữ số) trong validate_translation_response và trong kết quả rút gọn (studio_shorten).
- extract_global_context: prompt tiếng Anh; tone_and_pronouns có nhãn Characters: / Address:; lọc chữ hệ khác khỏi tone khi đích là chữ Latin.
- SCRIPT_RULES: tiếng Anh, bỏ câu "viết đủ dấu thanh" và ví dụ phiê
- shorten_segments và _RETRY_HINTS: chuyển sang tiếng Anh.
- translate_styles.py: 11 preset sang tiếng Anh, viết trung lập ngô easy-to-say lines that keep the full meaning…").DEFAULT_TRANSLATE_STYLE lấy từ preset concise. Bỏ preset capcut (BE + FE translatePresets.ts + i18n).

Vấn đề còn mở: lệch id

- Hiện tượng: câu tiếng Trung bị Whisper chia nhiều dòng mà động từ2, [366]–[368] …距离 / …等等 / 进行了试验). Model kéo động từ lêndòng đầu, các dòng sau dồn lên một nhịp, lệch 48–93 câu. Validator không bắt được vì vẫn đủ id.
- Số đo trên project 52 (Gemini gemini-3.5-flash-lite, reasoning_effort: low), chấm NONE / LOCAL / CHAIN:

┌──────────────────────────────────────────────────┬─────────────────────────────────────────────────────────────────────┐
│                       Bản                        │                                        │
├──────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ Prompt production cũ (VI)                        │ CHAIN 2/3 (prom là may)                │
├──────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ Bản hiện tại (câu ví dụ, không priority)         │ CHAIN khoảng 1                         │
├──────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ + "Line alignment" lên đầu PRIORITY              │ Kém hơn → đã bỏ                                                     │
├──────────────────────────────────────────────────┼────────────────────────────────────────┤
│ + khối HARD SEGMENT BOUNDARY (gợi ý của ChatGPT) │ 11 lượt: NONE 7 / LOCAL 3 / CHAIN 1, không hơn → đã bỏ              │
├──────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ Bỏ luật đoán Whisper (bản trước đó)              │ Giảm lệch ở prhành luật 7 ngắn         │
├──────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ reasoning_effort: medium                         │ CHAIN 0/2, chậm hơn (1014 câu khoảng 1 phút 30 giây); chưa đổi code │
└──────────────────────────────────────────────────┴────────────────────────────────────────┘

- Kết luận: chỉ sửa prompt thì không đưa được lệch id về 0. Còn 2 hướng chưa làm:
  a. Đổi _LOW_REASONING_EXTRA_BODY trong llm/gemini.py sang medium (cần đo thêm).
  b. Output thêm src (chép câu gốc) và validator so khớp. User từng dừng hướng này vì phức tạp.

Lỗi đã biết khác (chưa sửa)

- Gộp ý ở 2 câu cạnh nhau: project 44 [64]/[65] chuyển "mà tôi từng ăn" sang câu sau. Lỗi nhỏ, có ở mọi bản prompt.
- Glossary đọc sai âm: ví dụ 柳能涵 ra "Vĩnh/Lưu Năng Hàn" (đúng ph
- Bỏ luật đoán Whisper làm một số câu dịch theo chữ: ví dụ 金线 ra "màu vàng kim" thay vì "xuất hiện".

Công cụ đo (trong scratchpad của session cũ)

- style_run.py <project> concise <tag>: dịch thật, ghi ab_out/<project>_style_concise<tag>.json.
- grade52.py <tag…>: chấm NONE/LOCAL/CHAIN, lấy chuẩn là C:\Users\t.json (bản production đúng thứ tự).
- Project dùng để đo: 44 (quán ăn, 105 câu), 48 (Shin-chan, 88), 46 (tu tiên, 512), 52 (Hell key, 1014).
- Test: POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test, nhóm tests/test_translat*.py, test_llm_2pass_translate.py, test_studio_shorten*.py, test_duration_adapter.py, test_studio_operations.py, test_studio_automation.py.

Quyết định / memory đã ghi

- Luồng Localization cũ (projects_localization, translation_review/r, nodes/tts/adaptive) không dùng nữa: không sửa, không nhắc.
- Lỗi hành vi LLM: siết prompt trước, không tự thêm field schema hay validator.
- Không tự commit; commit message không có Co-Authored-By.