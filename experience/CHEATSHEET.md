# ClipFlow / Studio — Cheatsheet

Đọc 1 buổi. Toàn bảng. Chi tiết dài nằm ở `blur.md`, `media_auth_and_thumbnails.md`, `i18n.md`, `Logo/plan.md`, `tech/architect.md`.

---

## 1. App làm gì

| Luồng | Input | Việc | Output |
|---|---|---|---|
| Highlight | URL / file | Whisper → LLM chọn đoạn hay → duyệt → render 9:16 | MP4 clip |
| Localize | URL / file | Dịch + (phụ đề / TTS / Demucs) → duyệt → render | MP4 giữ hình, đổi lời |
| Studio | Project đã có video nguồn | Sửa transcript / dịch / sub / dub / blur / logo rồi export | `full_output.mp4` |

Human-in-the-loop: AI đề xuất, người duyệt, rồi mới encode. Không xóa watermark / spoof DRM.

---

## 2. Ai nói với ai

```
React SPA  --JWT/JSON-->  FastAPI (/api/*)
                              │
              ┌───────────────┼────────────────┐
           SQLite          Thread workers     Pipeline
           app.db          (hàng đợi nền)     yt-dlp, Whisper, LLM,
                                              Edge/ElevenLabs, Demucs, ffmpeg
```

| Tầng | Path | Việc |
|---|---|---|
| API | `backend/app/api/` | HTTP. Studio: `projects_studio.py` |
| Application | `backend/app/application/` | Use-case. Studio: `studio_document.py`, `studio_operations.py` |
| Services / nodes | `backend/app/services/` | Gói 1 bước: `studio_nodes.py` |
| Pipeline | `backend/app/pipeline/` | Máy thật: `editor.py`, whisper, translator, tts |
| SPA | `frontend/src/pages/Studio.tsx` + `features/studio/` | State + player + panel |

Không Celery/Redis. ~~Queue = `queue.Queue` + thread~~ (kiến trúc cũ, nay ở `legacy_jobs/`). Hiện tại: Main (PostgreSQL) dispatch job qua **RabbitMQ** cho compute worker; worker báo event về `reup.job.events`; FE polling tiến độ. Crash → job `queued` quá hạn được republish. Xem `experience/microservices/`.

---

## 3. Máy trong pipeline

| Máy | File / lib | Việc |
|---|---|---|
| yt-dlp + cookie / PO token | `downloader.py`, pot-provider `:4416` | Tải Douyin/TikTok/YT |
| TLS impersonate | `curl_cffi` + `yt_impersonate` | Giả Chrome TLS, tránh 403 |
| ffmpeg | `editor.py` | Scale, blur, logo, ASS, mix audio, MP4 |
| Whisper | `whisper_cli` subprocess | Bóc lời + timestamp (kill được) |
| Visual OCR | VSE / Tesseract | Chữ trên hình (thay/ besides STT) |
| LLM | `.env` `LLM_BASE_URL` | Highlight, dịch, rewrite |
| Edge TTS / ElevenLabs | `tts_providers/` | Lồng tiếng. Cache MD5 text+voice+rate… |
| Demucs | `run_separate` | `vocals.wav` + `no_vocals.wav` |

---

## 4. Studio operations (1 node = 1 job)

| Node | Cần trước | Artifact |
|---|---|---|
| `whisper` | source video | `transcript.json` / `transcript_output.json` |
| `translate` | whisper | `translate.json` |
| `tts` | whisper hoặc translate | `tts_manifest.json` + `segments/*.wav` |
| `separate` | source | `vocals.wav`, `no_vocals.wav` |
| `subtitle` | snapshot ASS từ FE | `*.ass` |
| `render` | subtitle (+ optional tts + separate) | `full_output.mp4` |

Render **không** nhận `blur_regions` / `logo_regions` trong options. Worker đọc file SoT. Gửi key lạ → 422.

---

## 5. SoT trên đĩa (`storage/projects/{id}/studio/`)

| File | Ai viết | Render đọc? |
|---|---|---|
| `transcript.json` | whisper / PATCH | Không (chỉ soạn) |
| `translate.json` | translate / PATCH | Không |
| `tts_manifest.json` | tts + PATCH dub | Có (timing + `voice`/`provider`) |
| `blur.json` | PATCH blur | Có |
| `logo.json` | PATCH logo | Có |
| `assets/*` | `POST .../logo-image` | Có (file ảnh logo) |
| `op_*/` | từng operation | Artifact từng lần chạy |

Cùng pattern: **file riêng**, không nhét blob lớn vào `document_json` DB.

---

## 6. Dirty / debounce / flush (mọi layer Studio)

| | Ý nghĩa |
|---|---|
| `dirty = false` | Màn hình = file đã lưu |
| `dirty = true` | User vừa sửa, chưa PATCH |
| `*DirtyRef` (useRef) | Chặn poll `getStudioDocument` đè nét đang kéo |
| Debounce 3s | Tự PATCH khi ngừng thao tác |
| `flushX()` trước Export | Ghi ngay, không chờ 3s |

Áp dụng: blur, logo, dub, subtitle style.

---

## 7. Tọa độ overlay (Blur + Logo)

Mọi `x,y,width,height` = **% khung `0–1`**, gốc trên-trái. Không lưu px player.

| Chỗ | Công thức |
|---|---|
| Preview | `left: x*100%` trên **ô video đã fit** |
| FFmpeg crop | `iw*x`, `ih*y`, `iw*w`, `ih*h` |
| FFmpeg overlay | `x=W*x:y=H*y` — **W/H viết hoa**. `iw` trên overlay → crash |

Cùng % → player 520px và file 1920px **cùng chỗ**.

| Đại lượng | Tham chiếu 1080p |
|---|---|
| `blurStrength` | `sigma / blurPx = strength × (height / 1080)` + đen 25% |
| Logo `fontSize` / `strokeWidth` | `px = value × (height / 1080)` |
| Logo ảnh `scale` | rộng = `frameWidth × scale` |

---

## 8. Layer trên player / thứ tự encode

| Z | Layer | Encode |
|---|---|---|
| 0 | `<video>` | Input `[0:v]` |
| 5 | Blur kính mờ | `split → crop → gblur → drawbox → overlay` |
| 10 | Phụ đề Studio | `ass=` (sau blur) |
| 15 | Logo preview | Pillow PNG (chữ) hoặc ảnh → `scale → aa → overlay` |
| 20 | Handle kéo (pause + đúng tab) | Không encode |

---

## 9. FFmpeg — đừng lặp lại

| Sai | Đúng |
|---|---|
| `overlay=x=iw*…` | `overlay=x=W*…` |
| `boxblur=31:2` trên vùng mỏng | `gblur=sigma=…` |
| Dùng pad `[v]` 2 lần | `split=2` |
| Strength thô trên 1920p | Scale `height/1080` |
| Render ngay sau khi kéo | `flushBlur` / `flushLogo` |
| `drawtext` FFmpeg cho tiếng Việt | Pillow → PNG rồi overlay |

---

## 10. Audio Studio (khi đã Dub)

| Player | Render |
|---|---|
| Mute video gốc | Không map audio nguồn nếu có stem |
| `no_vocals` × bgm, `vocals` × vocals | Cùng 2 file Demucs |
| Clip TTS × voice, `playbackRate = speedRatio` | `run_build_custom_voiceover` + `amix` |

Cache TTS: MD5(`lang-text-voice-rate-volume-pitch-engine`) → `tts-raw-cache-v1/{provider}/`.  
Manifest nhớ `voice` + `provider` để mở lại Studio sáng đúng dropdown.

---

## 11. Phụ đề (nhanh)

| | Preview | Export ASS |
|---|---|---|
| Neo dọc | `translateY(-50%)` | `\an4/5/6` (hàng giữa) |
| Vị trí | `%` hộp 640px | `\pos(% × PlayRes)`, PlayResY=1920 |
| Cỡ | `fontSize` px trên 640 | `fontSize × 3` |
| Text đang hiện | **Luôn bản dịch** nếu có | Theo nguồn đã chọn (gốc / dịch) |
| Font custom | `@font-face` | Không `fontsdir` → có thể fallback |

---

## 12. File mở khi sửa

| Việc | Mở |
|---|---|
| Filter encode | `backend/app/pipeline/editor.py` |
| Job Studio | `application/studio_operations.py` |
| Đọc/ghi SoT | `application/studio_document.py` |
| Schema | `models/schemas.py` |
| Player | `StudioVideoPlayer.tsx` |
| Dirty/flush | `StudioContext.tsx` |
| Blur UI | `BlurOverlay.tsx`, `StudioBlurPanel.tsx`, `studioBlur.ts` |
| Logo UI | `LogoOverlay.tsx`, `StudioLogoPanel.tsx`, `studioLogo.ts` |
| ASS | `studioAssBuilder.ts` |

---

## 13. QA 5 phút trước merge overlay

1. Kéo box / logo → Export **ngay** (flush).
2. `%` chỗ: preview vs frame export cùng timestamp.
3. Strength 15 trên video 1080×1920: mờ + kính (blur) / cỡ chữ (logo) gần player.
4. Render không Dub vẫn chạy (không đòi `voice_operation_id`).
5. Tab khác + Play: handle biến, layer vẫn hiện.
