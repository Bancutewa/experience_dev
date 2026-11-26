"""Thử tay OAuth Threads (không cần backend): redirect localhost được không, có PKCE không.

1) Tạo link:     python threads_oauth_test.py url <redirect_uri>
   → in link đăng nhập + code_verifier (lưu vào file .threads_pkce bên cạnh).
2) Mở link, đồng ý. Trình duyệt về <redirect_uri>?code=...#_  (trang có thể 404, không sao:
   chỉ cần copy giá trị code trên thanh địa chỉ, bỏ đuôi #_).
3) Đổi code:     python threads_oauth_test.py exchange <redirect_uri> <code> [--no-verifier]
   Cần biến môi trường THREADS_APP_SECRET (Threads app secret, không dán vào chat).
   --no-verifier: thử đổi code KHÔNG gửi code_verifier → Meta từ chối = có kiểm PKCE.

Code chỉ dùng được 1 lần, hạn 1 giờ: mỗi lần thử exchange phải làm lại bước 1–2.
"""
import base64
import hashlib
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request
from pathlib import Path

APP_ID = "1651264020035127"  # Threads app ID (không phải App ID chính)
SCOPE = "threads_basic,threads_content_publish"
STORE = Path(__file__).with_name(".threads_pkce")


def make_url(redirect_uri: str) -> None:
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    STORE.write_text(verifier)
    query = urllib.parse.urlencode({
        "client_id": APP_ID, "redirect_uri": redirect_uri, "scope": SCOPE, "response_type": "code",
        "state": secrets.token_hex(8), "code_challenge": challenge, "code_challenge_method": "S256",
    })
    print("Mở link này:\n")
    print(f"https://threads.com/oauth/authorize?{query}\n")
    print(f"code_verifier đã lưu ở {STORE.name}")


def _code(value: str) -> str:
    """The code alone: accepts the whole callback URL or a code with &state=... / #_ stuck to it."""
    value = value.split("#")[0]
    if "code=" in value:
        return urllib.parse.parse_qs(urllib.parse.urlsplit(value).query or value)["code"][0]
    return value.split("&")[0]


def exchange(redirect_uri: str, code: str, with_verifier: bool) -> None:
    secret = os.environ.get("THREADS_APP_SECRET")
    if not secret:
        sys.exit("Thiếu biến môi trường THREADS_APP_SECRET")
    form = {
        "client_id": APP_ID, "client_secret": secret, "grant_type": "authorization_code",
        "redirect_uri": redirect_uri, "code": _code(code),
    }
    if with_verifier:
        form["code_verifier"] = STORE.read_text().strip()
    req = urllib.request.Request(
        "https://graph.threads.com/oauth/access_token", data=urllib.parse.urlencode(form).encode(), method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.load(resp)
    except urllib.error.HTTPError as exc:
        print("Meta từ chối:", exc.code, exc.read().decode(errors="replace"))
        return
    token = body.pop("access_token", "")
    print("OK. access_token:", f"{token[:6]}…({len(token)} ký tự)", "| còn lại:", body)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "url":
        make_url(args[1])
    elif len(args) >= 3 and args[0] == "exchange":
        exchange(args[1], args[2], "--no-verifier" not in args)
    else:
        sys.exit(__doc__)
