# P12: Nghiệm thu toàn bộ

> Phụ thuộc: P0–P11.

**Mục tiêu:** kiểm tra cả tính năng bằng test tự động, Chrome và render thật. Ghi kết quả vào plan, rồi **dừng để user review diff và tự commit**.

## Checklist

### Test tự động (so với baseline P0)
- [ ] BE `python -m pytest -q -n auto`: không có test fail mới. Test nghi ngờ thì chạy lại riêng.
- [ ] FE `npx vitest run`: không có fail mới (ngoài 2 test `seoCrawlFiles` có sẵn)
- [ ] FE `npm run build` pass

### Chrome (desktop)
- [ ] Thanh công cụ có "Chèn chữ", "Chèn ảnh"; không còn "Logo"
- [ ] Thêm 3 chữ + 3 ảnh, mỗi cái thời gian khác nhau
- [ ] Kéo và resize chữ/ảnh ở tab của nó, loại kia không mất
- [ ] Chữ có nền / viền / preset / chữ dài xuống dòng: trông như phụ đề cùng style
- [ ] Tua video ở tab khác: chữ và ảnh ẩn/hiện đúng thời gian
- [ ] Căn chỉnh X/Y đúng cho cả vùng không phải vùng đầu
- [ ] Để 1 ảnh trống rồi bấm render → báo "Ảnh #n chưa có file", thẻ được chọn, không có request render (xem tab Network)
- [ ] Project có logo chữ cũ: mở ra đúng cỡ, mở lại lần 2 **không nhỏ đi**
- [ ] Tab Phụ đề vẫn như trước (style, kéo dọc)
- [ ] Console không có lỗi

### Chrome (mobile, thu nhỏ cửa sổ)
- [ ] 2 tab mới, thêm/sửa chữ và ảnh, kéo được

### Render thật
- [ ] Video xuất ra: chữ đúng vị trí, style, xuống dòng; ảnh đúng vị trí, cỡ; cả hai đúng thời gian
- [ ] Thứ tự lớp: phụ đề → chữ → ảnh → watermark
- [ ] Tắt phụ đề vẫn ra chữ chèn
- [ ] Tài khoản free: watermark vẫn có
- [ ] So ảnh chụp preview với khung hình video ở cùng thời điểm (ít nhất 3 thời điểm)

### Profile
- [ ] Tạo profile 2 chữ + 2 ảnh → 2 key ảnh khác nhau trên storage
- [ ] Tạo project từ profile → ảnh là asset của project
- [ ] Đổi 1 ảnh trong profile → project đã tạo không đổi
- [ ] Xoá profile → project vẫn render đủ ảnh
- [ ] Project nguồn (nơi lưu profile) không bị trỏ sang key profile
- [ ] Chọn profile trong modal Setting cho project đang mở → ảnh là asset của project (endpoint `profile-logos`); sửa profile sau đó, project không đổi

### Đóng lại
- [ ] Ghi bảng "Nghiệm thu" vào `Multi_Texts_Images.claude.md` (theo mẫu `../fliphorizontal.claude.md`), kèm các test fail có sẵn không liên quan
- [ ] Ghi chú deploy: worker deploy cùng lúc hoặc trước Main (P4)
- [ ] Cập nhật trạng thái các phase trong README
- [ ] ⏸ Dừng. User đọc diff và tự commit.
