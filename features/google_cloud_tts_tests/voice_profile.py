"""Tổng hợp 1 câu mẫu cho từng giọng rồi đo đặc trưng âm thanh.

- f0_med  : cao độ trung vị (Hz) — trầm / cao
- f0_var  : độ lệch cao độ (semitone) — đều đều / biểu cảm
- rate    : ký tự / giây — chậm / nhanh
- bright  : trọng tâm phổ (Hz) — ấm / sáng
"""
import base64, io, json, sys, time, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
from dotenv import dotenv_values

KEY = dotenv_values(r"C:\project\tool-cutclip\tool-reup-video\backend\.env")["GOOGLE_TTS_API_KEY"]
H = {"X-Goog-Api-Key": KEY}
V1 = "https://texttospeech.googleapis.com/v1"
OUT = sys.argv[1]
TEXTS = {
    "vi-VN": "Xin chào các bạn, hôm nay chúng ta sẽ cùng nhau khám phá một câu chuyện thật thú vị.",
    "cmn-CN": "大家好，今天我们一起来探索一个非常有趣的故事。",
    "en-US": "Hello everyone, today we are going to explore a really interesting story together.",
}
JOBS = []
for loc in ("vi-VN", "cmn-CN"):
    for v in requests.get(f"{V1}/voices", params={"languageCode": loc}, headers=H, timeout=30).json()["voices"]:
        parts = v["name"].split("-"); model = parts[2] if len(parts) >= 4 else ""
        if model in ("Chirp3", "Standard"):
            JOBS.append((loc, v["name"], v["ssmlGender"].lower()))
for v in requests.get(f"{V1}/voices", params={"languageCode": "en-US"}, headers=H, timeout=30).json()["voices"]:
    parts = v["name"].split("-")
    if len(parts) >= 4 and parts[2] == "Standard":
        JOBS.append(("en-US", v["name"], v["ssmlGender"].lower()))


def f0_track(x, sr):
    frame, hop = int(0.04 * sr), int(0.01 * sr)
    lo, hi = int(sr / 400), int(sr / 60)
    energy_gate = 0.02 * np.max(np.abs(x))
    out = []
    for s in range(0, len(x) - frame, hop):
        f = x[s:s + frame] - x[s:s + frame].mean()
        if np.sqrt(np.mean(f ** 2)) < energy_gate:
            continue
        ac = np.correlate(f, f, "full")[frame - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.5:
            out.append(sr / lag)
    return np.array(out)


def profile(job):
    loc, name, gender = job
    r = requests.post(f"{V1}/text:synthesize", headers=H, timeout=60, json={
        "input": {"text": TEXTS[loc]}, "voice": {"languageCode": loc, "name": name},
        "audioConfig": {"audioEncoding": "LINEAR16"}})
    r.raise_for_status()
    raw = base64.b64decode(r.json()["audioContent"])
    open(f"{OUT}/{name}.wav", "wb").write(raw)
    with wave.open(io.BytesIO(raw)) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
    nz = np.nonzero(np.abs(x) > 0.02 * np.abs(x).max())[0]
    speech = x[nz[0]:nz[-1]] if len(nz) else x
    f0 = f0_track(speech, sr)
    spec = np.abs(np.fft.rfft(speech)); freqs = np.fft.rfftfreq(len(speech), 1 / sr)
    return {
        "loc": loc, "name": name, "gender": gender,
        "f0_med": round(float(np.median(f0)), 1) if len(f0) else None,
        "f0_var": round(float(np.std(12 * np.log2(f0 / np.median(f0)))), 2) if len(f0) else None,
        "rate": round(len(TEXTS[loc]) / (len(speech) / sr), 2),
        "bright": round(float((spec * freqs).sum() / spec.sum())),
        "dur": round(len(speech) / sr, 2),
    }


with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(profile, JOBS))
json.dump(rows, open(f"{OUT}/profiles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(rows), "giọng đã đo")
