# T20: Đăng video lên Facebook không cần ghi file tạm ra ổ cứng

> Yêu cầu user 2026-11-17. Phụ thuộc: T15 (mọi video đi `/{page-id}/videos`). Làm trước T14.

## Bối cảnh cho session mới (đọc trước khi làm)

### Repo và cách làm việc
- Code: `C:/project/tool-cutclip/tool-reup-video` (đọc `CLAUDE.md` ở đó: lớp `api/` mỏng → `application/` → `services/`). Tài liệu task: repo này (`tian-context`).
- Quy tắc user:
  - Lập kế hoạch trước khi sửa.
  - **Làm xong một task con thì dừng** cho user xem diff.
  - **Chỉ commit khi user bảo.**
  - Không tự đặt thêm quy tắc xử lý; dùng lại cơ chế có sẵn.
  - Trả lời bằng tiếng Việt.
  - Thông báo lỗi API mới viết tiếng Anh.
- **Không bao giờ commit:**
  - `backend/app/compute_services/utils/cache.py`
  - `backend/app/pipeline/asr_job_metrics.py`
  - `backend/app/services/download/artifact_cleanup.py` (bản vá riêng cho Windows)
  - `backend/.env`

  Dùng `git add <file cụ thể>`, không dùng `git add -A`.
- **Không tự đăng bài thật lên Facebook** (Đăng ngay, Thử lại…) khi chưa có user đồng ý.

### Code hiện tại (trước T20, commit `d50140fe`)
- `backend/app/services/facebook/graph.py`
  - `PAGE_VIDEO_CHUNK_BYTES = 64 * 1024 * 1024`.
  - `page_video_start(page_id, page_token, *, file_size) -> (session_id, video_id, start, end)`.
  - `page_video_transfer(page_id, page_token, *, session_id, path: Path, start, end, on_sent=None) -> (start, end)`:
    - `size = path.stat().st_size`, rồi `stop = min(size, max(end, start + PAGE_VIDEO_CHUNK_BYTES))`.
    - `open(path).seek(start).read(stop - start)`.
    - Dựng body bằng `urllib3.encode_multipart_formdata` và gửi qua `_CountingBody` để đếm byte đã gửi. `on_sent(byte của đoạn đã gửi)`.
  - `page_video_finish(page_id, page_token, *, session_id, title, description)`.
- `backend/app/services/facebook/publish.py`
  - `_upload_and_publish(job, target, path, db) -> video_id`:
    - `size = path.stat().st_size`, `report = _progress_reporter(job, db, size)`.
    - Mỗi bước gọi qua `_retry(...)`.
    - Trong vòng lặp: `on_sent=lambda sent, s=s: report(s + sent)`.
  - `run_job(job_id)`:
    - Lấy `asset = db.get(Asset, job.asset_id)`.
    - `tempfile.TemporaryDirectory(prefix="facebook-publish-")` → `get_storage_for_backend(asset.storage_backend).download_to_file(asset.storage_key, path)` → `_upload_and_publish` → `_wait_until_published`.
  - Hằng số: `RETRY_DELAYS = (30, 60, 120)`, `POLL_SECONDS = 10`, `POLL_LIMIT_SECONDS = 30*60`, `NOT_READY_CODE = 100`.
- Lớp lưu trữ:
  - Giao diện `AssetStorage` (Protocol) ở `backend/app/compute_services/utils/ports.py`.
  - Cài S3 ở `backend/app/compute_services/infra/s3_storage.py`. Mẫu để chép là hàm `read()`: `_require_key` → `with storage_call("download", backend=..., phase=..., storage_key=key) as call:` → `with self._storage_errors(key): self._client.get_object(...)` → `call.moved(len(body))`.
  - Lấy kho: `get_storage_for_backend(backend)` (`infra/storage_factory.py`).
- Bản ghi `Asset` (`backend/app/models/asset.py`) có `storage_backend`, `storage_key`, `size_bytes` (BigInteger, not null), `mime_type`.

### Test (Windows)
- pytest:
  ```bash
  cd backend
  POSTGRES_TEST_URL=postgresql+psycopg://clipflow_test:clipflow_test@127.0.0.1:5433/clipflow_test \
    .venv/Scripts/python.exe -m pytest tests/test_s3_storage.py tests/test_facebook_graph.py tests/test_facebook_publish.py \
    --basetemp="$TEMP/claude/pt" -p no:cacheprovider -q
  ```
- Kho giả: mọi test mặc định dùng `FakeObjectStorage` (`tests/fakes/object_storage.py`, file thật trên đĩa tạm), qua fixture tự động `_s3_asset_storage` trong `tests/conftest.py`. Fixture `setup` của `test_facebook_publish.py` ghi asset bằng `_s3_asset_storage.write(...)`.
- Test S3 thật bằng moto: `tests/test_s3_storage.py`, `@mock_aws` + `_enable_s3(monkeypatch)` (gọi `use_real_s3_storage`).
- Test live MinIO: `tests/integration/test_s3_storage_live.py`.
  - Mặc định skip, chỉ chạy khi có `S3_LIVE_TEST=1`.
  - Phải dùng **MinIO tạm cổng 9010**, không dùng MinIO dev ở 9000. Cách dựng và lệnh chạy có trong `tool-reup-video/docs/dev/testing.md` (mục "S3 live (MinIO)" → "Dựng MinIO tạm").
- `FakeGraph` trong `test_facebook_publish.py` thay các hàm `fb.page_video_*` và ghi lại các lần gọi. `page_video_transfer` giả hiện đọc `path.stat().st_size`, nên phải sửa theo tham số mới.

### Môi trường dev
- Kho là MinIO `http://localhost:9000`, bucket `reup-video` (`backend/.env` `ASSET_S3_*`).
- Page test là OnlyYasuo. Token nằm mã hoá trong `social_accounts`.
- Video để đăng thật: bản render project 35 (asset 206, 87,8 MB), project 34 (397 MB).

## Vì sao làm

Hiện tại `run_job` (`backend/app/services/facebook/publish.py`) chạy như sau:

```
R2/S3 ──download_to_file──▶ file tạm trên ổ cứng ──đọc 64 MB/lần──▶ Facebook
```

- Video 2–3 giờ (2–5 GB) thì mỗi job chiếm 2–5 GB ổ cứng. Nhiều job cùng lúc có thể làm đầy đĩa server.
- Phải chờ tải hết file về rồi mới bắt đầu gửi lên Facebook.

Sau T20:

```
R2/S3 ──GET Range: 64 MB──▶ RAM ──video_file_chunk──▶ Facebook   (lặp tới hết file)
```

- Ổ cứng: 0 byte.
- RAM: ~128 MB mỗi job. Gồm 1 bản đoạn video và 1 bản body multipart dựng sẵn để đếm tiến độ.
- Gửi lên Facebook ngay từ đoạn đầu.

## Đã thử và loại bỏ: `file_url` (Facebook tự tải từ link R2)

Thử ngày 2026-11-17 trên Page OnlyYasuo:

| Video | Kết quả |
|---|---|
| 552 MB, 96 phút (archive.org) | Facebook nhận, tải xong |
| > 1 GB (archive.org) | Facebook nhận |
| 3 GB (archive.org) | **Lỗi** (user thử) |
| 1,4 GB qua ngrok (MinIO dev) | Lỗi `389 / 1363057` "Unable to fetch video file from URL". Nguyên nhân là ngrok Free hết băng thông tháng (`ERR_NGROK_725`), không phải do Facebook |

- Con số "1 GB / 20 phút" là của trang Event videos (`/{event-id}/videos`, đã khai tử), không phải Page videos. Trang [Page videos](https://developers.facebook.com/docs/graph-api/reference/page/videos/) không ghi giới hạn cho `file_url`.
- Khi không tải được, Facebook chỉ trả `389` chung chung, không có tiến độ, không biết lý do.
- **Quyết định (user 2026-11-17):** giữ upload chia phần, chỉ đổi nguồn đọc từ file tạm sang đọc thẳng R2 theo từng đoạn.

## Link ký video (`source_media_url`, `/artifact`, `/artifact-url`) và vì sao T20 không dùng

User hỏi 2026-11-17: Studio vẫn có link ký để xem và tải video, vậy sao lúc làm T16h-1 lại nói "không có API lấy link ký"? Câu trả lời đúng là **có**, nhưng không ở dạng dữ liệu cho bản render. Cụ thể:

| Cách lấy video | Trả về gì | Ai dùng |
|---|---|---|
| `GET /api/projects/{id}` → `source_media_url` (`api/project_presenters.py`, `direct_url`) | Link ký sẵn của **video gốc**, hạn 1 giờ (`ASSET_S3_SIGNED_URL_TTL_SECONDS`) | Studio (xem, tải video gốc); xem trước bài đăng khi chọn video gốc |
| `GET /api/projects/{id}/studio/operations/{op}/artifact` (`api/projects_studio.py`) | **Bản render**: `media_response` trả `307` chuyển hướng sang link ký | Studio tải bản render: gọi kèm token đăng nhập (`apiRequestBlob`), đi theo chuyển hướng, lưu file |
| `GET /api/projects/{id}/studio/operations/{op}/artifact-url` (T16h-1, `f11639a1`, `application/media_access.py::render_stream_url`) | **Bản render**: trả JSON `{url, expires_in}`, chính link ký mà `/artifact` chuyển hướng tới | Xem trước bài đăng: thẻ `<video src>` không gửi được token nên cần link ở dạng dữ liệu |

Liên quan T20:
- `/artifact` và `/artifact-url` dành cho **trình duyệt** của người dùng đã đăng nhập. Cả hai giữ nguyên, T20 không đụng tới.
- Link ký chỉ cần khi **Facebook tự tải** (`file_url`), mà cách này đã loại (mục trên). Dev còn phải mở tunnel vì MinIO ở `localhost:9000` (thử ngrok: phải `--host-header=localhost:9000` thì chữ ký mới khớp).
- T20 do backend tự đọc R2 bằng `get_object(Range=…)` với khoá R2 của server, từ `asset.storage_key` của job. Vì vậy không ký link, không phụ thuộc hạn 1 giờ, và không cần R2 truy cập được từ internet.

## Luồng sau khi sửa

### Sơ đồ phối hợp giữa Tầng Lưu Trữ (T20a) và Tầng Facebook (T20b)

```mermaid
flowchart TD
    A["Job Worker: Cần gửi chunk tiếp theo"] --> B["Gọi storage.read_range(key, start, stop)"]
    
    subgraph S3_Storage ["Tầng Lưu Trữ (Đã xong ở T20a)"]
        B --> C{"start < stop & hợp lệ?"}
        C -- Không --> D["Ném lỗi ValueError"]
        C -- Có --> E["Gửi HTTP GET kèm Range: bytes=start-(stop-1)"]
        E --> F["S3 / Cloudflare R2 chỉ trả về đúng 64MB"]
        F --> G["Đọc vào RAM Server (~64MB)"]
    end
    
    subgraph FB_Upload ["Tầng Facebook (Đã xong ở T20b)"]
        G --> H["Bơm 64MB từ RAM sang Facebook POST transfer"]
        H --> I["Facebook xác nhận đã nhận xong chunk"]
        I --> J["Giải phóng 64MB khỏi RAM"]
        J --> K{"Đã hết toàn bộ file chưa?"}
        K -- Chưa --> A
        K -- Rồi --> L["Gọi POST finish chốt bài đăng"]
    end
```

### Sơ đồ Sequence tuần tự các bước

```mermaid
sequenceDiagram
    autonumber
    participant W as Thread nền (Main)
    participant DB as Postgres
    participant S3 as R2 / S3
    participant FB as graph-video.facebook.com

    W->>DB: publish_jobs + assets (storage_key, size_bytes)
    W->>FB: POST /{page}/videos upload_phase=start, file_size
    FB-->>W: upload_session_id, video_id, start_offset, end_offset
    loop start < end
        Note over W: stop = min(size, max(end, start + 64MB))
        W->>S3: GET object, Range: bytes=start-(stop-1)
        S3-->>W: (stop - start) byte, giữ trong RAM
        W->>FB: POST upload_phase=transfer, start_offset, video_file_chunk
        FB-->>W: start_offset, end_offset mới
    end
    W->>FB: POST upload_phase=finish, description
    loop mỗi 10 s, tối đa 30 phút
        W->>FB: GET /{video_id}?fields=status,permalink_url
    end
    W->>DB: published / failed (+ trừ hoặc hoàn credit)
```

### Giải thích vòng lặp

- `start`, `end`: Facebook trả về sau mỗi lần gọi, nghĩa là "đã nhận tới byte `start`, lần tới gửi tới byte `end`" (`end` không tính). `start == end` nghĩa là đã nhận đủ.
- `stop = min(size, max(end, start + 64MB))`:
  - `start + 64MB`: gửi 64 MB mỗi lần. Facebook gợi ý 1 MB nhưng nhận đoạn lớn hơn. Đo 2026-11-12: 1 MB ≈ 1 MB/s, 64 MB ≈ 12,5 MB/s.
  - `max(end, …)`: không bao giờ gửi ít hơn phần Facebook xin.
  - `min(size, …)`: không vượt quá cuối file.
- `Range: bytes=start-(stop-1)`: HTTP Range tính cả byte cuối, nên trừ 1.
- `start` lần sau luôn lấy từ câu trả lời của Facebook, không tự cộng dồn.

Ví dụ file 150 MB, Facebook luôn gợi ý 1 MB:

| Lượt | FB trả `start–end` | `stop` | Gửi | FB trả lại |
|---|---|---|---|---|
| 1 | 0–1 | 64 | 0→64 | 64–65 |
| 2 | 64–65 | 128 | 64→128 | 128–129 |
| 3 | 128–129 | 150 | 128→150 | 150–150 → dừng |

### Đã thử luồng trước khi code (2026-11-17)

Dùng script nguyên mẫu, chạy đúng vòng lặp ở trên:
- Nguồn video đọc bằng HTTP `Range` từ CDN archive.org, đóng vai `read_range` của R2.
- Page OnlyYasuo, `published=false`.
- Video: "Rescued by Rover (1905)", 71.939.514 byte, 408 giây.

| Bước | Facebook xin | Đã gửi | Đọc / gửi | Facebook trả |
|---|---|---|---|---|
| start | `[0, 1048576)` (1 MB) | | | `video_id=1853852369084401` |
| lượt 1 | `[0, 1048576)` | `[0, 67108864)` 64 MB | 7,0 s / 6,1 s | `[67108864, 68108864)` |
| lượt 2 | `[67108864, 68108864)` | `[67108864, 71939514)` 4,8 MB (đoạn cuối) | 2,8 s / 1,3 s | `[71939514, 71939514)` → dừng |
| finish | | | 21,3 s từ đầu | `{"success": true}` |
| xử lý | | | ~40 s | `video_status=ready`, `published=false`, `length=408.032` |

Kết luận:
- Facebook nhận đoạn 64 MB dù chỉ xin 1 MB. `start_offset` mới bằng đúng `stop`.
- Đoạn cuối ngắn hơn 64 MB vẫn được nhận. `start == end` là xong.
- `Range: bytes=start-(stop-1)` trả đúng `stop - start` byte.
- Không ghi đĩa. Tổng thời gian khoảng 63 s.

### Giữ nguyên, không đổi

- Logic `stop` ở trên đã có trong `page_video_transfer`. Chỉ đổi nguồn byte.
- Thử lại: lỗi mạng hoặc giới hạn tần suất thì gửi lại đúng đoạn đó, chờ 30 → 60 → 120 s (`RETRY_DELAYS`). Mỗi lần thử lại đọc lại đoạn đó từ R2.
- Hỏi trạng thái mỗi 10 s, tối đa 30 phút. Code 100 ngay sau finish nghĩa là chưa sẵn sàng.
- Thanh tiến độ % (T13c): vẫn đếm byte đã gửi.
- Hẹn giờ do 4KStudio tự làm. Không dùng `scheduled_publish_time` của Meta.

### Chưa làm (ghi lại để sau)

- Stream thẳng body S3 vào multipart (`requests-toolbelt` `MultipartEncoder`) để RAM gần 0. Phải thêm thư viện, thử lại khó hơn, phải viết lại phần đếm tiến độ. Chỉ làm khi RAM thật sự thành vấn đề.

## Task con

| # | Việc | Verify | Trạng thái |
|---|---|---|---|
| T20a | Lớp lưu trữ: hàm `read_range` | pytest (moto) + live MinIO | ✅ `8d67f260` |
| T20b | Facebook: đọc từng đoạn từ R2, bỏ file tạm | pytest Facebook | ✅ `2fa429d2` |
| T20c | Tài liệu + đăng thật | đăng 1 bài thật, xem log | ✅ job 27 |

### T20a: `read_range` trong lớp lưu trữ

**Mục đích:** có cách lấy một đoạn byte của object mà không tải cả file. Đây là việc duy nhất lớp lưu trữ còn thiếu.

| File (repo `tool-reup-video`) | Sửa gì | Để làm gì |
|---|---|---|
| `backend/app/compute_services/utils/ports.py` | Thêm `read_range(self, storage_key: str, start: int, stop: int) -> bytes: ...` vào `AssetStorage` | Khai báo hàm mới cho mọi kho |
| `backend/app/compute_services/infra/s3_storage.py` | Cài `read_range`: `get_object(Bucket, Key, Range=f"bytes={start}-{stop-1}")`, bọc `storage_call("download", phase="range")` và `_storage_errors(key)` giống `read`. Kiểm tra `0 <= start < stop`, sai thì `ValueError` | Gọi R2/S3 thật. Lỗi trả về cùng loại như các hàm khác (`StorageObjectNotFound`, `StorageTransportError`) |
| `backend/tests/fakes/object_storage.py` | Thêm `read_range` vào `FakeObjectStorage` (đọc file, cắt `[start:stop]`) | Test Facebook dùng kho giả này |
| `backend/tests/test_s3_storage.py` | Test (moto): đọc đúng đoạn giữa, đoạn cuối, object không tồn tại → `StorageObjectNotFound`, `start >= stop` → `ValueError` | Chứng minh Range đúng, đặc biệt phần `stop - 1` |
| `backend/tests/integration/test_s3_storage_live.py` | 1 test đọc đoạn trên MinIO thật | Chắc chắn MinIO/R2 trả đúng byte (moto có thể khác server thật) |

### T20b: Facebook đọc từng đoạn từ R2

**Mục đích:** bỏ bước tải cả file về ổ cứng. Logic gửi giữ nguyên.

| File | Sửa gì | Để làm gì |
|---|---|---|
| `backend/app/services/facebook/graph.py` → `page_video_transfer` | Đổi tham số `path: Path` thành `size: int` + `read: Callable[[int, int], bytes]`. Bỏ `open/seek/read`, thay bằng `chunk = read(start, stop)`. Công thức `stop` giữ nguyên | Hàm gửi không còn biết đến file trên đĩa, chỉ nhận byte |
| `backend/app/services/facebook/publish.py` → `_upload_and_publish` | Nhận `asset` + `storage` thay cho `path`. `size = asset.size_bytes`. Truyền `read=lambda s, e: storage.read_range(asset.storage_key, s, e)` | Lấy dung lượng từ DB (không gọi HEAD), đọc từng đoạn từ R2 |
| `backend/app/services/facebook/publish.py` → `run_job` | Bỏ `tempfile.TemporaryDirectory` + `download_to_file`. Gọi `_upload_and_publish(job, target, asset, get_storage_for_backend(asset.storage_backend), db)`. Bỏ import `tempfile` nếu không còn dùng | Hết ghi ổ cứng |
| `backend/tests/test_facebook_graph.py` | Các test `page_video_transfer` (đoạn đúng, cắt 64 MB, đếm byte) đổi từ `path=` sang `size=` + `read=` | Giữ nguyên các kiểm chứng cũ với giao diện mới |
| `backend/tests/test_facebook_publish.py` | `FakeGraph.page_video_transfer` nhận `size`, `read`. Thêm test: (1) gửi đúng byte của asset theo từng đoạn, (2) không gọi `download_to_file`, (3) lỗi mạng ở 1 đoạn thì đọc lại và gửi lại đúng đoạn đó | Chứng minh không còn file tạm, thử lại vẫn đúng |

**Rủi ro cần kiểm:** `asset.size_bytes` lệch với object thật thì Facebook báo lỗi ở finish, job `failed` và được hoàn credit như lỗi thường. Không thêm xử lý riêng.

### T20c: Tài liệu + đăng thật

| File | Sửa gì |
|---|---|
| `tool-reup-video/docs/ops/facebook-publishing.md` | Luồng mới (không file tạm, RAM ~128 MB/job), kết quả thử `file_url` |
| `tian-context/.../03-tu-dong-dang-bai.md` §3.1, §3.4 | Đổi "materialized_media → file tạm" thành "đọc từng đoạn từ kho" |
| File này + `tasks/README.md` | Trạng thái |

Đăng thật: user đăng 1 render ~90 MB qua giao diện → log có `uploaded …%` như cũ, bài `published`, thư mục tạm không có `facebook-publish-*`.

## Ghi chú khi làm (2026-11-17)

- T20a: `storage_call` chỉ nhận nhãn `phase` đã đăng ký, nên phải thêm `"range"` vào `PHASES` (`app/core/storage_telemetry.py`).
- T20a: test live MinIO 23 pass, 1 fail có từ trước, không liên quan T20: `test_one_process_reads_local_and_s3_rows_without_falling_back` gọi `LocalStorage` (lớp không còn tồn tại) → `NameError`.
- T20b: `add_s3_source` / `add_s3_asset` (`tests/conftest.py`) đặt `size_bytes=1`. Fixture `setup` của `test_facebook_publish.py` đặt lại đúng số byte thật (gốc 10, render 12). Không sửa `conftest`.
- T20b: `FakeGraph` báo lỗi trước khi gọi hàm giả, nên test thử lại chứng minh đoạn gửi lại đúng offset + đúng byte, không đếm số lần đọc kho. Việc đọc lại dựa trên cấu trúc: `read` nằm trong `page_video_transfer`, `_retry` gọi lại cả hàm.
- T20c: đăng thật 2026-11-17, job 27, render project 39 (asset 228, 88.890.075 byte) lên OnlyYasuo. `progress` 10 → 100 % trong ~30 s, `processing` ~70 s, `published` (https://www.facebook.com/reel/1498489582124939/), charge 317 `settled`. Thư mục tạm không có `facebook-publish-*` suốt quá trình.

## Xong khi

pytest (storage + Facebook) pass, live MinIO pass, đăng thật thành công, không còn file tạm. User duyệt.
