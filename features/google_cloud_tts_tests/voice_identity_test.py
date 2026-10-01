"""Kiểm tra 40 giọng vi-VN (2026-09-24, xem google_cloud_tts.md §1.9).

  python voice_identity_test.py language   # 40 giọng đọc 1 câu → Whisper small tự đoán ngôn ngữ + chép lời
  python voice_identity_test.py identity   # so PCM Standard / Wavenet / Neural2 cùng chữ cái

Chạy bằng venv backend (cần faster-whisper, numpy). Key đọc từ backend/.env.
"""
import base64
import difflib
import io
import re
import sys
import unicodedata
import wave

import numpy as np
import requests
from dotenv import dotenv_values

KEY = dotenv_values(r"C:\project\tool-cutclip\tool-reup-video\backend\.env")["GOOGLE_TTS_API_KEY"]
H = {"X-Goog-Api-Key": KEY}
V1 = "https://texttospeech.googleapis.com/v1"


def synth(name: str, text: str) -> bytes:
    r = requests.post(f"{V1}/text:synthesize", headers=H, timeout=60, json={
        "input": {"text": text}, "voice": {"languageCode": "vi-VN", "name": name},
        "audioConfig": {"audioEncoding": "LINEAR16"}})
    r.raise_for_status()
    return base64.b64decode(r.json()["audioContent"])


def pcm(wav: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)


def language():
    from faster_whisper import WhisperModel  # medium hết RAM trên máy dev → small
    ref = "Hôm nay trời nắng đẹp, chúng tôi đi dạo quanh hồ Gươm và ăn một bát phở bò."
    names = [v["name"] for v in requests.get(f"{V1}/voices", params={"languageCode": "vi-VN"}, headers=H, timeout=30).json()["voices"]]
    model = WhisperModel("small", device="cpu", compute_type="int8")
    norm = lambda s: re.sub(r"[^\w\s]", "", unicodedata.normalize("NFC", s.lower())).split()
    for n in names:
        segs, info = model.transcribe(io.BytesIO(synth(n, ref)), beam_size=1)  # không truyền language
        txt = " ".join(s.text.strip() for s in segs)
        sim = difflib.SequenceMatcher(None, norm(ref), norm(txt)).ratio()
        print(f"{n:32} lang={info.language} p={info.language_probability:.2f} khớp={sim:.0%} | {txt}")


def identity():
    text = "Giá vàng hôm nay tăng mạnh, nhiều người dân đổ xô đi mua với hy vọng kiếm lời nhanh chóng."
    cache = {}
    get = lambda n: cache.setdefault(n, pcm(synth(f"vi-VN-{n}", text)))
    pairs = [("Neural2-A", "Standard-A"), ("Neural2-A", "Wavenet-A"), ("Neural2-D", "Standard-D"),
             ("Neural2-D", "Wavenet-D"), ("Standard-B", "Wavenet-B"), ("Standard-C", "Wavenet-C"),
             ("Standard-A", "Standard-C")]  # cặp cuối là đối chứng: phải khác
    for a, b in pairs:
        x, y = get(a), get(b)
        k = min(len(x), len(y))
        print(f"{a:11} vs {b:11}: tương quan={np.corrcoef(x[:k], y[:k])[0, 1]:.4f} lệch max={np.abs(x[:k] - y[:k]).max():.0f}")


if __name__ == "__main__":
    {"language": language, "identity": identity}[sys.argv[1]]()
