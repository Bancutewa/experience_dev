"""Mô phỏng 1 job dub 260 câu trên Chirp3-HD (quota 200 RPM).

A: bắn dồn 30 luồng; câu nào 429 thì chờ 15s → 30s → 60s rồi gửi lại.
B: rate limiter 180 RPM (3 req/s đều đặn), vẫn giữ retry 429 làm lưới an toàn.
Mỗi request là đồng bộ: response chứa luôn audio, không có bước poll.
"""
import io
import sys
import threading
import time
import wave
import base64
import collections
from concurrent.futures import ThreadPoolExecutor

import requests
from dotenv import dotenv_values

KEY = dotenv_values(r"C:\project\tool-cutclip\tool-reup-video\backend\.env")["GOOGLE_TTS_API_KEY"]
URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
VOICE = "vi-VN-Chirp3-HD-Aoede"

BASE = [
    "Hôm nay chúng ta sẽ cùng nhau khám phá một địa điểm du lịch nổi tiếng ở miền Bắc",
    "Anh ấy mở cửa bước vào phòng và nhận ra mọi thứ đã thay đổi hoàn toàn",
    "Đây là bí quyết giúp món ăn giữ được hương vị đậm đà suốt nhiều giờ",
    "Nếu bạn thấy video hữu ích thì đừng quên bấm theo dõi kênh nhé",
    "Chiếc xe lao nhanh trên con đường vắng, bỏ lại phía sau một làn khói mờ",
    "Các nhà khoa học vừa công bố một phát hiện có thể thay đổi cách chúng ta hiểu về vũ trụ",
    "Cô ấy mỉm cười, nhưng trong ánh mắt vẫn còn một nỗi buồn khó tả",
    "Bước tiếp theo, bạn chỉ cần trộn đều hỗn hợp và để nghỉ khoảng mười lăm phút",
    "Trận đấu kết thúc với tỷ số hai một, một kết quả không ai ngờ tới",
    "Thật không thể tin được, mọi chuyện lại bắt đầu từ một lá thư cũ bị bỏ quên",
]
SENTENCES = [f"{BASE[i % len(BASE)]}, phần {i + 1}." for i in range(260)]


def wav_seconds(data: bytes) -> float:
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes() / w.getframerate()


class Limiter:
    """Token bucket đơn giản: tối đa `rpm` request/phút, rải đều."""

    def __init__(self, rpm: float):
        self.interval = 60.0 / rpm
        self.next = time.monotonic()
        self.lock = threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            slot = max(now, self.next)
            self.next = slot + self.interval
        time.sleep(max(0.0, slot - now))


def run(label: str, workers: int, limiter: Limiter | None):
    t0 = time.monotonic()
    log = []  # (idx, attempt, status, start, latency)
    lock = threading.Lock()
    results = {}

    def job(i: int):
        s = requests.Session()
        for attempt, backoff in enumerate([15, 30, 60, 60, 60], start=1):
            if limiter:
                limiter.wait()
            st = time.monotonic()
            r = s.post(URL, headers={"X-Goog-Api-Key": KEY}, json={
                "input": {"text": SENTENCES[i]},
                "voice": {"languageCode": "vi-VN", "name": VOICE},
                "audioConfig": {"audioEncoding": "LINEAR16"},
            }, timeout=60)
            lat = time.monotonic() - st
            with lock:
                log.append((i, attempt, r.status_code, st - t0, lat))
            if r.ok:
                audio = base64.b64decode(r.json()["audioContent"])
                results[i] = (attempt, time.monotonic() - t0, lat, wav_seconds(audio))
                return
            if r.status_code != 429:
                results[i] = ("ERR", r.status_code, r.text[:200])
                return
            time.sleep(backoff)
        results[i] = ("GAVE_UP",)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(job, range(len(SENTENCES))))
    total = time.monotonic() - t0

    ok = {i: v for i, v in results.items() if isinstance(v[0], int)}
    lost = {i: v for i, v in results.items() if not isinstance(v[0], int)}
    first_try = [v for v in ok.values() if v[0] == 1]
    retried = [v for v in ok.values() if v[0] > 1]
    lat_ok = sorted(e[4] for e in log if e[2] == 200)
    done_times = sorted(v[1] for v in ok.values())
    print(f"\n===== {label} =====")
    print(f"câu: {len(SENTENCES)} | ký tự: {sum(map(len, SENTENCES))} | tổng thời gian: {total:.1f}s")
    print(f"thành công: {len(ok)} (lần đầu {len(first_try)}, sau retry {len(retried)}) | mất: {len(lost)} {list(lost.values())[:3]}")
    print("số request theo status:", dict(collections.Counter(e[2] for e in log)))
    if done_times:
        n200 = min(200, len(done_times))
        print(f"thời điểm xong câu thứ 1: {done_times[0]:.2f}s | câu thứ {n200}: {done_times[n200 - 1]:.2f}s | câu cuối: {done_times[-1]:.2f}s")
    if lat_ok:
        q = lambda p: lat_ok[min(len(lat_ok) - 1, int(p * len(lat_ok)))]
        print(f"latency 1 request thành công (gửi → nhận audio): min {lat_ok[0]:.2f}s p50 {q(.5):.2f}s p95 {q(.95):.2f}s max {lat_ok[-1]:.2f}s")
    first429 = [e for e in log if e[2] == 429]
    if first429:
        print(f"429 đầu tiên lúc {min(e[3] for e in first429):.1f}s; tổng 429: {len(first429)}")
        print("số lần thử của các câu retry:", dict(collections.Counter(v[0] for v in retried)))
    audio = sum(v[3] for v in ok.values())
    print(f"tổng audio sinh ra: {audio:.0f}s ({audio / 60:.1f} phút)")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "A":
        run("A: dồn 30 luồng + retry 429 (15/30/60s)", 30, None)
    else:
        run("B: rate limiter 180 RPM + retry 429", 30, Limiter(180))
