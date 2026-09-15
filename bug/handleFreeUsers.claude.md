# Free-tier gating — chống cheat nhiều tài khoản để xài credit tặng

> Trạng thái: **KẾ HOẠCH — chờ review, chưa code.**
> Skill: ponytail (full) + karpathy-guidelines.

---

## 1. Nghiên cứu: lỗ hổng thật sự nằm ở đâu

### Hiện tại đã có sẵn (không cần làm lại)

| Lớp chặn | Code | Chặn được gì |
|---|---|---|
| Gộp email về 1 hòm thư | `app/core/email_canonical.py:26` `canonicalize_email` | `a.b+1@gmail.com` = `ab@gmail.com` → dot/plus trick vô dụng |
| Allowlist domain | `AUTH_EMAIL_ALLOWED_DOMAINS` (mặc định gmail/outlook/yahoo/icloud) | domain rác, mail tạm |
| Bắt verify email mới tặng credit | `app/api/auth.py:454`, `:613` — `grant_signup_bonus` gọi **sau** khi verify | bot đăng ký hàng loạt không lấy được credit |
| Chống đăng ký dồn dập theo IP | `app/services/auth_rate_limit.py` + bảng `auth_rate_events` | farm nhanh từ 1 IP |
| Idempotent 1 lần/user | `users.signup_bonus_granted` | xin bonus 2 lần |

### Lỗ hổng còn lại

Vector duy nhất còn sống: **người thật tạo nhiều Google/Gmail account thật**. Rẻ (vài phút/account),
không bot được vì vướng verify + rate limit, nhưng vẫn lời nếu 20k credit đủ xuất 1 video sạch.

Chặn cứng vector này (device fingerprint, SĐT, KYC) = đắt, sai oan user thật, và luôn bị lách.
→ **Hướng đã chốt: không chặn, mà làm cho output free "không dùng thương mại được"** — logo + giọng
thương hiệu. Cheat bao nhiêu account cũng vẫn ra video có watermark.

### Đòn bẩy ops (0 dòng code, nhắc để cân nhắc)

`payment_settings.signup_bonus_credits` / `signup_bonus_validity_days` admin sửa được. Hạ 20k xuống,
hoặc rút hạn dùng, là cách rẻ nhất để giảm thiệt hại — độc lập với kế hoạch dưới đây.

---

## 2. Định nghĩa "user miễn phí"

Yêu cầu: *"check lịch sử giao dịch, không có giao dịch = user miễn phí"*.

Lưu ý: bonus đăng ký **cũng** đẻ 1 dòng `wallet_transactions` (`type='signup_bonus'`,
`app/services/wallet.py:1245`). Nên nếu hiểu "không có dòng nào" theo nghĩa đen thì mọi user đều không
phải free. Định nghĩa đúng ý là: **chưa từng nạp tiền**.

```python
# app/services/free_tier.py
def is_free_user(db: Session, user_id: int) -> bool:
    """Chưa từng nạp credit lần nào → tài khoản miễn phí."""
    return not db.query(
        db.query(WalletTransaction.id)
        .filter(
            WalletTransaction.user_id == user_id,
            WalletTransaction.type == TX_TYPE_TOPUP,
        )
        .exists()
    ).scalar()
```

1 query `EXISTS`, không cache, không cột mới, không migration. Đã có index
`ix_wallet_transactions_user_created`.

> Hệ quả cố ý: nạp 1 lần (dù nhỏ nhất) là thoát free vĩnh viễn. Nếu muốn "hết credit mua → tụt lại free" thì đổi điều kiện, nhưng sẽ phạt cả khách cũ đã trả tiền — không khuyến nghị.
--> Nhưng dù gì người dùng đã từng nạp rồi => KHÔNG PHẢI free user => OK, hết. Nếu xài hết thì mua tiếp. => OK.

---

## 3. Ba luật free-tier và điểm chốt chặn

Mỗi luật đúng **một** chỗ, tất cả nằm ở backend. FE chỉ sửa đúng 1 việc (T3b) — xem §9.

| Luật | Chốt chặn | File |
|---|---|---|
| Chỉ được chọn `edge` để lồng tiếng | `_validate_create()` — cửa duy nhất của cả tạo thủ công lẫn automation | `app/application/studio_operations.py:546` |
| Picker chỉ hiện "Cơ bản" | `GET /api/tts/providers` lọc list | `app/api/projects.py:78` |
| Danh sách giọng chỉ trả về giọng `edge` | `GET /api/tts/voices` ép `provider="edge"` | `app/api/projects.py:87` |
| Nghe thử: vá cache bypass (xem §3.1 — **không** gắn auth) | `GET /api/tts/sample` chuẩn hoá `language` trước khi hash | `app/api/projects.py:93` |
| Logo giữa màn hình | `_dispatch_render()` — đường render thật sự duy nhất | `app/application/studio_operations.py:709` |

> **Đã cắt khỏi scope (bạn chốt):** chèn giọng thương hiệu *"Bạn đang sử dụng dịch và lồng tiếng bởi
> 4kstudio"* vào cuối video + đè lên 1 segment ngẫu nhiên ở giữa. Bỏ luôn cả 2 vị trí, tức là bỏ toàn
> bộ phần audio watermark. Free-tier giờ còn **2 luật**: chỉ giọng `edge`, và logo giữa màn hình.

### 3.1 Ba endpoint TTS đang **public** (không có `Depends(get_current_user)`)

`/api/tts/providers`, `/api/tts/voices`, `/api/tts/sample` hiện ai gọi cũng được. Hệ quả:

- **`/tts/voices`** — chỉ lộ tên giọng, không tốn tiền. Nhưng nếu chỉ lọc `providers` mà quên cái này,
  free user gõ tay `?provider=vibi` vẫn lấy được full danh sách giọng Vip → **phải ép `edge` luôn** thì
  mới đúng câu "chỉ trả về giọng edge".
- **`/tts/sample`** — cái này **tổng hợp thật** qua provider trả tiền. Cache theo
  `md5(provider_voice_language_text)`, mà `language` là tham số tự do và text rơi về tiếng Việt cho mọi
  giá trị lạ → `?language=x1`, `?language=x2`, … là **vô hạn key khác nhau, mỗi key 1 lần synthesize**.
  Lỗ này tồn tại **độc lập với free-tier** (không cần tài khoản nào cả).

#### ⚠️ Đính chính: `/tts/sample` FE **CÓ** gọi

Bản trước mình ghi "FE không gọi endpoint này" — **sai**. FE gọi ở
`frontend/src/features/studio/VoiceSelectDropdown.tsx:108` (nút loa nghe thử mỗi giọng), viết URL thẳng
nên grep theo tên hàm không ra. **Không được xoá endpoint, và không được gắn auth cẩu thả:**

```ts
const audioUrl = voiceItem.preview_url || `/api/tts/sample?provider=...&voice=...&language=...`
const audio = new Audio(audioUrl)   // ← thẻ Audio KHÔNG gửi header Authorization
```

Auth của app là **Bearer-only** (`app/api/deps.py:32` dùng `HTTPBearer`, không có cookie session), còn
`new Audio(url)` thì trình duyệt không đính token → thêm `Depends(get_current_user)` = nút nghe thử
**401 chết hẳn**. Phân biệt rõ:

| Endpoint | FE gọi bằng gì | Gắn auth được không |
|---|---|---|
| `/tts/providers`, `/tts/voices` | `apiRequest()` — có gắn `Bearer` (`src/api/client.ts:101`) | ✅ được |
| `/tts/sample` | `new Audio(url)` thô | ❌ **không**, sẽ 401 |

Thêm một dữ kiện làm nhẹ rủi ro: giọng VIP (vbee/vibi/elevenlabs) đều trả kèm `preview_url` của chính
vendor, và FE ưu tiên `voiceItem.preview_url ||` → **nghe thử giọng VIP đi thẳng CDN của vendor, không
qua backend mình**. Giọng `edge` thì không có `preview_url` (`EDGE_DEFAULT_VOICES`) nên mới rơi vào
`/tts/sample` — mà edge miễn phí 100%, spam cũng không mất xu nào.

**ĐÃ CHỐT: B1.** (Yêu cầu của bạn: không động vào FE.)

- **B1 — ✅ chốt: chỉ vá cache key, giữ endpoint public (2 dòng, FE 0 dòng).**

  ```python
  target_lang = language if language in sample_texts else "vi"
  text = sample_texts[target_lang]
  key = hashlib.md5(f"{provider}_{voice}_{target_lang}_{text}".encode("utf-8")).hexdigest()
  ```

  Sau khi vá, tập file cache là hữu hạn (`provider × voice × 3 ngôn ngữ`), mỗi file synthesize đúng 1
  lần rồi phục vụ từ đĩa mãi mãi → hết đường đốt tiền. Không gate theo user vì endpoint này không có
  danh tính, **và gate cũng chẳng chặn được gì**: `preview_url` của vendor là URL public, ai cũng mở
  được, mình không kiểm soát.

- **B2 — ❌ loại: gate thật theo user.** Phải sửa `VoiceSelectDropdown` (`new Audio(url)` → fetch kèm
  `Authorization` → `URL.createObjectURL(blob)`, ~10 dòng) thì backend mới thêm được
  `Depends(get_current_user)`. Loại vì đụng FE, mà đổi lại chỉ chặn thêm được việc nghe thử — giọng VIP
  vẫn nghe được qua `preview_url` public của vendor.

Riêng `/tts/providers` + `/tts/voices` thì thêm `Depends(get_current_user)` an toàn (đi qua `apiRequest`,
có token sẵn). Ai chưa đăng nhập → 401, đúng vì hai endpoint đó chỉ Studio dùng.

Vì sao đúng những chỗ này:

- `create_operation()` là caller duy nhất của `_validate_create`, và **cả 2** đường vào
  (`api/projects_studio.py:204` thủ công, `studio_automation_runner.py:197` automation) đều đi qua nó.
  Một guard phủ hết.
- `_dispatch_render()` là nơi duy nhất dựng job render trong production. (Nhánh render local trong
  `run_operation()` ở `studio_operations.py:1176` **chỉ còn test gọi** — `create_operation` luôn return
  sớm sau `_dispatch_render` với node `render`. Kế hoạch này không đụng vào nó; nêu ra để biết, không
  xoá.)

---

## 4. File mới: `backend/app/services/free_tier.py` (~35 dòng)

Toàn bộ logic free-tier ở 1 file, 2 hàm public.

```python
"""Free-tier branding: ghim logo 4kstudio vào giữa khung bản render của user miễn phí."""

BRAND_DIR = "brand"                       # storage/brand/ — PHẢI nằm trong storage root
LOGO_FILE = "4kstudio-free-watermark.png"

def is_free_user(db, user_id) -> bool: ...        # §2

def add_watermark(render_config: dict, logo_paths: list[str]) -> None:
    """Ghim logo 4kstudio vào giữa khung, suốt thời lượng video."""
```

### 4.1 `add_watermark` — logo giữa màn hình

```python
FREE_LOGO_REGION = {
    "type": "image", "imageFile": LOGO_FILE,
    "x": "center", "y": "center",
    "scale": 0.25, "opacity": 70, "enabled": True,   # không set endTime → suốt video
}
```

`render_config["logo_regions"].append(FREE_LOGO_REGION)` **và** `logo_paths.append(<đường dẫn logo>)`,
cùng ở cuối list. Quan trọng: worker `_stage_logos()` (`compute_services/render/run.py:300`) ghép
`logo_paths[i]` với `imageFile` của region ảnh thứ `i` **theo thứ tự** — append cả hai ở cuối nên chỉ số
vẫn khớp.

---

## 5. Sửa `editor.py` để có "center" thật (≈8 dòng)

`_append_logo_regions()` hiện chỉ nhận `x`/`y` là **tỉ lệ góc trên-trái**
(`app/pipeline/editor.py:450`, `:517`). Canh ngang thì tính được (`0.5 - scale/2`), canh dọc thì
**không**, vì chiều cao logo do `scale=w:-1` quyết định lúc chạy.

```python
def _overlay_expr(value, frame: str, size: str) -> str:
    """Toạ độ overlay: "center" hoặc tỉ lệ 0..1 của khung."""
    if value == "center":
        return f"({frame}-{size})/2"
    return f"min(max({frame}*{float(value):.4f}\\,0)\\,{frame}-{size})"
```

Trong vòng lặp: đổi `x = float(region.get("x", 0.05))` thành giữ nguyên giá trị khi là `"center"`, rồi
dựng `overlay=x='{_overlay_expr(x,'W','w')}':y='{_overlay_expr(y,'H','h')}'`. Region cũ (số) chạy ra
đúng chuỗi filter như trước — không đổi hành vi.

> Phương án 0-dòng nếu không muốn đụng editor: `x = 0.5 - scale/2`, `y = 0.45` — chính giữa ngang,
> xấp xỉ dọc. Chọn cái nào cũng được, nhưng yêu cầu ghi rõ "ở **giữa** màn hình" nên mình đề xuất bản
> center thật.

---

## 6. Asset: tạo trước, để trong `storage/brand/`

**Phải** nằm trong `storage/` — `LocalStorage.resolve()` chỉ giải được storage_key tương đối với
storage root; file ngoài root sẽ sinh key rác `projects/<id>/source/<name>` và worker fetch về 404.
(Nên **không** dùng `assets/logo.png` ở repo root.)

| File | Vai trò |
|---|---|
| `backend/app/static/brand/4kstudio-free-watermark.png` | **bản gốc, commit vào repo** — VPS `git pull` là có |
| `storage/brand/4kstudio-free-watermark.png` | bản runtime, tự sinh từ bản trên lần render free đầu tiên |

**Vì sao phải có 2 chỗ mà không chỉ commit thẳng vào `storage/`:** worker kéo input theo *storage key*,
mà `LocalStorage` chỉ key được path nằm dưới storage root — nên lúc chạy file **bắt buộc** ở trong
`storage/`. Nhưng `storage/` là runtime data, `.gitignore` chặn `/storage/` và CLAUDE.md ghi rõ "không
commit". Nên bản gốc nằm cạnh `app/static/fonts/` (21 file TTF đã track sẵn — đúng tiền lệ của repo),
và `_storage_logo()` copy sang `storage/brand/` lần đầu cần tới.

Hệ quả tốt: **không phải copy tay lên server nữa**, và bản trong `storage/` **được ưu tiên** nếu có —
nên ops muốn thay logo riêng thì thả file vào đó, khỏi build lại, khỏi đụng repo.

**Thiếu file thì sao?** → **rơi về logo dạng chữ** (bạn đề xuất, đã làm ở T6). Region `type: "text"`
không cần file nào cả — worker tự vẽ PNG từ chữ "4kstudio" bằng font bundled trong
`app/static/fonts` (Pillow default nếu thiếu font). Nên **không có đường nào ra được video sạch**:
xoá asset cũng chỉ làm mark xấu đi, không mất.

Phụ thu ngoài dự tính: text region có `strokeWidth` → chữ trắng viền đen, **đọc được trên cả nền sáng
lẫn nền tối**. Đây đúng là cái lo mình nêu ở T0 với logo-12 màu trắng tinh.
👉 **Cần chốt:** giữ "bỏ qua + warning", hay để render fail cho chắc? Mình đề xuất giữ warning.
(Bonus: nhờ vậy test hiện tại không có file brand nên không bị đổi kết quả.)

---

## 7. Diff dự kiến

| File | Việc | Ước lượng |
|---|---|---|
| `backend/app/services/free_tier.py` | **mới** — 2 hàm ở §4 | ~35 |
| `backend/app/application/studio_operations.py` | `_validate_create`: chặn provider ≠ edge; `_dispatch_render`: 2 dòng gọi free_tier | ~10 |
| `backend/app/pipeline/editor.py` | `_overlay_expr` + dùng nó | ~8 |
| `backend/app/api/projects.py` | 3 endpoint TTS: thêm auth + ép `edge` cho free user (§3.1) | ~15 |
| `backend/tests/test_free_tier.py` | **mới** | ~40 |
| `frontend/src/features/studio/StudioDubConfig.tsx` | T3b — fallback provider | ~6 |
| `frontend/src/features/studio/StudioSettingsModal.tsx` | T3b — fallback provider | ~8 |
| `frontend/src/features/studio/StudioDubConfig.test.tsx` | T3b — 1 test | ~10 |

Chèn vào `_dispatch_render` (sau vòng build `logo_paths`, dòng `:769`):

```python
if free_tier.is_free_user(db, project.user_id):
    free_tier.add_watermark(render_config, logo_paths)
```

Chèn vào `_validate_create`, nhánh `elif payload.node == "tts":`:

```python
if payload.options.get("provider", "edge") != "edge" and free_tier.is_free_user(db, project.user_id):
    raise AppError(
        "free_user_edge_only",
        "Tài khoản miễn phí chỉ dùng được giọng Cơ bản. Nạp credit để mở khoá giọng khác.",
    )
```

Dùng code riêng `free_user_edge_only` thay vì `_invalid` (= `studio_operation_invalid` dùng chung) để
sau này cần phân biệt lỗi này với lỗi validate khác thì có sẵn, không phải so chuỗi message.

Ba endpoint TTS trong `app/api/projects.py` (§3.1) — cùng một khuôn:

```python
@router.get("/tts/providers")
def list_tts_providers(user=Depends(get_current_user), db=Depends(get_db)):
    items = tts_service.list_providers()
    if free_tier.is_free_user(db, user.id):
        return [p for p in items if p["id"] in FREE_PROVIDERS]     # FREE_PROVIDERS = ("edge",)
    return items


@router.get("/tts/voices")
def list_tts_voices(provider="edge", language_code=None, user=..., db=...):
    if free_tier.is_free_user(db, user.id):
        provider = allowed_provider(provider)   # ép, không báo lỗi — FE khỏi phải biết
    ...


@router.get("/tts/sample")            # GIỮ public — new Audio() không gửi token (§3.1)
def get_tts_sample(provider="edge", voice=..., language="vi"):
    target_lang = language if language in sample_texts else "vi"     # ← vá cache bypass
    text = sample_texts[target_lang]
    key = hashlib.md5(f"{provider}_{voice}_{target_lang}_{text}".encode("utf-8")).hexdigest()
    ...
```

Ép thay vì ném 403 để FE không đổi dòng nào: picker tự chỉ còn "Cơ bản", và request cũ lỡ còn nhớ
`provider=vibi` cũng chạy êm bằng giọng Cơ bản.

---

## 8. Kiểm chứng (tiêu chí done)

1. `pytest -q tests/test_free_tier.py` — mới:
   - `is_free_user` True khi chỉ có `signup_bonus`, False sau khi có `topup`.
   - free user → `logo_regions` có thêm region `"center"`, `logo_paths` có thêm đúng 1 path.
   - user đã nạp → cả hai list y nguyên.
   - `_overlay_expr(0.05,'W','w')` ra đúng chuỗi filter cũ (không regress region số).
2. `pytest -q tests/test_studio_render_compute_dispatch.py tests/test_studio_api.py tests/test_studio_logo.py`
   — **so với baseline `git stash` trước khi kết luận regression** (local đang fail sẵn một số test).
3. Gọi tay bằng token của account chưa nạp: `GET /api/tts/voices?provider=vibi` phải trả về **giọng
   edge**; không token → 401. `GET /api/tts/sample?language=rác1` và `?language=rác2` phải ra **cùng
   một file cache** (lần 2 không gọi vendor) — và **nút loa nghe thử trong Studio vẫn kêu**.
4. Chạy tay 1 project bằng account chưa nạp: video ra có logo giữa khung suốt thời lượng, picker giọng
   chỉ còn "Cơ bản".
5. Lặp lại với account đã nạp: không logo, picker đủ 5 giọng, `?provider=vibi` trả đúng giọng vibi.

---

## 9. Cố ý **không** làm (YAGNI)

- Không thêm cột `is_free` / `plan` vào `users` — 1 query EXISTS là đủ, thêm cột là thêm migration +
  thêm một nguồn sự thật nữa để lệch.
- Không cache `is_free_user` — mỗi render 1 query, chưa đo thấy chậm.
- **Không sửa frontend — trừ đúng 1 chỗ (T3b).** Vẫn không badge khoá, không tooltip mời nạp tiền,
  không thêm `is_free_user` vào `/api/auth/me` (kế hoạch Gemini có bước này — cố ý bỏ). Ngoại lệ duy
  nhất là cái **bug lộ ra do chính T3**: mặc định của Studio là `vbee`, mà free user chỉ được trả về
  `edge` → `<select value="vbee">` không có option nào khớp → **ô chọn giọng trống trơn**. Lọc ở API
  không tự chữa được cái này, buộc phải sửa FE.
- Không đụng nhánh render local (`run_operation`) — chỉ test gọi.
- Không chặn ở `/api/billing/quote` — chốt chặn thật là `create_operation`; quote lọt qua rồi create từ
  chối, user free không mất credit.
- Không fingerprint thiết bị / SMS OTP — đắt, sai oan, vẫn lách được.
- **Không chèn giọng thương hiệu vào audio** — bạn đã cắt khỏi scope (§3). Kéo theo: không cần file
  `.wav`, không cần `pick_overlay_start`/`add_brand_voice`, không đụng `dub_segments`.

## 10. Câu hỏi cần bạn chốt trước khi code

1. ~~**Thiếu asset logo** → warning-và-bỏ-qua hay fail render?~~ → **đã có lựa chọn thứ ba, tốt hơn cả
   hai: rơi về logo chữ** (bạn đề xuất). Không skip, không fail, và không tồn tại đường ra video sạch.
2. ~~Export không lồng tiếng có chèn giọng quảng cáo không?~~ → **moot**, đã bỏ phần giọng.
3. **Profile cũ đã lưu giọng Vip**: user free bấm chạy sẽ bị từ chối kèm thông báo — chấp nhận, hay
   muốn tự động rớt về `edge`?
4. `scale=0.25`, `opacity=70` cho logo — ok hay muốn số khác?
5. ~~`/api/tts/sample`: B1 hay B2?~~ → **đã chốt B1** (không động FE).

Câu 1, 3, 4 chưa chốt → §11 **tạm chạy theo phương án mình đề xuất**, đánh dấu `[GIẢ ĐỊNH]` ở đúng
checklist bị ảnh hưởng. Bạn đổi ý thì chỉ sửa đúng mấy dòng đó, không lan ra task khác:

| # | Giả định đang áp dụng | Ảnh hưởng tới |
|---|---|---|
| ~~1~~ | ~~Thiếu asset logo → bỏ qua~~ → đã chốt: **rơi về logo chữ** | T6 (xong) |
| 3 | Profile cũ lưu giọng Vip → **từ chối** kèm thông báo, không tự rớt về edge | T2.2 |
| 4 | Logo `scale=0.25`, `opacity=70` | T6.2 |

---

# 11. Task breakdown

Thứ tự thực thi. Mỗi mốc 🔖 là một điểm commit sạch — chạy được, test xanh, review được độc lập.

| Task | Nội dung | Phụ thuộc | Ước lượng |
|---|---|---|---|
| T0 | Chuẩn bị asset logo (thủ công/ops) | — | 10 phút |
| T1 | `free_tier.is_free_user` | — | 30 phút |
| T2 | Chặn TTS provider ≠ edge | T1 | 30 phút |
| T3 | Lọc `/tts/providers` + `/tts/voices` | T1 | 30 phút |
| T4 | Vá cache bypass `/tts/sample` | — | 20 phút |
| 🔖 | **Commit 1 — "chặn giọng VIP cho free user"** | T1-T4 | |
| T5 | `editor.py`: hỗ trợ toạ độ `"center"` | — | 30 phút |
| T6 | `free_tier.add_watermark` | T1, T5 | 45 phút |
| T8 | Đấu nối vào `_dispatch_render` | T6 | 30 phút |
| 🔖 | **Commit 2 — "gắn logo 4kstudio cho free user"** | T5, T6, T8 | |
| T9 | Kiểm thử end-to-end + đối chiếu baseline | tất cả | 45 phút |

> **T7 (`pick_overlay_start` + `add_brand_voice`) đã huỷ** — bạn cắt phần giọng thương hiệu khỏi scope.
> Giữ nguyên số hiệu T8/T9 để khỏi lệch với các chỗ tham chiếu.

---

## T0 — Chuẩn bị asset logo

> Thủ công, không phải code. Làm trước để T6 có cái mà test tay.

- [x] Tạo `storage/brand/`
- [x] Bỏ vào `storage/brand/4kstudio-free-watermark.png` — copy từ
      `C:\4Kstudio_logo_Folder\File Ảnh Tách Nền\4Kstudio_logo-12.png`
- [x] PNG **nền trong suốt**: 5212×1055, 8-bit RGBA (colorType=6) ✔ bề rộng ≥ 1000px ✔
- [x] Logo **đục 100%** ✔ (đo pixel: RGB trung bình = 255,255,255)
- [x] **Không** commit — `git check-ignore` xác nhận dính `.gitignore:15 /storage/` ✔
- [ ] ⚠️ **Tồn đọng, chuyển sang T6.2:** bản này tỉ lệ **4.94:1** (rất ngang) và **màu trắng tinh**.
      Ở `scale=0.25` ra 480×97px trên video 1080p ngang, 270×55px trên short dọc — mỏng; và trắng trên
      nền sáng sẽ mờ/tàng hình. Bạn chốt giữ logo-12, nên cần **tăng `scale` lên 0.35–0.4** ở T6.2.
      (Bản `logo-14` 2.24:1 màu xanh nõn chuối không bị 2 vấn đề này, nếu sau đổi ý.)
- [x] ~~Ghi vào doc deploy: file phải copy tay lên server~~ → **không cần nữa**: bản gốc đã commit vào
      `backend/app/static/brand/`, code tự seed sang `storage/brand/`. VPS `git pull` là có. Xem §6.

**Done khi:** ✅ file đã có trong `storage/brand/`, nền trong suốt, bề rộng ≥ 1000px.

---

## T1 — `free_tier.is_free_user`

- [x] Tạo `backend/app/services/free_tier.py` (26 dòng)
- [x] ~~Khai báo các hằng ở §4~~ → dời sang T6: `BRAND_DIR`/`LOGO_FILE` chỉ `add_watermark` dùng, khai
      báo ở T1 là hằng chết
- [x] Viết `is_free_user(db, user_id)` — EXISTS trên `wallet_transactions.type == 'topup'` (§2)
- [x] Tạo `backend/tests/test_free_tier.py` (50 dòng)
- [x] Test: user chỉ có `signup_bonus` → `True`
- [x] Test: user có thêm 1 dòng `topup` → `False`
- [x] Test: user không có dòng nào (chưa từng nhận bonus) → `True`
- [x] **Thêm:** test `topup` của user khác không làm lệch kết quả (canh đúng cái filter `user_id`)
- [x] `pytest -q tests/test_free_tier.py` → **4 passed in 0.23s** ✔

**Done khi:** ✅ 4 test xanh. Chỉ đụng 2 file mới, không sửa file cũ nào (`git status` xác nhận).

---

## T2 — Chặn TTS provider ≠ edge

- [x] Sửa `_validate_create` (`studio_operations.py:566`), nhánh `elif payload.node == "tts":` — guard
      đặt **trước** `_dependency` (authorization trước validation)
- [x] `[GIẢ ĐỊNH 3]` Từ chối bằng `AppError("free_user_edge_only", ...)` — **không** tự rớt về edge
- [x] Thêm `FREE_PROVIDERS: tuple[str, ...] = ("edge",)` vào `free_tier.py` (T2 + T3 cùng dùng).
      **Là tuple chứ không phải chuỗi đơn** (bạn yêu cầu): thêm provider miễn phí sau này chỉ cần
      thêm vào tuple, không phải sửa chỗ nào khác. Phần tử đầu là cái để rơi về khi request xin
      provider không được phép. Có 3 test ghim đúng tính chất đó.
- [x] Test: free user + `provider="vibi"` → raise `free_user_edge_only`
- [x] Test: free user + `provider="edge"` → qua
- [x] Test: user đã nạp + `provider="vibi"` → qua
- [x] Test: `authorization_source="automation_plan"` cũng bị chặn
- [x] `pytest -q tests/test_free_tier.py` → **8 passed**; 4 file studio → **166 passed = đúng baseline** ✔

### ⚠️ Phát sinh: guard làm vỡ 16 test cũ (đã xử lý)

Fixture `conftest.grant_credits` chỉ tạo `CreditLot`, **không** ghi dòng ledger nào — trạng thái production không bao giờ có (top-up thật ghi cả hai). Nên mọi user test đều là free, và 16 test đang dùng giọng VIP bị guard chặn.

Đã thử và **loại** 2 cách:
- Sửa thẳng `grant_credits` cho ghi thêm dòng `topup` → vỡ chỗ khác: `test_download_analyze_billing.py`,
  `test_download_media_billing.py`, `test_billing_charges_api.py` có ~160 chỗ đụng `WalletTransaction`,
  nhiều chỗ assert `.count() == 0`.
- Sửa tay 16 test → diff to, lặp.

Cách đã chọn (**5 chỗ**, không magic):
- `conftest.py`: thêm helper `mark_paid_user(db_session, user_id)` — ghi 1 dòng `topup`. **Không** đụng
  `grant_credits`.
- `test_studio_operations.py` + `test_studio_operations_api.py`: gọi helper trong 3 hàm dựng project
  (`_source_project` ×2, `_automation_project`), lấy session bằng `object_session(project)` nên không
  phải đổi chữ ký.
- `test_studio_operations.py::test_rate_zero_pre_handoff_releases_charge_without_wallet_movement`:
  `assert count() == 0` → `assert count() == ledger_before`. Giữ nguyên ý "thao tác này không làm
  chuyển động ví", chỉ bỏ giả định "bảng rỗng".

**Done khi:** ✅ 8 test free_tier xanh; 4 file studio **166 passed**, đúng bằng baseline đo trước khi sửa.

> Ghi chú: `test_studio_contract.py::test_whisper_contract_returns_json_result` đỏ — đã `git stash`
> kiểm chứng: **đỏ sẵn trên cây sạch**, không liên quan (lỗi `fake_transcribe()` thiếu `on_progress`).

---

## T3 — Lọc `/tts/providers` + `/tts/voices`

- [x] `list_tts_providers`: thêm `Depends(get_current_user)` + `Depends(get_db)`, lọc còn `edge` khi free
- [x] `list_tts_voices`: thêm auth, **ép** `provider = "edge"` khi free (không ném lỗi)
- [x] Test: free user gọi `/api/tts/providers` → đúng 1 phần tử `edge`
- [x] Test: free user gọi `/api/tts/voices?provider=vibi` → service nhận `"edge"`, không phải `"vibi"`
- [x] Test: user đã nạp → đủ 5 provider, `?provider=vibi` forward đúng `"vibi"`
- [x] Test: không token → 401 cho cả 2 endpoint
- [ ] Kiểm tra bằng mắt: FE `StudioDubConfig` vẫn render được list 1 phần tử, không vỡ layout → **để T9**

Test giọng dùng `monkeypatch` lên `tts_service.list_voices` rồi assert **đối số provider** thay vì
assert kết quả — endpoint thật sẽ gọi mạng ra vendor, test không được phép.

**Phát sinh:** 2 test cũ gọi 2 endpoint này **không kèm token** nên ăn 401:
`test_projects_api.py::test_tts_provider_list` và `::test_tts_voice_list_uses_server_side_provider`.
Đã đổi `api_client` → `authed_client` + `mark_paid_user` (cả hai assert *góc nhìn tài khoản đã nạp*:
một cái đòi đủ 5 provider, một cái đòi forward `elevenlabs`).

**Done khi:** ✅ `test_free_tier.py` **13 passed**; gộp 6 file đã đụng → **238 passed**, không đỏ mới.
**Không** sửa file nào trong `frontend/`.

---

## T4 — Vá cache bypass `/tts/sample`

> Độc lập với free-tier. Làm luôn vì cùng file.

- [x] Chuẩn hoá `target_lang` trước khi hash (§7), dùng `target_lang` thay `language` trong khoá md5
- [x] **Thêm:** truyền `target_lang` vào cả `SpeechRequest` — khoá cache phải phủ đúng những gì thật sự quyết định output, không thể hash một đằng gọi vendor một nẻo
- [x] **Giữ nguyên** endpoint public — không thêm `Depends` (sẽ 401 nút nghe thử, §3.1)
- [x] Test: `?language=rác1` rồi `?language=rác2` → vendor bị gọi **đúng 1 lần**, còn **1 file** cache
- [x] Test: `?language=en` và `?language=vi` vẫn ra 2 file khác nhau
- [x] Test: gọi **không token** vẫn 200 (canh đúng chuyện endpoint phải ở lại public)
- [ ] Thử tay trong Studio: bấm nút loa cạnh mỗi giọng → vẫn phát tiếng → **để T9**

Với `vi`/`en`/`zh` thì `target_lang == language` nên **khoá md5 không đổi** → cache cũ trên server vẫn
dùng được, không phải sinh lại.

Test stub `provider_for` bằng fake provider rồi đếm số lần synthesize — không được để test gọi vendor thật.

**Done khi:** ✅ `test_free_tier.py` **16 passed**; gộp 6 file → **241 passed**, không đỏ mới.

---

## T3b — FE: đừng để ô chọn giọng trống

> Bổ sung sau khi bạn phát hiện: mặc định là `vbee` (Phổ Biến), free user chỉ được trả `edge`
> → `<select value="vbee">` không có option khớp → hiển thị trống, không tự fill "Cơ bản".

- [x] Tìm gốc: `Studio.tsx:284` `useState<TtsProvider>("vbee")` — default cứng là provider trả phí
- [x] `StudioDubConfig.tsx`: thêm effect — provider đang chọn không nằm trong list trả về thì rơi về
      `providers[0]`
- [x] `StudioSettingsModal.tsx`: **cùng bug, cùng cách sửa** — modal cũng có list provider riêng
- [x] Không phải đụng phần chọn giọng: effect auto-pick voice sẵn có đã tự chọn lại khi provider đổi
- [x] Test: list chỉ trả `edge` + provider đang là `vbee` → `onProviderChange('edge')`, UI hiện "Basic"
- [x] `npx vitest run src/features/studio` → **301 passed** (30 file)
- [x] `npm run build` (typecheck + build) → pass

Sửa theo kiểu **tổng quát chứ không phải vá riêng free-tier**: điều kiện là "lựa chọn hiện tại không
có trong danh sách được phục vụ". Nhờ vậy nó chữa luôn một bug có sẵn — `elevenlabs` vẫn đăng ký trong
`_REGISTRY` nhưng đã bị bỏ khỏi `_PICKER_PROVIDERS`, nên project cũ lưu `elevenlabs` cũng đang hiện ô
trống y hệt.

**Done khi:** ✅ 301 test FE xanh, build pass.

---

## 🔖 Commit 1 — "chặn giọng VIP cho free user" (T1–T4 + T3b) — SẴN SÀNG

Diff: **6 file sửa + 2 file mới**.

| File | Loại |
|---|---|
| `backend/app/services/free_tier.py` | mới — `is_free_user`, `FREE_PROVIDERS`, `allowed_provider` |
| `backend/tests/test_free_tier.py` | mới — 16 test |
| `backend/app/application/studio_operations.py` | guard trong `_validate_create` |
| `backend/app/api/projects.py` | 3 endpoint TTS |
| `backend/tests/conftest.py` | thêm helper `mark_paid_user` (không sửa `grant_credits`) |
| `backend/tests/test_studio_operations.py` | fixture + 1 assertion |
| `backend/tests/test_studio_operations_api.py` | fixture |
| `backend/tests/test_projects_api.py` | 2 test đổi sang `authed_client` + paid |
| `frontend/.../StudioDubConfig.tsx` + `.test.tsx` | T3b — fallback provider + 1 test |
| `frontend/.../StudioSettingsModal.tsx` | T3b — fallback provider |

Chỗ đáng soi khi review: 1 assertion trong test người khác viết bị sửa
(`test_rate_zero_pre_handoff_releases_charge_without_wallet_movement`), lý do ở phần T2.

---

## T5 — `editor.py` hỗ trợ toạ độ `"center"`

- [x] Thêm `_overlay_expr(value, frame, size)` (§5)
- [x] `_append_logo_regions` gọi `_overlay_expr` **ngay trong khối `try` cũ** — giá trị rác vẫn ném
      `ValueError` đúng chỗ cũ bắt, region vẫn bị `continue`, không đổi hành vi
- [x] `overlay_f` rút còn 1 dòng: `f"overlay=x='{x_expr}':y='{y_expr}'{enable_expr}"`
- [x] Test: `_overlay_expr(0.05, "W", "w")` ra **đúng chuỗi cũ** (không regress region toạ độ số)
- [x] Test: `_overlay_expr("center", "H", "h")` → `(H-h)/2`
- [x] Test: toạ độ rác → raise, và `_append_logo_regions` bỏ region đó, `chains` rỗng, label không đổi
- [x] **Thêm:** test tích hợp — region ảnh `x/y="center"` sinh ra
      `overlay=x='(W-w)/2':y='(H-h)/2'` và **không** kèm `enable=` (tức hiện suốt thời lượng)
- [x] `pytest` 6 file logo/render → **68 passed**, đúng 1 lỗi cũ

Test đặt trong `tests/test_studio_logo.py` (đúng nhà của `_append_logo_regions`), không nhét vào
`test_free_tier.py` — `"center"` là tính năng của editor, không phải của free-tier.

**Done khi:** ✅ 4 test mới xanh; baseline `test_studio_logo.py` là **15 passed + 1 error**
(`test_list_studio_fonts_api`, fixture `client` không tồn tại — đỏ sẵn), sau khi sửa là
**19 passed + đúng 1 error đó**.

---

## T6 — `free_tier.add_watermark`

- [x] Viết `add_watermark(render_config, logo_paths)` trong `free_tier.py`
- [x] `[GIẢ ĐỊNH 4 — ĐÃ SỬA SỐ]` `FREE_LOGO_REGION`: `scale=` **0.35** (không phải 0.25),
      `opacity=70`, `x/y="center"`, không `endTime`.
      Lý do đổi: logo-12 đo được tỉ lệ **4.94:1** (T0) → ở 0.25 chỉ ra 480×97px trên 1080p ngang và
      270×55px trên short dọc. Đổi lại chỉ là sửa hằng `LOGO_SCALE`.
- [x] Append region vào `render_config["logo_regions"]` (tự tạo list nếu chưa có)
- [x] Append đường dẫn logo vào `logo_paths` — **cùng ở cuối**, để `_stage_logos` ghép đúng chỉ số (§4.1)
- [x] ~~Thiếu file logo → warning + return~~ → **đổi theo đề xuất của bạn: rơi về region `type:"text"`**
      (`FREE_TEXT_REGION`, chữ "4kstudio", `fontSize=72` tính theo khung 1080p, `strokeWidth=3`).
      Text region worker tự vẽ PNG, **không cần file, không cần `logo_paths`** — `_stage_logos` chỉ ghép
      `logo_paths` với region **ảnh**, nên chỉ số vẫn khớp.
- [x] Test: gọi với config rỗng → `logo_regions` có đúng 1 region, `logo_paths` có 1 path
- [x] Test: gọi khi user đã có 2 logo riêng → region mới nằm **cuối**, `len(regions) == len(logo_paths)`
- [x] Test: thiếu file → ra region **text**, `logo_paths` **rỗng**, có dòng warning
- [x] Test: đẩy `FREE_TEXT_REGION` qua `_append_logo_regions` thật → ra
      `overlay=x='(W-w)/2':y='(H-h)/2'` (canh việc text region cũng center được, không chỉ ảnh)
- [x] `pytest -q tests/test_free_tier.py` → **21 passed**

**Không dùng `setdefault` để append thẳng vào list sẵn có.** `render_config["logo_regions"]` có thể
chính là list nằm trong `operation.input_json` (JSON column) — sửa tại chỗ là mớm watermark vào options
đã lưu của operation. Thay vào đó `regions = list(...)` rồi gán lại. Có 1 test canh riêng chuyện này.

**Done khi:** ✅ 4 test xanh.

---

## ~~T7 — `pick_overlay_start` + `add_brand_voice`~~ ❌ ĐÃ HUỶ

Bạn cắt phần chèn giọng thương hiệu (cả mốc giữa lẫn mốc cuối) khỏi scope. Không viết `_wav_seconds`,
không đụng `dub_segments`, không cần file `.wav`.

---

## T8 — Đấu nối vào `_dispatch_render`

- [x] Chèn 2 dòng gọi `free_tier` vào `_dispatch_render` (§7), **sau** vòng build `logo_paths` (`:780`)
- [x] **Không** đụng `dub_segments` (T7 đã huỷ)
- [x] **Không** đụng nhánh render local trong `run_operation` (§3 — chỉ test gọi)
- [x] Test: free user + **có** file brand → roles `["source","subtitle","logo"]`, config có region
      `x/y="center"`, `imageFile` đúng
- [x] Test: user đã nạp → roles `["source","subtitle"]` và **`"logo_regions" not in config`** (canh
      chuyện không rò rỉ sang tài khoản trả phí)
- [x] Test: free user + **không** có file brand → roles vẫn `["source","subtitle"]` (text region không
      đòi input file) nhưng config **có** region `type:"text"`
- [x] `pytest` 8 file → **210 passed** = 186 baseline + 21 free_tier + 3 test mới, khớp chính xác

**Done khi:** ✅ 3 test mới xanh; baseline 3 file render là **20 passed**, sau khi sửa vẫn nguyên.

---

## 🔖 Commit 2 — "gắn logo 4kstudio cho free user" (T5, T6, T8) — SẴN SÀNG

| File | Loại |
|---|---|
| `backend/app/static/brand/4kstudio-free-watermark.png` | **mới, nhị phân** — bản gốc của mark |
| `backend/app/pipeline/editor.py` | T5 — `_overlay_expr`, hỗ trợ `"center"` |
| `backend/tests/test_studio_logo.py` | T5 — 4 test |
| `backend/app/services/free_tier.py` | T6 — `add_watermark` + 2 region mẫu |
| `backend/tests/test_free_tier.py` | T6 — 5 test |
| `backend/app/application/studio_operations.py` | T8 — 2 dòng trong `_dispatch_render` |
| `backend/tests/test_studio_render_compute_dispatch.py` | T8 — 3 test |

Còn lại: **T9** (chạy thật + đối chiếu baseline toàn bộ suite).

---

## T9 — Kiểm thử end-to-end + baseline

- [ ] **Lấy baseline trước:** `git stash && pytest -q > /tmp/before.txt; git stash pop`
- [ ] `pytest -q > /tmp/after.txt`, diff 2 file — chỉ được phép **thêm** test xanh, không thêm test đỏ
- [ ] Chạy tay, account **chưa nạp**, video có lồng tiếng:
  - [ ] Logo 4kstudio nằm **giữa khung**, hiện suốt thời lượng
  - [ ] Audio **không đổi** so với trước khi có tính năng (không chèn giọng gì thêm)
  - [ ] Picker giọng chỉ còn "Cơ bản"
  - [ ] Nút loa nghe thử vẫn kêu
- [ ] Chạy tay, account **đã nạp**, cùng video đó:
  - [ ] Không logo
  - [ ] Picker đủ 5 giọng, chọn giọng Vip chạy bình thường
- [ ] Chạy tay, account chưa nạp, **export chỉ phụ đề**: vẫn có logo giữa khung
- [ ] Thử xoá `storage/brand/4kstudio-free-watermark.png` rồi render lại: job vẫn **chạy xong** (chỉ mất
      watermark) + có dòng warning trong log

**Done khi:** toàn bộ checklist trên tick hết, và diff `before/after` không có test đỏ mới.
