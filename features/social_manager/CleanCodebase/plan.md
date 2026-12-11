# Plan: Tổ chức lại code Publishing + Integrations (backend)

> Branch: `refactor/clean-codebase-publishing`, tách từ `eb1bdcf1` của `refactor/clean-codebase-studio`; đã fast-forward vào `refactor/clean-codebase-studio` và push (2026-12-11), PR studio → `feat/studio-timeline-v2`.
> Script kiểm tra dùng khi làm: `tools/` (xem mục 8).
> Phạm vi: **chỉ tổ chức lại code, không đổi tính năng**. URL, request, response, status code, redirect query giữ nguyên.

## 1. Đã chốt với owner (2026-12-11)

- **Gom mọi router đăng bài vào `api/publishing/`.** Router đăng bài (`api/publishing.py`) nằm ở gốc folder. Router liên kết tài khoản của từng nền tảng nằm trong `api/publishing/integrations/<platform>.py`. Thêm nền tảng mới = thêm một file trong `integrations/`.
- **Giữ nguyên phần lặp giữa các router nền tảng.** Đây là chủ đích: mỗi nền tảng đọc được trọn trong một file, sửa một nền tảng không đụng các nền tảng còn lại. Không viết router factory, không gộp `_back_to_publishing`, `_signed_*_user_id`, `callback`…
- **Ở service chỉ gộp phần lặp thật:** thân hàm giống nhau, không mang logic riêng của nền tảng. Hàm chỉ *giống hình dạng* (cùng luồng nhưng gọi Graph API khác, log khác, JSON khác) thì giữ nguyên ở từng nền tảng.

## 2. Vấn đề hiện tại

### 2.1. Router đăng bài `api/publishing.py` (340 dòng)

| Vấn đề | Chi tiết |
|---|---|
| Pydantic khai báo trong router | `ThreadPartIn`, `_ProjectVideo`, `PublishJobCreate`, `PublishJobUpdate`, `PublishUploadCreate`, `PublishUploadComplete`, các alias `MediaKeys`, `TopicTag`, `ThreadParts` |
| Presenter trong router | `job_json`, `_part_json`, `job_status_json`, `_iso`, `_signed`. Không nơi nào khác import |
| Lặp trong file | `job_json` tự gọi `get_asset_storage().presign_get(...)` 2 lần dù đã có `_signed` |
| Phụ thuộc sai chỗ | Import `raise_roi_preview_billing_http` từ `application/roi_preview_billing.py`. Hàm này raise `HTTPException` ngay trong tầng application (trái quy ước "application không dùng `HTTPException`" của plan Studio), và dùng chung cho ROI preview + publishing |
| try/except lặp | `except PublishError → _publish_http` ở 9 endpoint, `except (InsufficientCreditsError, ChargeIdempotencyConflictError, PricingError)` ở 3 endpoint |
| Router tự validate | `update_publish_job` tự raise `HTTPException(422, invalid_update)` khi `social_account_id` / `scheduled_at` gửi `null` |

### 2.2. Service: đo phần lặp

So từng hàm cùng tên giữa 3 nền tảng (bỏ docstring, `difflib` ratio). Đo ngày 2026-12-11.

**Lặp thật → gộp**

| Hàm | Ở đâu | Độ giống | Ghi chú |
|---|---|---|---|
| `_reattach_posts` | `facebook/link.py`, `instagram/link.py`, `threads/link.py` | 1.00 | Giống từng dòng |
| `_cancel_scheduled_posts` / `_cancel_scheduled` (threads) | 3 file `link.py` | 0.94 | Facebook có thêm `if not connection_ids: return`. Giữ guard này trong bản gộp (chỉ tránh 1 query rỗng) |
| `_remove_connections` | `facebook/link.py`, `threads/link.py` | 0.99 | Khác mỗi tên hàm cancel bên trong |
| Phần query trong `get_link` (connections → accounts → `published` count) | 3 file `link.py` | 0.82–0.98 | Chỉ gộp phần đọc DB. Phần ghép dict **giữ ở từng nền tảng** (Facebook trả `pages` + `page_url`, Instagram/Threads trả `accounts` + `profile_url`; Threads gọi `_refresh_expiring` giữa chừng) |
| `_error_kind` | `facebook/graph.py`, `threads/graph.py` | 1.00 | Mã lỗi Meta dùng chung |
| `_facebook_time` / `_instagram_time` / `_threads_time` | 3 file `publisher.py` | 1.00 | Cùng parse `%Y-%m-%dT%H:%M:%S%z` |
| `_Ends` | `instagram/publisher.py`, `threads/publisher.py` | 1.00 | Exception nội bộ có `code`, `message` |

**Giống hình dạng → giữ nguyên**

| Hàm | Lý do giữ |
|---|---|
| `claim_link_session` (×3) | Wrapper 1 dòng theo `LINK_PROVIDER`. Router gọi theo module nền tảng |
| `FacebookLinkError` / `InstagramLinkError` / `ThreadsLinkError` | Router bắt riêng từng class, mỗi class ứng với `?<platform>_error=` |
| `_token_answer` (fb, ig) | Gọi Graph API khác nhau (`get_me` / `get_business_id`) |
| `_token_from` (fb, threads) | Raise exception class khác nhau |
| `_username`, `_profile_url` (ig, threads) | 2 dòng, URL khác nhau theo nền tảng |
| `start_link`, `complete_link`, `save_link`, `_write_link`, `disconnect_connection`, `deauthorize`, `drop_removed_links` | Độ giống 0.12–0.79, mỗi nền tảng có luật riêng |
| `_already_out`, `_went_out`, `_find_posted`, `_publish`, `_wait`, `_permalink` (ig, threads publisher) | Cùng luồng nhưng gọi module graph khác, log khác |

## 3. Cấu trúc đích

```
backend/app/
├── api/
│   ├── _utils.py                  # + billing_http(exc): ← raise_roi_preview_billing_http
│   └── publishing/
│       ├── __init__.py            # router gộp: publishing.router + integrations.router. main.py chỉ include cái này
│       ├── publishing.py          # ← api/publishing.py: /api/publishing/uploads, /jobs/*
│       └── integrations/
│           ├── __init__.py        # router gộp các nền tảng. Docstring: router cố ý viết lặp, thêm nền tảng = thêm file
│           ├── facebook.py        # ← api/integrations_facebook.py, giữ nguyên thân file
│           ├── instagram.py       # ← api/integrations_instagram.py, giữ nguyên thân file
│           └── threads.py         # ← api/integrations_threads.py, giữ nguyên thân file
│
├── schemas/publishing/
│   └── publishing.py              # request (đang inline trong router) + response DTO
│
└── services/publishing/
    ├── job_view.py                # MỚI: build response DTO từ PublishJob (← job_json, job_status_json, _part_json, _iso, _signed)
    ├── linked_accounts.py         # MỚI: reattach_posts, cancel_scheduled_posts, remove_connections, user_connections, accounts_with_counts
    ├── meta_api.py                # MỚI: error_kind, RATE_LIMIT_CODES, parse_meta_time
    ├── base.py                    # + JobEnds (← _Ends của instagram/threads publisher)
    ├── facebook/ instagram/ threads/   # giữ nguyên folder, chỉ thay phần lặp bằng lời gọi sang file chung
    └── ...
```

Ghi chú:

- `get_link` của Threads cần chen `_refresh_expiring(db, conns)` giữa bước lấy connection và bước lấy account, nên phần query tách 2 hàm: `user_connections(db, user_id, platform)` và `accounts_with_counts(db, conns)`. Mỗi `get_link` gọi 2 hàm rồi tự ghép dict như cũ.
- **Chiều import:** `<platform>/link.py → linked_accounts → core`. Thử import `core` ở đầu file; nếu có vòng import thật thì giữ lazy import trong `cancel_scheduled_posts` như hiện tại, ghi chú lý do.
- **Response theo cách Studio đã chốt** (`schemas/projects/projects.py` + `services/projects/project_view.py`):
  - DTO khai báo trong `schemas/publishing/publishing.py`: `ThreadPartResponse`, `PublishJobResponse`, `PublishJobStatusResponse`, `PublishJobListResponse` (`{"jobs": [...]}`), `PublishJobStatusListResponse`.
  - `services/publishing/job_view.py` build DTO từ `PublishJob`: `job_response(job)`, `job_status(job)`, `list_jobs(...)`, `job_statuses(...)`. Ký URL (`presign_get`) nằm ở đây, không nằm trong schema.
  - Router khai báo `response_model=` và trả `dto_response(...)` (`api/_utils.py`), encode giống hệt dict hiện tại.
  - `scheduled_at`, `created_at`, `published_at` khai báo `str | None` để giữ đúng format `isoformat() + "Z"`. `video_url` / `image_urls` vẫn là signed URL.
  - Không còn file "presenter" riêng.

## 4. Các bước

Mỗi bước là một commit, test xanh trước khi sang bước tiếp theo.

### Bước 0: Baseline

- [x] `python -m scripts.export_openapi` → lưu `openapi.before.json`
- [x] `python -m pytest -q -n auto tests/test_facebook_* tests/test_instagram_* tests/test_threads_* tests/test_publishing_registry.py tests/test_roi_preview.py` → ghi lại kết quả _(736 passed; cần `POSTGRES_TEST_URL` trỏ cổng 5433, xem mục 7)_

### Bước 1: Dời router vào `api/publishing/`

- [x] `git mv api/publishing.py api/publishing/publishing.py`
- [x] `git mv api/integrations_{facebook,instagram,threads}.py api/publishing/integrations/{facebook,instagram,threads}.py`, **không sửa thân file**, chỉ sửa docstring nhắc đường dẫn cũ
- [x] `api/publishing/integrations/__init__.py` gộp 3 router nền tảng; `api/publishing/__init__.py` gộp router đăng bài + integrations
- [x] `main.py`: bỏ 4 import + 4 `include_router`, thay bằng `api.publishing.router`. Giữ thứ tự include cũ (facebook, instagram, threads, publishing)
- [x] Sửa tên logger trong test: `tests/test_facebook_callbacks.py` (2 chỗ `app.api.integrations_facebook`), `tests/test_threads_link_api.py` (1 chỗ `app.api.integrations_threads`)
- [x] Kiểm tra `tests/test_api_import_boundaries.py` có key nào theo đường dẫn cũ không
- [x] Diff OpenAPI phải bằng 0 _(commit `2711f143`)_

### Bước 2: Làm mỏng router đăng bài

- [x] Trước khi sửa: viết test snapshot gọi `GET /jobs`, `GET /jobs/status`, `POST /jobs`, `PATCH /jobs/{id}` cho một bài Facebook, một bài Instagram và một chuỗi Threads, lưu response JSON làm mốc _(làm bằng script so output presenter cũ với `job_view` + `dto_response` trên 4 kiểu bài; endpoint vẫn do test publish hiện có phủ)_
- [x] Chuyển Pydantic request sang `schemas/publishing/publishing.py`
- [x] Khai báo response DTO trong `schemas/publishing/publishing.py` (mục 3)
- [x] Tạo `services/publishing/job_view.py` build DTO, thay `job_json`, `job_status_json`, `_part_json`, `_iso`, `_signed` trong router. Ký URL qua một hàm `_signed` duy nhất (bỏ 2 chỗ gọi `presign_get` trực tiếp)
- [x] Router khai báo `response_model=` và trả `dto_response(...)`
- [x] So snapshot: **phải trùng từng field**, kể cả field `None`, list rỗng, format thời gian
- [x] Chuyển `raise_roi_preview_billing_http` từ `application/roi_preview_billing.py` sang `api/_utils.py` (tên `raise_billing_http`), sửa import ở `api/projects/studio/roi_preview.py` và `api/billing.py` nếu có dùng. Bỏ `HTTPException` khỏi `roi_preview_billing.py` _(`api/billing.py` không dùng hàm này)_
- [x] Gom khối try/except lặp trong `publishing.py` thành một helper map lỗi trong file (`PublishError` → `_publish_http`, lỗi billing → `billing_http`). Đây là lặp trong một file, không phải lặp giữa các nền tảng _(context manager `_http_errors(billing=...)`)_
- [x] Kiểm tra `null` cho `social_account_id` / `scheduled_at` chuyển vào validator của `PublishJobUpdate` **chỉ khi** giữ được đúng body lỗi `{"code": "invalid_update", "field": ...}` status 422. Không giữ được thì để nguyên trong router _(không giữ được → để nguyên)_
- [x] Diff OpenAPI: chỉ được thêm/đổi phần schema response; test `test_no_token_in_job_json` xanh _(commit `1f220e60`)_

### Bước 3: `linked_accounts.py`

- [x] Tạo `services/publishing/linked_accounts.py` với các hàm ở mục 3 _(`core` import được ở đầu file, không có vòng import)_
- [x] Thay `_reattach_posts`, `_cancel_scheduled_posts` / `_cancel_scheduled`, `_remove_connections` trong 3 `link.py` bằng lời gọi sang file chung. Xoá bản private cũ, không để alias
- [x] `get_link` của 3 nền tảng dùng `user_connections` + `accounts_with_counts`, phần ghép dict giữ nguyên
- [x] Facebook `_drop_connections` (revoke trước rồi mới xoá) **giữ riêng**, chỉ đổi lời gọi cancel bên trong
- [x] pytest các test link/publish xanh _(702 passed; OpenAPI không đổi; commit `632c79e4`)_

### Bước 4: `meta_api.py` và `JobEnds`

- [x] `meta_api.error_kind(code)` thay `_error_kind` ở `facebook/graph.py` và `threads/graph.py`. `RATE_LIMIT_CODES` chuyển theo
- [x] `meta_api.parse_meta_time(value)` thay 3 hàm `_*_time` trong publisher
- [x] `base.JobEnds` thay `_Ends` ở `instagram/publisher.py` và `threads/publisher.py`
- [x] pytest xanh _(702 passed; OpenAPI không đổi; commit `5c6dda11`)_

### Bước 5: Dọn dẹp

- [x] Cập nhật `docs/architecture/backend.md`: vị trí `api/publishing/`, cách thêm nền tảng mới (file router trong `api/publishing/integrations/` + folder trong `services/publishing/<platform>/` + `register_platform`) _(commit `dd46ec98`)_
- [x] `./scripts/test-all.sh` xanh _(chạy `-n 4`: backend 7957 passed, 40 failed + 3 errors đều là lỗi có sẵn hoặc `Address already in use`, chạy lại riêng thì xanh; frontend build xanh; frontend test 3028 fail do Node 26 — `localStorage` của Node che jsdom, branch không sửa file frontend nào)_

## 5. Rủi ro

| Rủi ro | Cách chặn |
|---|---|
| Đổi thứ tự include làm đổi thứ tự trong OpenAPI | Include theo đúng thứ tự cũ, diff OpenAPI |
| Callback URL đã khai trong Meta / Threads App Settings bị đổi | Prefix nằm trong từng router nên URL không đổi; test callback phải xanh |
| Đổi sang DTO làm đổi JSON trả về (`None`, format thời gian, thứ tự field) | Snapshot ở đầu Bước 2 + `dto_response` encode như dict; test publish của 3 nền tảng |
| Gộp `get_link` làm đổi thứ tự hoặc thiếu field | Test `test_*_link_api.py`; giữ nguyên `order_by` |
| Vòng import khi `linked_accounts` import `core` | Giữ lazy import nếu có vòng thật |

## 6. Ngoài plan

- `services/publishing/uploads.py` import ngược `application/` (`media_access`, `direct_upload`)
- Frontend: `api/{facebook,instagram,threads}Integration.ts`, `PostForm.tsx` (978 dòng)

## 7. Ghi chú khi chạy (2026-12-11)

- Test cần `POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test` (Postgres của compose); cổng 5432 mặc định là một Postgres khác.
- Trên Windows, `-n auto` làm hết cổng tạm (`Address already in use`); dùng `-n 4`.
- Lỗi có sẵn trên branch, không thuộc plan này: 38 test fail ở cả code trước Bước 1 (phần lớn đặc thù Windows), và `tests/test_bilibili_vip.py` import `is_video_preview` không còn tồn tại.
- Test frontend trên Node 26: `localStorage` của Node che jsdom làm mọi test fail; chạy với `NODE_OPTIONS=--no-experimental-webstorage` (hoặc Node 22 LTS).

## 8. Script kiểm tra (`tools/`)

Chạy từ `backend/` bằng `.venv/Scripts/python.exe`:

- `snapshot_publishing.py before|after <out.json>` — chụp JSON trả về của bài đăng (4 kiểu: video Facebook, ảnh Instagram, chuỗi Threads có file, Threads rỗng) trước và sau khi đổi sang DTO; so 2 file bằng `cmp`, phải trùng từng byte. Storage được giả lập để URL ký cố định.
- `openapi_diff.py <before.json> <after.json>` — liệt kê path / method / response và component schema bị đổi giữa hai bản OpenAPI.
- `run_ids.py <ids.txt>` — chạy một danh sách node id pytest (mỗi dòng một id). Cần thiết vì `pytest-xdist` không nhận `@file`. Bản hiện tại chạy tuần tự (`-p no:xdist`); chạy hai checkout cùng lúc sẽ giẫm schema `pytest_master`, nên chạy lần lượt.

## 9. Kinh nghiệm

- **Hỏi owner trước khi gộp code lặp theo nền tảng.** Owner cố ý giữ 3 router integrations lặp để mỗi nền tảng đọc trọn trong một file. Chỉ gộp hàm giống hệt (đo bằng `difflib` trên thân hàm, bỏ docstring), giữ riêng hàm chỉ giống hình dạng.
- **Presenter `*_json()` không phải lớp riêng**: đổi thẳng sang response DTO trong `schemas/<module>/` + file `*_view.py` trong service dựng DTO (ký URL, đổi tên field), router trả `dto_response(...)` để JSON không đổi.
- **So lỗi với baseline**: full suite trên Windows có sẵn ~38 test fail và lỗi cạn port; lấy danh sách test lỗi, chạy lại trên một `git worktree` ở commit trước khi sửa (chép thêm 3 file Windows-only đang skip-worktree), so hai danh sách.
