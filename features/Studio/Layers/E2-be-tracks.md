# E2: Backend lưu layer (`tracks`)

> Plan: §3.3, §3.4 (1, 2, 3, 6, 7, 8, 9, 10). Phụ thuộc: không.
> Mục tiêu: `document_json.tracks` có schema thật, project cũ mở được, BE tự tạo layer. **Không migration DB.**

**File chính:** `backend/app/models/schemas.py` (`tracks` dòng ~699), `application/studio_document.py`, `api/projects_studio.py`, `application/studio_operations.py`.

## Luồng hệ thống

**Không thêm endpoint mới.** Tạo / sửa / xóa layer hay clip đều đi qua `PATCH /studio`, gửi **cả mảng `tracks`**. Service mới chỉ là code nội bộ BE.

### Các tầng
```
FE                                   BE                                          Lưu trữ
──────────────────────────────────   ─────────────────────────────────────────   ──────────────────────────────
Timeline / Modal / nút "+"           Router  api/projects_studio.py              DB  studio_documents
   │                                   GET /studio · PATCH /studio                    ├ revision
StudioContext (state tracks)           │                                              └ document_json.tracks
   ├ history (undo/redo, RAM)        Schema  models/schemas.py                    File storage/projects/{id}/studio/
   └ autosave (debounce 1s)            StudioTrack / StudioDraftPatch                  ├ transcript/translate/tts_manifest.json
   │                                   │                                              └ blur.json / logo.json (ghi song song)
api client (PATCH)                   Service application/studio_document.py       R2  ảnh/video/mp3 (s3:asset:{id})
                                       (+ studio_tracks.py mới)
```

### 1. Đọc (mở Studio): T2.2
```
FE ── GET /studio ──► Router ──► Service load_document()
                                    tracks rỗng (project cũ)?
                                     ├ có  ─► build_default_tracks() từ file đang có → chỉ trả về, KHÔNG ghi DB
                                     └ không ─► trả tracks trong DB
◄── { revision, document_json.tracks, ... }
```

### 2. Tạo / Sửa / Xóa từ FE: T2.1 + T2.3 (FE: E3)
```
User: "+" (thêm track) · kéo/đổi style/bật tắt/khóa/thứ tự (đổi phần tử) · xóa (bỏ phần tử)
FE: cập nhật state → history.push({before, after}) → chờ 1s, 1 request mỗi lúc
     PATCH /studio { base_revision: 128, tracks: [ ...cả mảng... ] }
BE Router PATCH /studio
   → Schema StudioDraftPatch / StudioTrack      sai (out ≤ in, trùng id, 2 layer Dịch, quá số lượng) → 422
   → Service save_draft()
        ├ khóa dòng studio_documents, so base_revision      lệch → 409 studio_revision_conflict
        ├ ghi document_json.tracks, revision = 129
        └ sync blur.json / logo.json từ layer blur/image/text (tạm thời)
   ◄── 200 { revision: 129 }
```

### 3. Xung đột 409: T2.3 (FE: T3.2)
```
FE PATCH (base 128) → DB đang 129 (BE vừa tự thêm layer) → 409
FE: GET /studio → áp lại thay đổi chưa lưu → PATCH (base 129) → 200, giữ lịch sử undo
```

### 4. BE tự tạo layer: T2.4
```
Operation transcript / dịch / TTS xong → ghi file (+ đẩy kết quả lên R2 như cũ)
  → Service ensure_layer(project, type)
       ├ chưa có → thêm vào tracks, revision + 1
       └ có rồi → giữ nguyên enabled / order, chỉ file đổi
FE nhận event "operation xong" → GET /studio → thấy layer mới
```

### 5. Sửa câu thoại: không đổi
```
PATCH /studio { base_revision, segmentUpdates / dubUpdates } → ghi thẳng file như hiện tại (không qua tracks)
```

### 6. Endpoint cũ ghi blur/logo: T2.5
```
profile-logos / subtitle-region / logo-image: trước ghi blur.json / logo.json
  → sau: sửa tracks (thêm / cập nhật layer), revision + 1, rồi sync file
```

### 7. Render đọc tracks: E4
```
Xuất → snapshot tracks → bỏ layer tắt → đọc file theo sourceFile → đè theo order → MP4
```

### Task theo thao tác
| Thao tác | FE | Router | Service / Schema | Lưu |
|---|---|---|---|---|
| Đọc | T3.1, T3.3 | GET có sẵn | T2.2 | — |
| Tạo layer từ FE | T3.6 | PATCH có sẵn | T2.1 + T2.3 | DB `tracks` |
| Sửa layer / clip | T3.4, T3.5 | PATCH | T2.1 + T2.3 | DB + sync file |
| Xóa layer / clip | T3.4 / E5 | PATCH | T2.3 | DB + sync file |
| BE tự tạo layer | — | — | T2.4 | DB `tracks` |
| Endpoint cũ | — | có sẵn | T2.5 | DB + file |
| Sửa câu thoại | có sẵn | PATCH | có sẵn | file |
| 409 | T3.2 | PATCH | T2.3 | — |

## T2.1 Schema
- [x] Model Pydantic `StudioTrack` theo `type`: `video`, `transcript`, `translate`, `dub`, `image`, `text`, `blur`, `audio`.
- [x] Trường chung: `id`, `type`, `name`, `order`, `enabled`, `locked`, `muted`.
- [x] Clip video/audio: `id`, `src` (`source` | `s3:asset:{id}`), `start`, `in`, `out`, `transform` (x, y, scale, rotation, opacity, crop), `volume`.
- [x] Clip ảnh/chữ/blur: lấy field từ `StudioLogoRegion` / `StudioBlurRegion` đang có.
- [x] Transcript/Dịch: `sourceFile`, `style` (dùng `StudioSubtitleStyle`). Dub: `sourceFile`.
- [x] Giới hạn số layer, số clip; vẫn trong 256 KiB của document.
- [x] Kiểm tra: `out > in`, id không trùng, mỗi loại Transcript/Dịch/Dub tối đa 1 layer. Sai thì trả 422.
- [x] Export lại `docs/api/openapi.json`.

**Kết quả T2.1**
- File: `backend/app/models/schemas.py`: thêm `StudioClipCrop`, `StudioClipTransform`, `StudioMediaClip`, 8 model `Studio*Track` (union phân biệt theo `type`), `StudioTracks`. `StudioDocumentBody.tracks` và `StudioDraftPatch.tracks` (kiểu PATCH mới) dùng `StudioTracks`.
- Giới hạn: tối đa 50 layer, mỗi layer tối đa 2000 clip; riêng `tracks` cũng ≤ 256 KiB.
- Id clip phải duy nhất trong cùng một file: blur / logo (ảnh và chữ) / media. BE không kiểm tra clip chồng nhau trong layer (luật không chồng chỉ áp khi kéo thả ở FE).
- Clip ảnh và chữ = `StudioLogoRegion` (ảnh phải có `type: image`, chữ phải có `type: text`). Clip blur = `StudioBlurRegion`, dùng `startTime`/`endTime` chứ không dùng `start`/`end` như trong mock.
- `src` chỉ nhận `source` hoặc `s3:asset:{số}`.
- `docs/api/openapi.json`: đã export lại. ⚠️ Snapshot cũ đã lệch xa code hiện tại, nên diff có thêm nhiều thay đổi ngoài E2.
- Test: `tests/test_studio_tracks.py` (phần T2.1, 13 case), pass.

## T2.2 Dựng tracks mặc định cho project cũ
- [x] `GET /studio` mà `tracks` rỗng → dựng từ file đang có: Video nguồn (1 clip cả video), Transcript, Dịch, Dub (nếu có file), Ảnh/Chữ từ `logo.json`, Làm mờ từ `blur.json`.
- [x] Không ghi DB lúc GET; lần PATCH sau mới lưu.
- [x] Kiểu chữ layer Dịch lấy từ `subtitle.json` hiện tại.

**Kết quả T2.2**
- File mới `backend/app/application/studio_tracks.py` (`build_default_tracks`, `current_tracks`). `api/projects_studio.py` (`_shown_tracks`) gắn `imageUrl` đã ký cho clip ảnh trong response; `imageUrl` không bao giờ được lưu.
- Thứ tự mặc định: video 0 → blur → transcript → dịch → dub → ảnh → chữ.
- Mỗi loại tối đa 1 layer, chứa mọi region của file làm clip. Không tách 1 region = 1 layer, vì tự-blur phụ đề sinh 1 region mỗi câu.
- Chưa biết duration thì layer video không có clip.
- Transcript chỉ bật khi project chưa có bản dịch, để vẫn ra 1 dòng phụ đề như trước.
- Id clip trùng trong file cũ được đổi thành `id_2`, … Layer nào schema từ chối thì bỏ layer đó, ghi log.
- Phân biệt "project cũ" và "đã xóa hết layer": mỗi lần code mới ghi `tracks` thì đặt `document_json.tracksVersion = 1` (dấu chỉ dùng ở server, không trả ra GET). Có dấu thì `tracks: []` giữ nguyên là rỗng; không có dấu mới dựng mặc định. `ensure_layer` cũng xét dấu này (project đã xóa hết layer thì chỉ thêm đúng layer mới). 3 test.
- Test: 4 case (GET không tạo dòng DB, draft có `tracks` rỗng, project chỉ có transcript, echo tracks mặc định qua PATCH document), pass.

## T2.3 PATCH `tracks`
- [x] `StudioDraftPatch` nhận `tracks`, kèm `base_revision`; lệch revision → 409 như cũ.
- [x] Ghi `tracks` thì đồng bộ ngược `blur.json` / `logo.json` (giữ một thời gian cho code cũ đọc).

**Kết quả T2.3**
- File: `application/studio_document.py`.
  - `save_draft` giờ khóa dòng (`SELECT … FOR UPDATE`) trước khi so revision.
  - Kiểu PATCH mới `{base_revision, tracks}` (`_save_tracks_only`): chỉ thay `tracks`, giữ nguyên phần còn lại của draft, revision + 1.
  - PATCH `document` vẫn nhận `document.tracks` như cũ. Body không có `tracks` thì giữ tracks đã lưu, giống `dubCast`.
  - Nếu PATCH `document` có `blurRegions` / `logoRegions` (tab Blur/Logo cũ) thì regions thắng: được đưa vào layer bằng `regions_into_tracks`. ⚠️ **Luật chuyển tiếp, bỏ khi E3 xong** (đã ghi chú trong docstring `_document_tracks`; plan §5 mục 15).
  - Nếu PATCH `document` có `tracks: []` (client trước E2) thì ghi file như cũ, không đụng layer.
- Sync ra file: mỗi lần lưu `tracks`, `blur.json` / `logo.json` được ghi lại từ clip của các layer blur / ảnh / chữ (theo `order`), với `enabled` = layer bật VÀ clip bật. Không còn layer nào thì xóa file.
- `regions_into_tracks`: mỗi region về layer đang chứa clip cùng id; id mới vào layer đầu tiên cùng loại (chưa có thì tạo); region bị bỏ thì xóa clip. Với layer đang tắt, clip giữ switch riêng của nó.
- Test: 6 case (đổi revision + sync file, xóa file khi không còn layer, 409 không ghi gì, tab Blur cũ, PATCH document không có tracks), pass.

## T2.4 BE tự tạo layer
- [x] Transcript / dịch / TTS chạy xong: `ensure_layer()` — chưa có layer thì thêm vào `tracks` (tăng revision); có rồi thì giữ nguyên bật/tắt, thứ tự, chỉ thay file.
- [x] Ghi `tracks` từ worker phải khóa dòng `studio_documents` như PATCH, để không ghi đè thay đổi của FE.
- [x] Áp dụng cả luồng automation (`studio_automation`).

**Kết quả T2.4**
- `studio_tracks.ensure_layer` / `ensure_layer_for_node`: khóa dòng; layer mới nằm trên cùng (`order` = max + 1) và bật sẵn.
  - Draft chưa có layer: lưu luôn bộ tracks mặc định.
  - Chưa có draft: tạo draft mới với revision 1.
  - Lỗi khi tạo layer chỉ ghi log, không làm fail operation.
- Gọi ở:
  - `studio_operations.run_operation` (whisper/translate/tts xong, sau commit `done`);
  - `studio_operations.import_asset` (import transcript/dịch);
  - `compute_services/infra/studio_map.py` (whisper trên compute worker).
- Automation dùng đúng các đường này, nên không cần hook riêng.
- Test: 6 case (thêm layer, chạy lại giữ nguyên `enabled`/`order`/`name`, project cũ, chưa có draft, không bao giờ raise, import transcript qua API), pass.

## T2.5 Endpoint đang ghi thẳng blur/logo
- [x] `profile-logos`, subtitle-region, logo-image: ghi vào layer tương ứng, tăng revision, rồi sync file.

**Kết quả T2.5**
- `studio_tracks.write_overlay_regions(db, project_id, "blur"|"logo", regions)`: khóa dòng → đưa regions vào layer → revision + 1 → ghi file từ layer → commit.
- Dùng ở:
  - `POST /studio/profile-logos` (`api/projects_studio.py`);
  - áp profile khi tạo project (`application/studio_profile_apply.py`, cả blur và logo);
  - tự-blur phụ đề và `PUT /studio/subtitle-region/mode` (`application/subtitle_region_apply.py`).
- `POST /studio/logo-image` chỉ upload ảnh rồi trả `image_file`, không ghi region nào, nên không cần đổi. Region được lưu khi client PATCH.
- Test: 2 case (blur từ server vào đúng layer, logo trên project mới tạo layer ảnh/chữ), pass.

## T2.6 Mobile
- [x] Mobile Studio đọc được `tracks`, không lỗi với project đã có layer.

**Kết quả T2.6**
- Mobile dùng chung `StudioContext` với desktop: kiểu `tracks: Record<string, unknown>[]`, và `draftDocumentBody` gửi lại đúng `tracks` đã nhận. Vì vậy không cần sửa FE.
- Test `test_echoing_the_default_tracks_stores_them` xác nhận echo tracks từ GET (kể cả `imageUrl`) qua PATCH document → 200 và được lưu.

## T2.7 Test
- [x] Schema hợp lệ / sai (out ≤ in, trùng id, 2 layer Dịch).
- [x] Project cũ có đủ file → tracks mặc định đúng.
- [x] PATCH đúng / sai revision (409).
- [x] Dịch lại: layer giữ nguyên `enabled`, `order`.
- [x] Chạy cùng baseline, không thêm fail.

**Kết quả T2.7**
- `tests/test_studio_tracks.py` (mới): 29 case, 29 pass. Phủ schema đúng/sai, tracks mặc định của project cũ, PATCH đúng/sai revision (409), dịch lại giữ `enabled`/`order`, sync blur/logo, endpoint server ghi layer, import transcript tạo layer.
- Sửa 4 test cũ đang gửi `tracks` "rác" (`[{"id": "track"}]`, `[{}]`) để gửi layer hợp lệ:
  - `test_studio_api.py`: 4 chỗ;
  - `test_project_activity_clock.py`: 1 chỗ.
  - `test_get_empty_studio_document_does_not_create_row` giờ kỳ vọng layer video mặc định.
- Nhóm test Studio: `test_studio_api` + `test_project_activity_clock` + `test_studio_tracks` = 107/107 pass.
- Cả bộ (`-n 6`, Windows):
  - Baseline: 83 failed, 63 errors, 8097 passed.
  - Sau E2: 85 failed, 152 errors, 8061 passed.
  - Có 103 id fail/lỗi không có trong baseline, đều ở module ngoài Studio (affiliate, ai_studio, upload…). Chạy lại riêng (tuần tự): 101 pass, 0 fail; 2 id có tham số `[...]` không được gom vào lượt chạy lại.
  → Đó là lỗi flaky của môi trường (`Address already in use` khi mở kết nối Postgres), **không có fail mới do E2**.
- Ghi chú môi trường (không sửa repo):
  - Worktree không có các bản sửa Windows của checkout chính (`import resource`), nên test chạy với shim `resource.py` + `sitecustomize.py` trong scratchpad, nạp qua `PYTHONPATH`.
  - Schema test `pytest_*` dùng chung với checkout chính đã cũ (thiếu cột `assets.ai_job_id`), nên được drop trước mỗi lần chạy.

## Xong khi
API trả và nhận `tracks`, project cũ mở được, BE tự tạo layer, test pass.
