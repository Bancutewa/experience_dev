# Tasks: Character Intelligence / Translation Knowledge Base

> Spec: [`4kstudio-character-intelligence-translation-spec.md`](4kstudio-character-intelligence-translation-spec.md).
> Repo `tool-reup-video`, nhánh hiện tại `optimize-prompt-translate` (HEAD `465885a2`, chỉ có ở local, chưa push). Số dòng tham chiếu trong các task tính theo commit này.
> **Không commit**: làm xong mỗi task thì dừng, user đọc diff rồi tự commit.
> **Chỉ backend.** Spec không có việc FE (không UI sửa nhân vật, không chọn voice).
> Liên quan: [nghiên cứu xưng hô theo nhân vật](../../translation-engine-v2/nghien-cuu-xung-ho-theo-nhan-vat.md), [P04b chốt xưng hô](../../translation-engine-v2/P04b-be-chot-xung-ho.md), [handoff prompt dịch](../handoff.md).

## Vấn đề

Global context hiện tại (`extract_global_context`, `translator.py:133`) gồm:
- `summary`: đoạn văn;
- `glossary`: mỗi mục **một** bản dịch cố định (`src → target`);
- `tone_and_pronouns`: đoạn văn có nhãn `Characters:` và `Address:` (cặp xưng hô viết bằng chữ, không lọc theo batch, không kiểm được bằng code).

Video chỉ 1 batch thì bỏ hẳn bước này (`translator.py:609`).

Ca lỗi thật đã có: video `daitunhanxung.mp4` (99 câu, xem bài nghiên cứu ở trên):

| Câu | Gốc | Bản dịch | Đúng ra |
|---|---|---|---|
| #1, #27 | 老板 | ông chủ | chị chủ / bà chủ |
| #8 (chủ quán nói với shipper) | 我这有份菜 你拿去吃 | **anh** có đĩa… | **chị** có đĩa… |
| #15 | 我给他了 | anh đưa cho **cô ấy** | em đưa cho **cậu ấy** |
| #49–54, #68 | 卖给她 / 她一个外卖员 | cô ấy | cậu ấy (shipper nam) |

Bài nghiên cứu cũng cho thấy: biết "nhân vật là ai" sửa được một phần; phần còn lại nằm ở "**câu nào ai nói, nói với ai**".

## Tiến độ

Ký hiệu: ⬜ chưa làm · 🔄 đang làm · ✅ xong · ⏸ chờ user · ⏭ bỏ

| Task | Giai đoạn | Spec | Làm gì | Phụ thuộc | Size | Nghiệm thu chính | Trạng thái |
|---|---|---|---|---|---|---|---|
| [CI00](CI00-chuan-bi.md) | A. Chuẩn bị | — | Nhánh, baseline test, gom bộ đo, số đo trước khi sửa | — | S | `do-luong/baseline.md` có số | ✅ |
| [CI01](CI01-spike-analyzer.md) | A. Chuẩn bị | §8, §9, §17 | Script nháp chạy analyzer đủ trường trên 5 transcript | CI00 | M | `do-luong/spike.md` + D4 chốt (c) | ✅ |
| [CI02](CI02-be-kb-schema-validator.md) | B. Nền KB | §6.1–6.5, §30.1 | Module KB: hằng version/ngưỡng + validator dữ liệu | CI01 | M | pytest validator | ✅ |
| [CI03](CI03-be-analyzer.md) | B. Nền KB | §8, §9, §27 | `analyze_transcript()` ra KB (nhân vật, quan hệ, cặp xưng hô, thuật ngữ cố định) | CI02 | M | pytest + đo daitunhanxung | 🔄 chưa đo thật |
| [CI04](CI04-be-kb-storage.md) | B. Nền KB | §7, §14.2 | Bảng `translation_knowledge_bases` + migration + load/save | CI00 | M | pytest + migration | ✅ |
| [CI05](CI05-be-translator-nhan-kb.md) | B. Nền KB | §11, §12.1–12.2, §20, §29 | `translate_segments(knowledge=...)`: lọc theo batch, render vào prompt | CI02, D2 | M | pytest prompt | 🔄 chưa đo thật |
| [CI06](CI06-be-studio-noi-kb.md) | B. Nền KB | §16, §21, §22, §26, §27 | Studio: load/phân tích/lưu KB, dùng lại khi dịch lại/retry/resume | CI03, CI04, CI05 | L | pytest + bấm Dịch thật 2 lần | ⬜ |
| [CI07](CI07-be-rut-gon-dung-kb.md) | B. Nền KB | §22–23 | Rút gọn câu lồng tiếng lấy tên/xưng hô từ KB | CI06, D2 | S | pytest + bấm rút gọn thật | ⬜ |
| [CI08](CI08-nghiem-thu-giai-doan-b.md) | B. Nền KB | §31 | Đo lại toàn bộ, full suite, dừng chờ user | CI02–CI07 | S | bảng so baseline | ⬜ |
| [CI09](CI09-be-thuat-ngu-ngu-canh.md) | C. Thuật ngữ ngữ cảnh | §6.6, §12.3 | `contextual_terms` (老板, 老师…) không khóa một bản dịch | CI08 | M | 老板 → chị/bà chủ trên daitunhanxung | ⬜ |
| [CI10](CI10-be-analyzer-tung-cau.md) | D. Từng câu | §6.7, §10 | Analyzer trả ai nói / nói với ai / nhắc tới ai cho từng câu | CI09 | L | đo độ đúng theo confidence | ⬜ |
| [CI11](CI11-be-translator-tung-cau.md) | D. Từng câu | §11.2, §12.2, §24 | Batch nhận speaker/addressee từng câu; lọc nhân vật theo câu | CI10 | M | xưng hô tốt hơn CI08, lệch id không tệ hơn | ⬜ |
| [CI12](CI12-be-semantic-validator.md) | E. Validator | §13 | 3 mã lỗi ngữ nghĩa, câu vi phạm vào retry hiện có | CI11, D5 | M | pytest §30.4 + tỉ lệ báo sai | ⬜ |
| [CI13](CI13-be-bo-duong-cu.md) | F. Dọn | §23, §33.12 | Bỏ `extract_global_context` / `tone_and_pronouns` | CI07, D2 | S | grep sạch + pytest | ⏭ gộp vào CI05–CI07 (D2) |
| [CI14](CI14-nghiem-thu-cuoi.md) | F. Dọn | §31 | Nghiệm thu 15 tiêu chí của spec, dừng cho user review | tất cả | S | checklist §31 | ⬜ |

Thứ tự: CI00 → CI01 → (CI02 → CI03) song song CI04 → CI05 → CI06 → CI07 → **CI08 ⏸** → CI09 → CI10 → CI11 → CI12 → CI14. (CI13 gộp vào CI05–CI07.)

Cổng dừng (⏸): sau mỗi cổng user xem số đo rồi mới quyết làm tiếp.
- ~~Sau CI01: chọn cách làm phần "từng câu" (D4).~~ Đã chốt (b) (2026-10-07): vẫn làm CI10, CI11 để user test rồi phản hồi.
- **Sau CI08:** KB có làm xưng hô tốt hơn mà không làm lệch id nặng hơn không. Không đạt thì dừng ở đây.
- **Sau CI11:** còn vi phạm đáng kể thì mới làm validator (CI12).

## Khác với spec (và lý do)

1. **Thêm CI00, CI01 đo trước.** Handoff ghi lệch id vẫn đang mở và chỉ sửa prompt chưa đưa về 0; KB thêm nội dung vào prompt nên cần mốc để so. Spec §17 nói phân tích cả transcript trong 1 call "nếu token budget cho phép", nên CI01 kiểm điều đó trên project 52 (1014 câu).
2. **`address_rules` và `relationships` làm ngay ở giai đoạn B** (spec để Phase 2). Global context hiện tại đã có cặp xưng hô (`Address:`). Nếu giai đoạn đầu thay global context bằng KB chỉ có nhân vật + thuật ngữ thì xưng hô sẽ tụt cho tới Phase 2.
3. **Danh xưng cố định (老大 → đại ca) vẫn nằm trong `fixed_terms`** (kind `title`, spec §6.5 có loại này), giữ hành vi P04b. Chỉ role-title phụ thuộc người được nhắc (老板, 老师) mới sang `contextual_terms` (CI09).
4. **CI05 chưa lọc nhân vật theo batch, chỉ lọc thuật ngữ.** Người nói hiếm khi gọi tên mình, nên lọc nhân vật theo "tên có trong batch" sẽ bỏ mất người đang nói. Nhân vật + cặp xưng hô thường chỉ vài dòng nên gửi đủ; CI11 mới lọc theo dữ liệu từng câu.
5. **Validator §13 dời ra sau phần "từng câu".** `ADDRESS_RULE_VIOLATION` và `CONTEXTUAL_TERM_VIOLATION` cần biết câu đó ai nói với ai / nhắc tới ai (§13.2, §13.3), dữ liệu này không còn (bỏ CI10), và spike CI01 cho thấy chỉ đọc chữ thì sai ~50% người nói.
6. **Phase 5 (TTS theo nhân vật) không có task.** Không có `speaker_character_id` trong segment (đi cùng dữ liệu từng câu, đã bỏ).

## Cần chốt

| # | Câu hỏi | Chốt trước | Đề xuất |
|---|---|---|---|
| D1 | Style dịch có nằm trong khóa KB không? | CI02 | **Đã chốt: (a) không.** Đổi style không phân tích lại nhân vật |
| D2 | Giữ đường cũ `global_context` song song (spec §23) hay bỏ ngay? | CI05 | **Đã chốt: bỏ ngay (2026-10-07).** CI13 gộp vào CI05–CI07 |
| D3 | Làm trên nhánh nào? | CI00 | **Đã chốt: tiếp tục `optimize-prompt-translate`** |
| D4 | Phần "từng câu" làm thế nào? | sau CI01 | **Đã chốt (đổi ý ngày 2026-10-07): vẫn làm CI10, CI11.** Số đo CI01 cảnh báo (dữ liệu không ổn định, confidence luôn 0.9, sai khoảng một nửa); user muốn có bản để test thật rồi phản hồi. Cách gọi (1 call / chia đoạn) chọn ở CI10 theo số đo |
| D5 | Câu vẫn vi phạm ngữ nghĩa sau vòng 3 thì sao? | CI12 | Giữ bản dịch, chỉ log |

### D1: style và khóa KB (đã chốt (a), 2026-10-07)

Hệ quả của (a): analyzer **không nhận style** (CI03), nên cách gọi nó chốt (vd "chị / em") là trung tính. Bước dịch vẫn nhận style. Nếu style cổ trang muốn "đại tỉ" mà KB đã chốt "chị" thì prompt dịch phải nói rõ ai thắng; đề xuất cho style quyết từ ngữ, KB quyết **ai gọi ai**. Chốt khi làm CI05.

Spec mâu thuẫn: §7.1 không đưa style vào khóa (đổi style không phân tích lại), nhưng §15 cho analyzer chọn cách xưng hô "theo style hiện tại". `extract_global_context` hiện cũng nhận style vì lý do này (docstring `translator.py:138`, P04b: không biết style thì glossary và style kéo về hai phía).

| Phương án | Hệ quả |
|---|---|
| (a) Đúng spec: không có style trong khóa | Đổi cổ trang → hiện đại vẫn ra "đại tỉ" của lần phân tích đầu. |
| **(b) Thêm `translate_style_hash` vào khóa** | Đổi style = phân tích lại (1 call, như hôm nay vốn trích lại mỗi lần dịch). Tiêu chí §31.7 bỏ. Đơn giản nhất. |
| (c) Tách ngay phần hiểu nội dung và phần chọn chữ (§15 "lâu dài") | Analyzer chỉ trả quan hệ (`older_sister`…), bước dịch chọn chữ theo style. Mất `address_form` cố định nên validator xưng hô (CI12) không còn chuỗi để so. Phức tạp nhất. |

### D2: giữ hay bỏ đường cũ `global_context`

Spec §23 giữ song song: có KB thì dùng KB, không thì dùng `extract_global_context` cũ, ổn định rồi mới bỏ.

| Hệ quả | Giữ song song (spec) | **Bỏ ngay** |
|---|---|---|
| Analyzer lỗi | Dịch với global context cũ | Dịch không context (như video 1 batch hôm nay) |
| Prompt context phải duy trì | 2 (extract cũ + analyzer) | 1 |
| Rút gọn câu (`studio_shorten`, `duration_adapter`) | Đọc cả 2 dạng | Chỉ đọc KB |
| Project đã dịch trước khi lên bản mới, bấm rút gọn | Dùng `global_context` cũ trong output | Không có context cho tới khi dịch lại |
| Retry P08 trên bản dịch cũ | Dùng `global_context` cũ | Phân tích KB mới (1 call); xưng hô có thể khác các câu đã dịch |
| Checkpoint đang dở lúc deploy | Resume với context cũ | Phân tích KB mới, câu đã dịch giữ nguyên |
| Caller cũ không truyền KB (`project_orchestrator.py:388`, localization cũ) | Vẫn có global context | Dịch không context (luồng localization cũ đã không dùng) |
| Cột `translation_checkpoints.global_context` | Giữ | Bỏ hoặc để trống (CI13 hỏi) |

Chọn "bỏ ngay" thì CI13 gộp vào CI05–CI07.

## Giữ nguyên từ spec / V2 (không bàn lại)

- Contract `{id, text}`, validator hiện có, retry 3 vòng cố định, không fallback `translate_one()` trong luồng batch (§34).
- Checkpoint giữ vai trò cũ; KB là bảng riêng, dịch xong xoá checkpoint, **giữ KB** (§4.5, §14).
- Translator không đọc DB; `studio_operations.py` lo load/lưu (§20). LLM chạy ngoài DB transaction (§21).
- Không đủ bằng chứng thì `unknown` / `null`, không ép gán 100% câu (§4.3, §10.4).
- Không đưa cả KB vào mọi request (§4.4).
- Ngưỡng độ tin cậy: **3 mức** (user chốt 2026-10-07): từ `0.85` bắt buộc / từ `0.60` tới dưới `0.85` gợi ý / dưới `0.60` bỏ. Hằng số `HARD_CONFIDENCE`, `SOFT_CONFIDENCE` đặt ở một chỗ (§6.4, CI02). Lưu ý CI01: model luôn chấm ~0.9 nên gần như mọi mục vào mức "bắt buộc"; kiểm lại ở CI03 / CI08 trên số đo thật.
- `MIN_KB_SEGMENTS = 5` (§8.1).
- Billing không đổi. Thêm 1 call phân tích cho video ngắn là chi phí nội bộ.

## Bộ đo

Folder `do-luong/` (chưa có, tạo ở CI00). Script đo và kết quả để ở đây, không để trong scratchpad nữa (lần trước `grade52.py`, `style_run.py` suýt mất theo session cũ).

Tập transcript đo: `daitunhanxung` (99 câu, có đáp án xưng hô), project 44 (quán ăn, 105), 48 (Shin-chan, 88), 46 (tu tiên, 512), 52 (Hell key, 1014). Provider local: Gemini `gemini-3.5-flash-lite`, `reasoning_effort: low`.

## Chạy test BE trên máy này

```bash
cd backend
POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" \
  .venv/Scripts/python -m pytest -q -p no:cacheprovider \
  tests/test_translation_knowledge.py tests/test_translation_knowledge_storage.py \
  tests/test_llm_2pass_translate.py tests/test_translation_address_terms.py \
  tests/test_translation_recovery.py tests/test_translation_validator.py \
  tests/test_translation_checkpoint.py tests/test_translate_progress.py \
  tests/test_studio_shorten.py tests/test_duration_adapter.py \
  tests/test_studio_operations.py tests/test_studio_automation.py
```

Full suite: thêm `-n auto`. Đã có sẵn khoảng 50 fail + 68 error không liên quan; test nghi là regression thì chạy lại riêng nó trước khi kết luận.


┌──────┬─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Task │                                                                     Làm gì                                                                      │
├──────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI00 │ Chốt nhánh, ghi số test fail sẵn, gom bộ đo, đo bản dịch hiện tại trước khi sửa (mốc để so).                                                    │
├──────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI01 │ Thử cho AI lập hồ sơ trên 5 video. Kết quả: nhân vật và tên riêng làm tốt, còn "ai nói với ai từng câu" thì không ổn định nên bỏ (bạn đã chốt). │
├──────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI02 │ Viết hàm lọc kết quả AI trả về: bỏ mục sai, giữ mục đúng, giới tính lạ thì thành unknown.                                                       │
├──────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI03 │ Viết hàm gửi transcript lên AI 1 lần và nhận hồ sơ về (qua hàm lọc ở CI02). Code và test xong, đã đo thử 3 video, còn vài vấn đề chưa sửa.      │
├──────┼─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI04 │ Tạo bảng DB lưu hồ sơ, theo project, nội dung transcript và ngôn ngữ (không theo style).                                                        │
└──────┴─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

Chưa làm

┌──────┬──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Task │                                                                          Làm gì                                                                          │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI05 │ Bước dịch nhận hồ sơ, chỉ đưa vào prompt phần liên quan (thuật ngữ có xuất hiện trong batch). Cần bạn chốt D2 trước.                                     │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI06 │ Nối vào Studio: có hồ sơ rồi thì dùng lại, chưa có thì phân tích 1 lần rồi lưu. Dịch lại, thử lại câu lỗi hay chạy tiếp checkpoint đều không phân tích   │
│      │ lại.                                                                                                                                                     │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI07 │ Bước rút gọn câu lồng tiếng cũng lấy tên và xưng hô từ hồ sơ.                                                                                            │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI08 │ Dừng chờ bạn: đo lại toàn bộ, so với mốc CI00. Xưng hô không tốt lên hoặc lệch id nặng hơn thì dừng, không làm tiếp.                                     │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI09 │ Thuật ngữ phụ thuộc người được nhắc (老板, 老师…) không bị khóa một bản dịch cố định. Nhằm sửa lỗi "chủ quán nữ mà gọi ông chủ".                         │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI12 │ Kiểm tra sau khi dịch: thuật ngữ cố định mà dịch khác thì gửi lại đúng câu đó. Chỉ làm nếu CI09 xong mà vẫn còn sai nhiều.                               │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI13 │ Bỏ hẳn cách cũ extract_global_context (nếu D2 chọn bỏ ngay thì gộp vào CI05–07).                                                                         │
├──────┼──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ CI14 │ Nghiệm thu 15 tiêu chí của spec, dừng cho bạn xem diff và tự commit.                                                                                     │
└──────┴──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘