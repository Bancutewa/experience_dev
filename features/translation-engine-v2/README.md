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
| [P00](P00-chuan-bi.md) | — | Chuẩn bị: nhánh, baseline test | — | có số test fail sẵn | ⬜ |
| [P01](P01-be-contract-validator.md) | 1 | BE: prompt/parse `{id,text}` + strict validator | P00 | pytest validator | ⬜ |
| [P02](P02-be-recovery.md) | 1 | BE: recovery có giới hạn + adaptive split, bỏ fallback cũ | P01 | pytest recovery | ⬜ |
| [P03](P03-be-context.md) | 1 | BE: previous pairs + future context | P01 | pytest prompt | ⬜ |
| [P04](P04-be-contract-caller.md) | 1 | BE: `translate_segments` + `on_failed`, caller cũ, output Studio | P02, P03 | pytest + full suite | ⬜ |
| [P05](P05-fe-canh-bao-failed.md) | 1 | FE: cảnh báo tối thiểu khi có `failed_segment_ids` | P04 | vitest + Chrome | ⬜ |
| [P06](P06-be-checkpoint-storage.md) | 2 | BE: bảng checkpoint + migration + update atomic | P04 | pytest + migration | ⬜ |
| [P07](P07-be-checkpoint-resume.md) | 2 | BE: ghi checkpoint mỗi batch, chạy lại thì dùng tiếp | P06 | pytest resume | ⬜ |
| [P08](P08-be-retry-failed.md) | 3 | BE: operation dịch lại riêng các câu failed | P04 | pytest | ⬜ |
| [P09](P09-fe-ux-failed.md) | 3 | FE: đánh dấu dòng lỗi, nút "Thử lại N câu" | P05, P08 | vitest + Chrome | ⬜ |
| [P10](P10-toi-uu-optional.md) | 4 | Optional: phân loại lỗi provider, context phân cấp | — | — | ⬜ |
| [P11](P11-nghiem-thu.md) | — | Nghiệm thu, dừng cho user review | P00–P09 | checklist cuối | ⬜ |

Thứ tự gợi ý: P00 → P01 → (P02, P03 độc lập nhau) → P04 → P05 → P06 → P07 → P08 → P09 → P11.

- **Phase 1 = P01–P05.** Deploy P04 và P05 cùng lúc: P04 bắt đầu trả câu rỗng cho dòng failed, P05 là chỗ user nhìn thấy cảnh báo.
- **Phase 2 = P06–P07.** Có migration.
- **Phase 3 = P08–P09.**
- **Phase 4 = P10**, chỉ làm khi metrics cho thấy cần.

## Quyết định đã chốt (chi tiết trong spec)

- Contract LLM là `{"translations": [{"id", "text"}]}`, ghép kết quả theo ID chứ không theo vị trí. `json_mode=True` ở mọi lần gọi.
- Duplicate ID thì retry, unknown ID thì bỏ, các item hợp lệ khác trong response vẫn giữ (§7.2, §23.2).
- Recovery là **một hàm duy nhất** `translate_batch_with_recovery()`, luôn dừng:
  - malformed hoặc không item nào hợp lệ → retry cùng size 1 lần rồi split;
  - lỗi ≤ 5 item → retry đúng nhóm lỗi; lỗi > 5 → split theo ladder 40 → 20 → 10 → 5 → 1;
  - size 1 hết budget → vào `failed_segment_ids` (§20).
- **Bỏ** retry cả batch × 3 + fallback `translate_one()` toàn batch. `translate_one()` **giữ lại** cho `translation_review.retranslate_segment`.
- Lỗi provider (`LLMError`) → abort operation, không split (§8.3 Case C).
- Câu failed có từ Phase 1: `text = ""` + `failed_segment_ids`. Studio truyền `on_failed`; caller khác (localize, orchestrator, admin node) không truyền thì raise `TranslationIncomplete` (§12.1).
- Checkpoint khóa theo **project + source hash + target_lang + style hash**, không theo `operation_id`. Chạy lại thì dùng tiếp và reuse `global_context` (§11).
- Billing không đổi (§17).

## Việc spec để mở (quyết định khi làm tới)

- Spec §7.3 coi copy-through là lỗi. Tên riêng, số, "OK" có thể bị tính failed sai → theo dõi ở P02, báo user nếu gặp.
- Spec §10.3 gửi future context kèm `id`; P03 đề xuất bỏ `id` → hỏi user khi làm P03.
- Gộp câu (#12 chứa ý #13) chưa có cách bắt (§25) → ghi nhận, chưa làm.

## Baseline test (P00)

| Bộ test | Kết quả trước khi sửa |
|---|---|
| BE `python -m pytest -q -n auto` | _chưa chạy_ |
| FE `npx vitest run` | _chưa chạy_ |
| FE `npm run build` | _chưa chạy_ |

**Cách chạy BE trên máy này** (xem thêm `../Multi_text_images/README.md`):
```bash
POSTGRES_TEST_URL="postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test" .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider
```
Test nghi là regression thì chạy lại riêng nó trước khi kết luận.
