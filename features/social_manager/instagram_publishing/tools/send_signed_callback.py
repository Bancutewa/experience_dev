"""Tự ký một signed_request giống Meta rồi POST vào callback Deauthorize / Data deletion,
để kiểm đường đi (ngrok → proxy → backend → log) trước khi gỡ app thật.

Secret đọc từ backend/.env (FACEBOOK_APP_SECRET hoặc THREADS_APP_SECRET), không in ra.

Chạy:
  python send_signed_callback.py <base_url> <facebook|threads> <deauthorize|data-deletion> <user_id> [--bad-secret]

  base_url : https://<domain>.ngrok-free.dev  (đi qua tunnel)  hoặc  http://127.0.0.1:8000 (thẳng backend)
  user_id  : remote_user_id trong social_connections; dùng "fake-123" để thử mà không đụng dữ liệu
  --bad-secret : ký bằng secret sai → backend phải trả 400 và log "refused: bad_signature"
"""
import base64
import hashlib
import hmac
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENV = Path(__file__).resolve().parents[5] / "tool-reup-video" / "backend" / ".env"


def env_value(name: str) -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == name:
            return value.strip().strip('"').strip("'")
    sys.exit(f"{name} không có trong {ENV}")


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 4:
        sys.exit(__doc__)
    base, platform, callback, user_id = args
    secret = env_value("FACEBOOK_APP_SECRET" if platform == "facebook" else "THREADS_APP_SECRET")
    if "--bad-secret" in sys.argv:
        secret = "not-the-real-secret"
    payload = b64(json.dumps({"algorithm": "HMAC-SHA256", "issued_at": int(time.time()), "user_id": user_id}).encode())
    sig = b64(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())
    url = f"{base.rstrip('/')}/api/integrations/{platform}/{callback}"
    body = urllib.parse.urlencode({"signed_request": f"{sig}.{payload}"}).encode()
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(request, timeout=30) as resp:
            print(resp.status, resp.read().decode())
    except urllib.error.HTTPError as err:
        print(err.code, err.read().decode())


if __name__ == "__main__":
    main()
