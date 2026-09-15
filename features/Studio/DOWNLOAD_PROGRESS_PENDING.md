claude --resume 4887f989-67f7-44e5-9eba-3a79367af76a
# Tiến trình tải video xuống (Studio Export) — PENDING

**Trạng thái:** Tạm hoãn, chưa làm — 14/09/2026
**Phạm vi:** Frontend only. Không đụng backend.

---

## 1. Mục tiêu

Nút tải video trong Studio Export hiện chỉ hiện sọc chạy vô định, không có phần trăm.
Muốn hiển thị tiến trình thật: `45% · 120 MB / 267 MB`, kèm (tuỳ chọn) nút Stop.

---

## 2. Vì sao hoãn

Không có vướng mắc kỹ thuật. Hoãn để ưu tiên việc khác. Toàn bộ phần nghiên cứu
đã xong, ghi lại ở đây để lần sau bắt tay vào làm ngay, **không phải điều tra lại**.

---

## 3. CẢNH BÁO: trong "batch" có hai cơ chế tiến trình khác hẳn nhau

Đây là chỗ dễ nhầm nhất. Chỉ một cái dùng được.

| | Nguồn | Dùng được cho Studio? |
| :--- | :--- | :--- |
| `DownloadBatch.tsx:1026` | **Server**. `item.progress` từ snapshot batch = tiến trình yt-dlp tải từ YouTube **về server**. Dòng `:1035` `loaded: pct, total: 100` là cặp byte **giả** | **KHÔNG**. Studio đã có file sẵn trên server rồi; cái phải chờ là trình duyệt kéo file về |
| `downloadBatchLinksUtils.ts:258-302` <br> `readBodyWithProgress()` | **Client**. Đếm byte thật từ stream response | **ĐÚNG CÁI CẦN** |

---

## 4. Hàm cần tái sử dụng

`frontend/src/pages/downloadBatchLinksUtils.ts:258-302`

```ts
const lenHeader = res.headers.get('content-length')   // → total
const reader = res.body.getReader()
while (true) {
  const { done, value } = await reader.read()
  if (done) break
  loaded += value.byteLength
  onProgress?.(loaded, total)                          // → %
}
```

Kèm sẵn 2 thứ quý:
- **Fallback** về `res.blob()` khi không có `body.getReader` → không vỡ trên trình duyệt cũ.
- **`AbortSignal`** → nút Stop gần như miễn phí.

**Vướng:** hàm này **chưa được export** (`async function readBodyWithProgress`).
Chỗ ở của nó cũng lạ — nằm trong util cấp `pages/` nhưng `api/client.ts` sẽ phải gọi.
Cân nhắc chuyển sang module dùng chung.

**KHÔNG tái dùng `downloadOne()`** (`:309`) — nó fetch CDN ngoài với
`credentials: 'omit'`, `mode: 'cors'`, `referrerPolicy: 'no-referrer'`.
Studio cần `authorizedFetch` kèm header `Authorization: Bearer`.

---

## 5. Phần UI đã có sẵn, copy được gần như nguyên

| Thứ | Ở đâu |
| :--- | :--- |
| `fileProgressPercent(file)` | `DownloadBatch.tsx:173` — loaded/total → 0-100, trả `null` khi không biết total |
| Markup thanh tiến trình | `DownloadBatchLinks.tsx:1119-1160` — `role="progressbar"` + `aria-valuenow`, width `%`; **pct null → `w-1/3 animate-pulse`** |
| `formatFileSize` | `downloadUtils.ts:170` — đã là util dùng chung |
| i18n | `vi.json:1275-1277` — `download.batch.activeFileProgress` = `"{{percent}}% · {{loaded}} / {{size}}"`, bản indeterminate, aria-label. **Đủ rồi, không phải thêm key** |

Phía Studio: `StudioActivityBar.tsx:52-73` **đã có sẵn** băng "đang tải" bật theo
`isDownloadingOutput`, nhưng dùng `studio-activity-track--indeterminate`.
Khung đã dựng, chỉ thiếu con số.

---

## 6. Bốn bước nối

1. `export` hàm `readBodyWithProgress` (cân nhắc chuyển chỗ).
2. `apiRequestBlob` (`client.ts:134`) thêm optional `onProgress` — nó đã cầm sẵn
   `Response`, chỉ đổi `response.blob()` thành `readBodyWithProgress(...)`.
3. `downloadStudioArtifact` (`exportDownload.ts`) truyền `onProgress` xuyên qua.
4. `Studio.tsx` giữ state `{loaded, total}` cạnh `isDownloadingOutput`, đẩy vào
   `StudioActivityBar` — đổi track vô định thành width thật.

---

## 7. Đã xác minh: có phần trăm thật được

- `backend/app/api/projects_studio.py:406` trả artifact bằng `FileResponse`
  → Starlette tự set `content-length` từ `os.stat`.
- `app/main.py` **không** bật `GZipMiddleware` (gzip sẽ làm mất `content-length`,
  ép về chunked).

**Chưa kiểm:** nginx trên production. Nếu nginx bật gzip cho `video/mp4` (hiếm,
mà cũng vô nghĩa với mp4) thì rơi về chunked. Kể cả vậy cũng không hỏng — nhánh
`filePct == null` đã có sẵn, hiện `"đang tải… 45.2 MB"` thay vì phần trăm.

---

## 8. Bối cảnh liên quan: vì sao tải xuống lại "im lặng"

Phần này giải thích tại sao mới nảy sinh nhu cầu hiển thị tiến trình.

### Ràng buộc nền tảng (đã tra, không lách được)

**Không thể vừa để trang web tự mở hộp chọn thư mục, vừa có mục trong danh sách
tải xuống của trình duyệt.** Hai cơ chế loại trừ nhau:

| | File System Access (`showDirectoryPicker`) | `<a download>` |
| :--- | :--- | :--- |
| Ai chọn thư mục | **Trang web** | **Chrome**, chỉ khi user bật "Ask where to save each file" |
| Vào danh sách tải xuống | **Không** — cố ý. Chrome theo dõi qua icon quyền trên thanh địa chỉ | **Có** |
| Trang web ép được Save As | — | **Không**. Trình duyệt chỉ mở Save As cho nội dung tải từ server |

Hệ quả: luồng hiện tại dùng FSA → Chrome **không** hiện thông báo tải xuống nào
→ export xong trong im lặng hoàn toàn. Đó là lý do cần tự hiển thị tiến trình.

### Transient user activation

`showDirectoryPicker()` / `showSaveFilePicker()` **bắt buộc gọi từ một cú click**.
Gọi từ callback "render xong" → `SecurityError: Must be handling a user gesture`.

Nặng hơn: **gesture bị tiêu hao khi có `await` xen giữa**
([Chromium issue 40175286](https://issues.chromium.org/issues/40175286)).
Nên "click → await tải blob → rồi mở picker" cũng hỏng.
**Phải mở picker TRƯỚC, rồi mới fetch.** `exportDownload.ts:23-25` đang đúng thứ tự này.

Đây cũng là lý do `Studio.tsx` hỏi thư mục ngay lúc bấm render, dù file còn vài
phút nữa mới có.

### Hỗ trợ theo nền tảng

| Môi trường | Hộp chọn thư mục |
| :--- | :--- |
| Chrome desktop · `localhost` hoặc `https` | **Hiện** |
| Chrome desktop · `http://<LAN-IP>:5173` | **Không** — không phải secure context |
| Chrome Android / Chrome iOS / Safari / Firefox | **Không** — chưa hỗ trợ API |

Đo thực tế: `http://localhost:5173` → `isSecureContext: true`,
`showDirectoryPicker: "function"`. `http://neverssl.com` → `false` / `"undefined"`.

> Lưu ý khi test qua LAN bằng điện thoại (`npm run dev -- --host`): luôn rơi vào
> nhánh `<a download>`, đừng nhầm là mobile hỏng.

---

## 9. Nợ kỹ thuật phát hiện kèm, chưa sửa

1. **Bấm Cancel không huỷ được gì.** `downloadStudioArtifact` bỏ qua giá trị trả
   về của `chooseSessionDownloadDirectory()`, mà hàm đó khi bị Cancel **không xoá**
   thư mục đã chọn lần trước (`downloadLocalFolder.ts:78-85`). Kết quả: bấm tải
   lần 2 → Cancel → file vẫn ghi vào thư mục lần 1, im lặng.

2. **Nạp trọn file vào RAM.** `apiRequestBlob` tải cả video xuống bộ nhớ rồi mới
   đưa cho thẻ `<a>`. Video dài → vài trăm MB RAM.
   Fix triệt để cần backend cấp **signed URL hạn ngắn** cho artifact, để
   `<a href={signedUrl} download>` cho Chrome tự stream. Hiện không làm được vì
   endpoint xác thực bằng header `Authorization: Bearer` (`client.ts:98-101`),
   trình duyệt không gửi header khi điều hướng thường → 401.

3. **`renderAndDownloadHint`** (`vi.json`) giờ mô tả sai — nút chính đã đổi thành
   "Xuất video" (chỉ render, không tải), nhưng hint vẫn ghi "Tải bản video hoàn
   chỉnh ... về máy".

4. **Hai nút chung icon `Download`** trong modal export, xếp chồng nên dễ nhìn nhầm.

---

## 10. Quyết định đã chốt

- **Giữ** tính năng chọn thư mục (commit `5d4a7189`). Đã cân nhắc gỡ bỏ để đơn
  giản hoá, rồi quyết định giữ.
- **Không** làm thông báo "đã tải xong" bằng text banner — đã thử rồi gỡ.
  Hướng đi là thanh tiến trình thật (tài liệu này).
