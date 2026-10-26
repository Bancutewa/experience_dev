claude --resume 28951077-712f-444a-9142-1aab64b417e9
# Khôi phục mint worker + identity pool, gắn flow tải `identity` cho Douyin — Plan

> Ngày lập: 2026-10-26 · Repo: `tool-reup-video` · Nhánh: **`feat/restore-mint-worker-douyin-identity`** (tách từ `develop`, sau PR #248 `78ddf922`)
> Nguồn code cũ: commit **`4a2d82c1~1`** (cha của `4a2d82c1` "Feat/aplly tikhub for remove cookies (#238)", commit đã xoá cụm này).
> Kiến trúc đích: `features/clean_download_flow/single_batch_flow_current.md`.
> Trạng thái: **plan chờ owner chốt, chưa code.** Đường dẫn backend tính từ `backend/app/`.

---

## 0. Quyết định đã chốt (owner 2026-10-26)

| # | Câu hỏi | Chốt |
|---|---|---|
| 1 | Nền tảng | **Khôi phục đủ** mint worker + identity pool cho cả 3 nền tảng cũ (Douyin, TikTok, Bilibili): mint, import, test, ký, probe giữ nguyên. **Chỉ Douyin** được gắn vào `DOWNLOAD_METHODS` + handler. TikTok / Bilibili mint và test được nhưng **không** dùng để tải |
| 2 | Tên flow | **`identity`** (`DownloadFlow.IDENTITY`). Nhãn admin: "Identity (mint worker)" |
| 3 | Import cookie tay (`/preview`, `/import`, `AdminIdentityImportDialog`) | **Giữ** |
| 4 | Cách làm | **`git checkout 4a2d82c1~1 -- <path>`** rồi chỉ sửa chỗ buộc phải sửa (file đã bị xoá / đổi tên ở `develop`, lớp chọn chiến lược cũ). Không viết lại, không cắt bớt nền tảng |
| 5 | Tên nhánh | `feat/restore-mint-worker-douyin-identity`: nói đủ 2 việc của nhánh: khôi phục mint worker, và gắn flow `identity` cho Douyin |
| 6 | Identity đăng nhập (import có session cookie) có được dùng để tải không | **Không, giữ y code cũ.** Pool tải tự động chỉ mượn identity **khách** (`authenticated=False`, `store._lock_pool_candidate`). Import vẫn nhận cookie đăng nhập như cũ (dialog có sẵn cảnh báo "nhạy như mật khẩu", cột "Đã đăng nhập"); identity đó chỉ dùng được cho nút "Test" (mượn theo id). Không thêm ghi chú hay sửa UI cho điểm này |

Hệ quả kéo theo (không cần hỏi lại):

- Flow chọn ở admin **Download > Nguồn tải** (`DOWNLOAD_METHODS` + `pick_flow`). **Không** khôi phục lớp chọn chiến lược cũ (`identity/flow.py`, `identity/access.py`, `identity/fetch/`, bảng `download_identity_flow_settings`, endpoint `/flow`): lớp đó làm trùng việc với `pick_flow`, đưa lại thì có 2 chỗ cùng quyết định flow.
- Không fallback ngầm: pool rỗng thì báo lỗi, không tự chuyển sang TikHub.
- Mặc định không đổi: Douyin single vẫn **TikHub**. Admin tự chuyển sang Identity.
- Liệt kê kênh Douyin (batch) vẫn **TikHub**, không dùng identity.
- `handlers/tiktok.py`, `handlers/bilibili.py` **không** sửa; TikTok vẫn TikHub, Bilibili vẫn Proxy / Direct.
- Sau này muốn tải TikTok / Bilibili bằng identity: viết `identity_platforms/<p>.py` + 1 `case` trong handler + thêm `IDENTITY` vào `DOWNLOAD_METHODS[<p>]`. Pool, mint, ký đã có sẵn.

---

## 1. Cụm này là gì

Gồm 2 phân hệ, nối với nhau qua RabbitMQ.

### 1.1 Phân hệ MINT — tạo identity (chạy nền, chỉ khi admin bấm)

```
Admin bấm "Mint" (douyin | tiktok | bilibili, số lượng 1..10, proxy tuỳ chọn)
  │  POST /api/admin/identities/mint
  ▼
identity/minting.enqueue_mints  → ghi N dòng download_identity_mints (queued)
  │
  ▼  thread "mint runner" trong Main (start_mint_runner ở lifespan; chỉ chạy khi có RABBITMQ_URL)
identity/minting._loop → _claim 1 dòng → _select_proxy(platform, proxy_id)
  │     admin chỉ định proxy  → dùng proxy đó (mất / khác nền tảng / đã có identity sống → failed)
  │     không chỉ định:
  │        nền tảng CHƯA có dòng proxy nào        → mint thẳng từ IP server (proxy = None)
  │        có proxy, còn 1 cái healthy chưa có identity sống → dùng cái đó
  │        có proxy nhưng không cái nào trống     → failed no_free_proxy
  │  publish reup.identity.mint {job_id, platform, proxy}
  ▼
mint_worker (container riêng)
  Douyin, TikTok: CloakBrowser (1 trình duyệt dùng chung, mint từng cái một)
  Bilibili:       backends/bilibili_http (HTTP, không cần trình duyệt)
  mở landing page qua proxy (nếu có) → chờ cookie khách bắt buộc (platform_contract):
    Douyin   ttwid + (UIFID | UIFID_TEMP), nên có s_v_web_id   (douyin.com/discover)
    TikTok   ttwid + msToken ≥ 144 ký tự                         (tiktok.com/explore)
    Bilibili buvid3                                              (bilibili.com)
  │  publish reup.identity.mint.results {cookies, user_agent, screen, browser…}
  ▼
identity/minting.apply_mint_result → identity/store.create_from_mint
  → 1 dòng download_identities (state=active, source=minted, authenticated=False, proxy_id = proxy vừa dùng hoặc None)
  → cookie ghi ra file Netscape storage/identities/<id>.txt
```

- **Không tự mint khi pool sắp hết.** Chỉ mint khi admin bấm. Thread nền là *mint runner* trong `identity/minting.py`. Còn `identity/runner.py` là vòng **mượn → gọi → báo kết quả → thử identity khác** khi tải, không liên quan RabbitMQ.
- **Proxy không bắt buộc.** Nền tảng chưa có dòng proxy nào thì mint (và sau đó gọi Douyin) đi thẳng từ IP server.
- **Mỗi proxy chỉ giữ 1 identity sống** (unique index `(platform, proxy_id)` với điều kiện `proxy_id IS NOT NULL AND state <> 'retired'`). Identity gắn proxy ≤ số proxy của nền tảng; identity không gắn proxy (mint thẳng hoặc import) không bị giới hạn.
- Pool tải tự động (`store._lock_pool_candidate`) chỉ chọn identity `state=active`, `authenticated=False`, có `cookie_path`, chưa bị mượn, proxy còn dùng được. Identity đăng nhập không bao giờ được mượn tự động; nút "Test" mượn theo id nên vẫn test được (chốt #6).
- Proxy admin hiện chỉ thêm được cho nền tảng `proxy_pool=True`: Douyin bật lại (mục 3.5), Bilibili đã có, TikTok **không** (như code cũ) → TikTok chỉ mint thẳng từ IP server.

### 1.2 Phân hệ TẢI — flow `identity` (chỉ Douyin)

```
handlers.analyze / handlers.download (platform = douyin)
  └ pick_flow(douyin) ── admin Nguồn tải
       └ handlers/douyin.py  match flow
            ├ TIKHUB   → tikhub_platforms (như hiện tại)
            └ IDENTITY → identity_platforms/douyin.py (MỚI)
                           │
                           └ identity/runner.run_identity_operation(db, "douyin", DouyinDetailOperation(url))
                                lặp tối đa 3 lần:
                                  lease_identity  (FOR UPDATE SKIP LOCKED, giữ 120 giây)
                                    không còn → IdentityFlowUnavailable("pool_empty")
                                  operation.execute(lease):
                                    link rút gọn → mở qua proxy của identity → lấy aweme_id
                                    ký a_bogus (identity/signing) → GET /aweme/v1/web/aweme/detail/ qua proxy
                                  report(lease, outcome, rule, fault_domain)  → cooldown / degraded / mark proxy
                                  OK → trả aweme_detail
                                  fault CONTENT  → trả None (video mất), không thử tiếp
                                  fault IDENTITY / PROXY / NETWORK → mượn identity khác
                                  fault SIGNER / PLATFORM → dừng ngay
```

Bước tải file thật vẫn là `pipeline/downloader.py` từ **IP server** (giống TikHub hiện tại). Identity chỉ dùng để lấy aweme (link CDN theo từng chất lượng).

---

## 2. Cây file trước → sau

### 2.1 Gốc repo

```
(hiện tại)                                   (sau)
                                             mint_worker/                 ◀ KHÔI PHỤC nguyên (Douyin, TikTok, Bilibili)
                                             Dockerfile.mint-worker       ◀ KHÔI PHỤC
                                             docker-compose.mint-worker.yml ◀ KHÔI PHỤC
                                             .env.worker.mint.example     ◀ KHÔI PHỤC
.gitignore / .dockerignore                   + dòng .env.worker.mint
CLAUDE.md                                    + dòng ngoại lệ CloakBrowser (owner 2026-10-05), Admin có Identities
backend/                                     backend/
                                               platform_contract/         ◀ KHÔI PHỤC nguyên (3 spec)
```

### 2.2 `backend/app/`

```
domain/download/constants.py      DownloadFlow + IDENTITY = "identity"
const/rabbit.py                   + IDENTITY_MINT_QUEUE, IDENTITY_MINT_RESULTS_QUEUE, IDENTITY_MINT_TTL_MS
core/rabbit.py                    declare_topology + 2 queue mint
main.py                           lifespan: start_mint_runner / stop_mint_runner
models/
  download_identity.py            ◀ KHÔI PHỤC
  download_identity_mint.py       ◀ KHÔI PHỤC
  __init__.py, registry.py        + 2 model
services/platforms/capabilities.py  + identity_pool, mintable; Douyin proxy_pool=True
api/admin/
  identities.py                   ◀ KHÔI PHỤC, bỏ GET/PUT /flow
  __init__.py                     + include identities router
  platforms.py                    + identity_pool, mintable trong response
  proxies.py                      + bound_identities, xoá proxy kéo theo identity
  download_sources.py             Method + "identity"
services/identity/                ◀ KHÔI PHỤC nguyên, trừ 3 mục ✗
  __init__.py  store.py  importing.py  classify.py  platform_specs.py  runner.py  minting.py
  probes/      __init__ cookies douyin tiktok bilibili http response runner
  signing/     __init__ douyin abogus sm3 websign tiktok protection
  operations/  __init__ douyin_detail.py
  ✗ flow.py  ✗ access.py  ✗ fetch/                              KHÔNG khôi phục (lớp chọn chiến lược cũ)
services/download/
  handlers/douyin.py              + case IDENTITY (analyze, download)
  download_sources.py             Douyin SINGLE (TIKHUB, IDENTITY)
  identity_platforms/             ◀ MỚI — flow thứ tư, ngang tikhub_platforms/ proxy_platforms/ direct.py
    __init__.py                   docstring, không có dispatcher (mỗi nền tảng 1 module, như proxy_platforms/)
    douyin.py                     analyze(url) · download(url, job_id, options)
                                  lấy từ services/download/douyin_detail.py cũ (phần identity + download_douyin_single)
migrations/versions/
  202610260448_restore_download_identity_pool.py  ◀ MỚI — tạo lại 2 bảng, down_revision = "0007"
```

### 2.3 `frontend/src/`

```
api/adminIdentities.ts                  ◀ KHÔI PHỤC, bỏ getIdentityFlow / setIdentityFlow / IdentityFlowSetting
api/adminPlatforms.ts                   + identity_pool, mintable
api/adminProxies.ts                     + bound_identities, deleted_identities
api/adminDownloadSources.ts             SourceMethod + 'identity'
components/AdminIdentitiesPanel.tsx     ◀ KHÔI PHỤC, bỏ khối chọn flow
components/AdminIdentityMintDialog.tsx  ◀ KHÔI PHỤC nguyên
components/AdminIdentityImportDialog.tsx ◀ KHÔI PHỤC nguyên
components/AdminProxiesPanel.tsx        + hiển thị / xác nhận xoá identity gắn proxy
pages/Admin.tsx                         DOWNLOAD_SECTIONS + { id: 'identities' }  (tab Download hiện có)
i18n/locales/vi.json, en.json           + admin.identities.* (bỏ flow.*), admin.proxies.*Identities, errors identity_*,
                                          admin.downloadSources.method.identity
(+ file .test.tsx tương ứng)
```

---

## 3. Khôi phục từng phần — lấy gì, sửa gì

Lệnh khôi phục (chạy từ gốc `tool-reup-video`, trên nhánh `feat/restore-mint-worker-douyin-identity`):

```bash
OLD=4a2d82c1~1
git checkout $OLD -- \
  mint_worker Dockerfile.mint-worker docker-compose.mint-worker.yml .env.worker.mint.example \
  backend/platform_contract \
  backend/app/models/download_identity.py backend/app/models/download_identity_mint.py \
  backend/app/services/identity \
  backend/app/api/admin/identities.py \
  frontend/src/api/adminIdentities.ts \
  frontend/src/components/AdminIdentitiesPanel.tsx frontend/src/components/AdminIdentitiesPanel.test.tsx \
  frontend/src/components/AdminIdentityMintDialog.tsx frontend/src/components/AdminIdentityMintDialog.test.tsx \
  frontend/src/components/AdminIdentityImportDialog.tsx frontend/src/components/AdminIdentityImportDialog.test.tsx
# bỏ lớp chọn chiến lược cũ (vừa được checkout vào index + worktree):
git rm -r -f -q \
  backend/app/services/identity/flow.py backend/app/services/identity/access.py \
  backend/app/services/identity/fetch
```

Các file **sửa tay** (không checkout cả file, vì file hiện tại đã đổi sau đó): `const/rabbit.py`, `core/rabbit.py`, `main.py`, `models/__init__.py`, `models/registry.py`, `services/platforms/capabilities.py`, `api/admin/__init__.py`, `api/admin/platforms.py`, `api/admin/proxies.py`, `api/admin/download_sources.py`, `Admin.tsx`, `adminPlatforms.ts`, `adminProxies.ts`, `adminDownloadSources.ts`, `AdminProxiesPanel.tsx`, i18n, `.gitignore`, `.dockerignore`, `CLAUDE.md`. Lấy đoạn cũ bằng `git diff 4a2d82c1~1 4a2d82c1 -- <file>` rồi dán lại phần cần.

### 3.1 Mint worker + contract

- `mint_worker/`, `Dockerfile.mint-worker`, `docker-compose.mint-worker.yml`, `.env.worker.mint.example`, `backend/platform_contract/`: checkout nguyên, **không sửa**.
- `.gitignore`, `.dockerignore`: `+ .env.worker.mint`.
- `CLAUDE.md` (repo code): thêm lại dòng ngoại lệ *"Ngoại lệ (owner 2026-10-05): mint worker (`mint_worker/`, `Dockerfile.mint-worker`) được dùng CloakBrowser để lấy cookie khách cho luồng Download. Chỉ trong mint worker, không cài vào Main. Quy tắc cấm vẫn áp dụng cho nội dung video."*; dòng Admin thêm "Identities".
- Env worker (`.env.worker.mint`): `MINT_RABBITMQ_URLS` (bắt buộc), `MINT_BACKEND` (`cloak` thật / `fake` test). Main không cần biến mới: mint runner bật khi có `RABBITMQ_URL`.
- Thư viện: code TikTok / Bilibili chỉ dùng thư viện chuẩn + `httpx` (đã có trong `mint_worker/requirements.txt` và `backend/requirements.txt`), không cần cài thêm.

### 3.2 DB

- `models/download_identity.py`, `models/download_identity_mint.py`: checkout nguyên. Thêm vào `models/__init__.py` + `models/registry.py` (lấy lại đúng dòng cũ).
- **Migration `202610260448_restore_download_identity_pool.py`**: `revision="202610260448"`, `down_revision="0007"`. Tên theo quy ước `docs/dev/setup.md` (id `YYYYMMDDHHMM` giờ UTC, file `YYYYMMDDHHMM_slug.py`); slug có `restore_` để không trùng `202610070000_download_identity_pool.py`.
  - `upgrade`: tạo `download_identities` + `download_identity_mints` + index/unique như phần `create_table` trong `202610070000_download_identity_pool.py` (**bỏ** `download_identity_flow_settings`).
  - `downgrade`: drop 2 bảng.
  - Không sửa 0007, không sửa `202610070000` (lịch sử giữ nguyên; chain hiện tại `…→0007` là head).
  - Khoá ngoại giữ như cũ: `download_identities.proxy_id → download_proxies.id ON DELETE SET NULL`; `download_identity_mints.proxy_id`, `.identity_id`, `.requested_by` cũng `SET NULL`. Admin xoá proxy đi qua `identity_store.delete_proxy_with_identities` (xoá identity gắn proxy + file cookie trong cùng commit), nên `SET NULL` chỉ là lưới an toàn khi proxy bị xoá bằng đường khác.

### 3.3 RabbitMQ + lifespan

- `const/rabbit.py`: `IDENTITY_MINT_QUEUE = "reup.identity.mint"`, `IDENTITY_MINT_RESULTS_QUEUE = "reup.identity.mint.results"`, `IDENTITY_MINT_TTL_MS = 600000`.
- `core/rabbit.declare_topology`: 2 `queue_declare` durable có `x-message-ttl` (như diff cũ).
- `main.py` lifespan: `start_mint_runner()` sau `rabbit.start(EVENTS_QUEUE…)`, `stop_mint_runner()` sau `yield`, mỗi cái bọc `try/except` + `log.exception` như cũ.

### 3.4 `services/identity/` — chỉ sửa chỗ trỏ vào code đã bị xoá

| File | Sửa |
|---|---|
| `importing.py` | `from app.pipeline.cookies.netscape import cookies_to_netscape` → chép riêng hàm `cookies_to_netscape` (dòng 14–47 của `4a2d82c1~1:backend/app/pipeline/cookies/netscape.py`) vào chính `importing.py`. **Không** khôi phục package `pipeline/cookies/` |
| `store.py` | `_identities_dir()`: `settings.cookies_dir` đã bị xoá → `Path(settings.storage_dir) / "identities"`; giữ dòng `root.mkdir(parents=True, exist_ok=True)` có sẵn (môi trường sạch không lỗi `FileNotFoundError`). Kiểm lại chữ ký `mark_blocked` / `mark_ok` / `get_or_create_settings` của `proxy_store` hiện tại. Dọn file cookie: `retire`, `delete_identity`, `delete_proxy_with_identities`, rollback của `_commit_new_row` đã xoá file `<id>.txt` sau commit; giữ nguyên, có test sẵn |
| `platform_specs.py`, `classify.py`, `runner.py`, `minting.py`, `probes/*`, `signing/*`, `operations/*` | Giữ nguyên. Chạy `grep` các import `identity.flow`, `identity.access`, `identity.fetch`, `pipeline.cookies`, `douyin_services`, `cookie_profiles` trong package; chỗ nào còn thì sửa theo bảng này |
| `signing/protection.py` | Giữ (bản cũ đã không ai import, nhưng khôi phục đủ theo chốt #4) |

### 3.5 `services/platforms/capabilities.py`

```python
@dataclass(frozen=True, slots=True)
class PlatformCapabilities:
    name: str
    proxy_pool: bool
    identity_pool: bool = False     # admin Identities quản lý pool của nền tảng này

    @property
    def mintable(self) -> bool:      # có trong platform_contract.MINT_PLATFORM_SPECS
        ...
```

| Nền tảng | `proxy_pool` | `identity_pool` | Ghi chú |
|---|---|---|---|
| douyin | **True** (bật lại) | True | Sửa comment "Douyin reads through TikHub only; its old proxy pool is unused" |
| tiktok | False | True | Như code cũ: không có proxy admin → mint thẳng từ IP server |
| bilibili | True | True | |
| còn lại | giữ nguyên | False | |

- Thêm lại `platforms_with_identity_pool()` với thứ tự cũ `("douyin", "tiktok", "bilibili")` (`platform_specs.py` dùng).
- Không khôi phục `user_cookie`, `shared_cookie`, `identity` (cờ cũ của lớp chọn chiến lược).

### 3.6 Admin API

| File | Sửa |
|---|---|
| `api/admin/identities.py` | Checkout, **xoá** `_flow_view`, `GET /flow`, `PUT /flow`, import `identity.flow`. Giữ: `GET /platforms`, `POST /mint`, `GET /mints`, `GET ""`, `POST /preview`, `POST /import`, `POST /{id}/test`, `POST /{id}/reset`, `POST /{id}/delete`, `DELETE /{id}` |
| `api/admin/__init__.py` | `router.include_router(identities_admin.router)` |
| `api/admin/platforms.py` | Response thêm `identity_pool`, `mintable` |
| `api/admin/proxies.py` | Lấy lại diff cũ: `list_proxies` trả `bound_identities`; `delete_proxy` gọi `identity_store.delete_proxy_with_identities` → trả `deleted_identities` |
| `api/admin/download_sources.py` | Mục 4.1 |

---

## 4. Flow tải `identity` cho Douyin (phần viết mới / sửa nhiều nhất)

### 4.1 Nối vào handler + nguồn tải

`domain/download/constants.py`:

```python
class DownloadFlow(StrEnum):
    TIKHUB = "tikhub"
    PROXY = "proxy"
    DIRECT = "direct"
    # The platform's own API with a leased guest identity (mint worker pool).
    IDENTITY = "identity"
```

`download_sources.DOWNLOAD_METHODS` (phần tử đầu là mặc định — **không đổi mặc định**; chỉ dòng Douyin đổi):

| Nền tảng | SINGLE | BATCH |
|---|---|---|
| Douyin | `(TIKHUB, IDENTITY)` | `(TIKHUB,)` |

Vì SINGLE giờ có 2 lựa chọn, `_picked` sẽ đọc `download_sources` (đúng cơ chế hiện có).

**Schema API Nguồn tải phải thêm `identity`** (không thì GET lỗi validation ngay khi `options` có `identity`, PUT chọn `identity` trả 422):

| File | Sửa |
|---|---|
| `api/admin/download_sources.py:26` | `Method = Literal["tikhub", "proxy", "direct", "identity"]` (dùng cho cả `SourceSide.options/selected` lẫn body PUT) |
| `frontend/src/api/adminDownloadSources.ts:4` | `SourceMethod = 'tikhub' \| 'proxy' \| 'direct' \| 'identity'` |

`handlers/douyin.py` — `analyze` và `download` mỗi hàm thêm đúng 1 `case`, truyền nguyên tham số (khuôn `handlers/bilibili.py` gọi `proxy_platforms.bilibili`):

```python
from app.services.download.identity_platforms import douyin as douyin_identity

case DownloadFlow.IDENTITY:
    return douyin_identity.analyze(url)
...
case DownloadFlow.IDENTITY:
    return douyin_identity.download(url, job_id, options)
```

`parse_channel_url` / `list_channel` **không** đổi. `handlers/__init__.py`, `handlers/tiktok.py`, `handlers/bilibili.py` **không** đổi.

### 4.2 `identity_platforms/douyin.py`

Nguồn: `4a2d82c1~1:backend/app/services/download/douyin_detail.py` (nhánh `strategy == "identity"` + `download_douyin_single`) và `services/identity/fetch/douyin.py` (`fetch_aweme_detail`). Bỏ toàn bộ phần `shared_cookie` / `user_cookie` / `DouyinAPIClient` / `douyin_proxy_pool`.

```
_aweme(url) -> (aweme | None, from_cache)
  key = detail_cache_key(url, DownloadFlow.IDENTITY, platform="douyin")
  hit → (cached, True)
  op = DouyinDetailOperation(url); op.aweme_id None và không phải link rút gọn → None
  db = SessionLocal(); value = run_identity_operation(db, "douyin", op); db.close()
  IdentityFlowUnavailable → AppError (bảng 4.3)
  dict → detail_cache.put(key, ttl=platform_detail_cache_ttl("douyin"))

analyze(url)
  aweme None → AppError("download_private_or_removed")
  info = info_from_aweme(aweme, url)    (domain/download/mappers/douyin.py — còn nguyên)
  không có formats → AppError("download_format_unavailable")

download(url, job_id, options)
  ├ không phải link trang Douyin (host ∉ douyin.com / iesdouyin.com / v.douyin.com)
  │     = link CDN mà kênh TikHub đã lưu → _download_cdn(url, None, …) luôn, không mượn identity
  ├ aweme, from_cache = _aweme(url); None → download_private_or_removed
  ├ play_url = play_url_from_aweme(aweme, quality or "highest"); None → download_private_or_removed
  ├ _download_cdn(play_url, title)
  │     lỗi + from_cache → detail_cache.invalidate(key) → _aweme lại 1 lần → tải lại
  └ meta.title = tiêu đề aweme (extractor generic đặt tên theo query string CDN)

_download_cdn(play_url, title, job_id, options)
  = phần _attempt của download_douyin_single cũ, BỎ cookie:
    download_outtmpl, _base_ydl_opts, max_filesize, ydl_options của pipeline/platforms/douyin,
    progress_hook, build_format_prefs (mp3 / merge_output_format), dl._extract_download(media_format or "mp4")
```

Ghi chú: `_download_cdn` gần trùng `BaseTikHubPlatform._download_cdn`. Chấp nhận trùng, **không** refactor TikHub trong task này (giữ diff nhỏ).

### 4.3 Lỗi

`IdentityFlowUnavailable.reason` là `"pool_empty"` hoặc `Outcome` của lần thử cuối (`risk_control`, `network_error`, `business_error`).

| Từ identity | AppError | Ghi chú |
|---|---|---|
| `reason = "pool_empty"` | `download_platform_unavailable` | Chưa mint / mọi identity khách đang cooldown / đang bị mượn hết |
| `reason = "risk_control"` (fault IDENTITY / PROXY) | `download_rate_limited` | Douyin chặn, đã thử tối đa 3 identity |
| `reason = "risk_control"`, `fault_domain = SIGNER` | `download_failed` + log `rule` | Thuật toán ký a_bogus không còn đúng; dừng sau 1 lần |
| `reason = "network_error"` (proxy chết, timeout) | `download_failed` | **Không** gộp vào rate limit: đây là lỗi mạng, không phải Douyin chặn |
| còn lại (`business_error`, `fault_domain = PLATFORM`) | `download_failed` + log `rule` | |
| Operation trả `None` (CONTENT) | `download_private_or_removed` | |

Lỗi mạng của Douyin đến từ `httpx` gọi trực tiếp (`probes/http.send` / `follow`), không bị yt-dlp bọc, nên `classify_exception(exc, via_proxy=True)` của runner nhận đúng tên exception (`ProxyError`, `ConnectTimeout`…) → `FaultDomain.PROXY`. Test B4 kiểm điều này.

- **Analyze**: handler hiện tại bọc `classify_download_error` nên mọi mã trên ra `download_failed` (**502**); Douyin còn đổi ACCESS_BLOCKED → câu chung. Đây đúng là lệch #1 đã ghi ở `single_batch_flow_current.md` mục 19 (TikHub tắt cũng vậy). **Không sửa trong task này.** Tiêu chí nghiệm thu ghi rõ: pool rỗng qua analyze hiện trả 502 `download_failed` (tiền đã giữ được trả lại). Sau này muốn trả 503 `download_platform_unavailable` thì phải sửa cả `handlers/douyin.analyze` lẫn `_ANALYZE_STATUS` / `_analyze_failed` trong `services/download/single.py`.
- **Download**: `execute.py` giữ nguyên AppError, nên job failed đúng mã trên và `release_job_media_charge` trả tiền.

### 4.4 Batch và nguồn Project

- Worker batch tải từng item qua `handlers.download` → `pick_flow(SINGLE)`. Admin chọn Identity thì item batch Douyin cũng đi `identity_platforms/douyin.py`. Item kênh TikHub lưu **link CDN** → tải thẳng, không mượn identity. Batch Douyin chạy 1 item một lúc (không thuộc `_PARALLEL_PLATFORMS`).
- Nguồn Project / ROI preview gọi `handlers.download` → tự theo flow admin chọn, không cần sửa `pipeline/source.py`.
- Semaphore Douyin (tối đa 2 job) trong `execute.py` giữ nguyên, áp cho cả 2 flow.

---

## 5. Frontend

| File | Sửa |
|---|---|
| `api/adminIdentities.ts` | Checkout; xoá `IdentityFlowSetting`, `getIdentityFlow`, `setIdentityFlow` |
| `components/AdminIdentitiesPanel.tsx` | Checkout; xoá khối chọn flow (`flowOptions`, `flows`, `onFlowChange`, `reapplyFlow`, confirm `admin.identities.flow.*`), bỏ `getIdentityFlow()` trong `Promise.all` |
| `AdminIdentityMintDialog.tsx`, `AdminIdentityImportDialog.tsx` | Checkout nguyên; danh sách nền tảng lấy từ API (`identity_pool` / `mintable`) nên hiện đủ Douyin, TikTok, Bilibili |
| `api/adminPlatforms.ts` | `PlatformCapabilities` + `identity_pool`, `mintable` |
| `api/adminDownloadSources.ts` | `SourceMethod` + `'identity'` (mục 4.1) |
| `api/adminProxies.ts`, `AdminProxiesPanel.tsx` | Lấy lại diff cũ: `bound_identities`, `deleted_identities`, confirm `admin.proxies.confirmDeleteIdentities`, nhãn `admin.proxies.boundIdentities` |
| `pages/Admin.tsx` | `DOWNLOAD_SECTIONS` thêm `{ id: 'identities', labelKey: 'admin.tabIdentities' }` + render `<AdminIdentitiesPanel />`. Không dựng lại tab "identities" cũ |
| `i18n/locales/vi.json`, `en.json` | Lấy lại khối `admin.identities` (bỏ `flow.*`), `admin.proxies.*Identities`, lỗi `identity_*`; thêm `admin.downloadSources.method.identity` = "Identity (mint worker)" |
| Test | Khôi phục 3 file `.test.tsx` đi kèm, chỉ bỏ case flow; sửa `Admin.test.tsx`, `AdminProxiesPanel.test.tsx`, `AdminDownloadSourcesPanel.test.tsx` |

Theo memory "mirror existing pattern": giao diện lấy y bản cũ, không tự thiết kế lại.

---

## 6. Thứ tự làm + cách kiểm từng bước

Mỗi bước xong thì dừng, báo owner, chờ lệnh làm bước sau (owner tự đọc diff và commit).

| Bước | Việc | Kiểm |
|---|---|---|
| **B0** | Tạo nhánh `feat/restore-mint-worker-douyin-identity` từ `develop` | `git status` sạch trước khi tạo |
| **B1** | Mint worker + `platform_contract` + ignore + CLAUDE.md (mục 3.1) | **Build image trước tiên**: `docker compose -f docker-compose.mint-worker.yml build`, để biết sớm commit CloakBrowser `f04c23da…` còn clone được và `mint_worker/requirements.txt` còn cài được; rồi `cd mint_worker && pytest` pass |
| **B2** | DB + Rabbit + `services/identity/` + capabilities + lifespan (3.2–3.5) | `alembic upgrade head` trên DB test (5433) rồi `downgrade -1` / `upgrade` lại; pytest các file test identity khôi phục (mục 7); app khởi động không lỗi khi có / không có `RABBITMQ_URL` |
| **B3** | Admin API (3.6, trừ `download_sources.py`) | pytest `test_admin_identities`, `test_admin_identity_mints`, `test_admin_proxies`, `test_platform_capabilities`, `test_platform_contract` |
| **B4** | Flow tải `identity` (mục 4) + schema Nguồn tải | Xem danh sách test B4 ngay dưới bảng |
| **B5** | Frontend (mục 5) | `npx tsc -b` + `npx vitest run` các file panel + `npm run lint` |
| **B6** | Chạy thật — **chỉ khi owner bảo** | Bật mint worker (`MINT_BACKEND=cloak`) → (tuỳ chọn) thêm proxy Douyin ở Admin > Download > Proxy; nếu đã có proxy Douyin thì phải còn ≥ 1 cái healthy chưa gắn identity, không thì mint fail `no_free_proxy`; chưa có proxy nào thì mint thẳng từ IP server → Mint 1 identity Douyin → "Test" identity → Nguồn tải Douyin chuyển sang Identity → analyze + tải 1 link Douyin (link thường + `v.douyin.com`); xem log `identity_request … outcome=`. Mint/Test TikTok, Bilibili chỉ để xác nhận phần khôi phục còn chạy, không đụng tới luồng tải |

**Test B4** (lease / HTTP giả, không gọi Douyin thật):

1. `identity_platforms/douyin.py`: link trang / link rút gọn / link CDN tải thẳng **không lease** / pool rỗng → `download_platform_unavailable` / `risk_control` → `download_rate_limited` / `network_error` (kể cả `httpx.ProxyError` → fault PROXY, proxy bị mark) → `download_failed` / signer → dừng sau 1 lần / CONTENT → `download_private_or_removed` / tải lỗi trên detail cache → đọc lại đúng 1 lần.
2. API Nguồn tải qua HTTP (`test_admin_download_sources.py`): `GET /api/admin/download-sources` trả Douyin single `options = ["tikhub", "identity"]`; `PUT` chọn `identity` → 200 và `pick_flow("douyin")` ra `identity`; `PUT {kind: "batch", method: "identity"}` cho Douyin → 400 `invalid_download_source`; TikTok / Bilibili **không** có `identity` trong `options`.
3. Xuyên luồng:
   - Chọn `identity` → `handlers.analyze` / `handlers.download` gọi `identity_platforms.douyin` (TikHub không bị gọi).
   - Batch Douyin: item có link CDN → tải thẳng, **không** lease.
   - Nguồn Project (`pipeline/source._download_source`) với link Douyin → đi `identity_platforms.douyin.download`.
   - Analyze pool rỗng → **502 `download_failed`** và khoản giữ tiền được `release` (nghiệm thu theo mục 4.3).
   - Job tải pool rỗng → job failed `download_platform_unavailable` + trả tiền media.

Chạy pytest backend theo memory "Backend test baseline": cần `POSTGRES_TEST_URL` cổng 5433; có ~50F+68E sẵn khi `-n auto`, nên chạy riêng file mới/khôi phục, không kết luận regression từ toàn bộ suite.

---

## 7. Test: khôi phục / sửa / bỏ / viết mới

Lấy từ `4a2d82c1~1:backend/tests/` (backend) và `mint_worker/tests/` (worker, checkout cùng thư mục).

| Xử lý | File |
|---|---|
| **Khôi phục nguyên** | `test_identity_classify`, `test_identity_fault_domain`, `test_identity_importing`, `test_identity_lease`, `test_identity_store`, `test_identity_store_mint`, `test_identity_runner`, `test_identity_test_runner`, `test_identity_minting`, `test_identity_mint_durability`, `test_identity_mint_queue_client`, `test_identity_mint_runner`, `test_identity_platform_specs`, `test_identity_probe_douyin`, `test_identity_probe_tiktok`, `test_identity_probe_bilibili`, `test_identity_signing_abogus`, `test_identity_signing_tiktok`, `test_identity_signing_websign`, `test_download_identity_model`, `test_download_identity_mint_model`, `test_admin_identities`, `test_admin_identity_mints`, `test_platform_contract`; toàn bộ `mint_worker/tests/` |
| **Sửa file đang có** (lấy lại đoạn bị xoá bằng `git diff 4a2d82c1~1 4a2d82c1 -- <file>`) | `test_platform_capabilities` (cờ `identity_pool`/`mintable`, Douyin `proxy_pool`), `test_admin_proxies` (phần `bound_identities`), `test_core_rabbit` (topology queue mint), `test_alembic_migrations` (head mới `202610260448`), `test_download_identity_model::test_alembic_has_one_head` (head `202610260448`), `test_admin_download_sources` (Douyin có `identity`) |
| **Bỏ** (test lớp chọn chiến lược cũ) | `test_identity_access`, `test_identity_flow`, `test_admin_identity_flow`, `test_douyin_detail_identity_flow` |
| **Chuyển ý** | `test_identity_fetch_douyin` → các case của `DouyinDetailOperation` (short link, `url.no_aweme`, challenge redirect) giữ lại; case của `fetch_aweme_detail` chuyển sang `test_identity_platforms_douyin` |
| **Viết mới** | `test_identity_platforms_douyin.py` (mục 6, test B4 nhóm 1, 3); thêm case vào `test_admin_download_sources.py` (nhóm 2) |

Test khôi phục nguyên mà import `app.pipeline.cookies.*`, `app.services.identity.flow` / `access` / `fetch` → chỉ sửa dòng import đó (hoặc bỏ đúng case dùng lớp chọn chiến lược cũ), không sửa phần khác.

---

## 8. Ngoài phạm vi (không làm)

- **Tải TikTok / Bilibili bằng identity**: pool, mint, ký, probe đã khôi phục nhưng chưa gắn handler / `DOWNLOAD_METHODS` (cách gắn sau này ở mục 0).
- `douyin_services/` (api_client, a_bogus bản cũ của luồng cookie chung), `cookie_profiles` / CookieManager / `pipeline/cookies/`, cookie hệ thống Douyin/TikTok, `scripts/cookie-cron.sh`.
- Lớp chọn chiến lược cũ (`flow.py`, `access.py`, `fetch/`, bảng flow settings, `/flow`).
- Liệt kê kênh Douyin bằng identity.
- Tự mint khi pool cạn.
- Sửa lệch #1 (analyze bọc `classify_download_error` làm mất mã `download_platform_unavailable`).
- Sửa `docs/` của repo code (chỉ báo chỗ lỗi thời: `docs/api-contracts/download-api.md`, `docs/dev/setup.md`). File `single_batch_flow_current.md` cập nhật sau khi merge.

---

## 9. Rủi ro / cần để ý

1. **Chữ ký a_bogus có thể đã cũ**: code ký lấy về khoảng 10/2026. Douyin đổi thuật toán thì runner báo `fault_domain=signer` → dừng ngay, không đốt pool. Chỉ biết khi chạy B6.
2. **CloakBrowser ghim commit `f04c23da…`** trong `Dockerfile.mint-worker`: repo upstream có thể đã đổi/xoá; build lỗi thì phải tìm commit khác.
3. **Proxy khi mint**: không bắt buộc. Nhưng đã có proxy Douyin thì mỗi proxy chỉ giữ 1 identity sống, hết proxy trống thì mint fail `no_free_proxy` (dù vẫn có thể mint thẳng nếu xoá hết proxy). Mint thẳng từ IP server → mọi identity cùng IP, dễ bị Douyin gom và chặn.
4. **Lease 120 giây**: đủ cho 1 lần mở link rút gọn + aweme/detail. `report` kiểm `lease_token` nên lease hết hạn bị cho mượn lại cũng không ghi đè kết quả.
5. **Migration**: DB local hiện đã ở `0007` (bảng identity đã bị drop) → `202610260448` tạo lại rỗng. Dữ liệu identity cũ không lấy lại được.
6. **Code TikTok / Bilibili chưa dùng cho tải** (~2.500 dòng kể cả test): admin vẫn mint được TikTok / Bilibili, việc đó không ảnh hưởng luồng tải nào. Đây là đánh đổi đã chốt (#1) để giữ code khôi phục gần nguyên bản.

---

## 10. Review đã xử lý (2026-10-26)

Review của Codex và Gemini làm trên bản plan còn Bilibili trong luồng tải; điểm nào chỉ thuộc luồng tải Bilibili thì không còn áp dụng.

| Nguồn | Điểm | Xử lý |
|---|---|---|
| Codex P1 | `Method` ở `api/admin/download_sources.py` và `SourceMethod` FE chưa có `identity` → GET lỗi validation, PUT 422 | **Đúng, đã kiểm code.** Thêm vào mục 4.1, mục 5, test B4 nhóm 2 qua HTTP |
| Codex P2 | yt-dlp bọc `ProxyError` trong `DownloadError` → classifier ra NETWORK; marker Bilibili thiếu 352/401/799/429 | Chỉ thuộc luồng tải Bilibili, không gắn handler nên không áp dụng. Douyin gọi `httpx` trực tiếp, không bị bọc (mục 4.3) |
| Codex P2 | Tách lỗi mạng khỏi rate limit | **Đúng.** Bảng 4.3: `network_error` → `download_failed` |
| Codex P2 | Import cookie đăng nhập không được pool mượn (`authenticated=False`); "≤ số proxy" chỉ đúng với identity gắn proxy | **Đúng, đã kiểm `_lock_pool_candidate`.** Owner chốt #6: giữ code cũ, không sửa UI; mục 1.1 sửa câu |
| Codex P2 | Mint = số luồng không bảo đảm đủ pool | Phần batch Bilibili không còn. Với Douyin: owner 2026-10-26 không thêm mục / test riêng. Pool cạn chỉ ra `pool_empty` → lỗi (bảng 4.3); lease `FOR UPDATE SKIP LOCKED` và `pool_empty` đã có test cũ (`test_identity_lease`, `test_identity_runner`), trả tiền khi lỗi là code sẵn có |
| Codex | Nghiệm thu analyze pool rỗng = 502; muốn 503 phải sửa handler + `_ANALYZE_STATUS` / `_analyze_failed` | Ghi vào mục 4.3 + test B4 nhóm 3 |
| Codex | Test xuyên luồng | Test B4 nhóm 3. Bỏ "batch Bilibili lease" và "Project truyền resolved_info" (luồng tải Bilibili) |
| Gemini 1 | Phải có proxy Douyin trước khi mint | **Sai một phần** (kiểm `minting._select_proxy`): chưa có dòng proxy nào thì mint thẳng từ IP server; chỉ khi có proxy mà không còn cái trống mới `no_free_proxy`. Sửa mục 1.1, rủi ro 3, B6 |
| Gemini 2 | `mkdir` thư mục cookie | Code cũ đã có `root.mkdir(parents=True, exist_ok=True)`; ghi rõ giữ ở mục 3.4 |
| Gemini 3 | Build image worker sớm | B1 đưa bước build lên đầu |
| Gemini 4 | Xoá file cookie khi xoá proxy / identity | Code cũ đã làm (`retire`, `delete_identity`, `delete_proxy_with_identities`); ghi ở mục 3.4 |
| Gemini 5 | FK `ON DELETE SET NULL`, `down_revision = "0007"` | Khớp `202610070000`; ghi ở mục 3.2 |
