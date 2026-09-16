# Giấu tên nhà cung cấp TTS khỏi F12

> Trạng thái: **NGHIÊN CỨU — chưa sửa code gì cả.** Chờ lệnh rõ ràng mới làm.
> Ngày: 2026-09-16

---

## 1. Vấn đề bạn thấy

Mở F12 → tab Network:

```
GET /api/tts/providers
[{ "id": "edge",  "name": "Cơ bản" },
 { "id": "vbee",  "name": "Phổ Biến" },
 { "id": "vbee_community", "name": "Cộng Đồng" },
 { "id": "vibi",  "name": "4kstudio" }]

GET /api/tts/voices?provider=vbee&language_code=vi
```

Phần `name` (nhãn hiển thị) **đã được che rồi**. Phần `id` thì vẫn là tên thật
của hãng: `vbee`, `vibi`, `elevenlabs`. Đó là chỗ rò.

Nhưng khi dò cả hệ thống thì `id` **không phải chỗ rò to nhất**. Có 2 chỗ khác
còn tệ hơn: người lạ **không cần đăng nhập** cũng lấy được danh sách đầy đủ tên
hãng.

---

## 2. Hiện tại code đã làm đúng được gì

`backend/app/pipeline/tts_providers/__init__.py:30-36` — đã tách sẵn "id nội bộ"
và "nhãn sản phẩm":

```python
_PICKER_PROVIDERS = (
    ("edge", "Cơ bản"),
    ("vbee", "Phổ Biến"),
    ("vbee_community", "Cộng Đồng"),
    ("vibi", "4kstudio"),
)
```

`frontend/src/features/studio/ttsProviderLabel.ts` cũng chỉ hiển thị nhãn.
Ý tưởng "không nêu tên hãng" đã có sẵn — chỉ là làm nửa chừng: mới che phần
**chữ người dùng nhìn thấy**, chưa che phần **dữ liệu máy trao đổi**.

Một điểm may mắn: `frontend/src/api/types.ts:323` khai báo
`export type TtsProvider = string` — không phải union type cứng. Nghĩa là đổi id
không làm vỡ hàng loạt type ở frontend.

---

## 3. Bản đồ chỗ rò rỉ — xếp theo mức độ ồn ào

| # | Chỗ rò | File | Ai xem được | Công sửa |
|---|--------|------|-------------|----------|
| 1 | `/openapi.json`, `/docs`, `/redoc` mở công khai. Enum `TTSProvider` liệt kê đủ 6 id: `edge, elevenlabs, vbee, vbee_community, vibi, vibi_community` | `backend/app/main.py:352-361` (không truyền `docs_url=None`); enum ở `backend/app/domain/workflows.py:16-23` | **Ai cũng được, không cần login** | 1 dòng |
| 2 | `/api/tts/sample` **không có auth**. Gọi `?provider=xxx` → lỗi trả về liệt kê hết registry: `TTS provider không hỗ trợ: 'xxx'. Hỗ trợ: 'edge', 'elevenlabs', 'vbee', ...` | `backend/app/api/projects.py:111-150` + `tts_providers/__init__.py:17-24` | **Ai cũng được, không cần login** | 1 dòng |
| 3 | `preview_url` trong danh sách giọng là **link CDN của hãng**, trình duyệt phát trực tiếp → tên miền hiện nguyên trong tab Network | `vbee.py:349` (`item.get("demo")`), `vibi.py:532`, `elevenlabs.py:130`; FE dùng ở `VoiceSelectDropdown.tsx:118-122` | User đã login | Trung bình |
| 4 | `id` trong `/api/tts/providers`, query `?provider=vbee`, field `tts_provider` trong payload project/studio | `projects.py:78-108`, `project_presenters.py:311`, `projects_studio.py:78-79` | User đã login | **Lớn** (xem mục 4) |
| 5 | Thông báo lỗi có tên hãng, trả thẳng về HTTP 400 `{"code":"tts_failed","message":"..."}`: `"Vbee lỗi: ..."`, `"Không lấy được danh sách giọng Vibi"`, `"ElevenLabs trả về file rỗng"`, `"Chưa cấu hình VBEE_APP_ID / VBEE_TOKEN"` | `vbee.py` (148,159,173,187,224,233,254,277,282,328), `vibi.py` (158,169,179,187,201,429,434,486,501), `elevenlabs.py` (35,75,80,82,123) | User đã login (dễ ép lỗi) | Nhỏ |
| 6 | `/api/billing/pricing` trả `pricing_key: "tts.vbee"` và `provider: "vbee"` | `backend/app/api/billing.py:316-355`; bảng giá gốc `billing_pricing.py:65-121` | User đã login | Nhỏ |
| 7 | File ngôn ngữ nằm trong bundle JS: key `studio.dub.provider.vbee`, `...vibi`, `...elevenlabs` | `frontend/src/i18n/locales/vi.json:277-281` và `:3390-3393`, `en.json` tương tự | Ai tải bundle cũng thấy | Nhỏ (đi kèm #4) |
| 8 | Chính **mã giọng** cũng lộ hãng: `hn_female_ngochuyen_full_48k-fhg` là định dạng riêng của Vbee, search Google ra ngay | Dữ liệu lấy từ API hãng | User đã login | **Rất lớn / gần như không đáng làm** |

**Kết luận nhanh:** #1 và #2 nghiêm trọng hơn hẳn thứ bạn phát hiện, vì không
cần tài khoản. Nên sửa trước, và rẻ hơn nhiều.

---

## 4. Vì sao đổi `id` không đơn giản như tưởng

`id` không chỉ nằm trong 1 response. Nó là **khoá lưu trong database** và đi
xuyên suốt hệ thống:

- Lưu DB: `tts_provider` trên project, localization item, studio operation
  (`models/schemas.py`, `models/localization.py`)
- Lưu trong JSON blob của Studio Settings Profile (`dub.provider`)
- Dùng làm khoá tính tiền: `studio_operations.py:63-71` map
  `("tts","vbee") → "tts.vbee"`, bảng giá `billing_pricing.py`
- Dùng để tra provider chạy thật: `provider_for(name)` tra `_REGISTRY` theo
  `cls.name`
- Danh sách free: `free_tier.py:28`
- Enum `TTSProvider` trong `domain/workflows.py`

Grep ra **231 chỗ có `tts_provider`/`ttsProvider` trong 60 file**.

→ Có 2 hướng, và hướng "đổi thẳng id" là hướng **đắt và rủi ro**:

**Hướng A — đổi thẳng id (KHÔNG khuyến nghị):** phải viết migration Alembic cập
nhật nhiều cột + phải sửa cả JSON blob bên trong (khó, dễ sót), sửa bảng giá,
sửa enum, sửa test. Dự án đang chạy có dữ liệu thật → sai một chỗ là project cũ
không chạy lại được.

**Hướng B — dịch tên ở cửa ra vào (khuyến nghị):** giữ nguyên id nội bộ, thêm
**đúng 1 bảng ánh xạ + 2 hàm** ở lớp API:

```python
# tts_providers/__init__.py — bảng ánh xạ duy nhất
_PUBLIC = {"edge": "p1", "vbee": "p2", "vbee_community": "p3",
           "vibi": "p4", "vibi_community": "p5", "elevenlabs": "p6"}
_INTERNAL = {v: k for k, v in _PUBLIC.items()}

def to_public(internal_id): return _PUBLIC.get(internal_id, internal_id)
def to_internal(public_id): return _INTERNAL.get(public_id, public_id)
```

DB không đổi. Enum không đổi. Bảng giá không đổi. Chỉ dịch lúc trả ra và lúc
nhận vào. Số chỗ phải gọi 2 hàm này: khoảng **8-10 điểm** (3 endpoint TTS,
presenter project, dubProvider, body chạy dub, studio profile, billing quote,
billing pricing) + đổi key i18n + sửa test.

Vẫn không phải "1 dòng", nhưng rẻ hơn hướng A một bậc và **không đụng dữ liệu
cũ**.

---

## 5. Đề xuất — làm theo 3 đợt, dừng được ở bất kỳ đợt nào

### Đợt 0 — gần như miễn phí, chặn người không đăng nhập (làm trước)

1. Tắt docs khi chạy production:
   `FastAPI(..., docs_url=None, redoc_url=None, openapi_url=None)` khi
   `settings.app_env == "production"` (`settings.app_env` đã có sẵn ở
   `config.py:126`).
2. Lỗi `provider_for` đừng liệt kê registry nữa — chỉ nói "provider không hỗ
   trợ", chi tiết ghi vào log server.
3. Bỏ tên hãng khỏi mọi chuỗi `TTSError` mà người dùng đọc được. Ví dụ
   `"Vbee lỗi: ..."` → `"Dịch vụ giọng đọc lỗi: ..."`. Chi tiết vẫn `log.*` ở
   server. (`vibi.py:486` đã làm gần đúng, chỉ còn dính chữ "Vibi".)
4. Cân nhắc thêm auth cho `/api/tts/sample` (hiện đang mở — vừa lộ tên, vừa tốn
   tiền tổng hợp giọng vì ai cũng gọi được).

Xong đợt này là người lạ **không còn lấy được danh sách hãng miễn phí nữa**.
Đây là phần lời nhất trên công bỏ ra.

### Đợt 1 — che `id` (phần bạn hỏi)

Làm theo hướng B ở mục 4. Đổi luôn key i18n `studio.dub.provider.vbee` →
`studio.dub.provider.p2` cho khớp.

Lưu ý: FE còn vài chỗ so sánh id cứng, phải sửa cùng lúc —
`StudioDubConfig.tsx:274` (`provider === 'edge'`),
`MobileDubControls.tsx:74,250`, `TranslationReviewPanel.tsx:95,443,728`,
`SourceReviewPanel.tsx:94`, `LocalizationNodeLab.tsx:19`,
`api/projects.ts:345`.

### Đợt 2 — che `preview_url` (tuỳ chọn, tốn hơn)

Bỏ `preview_url` khỏi response, để FE luôn dùng `/api/tts/sample`
(`VoiceSelectDropdown.tsx:118-122` đã có sẵn nhánh này làm fallback — chỉ cần bỏ
nhánh `preview_url ||`). Đổi lại: backend phải tự tổng hợp giọng mẫu → tốn tiền
và chậm hơn ở lần nghe đầu; sau đó có cache ở `storage/temp/tts_samples`.

Nếu không muốn tốn tiền: viết proxy tải file mẫu của hãng qua backend rồi trả
về. Tốn công hơn nhưng không tốn phí tổng hợp.

---

## 6. Nói thẳng: việc này chỉ "làm khó", không "làm không thể"

Kể cả làm hết 3 đợt, người quyết tâm vẫn suy ra được hãng, vì:

- **Mã giọng** giữ nguyên định dạng của hãng (`hn_female_ngochuyen_full_48k-fhg`),
  search là ra. Muốn giấu phải map sang id mờ và lưu bảng tra — rất tốn công, và
  làm hỏng các project cũ đang lưu mã giọng cũ.
- **Giọng nghe được** — nghe rồi so với demo trên web của hãng là biết.
- Các trường `category`, `age_group` giữ nguyên enum gốc của hãng
  (`vbee.py:340-343` có ghi chú rõ điều này).

→ Nên xác định mục tiêu là **"không lộ trắng trợn / không tra được trong 5
giây"**, đừng đặt mục tiêu "không ai biết được". Đặt mục tiêu sai sẽ dẫn đến làm
đợt 3, đợt 4 rất tốn kém mà lợi ích gần bằng 0.

---

## 7. Cách kiểm chứng sau khi sửa (tiêu chí nghiệm thu)

Chạy khi **chưa đăng nhập**:

```bash
curl -s localhost:8000/openapi.json | grep -iE "vbee|vibi|elevenlabs"   # phải rỗng
curl -s "localhost:8000/api/tts/sample?provider=zzz"                     # không được liệt kê registry
```

Chạy khi **đã đăng nhập**:

```bash
curl -s localhost:8000/api/tts/providers   -H "Authorization: ..." | grep -iE "vbee|vibi"  # rỗng
curl -s localhost:8000/api/billing/pricing -H "Authorization: ..." | grep -iE "vbee|vibi"  # rỗng
```

Thêm **1 test duy nhất** kiểu "response của 3 endpoint TTS không chứa chuỗi
vendor nào" — rẻ, bắt được hồi quy về sau.

Test hiện có sẽ phải sửa theo: `backend/tests/test_tts_providers.py`,
`test_free_tier.py`, `test_projects_api.py`; phía FE
`StudioDubConfig.test.tsx`, `StudioSettingsModal.test.tsx`.

**Nhớ `git stash` lấy baseline pytest trước** — test backend local vốn đã fail
sẵn một số, đừng nhầm thành hồi quy.

---

## 8. Tóm tắt 3 dòng

- Chỗ rò to nhất **không phải** `id` bạn thấy, mà là `/openapi.json` và
  `/api/tts/sample` — hai chỗ này ai cũng gọi được, không cần login.
- Đợt 0 mất khoảng 30 phút và xử lý phần nguy hiểm nhất. Làm trước.
- Che `id` (đợt 1) nên dùng **bảng ánh xạ ở lớp API**, đừng đổi id trong DB —
  231 chỗ dùng, có JSON blob, migration rất dễ sai.

**Chờ bạn chọn: làm đợt 0 thôi, hay 0+1, hay cả 3 đợt.**
