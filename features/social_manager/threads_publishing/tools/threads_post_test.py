"""Thử tay đăng 1 bài Threads (không cần backend) trước khi code publisher.

Token: Use cases → Access the Threads API → Settings → User Token Generator → "Generate Access Token"
(token dài hạn của tester). Đặt vào biến môi trường THREADS_TOKEN, không dán vào chat.

  python threads_post_test.py text "Xin chào 👋 test"
  python threads_post_test.py image https://<link ảnh công khai .jpg/.png> "chú thích"
  python threads_post_test.py video https://<link video công khai .mp4> "chú thích"
  python threads_post_test.py limit            (xem đã dùng bao nhiêu / 250 bài trong 24 giờ)

In ra: id container, từng lần hỏi status (giây), media id, permalink.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HOST = "https://graph.threads.com/v1.0"


def call(method: str, path: str, **params) -> dict:
    params["access_token"] = os.environ["THREADS_TOKEN"]
    query = urllib.parse.urlencode(params)
    url = f"{HOST}/{path}"
    req = (
        urllib.request.Request(f"{url}?{query}")
        if method == "GET"
        else urllib.request.Request(url, data=query.encode(), method="POST")
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        sys.exit(f"{method} {path} → {exc.code} {exc.read().decode(errors='replace')}")


def main() -> None:
    if "THREADS_TOKEN" not in os.environ:
        sys.exit("Thiếu biến môi trường THREADS_TOKEN")
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    me = call("GET", "me", fields="id,username")
    print("profile:", me)
    if args[0] == "limit":
        print(call("GET", f"{me['id']}/threads_publishing_limit", fields="quota_usage,config"))
        return
    kind = args[0]
    params = {"media_type": kind.upper()}
    if kind == "text":
        params["text"] = args[1]
    else:
        params["image_url" if kind == "image" else "video_url"] = args[1]
        if len(args) > 2:
            params["text"] = args[2]
    if "text" in params:
        print(f"text: {len(params['text'])} ký tự, {len(params['text'].encode())} byte UTF-8")
    container = call("POST", f"{me['id']}/threads", **params)["id"]
    print("container:", container)
    start = time.monotonic()
    while True:
        status = call("GET", container, fields="status,error_message")
        print(f"  {time.monotonic() - start:5.0f}s  {status}")
        if status.get("status") in ("FINISHED", "ERROR", "EXPIRED", "PUBLISHED"):
            break
        time.sleep(5)
    if status.get("status") != "FINISHED":
        return
    media = call("POST", f"{me['id']}/threads_publish", creation_id=container)["id"]
    print("media:", media)
    print("permalink:", call("GET", media, fields="permalink").get("permalink"))


if __name__ == "__main__":
    main()
