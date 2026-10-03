# P10: Optional: tối ưu (Phase 4)

> **⏭ Bỏ (user chốt 2026-10-03).** Đo thật (12 vòng × 5 video + 10 project ở P11): 0 lần timeout/lỗi provider, 0 lần JSON hỏng làm câu fail, video dài nhất 533 câu chạy ổn → không mục nào có số liệu cần làm.

> Spec: §13, §14, §22 Phase 4. Chỉ làm khi log/metrics từ Phase 1–3 cho thấy cần. **Hỏi user trước khi bắt đầu từng mục.**

## Ứng viên

### Phân loại lỗi provider
Hiện `llm/deepseek.py:176` và `llm/gemini.py:172` gói mọi lỗi thành một `LLMError` chung, nên translator abort với mọi lỗi.
- [ ] Thêm loại lỗi vào `LLMError` (rate limit / timeout / auth / bad request)
- [ ] Timeout client ngắn hơn mức mặc định 600s của OpenAI SDK
- [ ] Timeout → retry (hoặc hạ cỡ batch) thay vì abort; auth/quota → abort như cũ
- Làm khi: log thấy nhiều operation fail vì timeout ở batch lớn.

### Finish reason
- [ ] `chat()` trả kèm `finish_reason`; output bị cắt cụt (`length`) → log rõ nguyên nhân, cân nhắc hạ `MAX_TOKENS_PER_BATCH`

### Structured schema theo provider
- [ ] `supports_structured_schema`; Gemini response schema / JSON schema
- Làm khi: tỉ lệ malformed còn cao sau Phase 1.

### Global context phân cấp (§13)
- [ ] Transcript vượt ngưỡng → trích context theo từng khúc rồi gộp
- Làm khi: transcript dài bị lỗi context / vượt token.

### Tune ngưỡng
- [ ] `MAX_TOKENS_PER_BATCH` (theo metric `round2_all_failed`), số câu future context theo metrics thật

## Xong khi
Mỗi mục làm riêng thành task, có test và số liệu trước/sau.
