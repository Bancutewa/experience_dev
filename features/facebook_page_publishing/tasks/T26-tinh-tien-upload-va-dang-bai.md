# T26: Tách 2 khoản tiền: phí upload (theo MiB) + phí đăng bài (theo bài × Page)

> Yêu cầu user 2026-11-20. Phụ thuộc: T25 (đã xong).
> Trạng thái: ✅ đã làm 2026-11-20 (chưa commit). BE 145 test pass (publish + pricing), FE publishing 118 pass.
> Thay cho cách tính 2026-11-19 (commit `d1900b0f`: `facebook.publish` theo MiB × Page, sửa bài đổi file thì giữ lại credit mới / hoàn cũ qua `charge_key`).

---

## 1. Đã chốt (user 2026-11-20)

1. **Trừ tiền 2 lần cho một lần bấm Đăng:**
   - **Phí upload**: dung lượng file đưa lên R2 (MiB, làm tròn lên) × giá 1 MiB. Trừ luôn khi file đã lên R2 và khớp dung lượng, **không giữ chờ, không hoàn** sau khi đã trừ.
   - **Phí đăng bài**: **cố định mỗi bài**, đơn vị `request`, × số Page. Giữ đến khi bài lên Page; lên được thì trừ, lỗi hoặc huỷ thì hoàn.
2. **Key upload mới, tách hẳn khỏi Studio**: không dùng `source_intake` / `source.storage`. Không gọi gì trong `upload_billing.py`, nên job đối soát Studio không đụng tới.
3. **Kiểm tra như Studio**: báo giá lưu `size_bytes` → bước bắt đầu upload so đúng từng byte → upload xong đọc dung lượng thật trên R2 → khớp thì trừ, lệch thì xoá file và hoàn.
4. **Video từ project cũng tính phí upload**, vì phải copy sang `publish-uploads/`. **Mỗi lần đăng bài mới từ project là video mới, tính phí tiếp**, kể cả khi file copy (key hash) đã có sẵn trên R2. Đăng 1 lần lên nhiều Page chỉ tính phí upload **1 lần**.
5. **Sửa bài đang hẹn**: đổi file nào thì trả phí upload file đó; phí upload file cũ không hoàn. Phí đăng bài giữ nguyên.
6. **Không có lại API `/uploads/from-project`** (đã xoá ở `fe5fb8ab`): copy video project + trừ phí upload nằm trong `POST /jobs` / `PATCH /jobs/{id}`.
7. **Nhiều Page**: mỗi Page 1 bài, 1 khoản phí đăng bài riêng (giữ / trừ / hoàn độc lập). FE vẫn lặp từng Page như hiện tại (phương án A).

## 2. Hai loại phí

| Phí | `operation_type` / `pricing_key` | Đơn vị | Khoá charge | Giữ → trừ |
|---|---|---|---|---|
| **Upload** (mới) | `facebook_upload` / `facebook.upload` | `megabyte`, `unit_size` 1 = giá 1 MiB, ceil | file từ máy: `facebook_upload:{storage_key}` · video project: `facebook_upload:quote:{quote_id}` | giữ, rồi trừ ngay khi file trên R2 đã kiểm tra. Không hoàn sau khi đã trừ |
| **Đăng bài** | `facebook_publish` / `facebook.publish` | `request` (1 bài) | `facebook_publish:job:{id}` | giữ khi tạo bài; trừ khi bài lên Page; hoàn khi lỗi hoặc huỷ |

Giá cả hai do admin đặt (Admin › Billing › Pricing). Migration seed `facebook.upload` = 0 credit.

**Nút Đăng** = phí upload + phí 1 bài × số Page đã tick. Tất cả các số đều do BE trả qua báo giá; FE chỉ cộng / nhân để hiển thị.

---

## 3. Luồng tổng thể

Ký hiệu: **FE** = `PostForm` · **BE** = Main · **R2** = kho file · **DB** = `credit_quotes`, `credit_charges`, `wallets`, `publish_jobs`.

### 3.0 Một cú bấm chạy hết

Người dùng chỉ bấm **1 nút**: "Đăng ngay" hoặc "Lên lịch". FE tự chạy liền các bước, người dùng không bấm gì thêm:

```
Bấm "Đăng ngay" / "Lên lịch"
  │
  ├─ 1. Upload (3.2 file từ máy: begin_upload → PUT R2 → complete; trừ phí upload)
  │     video project: không có bước này ở FE, BE copy trong bước 2 (3.3 ①–④)
  │
  ├─ 2. Tạo bài từng Page (3.3: báo giá đăng bài → POST /jobs; giữ phí đăng bài)
  │
  └─ 3. Đăng ngay → BE upload lên Facebook ngay (thread nền, 3.4)
        Lên lịch  → bài nằm `scheduled`, đến giờ scheduler BE tự đăng (3.4)
                    file đã nằm sẵn trên R2 từ bước 1; đến giờ không upload lại từ máy
```

- Lên lịch: **phí upload bị trừ ngay lúc bấm** (file đã lên R2); phí đăng bài **giữ** đến giờ đăng.
- Lỗi ở bước nào thì dừng ở bước đó, báo lỗi trên form; phần đã xong (file đã upload, Page đã tạo bài) được giữ lại, bấm lại chỉ làm phần còn thiếu.

### 3.1 Chọn nội dung → hiện giá (chưa có gì trên R2)

```
FE                                   BE                                DB
│ ① chọn file từ máy (a.mp4 26MB, hoặc nhiều ảnh)
│── POST /billing/quote ────────────▶│ quantity = ceil(size/1MiB)
│   {facebook_upload, size_bytes}    │ giá facebook.upload ──────────▶│ usage_pricing
│   (mỗi file một báo giá)           │ lưu báo giá (size_bytes) ─────▶│ INSERT credit_quotes  U1
│◀── {quote_id:U1, max:26} ──────────│
│
│ ① chọn video project (project_id, render_id?)
│── POST /billing/quote ────────────▶│ size = assets.size_bytes ─────▶│ assets
│   {facebook_upload, project_id,    │ lưu báo giá (size_bytes) ─────▶│ INSERT credit_quotes  U2
│    render_operation_id?}           │
│◀── {quote_id:U2, max} ─────────────│
│
│── POST /billing/quote {facebook_publish} ─▶│ giá 1 bài ─────────▶│ quote P0 (chỉ để hiện giá)
│◀── {max:5} ────────────────────────│
│
│ nút = phí upload + 5 × số Page đã tick
│ tick/bỏ Page → chỉ tính lại số trên nút, không gọi API
│ đổi file/project → báo giá upload mới
│ chỉ có chữ → phí upload = 0
```

### 3.2 Bấm Đăng: upload file từ máy (một lần cho mọi Page)

```
FE                          BE                                  DB                         R2
│── POST /publishing/uploads ─▶│
│   {filename, size_bytes,     │ ① báo giá U1: đúng user, đúng loại, còn hạn, chưa dùng ─▶│
│    quote_id:U1}              │ ② size_bytes == U1.size_bytes ? ✗ → 400 (dừng)
│                              │ ③ giới hạn dung lượng gói ✗ → 413
│                              │ ④ key = publish-uploads/{user}/{uuid}.mp4
│                              │ ⑤ GIỮ credit ──────────────────▶│ charge facebook_upload:{key}
│                              │    ✗ thiếu → 402 (dừng)         │  reserved, metadata{size_bytes}
│                              │ ⑥ tạo link PUT có chữ ký ──────────────────────────────────▶│
│◀── {storage_key, url} ───────│
│── PUT url (file) ─────────────────────────────────────────────────────────────────────────▶│ lưu object
│── POST /publishing/uploads/complete {storage_key} ─▶│
│                              │ ⑦ charge của key đang reserved? ▶│
│                              │ ⑧ HEAD key ─────────────────────────────────────────────────▶│
│                              │ ⑨ size thật == metadata.size_bytes
│                              │    ✓ TRỪ ──────────────────────▶│ settled (ví bị trừ hẳn)
│◀── 200 ──────────────────────│
│                              │    ✗ xoá object ──────────────────────────────────────────▶│ DELETE
│                              │      HOÀN ─────────────────────▶│ released
│◀── 400 upload_size_mismatch ─│
```

- Nhiều ảnh: bước này cho từng ảnh.
- Gọi `complete` lại cho file đã `settled` → trả 200 luôn (idempotent).

### 3.3 Bấm Đăng: tạo bài cho từng Page (lặp)

```
FE                                       BE                                DB                    R2
│ for Page in [A, B, C]:
│── POST /billing/quote {facebook_publish} ─▶ P_A (5) ───────────────▶│
│   can_afford=false → dừng, báo thiếu credit
│── POST /publishing/jobs ──────────────────▶│
│   file từ máy:  {media_keys:[key], quote_id:P_A, social_account_id:A, caption, scheduled_at?}
│   video project:{project_id, render_id?, upload_quote_id:U2, quote_id:P_A, ...}
│                                           │
│                                           │ [chỉ khi là video project]
│                                           │ ① key = publish-uploads/{user}/{hash(project:render)}.mp4
│                                           │ ② GIỮ theo U2, khoá facebook_upload:quote:U2 ─▶│ reserved
│                                           │    • Page A: tạo khoản mới
│                                           │    • Page B, C cùng U2: cùng khoá → lấy lại khoản đã có, KHÔNG trừ thêm
│                                           │ ③ chưa có file thì COPY asset → key ────────▶│
│                                           │    (đã có từ bài trước thì không copy, nhưng vẫn tính phí theo U2)
│                                           │ ④ HEAD key, so với U2.size_bytes ───────────▶│
│                                           │    ✓ TRỪ ─────────────────────▶│ settled
│                                           │    ✗ HOÀN, 400 (dừng)
│                                           │
│                                           │ [mọi bài]
│                                           │ ⑤ kiểm tra file của user và có trên R2, Page, giờ hẹn
│                                           │ ⑥ INSERT publish_jobs ─────────▶│ job#1
│                                           │ ⑦ GIỮ phí đăng bài theo P_A ───▶│ facebook_publish:job:1 reserved
│                                           │    ✗ thiếu → xoá job#1, 402
│                                           │    (phí upload đã trừ thì giữ nguyên)
│◀── job#1 ─────────────────────────────────│ đăng ngay → chạy thread nền (3.4)
│ ... Page B → job#2, Page C → job#3 (mỗi bài giữ 5 credit riêng)
│
│ lỗi giữa chừng: bỏ tick các Page đã tạo, báo lỗi cho phần còn lại
│ bấm Đăng lại: file từ máy đã có key nên không upload lại; video project gửi lại U2 → cùng khoá, không trừ thêm
```

`reserve_from_quote` cùng quote + cùng idempotency key trả lại charge cũ (đã kiểm tra trong `services/billing.py`), nên các Page sau dùng chung U2 không bị trừ thêm.

### 3.4 Đăng lên Facebook (mỗi Page độc lập)

```
BE (thread nền hoặc lịch hẹn đến giờ)       Facebook                  DB
│ job#1: link file R2 → upload ──────────▶│
│◀── đã đăng, có permalink ───────────────│
│ TRỪ facebook_publish:job:1 ─────────────────────────────────────▶│ settled
│ job#2 lỗi (token, Facebook từ chối...) → HOÀN job:2 ────────────▶│ released
│ phí upload: không đổi (đã trừ ở 3.2 hoặc 3.3)
```

### 3.5 Bài đang hẹn

```
FE                                 BE                                  DB
│ sửa caption/giờ/Page
│── PATCH /jobs/1 {...} ──────────▶│ cập nhật; phí đăng bài giữ nguyên
│ đổi file từ máy → làm 3.2 cho file mới (trừ phí upload mới)
│── PATCH /jobs/1 {media_keys} ───▶│ kiểm tra file; phí đăng bài giữ nguyên; phí upload cũ không hoàn
│ đổi sang video project → báo giá U3
│── PATCH /jobs/1 {project_id, upload_quote_id:U3} ─▶│ như 3.3 ①–④ (trừ phí upload U3)
│ huỷ bài
│── POST /jobs/1/cancel ──────────▶│ HOÀN facebook_publish:job:1 ──────▶│ released
│ đăng ngay
│── POST /jobs/1/publish-now ─────▶│ dùng khoản đang giữ → 3.4
│ thử lại bài lỗi (trên lịch)
│   file vẫn trên R2 → chỉ báo giá đăng bài mới → POST /jobs {media_keys}, không tính phí upload
```

### 3.6 Job chạy định kỳ

```
Scheduler BE                                            DB                         R2
│ upload bỏ dở: charge facebook_upload còn reserved quá hạn link PUT
│   → xoá object nếu có ──────────────────────────────────────────────────────────▶│
│   → HOÀN ────────────────────────────────────────────▶│ released
│ purge_publish_uploads (đã có): xoá file không còn bài nào dùng, quá PUBLISH_UPLOAD_RETENTION_HOURS
```

---

## 4. Thay đổi so với hiện tại

**BE**
- Migration `202611110000`: seed `facebook.upload` (`megabyte`, `unit_size` 1, 0 credit); `facebook.publish` về `request`. Cột `publish_jobs.charge_key` có thể bỏ (khoá phí đăng bài lại cố định `facebook_publish:job:{id}`).
- `POST /api/billing/quote`: thêm `facebook_upload` (`size_bytes`, hoặc `project_id` + `render_operation_id`); `facebook_publish` không nhận `media_keys` / `size_bytes` nữa, quantity = 1.
- `POST /publishing/uploads` nhận thêm `quote_id`, giữ credit. Thêm `POST /publishing/uploads/complete`.
- `POST /jobs`, `PATCH /jobs/{id}`: thêm `upload_quote_id` (bắt buộc khi có `project_id`); copy + trừ phí upload trước khi tạo / sửa bài.
- `PATCH /jobs/{id}` không còn trừ lại phí đăng bài, bỏ đổi `charge_key`.
- Job quét upload bỏ dở (cùng thread scheduler với `purge_publish_uploads`).

**FE**
- Báo giá upload cho từng file / video project; nút = phí upload + phí 1 bài × số Page.
- Upload: `begin_upload` kèm `quote_id` → PUT → `complete`.
- Tạo / sửa bài từ project gửi kèm `upload_quote_id`.

**Dev DB** (sau migration): đặt lại giá `facebook.publish` (hiện 10000 credit, đang `megabyte`) và giá `facebook.upload`.

## 5. Kẽ hở chấp nhận được

Báo giá U2 còn hạn (vài phút) có thể dùng cho bài khác mà không bị tính thêm (cùng khoá charge). Hở bằng thời hạn báo giá. Muốn chặt hơn thì gắn U2 với đúng 1 lượt bấm Đăng (thêm 1 mã cho mỗi lượt).
