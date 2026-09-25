"""In timeline luồng + cổng (pacer) — số liệu của architect §1.7.

Dùng đúng class ``_Pacer`` trong repo, chỉ thay lời gọi Google bằng ``sleep``
với thời gian trả về tự đặt → không gọi mạng, không tốn ký tự.

  cd tool-reup-video/backend
  .venv/Scripts/python ../../tian-context/feat/google_cloud_tts_tests/pacer_timeline_demo.py
"""
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, ".")  # chạy từ tool-reup-video/backend
from app.core.config import settings  # noqa: E402
from app.pipeline.tts_providers.google_cloud import _Pacer  # noqa: E402

settings.google_tts_vip_rpm = 180  # 60 / 180 = 0.33s giữa 2 lần gửi


def scenario(title: str, workers: int, latencies: list[float]) -> None:
    pacer = _Pacer("google_tts_vip_rpm")
    t0 = time.monotonic()
    lock = threading.Lock()
    rows = []
    open_now = [0]

    def job(i: int) -> None:
        th = int(threading.current_thread().name.split("_")[-1]) + 1
        arrive = time.monotonic() - t0
        slept = pacer.wait()
        send = time.monotonic() - t0
        with lock:
            open_now[0] += 1
            opened = open_now[0]
        time.sleep(latencies[i])  # giả lập Google xử lý
        done = time.monotonic() - t0
        with lock:
            open_now[0] -= 1
            rows.append((send, f"câu {i + 1:2} luồng {th}: tới cổng {arrive:5.2f}s → ngủ {slept:4.2f}s "
                               f"→ GỬI {send:5.2f}s → có audio {done:5.2f}s (đang mở lúc gửi: {opened})"))

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(job, range(len(latencies))))
    print(f"\n===== {title} =====")
    for _, row in sorted(rows):
        print(row)


if __name__ == "__main__":
    scenario("A. 3 luồng, 4 câu — câu 2 mất 1.67s (xong ở giây 2)", 3, [1.2, 1.67, 1.2, 1.2])
    scenario("B. 8 luồng (adapter thật), 16 câu — mỗi câu 1.2s", 8, [1.2] * 16)
