# CI00: Chuẩn bị: nhánh, baseline test, bộ đo

> Spec: —. Phụ thuộc: —. Size: S.

**Làm gì:** chốt nhánh, ghi số test fail sẵn, gom script đo về `do-luong/`, đo bản hiện tại trước khi sửa.

**Đạt được gì:** mọi task sau có mốc để so (xưng hô, lệch id, thời gian, token). Script đo nằm cố định trong folder feature, không mất theo scratchpad.

## Checklist

### Hỏi user trước khi làm
- [x] **D3:** làm tiếp trên `optimize-prompt-translate` (đang có 2 commit prompt chưa push) hay nhánh `feat/*` mới từ `develop`? Không tự tạo/đổi nhánh.
-> làm tiếp trên branch optimize-prompt-translate
### Baseline test
- [x] Nhóm translate (danh sách trong README) → ghi số pass.
- [x] Full suite `-n auto` → lưu danh sách fail vào `do-luong/be-baseline-failed.txt` (so bằng `comm` sau mỗi task).

### Gom bộ đo vào `do-luong/`
- [x] Copy `style_run.py`, `grade52.py` từ scratchpad session `fb3123ee` (`AppData/Local/Temp/claude/C--project-tool-cutclip/fb3123ee-.../scratchpad/`) cùng file chuẩn mà `grade52.py` dùng để chấm.
- [x] Xuất transcript của 5 nguồn đo ra `do-luong/transcripts/<tên>.json` (`[{id, text}]`), để đo không phụ thuộc DB local:
  - `daitunhanxung`: `Downloads/transcript_output (2).json`
  - project 44, 48, 46, 52
- [x] `do-luong/xung_ho_cases.json`: các câu đã có đáp án của `daitunhanxung` (lấy từ bài nghiên cứu):
  - #1, #27: 老板 → chị chủ / bà chủ (không "ông chủ")
  - #8: chủ quán tự xưng "chị"
  - #15: "em đưa cho cậu ấy"
  - #48–54, #68: shipper là "cậu ấy" (không "cô ấy")
  - #44: vợ chồng nói với nhau, không xưng "tôi"
  - #47: vợ nói với chồng, xưng "em"
  - #77: chủ quán gọi nhóm shipper trẻ "các em"
  - #82, #89: shipper thống nhất một cách tự xưng
- [x] `do-luong/grade_xung_ho.py <bản dịch.json>`: in đúng / sai / cần đọc tay cho từng câu trên.

### Đo bản hiện tại (prompt `465885a2`, flash-lite, reasoning low)
- [x] Mỗi transcript dịch 2 lần bằng `translate_segments` thật.
- [x] Ghi vào `do-luong/baseline.md`:
  - xưng hô đúng/sai trên `daitunhanxung`;
  - lệch id NONE / LOCAL / CHAIN trên 52;
  - transcript nào có global context, transcript nào không (1 batch);
  - thời gian + token bước `extract_global_context`; tổng thời gian dịch;
  - số mục glossary; prompt token trung bình mỗi batch.

## Không làm
- Không sửa code repo.

## Nghiệm thu
- [x] `do-luong/baseline.md` có bảng số cho đủ 5 transcript × 2 lần.
- [x] Chạy lại `grade_xung_ho.py` trên cùng file ra cùng số.
- [x] Có `do-luong/be-baseline-failed.txt`.
- [x] D3 đã ghi vào README.

## Verify
```bash
cd backend
POSTGRES_TEST_URL=... .venv/Scripts/python -m pytest -q -n auto -p no:cacheprovider
python ../../tian-context/features/optimize_prompt_transalte/charactor-intellience/do-luong/grade_xung_ho.py <file>
```

## Kết quả

**Xong 2026-10-07. Chưa sửa code repo (git sạch).** Chi tiết số: [`do-luong/baseline.md`](do-luong/baseline.md).

- D3 chốt: tiếp tục nhánh `optimize-prompt-translate`.
- Test: nhóm translate 251 passed (3 flaky, chạy riêng pass); full suite 62F + 96E, lưu `do-luong/be-baseline-failed.txt`.
- Bộ đo trong `do-luong/`: `run_translate.py`, `run_baseline.sh`, `grade_xung_ho.py`, `grade_lech_id.py`, `xung_ho_cases.json`, `transcripts/` (5 file), `chuan/52_prompt_vi.json`, `out/` (10 kết quả).
- Khác kế hoạch: `style_run.py` được thay bằng `run_translate.py` (thêm đo thời gian / call / token); `grade52.py` thành `grade_lech_id.py` (nhận đường dẫn file); chuẩn chấm là `Downloads/prompt-vi.json`, không phải `C:\Users\t.json` như handoff ghi.
- **Số câu trong bài nghiên cứu lệch** transcript 107 câu hiện có (khoảng +1), nên 14 ca xưng hô khớp lại theo chữ gốc; 7 ca `suy_luan` cần user đọc lại.
- Số đo chính: 3/5 transcript không có global context; xưng hô `daitunhanxung` 8 đúng / 3–4 sai; lệch id p52 LOCAL 2/2 (0 CHAIN).
- Chi phí: 10 lần dịch + 1 lần thử (khoảng 25 call LLM). Từ đây **không chạy dịch dưới nền khi user chưa yêu cầu**.
