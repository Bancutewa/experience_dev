"""Timeline 8 luồng + cửa sổ 60s — số liệu architect §1.7.

Mô phỏng theo sự kiện, dùng ĐÚNG class ``_MinuteWindow`` trong repo với đồng hồ
giả (không sleep thật, không gọi Google): mỗi câu Google mất ``LATENCY`` giây,
luồng nào rảnh sớm nhất thì lấy câu kế tiếp (y như ThreadPoolExecutor).

  cd tool-reup-video/backend
  .venv/Scripts/python ../../tian-context/feat/google_cloud_tts_tests/window_timeline_demo.py [số_câu] [rpm]
"""
import sys
from types import SimpleNamespace

sys.path.insert(0, ".")  # chạy từ tool-reup-video/backend
from app.core.config import settings  # noqa: E402
from app.pipeline.tts_providers import google_cloud  # noqa: E402

THREADS, LATENCY = 8, 1.2
n_lines = int(sys.argv[1]) if len(sys.argv) > 1 else 300
settings.google_tts_vip_rpm = int(sys.argv[2]) if len(sys.argv) > 2 else 200

clock = [0.0]
google_cloud.time = SimpleNamespace(monotonic=lambda: clock[0], sleep=lambda s: None)
window = google_cloud._MinuteWindow("google_tts_vip_rpm")

free_at = [0.0] * THREADS  # lúc mỗi luồng rảnh
rows = []
for i in range(n_lines):
    th = min(range(THREADS), key=lambda k: free_at[k])  # luồng rảnh sớm nhất lấy câu
    clock[0] = free_at[th]
    slept = window.wait()
    send = clock[0] + slept
    free_at[th] = send + LATENCY
    rows.append((i + 1, th + 1, clock[0], slept, send, send + LATENCY))

open_max = max(sum(1 for r in rows if r[4] <= t < r[5]) for t in (r[4] for r in rows))
print(f"{n_lines} câu, {THREADS} luồng, Google {LATENCY}s/câu, tối đa {settings.google_tts_vip_rpm} câu / 60s")
for no, th, arrive, slept, send, done in rows:
    lim = settings.google_tts_vip_rpm
    if no <= 10 or lim - 4 <= no <= lim + 12 or no > n_lines - 3:
        print(f"câu {no:3} luồng {th}: tới {arrive:6.2f}s → ngủ {slept:5.2f}s → GỬI {send:6.2f}s → có audio {done:6.2f}s")
    elif no in (11, lim + 13):
        print("  ...")
print(f"xong câu 200 lúc {rows[min(199, n_lines - 1)][5]:.1f}s | xong hết lúc {max(r[5] for r in rows):.1f}s | "
      f"request mở cùng lúc tối đa {open_max}")
