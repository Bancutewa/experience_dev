# Giấu tên nhà cung cấp TTS khỏi F12

> Trạng thái: **bước 1 + 2 + 3 đã làm xong** (2026-09-16).
> Bước 4 (`/api/health`, chuỗi lỗi, `preview_url`) chưa làm.
>
> Đã bỏ `_HIDDEN_ALIASES`: `elevenlabs` và `vibi_community` không có id công
> khai, project cũ dùng 2 cái đó vẫn chạy nhưng vẫn lộ tên hãng.

## Vấn đề

`/api/tts/providers` trả `id` là tên thật của hãng (`vbee`, `vibi`, `elevenlabs`).
Nhãn `name` đã che rồi, nhưng `id` thì chưa. Mở F12 là thấy.

## Cách làm

Giữ nguyên tên hãng ở **trong** (DB, bảng giá, registry), chỉ đổi tên ở **ngoài**
(HTTP). Thêm 1 cột id công khai vào bảng picker:

```python
# tts_providers/__init__.py
_PICKER_PROVIDERS: tuple[tuple[str, str, str], ...] = (
    # tên hãng (nội bộ)   id công khai   nhãn hiển thị
    ("edge",            "basic",      "Cơ bản"),
    ("vbee",            "standard",   "Phổ Biến"),
    ("vbee_community",  "community",  "Cộng Đồng"),
    ("vibi",            "4kstudio",   "4kstudio"),
)
```

`elevenlabs` và `vibi_community` **không** có trong bảng này: chúng vẫn chạy được
(mọi id lạ đi thẳng qua), nhưng vẫn hiện tên hãng. Chấp nhận, vì không ai chọn mới
được 2 cái đó nữa.

Rồi 2 hàm dịch qua lại:

- `public_provider("vbee")` → `"standard"` — dùng khi **trả ra**
- `internal_provider("standard")` → `"vbee"` — dùng khi **nhận vào**

**DB không đổi, bảng giá không đổi, không cần migration.**

---

## API trả `provider` ra ngoài — phải dịch sang id công khai

| API | Field | File |
|---|---|---|
| `GET /api/tts/providers` | `id` | `tts_providers/__init__.py` → `list_supported_providers()` |
| `GET /api/projects/{id}` | `automation_plan.dub.provider` | `api/project_presenters.py:219` |
| `GET /api/projects/{id}` | `localization_variants[].tts_provider` | `api/project_presenters.py:311` |
| `GET /api/projects/{id}/studio` | `document.dubProvider` | `api/projects_studio.py:79` |
| `GET /api/studio-profiles` | `config.dub.provider` | `api/studio_profiles.py` → `_profile_json()` |
| `GET /api/billing/pricing` | `provider`, `pricing_key` (`tts.vbee`) | `api/billing.py:353,358` |
| `GET /api/billing/charges` | `pricing_key` | `services/billing_charges.py:99,150` |
| `POST /api/billing/quote` | `pricing_key` (trong response) | `api/billing.py:303` |

## API nhận `provider` vào — phải dịch về tên hãng

| API | Field | File |
|---|---|---|
| `GET /api/tts/voices?provider=` | query `provider` | `api/projects.py:91` |
| `GET /api/tts/sample?provider=` | query `provider` | `api/projects.py:112` |
| `POST /api/projects/{id}/studio/operations` | `options.provider` (node `tts`) | `models/schemas.py:181` |
| `POST /api/projects` + `/projects/upload` | `automation_plan.dub.provider` | `models/schemas.py:865` |
| `POST /api/projects/{id}/localization/source-review` | `tts_provider` | `models/schemas.py:1040` |
| `POST /api/projects/{id}/localization/translation-review` | `tts_provider` | `models/schemas.py:1108` |
| `POST /api/billing/quote` | `provider` | `api/billing.py:81` |
| `POST/PUT /api/studio-profiles` | `config.dub.provider` | blob tự do, FE gửi sao lưu vậy |

**Lưu ý:** cho phép nhận **cả 2** (id công khai và tên hãng cũ). Nếu chỉ nhận id
công khai thì profile đã lưu từ trước sẽ hỏng.

## Chỗ khác cũng lộ tên hãng (không phải field `provider`)

| Chỗ | Nội dung |
|---|---|
| `GET /api/health` (**không cần login**) | key `edge_tts`, `elevenlabs` |
| Thông báo lỗi trả về HTTP 400 | `"Vbee lỗi: ..."`, `"Không lấy được danh sách giọng Vibi"`, `"ElevenLabs trả về file rỗng"` — `vbee.py`, `vibi.py`, `elevenlabs.py` |
| `list_supported_provider_names()` | dùng trong message lỗi validate → liệt kê đủ 6 tên hãng |
| `preview_url` trong danh sách giọng | là link CDN của hãng, trình duyệt phát thẳng (`vbee.py:349`, `vibi.py:532`) — cách xử lý đã chốt, xem Bước 4 |

---

## Frontend bắt buộc sửa theo

Backend đổi id mà FE không đổi là **UI hỏng**:

| File | Chỗ |
|---|---|
| `api/projects.ts:345` | default `'edge'` |
| `features/studio/StudioDubConfig.tsx:274` | `provider === 'edge'` |
| `features/studio/mobile/MobileDubControls.tsx:74,250` | default `'vbee'`, `=== 'edge'` |
| `components/TranslationReviewPanel.tsx:95,443,728` | `'edge'`, `'elevenlabs'` |
| `components/SourceReviewPanel.tsx:94` | `'edge'` |
| `components/LocalizationNodeLab.tsx:19` | `'edge'` |
| `i18n/locales/vi.json:277-281` + `en.json` | key `studio.dub.provider.vbee` → `.standard` … |
| `i18n/locales/*.json` (`wallet.*.tts.*`) | key `tts.vbee` → `tts.standard` |
| `components/wallet/chargeFormat.ts:25-29` | map icon theo `tts.vbee` |
| `components/wallet/usagePricingCatalog.ts:15` | `HIDDEN_PRICING_KEYS` chứa `tts.elevenlabs` |

---

## Thứ tự làm

1. **Bước 1** — `tts_providers/__init__.py` + `api/projects.py`
   → `/api/tts/providers`, `/tts/voices`, `/tts/sample` hết lộ.
2. **Bước 2** — FE + i18n, để UI chạy lại đúng.
3. **Bước 3** — các API còn lại ở 2 bảng trên (project, studio, profile, billing).
   `pricing_key` cũng dịch lúc trả ra: `tts.edge → tts.basic`,
   `tts.vbee → tts.standard`, `tts.vibi → tts.4kstudio`. DB giữ nguyên;
   `/api/admin/billing/*` vẫn dùng key thật vì admin quản lý bảng giá theo key đó.
4. **Bước 4** (chưa làm) — `/api/health`, chuỗi lỗi, `preview_url`.

### Bước 4 — cách xử lý `preview_url` (đã chốt)

**Không proxy link của hãng.** Tự tạo sẵn file nghe thử bằng chính giọng đó, lưu
ở mình, rồi trả link nội bộ.

- Bỏ hẳn field `preview_url` khỏi response `/api/tts/voices`
  (`vbee.py:349`, `vibi.py:532`, `elevenlabs.py:130`).
- FE tự rơi về `/api/tts/sample?provider=…&voice=…` — nhánh này **đã có sẵn** ở
  `VoiceSelectDropdown.tsx:118-122`, chỉ cần bỏ đoạn `preview_url ||`.
- `/api/tts/sample` đã cache ở `storage/temp/tts_samples`, nên mỗi giọng chỉ tốn
  tiền tổng hợp đúng 1 lần.
- Nên có script chạy trước (pre-warm) sinh sẵn mẫu cho toàn bộ giọng trong picker,
  để lần nghe đầu không bị chờ.

Làm xong thì tab Network chỉ còn link của mình, không còn tên miền hãng nào.

## Kiểm tra

```bash
# chưa đăng nhập
curl -s localhost:8000/api/health | grep -iE "vbee|vibi|elevenlabs"

# đã đăng nhập
curl -s localhost:8000/api/tts/providers   -H "Authorization: ..." | grep -iE "vbee|vibi"
curl -s localhost:8000/api/billing/pricing -H "Authorization: ..." | grep -iE "vbee|vibi"
```

Cả 3 lệnh phải ra **rỗng**.

Test cần sửa theo: `tests/test_tts_providers.py:831`, `test_free_tier.py`,
`test_projects_api.py`; FE `StudioDubConfig.test.tsx`, `StudioSettingsModal.test.tsx`.
Nhớ `git stash` lấy baseline pytest trước — test backend local vốn đã fail sẵn một số.

## Giới hạn

Làm xong vẫn không giấu được hoàn toàn: **mã giọng** giữ nguyên định dạng của hãng
(`hn_female_ngochuyen_full_48k-fhg`), search Google là ra. Mục tiêu chỉ là "không
lộ trắng trợn", không phải "không ai biết được".
