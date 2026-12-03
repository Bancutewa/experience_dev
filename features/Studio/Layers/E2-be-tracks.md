# E2: Backend lưu layer (`tracks`)

> Plan: §3.3, §3.4 (1, 2, 3, 6, 7, 8, 9, 10). Phụ thuộc: không.
> Mục tiêu: `document_json.tracks` có schema thật, project cũ mở được, BE tự tạo layer. **Không migration DB.**

**File chính:** `backend/app/models/schemas.py` (`tracks` dòng ~699), `application/studio_document.py`, `api/projects_studio.py`, `application/studio_operations.py`.

## T2.1 Schema
- [ ] Model Pydantic `StudioTrack` theo `type`: `video`, `transcript`, `translate`, `dub`, `image`, `text`, `blur`, `audio`.
- [ ] Trường chung: `id`, `type`, `name`, `order`, `enabled`, `locked`, `muted`.
- [ ] Clip video/audio: `id`, `src` (`source` | `s3:asset:{id}`), `start`, `in`, `out`, `transform` (x, y, scale, rotation, opacity, crop), `volume`.
- [ ] Clip ảnh/chữ/blur: lấy field từ `StudioLogoRegion` / `StudioBlurRegion` đang có.
- [ ] Transcript/Dịch: `sourceFile`, `style` (dùng `StudioSubtitleStyle`). Dub: `sourceFile`.
- [ ] Giới hạn số layer, số clip; vẫn trong 256 KiB của document.
- [ ] Kiểm tra: `out > in`, id không trùng, mỗi loại Transcript/Dịch/Dub tối đa 1 layer.
- [ ] Export lại `docs/api/openapi.json`.

## T2.2 Dựng tracks mặc định cho project cũ
- [ ] `GET /studio` mà `tracks` rỗng → dựng từ file đang có: Video nguồn (1 clip cả video), Transcript, Dịch, Dub (nếu có file), Ảnh/Chữ từ `logo.json`, Làm mờ từ `blur.json`.
- [ ] Không ghi DB lúc GET; lần PATCH sau mới lưu.
- [ ] Kiểu chữ layer Dịch lấy từ `subtitle.json` hiện tại.

## T2.3 PATCH `tracks`
- [ ] `StudioDraftPatch` nhận `tracks`, kèm `base_revision`; lệch revision → 409 như cũ.
- [ ] Ghi `tracks` thì đồng bộ ngược `blur.json` / `logo.json` (giữ một thời gian cho code cũ đọc).

## T2.4 BE tự tạo layer
- [ ] Transcript / dịch / TTS chạy xong: chưa có layer thì thêm vào `tracks` (tăng revision); có rồi thì giữ nguyên bật/tắt, thứ tự, chỉ thay file.
- [ ] Áp dụng cả luồng automation (`studio_automation`).

## T2.5 Endpoint đang ghi thẳng blur/logo
- [ ] `profile-logos`, subtitle-region, logo-image: ghi vào layer tương ứng.

## T2.6 Mobile
- [ ] Mobile Studio đọc được `tracks`, không lỗi với project đã có layer.

## T2.7 Test
- [ ] Schema hợp lệ / sai (out ≤ in, trùng id, 2 layer Dịch).
- [ ] Project cũ có đủ file → tracks mặc định đúng.
- [ ] PATCH đúng / sai revision (409).
- [ ] Dịch lại: layer giữ nguyên `enabled`, `order`.
- [ ] Chạy cùng baseline, không thêm fail.

## Xong khi
API trả và nhận `tracks`, project cũ mở được, BE tự tạo layer, test pass.
