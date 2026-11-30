# T14: Kiểm thử toàn bộ + quay video + nộp App Review

> Phụ thuộc: T13c (T13b tạm dừng, không chặn T14). **Việc cuối cùng** (user chốt 2026-11-12): chỉ quay video và nộp khi chức năng + giao diện đã xong và test ổn. Chuyển từ T11.
>
> Plan ghi 2026-11-13, user: "trước mắt cứ ghi vào t14 đi, tôi sẽ triển khai sau". Chưa bắt đầu.
>
> **Trạng thái 2026-11-30:** đã dựng xong 3 video (Facebook, Instagram, Threads, đủ 10 quyền), đang điền hồ sơ App Review (Data handling, Reviewer instructions), chưa nộp. App đang Published nhưng quyền chưa duyệt. Chi tiết: [meta-app-setup.md Bước 8](../../meta-app-setup.md#bước-8-app-review-và-mở-cho-người-thật).

## Checklist

- [ ] Giai đoạn 1: kiểm thử toàn bộ luồng trên bản cuối
- [ ] Giai đoạn 2: điều kiện bắt buộc với Meta (O1, Tech Provider, Privacy/ToS/icon, domain + URL callback, Ready to test)
- [ ] Giai đoạn 3: chốt O3 (giải trình nội dung "reup")
- [ ] Giai đoạn 4: quay video + viết hồ sơ + nộp App Review xin Advanced Access 4 quyền ([01 §9](../01-cai-dat-meta-app.md#9-trước-khi-mở-cho-người-dùng-thật-live))

## Xong khi
Đã nộp App Review.

## Trạng thái test trước T14 (2026-11-13, sau T13c + sửa `bytes_transferred`)

- Test Facebook (backend + frontend) pass; build frontend pass.
- Toàn bộ backend: 39 test lỗi, chạy lại trên commit T12 (`dc18f54f`) cũng lỗi y hệt → có từ trước, không thuộc tính năng này (download, audio, xiaohongshu, oauth…). `test_bilibili_vip.py` không import được (`is_video_preview` không còn). Thêm ~40 test chỉ lỗi khi chạy song song (`-n auto`), chạy riêng thì pass.
- Frontend: 5 lỗi cũ trên Windows (thumbnail, MobileShell logout, robots/sitemap ×2, DownloadSingle VIP).

## Giai đoạn 1: kiểm thử toàn bộ trên bản cuối

- [ ] Liên kết Facebook → chọn Page → huỷ liên kết → liên kết lại.
- [ ] Đăng ngay **Reels** (cần 1 video ≤ 90 giây, tỉ lệ 9:16) và **video thường**; xem thanh tiến độ (T13c).
- [ ] Hẹn giờ → sửa bài hẹn → huỷ bài hẹn; bài hẹn tự đăng đúng giờ.
- [ ] Báo lỗi: thiếu credit, video sai chuẩn Reels, Page mất quyền (nút "Liên kết lại").
- [ ] Giao diện mobile (390 px): 3 tab, thư viện chọn video dạng sheet, lịch sử dạng thẻ + thanh tiến độ.

## Giai đoạn 2: điều kiện bắt buộc với Meta (phần lớn ngoài code)

1. [ ] **O1 – Business verification**: chọn công ty đứng tên (giấy phép, domain, SĐT). Mất vài tuần → nộp sớm, làm song song.
2. [ ] **Become a Tech Provider** trên Dashboard.
3. [ ] **Privacy Policy URL + Terms of Service URL + icon app**.
4. [ ] **Deploy lên domain thật**; điền Deauthorize + Data Deletion URL (T06) vào Meta App ([01 §5.1](../01-cai-dat-meta-app.md#51-settings)).
5. [ ] Bấm **Ready to test** cho từng use case.

## Giai đoạn 3: chốt O3 (giải trình nội dung "reup")

- Đề xuất (chờ user chốt): 4KStudio giúp người dùng đăng **video của chính họ / họ có quyền đăng** lên Page họ quản lý; dẫn cơ chế có sẵn: tạo project phải xác nhận có quyền với nội dung (`rights_confirmed`).
- Video quay chỉ dùng nội dung tự làm.

## Giai đoạn 4: quay video + hồ sơ nộp

**Kịch bản quay** (1 video, chia đoạn theo quyền):
1. Đăng nhập 4KStudio.
2. Tab Liên kết → đăng nhập Facebook → chọn Page (`pages_show_list`, `business_management`).
3. Danh sách Page hiện ra (`pages_read_engagement`).
4. Chọn video → caption → Đăng ngay → thanh tiến độ → "Đã đăng" (`pages_manage_posts`).
5. Mở bài trên Page Facebook.
6. Hẹn giờ 1 bài; huỷ liên kết.

**Hồ sơ:**
- Mô tả từng quyền bằng tiếng Anh: dùng để làm gì, ở bước nào trong video.
- Hướng dẫn cho người duyệt từng bước + tài khoản test 4KStudio (mật khẩu user tự điền, không ghi vào tài liệu).

**Cần xác minh với tài liệu Meta khi làm (🔍):**
- Video có phải quay bằng giao diện tiếng Anh, hay chỉ cần chú thích tiếng Anh (app có sẵn tiếng Anh → đề xuất quay tiếng Anh).
- Người duyệt có bắt buộc tự vào thử app trên domain thật không (nếu có thì không nộp từ localhost được).

## Cần user quyết

1. O1: công ty nào đứng tên; đã có Privacy Policy / Điều khoản / domain chưa.
2. Quay ở đâu: bản deploy domain thật (đề xuất) hay localhost.
3. O3: dùng cách giải trình ở Giai đoạn 3 không.
