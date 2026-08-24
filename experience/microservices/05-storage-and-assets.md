# 05. Chiến lược Lưu trữ Media & Assets (Storage Strategy)

Trong một hệ thống xử lý video phân tán, việc truyền tải và lưu trữ các file media dung lượng lớn (từ 50MB đến 4GB) là một bài toán hóc búa.

Nếu thiết kế sai (ví dụ: nhét file video vào Message Queue hay Database Blob), hệ thống sẽ bị sập vì nghẽn mạng và tràn bộ nhớ.

Bài viết này trình bày chiến lược lưu trữ 2 chế độ (`local` vs `s3`) và cơ chế bảo mật **Signed URLs** trong ClipFlow AI.

---

## 1. Hai chế độ lưu trữ: Local Disk vs S3 / MinIO

Kiến trúc hỗ trợ linh hoạt 2 backend lưu trữ thông qua biến cấu hình `ASSET_STORAGE_BACKEND`:

```mermaid
flowchart TD
    Config{"ASSET_STORAGE_BACKEND"}
    
    Config -->|="local" (Mặc định)| Local_Mode["📁 Local Storage Mode\n- Phù hợp: Local Dev, Single Server\n- File lưu tại: storage/\n- Worker đọc trực tiếp ổ cứng hoặc qua HTTP Stream"]
    
    Config -->|="s3" (Nâng cao)| S3_Mode["🪣 Object Storage Mode (S3 / MinIO)\n- Phù hợp: Cụm GPU VPS phân tán đa vùng\n- Main cấp Signed URLs có hạn giờ\n- Worker tải/ghi thẳng lên MinIO / AWS S3"]
```

---

## 2. Chế độ 1: Local Storage (`ASSET_STORAGE_BACKEND=local`)

Đây là chế độ mặc định khi bạn cài đặt và chạy trên máy cá nhân hoặc trên 1 VPS duy nhất.

### Cấu trúc thư mục `storage/`:
```text
storage/
├── clipflow.db           # SQLite Database chính
├── downloads/            # Video tải từ YouTube, TikTok, Douyin
├── media_cache/          # Cache video gốc (tái sử dụng giữa nhiều project)
├── projects/             # Dữ liệu riêng từng project (cut clips, draft audio)
│   └── 1/
│       ├── source.mp4    # File video gốc của Project 1
│       └── studio/       # Các artifact của từng Operation (ass, wav, mp3)
├── outputs/              # File video MP4 xuất bản cuối cùng
├── temp/                 # Thư mục tạm thời của Worker
└── compute_cache/        # Cache model AI (faster-whisper, paddleocr weights)
```

### Cơ chế truy xuất:
- Main API và Worker cùng nằm trên một máy: Worker có thể đọc trực tiếp file từ đường dẫn `storage/projects/...`.
- Worker nằm ở máy khác trong mạng LAN: Worker gọi `GET /internal/assets/{asset_id}` kèm token `X-Compute-Token` để Main stream file nhị phân qua HTTP.

---

## 3. Chế độ 2: Object Storage & Cơ chế Signed URLs (`ASSET_STORAGE_BACKEND=s3`)

Khi bạn triển khai hệ thống phân tán (Main API đặt ở Việt Nam, nhưng thuê Worker GPU ở Mỹ):
- Worker không thể truy cập vào ổ cứng của Main.
- Truyền file qua API của Main sẽ làm nghẽn băng thông của server Main.
- **Giải pháp:** Sử dụng **MinIO** (tự host) hoặc **AWS S3 / Cloudflare R2**.

```mermaid
sequenceDiagram
    actor M as 🚀 Main API (Giữ S3 Secret Key)
    participant S3 as 🪣 MinIO / AWS S3 Bucket
    actor W as ⚙️ GPU Worker (Không có S3 Key)

    Note over M: 1. Main tạo đường link có chữ ký bảo mật
    M->>M: Tạo Signed GET URL (hạn 1 tiếng) cho file video gốc
    M->>M: Tạo Signed PUT URL (hạn 1 tiếng) cho file output render
    
    M->>W: Gửi Job kèm 2 Signed URLs (qua RabbitMQ / Internal API)
    
    Note over W: 2. Worker tải trực tiếp từ MinIO/S3
    W->>S3: GET https://s3.endpoint/clipflow/video.mp4?X-Amz-Signature=...
    S3-->>W: Stream dữ liệu video
    
    Note over W: 3. Worker render video bằng GPU
    
    Note over W: 4. Worker đẩy thẳng video thành phẩm lên S3
    W->>S3: PUT https://s3.endpoint/clipflow/rendered.mp4?X-Amz-Signature=...
    S3-->>W: HTTP 200 OK (Upload thành công)
    
    W->>M: Báo hoàn tất tác vụ (Completed)
```

---

## 4. Ranh giới bí mật (Secret Boundary) — Tại sao Signed URL an toàn?

Trong kiến trúc của ClipFlow AI, **Worker KHÔNG BAO GIỜ được cấp `S3_ACCESS_KEY` hay `S3_SECRET_KEY`**.

### Lợi ích bảo mật cực lớn:
1. **Không sợ lộ Key:** Dù bạn thuê Worker GPU giá rẻ từ bên thứ ba (như RunPod, Vast.ai, Lambda Labs) hoặc máy của cộng tác viên, họ cũng **không thể đánh cắp Access Key của bạn** để xóa dữ liệu trong bucket S3.
2. **Quyền hạn tối thiểu (Principle of Least Privilege):** Worker chỉ có quyền tải duy nhất file đầu vào của job đó và ghi duy nhất 1 file kết quả vào đúng đường dẫn được cấp phép.
3. **Tự động hết hạn (Time-To-Live):** Mọi Signed URL đều có thời gian sống giới hạn (`ASSET_S3_SIGNED_URL_TTL_SECONDS=3600` = 1 giờ). Sau 1 giờ, link tự động vô hiệu hóa.

---

## 5. Tối ưu bộ nhớ đệm: Source Media Cache (BE-022)

Khi nhiều người dùng cùng dán link một video YouTube hot để tạo các project reup khác nhau:
- Hệ thống **không tải lại video nhiều lần**.
- Cơ chế `Source Cache` kiểm tra platform ID (vd: YouTube Video ID `dQw4w9WgXcQ` hoặc sha256 URL).
- Nếu đã có trong `storage/media_cache/{key}/`, Main API chỉ việc tạo liên kết (symlink/hardlink) sang project mới ngay lập tức trong 0.1 giây!

---

> ➡️ **Tiếp theo:** Đọc bài [**06. Cẩm nang Triển khai & Vận hành**](./06-deployment-and-runbook.md) để bắt đầu khởi chạy hệ thống trên thực tế.
