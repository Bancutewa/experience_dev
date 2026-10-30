# 08. Báo tiến độ realtime: Polling, SSE, WebSocket (Realtime Progress)

Bài này bổ sung cho ghi chú học tập [*"Kiến trúc xử lý video AI: API, Worker, RabbitMQ và WebSocket"*](./kien-truc-xu-ly-video-ai.html) (mở bằng trình duyệt để xem sơ đồ) và đối chiếu với **code thật** của `tool-reup-video` (kiểm tra ngày 2026-10-30, nhánh `fix/remove-legacy-jobs-api`).

> 🎯 Câu hỏi trung tâm: Worker đã báo tiến độ về Main qua RabbitMQ rồi. **Làm sao đưa tiến độ đó lên trình duyệt?**

---

## 1. Đối chiếu: ghi chú học tập vs tài liệu đã có

| Chủ đề trong ghi chú | Đã có trong `tian-context`? | Ở đâu |
| :--- | :---: | :--- |
| Tách API / Worker, lý do (timeout, scale, cô lập lỗi) | ✅ | `01-why-microservices.md`, `02-architecture-design.md` |
| RabbitMQ: queue, ACK, requeue khi worker chết | ✅ | `03-communication-and-protocols.md` mục 3 |
| Command vs Event (job queue vs `reup.job.events`) | ✅ (ngầm) | `03` mục 2 |
| Không gửi file qua RabbitMQ, chỉ gửi ID | ✅ | `03` (payload chỉ có `job_id`), `05-storage-and-assets.md` |
| Database là source of truth | ✅ | `02` (*Main is the sole DB writer*) |
| Cùng repo, chạy nhiều container | ✅ | `06-deployment-and-runbook.md` |
| RabbitMQ vs Redis | 🟡 một phần | `07` Q2 (vì sao không dùng Celery/Redis) |
| **Polling vs WebSocket vs SSE** | ❌ | → bài này |
| **WebSocket / Socket.IO, room, reconnect, auth** | ❌ | → bài này |
| **Đưa event từ Worker lên trình duyệt** | ❌ | → bài này |
| Idempotency, retry, dead-letter queue | 🟡 một phần | `03` có retry/republish; **dự án chưa có DLQ** |

---

## 2. Dự án hiện tại đang làm thế nào? (Polling)

**Dự án KHÔNG dùng WebSocket.** Frontend hỏi định kỳ (polling):

| Màn hình | Code | Chu kỳ |
| :--- | :--- | :---: |
| Studio (mỗi operation đang `queued`/`running`) | `frontend/src/features/studio/StudioContext.tsx` → `pollOperation()` gọi `getStudioOperation()` | **1800 ms** |
| Download đơn | `frontend/src/pages/DownloadSingle.tsx` (`POLL_MS`) | **1500 ms** |

Luồng đầy đủ:

```mermaid
sequenceDiagram
    participant W as ⚙️ Worker
    participant RMQ as 📬 RabbitMQ
    participant M as 🚀 Main (thread rabbit-main)
    participant DB as 💾 PostgreSQL
    participant FE as 💻 SPA

    W->>RMQ: publish progress → exchange reup.job.events (fanout)
    RMQ->>M: queue reup.job.events
    M->>DB: handle_compute_event() → persist_event + map vào StudioOperation, COMMIT
    loop mỗi 1.8s
        FE->>M: GET operation
        M->>DB: SELECT
        M-->>FE: {status, stage, progress}
    end
    Note over FE: status = done → clearPolling + reload Studio document
```

Code tham chiếu:
- `backend/app/const/rabbit.py` — tên queue (`reup.whisper`, `reup.render`, …) và `EVENTS_EXCHANGE = EVENTS_QUEUE = "reup.job.events"`.
- `backend/app/core/rabbit.py` — một thread duy nhất tên `rabbit-main` vừa publish job vừa consume event.
- `backend/app/compute_services/infra/consumer.py` — `handle_compute_event()` ghi event vào DB.

> 📝 **Di tích SSE:** `backend/app/api/jobs.py` có endpoint SSE (`text/event-stream`) cho Job cũ — nhưng thực chất là *server tự poll DB mỗi 1s rồi đẩy xuống*. Router này đã bị gỡ khỏi `main.py` ở commit `f2b33b36` (vì không có auth).

### Vì sao polling vẫn ổn ở đây?
- Tác vụ dài (vài chục giây → vài phút); trễ ≤ 1.8s không ảnh hưởng trải nghiệm.
- DB đã là source of truth → mỗi lần poll là một **snapshot đúng**, không lo mất event, không cần xử lý reconnect.
- Không cần sticky session, không cần cấu hình proxy đặc biệt.

**Cái giá:** N tab × M operation × 1 request / 1.8s. Với vài trăm user đồng thời là hàng trăm request/giây chỉ để hỏi "xong chưa?" — đa số trả về y như lần trước.

---

## 3. Bốn lựa chọn đưa dữ liệu server → client

| | Polling | Long polling | SSE | WebSocket |
| :--- | :--- | :--- | :--- | :--- |
| Chiều | client hỏi | client hỏi, server giữ đến khi có tin | **server → client** | **hai chiều** |
| Giao thức | HTTP thường | HTTP thường | HTTP (`text/event-stream`) | HTTP `Upgrade` → giao thức WS riêng |
| Tự reconnect | không cần | không cần | **có sẵn** trong `EventSource` | phải tự viết |
| Gửi header Auth | ✅ | ✅ | ❌ (`EventSource` không set header) | ❌ (browser không set header khi mở WS) |
| Qua proxy/CDN | dễ | dễ | cần tắt buffering | cần cấu hình `Upgrade` |
| Hợp với | tác vụ dài, ít user | ít dùng nữa | **báo tiến độ, notification** | chat, editor cộng tác, game |

> 💡 **Nhận xét cho dự án này:** Báo tiến độ chỉ cần chiều server → client, nên **SSE là đủ**. WebSocket chỉ thật sự cần khi client cũng phải gửi liên tục (vd: nhiều người cùng sửa một timeline). Ghi chú học tập dùng WebSocket/Socket.IO — đúng về nguyên lý, nhưng đừng mặc định chọn nó.

### Socket.IO khác WebSocket thế nào?
Socket.IO là **thư viện** chạy trên WebSocket (fallback long-polling), thêm: event name, room, namespace, ack, auto-reconnect. Client Socket.IO **không** nói chuyện được với server WebSocket thuần và ngược lại. Python có `python-socketio`; FastAPI có sẵn WebSocket thuần (Starlette).

---

## 4. WebSocket — bản chất cần nắm

### 4.1 Handshake
WebSocket bắt đầu bằng **một request HTTP** rồi "nâng cấp":

```http
GET /ws/projects/123 HTTP/1.1
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13

HTTP/1.1 101 Switching Protocols
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
```

Sau `101`, kết nối TCP đó không còn là HTTP nữa: hai bên gửi **frame** (text, binary, ping, pong, close).

### 4.2 Các vấn đề phải tự lo

| Vấn đề | Cách xử lý |
| :--- | :--- |
| **Xác thực** | Browser không gửi được `Authorization` header khi mở WS → dùng cookie, hoặc token ngắn hạn trên query (`?ticket=...`, xin qua HTTP có JWT trước), hoặc gửi token ở message đầu tiên rồi mới cho join. **Kiểm tra quyền sở hữu project** trước khi join room. |
| **Kết nối "chết lặng"** | Mạng di động/NAT cắt kết nối mà không báo → ping/pong định kỳ (vd 20–30s), quá hạn thì đóng. |
| **Reconnect** | Tự viết với exponential backoff + jitter (1s, 2s, 4s… tối đa ~30s). |
| **Mất event khi offline** | Sau mỗi lần (re)connect → **gọi HTTP lấy snapshot** từ DB. Đây chính là mục 8 của ghi chú: WebSocket chỉ là *chuông báo*, không phải nơi lưu trạng thái. |
| **Event đến sai thứ tự** | `progress` có thể tới sau `completed` → kèm `seq`/`updated_at`, FE bỏ event cũ hơn trạng thái đang có. (Main đã xử lý điều này ở tầng DB: `persist_event` trả `conflict`.) |
| **Proxy/Nginx/Cloudflare** | Nginx cần `proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade";` và tăng `proxy_read_timeout`. Cloudflare cắt kết nối idle ~100s → ping giữ kết nối. |

---

## 5. Nếu muốn thay polling bằng push, gắn vào đâu?

Điểm gắn tự nhiên: **ngay sau khi `handle_compute_event()` commit DB thành công** trong thread `rabbit-main`. Lúc đó DB đã có trạng thái mới → đẩy một thông báo *"operation X vừa đổi"* xuống client.

```mermaid
flowchart LR
    W[Worker] -->|reup.job.events| RMQ[(RabbitMQ)]
    RMQ --> RM[rabbit-main thread]
    RM -->|1. COMMIT| DB[(PostgreSQL)]
    RM -->|2. notify sau commit| HUB[Connection hub\nroom = project_id]
    HUB -->|SSE / WS| FE[SPA]
    FE -->|3. GET snapshot khi cần| API[HTTP API] --> DB
```

### ⚠️ Cạm bẫy lớn nhất: nhiều instance Main

`reup.job.events` là **một queue dùng chung** → RabbitMQ chia event theo kiểu *competing consumers*: mỗi event chỉ tới **một** consumer. Nếu chạy 2 instance Main (2 container, hoặc `uvicorn --workers 2`), user đang nối WS vào instance A có thể không bao giờ thấy event mà instance B nhận.

| Mô hình | Mỗi message tới | Dùng cho |
| :--- | :--- | :--- |
| Competing consumers (1 queue, N consumer) | **1** consumer | Giao việc, ghi DB (đúng như hiện tại) |
| Pub/Sub (fanout exchange, **mỗi instance 1 queue riêng**) | **tất cả** instance | Phát thông báo realtime |

Cách giải (không cần thêm Redis — đúng ý ghi chú mục 5):
1. Giữ nguyên `reup.job.events` cho việc **ghi DB** (chỉ một nơi ghi).
2. Sau commit, publish một bản tin nhỏ vào exchange fanout mới, vd `reup.ui.notify`.
3. Mỗi instance Main khai báo queue **exclusive + auto-delete** (tên ngẫu nhiên) bind vào `reup.ui.notify` → instance nào cũng nhận, rồi tự đẩy cho các client đang nối vào mình.

Lựa chọn khác: PostgreSQL `LISTEN/NOTIFY` (đã có sẵn Postgres), hoặc Redis Pub/Sub (thêm hạ tầng mới).

Hiện tại `Dockerfile` chạy `uvicorn` **một process**, nên bản đầu có thể làm hub trong bộ nhớ — nhưng phải biết rõ giới hạn này trước khi scale.

### Cầu nối thread → asyncio
`rabbit-main` là thread thường (pika, blocking), còn WebSocket/SSE của FastAPI chạy trên event loop asyncio. Không được gọi `await websocket.send_json()` từ thread khác. Dùng:

```python
loop.call_soon_threadsafe(queue.put_nowait, message)   # thread → asyncio.Queue
# hoặc
asyncio.run_coroutine_threadsafe(hub.broadcast(project_id, msg), loop)
```

---

## 6. Ví dụ tối giản (minh họa — CHƯA có trong code)

### Backend: SSE theo project

```python
# Ví dụ học tập, không phải code của dự án
import asyncio, json
from collections import defaultdict
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

router = APIRouter()
_subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)
_loop: asyncio.AbstractEventLoop | None = None  # gán trong lifespan: asyncio.get_running_loop()

def notify_from_thread(project_id: str, payload: dict) -> None:
    """Gọi từ rabbit-main SAU khi commit DB."""
    if _loop is None:
        return
    for q in list(_subscribers.get(project_id, ())):
        _loop.call_soon_threadsafe(q.put_nowait, payload)

@router.get("/api/projects/{project_id}/events")
async def project_events(project_id: str, request: Request, user=Depends(current_user)):
    ensure_project_owner(project_id, user)          # bắt buộc: kiểm tra quyền
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    _subscribers[project_id].add(q)

    async def stream():
        try:
            while not await request.is_disconnected():
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=20)
                    yield f"data: {json.dumps(msg)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"              # comment line giữ kết nối
        finally:
            _subscribers[project_id].discard(q)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"X-Accel-Buffering": "no"})  # tắt buffer nginx
```

So sánh với SSE cũ trong `api/jobs.py`: cái cũ **mỗi kết nối tự query DB mỗi giây** (vẫn là polling, chỉ dời từ client sang server, và giữ một thread bận). Cái mới chỉ gửi khi có event thật.

### Frontend: event chỉ là "chuông", dữ liệu lấy qua HTTP

```ts
// Ví dụ học tập
const es = new EventSource(`/api/projects/${projectId}/events`, { withCredentials: true })
es.onopen = () => void reloadOperations()          // (re)connect → luôn lấy snapshot
es.onmessage = (e) => {
  const { operation_id, status } = JSON.parse(e.data)
  void refreshOperation(operation_id)               // lấy trạng thái chuẩn từ DB
  if (status === 'done') void reloadStudioDocument()
}
// EventSource tự reconnect; vẫn nên giữ polling chậm (vd 15s) làm lưới an toàn
```

> Lưu ý: `EventSource` không gửi `Authorization: Bearer`. Dự án đang dùng JWT trên header → phải chọn cookie hoặc ticket ngắn hạn trên query (xem mục 4.2).

---

## 7. Checklist khi làm realtime cho dự án

- [ ] DB vẫn là source of truth; event chỉ mang `project_id`, `operation_id`, `status`, `progress`, `seq`.
- [ ] Notify **sau** commit, không phải trước (cùng lý do "commit trước khi dispatch" ở bài 03).
- [ ] Auth + kiểm tra quyền project trước khi subscribe.
- [ ] (Re)connect → GET snapshot.
- [ ] Bỏ qua event cũ hơn trạng thái hiện có.
- [ ] Heartbeat < timeout của proxy/CDN.
- [ ] Nhiều instance Main → fanout + queue riêng mỗi instance (hoặc LISTEN/NOTIFY).
- [ ] Giữ polling chậm làm fallback; không xóa hẳn.
- [ ] i18n/không hardcode chuỗi nếu hiển thị thông báo mới trên UI (quy tắc FE của dự án).

---

## 8. Ghi chú: chỗ tài liệu cũ lệch với code (đã sửa 2026-10-30)

| File | Từng ghi | Đã sửa thành |
| :--- | :--- | :--- |
| `README.md`, `01`–`06` | `SQLite`, `storage/clipflow.db` | **PostgreSQL** (`DATABASE_URL=postgresql+psycopg://…`); worker không có `DATABASE_URL` |
| `README.md` | `SPA <--> HTTP REST / WebSocket` | `HTTP REST + polling tiến độ` |
| `README.md` | 4 work queue; Demucs chạy in-process | Thêm `reup.subtitle_region`, `reup.storyboard`, `reup.demucs`, `reup.diarization`; Demucs chạy ở worker |
| `experience/CHEATSHEET.md`, `tech/architect.md` | Queue = `queue.Queue` + thread, SQLite | Ghi chú đây là kiến trúc cũ (`legacy_jobs/`, đóng băng) |

Còn một điểm trong ghi chú học tập HTML (giữ nguyên bản gốc): mục 10 nói "có dead-letter queue" — dự án **chưa có DLQ**; lỗi được xử lý bằng event `failed` + republish job `queued` quá `QUEUED_JOB_RETRY_GRACE`.

---

## 9. Từ khóa học tiếp

`Competing consumers vs Pub/Sub` · `Exclusive / auto-delete queue` · `Server-Sent Events` · `HTTP 101 Switching Protocols` · `Heartbeat / ping-pong` · `Exponential backoff + jitter` · `Transactional outbox` · `PostgreSQL LISTEN/NOTIFY` · `Backpressure` · `asyncio call_soon_threadsafe`

> ⬅️ **Quay lại:** [README — Tổng quan](./README.md)
