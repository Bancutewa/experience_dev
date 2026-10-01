"""Các test đơn lẻ đã chạy ngày 2026-09-24 (xem google_cloud_tts.md mục 1.7–1.8).

Chạy: python probe_test.py <voices|synth|errors|timepoints|quota429|recovery|concurrency>
Key đọc từ GOOGLE_TTS_API_KEY trong backend/.env.
"""
import base64, collections, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

import requests
from dotenv import dotenv_values

KEY = dotenv_values(r"C:\project\tool-cutclip\tool-reup-video\backend\.env")["GOOGLE_TTS_API_KEY"]
H = {"X-Goog-Api-Key": KEY}
V1 = "https://texttospeech.googleapis.com/v1"
TXT = "Xin chào, đây là bài test giọng đọc tiếng Việt."


def synth(voice, text=TXT, enc="LINEAR16", base=V1, extra=None, inp=None, key_headers=H):
    body = {"input": inp or {"text": text}, "voice": {"languageCode": "vi-VN", "name": voice},
            "audioConfig": {"audioEncoding": enc}, **(extra or {})}
    return requests.post(f"{base}/text:synthesize", headers=key_headers, json=body, timeout=60)


def voices():
    r = requests.get(f"{V1}/voices", params={"languageCode": "vi-VN"}, headers=H, timeout=30)
    vs = r.json().get("voices", [])
    print(r.status_code, len(vs), dict(collections.Counter(v["name"].split("-")[2] for v in vs)))
    for v in vs:
        print(v["name"], v["ssmlGender"], v["naturalSampleRateHertz"])


def synth_test():
    for v in ["vi-VN-Chirp3-HD-Aoede", "vi-VN-Chirp3-HD-Charon", "vi-VN-Neural2-A", "vi-VN-Wavenet-B", "vi-VN-Standard-A"]:
        for enc in ("MP3", "LINEAR16"):
            t = time.time(); r = synth(v, enc=enc)
            b = base64.b64decode(r.json()["audioContent"]) if r.ok else b""
            print(f"{v:26} {enc:8} {r.status_code} {time.time()-t:.2f}s {len(b)}B head={b[:4]!r} keys={list(r.json())}")


def errors():
    print("bad voice:", synth("vi-VN-Chirp3-HD-KhongCo").text[:200])
    print("bad key  :", synth("vi-VN-Standard-A", key_headers={"X-Goog-Api-Key": "AIzaSyINVALID000000000000000000000000"}).text[:200])
    long = "Đây là câu tiếng Việt có dấu đầy đủ để đo giới hạn byte của API. " * 80
    print(f"long {len(long)} chars / {len(long.encode())} bytes:", synth("vi-VN-Standard-A", text=long).text[:200])


def timepoints():
    ssml = '<speak>Câu thứ nhất.<mark name="s2"/>Câu thứ hai dài hơn một chút.<mark name="s3"/>Câu ba.</speak>'
    for v in ["vi-VN-Standard-A", "vi-VN-Neural2-A", "vi-VN-Chirp3-HD-Aoede"]:
        r = synth(v, enc="MP3", base="https://texttospeech.googleapis.com/v1beta1",
                  inp={"ssml": ssml}, extra={"enableTimePointing": ["SSML_MARK"]})
        print(v, r.status_code, r.json().get("timepoints"))


def quota429():
    """260 request Chirp3-HD, 30 luồng → vượt 200 RPM."""
    t0 = time.time()
    def one(i):
        r = synth("vi-VN-Chirp3-HD-Aoede", text=f"Xin chào {i}")
        return r.status_code, None if r.ok else r.text, dict(r.headers)
    with ThreadPoolExecutor(30) as p:
        res = list(p.map(one, range(260)))
    print(f"{time.time()-t0:.1f}s", dict(collections.Counter(r[0] for r in res)))
    bad = [r for r in res if r[0] != 200]
    if bad:
        print(bad[0][1]); print({k: v for k, v in bad[0][2].items() if k.lower().startswith(("retry", "x-ratelimit"))} or "no Retry-After / x-ratelimit headers")


def recovery():
    """Chạy ngay sau quota429: probe mỗi 5s tới khi Chirp3-HD hết 429; Neural2 để so sánh."""
    t = time.time()
    for _ in range(20):
        c = synth("vi-VN-Chirp3-HD-Aoede", text="Hồi").status_code
        n = synth("vi-VN-Neural2-A", text="Hồi").status_code
        print(f"+{time.time()-t:4.0f}s chirp3={c} neural2={n}", flush=True)
        if c == 200:
            break
        time.sleep(5)


def concurrency():
    """150 request Standard-A thả cùng lúc (barrier)."""
    gate = threading.Barrier(150)
    def one(i):
        gate.wait(); t = time.time()
        return synth("vi-VN-Standard-A", text=f"Kiểm tra {i}").status_code, time.time() - t
    t0 = time.time()
    with ThreadPoolExecutor(150) as p:
        res = list(p.map(one, range(150)))
    lat = sorted(r[1] for r in res)
    print(f"{time.time()-t0:.1f}s", dict(collections.Counter(r[0] for r in res)),
          f"p50 {lat[75]:.2f} p95 {lat[142]:.2f} max {lat[-1]:.2f}")


if __name__ == "__main__":
    {"voices": voices, "synth": synth_test, "errors": errors, "timepoints": timepoints,
     "quota429": quota429, "recovery": recovery, "concurrency": concurrency}[sys.argv[1]]()
