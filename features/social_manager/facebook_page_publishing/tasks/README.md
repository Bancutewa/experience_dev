# Tasks: Liên kết Facebook Page + Tự động đăng bài

> Plan đầy đủ: [`../README.md`](../README.md), [01](../01-cai-dat-meta-app.md), [02](../02-lien-ket-facebook.md), [03](../03-tu-dong-dang-bai.md), [04](../04-thu-nghiem-va-lo-trinh.md).
> Repo `tool-reup-video`, nhánh `feat/facebook-page-publishing` (từ `develop`).
> **Commit khi user bảo.** Xong mỗi task thì dừng, user đọc diff. Không commit 3 file vá Windows (`compute_services/utils/cache.py`, `pipeline/asr_job_metrics.py`, `services/download/artifact_cleanup.py`) và `backend/.env`.
> **Backend trước UI.** Làm hết GĐ1 (liên kết) trước. GĐ2+ chỉ làm khi đã chốt P1–P6.

## Tiến độ

Ký hiệu: ⬜ chưa làm · 🔄 đang làm · ✅ xong · ⏸ chờ chốt/chờ user

### GĐ1: Liên kết Facebook (đã chốt K1–K3)

| Task | Nội dung | Phụ thuộc | Verify chính | Trạng thái | Commit |
|---|---|---|---|---|---|
| [T00](T00-chuan-bi.md) | Chuẩn bị: nhánh, baseline test | — | có số test fail sẵn BE/FE | ✅ | — |
| [T01](T01-thu-nghiem-tay.md) | Thử tay token bằng Graph API Explorer | Meta App ✅ | ghi kết quả vào 02/03 | ✅ (user) | — |
| [T02](T02-be-config-ma-hoa-graph.md) | BE: config + mã hoá token + gọi Graph API | T00 | pytest helper | ✅ | `bba93ae0` |
| [T03](T03-be-bang-du-lieu.md) | BE: model + migration `facebook_connections` (nay là `social_connections`), `social_accounts` | T02 | alembic + pytest | ✅ | `c5d8123c` |
| [T04](T04-be-connect-callback.md) | BE: `connect` + `callback` (K1–K3) | T01, T03 | pytest + liên kết thật | ✅ | `c8a2eeab` |
| [T05](T05-be-danh-sach-huy-lien-ket.md) | BE: danh sách Page + huỷ liên kết | T04 | pytest | ✅ | `c1384f52` |
| [T06](T06-be-deauthorize-data-deletion.md) | BE: Deauthorize + Data Deletion callback | T03 | pytest `signed_request` | ✅ (điền URL khi deploy) | `13496854` |
| [T07](T07-fe-trang-publishing-lien-ket.md) | FE: `/publishing` nút liên kết + danh sách Page | T05 | vitest + Chrome | ✅ (mobile chưa kiểm Chrome) | `33cc57ba` |
| [T08](T08-docs-nghiem-thu-gd1.md) | Docs ops + nghiệm thu GĐ1 | T04–T07 | checklist cuối | ✅ (K1 thật chưa thử) | |

### GĐ2+: Đăng bài (P1–P6 đã chốt ở T09)

| Task | Nội dung | Phụ thuộc | Trạng thái |
|---|---|---|---|
| [T09](T09-chot-dang-bai.md) | Chốt P1–P6 (không code) | T01 | ✅ |
| [T10](T10-be-dang-ngay.md) | BE: `publish_jobs` + đăng ngay (thread trong Main) | T08, T09 | ✅ |
| [T11](T11-fe-dang-ngay-app-review.md) | FE: form đăng ngay + danh sách bài | T10 | ✅ |
| [T12](T12-hen-gio.md) | Hẹn giờ + lịch (credit, báo lỗi dùng lại T10) | T11 | ✅ |
| [T13](T13-lam-lai-giao-dien.md) | Làm lại giao diện `/publishing` (chốt v2: 3 tab) | T12 | ✅ |
| [T13c](T13c-thanh-tien-do-dang-bai.md) | Thanh tiến độ (%) khi đăng bài | T13 | ✅ |
| [T13b](T13b-loi-vao-tu-studio.md) | Lối vào Đăng / Hẹn giờ từ hộp Xuất video của Studio | T13 | ⏸ tạm dừng |
| [T15](T15-bo-reels.md) | Bỏ đăng Reels + `post_type`, mọi video đi `/videos` | T13c | ✅ `69a13ea5` |
| [T16](T16-tab-tao-bai-dang.md) | Làm lại tab Tạo bài đăng (preview phát video, Đăng ngay / ⋮, nhiều Fanpage, form gọn) — task con T16a, d–h | T15 | ✅ |
| [T17](T17-tab-lich-su.md) | Làm lại tab Lịch sử (theo ngày, bộ lọc, Thử lại / Nhân bản) — task con T17a–d (T17d số liệu làm sau) | T16 | ✅ a–c · T17d ⏸ |
| [T18](T18-tab-lien-ket.md) | Làm lại tab Liên kết (báo trước quyền, ⋮ ngắt liên kết, Mở Page) — task con T18a–c | T17 | ✅ T18a `655da011` · T18b `70083a39` · T18c `8c4ba16a` · T18d `01885d1f` `56a85898` |
| [T19](T19-nhieu-nick-facebook.md) | Liên kết nhiều nick Facebook (K1 đổi), bỏ cookie trình duyệt ở luồng liên kết | T18 | ✅ T19a `c66956d4` · T19b `d50140fe` |
| [T20](T20-stream-r2-len-facebook.md) | Đăng video: đọc từng đoạn 64 MB thẳng từ R2 lên Facebook, bỏ file tạm trên ổ cứng (đã thử và bỏ `file_url`) — task con T20a–c | T15 | ✅ |
| [T21](T21-chay-tiep-khi-khoi-dong-lai.md) | Đăng dở mà tắt server: lưu `upload_session_id` + offset, bật lại thì chạy tiếp (task con T21a–c) | T20 | ✅ |
| [T22](T22-file-url-duoi-1gb.md) | Video < 1 GiB đăng bằng `file_url`; khởi động lại thì tra `/{page}/videos` trước khi gửi lại | T21 | ✅ `7667d5e0` |
| [T23](T23-dang-tu-may-tinh.md) | Đăng video từ máy tính: upload thẳng lên R2 (`publish-uploads/`), không tạo project, chỉ phí đăng, tự xoá sau 24 h — task con T23a–d | T22 | ✅ T23a `614f3252` · T23b `cc34b02d` · T23c `54f2fea3` · T23d docs |
| [T24](T24-dang-bai-chu-va-anh.md) | Đăng bài viết: chỉ chữ / 1 ảnh / nhiều ảnh qua `POST /{page}/feed` (+ `/photos` `published=false`), `post_type` video/post, không có link — task con T24a–d | T23 | ✅ T24a `9c0ee801` · T24b `f9379cc6` · bỏ link `008d9b23` · T24c `a5f5b53f` · T24d ✅ (user) |
| [T25](T25-calendar-va-modal-tao-bai.md) | Trang Đăng bài dạng calendar (FullCalendar v7 + Tailwind), modal tạo bài, liên kết thành modal; BE tự nhận loại bài từ file (`media_keys`) — task con T25a–e | T24 | ✅ T25a `05501a96` · T25b `b311b6e7` · T25c `740dca8e` · T25d `d6491042` · T25e `9eff19a3` |
| [T26](T26-tinh-tien-upload-va-dang-bai.md) | Tách 2 khoản tiền: phí upload `facebook.upload` (MiB, trừ khi file lên R2 khớp dung lượng, cả video project) + phí đăng bài `facebook.publish` (1 bài × Page, giữ → trừ/hoàn) | T25 | ✅ đã làm (chưa commit) |
| [T14](T14-kiem-thu-app-review.md) | Kiểm thử toàn bộ + quay video + nộp App Review (**cuối cùng**) | T18 | ⬜ |

Thứ tự: T00 → T01 → T02 → T03 → T04 → T05 → T06 → T07 → T08 → (chốt) T09 → T10 → T11 → T12 → T13 → T13c → T15 → T16 → T17 → T18 → T19 → T20 → T21 → T22 → T23 → T24 → T25 → T26 → T14. T13b (Studio) tạm dừng (user 2026-11-13: "việc gì ra việc nấy"), làm sau, không chặn T14.

Giao diện v3 (user chốt 2026-11-16, thứ tự: Tạo bài đăng → Lịch sử → Liên kết): mockup [`../dang-facebook-tao-bai-preview-lich-v3.png`](../dang-facebook-tao-bai-preview-lich-v3.png), [`../dang-facebook-lich-su-v3.png`](../dang-facebook-lich-su-v3.png), [`../dang-facebook-lien-ket-v3.png`](../dang-facebook-lien-ket-v3.png).

**Đã chốt (2026-11-16):** không phân loại nội bộ (bỏ chuyên mục Facebook, tag, thư mục) · Q3 số liệu bài đăng tách task sau (T17d) · Q4 bỏ mục "Chi tiết bài đăng".

User chốt 2026-11-12: làm chức năng cốt lõi (T12) → làm lại giao diện (T13) → test ổn rồi mới quay video, nộp App Review (T14).

## Backend GĐ1 đã có (tóm tắt cho FE / T08)

**API** (`backend/app/api/integrations_facebook.py`, prefix `/api/integrations/facebook`):

| Route | Ai gọi | Kết quả |
|---|---|---|
| `GET ""` | SPA, cần JWT | `{ connected, connections: [{id, name, status, pages: [{id, name, avatar_url, status, page_url, published_count}]}] }` (T19), không có token |
| `DELETE ""` | SPA, cần JWT | 204. Thu hồi quyền trên FB (lỗi chỉ log), xoá connection + Page |
| `POST /connect` | SPA, cần JWT | `{ authorize_url }` (cookie `fb_link_browser` bỏ ở T19a). Chưa cấu hình → 503 `not_configured` |
| `GET /callback` | Facebook redirect | 302 về `/publishing?facebook=connected[&conflicts=n]` hoặc `?facebook_error=cancelled\|invalid_state\|missing_permission\|pages_taken[&owner=…]\|failed` |
| `POST /deauthorize` | Facebook (`signed_request`) | Connection + Page → `revoked`, xoá token, giữ dòng |
| `POST /data-deletion` | Facebook (`signed_request`) | Xoá connection + Page → `{ url, confirmation_code }` |
| `GET /data-deletion/status?code=` | Người dùng | `{ confirmation_code, status: "deleted" }` |

**Code (gom về một chỗ từ 2026-11-12):**
- `api/integrations_facebook.py`: mọi route Facebook. `router` (`/api/integrations/facebook`: liên kết + callback Meta) và `publishing_router` (`/api/publishing/jobs`: đăng bài, T10).
- `services/facebook/graph.py`: nơi duy nhất gọi Graph API (URL, `appsecret_proof`, phân trang, mã lỗi → `kind`, `parse_signed_request`, các bước upload / đăng). Không đụng DB.
- `services/facebook/link.py`: nghiệp vụ liên kết (state, K1–K3, mã hoá, `get_link`, `disconnect`, `deauthorize`, `delete_facebook_data`, `mark_needs_reconnect`).
- `services/facebook/publish.py`: nghiệp vụ đăng bài (kiểm tra, billing key `facebook.publish`, thread nền, polling, khôi phục khi restart).
- `models/social.py`, `models/publishing.py`: bảng.
- `services/social_token_crypto.py`: Fernet, key sinh từ `JWT_SECRET`.

Task T02–T06 ghi tên file cũ (`services/facebook_graph.py`, `services/facebook_link.py`) vì đó là tên lúc làm.

**Test:** `test_facebook_graph.py`, `test_social_models.py`, `test_facebook_link_api.py`, `test_facebook_callbacks.py`, `test_facebook_publish.py`.

## Quyết định đã chốt

- **GĐ2 (P1–P6):** xem [T09](T09-chot-dang-bai.md).

- **K1:** 1 user 4KStudio ↔ 1 tài khoản Facebook. Liên kết tài khoản khác → thu hồi + thay cái cũ.
- **K2:** Lưu Page có task `CREATE_CONTENT`. Page không còn → `revoked`, xoá token.
- **K3:** 1 Page chỉ thuộc 1 user. Trùng → bỏ qua Page đó, đếm `conflicts`, vẫn lưu Page còn lại. **Mọi Page đăng được mà user chọn đều đã có chủ** → không liên kết gì (`?facebook_error=pages_taken&owner=******abc@mail.com`), giữ nguyên liên kết cũ của user (2026-11-12, user chốt cách C). Email chủ Page che ở backend, chỉ lộ 3 ký tự cuối + tên miền.
- **Nick Facebook dùng chung:** 2 user 4KStudio có thể liên kết cùng 1 nick (Page khác nhau). Huỷ liên kết / K1 thay nick **không** gọi `DELETE /permissions` nếu còn user khác dùng nick đó (quyền cấp theo nick, thu hồi sẽ làm hỏng liên kết của họ).
- **Mã hoá token** (T02): không thêm `SOCIAL_TOKEN_ENCRYPTION_KEY`. Key Fernet = `urlsafe_b64(sha256("social-token:" + JWT_SECRET))`. Đổi `JWT_SECRET` → mọi người phải liên kết lại. Job đăng bài (T10) chạy trong Main nên dùng sẵn `JWT_SECRET` của Main.
- **Lỗi Graph** (T02): `190` → `token`; `10`, `200–299` → `permission`; còn lại → `other`. `token`/`permission` → `needs_reconnect`. T10 thêm kind rate-limit (`4`, `17`, `32`, `613`).
- **State liên kết** (T03/T04): dùng lại `oauth_sessions`, `provider = "facebook_link"`, không đổi schema. PKCE + cookie `fb_link_browser` (path `/api/integrations/facebook`). Callback Google từ chối state không phải provider đăng nhập.
- **Thiếu quyền** (T04): thiếu `pages_show_list` / `pages_read_engagement` / `pages_manage_posts` → `missing_permission`, không lưu gì.
- **`pages[].id`** (T05) là id nội bộ `social_accounts`, không phải id Page Facebook.
- **`needs_reconnect`** (T05) chỉ đánh dấu Page; connection không đổi.
- **Data deletion** (T06): không lưu `confirmation_code` (xoá chạy ngay trong callback, code chỉ ghi log). Xử lý mọi connection cùng `remote_user_id` (ID Facebook). Thiếu App Secret → từ chối mọi `signed_request`.

## Việc song song, không code (owner)

- [ ] O1: chọn công ty, nộp **Business verification** (mất vài tuần, nộp càng sớm càng tốt)
- [ ] O2: ai giữ admin Meta App + App Secret
- [ ] O3: cách giải trình "reup video" với Meta
- [ ] Privacy Policy URL + Terms of Service URL + app icon (bắt buộc trước khi Live)
- [ ] Become a Tech Provider ([01 §9](../01-cai-dat-meta-app.md#9-trước-khi-mở-cho-người-dùng-thật-live))
- [ ] Khi có domain prod: điền Deauthorize + Data Deletion URL vào Meta App ([01 §5.1](../01-cai-dat-meta-app.md#51-settings))

## Baseline test (T00, HEAD `a636a5b5`)

| Bộ test | Kết quả trước khi sửa |
|---|---|
| BE `pytest -q -n auto` | 40 failed + 1 error ([danh sách](be-baseline-failed.txt)). Thêm 3 fail có sẵn phát hiện ở T03, 2 fail trong `test_oauth.py` |
| FE `npx vitest run` | 5 failed (lỗi riêng Windows) |
| FE `npm run build` | pass |

Cách chạy trên máy này: Postgres test ở cổng **5433** (`POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test`), vitest cần `NODE_OPTIONS=--no-experimental-webstorage`. Chạy `-n auto` có nhiễu do thứ tự; file nghi ngờ thì chạy lại tuần tự.
