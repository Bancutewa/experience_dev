# Day 9 — Checkbox "Auto transcript & translate" trong Add Source modal

> **Cập nhật:** 2026-08-10
>
> **Estimate:** 2–3 giờ / 1 developer
>
> **Code app:** `tool-reup-video/frontend`
>
> **Phụ thuộc:** Day 1–7 (Studio operations pipeline đã hoạt động: whisper → translate → subtitle → render)

---

## 1. Mục tiêu

Thêm **một checkbox "Auto transcript & translate"** vào `AddSourceModal` (trong `Projects.tsx`).
Thay vì sửa logic backend phức tạp, ta sẽ dùng cách frontend-only theo đúng ý: "khi tải video xong sẽ nhảy vào studio. Rồi tiếp tục gọi 2 node ở frontend thay vì tự động bấm".

Cụ thể:
1. Modal truyền state `autoTranscript` và `autoTranslateLang` qua `react-router` khi navigate sang trang Studio.
2. Trang Studio (`useStudio.ts` hoặc `Studio.tsx`) đọc state này.
3. Tự động gọi API `startStudioOperation({ node: 'whisper' })`.
4. Khi operation whisper `done`, tự động gọi tiếp API `startStudioOperation({ node: 'translate' })`.

User navigate vào Studio sẽ thấy app tự bấm các nút giùm mình.

---

## 2. Thiết kế (ponytail: shortest diff that works)

### 2.1 Nguyên tắc

- **Không thay đổi Backend** — Không sửa schema, không thêm API mới, không tạo thread chạy ngầm ở backend.
- **Dùng lại API hiện có** — Frontend tự orchestration bằng cách gọi API giống hệt như khi user tự bấm tay.
- **Tận dụng React Router State** — Truyền config (có auto không, dịch sang ngôn ngữ nào) qua location state khi navigate.

### 2.2 Frontend — `AddSourceModal` trong `Projects.tsx`

**Thêm state cho component:**

```tsx
const [autoTranscript, setAutoTranscript] = useState(false)
const [autoTranslateLang, setAutoTranslateLang] = useState('vi')
```

**Thêm UI** trong panel settings (sau rights checkbox, trước info box):

```tsx
{/* Auto transcript & translate */}
<label className="rights">
  <input
    type="checkbox"
    checked={autoTranscript}
    onChange={(e) => { setAutoTranscript(e.target.checked); setError(null) }}
    disabled={submitting}
  />
  <span>
    <strong>{t('projects.source.autoTranscript')}</strong>
    <span className="text-xs text-text-muted mt-1 block">
      {t('projects.source.autoTranscriptHint')}
    </span>
  </span>
</label>

{autoTranscript ? (
  <div className="space-y-2">
    <label className="text-sm font-semibold text-text">
      {t('projects.source.autoTranslateLang')}
    </label>
    <select
      className="input h-11 w-full"
      value={autoTranslateLang}
      onChange={(e) => setAutoTranslateLang(e.target.value)}
      disabled={submitting}
    >
      <option value="vi">Tiếng Việt</option>
      <option value="en">English</option>
      <option value="ja">日本語</option>
      <option value="">— {t('projects.source.transcriptOnly')} —</option>
    </select>
  </div>
) : null}
```

**Truyền state khi navigate** (trong callback `onCreated`):

Cập nhật type của callback `onCreated` để nhận thêm config:
```tsx
onCreated: (project: ProjectDto, sourceTab: SourceTab, autoConfig?: { autoTranscript: boolean, autoTranslateLang: string }) => void
```

Lúc gọi `onCreated` ở `handleSubmit`:
```tsx
onCreated(project, tab, { autoTranscript, autoTranslateLang })
```

Lúc nhận ở `Projects.tsx`:
```tsx
onCreated={(project, sourceTab, autoConfig) => {
  void refreshUser()
  // Nếu có tick autoTranscript, luôn navigate vào Studio (kể cả URL mode)
  const shouldGoStudio = sourceTab === 'upload' || autoConfig?.autoTranscript
  navigate(
    shouldGoStudio
      ? `/projects/${project.id}/studio`
      : `/projects/${project.id}`,
    { state: autoConfig }
  )
}}
```

### 2.3 Frontend — Trang Studio (`Studio.tsx`)

Sử dụng `useLocation` để đọc state, sau đó gọi `startStudioOperation` tương ứng.
Thêm hook `useEffect` vào `Studio.tsx` (hoặc nơi quản lý context):

```tsx
import { useLocation, useNavigate } from 'react-router-dom'

// ... bên trong StudioPageContent

const location = useLocation()
const navigate = useNavigate()
const autoConfig = location.state as { autoTranscript?: boolean, autoTranslateLang?: string } | null

// Dùng ref để đảm bảo chỉ tự động bấm 1 lần duy nhất trong vòng đời component mount
const autoWhisperTriggered = useRef(false)
const autoTranslateTriggered = useRef(false)

useEffect(() => {
  if (!autoConfig?.autoTranscript || projectLoading) return

  // 1. Tự động bấm Whisper nếu chưa có
  if (!whisperOperation && !autoWhisperTriggered.current) {
    autoWhisperTriggered.current = true
    startStudioOperation({ node: 'whisper' }).catch(console.error)
  }

  // 2. Tự động bấm Translate khi Whisper done
  if (
    whisperOperation?.status === 'done' &&
    autoConfig.autoTranslateLang &&
    !translateOperation &&
    !autoTranslateTriggered.current
  ) {
    autoTranslateTriggered.current = true
    startStudioOperation({
      node: 'translate',
      input_operation_id: whisperOperation.id,
      options: { target_lang: autoConfig.autoTranslateLang }
    }).then(() => {
      // Clear location state sau khi đã trigger xong chuỗi auto để F5 không bị trigger lại (dù có ref lock)
      navigate(location.pathname, { replace: true, state: {} })
    }).catch(console.error)
  }
}, [
  autoConfig,
  projectLoading,
  whisperOperation,
  translateOperation,
  startStudioOperation,
  navigate,
  location.pathname
])
```

### 2.4 i18n keys

Thêm vào `en.json` / `vi.json` (trong namespace `projects.source`):

```json
{
  "projects.source.autoTranscript": "Auto transcript & translate",
  "projects.source.autoTranscriptHint": "Automatically generate transcript and translation when project is created",
  "projects.source.autoTranslateLang": "Translate to",
  "projects.source.transcriptOnly": "Transcript only (no translation)"
}
```

---

## 3. Flow hoàn chỉnh

```
User ở Projects page → bấm "Add Source"
  → AddSourceModal mở
  → Upload/paste URL + tick "Auto transcript & translate" + chọn "vi"
  → Submit (backend tạo project như bình thường, không chạy task ngầm)
    ↓
navigate(/projects/{id}/studio, { state: { autoTranscript: true, autoTranslateLang: "vi" } })
    ↓
Studio.tsx mount → đọc state
  → Thấy chưa có whisperOperation → gọi API startStudioOperation('whisper')
  → API trả về operation đang queued/running → useStudio tự động poll
    ↓ (User ngồi nhìn UI tự quay loading của phần Transcript)
whisperOperation chuyển sang 'done'
  → Thấy có autoTranslateLang → gọi API startStudioOperation('translate')
  → Xóa location.state để kết thúc chuỗi auto
    ↓ (User ngồi nhìn UI tự quay loading phần Translate)
translateOperation chuyển sang 'done' → hiển thị kết quả.
```

---

## 4. Edge cases

| Case | Xử lý |
|------|--------|
| Whisper bị fail | Trang thái operation là `failed`, đoạn check `whisperOperation?.status === 'done'` không pass, nên Translate không chạy. Đúng như mong đợi. |
| User F5 trang lúc đang chạy | Location state có thể bị mất (hoặc còn tùy browser). Nhưng lúc này `whisperOperation` đã được lưu trên backend, `useStudio` fetch lại sẽ thấy nó đang running. Nếu state còn, nó sẽ tiếp tục theo dõi và trigger translate. Nếu state mất, chuỗi auto dừng lại, user tự bấm Translate (chấp nhận được vì đã F5). |
| Chọn "Transcript only" | `autoTranslateLang` rỗng. `useEffect` chỉ trigger Whisper, sau đó không làm gì thêm. |
| User tắt modal khi upload chưa xong | Hủy request upload như cũ, không có auto nào xảy ra. |

---

## 5. Files cần sửa

| Layer | File | Thay đổi |
|-------|------|----------|
| **FE** | `frontend/src/pages/Projects.tsx` | Thêm checkbox + select lang vào `AddSourceModal`, truyền state qua `navigate` |
| **FE** | `frontend/src/pages/Studio.tsx` | Thêm `useEffect` để auto-trigger API |
| **FE** | `frontend/src/i18n/locales/en.json` | 4 keys mới |
| **FE** | `frontend/src/i18n/locales/vi.json` | 4 keys mới |

**Tổng: ~4 file frontend, ~40 dòng code. Hoàn toàn không đụng backend.**

---

## 6. ponytail: deliberate simplifications

```
# ponytail: orchestration frontend-only thay vì backend thread chain
#   — UI orchestration dễ làm hơn, reuse 100% flow "bấm nút thủ công" hiện có.
# ponytail: không cần lưu preference auto_transcript vào localStorage
#   — default false, user cần thì tự tick.
# ponytail: clean up state bằng navigate(replace: true)
#   — đảm bảo clear cờ sau khi hoàn tất để tránh các tác dụng phụ khi re-render.
```
