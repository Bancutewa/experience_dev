# Test tay sau khi gỡ luồng cũ (PR #352)

Mục tiêu: sau khi gỡ highlight/localize/Job cũ và tách lớp Studio, mọi tính năng Studio và các đường vào Studio vẫn chạy.

Ưu tiên chạy theo thứ tự **P0 → P1 → P2**. P0 là phần code bị sửa trực tiếp, dễ vỡ nhất.

## Chuẩn bị

- [ ] Docker Desktop bật: `docker compose up -d postgres rabbitmq` (thêm `minio` nếu test S3 local).
- [ ] Backend chạy, `GET /api/health` trả 200. Log không còn lặp `AMQPConnectionError`.
- [ ] Compute worker chạy: Whisper, render/transcode, Demucs, OCR, speaker.
- [ ] Frontend `npm run dev`.
- [ ] Tài khoản test có đủ credit. Thêm một tài khoản gần hết credit cho các ca về tiền.
- [ ] Mở DevTools, tab Network + Console, để bắt lỗi 4xx/5xx và lỗi JS trong lúc test.

Mỗi ca ghi lại: **Đạt / Lỗi** kèm project id, request lỗi và log backend.

---

## P0. Đường vào Studio (code bị sửa trực tiếp)

### 1. Tạo project từ URL

| # | Bước | Kỳ vọng |
|---|---|---|
| 1.1 | Projects → tạo mới → dán link YouTube ngắn (< 2 phút), không bật automation | Project lên ngay với trạng thái đang tải. Tải xong thì trạng thái thành `manual` và mở được Studio. Video phát được. |
| 1.2 | Lặp lại với link TikTok / Douyin | Như 1.1. |
| 1.3 | Dán lại **đúng link** của 1.1 | Lấy từ source cache: xong gần như tức thì, không tải lại. |
| 1.4 | Tạo từ link, có chọn folder và đặt tiêu đề | Project nằm đúng folder, đúng tiêu đề. |
| 1.5 | Tạo từ link, **bật automation plan** (Transcript → Translate → Dub) | Tải xong thì chuỗi tự chạy. Studio thấy từng bước chạy lần lượt. |
| 1.6 | Tạo từ link, chọn **Setting profile** | Studio mở ra đã có style phụ đề, logo… theo profile. |
| 1.7 | Tạo từ link, **không** chọn profile | Studio có sẵn style phụ đề Auto (Montserrat, chữ in hoa). |
| 1.8 | Tạo từ link, chỉnh audio mix trong form | Mixer trong Studio mở ra đúng mức âm lượng đã chọn. |
| 1.9 | Dán link không hỗ trợ (vd. `https://example.com/a`) | Báo lỗi "nguồn không hỗ trợ". Không tạo project. |
| 1.10 | Dán link bằng tài khoản hết credit | Bị chặn trước khi tạo project, có thông báo thiếu credit. |
| 1.11 | Link vượt giới hạn độ dài/dung lượng của gói | Báo lỗi đúng giới hạn. Credit đã giữ được trả lại. |

### 2. Tạo project từ upload

| # | Bước | Kỳ vọng |
|---|---|---|
| 2.1 | Upload một file mp4 nhỏ | Thanh tiến trình chạy hết, project thành `manual`, mở được Studio, video phát được. |
| 2.2 | Upload file lớn (vài trăm MB, multipart nhiều phần) | Upload xong, có đúng một source. Không bị nhân đôi project. |
| 2.3 | Huỷ upload giữa chừng | Project tải dở bị xoá. Credit đã giữ được trả lại. |
| 2.4 | Upload kèm automation plan | Upload xong thì automation tự chạy (giống 1.5). |
| 2.5 | Upload file HEVC | Studio hiện cảnh báo codec (nếu có). Không lỗi. |
| 2.6 | Upload file vượt giới hạn độ dài/dung lượng | Bị từ chối, thông báo đúng giới hạn. |

### 3. Link và điều hướng

| # | Bước | Kỳ vọng |
|---|---|---|
| 3.1 | Mở `/projects/<id>` (link cũ) | Tự chuyển sang `/projects/<id>/studio`. |
| 3.2 | Mở `/legacy/projects/<id>` (gọi backend trực tiếp) | Chuyển sang `/projects/<id>/studio`. |
| 3.3 | Trang Download → danh sách tải gần đây → bấm mở project | Đi thẳng vào Studio. |
| 3.4 | Download, chọn đích là "project" | Tạo project và mở được Studio. |
| 3.5 | Tìm các nút cũ: Retry / Rerun / Pause / Resume project, tải zip output, trang review highlight/voice | **Không còn ở đâu trên UI.** Không có link nào dẫn tới trang trắng hoặc 404. |

### 4. Trang Projects

| # | Bước | Kỳ vọng |
|---|---|---|
| 4.1 | Mở danh sách project | Có ảnh bìa (poster). Project chưa có poster thì hiện placeholder, không vỡ layout. |
| 4.2 | Sắp xếp Mới nhất / Cũ nhất, lọc theo folder | Đúng thứ tự, đúng folder. |
| 4.3 | Đổi tên project, chuyển folder | Lưu được. Reload vẫn giữ. |
| 4.4 | Xoá một project | Biến mất khỏi danh sách. Media trên S3/local bị dọn. |
| 4.5 | Xoá nhiều project cùng lúc | Xoá đúng các project đã chọn. Project đang bận bị báo lỗi riêng. |
| 4.6 | Xoá project **đang chạy** một tác vụ Studio (vd. đang dub) | Bị chặn: "project đang bận" (409). |
| 4.7 | Xem thông tin thời hạn lưu trữ / hết hạn | Hiện đúng như trước. |

### 5. AI Studio ↔ Studio

| # | Bước | Kỳ vọng |
|---|---|---|
| 5.1 | AI Studio → công cụ Highlight → chạy trên một video | Ra danh sách highlight có điểm. Không lỗi parse. |
| 5.2 | Từ kết quả AI Studio → "Mở trong Studio" | Tạo project Studio. Mở được, có style phụ đề Auto. |

---

## P1. Tính năng Studio (hồi quy)

Dùng project tạo ở 1.1 hoặc 2.1.

### 6. Transcript

- [ ] 6.1 Chạy transcript (Whisper), tự nhận ngôn ngữ → có segment đúng thời gian, có báo giá và trừ credit.
- [ ] 6.2 Chọn ngôn ngữ nguồn cụ thể, thêm initial prompt → chạy được.
- [ ] 6.3 Bật nhận diện người nói (diarize) → segment có speaker, tab cast/speaker hiện đúng.
- [ ] 6.4 Sửa text một segment, thêm/xoá/tách segment, undo/redo → lưu được, reload vẫn giữ.
- [ ] 6.5 Upload file SRT/phụ đề có sẵn thay cho chạy Whisper → nhận đúng.

### 7. Dịch

- [ ] 7.1 Dịch sang Việt (hoặc ngôn ngữ khác) → có bản dịch đủ mọi segment, báo giá đúng.
- [ ] 7.2 Đổi style dịch / custom prompt → chạy được.
- [ ] 7.3 Translation context / knowledge base: thêm thuật ngữ → bản dịch dùng đúng thuật ngữ.
- [ ] 7.4 Dịch lại một dòng / retry khi lỗi → chỉ dòng đó đổi.
- [ ] 7.5 Rút gọn dòng (shorten lines / auto shorten) → câu dịch ngắn lại, có báo giá.

### 8. Lồng tiếng (TTS / dub)

- [ ] 8.1 Chọn provider + giọng, nghe thử sample → phát được.
- [ ] 8.2 Dub toàn bộ → có track voice, phát khớp video. Credit bị trừ.
- [ ] 8.3 Nhiều giọng theo speaker (cast) → mỗi speaker đúng giọng.
- [ ] 8.4 Revoice một segment sau khi sửa text → chỉ segment đó làm lại.
- [ ] 8.5 Một segment TTS lỗi → báo lỗi rõ, retry được.
- [ ] 8.6 Tải voiceover về máy → file nghe được.

### 9. Tách giọng / âm thanh

- [ ] 9.1 Tách giọng (Demucs) → có vocals và nền.
- [ ] 9.2 Audio mixer: chỉnh voice / vocals / nền / gốc → preview mix nghe đúng.
- [ ] 9.3 Dub khi đã tách giọng → nền giữ, giọng gốc bị thay.

### 10. Phụ đề và hình

- [ ] 10.1 Style phụ đề: font, cỡ, màu, nền, căn lề, hiệu ứng, chữ in hoa → preview cập nhật ngay.
- [ ] 10.2 Vùng phụ đề / che phụ đề gốc (subtitle region, OCR) → nhận đúng vùng, có preview ROI.
- [ ] 10.3 Blur: thêm vùng, chỉnh thời gian → hiện đúng trên preview.
- [ ] 10.4 Logo: thêm logo (kể cả logo từ profile), kéo/resize → đúng vị trí.
- [ ] 10.5 Lớp text, lớp ảnh → thêm, sửa, xoá được.
- [ ] 10.6 Canvas: đổi tỉ lệ (9:16, 1:1…), crop, lật ngang, màu/ảnh nền → preview đúng.

### 11. Timeline và media

- [ ] 11.1 Kéo, thả, cắt clip trên timeline. Đổi tốc độ. Snap → mượt, không lệch.
- [ ] 11.2 Thêm media mới vào Studio (upload / import từ thư viện) → có báo giá, chèn được vào timeline.
- [ ] 11.3 Nhiều nguồn video trong một project → preview chuyển nguồn đúng.
- [ ] 11.4 Phím tắt, undo/redo, autosave → reload vẫn giữ thay đổi.

### 12. Xuất video

- [ ] 12.1 Export MP4 có phụ đề + dub + blur + logo → render xong, tải về đúng mọi lớp.
- [ ] 12.2 Export nhiều lần sau khi sửa → bản mới phản ánh thay đổi.
- [ ] 12.3 Tải export-zip (SRT/ASS/audio…) → file mở được.
- [ ] 12.4 Export khi thiếu credit → bị chặn, có thông báo. Không trừ tiền.

### 13. Automation

- [ ] 13.1 Automation đang chạy → bấm Huỷ → các bước dừng, credit chưa dùng được trả lại.
- [ ] 13.2 Resume automation đang tạm dừng/lỗi → chạy tiếp từ bước dở.
- [ ] 13.3 Mở Studio khi automation đang chạy → thanh hoạt động hiện đúng bước.

### 14. Setting profile

- [ ] 14.1 Tạo, sửa, xoá Setting profile → lưu được.
- [ ] 14.2 Áp profile vào project đang mở → style và logo đổi theo.

---

## P2. Khởi động lại, tiền, mobile

### 15. Khởi động lại / phục hồi

- [ ] 15.1 Restart backend khi một project URL đang tải → sau restart, project được tải tiếp hoặc báo lỗi rõ (không treo mãi ở "đang tải"), credit đúng.
- [ ] 15.2 Restart backend khi đang chạy tác vụ Studio (dub/render) → tác vụ được tiếp tục hoặc lỗi rõ, không trừ tiền hai lần.
- [ ] 15.3 Tắt RabbitMQ rồi bật lại → backend và worker tự nối lại, tác vụ mới chạy được.

### 16. Tiền

- [ ] 16.1 Lịch sử ví: mỗi tác vụ (nhận source, transcript, dịch, dub, render) có đúng một dòng trừ.
- [ ] 16.2 Tác vụ lỗi → tiền giữ được trả lại.
- [ ] 16.3 Báo giá trên UI khớp với số tiền bị trừ thật.

### 17. Mobile Studio

- [ ] 17.1 Mở Studio trên màn hình mobile → transcript, dịch, dub, phụ đề, export dùng được.

---

## Ghi lỗi

| # ca | Project id | Mô tả | Request / log | Mức độ |
|---|---|---|---|---|
| | | | | |
