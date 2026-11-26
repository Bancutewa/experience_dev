"""Chỉ cho ngrok đi qua vài đường Meta gọi về, không mở cả API ra Internet.

- GET  /api/integrations/instagram/callback   (liên kết Instagram)
- GET  /api/integrations/threads/callback     (liên kết Threads)
- POST /api/integrations/facebook/deauthorize (Meta báo người dùng gỡ app)
- POST /api/integrations/facebook/data-deletion
- POST /api/integrations/threads/deauthorize, /api/integrations/threads/data-deletion

Chạy:  python callback_proxy.py            (cổng 8766 → backend 127.0.0.1:8000)
Rồi:   ngrok http --url=<domain> 127.0.0.1:8766
"""
import http.client
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LISTEN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
BACKEND = ("127.0.0.1", 8000)
ALLOWED = {
    "GET": {"/api/integrations/instagram/callback", "/api/integrations/threads/callback"},
    "POST": {
        "/api/integrations/facebook/deauthorize", "/api/integrations/facebook/data-deletion",
        "/api/integrations/threads/deauthorize", "/api/integrations/threads/data-deletion",
    },
}


class Handler(BaseHTTPRequestHandler):
    def _forward(self, method: str) -> None:
        path = self.path.split("?", 1)[0]
        if path not in ALLOWED[method]:
            self.send_error(404)
            return
        body = None
        headers = {"Host": f"{BACKEND[0]}:{BACKEND[1]}"}
        if method == "POST":
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            headers["Content-Type"] = self.headers.get("Content-Type", "application/x-www-form-urlencoded")
            print(f"POST {path} body={body.decode('utf-8', 'replace')}", flush=True)
        conn = http.client.HTTPConnection(*BACKEND, timeout=60)
        conn.request(method, self.path, body=body, headers=headers)
        resp = conn.getresponse()  # không tự theo 302: trả nguyên cho trình duyệt
        data = resp.read()
        self.send_response(resp.status)
        for k, v in resp.getheaders():
            if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        conn.close()

    def do_GET(self):
        self._forward("GET")

    def do_POST(self):
        self._forward("POST")


if __name__ == "__main__":
    print(f"callback proxy :{LISTEN_PORT} -> {BACKEND[0]}:{BACKEND[1]}  {ALLOWED}")
    ThreadingHTTPServer(("127.0.0.1", LISTEN_PORT), Handler).serve_forever()
