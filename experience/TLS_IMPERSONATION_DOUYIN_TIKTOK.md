# Giả lập vân tay TLS (TLS Impersonation) bypass Anti-Bot Douyin / TikTok

## 1. Bối cảnh & Nguyên lý (Context)
Các nền tảng video ngắn như **Douyin** hay **TikTok** áp dụng hệ thống bảo vệ Anti-Bot kiểm tra **TLS Client Hello Fingerprint** (JA3/JA4 fingerprint, TLS Ciphers, Extensions). 
Nếu request HTTP gửi tới không có chữ ký TLS khớp với một trình duyệt thực sự (như Chrome, Safari), hệ thống sẽ lập tức chặn (HTTP 403 / captcha / yêu cầu đăng nhập).

---

## 2. Giải pháp kỹ thuật với `yt-dlp` + `curl_cffi`

### A. Thư viện hỗ trợ
- **`curl_cffi`**: Thư viện Python binding cho `curl-impersonate`, hỗ trợ giả lập hoàn toàn TLS fingerprint của Chrome/Safari/Firefox trên tầng network.
- **`yt-dlp`**: Thư viện Python mã nguồn mở hàng đầu dùng để phân tích & bóc tách stream link từ 1.000+ trang web (Douyin, TikTok, YouTube...). Trong hệ thống, `yt-dlp` đóng vai trò là "lõi tải video" (Downloader Engine), kết hợp với `curl_cffi` qua option `impersonate` để vượt rào Anti-Bot.

### B. Cấu hình trong Code Python (`base.py`)
```python
from typing import Any, Dict
from app.pipeline.platforms.base import DownloadContext

def _impersonate_target_cls():
    """Trả về class ImpersonateTarget nếu curl_cffi hợp lệ và được yt-dlp hỗ trợ."""
    try:
        import curl_cffi  # noqa: F401
        from yt_dlp.networking._curlcffi import CurlCffiRH
        # Kiểm tra yt-dlp có chấp nhận phiên bản curl_cffi hiện tại hay không
        if hasattr(CurlCffiRH, "_is_available") and not CurlCffiRH._is_available():
            return None
        from yt_dlp.networking.impersonate import ImpersonateTarget
        return ImpersonateTarget
    except Exception:
        return None

def impersonate_options(ctx: DownloadContext) -> Dict[str, Any]:
    if not ctx.settings.yt_impersonate:
        return {}
    target_cls = _impersonate_target_cls()
    if target_cls is None:
        return {}
    # Quan trọng: Phải truyền ImpersonateTarget instance, không truyền string thô
    return {"impersonate": target_cls.from_str(ctx.settings.yt_impersonate)}
```

---

## 3. Bài học kinh nghiệm & Gotchas (Lessons Learned)

> [!IMPORTANT]
> **1. Ràng buộc phiên bản `curl_cffi` với `yt-dlp`**
> - `yt-dlp` chỉ tương thích với `curl_cffi` từ `0.5.10` và `0.10.x` đến `0.15.x`.
> - Nếu cài `curl_cffi>=0.16.0`, `yt-dlp` sẽ văng lỗi: `Impersonate target "chrome" is not available`.
> - **Cách xử lý**: Khóa phiên bản trong `requirements.txt`:
>   ```text
>   curl_cffi>=0.10.0,<0.16.0
>   ```

> [!TIP]
> **2. Kiểm tra hỗ trợ Runtime trước khi bật (`CurlCffiRH._is_available`)**
> Không nên chỉ `import curl_cffi` rồi trả về target, mà cần kiểm tra `CurlCffiRH._is_available()`. Điều này giúp ứng dụng tự động fallback an toàn (không crash job) nếu môi trường chạy thiếu dependency hoặc lỡ cài sai phiên bản `curl_cffi`.

> [!NOTE]
> **3. Đảm bảo đúng Type Signature khi gọi `yt-dlp`**
> Đối với `yt-dlp`, giá trị truyền vào `ydl_opts['impersonate']` phải là một instance của `ImpersonateTarget` (được tạo bởi `ImpersonateTarget.from_str("chrome")`), nếu truyền chuỗi thô `"chrome"` sẽ bị lỗi `AssertionError` ở tầng kiểm tra đối tượng của `yt-dlp`.

---

## 4. Lệnh kiểm tra danh sách Impersonate Target hỗ trợ
```bash
uv run yt-dlp --list-impersonate-targets
```
*Kết quả mẫu khi cấu hình thành công:*
```text
[info] Available impersonate targets
Client          OS           Source
--------------------------------------
Chrome-133      Macos-15     curl_cffi
Chrome-110      Windows-10   curl_cffi
...
```
