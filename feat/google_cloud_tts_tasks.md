# Tasks: tích hợp Google Cloud TTS (VIP + Bình dân)

> Tách từ [`google_cloud_tts_architect.md`](google_cloud_tts_architect.md) thành 6 task, làm **theo thứ tự**.
> Luồng chạy chi tiết: architect §1. Nghiên cứu và nguồn: [`google_cloud_tts.md`](google_cloud_tts.md).
> Repo `tool-reup-video`, branch `feat/google-cloud-tts` từ `develop`. **Không commit**: user tự đọc diff rồi commit.
> Số dòng tham chiếu tính theo commit `85c41ccf`.

**Code trong file này đã chạy thử 2026-09-24**, ở bản nháp ngoài repo:
- `google_cloud.py` + `test_google_tts.py` (T2): **12/12 test pass**.
- Chạy qua **adapter thật** (`create_tts_engine_callback`):
  - VIP: 12 câu, cách nhau đúng 0.33s, xong 4.8s.
  - Bình dân: 12 câu, cách nhau 0.067s, xong 1.5s.
  - File ra `pcm_s16le 48000Hz 2ch`, không sót file `.mp3` tạm.
- `list_voices("vi")`: VIP 30 giọng (`Achernar`, `Achird`…), Bình dân 4 giọng (`Giọng A`…`Giọng D`).

| Task | Nội dung | Phụ thuộc | Verify chính |
|---|---|---|---|
| T1 ✅ | Config + env | — | in được 2 setting RPM |
| T2 | Provider `google_cloud.py` + unit test | T1 | `pytest tests/test_google_tts.py` 12 pass |
| T3 | Đăng ký: registry, enum, billing + sửa test cũ | T2 | pytest các file liên quan |
| T4 | Smoke test thật (tốn khoảng 2k ký tự) | T3 | 30/4 giọng, dub được mỗi gói |
| T5 | Frontend: i18n + wallet | T3 | `npm run build` |
| T6 | Rà lại toàn bộ, dừng để user review | T1–T5 | checklist cuối |

---

## T1: Config + env ✅

**Mục tiêu:** backend đọc được key, giọng mặc định, và 2 mức RPM.

**File:** `backend/app/core/config.py`, `backend/.env`, `backend/.env.example`

### Checklist
- [x] Thêm 4 setting vào `config.py`, **ngay sau** dòng `self.vibi_max_text_chars = …` (💻 `config.py:409`)
- [x] `backend/.env`: thêm 2 dòng RPM vào khối `# --- Google Cloud TTS ---` đã có (key và `GOOGLE_TTS_VOICE=""` đã có sẵn)
- [x] `backend/.env.example`: thêm cả khối, **key để trống**
- [x] Verify: ra `True '' 180 900`; `GOOGLE_TTS_VIP_RPM=0` bị kẹp về 1; `.env.example` parse ra key rỗng. **Xong 2026-09-24.**

### Code

`backend/app/core/config.py`, chèn sau dòng 409:
```python
        # Google Cloud TTS (https://docs.cloud.google.com/text-to-speech/docs).
        # Sync: POST /v1/text:synthesize returns the audio in the body. Auth: API
        # key in the X-Goog-Api-Key header. Two picker tiers share the key:
        # google_vip = Chirp3-HD voices, google_economy = Standard voices.
        self.google_tts_api_key = os.getenv("GOOGLE_TTS_API_KEY", "").strip()
        # Default voice name when a request carries none; must belong to the tier.
        self.google_tts_voice = os.getenv("GOOGLE_TTS_VOICE", "").strip()
        # Requests started per minute, evenly spaced, per tier — kept under the
        # project quota (Chirp3 200/min, other voices 1000/min) so Google never
        # has to answer 429. Also bounds open requests: rpm/60 x ~1.2s each.
        self.google_tts_vip_rpm = max(1, int(os.getenv("GOOGLE_TTS_VIP_RPM", "180")))
        self.google_tts_economy_rpm = max(1, int(os.getenv("GOOGLE_TTS_ECONOMY_RPM", "900")))
```

`backend/.env`: khối hiện tại thành:
```env
# --- Google Cloud TTS --- (https://docs.cloud.google.com/text-to-speech/docs)
# API key tạo tại Console → APIs & Services → Credentials, đã restrict chỉ cho Cloud Text-to-Speech API
GOOGLE_TTS_API_KEY=AIza...(giữ nguyên key đang có)
GOOGLE_TTS_VOICE=""
GOOGLE_TTS_VIP_RPM=180        # gói VIP (Chirp3-HD) — quota Google 200/phút/project
GOOGLE_TTS_ECONOMY_RPM=900    # gói Bình dân (Standard) — quota 1000/phút/project
```

`backend/.env.example`: cùng khối, nhưng `GOOGLE_TTS_API_KEY=` để trống.

### Verify
```bash
cd backend && .venv/Scripts/python -c "from app.core.config import settings as s; print(bool(s.google_tts_api_key), repr(s.google_tts_voice), s.google_tts_vip_rpm, s.google_tts_economy_rpm)"
# mong đợi: True '' 180 900
```

---

## T2: Provider `google_cloud.py` + unit test

**Mục tiêu:** 2 provider `google_vip` / `google_economy`, gồm:
- Gọi đồng bộ, rải request theo RPM.
- Chặn giọng sai gói.
- Thông báo lỗi không có tên vendor.
- `list_voices` tách theo gói, kèm `preview_url` là file mẫu của Google.

**File mới:** `backend/app/pipeline/tts_providers/google_cloud.py`, `backend/tests/test_google_tts.py`

### Checklist
- [ ] Tạo `google_cloud.py` đúng như code dưới (khuôn giống 💻 `vbee.py` / `vibi.py`: base class + subclass `@register_provider`)
- [ ] `_Pacer` là **class attribute** của subclass, vì 💻 `provider_for()` tạo instance mới mỗi lần gọi; để ở instance thì mỗi job có một cổng riêng và vượt quota
- [ ] Mọi `TTSError` **không chứa** chữ google/chirp/cloud; chi tiết upstream chỉ ghi `log`
- [ ] Ghi WAV vào đường dẫn `.mp3` mà adapter truyền vào (💻 `adapter.py:99`); ffmpeg nhận định dạng theo nội dung
- [ ] **Không** có `synthesize_srt` (adapter tự bỏ qua bulk pass, 💻 `adapter.py:234`)
- [ ] Tạo `tests/test_google_tts.py`
- [ ] Verify

> ⚠️ Ở T2, `tts_providers/__init__.py` chưa import module này. Test vẫn chạy được vì test tự `import app.pipeline.tts_providers.google_cloud`, và lệnh import đó chạy luôn `@register_provider`. T3 mới đưa provider vào registry hoặc picker chính thức.

### Code: `backend/app/pipeline/tts_providers/google_cloud.py`
```python
"""Google Cloud Text-to-Speech — two picker tiers on one API key.

Research, tests and sources: tian-context/feat/google_cloud_tts.md
Flow walkthrough:            tian-context/feat/google_cloud_tts_architect.md §1

Synchronous: ``POST /v1/text:synthesize`` returns the audio in the response
body (base64 LINEAR16 WAV) — no job id, no polling, no download link, and no
bulk endpoint, so there is no ``synthesize_srt``. The adapter already runs
segments in a thread pool; this module only paces them under the project's
per-minute quota.

The tiers split one voice catalog by the model token of the voice name
(``vi-VN-<model>-…``):
  - ``google_vip``     → Chirp3-HD (quota 200 requests/min/project)
  - ``google_economy`` → Standard  (shared quota 1000 requests/min/project)
Neural2 and Wavenet are left out on purpose: for vi-VN they return the same
audio as Standard at up to four times the price (measured, research doc §1.9).

Error messages reach the Studio UI, so they never name the vendor; the
upstream detail goes to the log only.
"""
from __future__ import annotations

import base64
import logging
import threading
import time
from pathlib import Path

import requests

from app.core.config import settings
from .base import BaseTTSProvider, SpeechRequest, TTSError
from . import register_provider

log = logging.getLogger("pipeline.tts_providers.google_cloud")

_URL = "https://texttospeech.googleapis.com/v1"
# Hard upstream limit, counted in UTF-8 bytes: a Vietnamese letter with
# diacritics takes 2–3, so ~2000 characters already hit it.
_MAX_TEXT_BYTES = 5000
# Google's own sample per voice. Stand-in until we host our own previews.
_SAMPLE_URL = "https://docs.cloud.google.com/static/text-to-speech/docs/audio/{}.wav"
_BUSY = "Hệ thống giọng đọc đang quá tải, vui lòng thử lại sau ít phút."
_UNAVAILABLE = "Dịch vụ giọng đọc tạm thời không khả dụng. Vui lòng liên hệ quản trị viên."
# 429 carries no Retry-After; the per-minute quota refills ~55–60s later.
_QUOTA_WAIT = 60.0
_RETRY_WAIT = 2.0


class _Pacer:
    """Start at most ``rpm`` requests a minute, evenly spaced, across threads.

    ponytail: in-process only — enough while TTS runs in the single uvicorn
    process; several processes sharing one key need a shared limiter (Redis).
    """

    def __init__(self, rpm_setting: str):
        self._rpm_setting = rpm_setting
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self) -> float:
        """Sleep until this caller's slot; return the seconds slept."""
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next)
            self._next = start + 60 / getattr(settings, self._rpm_setting)
        time.sleep(start - now)
        return start - now


def _model(voice: str) -> str:
    """``vi-VN-Chirp3-HD-Aoede`` → ``Chirp3``; ``""`` for anything else."""
    parts = voice.split("-")
    return parts[2] if len(parts) >= 4 else ""


class GoogleCloudTTSProvider(BaseTTSProvider):
    """Shared engine. The registered subclasses pick models, pacer and label."""

    tier: str
    models: tuple[str, ...]
    pacer: _Pacer

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key if api_key is not None else settings.google_tts_api_key

    def _label(self, voice: str) -> str:
        raise NotImplementedError

    def _require_key(self) -> None:
        if not self.api_key:
            log.error("GoogleTTS: GOOGLE_TTS_API_KEY chưa cấu hình")
            raise TTSError(_UNAVAILABLE)

    # ------------------------------------------------------------------

    def synthesize(
        self, request: SpeechRequest, output_path: Path, attempts: int = 2
    ) -> Path:
        text = (request.text or "").strip()
        if not text:
            raise TTSError("Text rỗng, không sinh được giọng đọc")
        if len(text.encode("utf-8")) > _MAX_TEXT_BYTES:
            raise TTSError(
                f"Đoạn văn bản vượt giới hạn {_MAX_TEXT_BYTES} bytes — "
                "tách nhỏ câu hoặc rút gọn bản dịch."
            )
        voice = (request.voice or "").strip() or settings.google_tts_voice
        if not voice:
            raise TTSError("Chưa chọn giọng đọc")
        # The tiers are priced apart: an economy request must not buy a VIP voice.
        if _model(voice) not in self.models:
            raise TTSError("Giọng đọc không thuộc gói đã chọn")
        self._require_key()

        body = {
            "input": {"text": text},
            "voice": {"languageCode": "-".join(voice.split("-")[:2]), "name": voice},
            "audioConfig": {"audioEncoding": "LINEAR16"},
        }
        for attempt in range(1, max(1, attempts) + 1):
            waited = self.pacer.wait()
            log.info("GoogleTTS %s waited=%.2fs text=%r", self.tier, waited, text[:30])
            started = time.monotonic()
            try:
                response = requests.post(
                    f"{_URL}/text:synthesize",
                    headers={"X-Goog-Api-Key": self.api_key},
                    json=body,
                    timeout=settings.tts_timeout,
                )
            except requests.RequestException as exc:
                log.warning("GoogleTTS %s network error (try %d): %s", self.tier, attempt, exc)
                backoff = _RETRY_WAIT
            else:
                if response.status_code == 200:
                    audio = base64.b64decode(response.json().get("audioContent") or "")
                    if audio:
                        # ponytail: WAV bytes in the adapter's ".mp3" path — ffmpeg
                        # probes content, not the suffix; pass a suffix per provider
                        # if a consumer ever trusts the extension.
                        output_path.parent.mkdir(parents=True, exist_ok=True)
                        output_path.write_bytes(audio)
                        log.info(
                            "GoogleTTS %s ok took=%.2fs bytes=%d",
                            self.tier, time.monotonic() - started, len(audio),
                        )
                        return output_path
                    log.warning("GoogleTTS %s 200 without audio (try %d)", self.tier, attempt)
                    backoff = _RETRY_WAIT
                elif response.status_code == 429:
                    log.warning("GoogleTTS %s 429 quota (try %d): %s", self.tier, attempt, response.text[:200])
                    backoff = _QUOTA_WAIT
                elif response.status_code >= 500:
                    log.warning("GoogleTTS %s HTTP %s (try %d): %s", self.tier, response.status_code, attempt, response.text[:200])
                    backoff = _RETRY_WAIT
                else:
                    # 400/401/403/404: bad voice, text over the limit, bad key —
                    # the same payload fails the same way, so do not retry.
                    log.error("GoogleTTS %s HTTP %s: %s", self.tier, response.status_code, response.text[:300])
                    raise TTSError("Không sinh được giọng đọc cho đoạn này")
            if attempt < attempts:
                time.sleep(backoff)
        raise TTSError(_BUSY)

    # ------------------------------------------------------------------

    def list_voices(self, language_code: str | None = None) -> list[dict]:
        """This tier's voices; Google takes the short code ("vi") as a filter."""
        self._require_key()
        params = {"languageCode": language_code} if language_code else {}
        try:
            response = requests.get(
                f"{_URL}/voices",
                headers={"X-Goog-Api-Key": self.api_key},
                params=params,
                timeout=settings.tts_timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            log.error("GoogleTTS %s list voices failed: %s", self.tier, exc)
            raise TTSError("Không lấy được danh sách giọng đọc") from exc
        voices: list[dict] = []
        for item in response.json().get("voices", []):
            name = item.get("name") or ""
            if _model(name) not in self.models:
                continue
            locale = (item.get("languageCodes") or [""])[0]
            voices.append(
                {
                    "id": name,
                    "name": self._label(name),
                    "description": None,
                    "category": None,
                    "age_group": None,
                    "language": locale.split("-")[0] or None,
                    "language_code": locale or None,
                    "gender": (item.get("ssmlGender") or "").lower() or None,
                    "preview_url": _SAMPLE_URL.format(name),
                }
            )
        return voices


@register_provider
class GoogleVipTTSProvider(GoogleCloudTTSProvider):
    name = "google_vip"
    tier = "vip"
    models = ("Chirp3",)
    pacer = _Pacer("google_tts_vip_rpm")

    def _label(self, voice: str) -> str:
        return voice.rsplit("-", 1)[-1]  # vi-VN-Chirp3-HD-Aoede → Aoede


@register_provider
class GoogleEconomyTTSProvider(GoogleCloudTTSProvider):
    name = "google_economy"
    tier = "economy"
    models = ("Standard",)
    pacer = _Pacer("google_tts_economy_rpm")

    def _label(self, voice: str) -> str:
        return f"Giọng {voice.rsplit('-', 1)[-1]}"  # vi-VN-Standard-B → Giọng B
```

### Code: `backend/tests/test_google_tts.py`
```python
import base64

import pytest
import requests

from app.core.config import settings
from app.pipeline.tts_providers import SpeechRequest, TTSError
from app.pipeline.tts_providers import google_cloud
from app.pipeline.tts_providers.google_cloud import (
    GoogleEconomyTTSProvider,
    GoogleVipTTSProvider,
    _Pacer,
)

VIP_VOICE = "vi-VN-Chirp3-HD-Aoede"
WAV = b"RIFF....WAVEfmt fake-audio"


class _Resp:
    def __init__(self, status: int, body: dict | None = None):
        self.status_code = status
        self._body = body or {}
        self.text = str(self._body)

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    """Key set, pacer effectively off, and every sleep recorded instead of slept."""
    monkeypatch.setattr(settings, "google_tts_api_key", "test-key")
    monkeypatch.setattr(settings, "google_tts_voice", "")
    monkeypatch.setattr(settings, "google_tts_vip_rpm", 6_000_000)
    monkeypatch.setattr(settings, "google_tts_economy_rpm", 6_000_000)
    sleeps: list[float] = []
    monkeypatch.setattr(google_cloud.time, "sleep", sleeps.append)
    return sleeps


def _post_returning(monkeypatch, *responses):
    calls = []
    queue = list(responses)

    def fake_post(url, headers, json, timeout):
        calls.append({"url": url, "headers": headers, "json": json})
        return queue.pop(0)

    monkeypatch.setattr(google_cloud.requests, "post", fake_post)
    return calls


def _ok():
    return _Resp(200, {"audioContent": base64.b64encode(WAV).decode()})


def test_synthesize_writes_decoded_audio(monkeypatch, tmp_path):
    calls = _post_returning(monkeypatch, _ok())
    target = tmp_path / "seg.mp3"

    GoogleVipTTSProvider().synthesize(
        SpeechRequest(text=" Xin chào ", language="vi", voice=VIP_VOICE), target
    )

    assert target.read_bytes() == WAV
    assert calls[0]["url"].endswith("/v1/text:synthesize")
    assert calls[0]["headers"] == {"X-Goog-Api-Key": "test-key"}
    assert calls[0]["json"] == {
        "input": {"text": "Xin chào"},
        "voice": {"languageCode": "vi-VN", "name": VIP_VOICE},
        "audioConfig": {"audioEncoding": "LINEAR16"},
    }


def test_rejects_over_5000_bytes_without_calling_api(monkeypatch, tmp_path):
    calls = _post_returning(monkeypatch)
    text = "ệ" * 1700  # 1700 chars, 5100 UTF-8 bytes

    with pytest.raises(TTSError):
        GoogleVipTTSProvider().synthesize(
            SpeechRequest(text=text, language="vi", voice=VIP_VOICE), tmp_path / "x.mp3"
        )
    assert calls == []


@pytest.mark.parametrize(
    "provider, voice",
    [
        (GoogleEconomyTTSProvider, VIP_VOICE),
        (GoogleEconomyTTSProvider, "vi-VN-Neural2-A"),
        (GoogleVipTTSProvider, "vi-VN-Standard-A"),
    ],
)
def test_rejects_voice_of_other_tier(monkeypatch, tmp_path, provider, voice):
    calls = _post_returning(monkeypatch)

    with pytest.raises(TTSError, match="không thuộc gói"):
        provider().synthesize(
            SpeechRequest(text="Xin chào", language="vi", voice=voice), tmp_path / "x.mp3"
        )
    assert calls == []


def test_missing_key_fails_without_calling_api(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "google_tts_api_key", "")
    calls = _post_returning(monkeypatch)

    with pytest.raises(TTSError):
        GoogleVipTTSProvider().synthesize(
            SpeechRequest(text="Xin chào", language="vi", voice=VIP_VOICE), tmp_path / "x.mp3"
        )
    assert calls == []


def test_400_is_not_retried(monkeypatch, tmp_path):
    calls = _post_returning(
        monkeypatch, _Resp(400, {"error": {"message": "Voice does not exist"}})
    )

    with pytest.raises(TTSError):
        GoogleVipTTSProvider().synthesize(
            SpeechRequest(text="Xin chào", language="vi", voice=VIP_VOICE), tmp_path / "x.mp3"
        )
    assert len(calls) == 1


def test_429_waits_a_minute_then_retries(monkeypatch, tmp_path, _fast):
    calls = _post_returning(monkeypatch, _Resp(429), _ok())
    target = tmp_path / "seg.mp3"

    GoogleVipTTSProvider().synthesize(
        SpeechRequest(text="Xin chào", language="vi", voice=VIP_VOICE), target
    )

    assert len(calls) == 2
    assert 60.0 in _fast
    assert target.read_bytes() == WAV


def test_gives_up_after_attempts_with_busy_message(monkeypatch, tmp_path):
    _post_returning(monkeypatch, _Resp(503), _Resp(503))

    with pytest.raises(TTSError, match="quá tải"):
        GoogleVipTTSProvider().synthesize(
            SpeechRequest(text="Xin chào", language="vi", voice=VIP_VOICE), tmp_path / "x.mp3"
        )


def test_error_messages_never_name_the_vendor(monkeypatch, tmp_path):
    cases = [
        (_Resp(400, {"error": {"message": "Google says no"}}),),
        (_Resp(503), _Resp(503)),
    ]
    for responses in cases:
        _post_returning(monkeypatch, *responses)
        with pytest.raises(TTSError) as exc:
            GoogleVipTTSProvider().synthesize(
                SpeechRequest(text="Xin chào", language="vi", voice=VIP_VOICE),
                tmp_path / "x.mp3",
            )
        message = str(exc.value).lower()
        assert not any(word in message for word in ("google", "chirp", "cloud"))


def test_list_voices_splits_tiers(monkeypatch):
    catalog = {
        "voices": [
            {"name": "vi-VN-Chirp3-HD-Aoede", "languageCodes": ["vi-VN"], "ssmlGender": "FEMALE"},
            {"name": "vi-VN-Chirp3-HD-Charon", "languageCodes": ["vi-VN"], "ssmlGender": "MALE"},
            {"name": "vi-VN-Neural2-A", "languageCodes": ["vi-VN"], "ssmlGender": "FEMALE"},
            {"name": "vi-VN-Wavenet-B", "languageCodes": ["vi-VN"], "ssmlGender": "MALE"},
            {"name": "vi-VN-Standard-B", "languageCodes": ["vi-VN"], "ssmlGender": "MALE"},
        ]
    }
    seen = {}

    def fake_get(url, headers, params, timeout):
        seen.update(url=url, params=params)
        return _Resp(200, catalog)

    monkeypatch.setattr(google_cloud.requests, "get", fake_get)

    vip = GoogleVipTTSProvider().list_voices("vi")
    economy = GoogleEconomyTTSProvider().list_voices("vi")

    assert seen["params"] == {"languageCode": "vi"}
    assert [v["id"] for v in vip] == ["vi-VN-Chirp3-HD-Aoede", "vi-VN-Chirp3-HD-Charon"]
    assert [v["id"] for v in economy] == ["vi-VN-Standard-B"]
    assert vip[0]["name"] == "Aoede"
    assert economy[0]["name"] == "Giọng B"
    assert vip[0]["gender"] == "female"
    assert vip[0]["language"] == "vi" and vip[0]["language_code"] == "vi-VN"
    assert vip[0]["preview_url"] == (
        "https://docs.cloud.google.com/static/text-to-speech/docs/audio/vi-VN-Chirp3-HD-Aoede.wav"
    )
    for voice in vip + economy:
        assert not any(w in voice["name"].lower() for w in ("google", "chirp", "standard"))


def test_pacer_spaces_requests(monkeypatch, _fast):
    """5 callers back to back at 600 rpm get slots 0.1s apart.

    Sleep is recorded, not slept (autouse fixture), so each call sees the
    clock barely move and must queue behind the previous slot.
    """
    monkeypatch.setattr(settings, "google_tts_vip_rpm", 600)
    pacer = _Pacer("google_tts_vip_rpm")

    waits = [pacer.wait() for _ in range(5)]

    assert waits == pytest.approx([0.0, 0.1, 0.2, 0.3, 0.4], abs=0.02)
    assert _fast == pytest.approx(waits, abs=1e-9)
```

**Các test làm gì:**

| Test | Kiểm |
|---|---|
| `test_synthesize_writes_decoded_audio` | Ghi đúng bytes; header key; `languageCode` lấy từ tên giọng; encoding LINEAR16 |
| `test_rejects_over_5000_bytes_without_calling_api` | 1.700 chữ "ệ" = 5.100 bytes → lỗi, **không gọi API** |
| `test_rejects_voice_of_other_tier` (×3) | Economy + Chirp3, economy + Neural2, VIP + Standard → lỗi, không gọi API |
| `test_missing_key_fails_without_calling_api` | Thiếu key → lỗi, không gọi API |
| `test_400_is_not_retried` | 400 chỉ gọi 1 lần |
| `test_429_waits_a_minute_then_retries` | 429 → ngủ 60s → thử lại → OK |
| `test_gives_up_after_attempts_with_busy_message` | 503 hai lần → "quá tải" |
| `test_error_messages_never_name_the_vendor` | Message lỗi không có google/chirp/cloud |
| `test_list_voices_splits_tiers` | VIP chỉ Chirp3, Bình dân chỉ Standard; label; `preview_url`; gender |
| `test_pacer_spaces_requests` | 600 RPM → 5 lượt chờ 0 / 0.1 / 0.2 / 0.3 / 0.4s (không ngủ thật) |

### Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_google_tts.py
# mong đợi: 12 passed
```

---

## T3: Đăng ký provider (registry, enum, billing) + sửa test cũ

**Mục tiêu:**
- `/api/tts/providers` trả thêm `vip` và `economy`.
- Schema chấp nhận 2 provider mới.
- Billing có pricing key cho 2 gói.

### Checklist
- [ ] `tts_providers/__init__.py`: import, 2 dòng `_PICKER_PROVIDERS`, `__all__`
- [ ] `domain/workflows.py`: enum `TTSProvider` +2. **Bắt buộc**, vì 💻 `schemas.py:1080` `PublicTTSProvider` validate theo enum này; thiếu thì project lưu `vip` sẽ lỗi 422
- [ ] `services/billing_pricing.py`: seed `tts.google_vip`, `tts.google_economy`
- [ ] `application/studio_operations.py`: `_PROCESSING_PRICING` +2 dòng
- [ ] Thêm `google_vip`, `google_economy` vào `free_tier.FREE_PROVIDERS`. **User đã chốt 2026-09-24: tài khoản free dùng được luôn**, giống Vbee/Vibi
- [ ] Sửa 4 test cũ đang liệt kê cứng danh sách: `test_tts_providers`, `test_projects_api`, `test_billing_pricing`, `test_free_tier` (xem dưới)
- [ ] Verify

### Code

`backend/app/pipeline/tts_providers/__init__.py`, trong `_PICKER_PROVIDERS` (💻 dòng ~43-48), thêm sau dòng `vibi`:
```python
    ("vibi", "4kstudio", "4kstudio"),
    ("google_vip", "vip", "VIP"),
    ("google_economy", "economy", "Bình dân"),
)
```
Cuối file, cạnh các import provider khác:
```python
from .google_cloud import GoogleEconomyTTSProvider, GoogleVipTTSProvider  # noqa: E402
```
Trong `__all__`, thêm (giữ thứ tự ABC):
```python
    "GoogleEconomyTTSProvider",
    "GoogleVipTTSProvider",
```

`backend/app/domain/workflows.py`, trong `class TTSProvider` (💻 dòng 16-23):
```python
    VIBI_COMMUNITY = "vibi_community"
    # Google Cloud TTS: one API key, two picker tiers priced apart.
    GOOGLE_VIP = "google_vip"
    GOOGLE_ECONOMY = "google_economy"
```

`backend/app/services/billing_pricing.py`, thêm sau seed `tts.vibi` (💻 dòng ~127-138):
```python
    dict(
        pricing_key="tts.google_vip",
        operation_type="tts",
        provider="google_vip",
        model=None,
        unit="character",
        unit_size=1000,
        credits_per_unit=0,
        minimum_credits=None,
        maximum_credits=None,
        rounding_mode=ROUNDING_CEIL,
    ),
    dict(
        pricing_key="tts.google_economy",
        operation_type="tts",
        provider="google_economy",
        model=None,
        unit="character",
        unit_size=1000,
        credits_per_unit=0,
        minimum_credits=None,
        maximum_credits=None,
        rounding_mode=ROUNDING_CEIL,
    ),
```
`credits_per_unit=0`: admin đặt giá trên trang admin sau khi deploy. Giá vốn: VIP $30/1M ký tự, Bình dân $4/1M ký tự.

`backend/app/application/studio_operations.py`, trong `_PROCESSING_PRICING` (💻 dòng ~95-96):
```python
    ("tts", "vibi_community"): ("tts", "tts.vibi"),
    ("tts", "google_vip"): ("tts", "tts.google_vip"),
    ("tts", "google_economy"): ("tts", "tts.google_economy"),
```

`backend/app/services/free_tier.py` (💻 dòng 28):
```python
FREE_PROVIDERS: tuple[str, ...] = ("edge", "vbee", "vbee_community", "vibi", "vibi_community", "google_vip", "google_economy",)
```
Danh sách này được kiểm ở 3 chỗ, **không cần sửa**:
- 💻 `api/projects.py:106`: lọc danh sách gói
- 💻 `api/projects.py:129`: lọc giọng
- 💻 `application/studio_operations.py:1124`: chặn khi tạo thao tác TTS

### Sửa test cũ

`backend/tests/test_tts_providers.py::test_picker_lists_four_labelled_providers_in_product_order` (💻 dòng ~852-859). Đổi tên thành `..._six_...` và sửa danh sách:
```python
    assert list_supported_providers() == [
        {"id": "basic", "name": "Cơ bản"},
        {"id": "standard", "name": "Phổ Biến"},
        {"id": "community", "name": "Cộng Đồng"},
        {"id": "4kstudio", "name": "4kstudio"},
        {"id": "vip", "name": "VIP"},
        {"id": "economy", "name": "Bình dân"},
    ]
```

`backend/tests/test_projects_api.py::test_tts_provider_list` (💻 dòng ~236-249):
```python
    assert [item["id"] for item in data] == [
        "basic",
        "standard",
        "community",
        "4kstudio",
        "vip",
        "economy",
    ]
    ...
    assert not any(
        vendor in response.text for vendor in ("vbee", "vibi", "edge", "google")
    )
```

`backend/tests/test_billing_pricing.py`, trong `EXPECTED_SEED`, thêm sau `"tts.vibi"` (💻 dòng ~171-177):
```python
    "tts.google_vip": {
        "operation_type": "tts",
        "provider": "google_vip",
        "unit": "character",
        "unit_size": 1000,
        "credits_per_unit": 0,
    },
    "tts.google_economy": {
        "operation_type": "tts",
        "provider": "google_economy",
        "unit": "character",
        "unit_size": 1000,
        "credits_per_unit": 0,
    },
```

`backend/tests/test_free_tier.py::test_free_user_only_sees_the_free_tts_providers` (💻 dòng ~174-186): tài khoản free giờ thấy thêm 2 gói:
```python
    assert [item["id"] for item in response.json()] == [
        "basic",
        "standard",
        "community",
        "4kstudio",
        "vip",
        "economy",
    ]
```
Các test `_WIDENED` (💻 dòng ~422-461) tự monkeypatch `FREE_PROVIDERS`, nên **không bị ảnh hưởng**.

### Verify
```bash
cd backend
.venv/Scripts/python -m pytest -q tests/test_google_tts.py tests/test_tts_providers.py tests/test_projects_api.py tests/test_billing_pricing.py tests/test_free_tier.py tests/test_tts_engine_adapter.py
# Baseline repo có sẵn ~105 test fail do thứ tự chạy → test nào fail thì chạy RIÊNG nó trước khi kết luận regression:
.venv/Scripts/python -m pytest -q "tests/test_x.py::test_y"
.venv/Scripts/python -c "from app.pipeline.tts_providers import public_provider, public_pricing_key, provider_for; print(public_provider('google_vip'), public_pricing_key('tts.google_economy'), type(provider_for('vip')).__name__)"
# mong đợi: vip tts.economy GoogleVipTTSProvider
```

---

## T4: Smoke test thật (tốn khoảng 2k ký tự, nằm trong free tier)

**Mục tiêu:** chạy thật qua API và UI, không mock.

### Checklist
- [ ] Chạy backend: `cd backend && .venv/Scripts/uvicorn app.main:app --reload --port 8000`
- [ ] `GET /api/tts/providers` (đăng nhập bằng tài khoản **paid**) có `vip`, `economy`; response **không** có chữ `google`
- [ ] `GET /api/tts/voices?provider=vip&language_code=vi` ra **30** giọng; `provider=economy` ra **4** (`Giọng A`…`Giọng D`)
- [ ] Studio: chọn gói VIP → chọn 1 giọng → bấm nghe thử phát được (file mẫu Google)
- [ ] Dub 1 project ngắn (khoảng 10–20 câu) bằng **VIP**; log có `GoogleTTS vip waited=0.33s…`, **không** có `429`
- [ ] Dub lại bằng **Bình dân**, xong bình thường
- [ ] Bấm dub lại lần 2 không đổi gì: log `cached=N pending=0`, **không** có request mới lên Google
- [ ] Tài khoản **free** (chưa nạp credit): **thấy** `vip` / `economy`, dub được, không bị lỗi `free_user_edge_only`

Không có UI thì dùng lệnh sau:
```bash
cd backend && .venv/Scripts/python - <<'PY'
from app.pipeline.tts_providers import provider_for
for p in ("vip", "economy"):
    v = provider_for(p).list_voices("vi"); print(p, len(v), [x["name"] for x in v][:4])
PY
# mong đợi: vip 30 ['Achernar', 'Achird', 'Algenib', 'Algieba'] / economy 4 ['Giọng A', 'Giọng B', 'Giọng C', 'Giọng D']
```

---

## T5: Frontend (i18n + wallet)

**Mục tiêu:** label của 2 gói hiện đúng ở picker, lịch sử trừ credit và bảng giá. Picker tự nhận provider mới từ `/api/tts/providers`, nên **không sửa component**.

### Checklist
- [ ] `frontend/src/i18n/locales/vi.json`: 3 chỗ
- [ ] `frontend/src/i18n/locales/en.json`: 3 chỗ
- [ ] `frontend/src/components/wallet/usagePricingCatalog.ts`: `DISPLAY_ORDER`
- [ ] `frontend/src/components/wallet/chargeFormat.ts`: `TASK_ICONS`
- [ ] Không đổi `AUTO_FLOW_DUB_PROVIDER` (vẫn là `standard`)
- [ ] Verify

### Code

`vi.json`:
```jsonc
// studio.dub.provider  (💻 dòng ~295)
"4kstudio": "4kstudio",
"vip": "VIP",
"economy": "Bình dân",

// wallet.usage.task.tts  (💻 dòng ~3528)
"4kstudio": "Lồng tiếng AI (4kstudio)",
"vip": "Lồng tiếng AI (VIP)",
"economy": "Lồng tiếng AI (Bình dân)",

// wallet.pricing.basis.tts  (💻 dòng ~3805)
"4kstudio": "Số ký tự lời lồng tiếng",
"vip": "Số ký tự lời lồng tiếng",
"economy": "Số ký tự lời lồng tiếng"
```

`en.json`, cùng 3 path:
```jsonc
// studio.dub.provider
"vip": "VIP",
"economy": "Economy",
// wallet.usage.task.tts
"vip": "AI voiceover (VIP)",
"economy": "AI voiceover (Economy)",
// wallet.pricing.basis.tts
"vip": "Characters of voiceover text",
"economy": "Characters of voiceover text"
```

`usagePricingCatalog.ts` (💻 dòng ~17-26):
```ts
  'tts.4kstudio',
  'tts.vip',
  'tts.economy',
  'render.default',
```

`chargeFormat.ts` (💻 dòng ~20-28):
```ts
  'tts.4kstudio': Mic,
  'tts.vip': Mic,
  'tts.economy': Mic,
```

### Verify
```bash
cd frontend
npm run build                                   # typecheck + build pass
npx vitest run src/components/wallet src/pages/WalletPricing.test.tsx
```
Mở Studio → dropdown gói có "VIP" và "Bình dân". Mở trang Ví → bảng giá có 2 dòng mới (giá 0 tới khi admin đặt).

---

## T6: Rà lại toàn bộ và dừng

### Checklist
- [ ] `git diff --stat`: chỉ các file đã liệt kê ở T1–T5, không có file lạ
- [ ] `grep -rni "google\|chirp" frontend/src --include=*.tsx --include=*.ts`: không có chuỗi hiển thị nào lộ vendor (ngoài code không liên quan có sẵn như Google OAuth)
- [ ] `backend/.env` **không** nằm trong diff (đã gitignore); `.env.example` **không** chứa key thật
- [ ] `pytest -q tests/test_google_tts.py` pass; các test T3 pass (chạy riêng nếu nghi baseline)
- [ ] `npm run build` pass
- [ ] **Dừng. Không commit, không push.** Báo user: danh sách file đổi, kết quả test, số liệu smoke (T4)

### Sau khi merge (không thuộc code)
- [ ] Admin đặt `credits_per_unit` cho `tts.google_vip`, `tts.google_economy`
- [ ] Regenerate API key trước production (key đã lộ trong chat) và restrict theo IP server
- [ ] Đặt budget alert trong Google Cloud Billing
