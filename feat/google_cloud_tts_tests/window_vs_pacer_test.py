"""So 2 cách giới hạn tốc độ trên Chirp3-HD thật (quota 200 req/phút/project).

  window N   — đề xuất mentor: mỗi cửa sổ 60s (tính từ request đầu) bắn tối đa N
               câu càng nhanh càng tốt, đủ N thì ngủ tới hết 60s rồi mở cửa sổ mới.
  pacer  N   — cách hiện tại: 2 lần gửi cách nhau 60/N giây.

  cd tool-reup-video/backend
  .venv/Scripts/python ../../tian-context/feat/google_cloud_tts_tests/window_vs_pacer_test.py window 200
Không retry 429 — đếm thẳng để thấy cách giới hạn có giữ được dưới quota không.
"""
import collections
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from dotenv import dotenv_values

KEY = dotenv_values(".env")["GOOGLE_TTS_API_KEY"]
URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
VOICE = "vi-VN-Chirp3-HD-Aoede"
N_SENTENCES, THREADS = int(__import__("os").environ.get("N", "300")), 8


class Window:
    """Mentor: đếm số câu trong cửa sổ 60s; đủ ``limit`` thì ngủ tới hết cửa sổ."""

    def __init__(self, limit: int):
        self.limit, self.lock = limit, threading.Lock()
        self.start, self.count = None, 0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            if self.start is None or now >= self.start + 60:   # cửa sổ cũ đã hết → mở mới
                self.start, self.count = now, 0
            if self.count >= self.limit:                        # hết lượt → đặt chỗ ở cửa sổ kế
                self.start, self.count = self.start + 60, 0
            self.count += 1
            sleep_for = self.start - now        # >0 khi chỗ của mình nằm ở cửa sổ tương lai
        time.sleep(max(0.0, sleep_for))


class Pacer:
    """Hiện tại: 2 lần gửi cách nhau 60/rpm giây."""

    def __init__(self, rpm: int):
        self.interval, self.lock, self.next = 60 / rpm, threading.Lock(), 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            start = max(now, self.next)
            self.next = start + self.interval
        time.sleep(start - now)


def main(mode: str, n: int) -> None:
    gate = Window(n) if mode == "window" else Pacer(n)
    t0 = time.monotonic()
    lock, log = threading.Lock(), []
    session = requests.Session()

    def one(i: int) -> None:
        gate.wait()
        sent = time.monotonic() - t0
        r = session.post(URL, headers={"X-Goog-Api-Key": KEY}, timeout=60, json={
            "input": {"text": f"Xin chào, câu số {i + 1}."},
            "voice": {"languageCode": "vi-VN", "name": VOICE},
            "audioConfig": {"audioEncoding": "LINEAR16"}})
        with lock:
            log.append((sent, time.monotonic() - t0, r.status_code))

    with ThreadPoolExecutor(THREADS) as pool:
        list(pool.map(one, range(N_SENTENCES)))

    log.sort()
    codes = collections.Counter(c for _, _, c in log)
    ok = [d for _, d, c in log if c == 200]
    first429 = next((s for s, _, c in log if c == 429), None)
    print(f"{mode} {n}: {N_SENTENCES} câu, {THREADS} luồng → {dict(codes)}")
    print(f"  câu cuối xong lúc {max(d for _, d, _ in log):.1f}s | câu OK thứ 200 xong lúc "
          f"{sorted(ok)[199]:.1f}s" if len(ok) >= 200 else "  <200 câu OK")
    print(f"  429 đầu tiên lúc gửi {first429:.1f}s" if first429 is not None else "  không có 429")
    buckets = collections.Counter(int(s // 10) * 10 for s, _, _ in log)
    print("  số câu GỬI theo từng 10s:", {f"{k}-{k + 10}s": v for k, v in sorted(buckets.items())})
    bad = collections.Counter(int(s // 10) * 10 for s, _, c in log if c == 429)
    if bad:
        print("  số 429 theo từng 10s:", {f"{k}-{k + 10}s": v for k, v in sorted(bad.items())})


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
