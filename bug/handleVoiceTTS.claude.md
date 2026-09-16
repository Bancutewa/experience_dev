# handleVoiceTTS — Vibi CapCut + filter giọng Nam/Nữ

> Trạng thái: **ĐÃ IMPLEMENT** — chưa commit, bạn đọc diff rồi tự commit.

## Đã làm (11 file)

| File | Thay đổi |
|---|---|
| `tts_providers/__init__.py` | nhãn `4kstudio`, bỏ `vibi_community` khỏi picker (class vẫn register) |
| `tts_providers/vibi.py` | `_PINNED` 6 giọng + `_gender()`, `list_voices` → `_capcut_voices`, `_get` đọc `voice_list`; xoá `_default_voices` (orphan) |
| `tests/test_tts_providers.py` | 6 test mới cho CapCut; shape test cũ chuyển sang community |
| `tests/test_projects_api.py` | picker còn 4 provider |
| `VoiceSelectDropdown.tsx` | 3 nút Tất cả / Nam / Nữ + `voiceGender()` dùng chung |
| `VoiceSelectDropdown.test.tsx` | 2 test cho bộ lọc |
| `StudioDubConfig.test.tsx`, `ttsProviderLabel.ts` | theo nhãn mới |
| `i18n/{vi,en}.json` | `vibi: 4kstudio`, bỏ `vibi_community`, thêm `voiceGender.all` |

**Lệch 1 điểm so với plan:** plan ghi "không thêm key i18n", nhưng các key `filterAll` sẵn có
đều nằm ở feature khác (`voiceReview`, `download`…). Dùng chéo là coupling bẩn, nên thêm
`studio.dub.voiceGender.all` — gộp chung với `male` / `female` sẵn có, đúng 1 key mỗi locale.

**Bug test bắt được:** fallback "tránh picker rỗng" ban đầu nổ ngay cả khi đã có 6 giọng ghim
→ dub tiếng Việt bị chèn thêm giọng English. Đã sửa: fallback chỉ chạy khi danh sách rỗng
hoàn toàn (`vibi.py` `_capcut_voices`).


## Mục tiêu (từ yêu cầu)

1. Picker provider chỉ còn **`4kstudio`**, bỏ hẳn `(Vip 1)` / `(Vip 2)`.
2. `vibi` lấy giọng từ CapCut: `GET /v1/capcut/system-voices?page=1&page_size=30`.
3. Tab lồng tiếng có 3 nút lọc **Tất cả · Nam · Nữ** (như ảnh).
4. 6 giọng CapCut được ghim lên đầu danh sách:
   - Nữ: `Sweet Little Girl` · `Cute Female` · `Giọng nữ phổ thông`
   - Nam: `Confident Male` · `Adam` · `Trung Caha`

## File liên quan (đã đọc)

| File | Vai trò hiện tại |
|---|---|
| `backend/app/pipeline/tts_providers/__init__.py:32-38` | `_PICKER_PROVIDERS` — thứ tự + nhãn picker |
| `backend/app/pipeline/tts_providers/vibi.py` | `list_voices` → `_default_voices` → `_get("default-voices")` → `_map_voices` |
| `backend/app/api/projects.py:90` | `GET /api/tts/voices` |
| `frontend/src/features/studio/VoiceSelectDropdown.tsx` | Dropdown dùng chung cho **cả 4** host (Dub config, Settings modal, Mobile, AddSource) |
| `frontend/src/i18n/locales/{vi,en}.json:280-281` | Nhãn `studio.dub.provider.vibi*` |

---

## ⚠️ Cần chốt trước — ĐÃ CHỐT HẾT

**1. ~~Endpoint synthesize cho voice_id CapCut~~ — ĐÃ TEST OK.** (user test, tạo được)
- Request URL
https://api.vibi.pro/v1/text-to-speech/7102355709945188865
{"id":"695a00a0-ed58-4fe5-a5bd-2bfa6c7d1852","status":"pending"}
Request URL
https://api.vibi.pro/v1/history/695a00a0-ed58-4fe5-a5bd-2bfa6c7d1852
{
    "id": "695a00a0-ed58-4fe5-a5bd-2bfa6c7d1852",
    "user_id": "e6eee8fa-36dc-404f-8fe7-247cccf90c20",
    "status": "processing",
    "progress": 0,
    "provider": "capcut",
    "text": "tôi đang test",
    "voice_id": "7102355709945188865",
    "model_id": "capcut",
    "name": "tôi đang t",
    "metadata": {
        "voice_settings": {
            "speed": 1,
            "pitch": 0
        },
        "language_code": "vi",
        "export_transcript": false,
        "voice_name": "Cute Female"
    },
    "result": null,
    "characters_used": 13,
    "credits_deducted": 1,
    "error": null,
    "detail_error": null,
    "created_at": "2026-09-15T10:25:55.963293Z",
    "updated_at": "2026-09-15T10:25:55.968072Z"
}

**→ ĐÃ GIẢI QUYẾT: `synthesize` không phải sửa gì.** Đối chiếu data trên với code:
- `POST /v1/text-to-speech/{voice_id}` đúng y endpoint `vibi.py:141` đang gọi, voice_id CapCut ăn bình thường.
- `GET /v1/history/{id}` khớp `_poll_until_ready`; `status` lowercase nhưng code đã `.upper()` (dòng 185).
- `"provider": "capcut"` / `"model_id": "capcut"` là Vibi **tự suy ra từ voice_id** → payload
  `_create_task` giữ nguyên, không cần gửi thêm field nào.
- `metadata.language_code: "vi"` khớp đúng field code đang gửi (dòng 133).

**2. `gender` rỗng ở giọng `sami` — CHỐT: làm theo đề xuất bên dưới.** (làm như bạn đề xuất đi bro)
Trong response mẫu, 4/6 giọng ghim có `"gender": ""`:
`Cute Female`, `Sweet Little Girl`, `Giọng nữ phổ thông`, `Confident Male`.
Chỉ `Adam` và `Trung Caha` (platform `11labs`) có `gender` + tag `male`/`female`.
→ Nếu không xử lý, 4 giọng ghim biến mất khỏi tab Nam và tab Nữ.
→ **Đề xuất (mặc định mình sẽ làm):** bảng ghim tự khai luôn gender (mình biết chắc 6 giọng này);
giọng còn lại lấy `gender` API, rỗng thì dò tag `male`/`female`, vẫn rỗng thì chỉ hiện ở tab "Tất cả".

**3. Phân trang / lọc ngôn ngữ.** (làm như bạn đề xuất đi bro)
`total: 479`, `has_more: true`, mà response không thấy param lọc `language`.
→ **Đề xuất:** gọi 1 lần `page_size=100`, lọc `language == "vi"` phía mình, cắt còn 30 (giữ `_CURATED_LIMIT` cũ).

Bổ sung 2 thứ tìm được khi đọc code (lần save trước ghi đè mất đoạn này):
- Lang **đã** được truyền sẵn: `projects.ts:344` (`?language_code=`) → `projects.py:90` →
  `services/tts.py:23` → `vibi.py:229`. Chỗ lọc nằm ở `_map_voices` (Python), không phải gửi lên
  Vibi — comment `vibi.py:37-40` ghi rõ Vibi bỏ qua mọi param ngôn ngữ. Nên giữ nguyên pattern đó.
- ⚠️ **`Adam` có `"language": "en"`**, không phải `vi`. 5/6 giọng ghim là `vi`, riêng Adam là `en`.
  Lọc cứng `vi` là **mất Adam khỏi danh sách ghim** → luật: giọng trong `_PINNED` **bỏ qua lọc
  ngôn ngữ**, chỉ phần còn lại mới lọc. (Model 11labs/sami đa ngữ, nhãn `language` mô tả giọng
  chứ không phải thứ nó đọc được.)

---

## Task breakdown

### BE-1 · Picker chỉ còn "4kstudio"
`tts_providers/__init__.py`: đổi nhãn `("vibi", "4kstudio")`, **xoá dòng `vibi_community`** khỏi
`_PICKER_PROVIDERS`.
Vẫn giữ nguyên class `VibiCommunityTTSProvider` đã `@register_provider` — y hệt cách `elevenlabs`
đang làm (comment dòng 30-31): project/profile nào đã lưu `vibi_community` vẫn đọc được giọng,
chỉ là không cho chọn mới nữa.
**Không đụng** `domain/workflows.py`, `application/studio_operations.py`, `services/free_tier.py`
— id vẫn còn sống, xoá là vỡ dữ liệu cũ.
- verify: `GET /api/tts/providers` trả 4 mục, mục cuối là `{"id":"vibi","name":"4kstudio"}`.

### BE-2 · `vibi.list_voices` đọc catalog CapCut
Trong `vibi.py`:
- `_get()` hiện `return response.json().get("voices")` — CapCut trả key **`voice_list`**,
  nên sửa thành `.get("voices") or .get("voice_list") or []` (1 dòng, không phá `vbee`/shared-voices).
- `list_voices` gọi `self._get("capcut/system-voices", {"page": 1, "page_size": 100})` thay cho
  `_default_voices`.
- `_map_voices` map thêm cho shape CapCut: `category`/`age_group` CapCut không có → `None`;
  `language_code` lấy `language`; `gender` theo quy tắc ở mục ⚠️2.
- `_default_voices` / `_shared_voices` / `_VIBI_SEARCH_TERMS` / `_HOT_SORT` **giữ nguyên** —
  `vibi_community` vẫn đang xài.
- Sửa docstring đầu file (dòng 1-16): đang ghi "upstream engine (`provider` → elevenlabs)" và
  "`list_voices` trả về ElevenLabs premade voices" — thay đổi này làm 2 câu đó sai (history thật
  trả `provider: "capcut"`). Chỉ sửa 2 câu đó, không viết lại cả docstring.
- **Không đụng `synthesize` / `_create_task` / `_poll_until_ready` / `_download`** — đã xác nhận chạy đúng.
- verify: thêm 1 test vào `tests/test_tts_providers.py` dùng sẵn helper `_vibi(monkeypatch, gets=[...])`,
  feed đúng JSON mẫu trong yêu cầu, assert `list_voices()` trả đủ 6 giọng ghim đúng thứ tự + đúng gender.

### BE-3 · Ghim 6 giọng lên đầu
Ngay trong `vibi.py`, 1 hằng số cạnh `_CURATED_LIMIT`:
```python
# Ghim theo voice_id, thứ tự này là thứ tự hiện ở picker. Gender khai tay vì
# CapCut trả "" cho giọng `sami` (xem plan).
_PINNED = (
    ("7252594014782755330", "female"),  # Sweet Little Girl
    ("7102355709945188865", "female"),  # Cute Female
    ("7264854897953083905", "female"),  # Giọng nữ phổ thông
    ("7102355803792740865", "male"),    # Confident Male
    ("7369525170723099153", "male"),    # Adam
    ("7491607775621943824", "male"),    # Trung Caha
)
```
Sort `voices` theo index trong `_PINNED` (không có thì đẩy về cuối), rồi mới cắt `limit`.
Làm ở **BE chứ không FE**: 4 host FE dùng chung 1 dropdown, làm 1 chỗ là xong cả 4.
- verify: test ở BE-2 đã phủ.

### FE-1 · Hàng lọc Tất cả · Nam · Nữ
Chỉ sửa **`VoiceSelectDropdown.tsx`** (dropdown dùng chung → tự động có ở Dub config, Settings
modal, Mobile, AddSource).
- Thêm `const [genderFilter, setGenderFilter] = useState<'all'|'male'|'female'>('all')`.
- Nối vào `filteredVoices` (dòng 66-72) — dùng lại đúng biểu thức gender đã có ở dòng 298:
  `v.gender || v.labels?.gender?.toLowerCase()`, khỏi viết helper mới.
- Render 3 nút ngay dưới ô search (dòng ~282), style theo nút sẵn có trong file.
- Reset `genderFilter` về `'all'` khi đóng panel, chung chỗ với `setSearchQuery('')` dòng 231.
- i18n: dùng lại key **có sẵn** `studio.dub.voiceGender.male` = "Nam", `.female` = "Nữ";
  "Tất cả" dùng lại `filterAll` đang có trong `vi.json`. **Không thêm key mới.**
- Hàng lọc chỉ render khi có ít nhất 1 giọng khai gender — provider nào không có gender thì
  không hiện 3 nút chết.
- verify: thêm case vào `VoiceSelectDropdown.test.tsx` — 3 giọng (male/female/không gender),
  bấm "Nam" chỉ còn 1 row, bấm "Tất cả" đủ 3 row.

### FE-2 · Nhãn provider
`i18n/locales/vi.json` + `en.json` dòng 280-281: `"vibi": "4kstudio"`, **xoá key `vibi_community`**
(BE không gửi nữa; nếu record cũ còn gửi thì `ttsProviderLabel` đã tự fallback về `item.name`).
Sửa comment ví dụ ở `ttsProviderLabel.ts:5`.
Sửa fixture + assert trong `StudioDubConfig.test.tsx:34-35,157-158`.
- verify: `npm test -- StudioDubConfig` xanh.

---

## Ngoài phạm vi (cố tình không làm)

- Không xoá `VibiCommunityTTSProvider`, không xoá enum `VIBI_COMMUNITY`, không đụng bảng giá
  `("tts","vibi_community")` — dữ liệu cũ còn tham chiếu.
- Không thêm avatar `image_url` vào row (response CapCut có, nhưng yêu cầu không nhắc) →
  cần thì nói, thêm sau 1 dòng `<img>`.
- Không làm lazy-load / phân trang vô hạn 479 giọng — 30 giọng + ô search hiện đủ dùng.
- Không đổi icon ⭐ trong ảnh (dropdown hiện dùng ✓ cho dòng đang chọn) — nếu muốn ⭐ cho
  6 giọng ghim thì nói, BE gửi thêm cờ `pinned` là xong.

## Thứ tự chạy đề xuất

`BE-1` → `BE-2` + `BE-3` (chung 1 file, 1 lượt) → `pytest tests/test_tts_providers.py` →
`FE-1` → `FE-2` → `npm test -- VoiceSelectDropdown StudioDubConfig`.

Lưu ý khi chạy test BE: theo baseline đã biết, pytest local fail sẵn một mớ — so bằng
`git stash` trước khi kết luận có regression hay không.
