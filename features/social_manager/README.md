# Social manager: liên kết + đăng bài (Facebook, Instagram, Threads)

Trang `/publishing` của 4KStudio (repo `tool-reup-video`): liên kết Page / nick / hồ sơ vào tài khoản 4KStudio rồi đăng / hẹn giờ bài lên đó. Một Meta App cho cả 3 nền tảng.

| Thư mục / file | Nội dung |
|---|---|
| [meta-app-setup.md](meta-app-setup.md) | **Cấu hình Meta App từ đầu đến cuối** (use case, quyền, redirect, callback, env, thử ở máy dev, mở Live) |
| [deauth-deletion-test.md](deauth-deletion-test.md) | Kịch bản test thật gỡ app / xoá dữ liệu (Facebook, Threads, Instagram) |
| [facebook_page_publishing/](facebook_page_publishing/README.md) | Plan, task T00–T23, mockup: liên kết Page + đăng video / bài viết |
| [instagram_publishing/](instagram_publishing/README.md) | Plan, task, nghiệm thu (`done_instagram_chua_lam_deauth_delete.md`), proxy callback, script đọc `signed_request` |
| [threads_publishing/](threads_publishing/README.md) | Nghiên cứu, quyết định T1–T9, topic + chuỗi bài, script thử OAuth / đăng bài |

Doc vận hành nằm trong repo code: `tool-reup-video/docs/ops/{facebook,instagram,threads}-publishing.md`.

PR: #299 (Facebook), #316 (Instagram), #317 (Threads + form theo tab) → nhánh `social-manager`.
