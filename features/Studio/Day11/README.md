# Day 11 — Studio Dub / Voice Track

Tích hợp lồng tiếng theo từng project Studio: tạo Dub từ Subtitle, chỉnh từng đoạn Dub độc lập, tách BGM/giọng gốc bằng Demucs, nghe thử ba kênh audio và export MP4 với mixer đã chốt.

## Tài liệu

| File | Nội dung |
|---|---|
| [Day_11.md](./Day_11.md) | Phạm vi, contract API/artifact, luồng dữ liệu, quyết định kỹ thuật và QA |
| [TASKS.md](./TASKS.md) | Checklist TTS/Dub đã hoàn thành và phần mở rộng Demucs + mixer ba kênh |

## Kết quả cuối cùng

Người dùng bấm **Generate Dub** → backend giữ raw WAV từng câu và chạy Demucs song song → frontend hiển thị filename, timing và speed từng Dub → khi Export, backend dựng fresh master WAV từ JSON hiện tại rồi mix cùng BGM, original vocals, fresh ASS và video.

## Giới hạn MVP

- Không gọi API Admin Lab từ Studio.
- Không tự làm chậm video (`should_videorate`).
- Không DB table mới, snapshot operation phụ, waveform, undo/history hoặc regenerate riêng từng câu.
- Không thêm Web Audio abstraction hoặc dependency frontend; dùng media element và volume native.
- Raw TTS clip không trim silence, không auto-rate; chỉ render operation được phép tạo bản đã đổi speed.
