# Lỗi BE: tạo lại giọng 1 câu bị lệch giọng sau khi xoá/chèn câu

Trạng thái: **đã sửa** (commit `33a8217d`, nhánh `BUG211-handle-create-voice-when-add-dub-segments`). Đường dẫn tính từ `tool-reup-video/`.

## Lỗi

Khi bấm "Tạo lại giọng" ở **một câu**, backend chỉ gọi TTS cho câu đó. Các câu còn lại copy file giọng của lần chạy trước, và code cũ chọn file **theo số thứ tự** `segment_000N.wav`, không theo id.

- Code cũ: `backend/app/services/studio_nodes.py`, hàm `_find_previous_segment_file` và chỗ gọi trong `run_tts`.
- Xoá hoặc chèn câu thì số thứ tự lệch: các câu phía sau lấy giọng của câu bên cạnh, không báo lỗi.
- Các chỗ khác đều khớp theo id (dòng hội thoại, hydrate manifest, render). Chỉ bước copy này dùng số thứ tự.
- Chạy toàn bộ ("Tạo lại lồng tiếng") không bị, vì lấy giọng từ cache theo chữ.

### Tái hiện

Chạy `run_tts` thật, engine giả cho mỗi câu một clip có độ dài riêng (a=1.0s, b=1.1s, c=1.2s, d=1.3s):

| Trường hợp | Kết quả | Đúng ra |
|---|---|---|
| Xoá b, tạo lại giọng c | `d = 1.2s`: **d mang giọng cũ của c**, không báo lỗi | `d = 1.3s` |
| Chèn câu n giữa a và b, chỉ tạo giọng n | Lỗi "Không tạo được giọng đọc cho 1/5 câu: #5…" (b, c, d cũng bị lệch) | Chỉ tạo n, các câu cũ giữ giọng |

Trên app thật (project 84): xoá câu #9 "Đặc biệt rất thú vị", bấm "Tạo lại giọng" ở câu cuối (0 credit). Câu "Rửa xong là vắt khô…" đọc giọng câu đã xoá, câu "Suốt quá trình…" đọc giọng "Rửa xong…".

## Cách sửa

`studio_nodes.py`: bỏ `_find_previous_segment_file`, thêm `_previous_clips`.
- Đọc `tts_manifest.json` của các lần chạy trước (từ cũ tới mới), lập bảng tra `(id, chữ của câu) → file giọng`. Lần mới nhất thắng.
- `run_tts` chỉ lập bảng khi tạo giọng một phần. Mỗi câu không được chọn tra theo id và chữ của chính nó.
- Tra không ra thì báo lỗi thiếu audio như trước, không lấy nhầm giọng câu khác.

Không migration, không đổi API, không cần restart worker (TTS chạy ở Main `--reload`).

## Test

`backend/tests/test_studio_operations.py`:
- `test_tts_revoicing_one_line_after_a_delete_keeps_the_others_voices`
- `test_tts_voicing_only_an_inserted_line_keeps_the_others_voices`

Cả hai fail trên code cũ. 265 test liên quan `run_tts`/`studio_nodes` pass, trừ 1 test có sẵn không liên quan (`test_generate_subtitle_persists_s3_asset_and_survives_local_delete`, do CRLF trên Windows).

## Test thủ công

1. Project đã lồng tiếng, xoá một câu ở giữa.
2. Bấm "Tạo lại giọng" ở một câu phía sau (sửa vài chữ cho khác cache), xác nhận.
3. Phát video, nghe các câu từ chỗ xoá trở đi: mỗi câu phải đọc đúng chữ của nó.

## Lưu ý

Dữ liệu đã lệch từ trước không tự sửa (manifest cũ đã ghi nhầm file cho câu đó). Bấm "Tạo lại lồng tiếng" một lần (0 credit nếu chữ không đổi) là đúng lại.
