# OCR ở Modal Thêm video — chọn Whisper/OCR + vẽ vùng quét ngay khi thêm nguồn

> **Ngày plan:** 2026-09-04
> **Estimate:** ~9–10 giờ / 1 developer
> **Phụ thuộc:** Visual OCR pipeline (đã có), Studio Operations API node `whisper`, Source Cache (`source_cache.py`)
> **Code app:** `tool-reup-video/frontend` + `tool-reup-video/backend`
> **Skills áp dụng:** `@ponytail` (tái dùng hạ tầng có sẵn, không đẻ thư mục/cache/sweeper mới) + `@karpathy-guidelines` (sửa phẫu thuật, giữ signature cũ, test rõ ràng)

---

## 1. Mục tiêu

Người dùng ở **Modal Thêm video** (`AddSourceModal.tsx`):

1. Tick "Tự động tạo phụ đề" → chọn **nguồn phụ đề: Whisper (giọng nói)** hoặc **OCR (phụ đề cháy)**.
2. Nếu chọn OCR → bấm **[Vùng quét phụ đề]** → xem **video thật** (có thanh tua), kéo vẽ khung ROI bao quanh dòng phụ đề.
3. Bấm **[Thêm video]** → vào Studio → **tự động** chạy OCR → dịch → lồng tiếng, **không cần đụng nút nào trong Studio**.

Hiện tại: tick "Tự động tạo phụ đề" chỉ auto chạy **Whisper**. OCR đã build đầy đủ nhưng **chỉ dùng được trong tool Transcript của Studio** (có khoá UX chặn auto-OCR từ modal).

---

## 2. Phạm vi (Scope)

| Trong scope (In Scope) | Ngoài scope (Out of Scope) |
|---|---|
| Radiogroup Whisper / OCR trong khối "Tự động tạo phụ đề" của modal | Vẽ ROI nhiều vùng / ROI khác nhau theo thời gian |
| Select ngôn ngữ OCR (dùng lại catalog `transcriptLanguages` đã load trong modal) | Lộ `mode` (fast/auto/accurate), `sample_fps`, `boundary_precision` ra modal — để default, chỉnh trong Studio |
| Panel "Vùng quét phụ đề": tab Upload = `<video>` local; tab URL = tải qua `source_cache` rồi `<video>` | Trích sẵn nhiều still ở bước analyze (filmstrip picker) |
| Endpoint `roi-preview` bọc `source_cache` (lookup → download+put → serve) | Tạo `storage/temp/{platform}_{id}_{quality}.mp4` + quy tắc đặt tên riêng |
| Thread `transcriptProvider` + `ocrLanguage` + `ocrRoi` qua `AutoTranscriptConfig` (router state) | `os.link` thủ công — `source_cache.materialize` đã có hardlink+copy fallback |
| Nhánh `visual_ocr` trong effect auto của `Studio.tsx` + nới khoá UX | Sweeper mới cho "project rác" — **không tạo project trước khi bấm [Thêm video]** |
| Tận dụng `source_cache` sẵn có làm cache tải-lại | Job purge `storage/media_cache/` (mối lo có sẵn, tách riêng — xem §9) |
| Unit test cho endpoint mới + FE build/typecheck | Đổi UI tool Transcript trong Studio |

---

## 3. Bối cảnh — cái gì ĐÃ có sẵn (không code lại)

| Hạ tầng | Vị trí | Vai trò trong feature này |
|---|---|---|
| **Visual OCR pipeline** | `app/nodes/visual_ocr/`, `app/compute_services/ocr/` | Chạy OCR thật — không đụng |
| **Studio op `whisper` nhận OCR options** | `app/services/studio_nodes.py`, `app/application/studio_operations.py` | `options: { provider:"visual_ocr", language, roi, mode, sample_fps, boundary_precision_ms }` đã hoạt động end-to-end |
| **FE OCR dispatch** | `Studio.tsx` → `startTranscript()` nhánh `visual_ocr` (≈ dòng 847–891) | Đã build sẵn payload đúng — chỉ cần gọi từ effect auto |
| **`source_cache.py`** | `app/pipeline/source_cache.py` | `make_cache_key(url, quality)` → `"youtube:ID@1080p"` / fallback `"url:<sha256>@1080p"`; `lookup()` / `put()` / `materialize()` (hardlink+copy fallback); lưu tại `storage/media_cache/{fs_key}/original.{ext}` + `meta.json`; gated `SOURCE_CACHE_ENABLED` (default true) |
| **Project URL download đã tự cache** | `app/pipeline/source.py` (`fetch()`, ≈ dòng 195–240) | `createProjectFromUrl` → tự `source_cache.lookup` → HIT thì `materialize` (không tải lại) |
| **Media access token** | `app/api/download/media.py` — `POST /{id}/media-access` (≈192), `GET /{id}/file?access_token=` (≈266), `_create_media_access_token` (≈92) | Mẫu để serve file cache cho `<video src>` |
| **`RoiOverlay`** | `frontend/src/components/ocr/RoiOverlay.tsx` | Overlay kéo/resize toạ độ 0–1 thuần — đặt trên `<video>` hoặc `<img>` đều được. Props: `roi`, `onChange`, `onReset` |
| **`RoiCanvas`** | `frontend/src/components/ocr/RoiCanvas.tsx` | Bắt 1 frame tĩnh client-side + `RoiOverlay`. Dùng cho fallback / tham khảo |
| **ROI utils / defaults** | `frontend/src/components/ocr/roiUtils.ts`, `frontend/src/features/studio/studioTranscriptDefaults.ts` | `DEFAULT_BOTTOM_BAND_ROI = {x:0.05, y:0.78, width:0.9, height:0.21}`, `normalizeRoi()`, `DEFAULT_OCR_LANGUAGE="zh-hans"`, `DEFAULT_OCR_MODE="fast"`, `DEFAULT_OCR_SAMPLE_FPS=2` |
| **Radiogroup provider pattern** | `frontend/src/features/studio/StudioInspector.tsx` (≈ dòng 121–152) | Mẫu UI Whisper/OCR để copy vào modal |
| **Modal đã tự tải video URL + progress bar** | `AddSourceModal.tsx` (≈ dòng 254–283): `createProjectFromUrl` → poll `getProject` → `downloadProgress` | Mẫu vòng poll + thanh tiến trình để tái dùng cho `roi-preview` |
| **Retention timer pattern** | `app/services/download/retention.py` — `start_download_retention_timer()` | Mẫu nếu sau này cần purge `media_cache` |

---

## 4. Kiến trúc luồng

### 4.1. UI trong modal (khối "Tự động tạo phụ đề")

```
┌─ ☑ Tự động tạo phụ đề ────────────────────────────────┐
│                                                        │
│  Nguồn phụ đề:  ( Whisper (giọng nói) ) ( OCR (phụ đề cháy) )   ← radiogroup
│                                                        │
│  ── provider = whisper ──                              │
│  Ngôn ngữ gốc:  [AppSelect — catalog transcriptLanguages]
│                                                        │
│  ── provider = visual_ocr ──                           │
│  Ngôn ngữ OCR:  [AppSelect — cùng catalog]             │
│  [ 🔲 Vùng quét phụ đề ]                               │
│     └─ chưa chọn → dùng dải đáy mặc định               │
│     └─ đã chọn   → "vùng: y 0.78 → 0.99   ✎ chỉnh lại" │
│                                                        │
│  Ngôn ngữ dịch / style / auto-dub  (GIỮ NGUYÊN)        │
└────────────────────────────────────────────────────────┘
```

- Default `whisper` — không đổi hành vi hiện tại.
- `mode` / `sample_fps` / `boundary_precision` **không hiển thị** ở v1 → default. Muốn chỉnh → vào Studio tool Transcript.
- ROI mặc định khi chưa mở panel = `DEFAULT_BOTTOM_BAND_ROI`.

### 4.2. Panel "Vùng quét phụ đề" — tab Upload (0 backend)

```
[bấm nút]
  → <video src={filePreviewUrl} controls />        (object URL từ File trong RAM — AddSourceModal.tsx ≈ dòng 86)
     + <RoiOverlay roi={ocrRoi} onChange={setOcrRoi} onReset={() => setOcrRoi(DEFAULT_BOTTOM_BAND_ROI)} />
  → người dùng tua tới cảnh có phụ đề rõ, kéo vẽ khung
  → [Xác nhận vùng này] → ocrRoi lưu vào state modal
```

Không tải, không chờ, không endpoint.

### 4.3. Panel "Vùng quét phụ đề" — tab URL (qua `source_cache`)

```
[bấm nút "Vùng quét phụ đề"]
  → POST /api/roi-preview/start { source_url, quality }
       BE: key   = source_cache.make_cache_key(url, quality)
           entry = source_cache.lookup(key)
           ├─ HIT  → task.status = "ready" ngay
           └─ MISS → spawn thread: downloader.download(url, quality, dest = temp_dir/roi-preview/{task_id}.*)
                                   với progress hook → source_cache.put(key, file, meta)
                                   → unlink file temp → task.status = "ready"
       BE trả { task_id }
  → FE poll GET /api/roi-preview/{task_id}
       → { status: "downloading", progress: 45 }      (tái dùng UI thanh tiến trình của modal)
       → { status: "ready", stream_token }
       → { status: "failed", error }
  → status ready:
       <video src="/api/roi-preview/{task_id}/file?token={stream_token}" controls />
         + <RoiOverlay ... />
  → [Xác nhận vùng này] → ocrRoi lưu vào state modal
```

### 4.4. Bấm [Thêm video]

```
onCreated(project, tab, autoConfig)      ← autoConfig giờ mang thêm 3 field OCR

tab = upload:  createProjectFromUpload(...)  (như hiện tại)
tab = url:     createProjectFromUrl({ source_url, quality })  (như hiện tại)
                 → app/pipeline/source.py fetch() → source_cache.lookup(key) → HIT (đã warm ở §4.3)
                   → materialize() hardlink từ media_cache → KHÔNG tải lại
navigate("/studio/:id", { state: autoConfig })   (cơ chế location.state hiện tại)
```

### 4.5. Bấm [Hủy] / đóng modal / đóng tab

- **Không có project nào được tạo trước [Thêm video]** → không có project rác.
- File `roi-preview` trung gian đã `unlink` ngay sau `source_cache.put`.
- Entry trong `media_cache` là cache dùng chung theo thiết kế — không gắn với lần thử này, không cần dọn.
- Chỉ rủi ro: process chết giữa lúc tải → file dở trong `temp_dir/roi-preview/` → dọn bằng startup-sweep nhỏ (xem Task B4).

### 4.6. Hand-off sang Studio

```
Studio.tsx  effect auto (≈ dòng 920), chỗ comment "UX lock" (≈ dòng 926):

if (!whisperOperation && !autoWhisperTriggered.current) {
  autoWhisperTriggered.current = true;

  if (autoConfig.transcriptProvider === "visual_ocr" && autoConfig.ocrRoi) {
    setTranscriptProvider("visual_ocr");
    setOcrLanguage(autoConfig.ocrLanguage ?? DEFAULT_OCR_LANGUAGE);
    setOcrRoi(normalizeRoi(autoConfig.ocrRoi));
    void startStudioOperation({
      node: "whisper",
      options: {
        provider: "visual_ocr",
        language: autoConfig.ocrLanguage ?? DEFAULT_OCR_LANGUAGE,
        roi: normalizeRoi(autoConfig.ocrRoi),
        mode: DEFAULT_OCR_MODE,
        sample_fps: DEFAULT_OCR_SAMPLE_FPS,
      },
    }).catch(() => {});
  } else {
    // ... nhánh Whisper hiện tại — GIỮ NGUYÊN
  }
  return;
}
// Sửa comment: "Auto-OCR chỉ khi user chủ động chọn OCR + có ROI từ modal."
```

Các bước sau (`translate` → `dub`) trong effect này key theo `whisperOperation?.status === "done"`, không phân biệt provider → OCR ghi kết quả vào cùng store segment (`sourceNode === "whisper"`, `Studio.tsx` ≈ dòng 787) → chuỗi auto dịch/lồng tiếng **chạy tiếp bình thường**.

---

## 5. Data contract

### 5.1. `AutoTranscriptConfig` — thêm 3 field (ở **cả 2** định nghĩa)

`frontend/src/components/projects/AddSourceModal.tsx` (≈ dòng 25) **và** `frontend/src/pages/Studio.tsx` (≈ dòng 79):

```ts
transcriptProvider?: 'whisper' | 'visual_ocr'   // default 'whisper'
ocrLanguage?: string                            // default DEFAULT_OCR_LANGUAGE
ocrRoi?: { x: number; y: number; width: number; height: number }   // normalized 0–1
```

`mode` / `sample_fps` / `boundary_precision_ms` **không** đưa vào config — Studio dùng default.

### 5.2. Studio operation payload (ĐÃ hỗ trợ — không sửa BE)

```ts
startStudioOperation({
  node: "whisper",
  options: {
    provider: "visual_ocr",
    language: string,
    roi: { x, y, width, height },
    mode: "fast",
    sample_fps: 2,
    // boundary_precision_ms?: number   // bỏ qua ở v1
  }
})
```

### 5.3. Endpoint mới `roi-preview`

| Method + path | Body / Query | Trả về |
|---|---|---|
| `POST /api/roi-preview/start` | `{ source_url: str, quality?: str }` | `{ task_id: str, status: "downloading" \| "ready" }` |
| `GET /api/roi-preview/{task_id}` | — | `{ status: "downloading" \| "ready" \| "failed", progress: int, stream_token?: str, error?: str }` |
| `GET /api/roi-preview/{task_id}/file` | `?token=<stream_token>` | Stream video (`Range` support), `Content-Type: video/*` |

- Auth: JWT user như các route khác; `stream_token` ngắn hạn (≈5 phút) chỉ cho `<video src>` (mirror `_create_media_access_token`).
- Progress: dict in-process `{ task_id: {status, progress, path, token, error} }` — không cần DB.
- `quality`: mặc định giống `pickDefaultQuality` phía FE (truyền xuống); nếu FE không gửi → BE tự chọn.

---

## 6. Kế hoạch triển khai (Tasks)

| Task | Layer | File can thiệp | Nội dung | Est. | Status |
|---|---|---|---|---|---|
| **B1** | BE | `app/api/roi_preview.py` (mới), `app/main.py` (mount router) | Route `roi-preview` start/poll. Bọc `source_cache`. Progress dict in-process. | 2.0h | ✅ done 2026-09-04 |
| **B2** | BE | `app/api/roi_preview.py`, `app/pipeline/downloader.py` (chỉ đọc/verify) | Nối `downloader.download()` với progress hook → cập nhật dict. Xác nhận signature hook. | 1.0h | ✅ done 2026-09-04 |
| **B3** | BE | `app/api/roi_preview.py` | `stream_token` ngắn hạn + endpoint `/file` stream có `Range`. Tái dùng logic token của `app/api/download/media.py`. | 1.0h | ✅ done 2026-09-04 |
| **B4** | BE | `app/api/roi_preview.py`, `app/main.py` startup | Startup-sweep `temp_dir/roi-preview/*` cũ hơn 1h (~10 dòng). Verify xem đã có temp-sweep chung chưa, có thì gắn vào. | 0.5h | ✅ done 2026-09-05 |
| **B5** | BE | `backend/tests/test_roi_preview.py` (mới) | Test: cache HIT trả ready ngay; MISS gọi downloader + `source_cache.put`; token sai → 403; task_id lạ → 404. | 1.0h | ✅ done 2026-09-04 (18 test, viết cùng B1–B3) |
| **F1** | FE | `AddSourceModal.tsx`, `Studio.tsx` | Thêm 3 field vào `AutoTranscriptConfig` (2 nơi). Nhánh `visual_ocr` trong effect auto của `Studio.tsx` + nới comment UX-lock. | 1.0h | ✅ done 2026-09-05 |
| **F2** | FE | `AddSourceModal.tsx` | Radiogroup Whisper/OCR (copy pattern `StudioInspector.tsx`). Select ngôn ngữ OCR (dùng lại `transcriptLanguages`, `DEFAULT_OCR_LANGUAGE`). State `transcriptProvider`, `ocrLanguage`, `ocrRoi`. Ghép vào object `autoConfig`. | 1.0h | ✅ done 2026-09-05 |
| **F3** | FE | `AddSourceModal.tsx`, `frontend/src/features/studio/RoiVideoPicker.tsx` (mới, nhỏ) | Panel "Vùng quét phụ đề" tab **Upload**: `<video src={filePreviewUrl} controls>` + `<RoiOverlay>`. Component `RoiVideoPicker` = `<video>` + `RoiOverlay` tái dùng cho cả 2 tab. | 1.5h | ✅ done 2026-09-05 |
| **F4** | FE | `AddSourceModal.tsx`, `frontend/src/api/roiPreview.ts` (mới) | Panel tab **URL**: gọi `POST /api/roi-preview/start`, poll `GET /api/roi-preview/{id}` (tái dùng UI `downloadProgress`), khi ready render `RoiVideoPicker` với `src` = endpoint `/file?token=`. | 2.0h | ✅ done 2026-09-05 |
| **F5** | FE | `frontend/src/i18n/locales/vi.json`, `en.json` | Key mới: nút "Vùng quét phụ đề", trạng thái tải, hint OCR, nút "Xác nhận vùng", reset. Provider/mode/ngôn ngữ đã có key. | 0.5h | ✅ done 2026-09-05 |
| **V** | — | — | `npm run build` (typecheck) + `pytest -q tests/test_roi_preview.py tests/test_studio_operations.py` + Manual QA (§7). | 0.5h |

**Tổng:** ~13h nếu tính rời; thực tế ~9–10h do nhiều phần chỉ ghép.

---

## 7. Task cards (checklist)

### Task B1 — Route `roi-preview` (start / poll) — ✅ DONE 2026-09-04
**Est:** 2.0h · **P0** · **Files:** `backend/app/api/roi_preview.py` (mới), `backend/app/main.py`, `backend/tests/test_roi_preview.py` (mới)

- [x] Tạo `APIRouter(prefix="/api/roi-preview")`, mount trong `app/main.py` (import + `include_router` sau `projects_api`)
- [x] Dataclass module-level `_Task` + `_TASKS: dict[str, _Task]` + `_LOCK` (status/progress/media_path/is_temp/error/created_at/cache_key/user_id)
- [x] `POST /start`: `key = source_cache.make_cache_key(source_url, quality)`; worker thread gọi `source_cache.lookup(key)`
  - [x] HIT → task `status:"ready"`, `media_path = entry.media_path`, `progress:100`
  - [x] MISS → task `status:"downloading"`, spawn `threading.Thread` daemon → `_download_source(url, 0, cookies_path, output_dir=temp_dir/roi-preview/{id}, quality, progress_hook)` → `source_cache.put` → unlink temp
- [x] `GET /{task_id}`: trả `{status, progress, stream_token?, error?}`; 404 nếu không có / khác user; `stream_token` chỉ cấp khi `ready`
- [x] Guard `SOURCE_CACHE_ENABLED` — tắt thì bỏ qua `lookup`/`put`, giữ file trong temp (`is_temp=True`), GC unlink khi task hết hạn (`_TASK_TTL_SECONDS = 15'`)
- [x] Bonus: `_find_reusable_task()` — click lặp cùng URL dùng lại task đang chạy/ready (chống double-download)
- [x] Bonus: `_create_stream_token` / `_verify_stream_token` (JWT ngắn hạn 5', purpose `roi_preview_stream`) — sẵn cho Task B3
- [x] Bonus: `_progress_setter()` hook yt-dlp → `task.progress` (0–98 khi tải, 99 khi finished) — Task B2 chỉ cần verify với download thật

**Done when:** URL đã có trong `media_cache` → `/start` + poll đầu tiên trả `status:"ready"`, KHÔNG gọi downloader. ✅

**Test:** `pytest -q tests/test_roi_preview.py` → **7 passed**
- `test_start_cache_hit_returns_ready_without_download` · `test_start_cache_miss_downloads_and_puts`
- `test_repeated_start_reuses_task` · `test_download_failure_sets_failed`
- `test_cache_disabled_skips_lookup_and_put` · `test_get_unknown_task_returns_404` · `test_unsupported_source_returns_400`

Regression: `tests/test_studio_operations.py` + `tests/test_studio_operations_api.py` → 60 passed.

---

### Task B2 — Nối downloader + progress — ✅ DONE 2026-09-04
**Est:** 1.0h · **P0** · **Files:** `backend/app/api/roi_preview.py`, `backend/tests/test_roi_preview.py`; đọc `backend/app/pipeline/downloader.py`

- [x] Xác nhận contract hook: `downloader.download(..., progress_hook=…)` append hook vào `base_opts["progress_hooks"]` — **yt-dlp native hook** (`downloader.py:210-213`). Hook nhận dict `{status, downloaded_bytes, total_bytes|total_bytes_estimate}`. `_progress_setter` của B1 đã đúng shape.
- [x] Thread worker: `_download_source(url, 0, cookies_path, output_dir = _ROI_PREVIEW_DIR/{task_id}, quality, progress_hook=_progress_setter(task_id))`
- [x] Hook cập nhật `task.progress`: `downloading` + total>0 → `1..98`; `finished` → `99`; ready sau `put` → `100`
- [x] `total_bytes` = None (HLS/live) → `_bump(step=2, cap=95)` cho bar bò tới, không đứng im ở 0
- [x] Tải xong (cache on) → `source_cache.put(key, downloaded, meta, url=url, platform=…)` → `shutil.rmtree(out_dir)` → `status:"ready"`, `media_path = entry.media_path`
- [x] `put` lỗi `OSError` → fallback giữ file temp (`is_temp=True`), vẫn `ready`
- [x] Lỗi tải → `status:"failed"`, `error = str(exc)`, KHÔNG raise ra ngoài thread + `shutil.rmtree(scratch)` dọn file dở
- [x] `_gc_tasks()` đổi sang `shutil.rmtree(_ROI_PREVIEW_DIR/{task_id})` — dọn cả subdir, không chỉ 1 file

**Done when:** URL chưa cache → poll thấy `progress` tăng → `ready`; file ở `media_cache/{fs_key}/original.*`; `temp_dir/roi-preview/{task_id}/` sạch (kể cả file `.part` sót). ✅ (verify E2E với download thật: để lại Manual QA §8 case 2)

**Test:** `pytest -q tests/test_roi_preview.py` → **11 passed** (7 B1 + 4 B2 mới)
- `test_progress_hook_maps_bytes_to_percent` (25→80→99) · `test_progress_crawls_when_size_unknown` (2,4,6,8)
- `test_scratch_dir_cleaned_after_success` (kể cả `.part`) · `test_scratch_dir_cleaned_after_failure`

Regression: `tests/test_studio_operations*.py` → 71 passed cùng file test.

---

### Task B3 — Stream token + endpoint `/file` — ✅ DONE 2026-09-04
**Est:** 1.0h · **P0** · **Files:** `backend/app/api/roi_preview.py`, `backend/tests/test_roi_preview.py`; tham chiếu `backend/app/api/download/media.py`

- [x] `_create_stream_token` / `_verify_stream_token` — JWT ngắn hạn 5' (`_STREAM_TOKEN_TTL_SECONDS`), purpose `roi_preview_stream`, bind `task_id`; `settings.jwt_secret` + `ALGORITHM` (copy pattern `_create_media_access_token`). Đã có từ B1, B3 dùng.
- [x] `GET /{task_id}/file?token=` — **không** `Depends(get_current_user)` (media element không gửi header). `_verify_stream_token(token, task_id)` → sai/hết hạn/khác task → **403**
- [x] Task phải tồn tại (không → 404), `status == "ready"` + `media_path` set (không → 409 `not_ready`)
- [x] `_safe_media_path()` — chỉ serve file dưới `source_cache_dir` hoặc `_ROI_PREVIEW_DIR` (path lấy từ `_TASKS`, không nhận từ client); ngoài phạm vi / mất file → 404 `file_missing`
- [x] `FileResponse(safe, media_type=guess or "video/mp4", content_disposition_type="inline")` — Starlette tự xử lý `Range` → 206 + `Accept-Ranges: bytes`

**Done when:** `<video src="/api/roi-preview/{id}/file?token=…">` phát + tua được (206 Range); token sai/hết hạn → 403. ✅

**Test:** `pytest -q tests/test_roi_preview.py` → **18 passed** (11 + 7 B3 mới)
- `test_file_streams_ready_video` · `test_file_supports_range_request` (206, `bytes=2-5`)
- `test_file_rejects_bad_token` (403) · `test_file_rejects_token_minted_for_other_task` (403)
- `test_file_404_when_task_gone` · `test_file_409_when_not_ready` · `test_file_rejects_path_outside_allowed_roots` (404 `file_missing`)

Regression: `test_studio_operations*.py` + `test_studio_api.py` → 91 passed cùng file.

---

### Task B4 — Dọn scratch `roi-preview` — ✅ DONE 2026-09-05
**Est:** 0.5h · **P1** · **Files:** `backend/app/api/roi_preview.py`, `backend/app/main.py`, `backend/tests/test_roi_preview.py`

- [x] Verify: `whisper-fetch` / `render-fetch` / `ocr-fetch` / `transcode-fetch` dùng `ensure_temp_dir`/`cleanup_temp_dir` (`app/nodes/visual_ocr/extractor/common.py`) — chỉ dọn **ngay sau khi dùng xong trong cùng job**, không phải sweep theo tuổi lúc khởi động. Không có cơ chế chung để gắn vào → viết mới, scoped riêng cho `roi-preview/`.
- [x] `cleanup_stale_scratch(older_than_seconds=3600)`: duyệt `_ROI_PREVIEW_DIR.iterdir()`, so `st_mtime` với cutoff, `rmtree`/`unlink` entry cũ hơn 1h. Không dùng thread — chạy 1 lần lúc boot.
- [x] Chỉ đụng `_ROI_PREVIEW_DIR` (`temp_dir/roi-preview/`) — không quét `media_cache`
- [x] Mount trong `app/main.py` `lifespan()`, ngay sau `start_download_retention_timer()`, bọc try/except như các startup hook khác (không chặn boot nếu lỗi)

**Done when:** Restart app → file dở > 1h trong `temp_dir/roi-preview/` bị xoá; file cache trong `media_cache` giữ nguyên. ✅

**Test:** `pytest -q tests/test_roi_preview.py` → **21 passed** (18 + 3 B4 mới)
- `test_cleanup_stale_scratch_removes_old_entries_only` — dir cũ 2h + file cũ 2h bị xoá, dir mới (chưa tới 1h) giữ nguyên
- `test_cleanup_stale_scratch_never_touches_media_cache` · `test_cleanup_stale_scratch_missing_dir_is_noop`

Regression: `test_studio_operations*.py` + `test_studio_api.py` + `test_download_dedupe.py` + `test_source_promote.py` → **135 passed** cùng file. Backend (B1–B5) hoàn tất.

---

### Task B5 — Unit test endpoint — ✅ DONE 2026-09-04 (viết cùng B1–B3)
**Est:** 1.0h · **P0** · **Files:** `backend/tests/test_roi_preview.py`

- [x] `test_start_cache_hit_returns_ready_without_download` — monkeypatch `source_cache.lookup` → entry → `ready`, downloader không chạy
- [x] `test_start_cache_miss_downloads_and_puts` — fake `_download_source` + spy `source_cache.put` → poll tới `ready`
- [x] `test_download_failure_sets_failed` — downloader raise → task `failed`, không 500
- [x] `test_file_rejects_bad_token` / `test_file_rejects_token_minted_for_other_task` → 403 · `test_file_404_when_task_gone` → 404
- [x] `test_cache_disabled_skips_lookup_and_put` · `test_repeated_start_reuses_task` · `test_unsupported_source_returns_400`
- [x] `test_progress_hook_maps_bytes_to_percent` · `test_progress_crawls_when_size_unknown` · scratch-dir cleanup (success/failure)
- [x] `test_file_streams_ready_video` · `test_file_supports_range_request` (206) · `test_file_409_when_not_ready` · `test_file_rejects_path_outside_allowed_roots`

**Done when:** `pytest -q tests/test_roi_preview.py` xanh 100%. ✅ **18 passed**

---

### Task F1 — `AutoTranscriptConfig` + hand-off Studio — ✅ DONE 2026-09-05
**Est:** 1.0h · **P0** · **Files:** `frontend/src/components/projects/AddSourceModal.tsx`, `frontend/src/pages/Studio.tsx`

- [x] Thêm `transcriptProvider?: StudioTranscriptProvider`, `ocrLanguage?: string`, `ocrRoi?: StudioNormalizedRoi` vào type `AutoTranscriptConfig` ở **cả 2** file (optional — modal chưa gán giá trị tới F2, object literal cũ vẫn compile)
- [x] `Studio.tsx` effect auto (dòng ~920): thêm nhánh `if (autoConfig.transcriptProvider === "visual_ocr" && autoConfig.ocrRoi) { … startStudioOperation({node:"whisper", options:{provider:"visual_ocr", language, roi, mode: DEFAULT_OCR_MODE, sample_fps: DEFAULT_OCR_SAMPLE_FPS}}) }` — dùng `normalizeRoi` + default `DEFAULT_OCR_LANGUAGE` khi thiếu `ocrLanguage`
- [x] Set state OCR (`setTranscriptProvider`, `setOcrLanguage`, `setOcrRoi`) trước khi dispatch để UI Studio khớp (tool Transcript hiện đúng tab OCR nếu user mở ra xem)
- [x] Nới comment "UX lock" → `// Auto-OCR only when the Add-video modal set an explicit provider + ROI.`
- [x] Verify nhánh translate/dub: đọc `whisperOperation?.status` — provider-agnostic, OCR dispatch cũng `node:"whisper"` (xem `sourceNode === "whisper"` dòng ~787) → chuỗi auto dịch/dub chạy tiếp không cần sửa

**Done when:** Set `location.state` thủ công với `transcriptProvider:"visual_ocr"` + `ocrRoi` → mở Studio → OCR tự chạy → dịch → dub, không bấm gì. *(Chưa test tay qua UI thật — cần app chạy; logic mirror đúng payload OCR đã test ở `startTranscript`.)*

**Verify:** `npm run build` (tsc -b + vite build) ✓ · `npx oxlint` trên 2 file đổi → chỉ 2 warning **có sẵn từ trước** (không liên quan, đã diff-check với `git stash`), không warning mới phát sinh.

---

### Task F2 — Radiogroup + ngôn ngữ OCR trong modal — ✅ DONE 2026-09-05
**Est:** 1.0h · **P0** · **Files:** `frontend/src/components/projects/AddSourceModal.tsx`

> **Đổi phạm vi so với plan:** nút "[Vùng quét phụ đề]" **dời sang Task F3** thay vì render ở đây. Lý do: nút này chưa có gì để mở (chưa có `RoiVideoPicker`) — render trước sẽ là nút chết hoặc phải bịa `roiPickerOpen` state không dùng vào đâu (`noUnusedLocals: true` trong tsconfig sẽ fail build nếu khai báo mà không đọc). F3 thêm state đó CÙNG lúc với panel nó mở — state và UI đi theo nhau, không tách rời.

- [x] State: `transcriptProvider` (`'whisper'|'visual_ocr'`, default `'whisper'`), `ocrLanguage` (default `DEFAULT_OCR_LANGUAGE`)
- [x] `ocrRoi` — **hằng số** `DEFAULT_BOTTOM_BAND_ROI` (chưa phải `useState`) vì chưa ai mutate nó ở F2; F3 sẽ nâng thành `useState` khi `RoiVideoPicker` cần `onChange`
- [x] Trong khối `autoTranscript`: `<fieldset role="radiogroup">` 2 nút Whisper/OCR — copy markup `StudioInspector.tsx:121-152` (`role="radio"`, `aria-checked`, cùng class pattern active/inactive)
- [x] 1 ô `AppSelect` dùng chung cho cả 2 provider (label/value/onChange đổi theo `transcriptProvider`) thay vì render 2 select riêng — ít code hơn, cùng catalog `transcriptLanguages` + `transcriptLanguageOptionText`
- [x] Object `autoConfig`: thêm `transcriptProvider` luôn; `ocrLanguage`/`ocrRoi` chỉ gắn khi `transcriptProvider === 'visual_ocr'` (spread có điều kiện)

**Done when:** Toggle OCR → select đổi label "Ngôn ngữ" + value sang `ocrLanguage`; `whisper` → UI như cũ. Build FE pass. ✅

**Verify:** `npm run build` (tsc -b + vite build) ✓ · `npx oxlint src/components/projects/AddSourceModal.tsx` → 0 warning.

---

### Task F3 — `RoiVideoPicker` + panel tab Upload — ✅ DONE 2026-09-05
**Est:** 1.5h · **P0** · **Files:** `frontend/src/features/studio/RoiVideoPicker.tsx` (mới), `frontend/src/components/projects/AddSourceModal.tsx`, `vi.json`/`en.json`

> **Nhận từ F2:** nút "[Vùng quét phụ đề]" + state `roiPickerOpen` (đi cùng panel nó mở). `ocrRoi` nâng từ hằng số (F2) lên `useState` vì `RoiVideoPicker.onChange` cần mutate nó.
>
> **Phát hiện khi build — vá luôn:** ROI mặc định là dải đáy (`y 0.78→0.99`), đúng chỗ thanh điều khiển gốc của `<video controls>` nằm. Nếu overlay luôn hiện, nó **chặn hết click vào nút play/tua** của trình duyệt (2 lớp `absolute inset-0` chồng nhau, overlay ở trên ăn hết pointer event). Đây là đúng vấn đề mà `BlurOverlay` trong Studio đã giải quyết — theo `tian-context/experience/blur.md` §3: overlay "Chỉ hiện khi ... đang pause". Áp dụng lại quy tắc đó cho `RoiVideoPicker`: `RoiOverlay` chỉ render khi `video.onPause` đã bắn (state `paused`, mặc định `true`); play thì overlay biến mất, controls gốc dùng bình thường; pause lại thì overlay quay lại để vẽ. Không phải scope-creep — không làm thì nút play/tua của video mặc định không bấm được.

- [x] `RoiVideoPicker.tsx`: props `{ src, roi, onChange, onConfirm, onCancel }`
  - [x] `<div className="relative mx-auto w-fit">` (không phải `w-full`) — để khung bao khít đúng kích thước video đã scale (video dọc 9:16 không bị vỡ layout modal), `<video className="block max-h-[45vh] w-auto max-w-full">` + `<RoiOverlay>` đè lên
  - [x] Overlay pause-gated (xem trên) — khác 1 dòng so với plan gốc (`{paused ? <RoiOverlay .../> : null}`), KHÔNG phải `absolute inset-0` cố định luôn hiện
  - [x] Nút "[Xác nhận vùng này]" (`t('projects.source.ocrRegionConfirm')`) → `onConfirm(normalizeRoi(roi))`; "[Huỷ]" (`t('common.cancel')`, key có sẵn) → `onCancel()`
  - [x] `RoiOverlay` (component có sẵn, không sửa) fill container theo % — không cần scale vì `roi` đã chuẩn 0–1
- [x] `ocrRoi`: `const` → `useState<StudioNormalizedRoi>(DEFAULT_BOTTOM_BAND_ROI)`
- [x] `roiPickerOpen` state + nút "[Vùng quét phụ đề]" — chỉ hiện khi `transcriptProvider === 'visual_ocr' && tab === 'upload' && filePreviewUrl` (tab URL chưa có gì để mở — đúng ranh giới F3/F4). Nút hiển thị tóm tắt `t('ocrRegionSummary', {top, bottom})` thay vì nhãn tĩnh
- [x] Modal: `{roiPickerOpen && filePreviewUrl ? <RoiVideoPicker .../> : null}` — panel inline trong content cuộn của modal, KHÔNG modal lồng modal
- [x] Xác nhận → `setOcrRoi(next)` + đóng panel; nút tóm tắt tự cập nhật %
- [x] i18n: thêm `ocrRegionButton/Summary/Hint/Confirm` vào `vi.json` + `en.json` (F5 sẽ rà lại wording, không để dangling key)

**Verify:** `npm run build` ✓ · `npx oxlint AddSourceModal.tsx RoiVideoPicker.tsx` → 0 warning.

> **Fix từ manual QA (2026-09-05), sau khi build xong tới F5:**
> 1. **Bỏ % khỏi nút "Vùng quét phụ đề"** — nút hiện "Vùng quét: 78% → 99% chiều cao khung hình", vừa thừa (đã có `<label>` cùng nội dung ngay trên) vừa không cần thiết theo yêu cầu người dùng. Xoá `<label>` trùng lặp (giữ 1 label ẩn `invisible` để canh hàng với 2 ô select cùng grid row), nút chỉ còn text tĩnh `ocrRegionButton`. Xoá key `ocrRegionSummary` (không còn dùng).
> 2. **Không kéo được thanh tua video khi mở panel ROI** — lỗi thiết kế ở bản gốc: overlay chỉ ẩn khi `video` đang **play** (`onPlay`/`onPause`), nhưng **kéo thanh tua lúc video đang pause không bắn sự kiện `play`** → overlay vẫn che thanh điều khiển gốc, không tua được ở đúng lúc cần tua nhất (đang pause để canh khung). Bỏ hẳn heuristic play/pause, thay bằng **toggle tường minh 2 trạng thái** (theo đúng đề xuất người dùng "phải có cái gì đó để bật tắt"): nút nổi góc trên-trái video — "Chỉnh vùng quét" (chưa bật, overlay ẩn, tua thoải mái) ↔ "Tua video" (đã bật, overlay hiện, kéo khung). Thêm key `ocrRegionEditToggleOn/Off`, cập nhật `ocrRegionHint` nhắc tới nút bấm.
>
> 3. **Nút "Vùng quét phụ đề" chiếm chỗ "Dịch sang"** — nút này được nhét làm phần tử thứ 2 trong `grid grid-cols-2` cùng hàng với 2 select ngôn ngữ. Ở chế độ OCR, thứ tự phần tử grid trở thành `[Ngôn ngữ OCR][nút ROI]` hàng 1, đẩy `[Dịch sang]` xuống hàng 2 một mình — đúng như ảnh chụp màn hình cho thấy. Sửa: đưa nút ra **khỏi grid**, làm 1 hàng full-width riêng ngay dưới grid 2 select (đúng vị trí panel `RoiVideoPicker` vẫn đang render) — `grid gap-3 sm:grid-cols-2` giờ chỉ còn đúng 2 phần tử gốc `[Ngôn ngữ gốc/OCR][Dịch sang]`, không đổi bố cục dù chọn Whisper hay OCR.
>
> 4. **"Xác nhận vùng này" không nên ẩn video/panel** — trước đó `onConfirm` vừa `setOcrRoi(next)` vừa `setRoiPickerOpen(false)`, đóng cả panel ngay sau khi bấm. Người dùng muốn thấy video + khung ROI **giữ nguyên** sau khi xác nhận để biết đang quét đúng vùng nào, không cần ẩn. Bỏ `setRoiPickerOpen(false)` khỏi cả 2 nhánh (Upload/URL); `onConfirm` giờ chỉ còn `setOcrRoi` (truyền thẳng setter, không cần bọc arrow function — `RoiOverlay` đã `normalizeRoi` mọi lần kéo nên giá trị đã chuẩn sẵn). Đóng panel vẫn làm được qua nút "Hủy" (không revert ROI đã xác nhận, chỉ ẩn panel).
>
> 5. **"Xác nhận" cần phản hồi đã lưu** — vì Confirm không còn đóng panel (mục 4), bấm xong không thấy gì đổi = trông như không hoạt động. Bản đầu dùng `setTimeout` tự ẩn sau 1.5s — người dùng phản hồi thêm: **giữ "Đã lưu" cho tới khi thực sự đổi vùng khác**, không tự hết hạn theo thời gian. Đổi sang **dirty-state**: lưu `lastConfirmed` (giá trị ROI lúc bấm xác nhận gần nhất); nút so `roi` hiện tại với `lastConfirmed` (so từng field x/y/width/height — cả hai đã qua `normalizeRoi` nên so trực tiếp an toàn, không lệch float) → khớp thì hiện "✓ Đã lưu" (màu `success`, `disabled`, không phải nút bấm nữa) → kéo/reset đổi ROI thì tự động lệch khỏi `lastConfirmed`, nút quay lại "Xác nhận vùng này" (primary, bấm được). Bỏ hẳn timer/`useEffect` cleanup của bản trước — thay state suy ra bằng so sánh, không cần side-effect nào.
>
> Verify lại: `npm run build` ✓ · `oxlint` 0 warning · script đối chiếu key i18n → tất cả resolve, `ocrRegionSummary` đã xoá sạch (không còn tham chiếu).

**Done when:** Tab Upload + OCR → mở panel thấy video local phát/tua được, kéo vẽ khung, xác nhận → ROI lưu.

---

### Task F4 — Panel tab URL (nối `roi-preview`) — ✅ DONE 2026-09-05
**Est:** 2.0h · **P0** · **Files:** `frontend/src/api/roiPreview.ts` (mới), `frontend/src/components/projects/AddSourceModal.tsx`

> **Khác plan gốc — không dùng `useEffect`/`setInterval`:** poll bằng vòng lặp async `while` có `guard` số nguyên tăng dần (`roiPollGuardRef`), giống hệt idiom while-loop-với-sleep mà `handleSubmit` của chính file này đã dùng cho tiến trình tải URL (dòng ~264-283). Lý do không dùng `useEffect` theo kiểu "key theo `taskId`": nếu người dùng đóng panel rồi mở lại và backend trả **cùng `task_id`** (do `_find_reusable_task` phía BE), effect sẽ không re-run vì dependency không đổi → poll bị kẹt. Guard tăng ở mỗi lần mở/thử lại giải quyết việc này gọn hơn.

- [x] `roiPreview.ts`: `startRoiPreview({sourceUrl, quality})`, `getRoiPreview(taskId)`, `roiPreviewFileUrl(taskId, token)` — mirror pattern `download.ts` (`apiRequest`, path trả về dùng thẳng làm `<video src>` như `downloadFilePath`)
- [x] Bấm "[Vùng quét phụ đề]" (tab URL, cần `analysis` đã có — cùng điều kiện với hiện nút): `handleOpenRoiPicker()` → `startRoiPreview({sourceUrl, quality: selectedQuality})` → `pollRoiPreview(taskId, guard)`
  - [x] poll 1s/lần → `urlRoiProgress` → hiển thị `t('ocrRegionPreparing', {progress})` + thanh progress bar (style giống `downloadProgress` có sẵn trong modal)
  - [x] `status === 'ready'` → render `RoiVideoPicker src={roiPreviewFileUrl(taskId, stream_token)}`
  - [x] `status === 'failed'` (kể cả lỗi network khi gọi `/start` hoặc poll) → hiện `urlRoiError` + nút **Thử lại** (gọi lại `handleOpenRoiPicker`) + **Hủy**
- [x] Xác nhận vùng → `setOcrRoi(next)`, đóng panel
- [x] [Thêm video] không đổi — vẫn `createProjectFromUrl` như cũ, `source.py` tự `lookup` → HIT (đã warm ở bước trên)
- [x] Đóng panel/thử lại → `roiPollGuardRef.current += 1` vô hiệu hoá poll đang chạy; KHÔNG gọi endpoint hủy nào (task cứ để backend GC theo TTL, đúng thiết kế "cache dùng chung")

**Done when:** Tab URL + OCR → bấm nút → progress bar → video thật hiện ra (native controls dùng được) → vẽ ROI → [Thêm video] vào Studio. *(Build+lint xanh; chưa kiểm bằng mắt log `source_cache` HIT qua browser thật — cần chạy app.)*

**Verify:** `npm run build` ✓ · `npx oxlint AddSourceModal.tsx roiPreview.ts` → 0 warning.

---

### Task F5 — i18n — ✅ DONE 2026-09-05
**Est:** 0.5h · **P1** · **Files:** `frontend/src/i18n/locales/vi.json`, `frontend/src/i18n/locales/en.json`

> Thêm key **ngay khi giới thiệu chuỗi mới** ở F2–F4 thay vì dồn lại cuối — CLAUDE.md cấm hardcode string hiển thị, không thể ship build trung gian với key thiếu. F5 giờ là: rà lại không sót key nào + reuse thay vì tạo trùng.

- [x] `projects.source.ocrRegionButton` — "Vùng quét phụ đề" / "Subtitle scan region"
- [x] `projects.source.ocrRegionSummary` — "Vùng quét: {{top}}% → {{bottom}}%..." (thay cho nhãn tĩnh, hiện % thật)
- [x] `projects.source.ocrRegionPreparing` — "Đang chuẩn bị video để chọn vùng ({{progress}}%)..."
- [x] `projects.source.ocrRegionConfirm` — "Xác nhận vùng này"
- [x] `projects.source.ocrRegionHint` — "Tua tới đoạn có phụ đề, tạm dừng rồi kéo khung..."
- [x] `projects.source.ocrRegionPreviewFailed` — dùng chung cho cả state lỗi hiển thị lẫn fallback lỗi network (không tách `ocrRegionReset`/`ocrRegionFailed` riêng — xem dưới)
- [x] **Không** tạo `ocrRegionReset` mới — `RoiVideoPicker` reuse `studio.transcript.resetRoi` ("Đặt lại ROI") đã có sẵn cho nút reset tường minh (double-click trên `RoiOverlay` vẫn reset được nhưng không có gợi ý — nút tường minh cần cho modal ít dùng, không phải power-user panel)
- [x] Reuse đã xác nhận: `studio.transcript.provider/providerWhisper/providerOcr/ocrLanguage`, `common.cancel`, `common.retry`

**Done when:** Không còn chuỗi hardcode; đổi ngôn ngữ app → text đúng. ✅ Verify bằng script đối chiếu mọi `t('...')` trong 2 file đổi (`AddSourceModal.tsx`, `RoiVideoPicker.tsx`) với `vi.json`/`en.json` — toàn bộ key mới resolve ở cả 2 ngôn ngữ.

---

## 8. Verification Plan

### Automated
```bash
cd backend && ./.venv/Scripts/python.exe -m pytest -q tests/test_roi_preview.py tests/test_studio_operations.py
cd ../frontend && npm run build
```

### Manual QA
1. **Upload + OCR**: chọn file → tick auto phụ đề → OCR → [Vùng quét phụ đề] → video local phát ngay (0s chờ) → tua → vẽ khung → [Thêm video] → Studio tự chạy OCR→dịch→dub, không bấm gì.
2. **URL + OCR (cache MISS)**: dán link mới → analyze → OCR → [Vùng quét phụ đề] → thấy progress bar tải → video hiện → vẽ khung → [Thêm video] → Studio auto-chain. Log BE: `source_cache put key=...`.
3. **URL + OCR (cache HIT)**: dán lại chính link đó → [Vùng quét phụ đề] → video hiện **ngay, không progress bar**. Log BE: `source cache ... hit` / không gọi downloader.
4. **Huỷ giữa chừng**: bấm [Vùng quét phụ đề] (URL) → đợi tải 50% → đóng modal → không có project nào tạo ra; `storage/projects/` không thêm; file dở trong `temp_dir/roi-preview/` bị startup-sweep dọn.
5. **Whisper vẫn nguyên**: chọn Whisper → luồng y hệt trước.
6. **[Thêm video] không tải lại**: ở case 2, đo thời gian từ [Thêm video] → Studio: phải nhanh (materialize hardlink), không có thanh "đang tải nguồn".

---

## 9. Rủi ro / Cần xác nhận

| # | Vấn đề | Xử lý |
|---|---|---|
| 1 | `storage/media_cache/` có job purge chưa? Nếu chưa → phình vô hạn | **Mối lo có sẵn** (`source.py` đã ghi vào đó từ trước), không do feature này. Tách issue riêng: mirror `retention.py` cho `media_cache` theo dung lượng/tuổi. |
| 2 | `downloader.download()` có progress hook không, signature thế nào | Task B2 phải verify trước. Nếu không có hook → fallback: poll kích thước file đích / chấp nhận progress thô (indeterminate spinner). |
| 3 | `extract_platform_video_id` trả `None` với short-link (vm.tiktok, v.douyin, fb.watch) | `make_cache_key` fallback `url:<sha256>`. 2 URL khác nhau của cùng video → 2 entry cache. Chấp nhận ở v1. |
| 4 | Nhánh `translate`/`dub` auto trong `Studio.tsx` có đọc đúng segment OCR không | Verify ở Task F1: OCR dispatch dùng `node:"whisper"` nên `whisperOperation` được set, segment về `sourceNode === "whisper"`. Nếu lệch → thêm map nhỏ. |
| 5 | Đổi `quality` sau khi đã tải roi-preview | Cache key có `@{quality}`. Nếu user đổi quality ở modal sau khi vẽ ROI → [Thêm video] có thể MISS cache → tải lại ở bước tạo project (không sai, chỉ chậm). Chấp nhận, hoặc khoá selector quality sau khi mở panel ROI. |
| 6 | `<video>` cross-origin ở tab URL | Không vấn đề — `src` trỏ về endpoint nội bộ `/api/roi-preview/{id}/file` (same-origin), không phải URL nền tảng. |
| 7 | Video dọc/ngang, letterbox trong `<video>` | `RoiOverlay` phủ đúng khung `<video>` element; toạ độ 0–1 theo khung video, không theo viền đen. Giống cách Studio đang làm. |

---

## 10. Thứ tự triển khai

1. **B1 + B2 + B3** — endpoint `roi-preview` chạy được (test bằng curl + 1 URL thật).
2. **B5** — test đỏ→xanh cho endpoint.
3. **F1** — contract + hand-off Studio (test bằng `location.state` thủ công, chưa cần UI modal).
4. **F2** — radiogroup + ngôn ngữ OCR.
5. **F3** — `RoiVideoPicker` + tab Upload (không phụ thuộc BE).
6. **F4** — tab URL nối endpoint.
7. **B4** — startup-sweep scratch.
8. **F5** — i18n.
9. **V** — build + pytest + Manual QA §7.

---

## 11. Không làm (đã thống nhất qua thảo luận)

- ❌ Tải video ở bước **analyze** — chỉ tải khi bấm "[Vùng quét phụ đề]" (URL) hoặc [Thêm video].
- ❌ `storage/temp/{platform}_{id}_{quality}.mp4` + quy tắc đặt tên riêng — `source_cache` đã làm việc này.
- ❌ `os.link` thủ công + fallback tự viết — `source_cache.materialize` / `hardlink_or_copy` đã có.
- ❌ Tạo project sớm rồi xoá khi Huỷ → **không tạo project trước [Thêm video]**.
- ❌ Sweeper "project rác > 24h" — không còn project rác để dọn.
- ❌ Lộ `mode` / `sample_fps` / `boundary_precision` ra modal — default, chỉnh trong Studio.
- ❌ Đụng `source_cache.py`, `source.py`, `createProjectFromUrl`, schema Studio operation — đã nhận `provider`/`roi`/`mode` sẵn.
