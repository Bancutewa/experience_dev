# E3: UI layer (FE)

> Plan: §1, §2.2, §2.3, §3.6. Phụ thuộc: E1, E2.
> Mục tiêu: timeline hiển thị theo `tracks`, mỗi layer bật/tắt/khóa được, bấm vào mở modal đúng loại, mọi thay đổi tự lưu DB.
> Giao diện: [`mockups/`](mockups/): giữ tab trên cùng và cột nav bên trái, modal hiện bên phải đè lên video.

**File chính:** `api/types.ts`, `StudioContext.tsx`, `StudioContextValue.ts`, timeline của E1.

## T3.1 Dữ liệu
- [ ] Type `StudioTrack` / clip trong `api/types.ts` khớp schema E2.
- [ ] Context giữ `tracks`, hàm sửa layer/clip đi qua `history` của E1.

## T3.2 Tự lưu
- [ ] Sửa xong ~1s thì PATCH `tracks` kèm `base_revision`; mỗi lúc chỉ 1 PATCH, có thay đổi mới thì gửi tiếp sau.
- [ ] Đóng tab: gửi nốt phần chưa lưu.
- [ ] 409: tải document mới, áp lại phần chưa lưu, PATCH lại; giữ lịch sử undo.

## T3.3 Timeline theo layer
- [ ] Mỗi phần tử `tracks` = 1 hàng, xếp theo `order` (order lớn ở trên).
- [ ] Hàng Transcript/Dịch/Dub lấy câu từ file như cũ (thay 2 hàng cũ của E1).
- [ ] Hàng ảnh/chữ/blur/video/audio vẽ clip theo `start` → `start + (out − in)` hoặc `start` → `end`.

## T3.4 Track header
- [ ] Nút bật/tắt (ẩn khỏi preview), khóa (không kéo/sửa), tắt tiếng (layer có audio).
- [ ] Kéo header để đổi thứ tự layer. Tất cả vào undo.

## T3.5 Modal theo loại layer
- [ ] Bấm layer/clip → panel bên phải, đè lên video.
- [ ] Dùng lại component: Video (`StudioCanvasControl`, `StudioSpeedControl`, `StudioAudioMixer`), Transcript/Dịch (`StudioSubtitleStyleForm`), Dub (`StudioDubConfig`, `StudioVoicePicker`), Ảnh (`StudioImagePanel`), Chữ (`StudioTextPanel`), Làm mờ (`StudioBlurPanel`).

## T3.6 Nút "+" và bỏ tab
- [ ] "+" tạo layer mới: Ảnh / Chữ / Làm mờ (mỗi lần 1 layer).
- [ ] Bỏ tab `blur`, `image`, `text` trên thanh công cụ.

## T3.7 Preview theo layer
- [ ] Layer tắt không hiện trên preview.
- [ ] Ảnh/chữ đè theo `order`. Phụ đề: hiện chữ của Transcript và/hoặc Dịch, mỗi layer kiểu chữ + vị trí riêng.
- [ ] Làm mờ chỉ áp lên video gốc.

## T3.8 Nghiệm thu
- [ ] vitest + Chrome: bật/tắt, khóa, đổi thứ tự, thêm/xóa layer, sửa trong modal, tải lại trang vẫn giữ.
- [ ] Test 409: một tab dịch xong (BE thêm layer) trong khi tab khác đang sửa.
- [ ] Mọi chữ mới qua `t()`, không màu cứng, không inline layout style.

## Xong khi
Sửa layer nào cũng lưu DB, tải lại trang vẫn đúng, preview khớp trạng thái layer.
