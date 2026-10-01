"""2 video lồng tiếng cùng lúc, dùng chung cửa sổ 60s — số liệu architect §1.4.

Luồng thật + đúng logic ``_MinuteWindow`` (google_cloud.py:69-80), thu nhỏ thời
gian 10 lần để chạy nhanh (cửa sổ 6s, Google giả 0.06s/câu) rồi nhân lại khi in.
Mỗi video 8 luồng như adapter. Không gọi Google, không tốn ký tự.

  cd tool-reup-video/backend
  .venv/Scripts/python ../../tian-context/feat/google_cloud_tts_tests/two_jobs_demo.py
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

SCALE = 10
WINDOW, LATENCY, RPM = 60 / SCALE, 0.6 / SCALE, 180  # 0.6s/câu = đo thật với 8 luồng


class Window:
    def __init__(self):
        self.lock, self.start, self.count = threading.Lock(), None, 0

    def wait(self) -> float:
        with self.lock:
            now = time.monotonic()
            if self.start is None or now >= self.start + WINDOW:
                self.start, self.count = now, 0
            if self.count >= RPM:
                self.start, self.count = self.start + WINDOW, 0
            self.count += 1
            sleep_for = max(0.0, self.start - now)
        time.sleep(sleep_for)
        return sleep_for


def job(name, n_lines, start_at, limiter, t0, out):
    time.sleep(start_at / SCALE)
    begin = time.monotonic()
    waited = []

    def one(_):
        waited.append(limiter.wait())
        time.sleep(LATENCY)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, range(n_lines)))
    out[name] = ((begin - t0) * SCALE, (time.monotonic() - t0) * SCALE, (time.monotonic() - begin) * SCALE,
                 sum(1 for w in waited if w > 0), max(waited, default=0) * SCALE)


def scenario(title, big_lines, small_start):
    limiter, out, t0 = Window(), {}, time.monotonic()
    jobs = [("video 1 phút ", 12, small_start)]
    if big_lines:
        jobs.insert(0, ("video 10 phút", big_lines, 0))
    threads = [threading.Thread(target=job, args=(n, c, s, limiter, t0, out)) for n, c, s in jobs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"\n== {title}")
    for name, (b, e, d, n_wait, max_wait) in out.items():
        print(f"  {name}: bắt đầu {b:5.1f}s → xong {e:5.1f}s (mất {d:5.1f}s) | "
              f"câu phải ngủ chờ cửa sổ: {n_wait:3} | ngủ lâu nhất {max_wait:4.1f}s")


if __name__ == "__main__":
    scenario("A. video 10 phút = 150 câu, video 1 phút (12 câu) bấm sau 5s", 150, 5)
    scenario("B. video 10 phút = 300 câu, video 1 phút bấm sau 5s", 300, 5)
    scenario("C. video 10 phút = 300 câu, video 1 phút bấm sau 20s (cửa sổ đã hết lượt)", 300, 20)
    scenario("D. chỉ chạy riêng video 1 phút (để so)", 0, 0)
