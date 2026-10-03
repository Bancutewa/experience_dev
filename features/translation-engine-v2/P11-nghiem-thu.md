# P11: Nghiệm thu toàn bộ

> Spec: §23. Phụ thuộc: P00–P09, gồm P05b (P10 bỏ). Nghiệm thu ngày 2026-10-03, code `tool-reup-video` tới commit `6b5208d5`.

**Mục tiêu:** kiểm tra cả tính năng bằng test tự động và dịch thật, ghi kết quả, rồi dừng để user review.

## Test tự động (so với baseline P00)

| Bộ test | P00 (baseline) | P11 |
|---|---|---|
| BE `pytest -q -n auto` | 36 failed + 2 errors | **20 failed + 1 error**, 5125 passed, 48 skipped (4m48s) |
| FE `npx vitest run` | 2 failed (`seoCrawlFiles`, CRLF) | **2 failed** — đúng 2 test đó; 1739 passed |
| FE `npm run build` | pass | **pass** (chỉ cảnh báo chunk > 500 kB có sẵn) |

- [x] BE không fail mới: so với `be-baseline-failed.txt` chỉ có 2 mục mới (`test_studio_preview_mix::test_request_rejects_an_unfinished_operation`, `test_project_rerun::test_rerun_api_analyze_refused_legacy`) — **chạy riêng đều pass** (nhiễu thứ tự chạy song song). Danh sách: `scratchpad/be-p11-failed.txt`, `be-p11-new.txt`.
- [x] FE không fail mới
- [x] FE build pass

## Acceptance criteria (spec §23)

| # | Tiêu chí | Bằng chứng |
|---|---|---|
| 1 | Thiếu 1 câu → đúng ID, chỉ retry câu đó | `test_missing_item_only_resends_that_item`, `test_missing_id_is_bad_and_the_rest_is_kept` ✅ |
| 2 | Duplicate retry, unknown bỏ, item khác giữ | `test_duplicate_id_is_bad_not_last_one_wins`, `test_unknown_id_is_dropped` ✅ |
| 3 | Câu hợp lệ không bị dịch lại | `test_partial_invalid_resends_only_invalid_items`, `test_round_2_sends_exactly_the_failed_group` ✅ |
| 4 | Mọi lần gọi dịch đều JSON object | `test_no_error_is_one_call_with_json_mode`; đo thật: 100% call dịch/context có `json_mode=True` ✅ (`translate_one`/`rewrite_title` là luồng khác, không phải dịch segment) |
| 5 | Retry có giới hạn | `test_item_failing_three_rounds_is_failed_without_a_fourth_round` ✅ |
| 6 | Không fallback `translate_one` toàn batch | `test_batch_path_never_uses_context_free_translate_one`, `test_unspeakable_is_retried_without_translate_one`; đo thật 10 project: `translate_one` = 0 ✅ |
| 7 | Malformed: vòng 2 cả nhóm, vòng 3 từng câu, ≤ 42 call/batch 40 | `test_malformed_resends_whole_group_once`, `test_group_requests_always_broken_falls_back_to_single_items` (đúng 42) ✅ |
| 8 | Previous context có source + translation | `test_previous_has_translations_and_future_has_sources_only`, `test_round_3_context_uses_translations_from_earlier_rounds` ✅ |
| 9 | Future context chỉ source, không bị dịch | cùng test trên + `test_messages_carry_ids_contract_and_context` ✅ |
| 10 | Global context giữ nguyên mọi batch/vòng | `test_glossary_and_pronouns_reach_every_round` ✅ |
| 11 | Crash → không dịch lại batch đã checkpoint | `test_resume_skips_finished_lines_and_reuses_context`, `test_translate_rerun_resumes_from_the_checkpoint_of_a_dead_run`; đo thật dưới ✅ |
| 12 | Partial failure giữ câu đúng + `failed_segment_ids` | `test_on_failed_keeps_translated_rows_and_reports_original_ids` ✅ |
| 13 | Regression test đủ loại | missing, duplicate, unknown, same-count wrong mapping (`test_same_count_wrong_mapping_is_caught`), 3 vòng, resume — đều có ✅ |

## Dịch thật (Gemini `gemini-3.5-flash-lite`, code cuối)

### 10 project, mỗi project theo phong cách dịch của nó (`scratchpad/p11_all.py`, kết quả `p11_{pid}.json`)

| Project | Câu | Giây | Call LLM | Vòng 2/3 | Failed | Lẫn chữ Hán | Tone có "/" "hoặc" | Phong cách |
|---|---|---|---|---|---|---|---|---|
| 30 | 279 | 29 | 9 | 1 | 0 | 0 | không | mặc định |
| 31 | 105 | 11 | 4 | 0 | 0 | 0 | không | review phim |
| 32 | 533 | 51 | 16 | 1 | 0 | 0 | không | kiếm hiệp |
| 33 | 312 | 37 | 11 | 2 | **1** | 0 | không | Gen Z |
| 34 | 128 | 16 | 5 | 0 | 0 | 0 | không | mặc định |
| 36 | 233 | 25 | 8 | 1 | 0 | 0 | không | mặc định |
| 37 | 40 | 3 | 1 | 0 | 0 | 0 | — (1 batch) | review phim |
| 38 | 151 | 17 | 5 | 0 | 0 | 0 | không | review ẩm thực |
| 39 | 233 | 24 | 8 | 1 | 0 | 0 | không | kiếm hiệp |
| 41 | 198 | 20 | 6 | 0 | 0 | 0 | không | mặc định |

Tổng 2.112 câu, 73 call, 6 call vòng 2/3 (mỗi call 1–2 câu), 1 câu failed ("OK", đã sửa — chạy lại 33: 0 failed), `translate_one` = 0.

- [x] **zh → vi không tệ hơn:** 5 video đo kỹ ở P04c (bảng trước/sau trong P04c). Project 30 so với bản P04: ngắn hơn (22.8 → 20.6 ký tự/câu), từ đệm 56 → 16. Có câu tốt lên ("训练三年了" hết bịa "mở"), có câu kém đi (捞粉 → "bánh tráng trộn", P04 là "bánh phở trộn").
- [x] **Tên riêng / xưng hô:** tone 9/9 project nhiều batch không còn "/" hay "hoặc"; glossary đúng phần lớn (32: Tôn Ngộ Không, Như Lai, Dương Tiễn, Na Tra…; 33 Gen Z: "tới công chuyện luôn", "set đồ VIP pro max").
- [x] **Log:** số call = 1 context + số batch + vài call vòng 2/3; không có `translate_one`.
- [x] **Checkpoint (project 30, `scratchpad/p11_real.py`):** chết sau 3 batch (checkpoint 120 câu) → resume 4 call, 0 lần trích context, 279/279 câu. (Kill cứng uvicorn qua UI đã làm ở P07.)
- [x] **Câu failed + "Dịch lại N câu" + lồng tiếng bị chặn:** Chrome desktop + mobile ở P09 (khoá nút lồng tiếng: P05).
- [~] **Automation (P05b):** chỉ có pytest với DB thật (`test_studio_automation.py`), chưa chạy qua UI — không project local nào bật automation, câu failed thật hiếm (lý do ghi ở P05b).
- [x] **Luồng localize cũ:** `test_localization_service`, `test_localization_pipeline`, `test_xr003_full_localize_pipeline`, `test_projects_api` chạy riêng pass. Không truyền `on_failed` → `TranslationIncomplete` (`test_translate_segments_raises_when_items_stay_failed`) → `except Exception` trong `localization_translate.translate_project` → `translation_failed` (đọc code; chưa có test ghép 2 bước này).
- [x] **Nút "dịch lại 1 câu" ở translation review** (`translate_one`): test trong `test_localization_service` / `test_projects_api` pass.

## Lỗi phát hiện khi nghiệm thu

1. **Câu "OK" bị failed (project 33) — ✅ đã sửa (user chốt 2026-10-03).** Model trả "OK" y nguyên → `COPY_THROUGH` → 3 vòng vẫn vậy → failed (rủi ro spec §7.3).
   - Sửa: `_translate_batch` — vòng 3 vẫn `COPY_THROUGH` mà câu nguồn không có chữ hệ khác (`_keeps_latin_source`: đích vi/en, không CJK/kana/hangul/Thái/Cyrillic) thì giữ nguyên câu nguồn là bản dịch. Vòng 1, 2 vẫn coi là lỗi và đòi dịch lại; câu chữ Hán chép nguyên vẫn failed. Validator không đổi.
   - Test: `test_latin_source_kept_as_is_after_three_rounds_is_accepted`, `test_chinese_source_copied_through_still_fails`; nhóm translate + studio + localize **220 passed**.
   - Dịch thật lại project 33: 312 câu, **0 failed**, 2 câu "OK" → "OK".
2. Nhỏ, do model: tên Hán-Việt hiếm vẫn có lúc sai (32: 菩提 → "Bồ Tề", đúng là "Bồ Đề"); dính chữ ("cườiỉa"); viết hoa đầu câu không đều giữa các project (30: 279/279 câu, các project khác gần như không) — không ảnh hưởng nghĩa.

## Đóng lại
- [x] Bảng "Nghiệm thu" ở cuối spec
- [x] Ghi chú deploy (dưới)
- [x] README: P10 ⏭ bỏ, P11 ✅
- [x] User chốt sửa lỗi "OK" và commit.

### Ghi chú deploy
- Backend P01–P04 và FE P05 deploy **cùng lúc** (P04 bắt đầu trả câu rỗng cho dòng failed; P05 là chỗ user thấy).
- P06 có **migration** bảng `translation_checkpoints` → chạy `./scripts/migration.sh` trước khi bật code P07.
- P04c đổi prompt + `temperature=0` cho bước trích context; P09 (FE) cần BE P08.
