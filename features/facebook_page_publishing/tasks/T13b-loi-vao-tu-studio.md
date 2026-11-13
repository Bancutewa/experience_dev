# T13b: Lối vào đăng Facebook từ Studio

> Phụ thuộc: T13. User chốt 2026-11-13 (V4 = a): tách khỏi T13 để không sửa nhiều module cùng lúc. Mock: `../T13-studio-dang-facebook-v2.png`.

## Việc
Trong hộp "Xuất video" của Studio (desktop) / màn "Xuất video" mobile, khi đã có bản render: thêm khối "Đăng lên Facebook tự động" với nút **Đăng / Hẹn giờ** mở `/publishing` với video được chọn sẵn (project + bản render). Không đổi backend.

## Checklist
- [ ] Chốt cách truyền video (đề xuất: `/publishing?tab=post&project={id}&render={operation_id}`)
- [ ] Code + test
- [ ] Kiểm tra Chrome

## Xong khi
Từ Studio bấm Đăng / Hẹn giờ → form tạo bài đã chọn đúng project + bản render.
