# Tasks: tích hợp Google Cloud TTS (VIP + Bình dân)

> Tách từ [`google_cloud_tts_architect.md`](google_cloud_tts_architect.md) thành 6 task, làm **theo thứ tự**.
> Luồng chạy chi tiết: architect §1. Nghiên cứu và nguồn: [`google_cloud_tts.md`](google_cloud_tts.md).
> Repo `tool-reup-video`, branch `feat/google-cloud-tts` từ `develop`. **Không commit**: user tự đọc diff rồi commit.
> Số dòng tham chiếu tính theo commit `85c41ccf`.

**Code trong file này đã chạy thử 2026-09-24**, ở bản nháp ngoài repo:
- `google_cloud.py` + `test_google_tts.py` (T2): **14/14 test pass** (thêm test base URL; đổi test pacer thành 2 test cửa sổ 60s).
- Chạy qua **adapter thật** (`create_tts_engine_callback`):
  - VIP: 12 câu, cách nhau đúng 0.33s, xong 4.8s (số đo của cổng cũ; với cửa sổ 60s thì 15 câu VIP xong 2.4s).
  - Bình dân: 12 câu, cách nhau 0.067s, xong 1.5s.
  - File ra `pcm_s16le 48000Hz 2ch`, không sót file `.mp3` tạm.
- `list_voices("vi")`: VIP 30 giọng (`Achernar`, `Achird`…), Bình dân 4 giọng (`Giọng A`…`Giọng D`).

| Task | Nội dung | Phụ thuộc | Verify chính |
|---|---|---|---|
| T1 ✅ | Config + env | — | in được 2 setting RPM |
| T2 ✅ | Provider `google_cloud.py` + unit test | T1 | `pytest tests/test_google_tts.py` 14 pass |
| T3 ✅ | Đăng ký: registry, enum, billing + sửa test cũ | T2 | pytest các file liên quan |
| T4 ✅/⏳ | Smoke test thật (tốn khoảng 2k ký tự) | T3 | 30/4 giọng, dub được mỗi gói |
| T5 ✅ | Frontend: i18n + wallet | T3 | `npm run build` |
| T6 | Rà lại toàn bộ, dừng để user review | T1–T5 | checklist cuối |

---

## T1: Config + env ✅

**Mục tiêu:** backend đọc được key, giọng mặc định, và 2 mức RPM.

**File:** `backend/app/core/config.py`, `backend/.env`, `backend/.env.example`

### Checklist
- [x] Thêm 5 setting vào `config.py` (thêm `google_tts_base_url` theo pattern `vibi_base_url`, user yêu cầu 2026-09-24), **ngay sau** dòng `self.vibi_max_text_chars = …` (💻 `config.py:409`)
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
        self.google_tts_base_url = os.getenv(
            "GOOGLE_TTS_BASE_URL", "https://texttospeech.googleapis.com/v1"
        ).strip().rstrip("/")
        # Default voice name when a request carries none; must belong to the tier.
        self.google_tts_voice = os.getenv("GOOGLE_TTS_VOICE", "").strip()
        # Max requests per 60s window, per tier: sent as fast as the TTS threads
        # go, then the rest waits for the next window. Kept a little under the
        # project quota (Chirp3 200/min, other voices 1000/min) so a restart
        # mid-window cannot push Google into 429.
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

## T2: Provider `google_cloud.py` + unit test ✅

> **Đổi 2026-09-24 theo góp ý mentor:** `_Pacer` (rải đều 0.33s) → `_MinuteWindow` (cửa sổ 60s). Code và test bên dưới là bản hiện tại trong repo; lý do và số đo ở architect §1 (đầu mục) và §1.7.

**Mục tiêu:** 2 provider `google_vip` / `google_economy`, gồm:
- Gọi đồng bộ, rải request theo RPM.
- Chặn giọng sai gói.
- Thông báo lỗi không có tên vendor.
- `list_voices` tách theo gói, kèm `preview_url` là file mẫu của Google.

**File mới:** `backend/app/pipeline/tts_providers/google_cloud.py`, `backend/tests/test_google_tts.py`

### Checklist
- [x] Tạo `google_cloud.py` đúng như code dưới (khuôn giống 💻 `vbee.py` / `vibi.py`: base class + subclass `@register_provider`)
- [x] `_MinuteWindow` (thuộc tính `limiter`) là **class attribute** của subclass, vì 💻 `provider_for()` tạo instance mới mỗi lần gọi; để ở instance thì mỗi job có một cổng riêng và vượt quota
- [x] Mọi `TTSError` **không chứa** chữ google/chirp/cloud; chi tiết upstream chỉ ghi `log`
- [x] Ghi WAV vào đường dẫn `.mp3` mà adapter truyền vào (💻 `adapter.py:99`); ffmpeg nhận định dạng theo nội dung
- [x] **Không** có `synthesize_srt` (adapter tự bỏ qua bulk pass, 💻 `adapter.py:234`)
- [x] Tạo `tests/test_google_tts.py`
- [x] Verify: `14 passed` (12 ban đầu + 1 test base URL + đổi 1 test pacer thành 2 test cửa sổ). Chạy chung với `test_tts_providers.py` + `test_tts_engine_adapter.py`: 4 test adapter fail, nhưng **HEAD gốc cũng fail đúng 4 test đó** (ffmpeg không decode được WAV giả của test, lỗi có sẵn trên máy dev) → không phải regression. **Xong 2026-09-24.**

> ⚠️ Ở T2, `tts_providers/__init__.py` chưa import module này. Test vẫn chạy được vì test tự `import app.pipeline.tts_providers.google_cloud`, và lệnh import đó chạy luôn `@register_provider`. T3 mới đưa provider vào registry hoặc picker chính thức.

### Code: `backend/app/pipeline/tts_providers/google_cloud.py`
```python
"""Google Cloud Text-to-Speech — two picker tiers on one API key.

Research, tests and sources: tian-context/feat/google_cloud_tts.md
Flow walkthrough:            tian-context/feat/google_cloud_tts_architect.md §1

Synchronous: ``POST /v1/text:synthesize`` returns the audio in the response
body (base64 LINEAR16 WAV) — no job id, no polling, no download link, and no
bulk endpoint, so there is no ``synthesize_srt``. The adapter already runs
segments in a thread pool; this module only caps them under the project's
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


class _MinuteWindow:
    """At most ``rpm`` requests per 60s window, sent as fast as the threads go.

    The first request opens a window. Once ``rpm`` requests are in it, every
    caller — the one that hit the limit and every one after — books a slot in
    the next window and sleeps until it opens. Measured on Chirp3-HD at
    200/window: 400 lines, 0 x 429, the second window accepted in full at 60s.

    ponytail: in-process only — enough while TTS runs in the single uvicorn
    process; several processes sharing one key need a shared limiter (Redis).
    A restart mid-window forgets the count, so keep ``rpm`` under the quota.
    """

    def __init__(self, rpm_setting: str):
        self._rpm_setting = rpm_setting
        self._lock = threading.Lock()
        self._start: float | None = None
        self._count = 0

    def wait(self) -> float:
        """Sleep until this caller's window is open; return the seconds slept."""
        with self._lock:
            now = time.monotonic()
            if self._start is None or now >= self._start + 60:  # cửa sổ cũ hết → mở cửa sổ mới
                self._start, self._count = now, 0
            if self._count >= getattr(settings, self._rpm_setting):  # đủ N câu → đặt chỗ cửa sổ kế
                self._start, self._count = self._start + 60, 0
            self._count += 1
            sleep_for = max(0.0, self._start - now)  # > 0 khi chỗ của mình ở cửa sổ tương lai
        time.sleep(sleep_for)
        return sleep_for


def _model(voice: str) -> str:
    """``vi-VN-Chirp3-HD-Aoede`` → ``Chirp3``; ``""`` for anything else."""
    parts = voice.split("-")
    return parts[2] if len(parts) >= 4 else ""


class GoogleCloudTTSProvider(BaseTTSProvider):
    """Shared engine. The registered subclasses pick models, limiter and label."""

    tier: str
    models: tuple[str, ...]
    limiter: _MinuteWindow

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key if api_key is not None else settings.google_tts_api_key
        self.base_url = (
            base_url if base_url is not None else settings.google_tts_base_url
        ).rstrip("/")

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
            waited = self.limiter.wait()
            log.info("GoogleTTS %s waited=%.2fs text=%r", self.tier, waited, text[:30])
            started = time.monotonic()
            try:
                response = requests.post(
                    f"{self.base_url}/text:synthesize",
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
                f"{self.base_url}/voices",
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
    limiter = _MinuteWindow("google_tts_vip_rpm")

    def _label(self, voice: str) -> str:
        return voice.rsplit("-", 1)[-1]  # vi-VN-Chirp3-HD-Aoede → Aoede


@register_provider
class GoogleEconomyTTSProvider(GoogleCloudTTSProvider):
    name = "google_economy"
    tier = "economy"
    models = ("Standard",)
    limiter = _MinuteWindow("google_tts_economy_rpm")

    def _label(self, voice: str) -> str:
        return f"Giọng {voice.rsplit('-', 1)[-1]}"  # vi-VN-Standard-B → Giọng B
```

### Code: `backend/tests/test_google_tts.py`
```python
import base64
from types import SimpleNamespace

import pytest
import requests

from app.core.config import settings
from app.pipeline.tts_providers import SpeechRequest, TTSError
from app.pipeline.tts_providers import google_cloud
from app.pipeline.tts_providers.google_cloud import (
    GoogleEconomyTTSProvider,
    GoogleVipTTSProvider,
    _MinuteWindow,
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
    """Key set, rate limit effectively off, and every sleep recorded instead of slept."""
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


def test_base_url_comes_from_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "google_tts_base_url", "https://tts.example.test/v1")
    calls = _post_returning(monkeypatch, _ok())

    GoogleVipTTSProvider().synthesize(
        SpeechRequest(text="Xin chào", language="vi", voice=VIP_VOICE), tmp_path / "x.mp3"
    )

    assert calls[0]["url"] == "https://tts.example.test/v1/text:synthesize"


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


def _frozen_clock(monkeypatch, at: list[float]):
    """Swap the module's ``time`` for a clock the test moves by hand."""
    slept: list[float] = []
    monkeypatch.setattr(
        google_cloud, "time", SimpleNamespace(monotonic=lambda: at[0], sleep=slept.append)
    )
    return slept


def test_window_sends_the_limit_then_books_the_next_window(monkeypatch):
    """Limit 2, five callers at the same instant: 0, 0, then 60, 60, then 120.

    Every caller past the limit waits for its own window — not only the one
    that hit the limit (the trap: later callers seeing a fresh count and
    firing at once).
    """
    monkeypatch.setattr(settings, "google_tts_vip_rpm", 2)
    slept = _frozen_clock(monkeypatch, [1000.0])
    window = _MinuteWindow("google_tts_vip_rpm")

    waits = [window.wait() for _ in range(5)]

    assert waits == [0.0, 0.0, 60.0, 60.0, 120.0]
    assert slept == waits


def test_window_reopens_once_a_minute_has_passed(monkeypatch):
    monkeypatch.setattr(settings, "google_tts_vip_rpm", 2)
    clock = [1000.0]
    _frozen_clock(monkeypatch, clock)
    window = _MinuteWindow("google_tts_vip_rpm")

    assert [window.wait(), window.wait()] == [0.0, 0.0]  # window [1000, 1060) full
    clock[0] = 1061.0                                     # past its end
    assert [window.wait(), window.wait()] == [0.0, 0.0]  # fresh window, no sleep
    assert window.wait() == 60.0                          # full again → waits for 1121 (window opened at 1061)
```

**Các test làm gì:**

| Test | Kiểm |
|---|---|
| `test_base_url_comes_from_settings` | URL gọi đi lấy từ `settings.google_tts_base_url` |
| `test_synthesize_writes_decoded_audio` | Ghi đúng bytes; header key; `languageCode` lấy từ tên giọng; encoding LINEAR16 |
| `test_rejects_over_5000_bytes_without_calling_api` | 1.700 chữ "ệ" = 5.100 bytes → lỗi, **không gọi API** |
| `test_rejects_voice_of_other_tier` (×3) | Economy + Chirp3, economy + Neural2, VIP + Standard → lỗi, không gọi API |
| `test_missing_key_fails_without_calling_api` | Thiếu key → lỗi, không gọi API |
| `test_400_is_not_retried` | 400 chỉ gọi 1 lần |
| `test_429_waits_a_minute_then_retries` | 429 → ngủ 60s → thử lại → OK |
| `test_gives_up_after_attempts_with_busy_message` | 503 hai lần → "quá tải" |
| `test_error_messages_never_name_the_vendor` | Message lỗi không có google/chirp/cloud |
| `test_list_voices_splits_tiers` | VIP chỉ Chirp3, Bình dân chỉ Standard; label; `preview_url`; gender |
| `test_window_sends_the_limit_then_books_the_next_window` | Giới hạn 2, 5 lượt cùng lúc → ngủ 0 / 0 / 60 / 60 / 120 (không ngủ thật, đồng hồ giả) |
| `test_window_reopens_once_a_minute_has_passed` | Quá 60s thì mở cửa sổ mới, không ngủ; đầy lại thì chờ 60s |

### Verify
```bash
cd backend && .venv/Scripts/python -m pytest -q tests/test_google_tts.py
# mong đợi: 14 passed
```

---

## T3: Đăng ký provider (registry, enum, billing) + sửa test cũ ✅

**Mục tiêu:**
- `/api/tts/providers` trả thêm `vip` và `economy`.
- Schema chấp nhận 2 provider mới.
- Billing có pricing key cho 2 gói.

### Checklist
- [x] `tts_providers/__init__.py`: import, 2 dòng `_PICKER_PROVIDERS`, `__all__`
- [x] `domain/workflows.py`: enum `TTSProvider` +2. **Bắt buộc**, vì 💻 `schemas.py:1080` `PublicTTSProvider` validate theo enum này; thiếu thì project lưu `vip` sẽ lỗi 422
- [x] `services/billing_pricing.py`: seed `tts.google_vip`, `tts.google_economy`
- [x] `application/studio_operations.py`: `_PROCESSING_PRICING` +2 dòng
- [x] Thêm `google_vip`, `google_economy` vào `free_tier.FREE_PROVIDERS`. **User đã chốt 2026-09-24: tài khoản free dùng được luôn**, giống Vbee/Vibi
- [x] Sửa 4 test cũ đang liệt kê cứng danh sách: `test_tts_providers`, `test_projects_api`, `test_billing_pricing`, `test_free_tier` (xem dưới)
- [x] Verify: bộ test T3 **178 passed**, 4 fail là đúng 4 test adapter đã fail trên HEAD gốc (baseline ffmpeg). Thêm các test billing khác (catalog API, admin, quote, service, charges): **128 passed**. Schema nhận `vip`/`economy`; `public_pricing_key('tts.google_economy')` = `tts.economy`; tài khoản free được dùng cả 2 gói. **Xong 2026-09-24.**

### Code

`backend/app/pipeline/tts_providers/__init__.py`, trong `_PICKER_PROVIDERS` (💻 dòng ~43-48), thêm sau dòng `vibi`:
```python
    ("vibi", "4kstudio", "4kstudio"),
    ("google_economy", "economy", "Bình dân"),
    ("google_vip", "vip", "VIP"),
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
        {"id": "economy", "name": "Bình dân"},
        {"id": "vip", "name": "VIP"},
    ]
```

`backend/tests/test_projects_api.py::test_tts_provider_list` (💻 dòng ~236-249):
```python
    assert [item["id"] for item in data] == [
        "basic",
        "standard",
        "community",
        "4kstudio",
        "economy",
        "vip",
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
        "economy",
        "vip",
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

## T4: Smoke test thật (tốn khoảng 2k ký tự, nằm trong free tier) ✅ (phần API/dub) · ⏳ (phần UI)

**Mục tiêu:** chạy thật qua API và UI, không mock.

### Checklist
- [x] Chạy backend: `cd backend && .venv/Scripts/uvicorn app.main:app --reload --port 8000`
- [x] `GET /api/tts/providers` (đăng nhập bằng tài khoản **paid**) có `vip`, `economy`; response **không** có chữ `google`
- [x] `GET /api/tts/voices?provider=vip&language_code=vi` ra **30** giọng; `provider=economy` ra **4** (`Giọng A`…`Giọng D`)
- [ ] Studio: chọn gói VIP → chọn 1 giọng → bấm nghe thử phát được (file mẫu Google)
- [ ] Dub 1 project ngắn (khoảng 10–20 câu) bằng **VIP**; log có `GoogleTTS vip waited=0.00s…` (chỉ > 0 khi hết lượt cửa sổ), **không** có `429`
- [ ] Dub lại bằng **Bình dân**, xong bình thường
- [x] Bấm dub lại lần 2 không đổi gì: log `cached=N pending=0`, **không** có request mới lên Google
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

### Kết quả chạy 2026-09-24 (backend dev đang chạy `--reload`, token admin user id=1, tài khoản đã nạp credit)

| # | Kiểm | Kết quả |
|---|---|---|
| 1 | `GET /api/tts/providers` | ✅ `basic, standard, community, 4kstudio, economy=Bình dân, vip=VIP`; response **không** có chữ "google" |
| 2 | `GET /api/tts/voices?provider=vip&language_code=vi` | ✅ 30 giọng (`Achernar`, `Achird`…), gender female/male |
| 2 | `GET /api/tts/voices?provider=economy&language_code=vi` | ✅ 4 giọng `Giọng A..D` = `vi-VN-Standard-A..D` |
| 3 | `preview_url` (file mẫu Google) | ✅ HTTP 200 `audio/vnd.wave` cho cả 2 gói |
| 4 | `/api/tts/sample?provider=economy&voice=<giọng Chirp3>` | ✅ 400 "Giọng đọc không thuộc gói đã chọn" (chặn giọng sai gói, không lộ vendor) |
| 5 | Dub VIP 15 câu qua `create_tts_engine_callback(strict=True)` (hàm Studio gọi) | ✅ 15/15, **5.8s**, 15 request, **0 lỗi 429**, các lần gửi cách nhau **322–338ms** (cổng cũ). **Sau khi đổi sang cửa sổ 60s: 15/15, 2.4s, 0 lỗi 429, cả 15 câu gửi trong 1.32s** |
| 6 | Dub Bình dân 15 câu | ✅ 15/15, **1.7s**, 0 lỗi 429, cách nhau 58–147ms (mục tiêu 67ms; lệch vài ms là do thời điểm ghi log và độ chính xác `sleep` trên Windows, còn tốc độ trung bình vẫn đúng) |
| 7 | Chạy lại cả 2 lần 2 | ✅ `cached=15 pending=0`, **0 request** lên Google |
| 8 | File ra | ✅ đủ 15 `.wav`/gói, audio 3.6–5.1s/câu, không sót `.mp3` tạm |

⚠️ Lưu ý: `/api/tts/sample?provider=vip` trả **bytes WAV** nhưng header `audio/mpeg` (💻 `projects.py` cố định `media_type`). FE không gọi endpoint này cho gói Google vì `preview_url` luôn có giá trị, nên chưa ảnh hưởng. Sửa khi làm preview riêng.

**⚠️ Lỗi phát hiện sau khi làm T4 (2026-09-24): trên PostgreSQL, giá mới không tự vào DB.**
- Hiện tượng: trang Ví không có giá VIP / Bình dân; `POST /api/billing/quote` (Studio gọi trước khi lồng tiếng) trả **400 `pricing_not_found`**. Như vậy **Studio không lồng tiếng được bằng 2 gói mới**. Các bước 5–7 ở trên gọi thẳng adapter nên bỏ qua billing, không bắt được lỗi này.
- Nguyên nhân (có sẵn trong repo, không do code Google): commit `acc007e5` "Feat/clean sqlite (#158)" đã xoá `migrate_schema`, là chỗ duy nhất gọi `seed_default_pricing`. Migration Alembic `0001_postgres_baseline` chỉ tạo bảng, không chèn giá. DB dev thiếu `tts.google_vip`, `tts.google_economy`, và cả **`llm.shorten`** (tính năng rút gọn câu dub, có từ trước).
- Đã xử lý trên **DB dev** (user chọn cách A): chạy `seed_default_pricing` 1 lần → chèn đúng 3 dòng trên, giá 0; các dòng cũ giữ nguyên; chạy lại lần 2 thì chèn 0 dòng.
- Verify lại qua API: `/api/billing/pricing` có `tts.vip`, `tts.economy` (không lộ chữ "google"); `POST /api/billing/quote` project 7 + `vip`/`economy` → **200**, 483 ký tự.
- **Staging / prod sẽ gặp đúng lỗi này.** `alembic upgrade head` KHÔNG chèn giá. Xem lệnh seed ở T6 → "Sau khi merge".

**Chưa làm, cần user thao tác trên UI:**
- Studio: chọn gói VIP → bấm nghe thử một giọng
- Studio: lồng tiếng 1 project thật bằng mỗi gói, rồi kiểm tra log
- Tài khoản free: DB dev chỉ có 1 user (admin, đã nạp credit), nên tôi **không tạo user free** trong DB của bạn. Nhánh này đã có test tự động (`test_free_tier.py`, T3).

## T5: Frontend (i18n + wallet) ✅

**Mục tiêu:** label của 2 gói hiện đúng ở picker, lịch sử trừ credit và bảng giá. Picker tự nhận provider mới từ `/api/tts/providers`, nên **không sửa component**.

### Checklist
- [x] `frontend/src/i18n/locales/vi.json`: 3 chỗ
- [x] `frontend/src/i18n/locales/en.json`: 3 chỗ
- [x] `frontend/src/components/wallet/usagePricingCatalog.ts`: `DISPLAY_ORDER`
- [x] `frontend/src/components/wallet/chargeFormat.ts`: `TASK_ICONS`
- [x] Không đổi `AUTO_FLOW_DUB_PROVIDER` (vẫn là `standard`)
- [x] Verify: `npm run build` pass (cảnh báo chunk > 500 kB là cảnh báo có sẵn của `Studio`); vitest wallet + WalletPricing **14 passed**; VoiceSelectDropdown + StudioDubConfig + i18n errors **19 passed**; 2 file JSON parse đúng. **Xong 2026-09-24.**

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
  'tts.economy',
  'tts.vip',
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
- [ ] **Chạy seed giá trên từng môi trường** (staging, prod). Không có bước này thì Studio báo `pricing_not_found` khi lồng tiếng bằng VIP / Bình dân. Lệnh chỉ chèn key còn thiếu, không sửa giá admin đã đặt, chạy nhiều lần vẫn an toàn:
  ```bash
  # Server (Docker, theo docs/deploy.md) — chạy SAU `alembic upgrade head` và khi app đã lên:
  docker compose exec -w /app/backend app python -c "
  from app.models.registry import load_all_models; load_all_models()
  from app.core.db import SessionLocal
  from app.services.billing_pricing import seed_default_pricing
  db = SessionLocal(); created = seed_default_pricing(db); db.commit()
  print('seeded:', [r.pricing_key for r in created])
  "
  # Máy dev (venv): cd backend && .venv/Scripts/python -c "<cùng đoạn code trên>"
  ```
  Kết quả mong đợi lần đầu trên môi trường chưa có: `seeded: ['llm.shorten', 'tts.google_vip', 'tts.google_economy']` (hoặc thiếu `llm.shorten` nếu môi trường đó đã có). Chạy lại thì `seeded: []`. 🧪 Đã chạy trên dev 2026-09-24: lần 2 ra `seeded: []`.
  Ghi rõ trong mô tả PR. Việc về lâu dài: báo người làm #158 rằng sau khi bỏ SQLite, key giá mới không còn tự vào DB, nên cần migration Alembic cho seed (cách B) hoặc thống nhất một cách khác.
- [ ] Admin đặt `credits_per_unit` cho `tts.google_vip`, `tts.google_economy`
- [ ] Regenerate API key trước production (key đã lộ trong chat) và restrict theo IP server
- [ ] Đặt budget alert trong Google Cloud Billing
