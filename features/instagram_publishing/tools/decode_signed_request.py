"""Xem payload trong signed_request Meta gửi về (không kiểm chữ ký, chỉ để đọc).

Chạy:  python decode_signed_request.py "<signed_request>"
"""
import base64
import json
import sys

payload = sys.argv[1].split(".", 1)[1]
payload += "=" * (-len(payload) % 4)
print(json.dumps(json.loads(base64.urlsafe_b64decode(payload)), indent=2, ensure_ascii=False))
