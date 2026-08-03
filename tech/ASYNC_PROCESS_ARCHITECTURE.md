# Phân Tích Kiến Trúc Bất Đồng Bộ & Vận Hành Process Trong ClipFlow AI

> **Đường dẫn repo:** `c:\project\tool-cutclip\tool-reup-video`  
> **Tệp tài liệu:** `tian-context/ASYNC_PROCESS_ARCHITECTURE.md`  
> **Ngày cập nhật:** 03/08/2026

---

## 🏗️ 1. Cấu Trúc Tổng Quan Về Bất Đồng Bộ (Async Architecture)

Dự án **ClipFlow AI** sử dụng mô hình **In-Memory Task Queue + Single Worker Daemon Thread** kết hợp với **Killable Subprocess Grouping** và **ProcessPoolExecutor Multi-core Parallelism**.

```mermaid
flowchart TD
    Client[React SPA Frontend] -->|1. HTTP Request\nPOST /api/projects/1/localize| API[FastAPI Endpoint]
    API -->|2. Cập nhật Status trong DB & Enqueue| Queue[In-Memory queue.Queue\nWorkItem action, project_id]
    API -->|3. Trả về HTTP 200/202 lập tức| Client
    
    subgraph Background Worker Engine
        Queue -->|4. Pop item tuần tự| WorkerThread[Daemon Worker Thread\nproject-worker]
        WorkerThread -->|5. Run Orchestrator| Orch[Orchestration Layer]
        
        Orch -->|Tác vụ CLI nặng| Subproc[run_registry.run_command\nstart_new_session=True]
        Subproc --> FFmpeg[FFmpeg Process Group]
        Subproc --> Whisper[Whisper CLI Process]
        Subproc --> Demucs[Demucs CLI Process]
        
        Orch -->|Tác vụ CPU-bound nhiều clip| ProcessPool[ProcessPoolExecutor\nMulti-core Parallelism]
    end
```

---

## ⚡ 2. Cơ Chế Hàng Chờ Ngầm (Task Queue & Dispatcher)

### 2.1 Hàng chờ In-Memory (`project_queue.py`)
- **Quản lý hàng chờ:** Dự án sử dụng `queue.Queue[WorkItem]` chuẩn của Python thread-safe.
- **Cấu trúc WorkItem:**
  ```python
  @dataclass(frozen=True)
  class WorkItem:
      action: str       # "analyze", "translate", "rewrite", "prepare_localization", "render"...
      object_id: int    # ID của project hoặc output cần xử lý
  ```
- **Hàm `enqueue(action, object_id)`:** Khi API nhận request từ người dùng, nó gọi `enqueue()` để đẩy công việc vào hàng chờ và lập tức trả phản hồi về cho Frontend mà không bắt trình duyệt phải chờ pipeline hoàn thành.

### 2.2 Daemon Worker Thread (`_loop()`)
- Khi ứng dụng FastAPI khởi tạo (`start()`), một Daemon Thread duy nhất tên là `project-worker` được kích hoạt chạy ngầm liên tục:
  ```python
  def start() -> None:
      global _started
      with _lock:
          if _started:
              return
          threading.Thread(
              target=_loop, name="project-worker", daemon=True
          ).start()
          _started = True
  ```
- Hàm `_loop()` liên tục rút các `WorkItem` ra khỏi hàng chờ và gọi `_dispatch(item)` để chạy pipeline tương ứng.

### 2.3 Cơ chế tự khôi phục công việc khi Restart (`requeue_pending()`)
- Nếu server/app bị crash hoặc restart đột ngột khi dự án đang xử lý dở dang (ví dụ ở trạng thái `transcribing`, `translating`, `rendering`):
- Lúc FastAPI startup, ứng dụng gọi `requeue_pending()`, quét SQLite DB lấy tất cả các project có trạng thái chờ/đang chạy và tự động đẩy lại vào `queue.Queue`.

---

## 🛠️ 3. Quản Lý Process Ngầm & Ngắt Lệnh Tức Thời (`run_registry.py`)

Các công cụ xử lý video/audio như **yt-dlp, Whisper, Demucs, FFmpeg** là những tác vụ ngốn tài nguyên và chạy lâu. Ứng dụng quản lý các tiến trình này theo mô hình **Killable Subprocess Grouping**.

### 3.1 Gắn Context Thread (`ContextVar`)
- Khi Worker Thread bắt đầu xử lý một `WorkItem`, nó gọi `run_registry.begin_run(project_id, action)`.
- `_current_project_id` sử dụng `ContextVar` để ghi nhớ `project_id` đang được thực thi trên thread đó:
  ```python
  _current_project_id: ContextVar[int | None] = ContextVar(
      "run_registry_project_id", default=None
  )
  ```

### 3.2 Khởi tạo Process Group (`start_new_session=True`)
- Mọi lệnh CLI ngoài thay vì gọi `subprocess.run` trực tiếp đều phải thông qua `run_registry.run_command(...)`.
- Lệnh được khởi tạo với `start_new_session=True` để tạo một **Process Group độc lập (PGID)**:
  ```python
  proc = subprocess.Popen(
      cmd,
      stdout=subprocess.PIPE,
      stderr=subprocess.PIPE,
      text=True,
      start_new_session=True, # Gom tất cả tiến trình con của FFmpeg/Whisper vào 1 group
  )
  register_process(pid, proc)
  ```

### 3.3 Thuật toán Ngắt lệnh lập tức khi người dùng bấm Stop (`request_stop`)
Khi người dùng bấm nút **Tạm dừng / Hủy** trên giao diện:
1. API gọi `run_registry.request_stop(project_id)`.
2. Hệ thống đặt cờ `stop_requested = True`.
3. Hàm `_kill_process()` tìm `pgid` (Process Group ID) và gửi tín hiệu `SIGTERM` tiêu diệt toàn bộ cây tiến trình:
   ```python
   def _kill_process(proc: subprocess.Popen) -> None:
       if proc.poll() is not None:
           return
       pgid = os.getpgid(proc.pid)
       
       # Gửi SIGTERM tới toàn bộ Process Group
       if pgid:
           os.killpg(pgid, signal.SIGTERM)
       else:
           proc.terminate()

       # Grace period 2 giây
       deadline = time.monotonic() + 2.0
       while time.monotonic() < deadline:
           if proc.poll() is not None:
               return
           time.sleep(0.05)

       # Nếu sau 2 giây vẫn chưa tắt -> Gửi SIGKILL diệt triệt để
       if pgid:
           os.killpg(pgid, signal.SIGKILL)
       else:
           proc.kill()
   ```
4. Khi lệnh CLI bị hủy, `run_command` bắt được trạng thái ngắt và quăng ngoại lệ `ProjectStopped`, đưa Worker Thread trở lại trạng thái an toàn mà không làm rò rỉ (leak) bất kỳ process ngầm nào.

---

## 🚀 4. Đa Tiến Trình Tận Dụng Multi-core CPU (`ProcessPoolExecutor`)

Đối với các tác vụ xử lý hàng loạt tệp video nhỏ (như cắt video thành hàng chục phân đoạn nhỏ trong `alignment.py`), nếu chạy tuần tự trên 1 thread sẽ rất chậm và bị nghẽn bởi Python GIL.

Hệ thống sử dụng **`concurrent.futures.ProcessPoolExecutor`** để phân chia công việc cho nhiều CPU Core cùng xử lý song song:

```python
# Tệp alignment.py: Cắt và kéo chậm hàng chục clip video song song
with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
    futures = [
        executor.submit(
            _cut_video_get_duration,
            idx,
            task,
            novoice_mp4,
            preset,
            crf,
            fps_mode
        )
        for idx, task in enumerate(tasks)
    ]
    results = [f.result() for f in futures]
```

---

## 📊 5. Bảng Tổng Kết Cơ Chế Bất Đồng Bộ Trong Dự Án

| Tầng / Thành phần | Công nghệ / Thư viện sử dụng | Vai trò & Mục đích |
| :--- | :--- | :--- |
| **API Layer** | FastAPI (ASGI / `asyncdef` & `def`) | Tiếp nhận HTTP Request, đẩy task vào Queue và trả response nhanh cho UI. |
| **Task Queue** | `queue.Queue[WorkItem]` (In-Memory) | Hàng chờ công việc thread-safe giữa API và Worker. |
| **Worker Engine** | `threading.Thread(daemon=True)` | Vòng lặp đơn rút task từ Queue để chạy pipeline ngầm. |
| **CLI Execution** | `subprocess.Popen(start_new_session=True)` | Gom tiến trình FFmpeg/Whisper/Demucs vào Process Group riêng. |
| **Process Control** | `run_registry.py` + `ContextVar` | Quản lý, kiểm soát và diệt sạch Process Group (`SIGTERM` / `SIGKILL`) khi hủy task. |
| **Parallel Processing** | `concurrent.futures.ProcessPoolExecutor` | Tận dụng đa nhân CPU để cắt/xử lý nhiều phân đoạn clip song song. |
| **Recovery Engine** | `requeue_pending()` | Tự động khôi phục và đẩy lại các task dở dang vào Queue khi ứng dụng restart. |
