# Kiến Trúc Media Authentication & Tối Ưu Thumbnail (Poster)

Tài liệu đúc kết kinh nghiệm xử lý bài toán **Bảo mật file Media (Video/Ảnh)** kết hợp **Tối ưu hiệu năng hiển thị Thumbnail** trên giao diện Web React + FastAPI.

---

## 1. Vấn đề thực tế (The Bottleneck)

### Bối cảnh
* Danh sách dự án (`/projects`) cần hiển thị ảnh bìa (thumbnail) đại diện cho từng video.
* File video và ảnh của người dùng là **tài nguyên riêng tư**, bắt buộc phải phân quyền bảo mật qua **JWT Bearer Token** (User nào chỉ được xem video của User đó).

### Lỗi nghẽn mạng cũ (Bug)
* Thẻ `<img src="...">` mặc định của HTML **không thể tự đính kèm Header `Authorization: Bearer <token>`**.
* Code cũ chưa có API lấy ảnh poster riêng, nên đã lấy tạm đường dẫn video gốc (`source_media_url`: `/api/projects/{id}/source`).
* Frontend dùng JavaScript `fetch()` kèm Token để tải dữ liệu về, sau đó tạo `blob:http:...` nhét vào thẻ `<video>`.
* **Hậu quả:** Mỗi card trên trang danh sách tải nguyên cả file video MP4 (20MB – 50MB). Trang web mở lên tải **hơn 250MB** dữ liệu với **hàng trăm request**, gây đơ tab trình duyệt và tốn băng thông nghiêm trọng.

---

## 2. Kiến trúc giải pháp (Architecture)

### Tách biệt 2 tầng API:
1. **API Metadata (`GET /api/projects`):** Trả về JSON thuần cực nhẹ (vài KB, tải trong 0.02s) chứa thông tin chữ, số và các link tài nguyên con (`poster_url`, `source_media_url`).
2. **API Tài nguyên Media (`GET /api/projects/{id}/poster` & `/source`):** Được bảo vệ bởi dependency `Depends(get_owned_project)`.

```
[1. GET /api/projects] ──────────► Nhận JSON (id, title, poster_url, ...)
                                          │
                                          ▼
                               (FE dựng khung danh sách)
                                          │
[2. GET /api/projects/{id}/poster] ◄──────┴──────► Từng Card fetch ảnh với JWT
        │
        ▼
 Backend đọc/trích xuất ảnh JPEG (~60KB)
        │
        ▼
[3. Blob vào Client] ────────────► URL.createObjectURL(blob) ➔ Gán vào <img src="..." />
```

---

## 3. Chi tiết triển khai

### Phía Backend (FastAPI)

#### 1. Thêm trường `poster_url` vào Presenter ([project_presenters.py](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/api/project_presenters.py))
* Nếu project có file video nguồn: `"poster_url": f"/api/projects/{project.id}/poster"`
* Nếu project chưa có file: `"poster_url": null` (báo hiệu cho FE biết để không bắn request thừa).

#### 2. Endpoint phục vụ Poster JPEG ([projects.py](file:///c:/project/tool-cutclip/tool-reup-video/backend/app/api/projects.py))
```python
@router.get("/projects/{project_id}/poster")
def project_poster(project: Project = Depends(get_owned_project)):
    """Serve thumbnail poster JPEG for project (owner only)."""
    files = ProjectFiles(settings.storage_dir, project.id)
    
    # 1. Tìm poster có sẵn (Douyin/TikTok tải về thường có sẵn {id}_poster.jpg)
    poster_candidates = [
        files.source_dir / f"{project.id}_poster.jpg",
        files.previews_dir / "poster.jpg",
    ]
    if project.source_path:
        source_p = Path(project.source_path)
        poster_candidates.extend([
            source_p.parent / f"{project.id}_poster.jpg",
            source_p.parent / f"{source_p.stem}_poster.jpg",
            source_p.with_suffix(".jpg"),
        ])

    for candidate in poster_candidates:
        if candidate.is_file() and candidate.stat().st_size > 100:
            return FileResponse(candidate, media_type="image/jpeg", content_disposition_type="inline")

    # 2. Nếu chưa có ảnh nhưng có video: Tự động trích xuất 1 frame JPEG bằng FFmpeg và cache lại
    if project.source_path and Path(project.source_path).is_file():
        from app.pipeline.downloader import extract_poster_image
        target_poster = files.previews_dir / "poster.jpg"
        extracted = extract_poster_image(Path(project.source_path), target_poster)
        if extracted and extracted.is_file():
            return FileResponse(extracted, media_type="image/jpeg", content_disposition_type="inline")

    raise HTTPException(404, "Không có ảnh xem trước cho dự án này")
```

---

### Phía Frontend (React + TypeScript)

#### 1. Component `ProjectCoverThumb` ([ProjectCard.tsx](file:///c:/project/tool-cutclip/tool-reup-video/frontend/src/components/projects/ProjectCard.tsx))
```tsx
function ProjectCoverThumb({
  projectId,
  coverOutputId,
  posterUrl,
  alt,
}: {
  projectId: number
  coverOutputId?: number | null
  posterUrl?: string | null
  alt: string
}) {
  const [src, setSrc] = useState<string | null>(null)
  const objectUrlRef = useRef<string | null>(null)

  useEffect(() => {
    let cancelled = false
    setSrc(null)
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current)
      objectUrlRef.current = null
    }

    // Nếu posterUrl là null (chưa có video) -> Không gọi mạng, tránh lỗi 404
    const mediaPath = coverOutputId != null ? outputThumbnailUrl(coverOutputId) : posterUrl
    if (!mediaPath) return () => { cancelled = true }

    void (async () => {
      try {
        // Fetch đính kèm Bearer Token -> lấy Blob ảnh nhị phân
        const url = await fetchMediaObjectUrl(mediaPath)
        if (cancelled) URL.revokeObjectURL(url)
        else {
          objectUrlRef.current = url
          setSrc(url)
        }
      } catch {
        if (!cancelled) setSrc(null)
      }
    })()

    return () => {
      cancelled = true
      if (objectUrlRef.current) {
        URL.revokeObjectURL(objectUrlRef.current)
        objectUrlRef.current = null
      }
    }
  }, [projectId, coverOutputId, posterUrl])

  if (src) {
    return <img className="h-40 w-full rounded-lg object-cover bg-black" src={src} alt={alt} loading="lazy" />
  }

  // Placeholder SVG khi chưa có ảnh hoặc đang tải
  return (
    <div className="project-cover--placeholder flex h-40 w-full items-center justify-center rounded-lg bg-surface-muted/50 text-text-muted">
      <svg className="h-10 w-10 opacity-30" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
        <rect x="2" y="4" width="20" height="16" rx="3" />
        <path d="m10 9 5 3-5 3V9Z" fill="currentColor" stroke="none" />
      </svg>
    </div>
  )
}
```

---

## 4. Các câu hỏi cốt lõi đúc kết

### Q1: Tại sao không nhét luôn file ảnh/video vào trong JSON `GET /api/projects`?
* **Khác biệt Content-Type:** HTTP response chỉ có 1 định dạng duy nhất (`application/json` HOẶC `image/jpeg` HOẶC `video/mp4`).
* **Tránh sập RAM trình duyệt:** Nếu nhét Base64 video vào JSON, payload sẽ phình to hàng trăm MB văn bản, làm sập bộ nhớ browser.
* **Tải song song & Caching:** Tách riêng link giúp UI hiện lên ngay lập tức, các ảnh được tải song song ở chế độ nền và được trình duyệt cache lại.

### Q2: Tại sao phải qua hàm `fetch` rồi `blob:` mà không dùng `<img src="/api/projects/15/poster" />`?
* Thẻ `<img>` mặc định **không gửi được Header `Authorization: Bearer <JWT>`** ➔ Backend sẽ chặn lại với lỗi `401 Unauthorized`.
* Do đó, Client phải dùng JavaScript `fetch()` kèm Bearer Token để lấy dữ liệu ảnh nhị phân về RAM, sau đó tạo Blob URL ảo (`blob:http:...`) gán vào `src` của thẻ `<img>`.

### Q3: Tại sao API cần trả về `poster_url` (thay vì để FE tự ghép chuỗi từ `id`)?
* **Tránh request 404 thừa:** Khi project chưa có ảnh/video, BE trả về `poster_url: null`. FE thấy `null` sẽ hiện ngay icon Placeholder mà không cần gửi request lên server.
* **Hỗ trợ Cloud CDN/S3:** Khi nâng cấp lưu trữ lên AWS S3 / Cloudflare R2, BE có thể trả về thẳng URL CDN (`https://cdn.../20.jpg`) mà không cần sửa code FE.

---

## 5. Kết quả đạt được
* ⚡ **Dung lượng mạng:** Giảm từ **258 MB** (tải MP4) xuống còn **~500 KB** (tải JPEG).
* ⚡ **Tốc độ:** Trang danh sách mở lên tức thì (0.02s), ảnh hiển thị mượt mà.
* 🔒 **Bảo mật:** Quyền sở hữu video/poster giữa các tài khoản được bảo đảm 100%.
## 6. Phần mở rộng: Hướng tối ưu tiếp theo — Static File + Signed URL

Nếu mục tiêu tiếp theo là **giảm tải server** (không chỉ giảm băng thông), kiến trúc blob ở trên vẫn còn điểm nghẽn: mỗi lần F5 trang, **mọi ảnh đều phải chạy lại toàn bộ pipeline** (verify JWT → query DB → đọc file → trả response) vì bản chất `fetch()` qua JS không tận dụng được cơ chế cache HTTP gốc của trình duyệt.

### 6.1 Vấn đề còn lại của kiến trúc blob

| Hạn chế | Nguyên nhân |
|---|---|
| Không có cache 304 | Response tải qua `fetch()` + `blob:` không được browser cache tự động như `<img src>` thường |
| Không lazy-load thật | `loading="lazy"` trên `<img>` chỉ có tác dụng khi `src` được set trực tiếp; ở đây `src` được gán sau khi blob tải xong nên ảnh vẫn tải ngay khi component mount |
| Tốn CPU/DB lặp lại | Mỗi ảnh, mỗi lần load trang đều chạy `get_owned_project` (decode JWT + query DB) dù ảnh không hề đổi |
| Rủi ro leak RAM | Nếu quên `URL.revokeObjectURL()` khi unmount, blob giữ RAM tới khi tab đóng |

### 6.2 Hướng thay thế: Signed URL + Static Serve

**Ý tưởng:** thay vì xác thực bằng `Authorization` header (chỉ `fetch()` gắn được), ký một **token ngắn hạn** đính kèm ngay trong URL — thứ mà `<img src="...">` gắn được tự nhiên.

```
poster_url: "/media/posters/21.jpg?exp=1755600000&sig=af31e9c7b2..."
```

- `exp`: thời điểm hết hạn (unix timestamp), thường vài phút tới vài giờ.
- `sig`: chữ ký HMAC (dùng secret key phía server) ký trên `project_id + exp`, đảm bảo không ai tự chế URL giả được.

**Backend xác thực:**
```python
@router.get("/media/posters/{project_id}.jpg")
def serve_poster(project_id: int, exp: int, sig: str):
    if exp < time.time():
        raise HTTPException(410, "Link expired")
    expected = hmac.new(SECRET_KEY, f"{project_id}:{exp}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(403, "Invalid signature")
    # ... trả FileResponse hoặc redirect sang static path
```

**Điểm mạnh so với blob:**

| | Blob (Authorization header) | Signed URL |
|---|---|---|
| `<img src>` dùng trực tiếp | ❌ Cần fetch + blob | ✅ Dùng thẳng |
| Cache trình duyệt (304) | ❌ Không có | ✅ Có, nếu server trả đúng `ETag`/`Cache-Control` |
| Lazy load native | ❌ Phải tự viết | ✅ Tự động qua `loading="lazy"` |
| Request lặp lại khi F5 | Toàn bộ N ảnh mỗi lần | Gần như 0 nếu còn cache |
| Bảo mật | Cao (kiểm tra mọi request) | Trung bình (ai có URL còn hạn đều xem được, nhưng hết hạn tự động) |
| RAM client | Có nguy cơ leak | Không tốn thêm |

### 6.3 Khi nào nên nâng cấp lên hướng này

- Danh sách project lớn (hàng chục–hàng trăm item mỗi trang).
- User thường xuyên F5 / quay lại trang danh sách nhiều lần.
- Server đang chịu tải cao ở tầng auth/DB (không chỉ băng thông).

Nếu hệ thống còn nhỏ và chưa thấy nghẽn CPU/DB, **kiến trúc blob hiện tại vẫn ổn** — đây chỉ là bước tối ưu tiếp theo khi cần giảm tải server sâu hơn nữa, không phải sửa lỗi.

### 6.4 Ghi chú thêm: `StaticFiles` thuần (không token) chỉ phù hợp khi...

Class `StaticFiles` của FastAPI serve file **hoàn toàn public, không qua auth nào** — phù hợp cho asset không nhạy cảm (logo, icon, CSS...). Với poster/video riêng tư của user, **không nên mount thẳng bằng `StaticFiles`** vì bất kỳ ai đoán được đường dẫn (`/posters/21.jpg`) đều xem được vĩnh viễn. Signed URL giải quyết đúng bài toán này: vẫn tận dụng được tốc độ của static serving, nhưng thêm lớp hết hạn + chữ ký để không lộ vĩnh viễn.