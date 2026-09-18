claude --resume 895b0a8d-a1f3-4692-8d2e-cb574dddece7
claude --resume 3df69e21-57c6-409b-b28b-ad0a496e9c0b
# Phase 2: Fix Vibi SRT Bulk Timeout & Chống Vòng Lặp Fallback Đốt Credit

**Status:** **PLANNING / PENDING IMPLEMENTATION**
**Tài liệu liên quan:** `HandleVibiSRT.claude.md` (Phase 1 đã xong)

---

## 1. Tóm tắt vấn đề (Root Cause Analysis)

### Hiện tượng
Khi tạo lồng tiếng với Vibi qua chế độ SRT bulk, thỉnh thoảng pipeline báo lỗi, tiến trình bị kéo dài (9 - 15 phút), hoặc fail toàn bộ (`TTS thiếu 9/9 đoạn (fail_ratio=100%)`). Kiểm tra history trên Vibi thì thấy credits bị trừ gấp đôi: vừa trừ tiền task SRT bulk, vừa trừ tiếp hàng chục task per-cue lẻ.

### 3 nguyên nhân cốt lõi được đo đạc thực tế:

1. **Tốc độ Vibi upstream trồi sụt:**
   * Bình thường: Vibi xử lý SRT cực nhanh: `0.3s - 0.8s / câu` (172 câu chỉ mất 54 giây).
   * Khi Vibi bị nghẽn nội bộ (batch worker bận): Tốc độ tụt xuống `10s - 16s / câu`. Video 35 câu cần ~550 giây (~9 phút), 69 câu cần ~720 giây (~12 phút).
   * Bản thân Vibi **không bị fail**, task bulk vẫn chạy ngầm tới `completed` và vẫn trừ credit đủ.

2. **Timeout của app quá ngắn cho chế độ bulk:**
   * Cấu hình `vibi_poll_timeout = 180s` (3 phút) được kế thừa từ lúc app chỉ gọi TTS **từng câu một**.
   * Khi thêm tính năng SRT bulk (hàng chục đến hàng trăm câu), code vẫn tái sử dụng mốc 180s này.
   * Gặp lúc Vibi xử lý chậm, app đếm đúng 180s là raise `TTSError("Vibi quá thời gian chờ (180s)...")` và vứt bỏ kết quả.

3. **Fallback sai tình huống ("đổ dầu vào lửa"):**
   * Trong `adapter.py:232`, khối `try ... bulk(...) except Exception:` bắt trần mọi lỗi để fallback về gọi từng câu lẻ (`per-cue`).
   * Mục đích ban đầu: Phòng khi Vibi bỏ chế độ SRT hoặc file SRT lỗi cú pháp (fail nhanh trong 2 giây) thì bắn câu lẻ để cứu app.
   * Nhưng khi gặp lỗi **Timeout**: Task bulk chưa có câu nào kịp tải về -> Fallback đem toàn bộ 35 - 70 câu ra bắn 35 - 70 request đơn lẻ vào đúng lúc Vibi đang nghẽn.
   * **Hậu quả:** Mất trắng credit của task bulk + mất thêm credit của hàng chục task lẻ + làm nghẽn nặng thêm hàng đợi Vibi.

---

## 2. Giải pháp kỹ thuật

### Bước 1: Tách riêng Timeout cho Bulk SRT (`VIBI_BULK_POLL_TIMEOUT`)
* Giữ `vibi_poll_timeout = 180s` cho per-cue (1 câu 180s là quá đủ, fail sớm để retry).
* Thêm `vibi_bulk_poll_timeout = 1200s` (20 phút, có thể config qua `.env`).
* Bulk chỉ là 1 HTTP request poll trạng thái, việc chờ 15 - 20 phút không tốn CPU hay tài nguyên máy chủ mình.

### Bước 2: Truyền timeout tùy biến vào `_poll_until_ready`
* Cập nhật `_poll_until_ready(task_id, on_poll=None, timeout=None)` trong `vibi.py`.
* Trong `_synthesize_srt_chunk`, gọi `_poll_until_ready` với `timeout=settings.vibi_bulk_poll_timeout`.

### Bước 3: Chặn fallback vô tội vạ khi bị Timeout
* Phân loại lỗi tại `adapter.py`:
  * Nếu lỗi là **Timeout** (`TTSError` do quá thời gian chờ): **KHÔNG fallback**. Raise lỗi luôn để dừng, vì Vibi đang nghẽn thì bắn hàng chục request lẻ chỉ làm cháy tài khoản và nghẽn thêm.
  * Nếu lỗi là **Fatal** (Auth 401, hết tiền, 422...): Không fallback.
  * Chỉ fallback khi lỗi định dạng SRT (`is_srt: false` hoặc Vibi không hỗ trợ SRT).

---

## 3. Chi tiết các file cần sửa

### File 1: `backend/app/core/config.py`
Thêm cấu hình timeout riêng cho bulk:
```python
# Trong Settings.__init__
self.vibi_poll_timeout = float(os.getenv("VIBI_POLL_TIMEOUT", "180"))
self.vibi_bulk_poll_timeout = float(os.getenv("VIBI_BULK_POLL_TIMEOUT", "1200"))
```

### File 2: `backend/app/pipeline/tts_providers/vibi.py`
1. Sửa hàm `_poll_until_ready`:
```python
def _poll_until_ready(
    self,
    task_id: str,
    on_poll: Callable[[int], None] | None = None,
    timeout: float | None = None,
) -> dict:
    interval = max(0.5, float(settings.vibi_poll_interval or 2.0))
    timeout_sec = timeout if timeout is not None else float(settings.vibi_poll_timeout or 180.0)
    deadline = time.monotonic() + max(10.0, timeout_sec)
    url = f"{self.base_url}/history/{task_id}"
    ...
    if time.monotonic() >= deadline:
        raise TTSError(
            f"Vibi quá thời gian chờ ({int(timeout_sec)}s, "
            f"task {task_id}, trạng thái {status or '?'})"
        )
```

2. Truyền `timeout` trong `_synthesize_srt_chunk`:
```python
# Dòng ~291
task_id = self._create_task(srt, voice, language, engine)
body = self._poll_until_ready(
    task_id,
    on_poll=on_poll,
    timeout=settings.vibi_bulk_poll_timeout,
)
```

### File 3: `backend/app/services/tts_services/engines/adapter.py`
Chặn fallback mù quáng khi dính Timeout:
```python
# Dòng ~232
try:
    bulk(pending, language, voice, on_progress=bulk_progress)
except Exception as exc:
    # Nếu là timeout do Vibi chậm, việc fallback bắn từng câu sẽ làm nghẽn nặng hơn và đốt x2 credits
    err_str = str(exc).lower()
    if "quá thời gian chờ" in err_str or "timeout" in err_str:
        log.error("TTS bulk timeout sau thời gian chờ dài, dừng tiến trình tránh nghẽn: %s", exc)
        raise exc
    log.warning("TTS bulk lỗi định dạng/hỗ trợ, quay về gọi từng đoạn: %s", exc, exc_info=True)
```

---

## 4. Kế hoạch kiểm thử (Verification Plan)

1. **Unit test / Mock test (`backend/tests/test_tts_providers.py`):**
   * Test `_poll_until_ready` nhận đúng tham số `timeout` custom.
   * Test nhánh timeout ném `TTSError` chứa đúng số giây của `vibi_bulk_poll_timeout`.
2. **Kiểm tra thực tế với SRT bulk:**
   * Chạy thử 1 task SRT với mock timeout ngắn để kiểm tra xem `adapter.py` có bắt đúng lỗi timeout và ngừng fallback hay không.
   * Chạy thử 1 video thật qua endpoint dub để xác nhận SRT bulk hoàn thành mượt mà trong 1 request duy nhất.