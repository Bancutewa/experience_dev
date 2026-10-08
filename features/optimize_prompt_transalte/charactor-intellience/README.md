claude --resume 1129e3a3-a48b-4444-b199-16ab22c99a69
# Tasks: Character Intelligence / Translation Knowledge Base

> Spec: [`4kstudio-character-intelligence-translation-spec.md`](4kstudio-character-intelligence-translation-spec.md).
> Repo `tool-reup-video`, nhánh `optimize-prompt-translate` (chỉ có ở local, chưa push).
> **Không tự commit**: làm xong mỗi task thì dừng, user đọc diff rồi commit (hoặc bảo mình commit).
> **Không chạy dịch hàng loạt bằng LLM thật khi chưa được yêu cầu** (tốn tiền). User tự test trên web.
> Liên quan: [nghiên cứu xưng hô theo nhân vật](../../translation-engine-v2/nghien-cuu-xung-ho-theo-nhan-vat.md), [P04b chốt xưng hô](../../translation-engine-v2/P04b-be-chot-xung-ho.md), [handoff prompt dịch](../handoff.md).

## Mục tiêu

Trước khi dịch, nhờ AI đọc transcript một lần để lập **hồ sơ** (nhân vật, giới tính, cách xưng hô, tên riêng cố định), lưu vào DB và đưa cho bước dịch dùng, để xưng hô không sai hay đổi giữa chừng. Mỗi câu dịch ghi thêm người nói (id nhân vật) để sau này **lồng tiếng nhiều giọng**.

Thay cho cách cũ (`extract_global_context`: tóm tắt + bảng thuật ngữ + đoạn văn xưng hô, chạy mỗi lần dịch, bỏ qua video 1 batch). Cách cũ đã bị bỏ hẳn.

## Tiến độ

Ký hiệu: ⬜ chưa làm · 🔄 xong code, chờ user test · ✅ xong · ⏸ chờ user quyết

| Task | Làm gì | Trạng thái |
|---|---|---|
| [CI00](CI00-chuan-bi.md) | Baseline test, gom bộ đo, đo bản dịch trước khi sửa | ✅ |
| [CI01](CI01-spike-analyzer.md) | Thử cho AI lập hồ sơ trên 5 video (ghi lại độ tin cậy của AI) | ✅ |
| [CI02](CI02-be-kb-schema-validator.md) | Hàm lọc kết quả AI (bỏ mục sai, giữ mục đúng) | ✅ |
| [CI03](CI03-be-analyzer.md) | `analyze_transcript()`: gửi transcript lên AI 1 lần, nhận hồ sơ | ✅ |
| [CI04](CI04-be-kb-storage.md) | Bảng `translation_knowledge_bases` + migration + load/save | ✅ |
| [CI05](CI05-be-translator-nhan-kb.md) | Bước dịch nhận hồ sơ, đưa phần liên quan vào prompt; bỏ cách cũ | ✅ |
| [CI06](CI06-be-studio-noi-kb.md) | Studio: dùng lại hồ sơ đã lưu, chưa có thì phân tích 1 lần rồi lưu | ✅ |
| [CI07](CI07-be-rut-gon-dung-kb.md) | Rút gọn câu lồng tiếng lấy tên và xưng hô từ hồ sơ | ✅ |
| [CI08](CI08-nghiem-thu-giai-doan-b.md) | Đo rút gọn 3 video, so baseline. Xưng hô `daitunhanxung` chưa đạt | ⏸ |
| [CI11](CI11-be-translator-tung-cau.md) | Bước dịch trả `speaker` (id nhân vật) cho từng câu, ghi vào trường `speaker` có sẵn | ✅ |
| [CI12](CI12-be-semantic-validator.md) | (tuỳ chọn) kiểm thuật ngữ cố định sau khi dịch, câu sai thì dịch lại đúng câu đó | ⬜ chưa quyết |
| [CI14](CI14-nghiem-thu-cuoi.md) | Nghiệm thu cuối, dừng cho user xem diff | ⬜ |

Bảng này chỉ liệt kê task còn dùng; CI09, CI10, CI13 đã bỏ (xem bảng tóm tắt bên dưới).

## Tóm tắt nhanh từng task

Ký hiệu: ✅ xong · ⏸ chờ user · ⏭ đã bỏ · ⬜ chưa làm

| Task | Làm gì | Trạng thái |
|---|---|---|
| CI00 | Chốt nhánh, ghi số test fail sẵn, gom bộ đo, đo bản dịch hiện tại trước khi sửa (mốc để so). | ✅ |
| CI01 | Thử cho AI lập hồ sơ trên 5 video. Nhân vật và tên riêng làm tốt; "ai nói với ai từng câu" bằng một call riêng thì không ổn định. | ✅ |
| CI02 | Hàm lọc kết quả AI trả về: bỏ mục sai, giữ mục đúng, giới tính lạ thì thành `unknown`. | ✅ |
| CI03 | Hàm gửi transcript lên AI 1 lần và nhận hồ sơ về (qua hàm lọc ở CI02). Còn vài vấn đề: AI ghi 老板 là nam, phần tóm tắt có thể ra pinyin. | ✅ |
| CI04 | Bảng DB lưu hồ sơ theo project, nội dung transcript và ngôn ngữ (không theo style). | ✅ |
| CI05 | Bước dịch nhận hồ sơ, chỉ đưa vào prompt phần liên quan (thuật ngữ có trong batch). Bỏ hẳn cách cũ `extract_global_context`. | ✅ |
| CI06 | Nối vào Studio: có hồ sơ rồi thì dùng lại, chưa có thì phân tích 1 lần rồi lưu. Dịch lại, thử lại câu lỗi, chạy tiếp checkpoint đều không phân tích lại. | ✅ |
| CI07 | Bước rút gọn câu lồng tiếng cũng lấy tên và xưng hô từ hồ sơ. | ✅ |
| CI08 | Đo lại, so với mốc CI00. Đã đo rút gọn 3 video: xưng hô `daitunhanxung` chưa tốt hơn bản gốc. Chờ bạn quyết hướng tiếp. | ⏸ |
| CI09 | Thuật ngữ phụ thuộc người được nhắc (老板, 老师…) không bị khóa một bản dịch cố định. Nhằm sửa lỗi "chủ quán nữ mà gọi ông chủ". | ⏭ bỏ |
| CI10 | Phân tích "ai nói câu nào" bằng call AI riêng theo đoạn. | ⏭ bỏ, gộp vào CI11 |
| CI11 | Bước dịch trả thêm `speaker` (id nhân vật) cho từng câu, ghi vào trường `speaker` có sẵn, để sau này lồng tiếng nhiều giọng. | ✅ |
| CI12 | Kiểm tra sau khi dịch: thuật ngữ cố định mà dịch khác thì gửi lại đúng câu đó. | ⬜ tuỳ chọn |
| CI13 | Bỏ hẳn cách cũ `extract_global_context`. | ⏭ đã làm trong CI05–CI07 |
| CI14 | Nghiệm thu các tiêu chí của spec, dừng cho bạn xem diff và commit. | ⬜ |

## Đã chốt

- **Style dịch không nằm trong khóa hồ sơ:** đổi style không phân tích lại nhân vật. Bước phân tích không nhận style.
- **Bỏ hẳn cách cũ** `extract_global_context` / `global_context` (không giữ song song). Không có hồ sơ (phân tích lỗi, video dưới 5 câu) thì dịch không context.
- **Ngưỡng độ tin cậy 3 mức:** từ 0.85 bắt buộc, từ 0.60 gợi ý, dưới 0.60 bỏ. Hằng số ở một chỗ (`translation_knowledge.py`). Lưu ý: AI chấm gần như luôn 0.9, nên ngưỡng ít tác dụng.
- **Người nói từng câu:** lấy ngay trong bước dịch (mỗi batch trả thêm `speaker`), không gọi AI riêng. Ghi vào trường `speaker` có sẵn của câu dịch. Id lạ / null / sai kiểu thì bỏ, không bao giờ làm câu thành lỗi dịch. Không lưu người nói trong checkpoint (dịch đứt giữa chừng rồi chạy tiếp thì các câu đã dịch trước chỗ đứt có `speaker` trống).
- **Phiên bản hồ sơ:** giữ nguyên `ANALYSIS_VERSION` / `SCHEMA_VERSION` như spec yêu cầu (đổi prompt thì phải xoá hồ sơ cũ trong DB tay; user không muốn tăng số phiên bản).
- `MIN_KB_SEGMENTS = 5`: transcript dưới 5 câu thì dịch không hồ sơ.

## Đã bỏ

- **CI09** (thuật ngữ tùy ngữ cảnh 老板, 老师): user quyết không làm. Hệ quả: hồ sơ vẫn có thể khóa 老板 thành "ông chủ" khi AI ghi 老板 là nam.
- **CI10** (phân tích người nói bằng call riêng): gộp vào CI11.
- **CI13** (dọn cách cũ): đã làm trong CI05–CI07.
- **Spec bỏ ngoài phạm vi:** `contextual_terms`, `segment_semantics` riêng, cột `speakers` trong checkpoint, phân tích theo đoạn, giọng theo nhân vật (Phase 5), UI sửa người nói.

## Vấn đề đã biết

- **Xưng hô `daitunhanxung` chưa tốt hơn baseline** (CI08): AI ghi 老板 là người chồng (nam) trong khi chủ quán là nữ, và 老板 bị khóa thành "ông chủ" trong thuật ngữ cố định. Chỉ đọc chữ thì AI không biết giới tính.
- **Tóm tắt (`summary`) có thể lọt chữ Hán:** project 57 lưu "tàng kinh阁". Hàm lọc hồ sơ chưa kiểm `summary` (chỉ kiểm cách gọi và thuật ngữ). Lỗi pinyin ("Ye Lingyun") chỉ thấy một lần trên mẫu thử 14 câu; chạy đủ transcript thì project 55 ra "Diệp Linh Vân", nên không coi là vấn đề.
- **Chưa đo lệch id** sau khi thêm hồ sơ và `speaker` (project 52).
- **Người nói sai nếu hồ sơ sai**, và AI chỉ chắc ~80% câu có người nói.

## Bộ đo

Folder `do-luong/`: script đo (`run_translate.py`, `run_analyzer.py`, `spike_analyzer.py`), script chấm (`grade_xung_ho.py`, `grade_lech_id.py`), transcript mẫu, kết quả (`baseline.md`, `spike.md`, `out/`). Chạy script đo là gọi LLM thật, tốn tiền: chỉ chạy khi user yêu cầu.

## Chạy test BE trên máy này

```bash
cd backend
POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" \
  .venv/Scripts/python -m pytest -q -p no:cacheprovider -n 4 \
  tests/test_translation_knowledge.py tests/test_translation_knowledge_storage.py \
  tests/test_translation_speaker.py tests/test_llm_2pass_translate.py \
  tests/test_translation_address_terms.py tests/test_translation_recovery.py \
  tests/test_translation_validator.py tests/test_translation_checkpoint.py \
  tests/test_translate_progress.py tests/test_studio_shorten.py \
  tests/test_studio_operations.py tests/test_studio_automation.py \
  tests/test_alembic_migrations.py
```

Full suite: bỏ danh sách file, thêm `-n auto`. Đã có sẵn khoảng 62 fail + 96 error không liên quan (xem `do-luong/be-baseline-failed.txt`). Nếu schema test báo thiếu cột sau khi đổi model: xoá các schema `pytest_*` trong DB test (chúng chỉ được tạo một lần).
