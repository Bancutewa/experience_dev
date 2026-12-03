# E4: Render theo layer (BE)

> Plan: §3.4 (4, 5). Phụ thuộc: E2. Làm song song với E3 được.
> Mục tiêu: file xuất ra khớp trạng thái layer. **Chưa** xử lý cắt clip (E5) và file chèn thêm (E6).

**File chính:** `backend/app/pipeline/editor.py` (`transform()`), worker render, `application/studio_operations.py` (operation `subtitle`, export gate / báo giá).

## T4.1 Đọc tracks khi render
- [ ] Render nhận `tracks` (snapshot lúc bấm xuất); project chưa có tracks thì dùng tracks mặc định của E2.

## T4.2 Bỏ layer tắt
- [ ] Transcript/Dịch tắt: không đốt chữ. Dub tắt hoặc tắt tiếng: không trộn. Ảnh/chữ/blur tắt: bỏ qua.
- [ ] Video nguồn tắt tiếng: bỏ tiếng gốc.

## T4.3 Phụ đề theo layer
- [ ] Mỗi layer Transcript/Dịch đang bật = 1 dòng phụ đề với kiểu chữ riêng (thay `subtitle_style` chung).
- [ ] Bật cả hai = song ngữ, hai dòng không đè nhau.

## T4.4 Thứ tự đè
- [ ] Ảnh, chữ, phụ đề đè theo `order` thay vì thứ tự cố định.
- [ ] Làm mờ chỉ áp lên video gốc (làm trước các lớp đè), không phụ thuộc `order`.

## T4.5 Export gate / báo giá
- [ ] "Sẵn sàng xuất" chỉ xét layer đang bật (tắt Dub thì không bắt buộc TTS xong).

## T4.6 Test
- [ ] pytest: tắt từng loại layer, song ngữ, đổi thứ tự, blur không làm mờ chữ/ảnh.
- [ ] Render thật 1 project, so preview với file xuất.

## Xong khi
Tắt/bật/đổi thứ tự trên UI thì file xuất thay đổi tương ứng.
