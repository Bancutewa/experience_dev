# Kế hoạch: đưa voice preview lên MinIO / S3

Trạng thái: **chờ duyệt** · 2026-09-17

---

## 1. Đang có gì

Đã chạy được, đã commit:

- 191 file mp3 ở `backend/app/static/voice-previews/<provider>/<id>__<tên>.mp3`
- `app/main.py:399` mount thư mục đó ra `/api/voice-previews`
- `app/services/tts.py:list_voices` — có file thì trả link của mình, không có thì trả link nhà cung cấp
- `backend/scripts/generate_voice_previews.py` — script gọi TTS sinh mp3

Muốn đổi: mp3 để trên MinIO/S3, thêm giọng mới không cần deploy lại.

---

## 2. CẢNH BÁO — lỗi trong bản plan trước

Bản trước tôi bảo đặt `ASSET_STORAGE_BACKEND=s3`. **Sai, và nguy hiểm.**

`config.py:625` ghi rõ:

> Default local — do not enable s3 on Main until GET signed URL (BE-432)

Biến đó điều khiển **toàn bộ** kho asset, không riêng voice preview:

| Nơi dùng | Ảnh hưởng nếu bật s3 |
|---|---|
| `app/api/internal/jobs.py:84,107,141` | job của compute worker |
| `app/application/studio_operations.py:663,701,802` | dub, render, export |
| `app/api/projects.py:316` | asset của project |

Bật lên là **đẩy hết video nguồn và bản render sang S3**, trong khi tính năng liên quan (BE-432) chưa xong.

**Nên voice preview phải có công tắc riêng.** Chỉ dùng chung phần kết nối
(`ASSET_S3_ENDPOINT`, `BUCKET`, `KEY`) vì cùng trỏ về một MinIO.

Cách làm: gọi `get_storage_for_backend("s3")` trực tiếp — đúng như
`app/api/projects_studio.py:380` đang làm, không đụng `ASSET_STORAGE_BACKEND`.

---

## 3. Thiết kế

```
backend/app/static/voice-previews/manifest.json   ← ánh xạ voice_id -> key, nằm trong git
MinIO / S3 / R2                                   ← chứa mp3 thật
```

**Lấy danh sách giọng**

```
FE gọi  /api/tts/voices?provider=4kstudio&language_code=vi
   → list_voices hỏi nhà cung cấp lấy danh sách giọng
   → mọi giọng đều trả về  preview_url = /api/voice-previews/4kstudio/<id>?lang=vi
```

**Bấm nghe**

```
FE gọi  /api/voice-previews/4kstudio/7252594014782755330?lang=vi
   → tra manifest.json ra key
        có key   → đọc file từ MinIO, trả về
        chưa có  → gọi TTS tạo mới → đẩy lên MinIO → ghi vào manifest → trả về
```

### Vì sao chọn vậy

| Chọn | Vì |
|---|---|
| Manifest để trong git | deploy nào cũng có, không mất |
| Key không chứa host (`voice-previews/4kstudio/x.mp3`) | đổi MinIO → S3 → R2 chỉ sửa env |
| Đọc file qua backend, **không** redirect sang link MinIO | `S3Storage.write` không set `Content-Type`, file sẽ là `binary/octet-stream`, thẻ `<audio>` có thể không phát. Đọc qua backend thì tự gắn `audio/mpeg`, và không lộ địa chỉ MinIO |
| Giọng nào cũng trả link của mình | link nhà cung cấp không bao giờ lọt ra browser |
| Thiếu thì tạo ngay lúc bấm | thêm giọng mới khỏi deploy lại |

---

## 4. Ba điều phải biết trước

**1. Dòng manifest thêm lúc chạy sẽ mất khi deploy lại.**
Manifest nằm trong container. Không sao — chạy lại script là dựng lại, **không
tốn tiền** vì file đã nằm trong MinIO rồi, script chỉ kiểm tra rồi ghi manifest.

**2. Chạy local thì file nằm ở `backend/storage/`, không phải `app/static/`.**
`LocalStorage` lấy gốc là `settings.storage_dir` (`config.py:135`). Nên
`app/static/voice-previews/` từ nay chỉ là nơi script sinh mp3 ra; script upload
sẽ đẩy chúng vào đúng chỗ theo backend đang chọn.

**3. `ensure_bucket()` có sẵn trong `S3Storage` nhưng chưa ai gọi.**
Script upload phải tự gọi, hoặc tạo bucket tay trên console MinIO.

---

## 5. Cần bạn chốt

- [ ] Endpoint nghe thử có bắt buộc đăng nhập không? (đề xuất: **có**, cho giống `/api/tts/voices`)
- [ ] Hai người bấm cùng lúc một giọng chưa có → tạo 2 lần, tốn 2 credit. (đề xuất: **kệ**, hiếm và rẻ)
- [ ] 191 file trong `app/static` sau khi lên MinIO thì bỏ khỏi git chứ? (đề xuất: **bỏ**)
- [ ] Tên bucket? (đề xuất: `clipflow`)

---

## TASK 0 — Dựng MinIO ở máy mình

Thêm vào `backend/.env`:

```env
VOICE_PREVIEW_BACKEND=s3
ASSET_S3_ENDPOINT=http://localhost:9000
ASSET_S3_BUCKET=clipflow
ASSET_S3_ACCESS_KEY=minioadmin
ASSET_S3_SECRET_KEY=minioadmin
ASSET_S3_REGION=us-east-1
ASSET_S3_ADDRESSING_STYLE=path
```

**Không đụng `ASSET_STORAGE_BACKEND`, để nguyên `local`.**

**Không cần tạo `.env` ở gốc repo.** `docker-compose.yml:108` viết
`${ASSET_S3_ACCESS_KEY:-minioadmin}` — thiếu file thì lấy mặc định `minioadmin`,
khớp sẵn với giá trị trên.

```bash
cd C:/project/tool-cutclip/tool-reup-video
docker compose up -d minio
curl -I http://localhost:9000/minio/health/live      # phải ra 200
```

Console: <http://localhost:9001>, đăng nhập `minioadmin` / `minioadmin`.

### Checklist

- [ ] Thêm 7 dòng vào `backend/.env`
- [ ] `ASSET_STORAGE_BACKEND` vẫn là `local`
- [ ] `docker compose up -d minio` chạy
- [ ] `curl` health ra 200
- [ ] Vào được console cổng 9001
- [ ] Thử Python: `get_storage_for_backend("s3").write("test.txt", b"hi")` rồi đọc lại
- [ ] Xoá `test.txt`

---

## TASK 1 — File `voice_previews.py`

**Mới:** `backend/app/services/voice_previews.py` — logic thuần, không FastAPI.

| Hàm | Việc |
|---|---|
| `storage()` | trả `get_storage_for_backend(settings.voice_preview_backend)` |
| `manifest()` | đọc `manifest.json`, cache trong process, thiếu file thì `{}` |
| `key_for(voice_id)` | tra manifest |
| `register(voice_id, key)` | thêm dòng + ghi lại file |
| `build_key(provider, voice_id, name)` | dựng `voice-previews/<provider>/<id>__<tên>.mp3` |
| `reload()` | quên cache, dùng cho test |

**Mới trong `config.py`:** `voice_preview_backend` đọc từ `VOICE_PREVIEW_BACKEND`, mặc định `local`.

### Checklist

- [ ] Thêm `voice_preview_backend` vào `config.py`
- [ ] Tạo file, không import `fastapi`
- [ ] Chuyển `SAFE_VOICE_ID` từ `tts.py` sang đây
- [ ] Thiếu `manifest.json` → trả `{}`, không lỗi
- [ ] `manifest.json` hỏng → ghi log, trả `{}`, API không sập
- [ ] Test: `register` xong `key_for` ra đúng
- [ ] Test: `build_key` bỏ dấu tiếng Việt đúng

---

## TASK 2 — Endpoint nghe thử

**Sửa:** `backend/app/api/projects.py` (đã có prefix `/api`)

```
GET /api/voice-previews/{provider}/{voice_id}?lang=vi
```

Các bước:
1. `voice_id` sai định dạng → 404
2. Có trong manifest → đọc từ storage → trả bytes
3. Chưa có → `internal_provider(provider)` → gọi TTS → đẩy lên storage → ghi manifest → trả bytes
4. Tạo lỗi → 404 (mất tiếng ở giọng đó thôi, không sập trang)

Trả kèm `Content-Type: audio/mpeg` và `Cache-Control: public, max-age=86400`.

### Checklist

- [ ] Route đúng đường dẫn
- [ ] Bắt buộc đăng nhập (chờ chốt mục 5)
- [ ] `Content-Type` và `Cache-Control` đúng
- [ ] Có sẵn → trả file, không gọi TTS
- [ ] Chưa có → tạo, lần bấm thứ 2 không gọi TTS nữa
- [ ] Không có `?lang=` → mặc định `vi`
- [ ] `voice_id` kiểu `../../etc/passwd` → 404
- [ ] **Bỏ mount `StaticFiles` ở `app/main.py:399-404`**

---

## TASK 3 — Sửa `list_voices`

**Sửa:** `backend/app/services/tts.py`

Bỏ đoạn `glob` trên đĩa, chỉ dựng URL, không đọc file:

```python
voice["preview_url"] = f"{PREVIEW_ROUTE}/{public}/{voice_id}?lang={lang}"
```

`lang` lấy từ `voice["language"]` của chính giọng đó, **không** lấy
`language_code` truyền vào — vì `edge` bỏ qua bộ lọc ngôn ngữ, trả danh sách
trộn lẫn cả vi/en/zh.

### Checklist

- [ ] Bỏ `glob`, bỏ import thừa
- [ ] Giọng nào cũng có `preview_url` trỏ về route của mình
- [ ] `voice_id` ký tự lạ → giữ link nhà cung cấp
- [ ] `lang` theo ngôn ngữ của giọng
- [ ] Sửa `tests/test_voice_preview_override.py` theo hợp đồng mới
- [ ] `pytest tests/test_tts_providers.py tests/test_voice_preview_override.py` xanh

---

## TASK 4 — Script đẩy file lên

**Mới:** `backend/scripts/upload_voice_previews.py`

```bash
python scripts/upload_voice_previews.py --dry-run   # chỉ in, không gọi mạng
python scripts/upload_voice_previews.py             # đẩy + ghi manifest
python scripts/upload_voice_previews.py --force     # đẩy lại cả file đã có
```

### Checklist

- [ ] Gọi `ensure_bucket()` trước
- [ ] File đã có trên MinIO và không `--force` → bỏ qua, vẫn ghi vào manifest
- [ ] Manifest sinh lại từ đầu, không vá chồng lên bản cũ
- [ ] In tổng kết: đẩy mới / bỏ qua / lỗi
- [ ] `--dry-run` không gọi mạng
- [ ] Chạy thật: 191 file lên bucket, manifest 191 dòng

---

## TASK 5 — Test ở máy mình

### Checklist

- [ ] `VOICE_PREVIEW_BACKEND=local` → nghe thử vẫn ra tiếng
- [ ] `VOICE_PREVIEW_BACKEND=s3` → nghe thử vẫn ra tiếng
- [ ] Bấm nghe ở cả 4 provider — đều ra tiếng
- [ ] Xoá 1 file trên MinIO rồi bấm lại → tự tạo lại, nghe được
- [ ] Tab Network: chỉ thấy `/api/voice-previews/...`, **không** thấy `api.vibi.pro`
- [ ] Bấm lần 2 → không gọi sang nhà cung cấp
- [ ] `ASSET_STORAGE_BACKEND` vẫn `local`, dub/render/export chạy bình thường
- [ ] `pytest -q` không lỗi mới so với baseline

---

## TASK 6 — Deploy

### Checklist

- [ ] Thêm `VOICE_PREVIEW_BACKEND` + `ASSET_S3_*` vào `.env.docker` của prod
- [ ] `ASSET_S3_ENDPOINT=http://minio:9000` (tên service, không phải localhost)
- [ ] `ASSET_STORAGE_BACKEND` trên prod vẫn để `local`
- [ ] `docker compose up -d minio` trên VPS
- [ ] Tạo bucket trên MinIO prod
- [ ] Gửi infra: thư mục mp3 + `manifest.json` + tên bucket
- [ ] Hoặc tự chạy script qua SSH tunnel tới MinIO prod
- [ ] Sau deploy: mở picker trên prod, bấm nghe ra tiếng
- [ ] Làm lại cho môi trường develop (cổng 9100, volume `clipflow-dev-minio`)

---

## Tổng kết

| Task | Việc |
|---|---|
| 0 | env + docker, không code |
| 1 | 1 file mới ~80 dòng + 1 dòng `config.py` |
| 2 | 1 route ~40 dòng trong file có sẵn |
| 3 | sửa 1 hàm, ngắn hơn hiện tại |
| 4 | 1 script ~70 dòng |
| 5, 6 | không code |

2 file mới, 4 file sửa.
