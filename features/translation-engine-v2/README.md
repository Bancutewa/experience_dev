# Tasks: Translation Engine V2

> Plan đầy đủ (lý do, thiết kế, thuật toán): [`4kstudio-translation-engine-v2-spec.md`](4kstudio-translation-engine-v2-spec.md).
> Repo `tool-reup-video`, nhánh `fix-translate-v2` (HEAD `7694cf00`).
> **Không commit**: làm xong mỗi task thì dừng, user đọc diff rồi tự commit.
> **Backend trước UI**: contract `failed_segment_ids` (P04) xong rồi mới sang FE (P05).
> Số dòng tham chiếu tính theo commit `7694cf00`.

## Tiến độ

Ký hiệu: ⬜ chưa làm · 🔄 đang làm · ✅ xong · ⏸ chờ user

| Task | Phase spec | Nội dung | Phụ thuộc | Verify chính | Trạng thái |
|---|---|---|---|---|---|
| [P00](P00-chuan-bi.md) | — | Chuẩn bị: nhánh, baseline test | — | có số test fail sẵn | ✅ |
| [P01](P01-be-contract-validator.md) | 1 | BE: prompt/parse `{id,text}` + strict validator | P00 | pytest validator | ✅ |
| [P02](P02-be-recovery.md) | 1 | BE: retry 3 vòng, bỏ fallback cũ | P01 | pytest recovery | ✅ |
| [P03](P03-be-context.md) | 1 | BE: previous pairs + future context | P01 | pytest prompt | ✅ |
| [P04](P04-be-contract-caller.md) | 1 | BE: `translate_segments` + `on_failed`, caller cũ, output Studio | P02, P03 | pytest + full suite | ✅ |
| [P04b](P04b-be-chot-xung-ho.md) | 1 | BE: chốt danh xưng/xưng hô trong global context theo phong cách | P03 | pytest + đo thật | ✅ |
| [P04c](P04c-be-toi-uu-prompt-dich.md) | 1 | BE: tối ưu prompt dịch + glossary theo lỗi đo thật (số, xưng hô, ép nghĩa, lẫn chữ Hán) | P04b | pytest + dịch lại 5 video | ✅ |
| [P05](P05-fe-canh-bao-failed.md) | 1 | FE: cảnh báo tối thiểu khi có câu chưa dịch | P04 | vitest + Chrome | ✅ (mobile chưa thử bằng mắt) |
| [P05b](P05b-be-automation-dung-khi-chua-dich.md) | 1 | BE: automation dừng lồng tiếng khi còn câu chưa dịch | P05 | pytest | ✅ |
| [P06](P06-be-checkpoint-storage.md) | 2 | BE: bảng checkpoint + migration + update atomic | P04 | pytest + migration | ✅ |
| [P07](P07-be-checkpoint-resume.md) | 2 | BE: ghi checkpoint mỗi batch, chạy lại thì dùng tiếp | P06 | pytest resume | ✅ |
| [P08](P08-be-retry-failed.md) | 3 | BE: operation dịch lại riêng các câu failed | P04 | pytest | ✅ |
| [P09](P09-fe-ux-failed.md) | 3 | FE: đánh dấu dòng lỗi, nút "Thử lại N câu" | P05, P08 | vitest + Chrome | ✅ |
| [P10](P10-toi-uu-optional.md) | 4 | Optional: phân loại lỗi provider, context phân cấp | — | — | ⏭ bỏ (user chốt 2026-10-03) |
| [P11](P11-nghiem-thu.md) | — | Nghiệm thu, dừng cho user review | P00–P09, P05b | checklist cuối | ✅ |

Thứ tự gợi ý: P00 → P01 → (P02, P03 độc lập nhau) → P04 → P05 → P05b → P06 → P07 → P08 → P09 → P11.

- **Phase 1 = P01–P05.** Deploy P04 và P05 cùng lúc: P04 bắt đầu trả câu rỗng cho dòng failed, P05 là chỗ user nhìn thấy cảnh báo. P05b nối thêm cho automation, chưa code.
- **Phase 2 = P06–P07.** Có migration.
- **Phase 3 = P08–P09.**
- **Phase 4 = P10**, chỉ làm khi metrics cho thấy cần.

## Quyết định đã chốt (chi tiết trong spec)

- Contract LLM là `{"translations": [{"id", "text"}]}`, ghép kết quả theo ID chứ không theo vị trí. `json_mode=True` ở mọi lần gọi.
- Duplicate ID thì retry, unknown ID thì bỏ, các item hợp lệ khác trong response vẫn giữ (§7.2, §23.2).
- Recovery là **một hàm duy nhất** `_translate_batch()`, chạy **3 vòng cố định** (chốt 2026-10-02, §20):
  - vòng 1 gửi cả batch → vòng 2 gửi lại đúng nhóm câu lỗi → vòng 3 gửi riêng từng câu còn lỗi → vẫn lỗi thì vào `failed_segment_ids`;
  - câu đúng không bao giờ bị gửi lại; JSON hỏng thì cả nhóm là câu lỗi;
  - **không** đệ quy, **không** thang chia 20/10/5/1, **không** ngưỡng 5. Tối đa `2 + số câu còn lỗi` call (batch 40 hỏng hoàn toàn: 42 call);
  - log thấy vòng 2 hay hỏng toàn bộ (nhất là subtitle dài) thì hạ `MAX_TOKENS_PER_BATCH`, không thêm thang chia (§9.2).
- **Bỏ** retry cả batch × 3 + fallback `translate_one()` toàn batch. `translate_one()` **giữ lại** cho `translation_review.retranslate_segment`.
- Lỗi provider (`LLMError`) → abort operation, không split (§8.3 Case C).
- Câu failed có từ Phase 1: `text = ""` + `failed_segment_ids`. Studio truyền `on_failed`; caller khác (localize, orchestrator, admin node) không truyền thì raise `TranslationIncomplete` (§12.1).
- Automation, khi còn dòng có câu nguồn mà bản dịch rỗng, **dừng ở bước lồng tiếng** và báo "Còn N câu chưa có bản dịch…", cùng câu với Studio. Không bỏ qua im rồi lồng các câu còn lại (chốt 2026-10-02, §12.2). Chưa code — P05b.
- Checkpoint khóa theo **project + source hash + target_lang + style hash**, không theo `operation_id`. Chạy lại thì dùng tiếp và reuse `global_context` (§11). Chỗ lưu là bảng `translation_checkpoints` (P06, đã có). P07 mới nối vào luồng dịch.
- Billing không đổi (§17).
- Prompt dịch là 7 luật ngắn; glossary chỉ gửi mục có src trong batch; tone "X/Y", "X hoặc Y" thì code giữ X; trích context `temperature=0` (chốt 2026-10-03, P04c).

## Việc spec để mở (quyết định khi làm tới)

- ~~Spec §7.3 coi copy-through là lỗi; "OK" có thể bị tính failed sai.~~ Gặp thật ở P11 (project 33) → đã sửa: vòng 3 câu nguồn chữ Latin chép nguyên thì giữ nguyên.
- ~~Future context có `id`?~~ Đã chốt: không gửi `id` (2026-10-02, spec §10.3).
- Gộp câu (#12 chứa ý #13) chưa có cách bắt (§25) → ghi nhận, chưa làm.
- Dịch cụt (vd "我马上去安排" → "tui", gặp 2 lần khi đo P04b): validator không bắt được vì câu không rỗng, không trùng nguồn → ghi nhận, có thể tách task kiểm độ dài bản dịch/nguồn.

## Baseline test (P00)

| Bộ test | Kết quả trước khi sửa |
|---|---|
| BE `python -m pytest -q -n auto` | **36 failed + 2 errors**, 5036 passed, 48 skipped (4m53s). Không cái nào liên quan translate/LLM. Nhiều nhất: `test_s3_worker_workspace` (9F), `test_asset_cache_verified` (8F), `test_demucs_worker_process` (7F), `test_cleanup_downloads_script` (4F), `test_audio_separator` (4F); 2 error: `test_studio_operations_api`, `test_s3_upload_finalization`. |
| BE nhóm translate (7 file, xem P00) | **74 passed** |
| FE `npx vitest run` | **2 failed** / 1726 passed: `src/lib/seoCrawlFiles.test.ts` (robots.txt, sitemap.xml; CRLF trên Windows) |
| FE `npm run build` | ✅ pass (chỉ cảnh báo chunk > 500 kB có sẵn) |

Đo ngày 2026-10-01, commit `7694cf00`. Danh sách fail BE: `scratchpad/be-baseline-failed.txt` (so bằng `comm` sau mỗi task).

**Project dịch thử:** [project 30](http://localhost:5173/projects/30/studio). Transcript 279 câu, id 1–279 không trùng, 1.676 ký tự → 7 batch (có global context). Ngôn ngữ nguồn `auto`. Provider local: `LOCALIZATION_PROVIDER=gemini` (`gemini-3.5-flash-lite`).

**Cách chạy BE trên máy này** (xem thêm `../Multi_text_images/README.md`):
```bash
POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider
```
Test nghi là regression thì chạy lại riêng nó trước khi kết luận.
