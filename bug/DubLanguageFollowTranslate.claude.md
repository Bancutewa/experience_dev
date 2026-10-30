# Ngôn ngữ lồng tiếng có nên khoá theo ngôn ngữ dịch?

> Trạng thái: **đã code, chưa commit** (2026-10-30). Nhánh `fix/studio-dub-auth-ui-bugs`.
> Tian chốt: lấy theo bản dịch đã chạy xong; bỏ dropdown; Nhà cung cấp + Giọng 1 dòng; Bồ/Việt chỉ là ví dụ.

## Bug được raise

Dịch Trung → Anh, sang tab Lồng tiếng thì ngôn ngữ vẫn mặc định Tiếng Việt.
Yêu cầu: ngôn ngữ lồng tiếng lấy theo ngôn ngữ dịch và **không cho sửa**.

## Ý kiến của Tian (tóm tắt)

1. Khoá ô ngôn ngữ thì người dùng thấy khó chịu.
2. Kịch bản: dịch Bồ + lồng tiếng Bồ, rồi dịch lại sang Việt để có **tiếng Bồ, sub Việt**.
   Nếu ngôn ngữ lồng tiếng ăn theo bản dịch thì danh sách giọng đổi sang giọng Việt,
   không còn là giọng Bồ đang dùng → không biết xử lý state thế nào.
3. Nhìn chung: khoá và ăn theo bản dịch có nhiều rủi ro.

## Sự thật trong code (đã kiểm)

**Lồng tiếng đọc chính chữ của bản dịch. Không có track chữ riêng cho lồng tiếng.**

- `Studio.tsx` `dubQuoteSegments` dựng câu lồng tiếng từ `translatedSegments` +
  `translatedTextAt(...)`, tức là chữ của bản dịch hiện tại.
- Khi dịch lại, chữ đổi → câu lồng tiếng đã có bị đánh dấu `needsRevoice`
  (`dialogueRows.ts`, so `dubSegment.text` với chữ mới). File audio cũ vẫn còn đó.
- Bản dịch có lưu ngôn ngữ đã dịch: `translatedResult.target_language`
  (`Studio.tsx` `savedTargetLanguage`).
- Hiện tại ô ngôn ngữ lồng tiếng mặc định `'vi'` cứng (`StudioDubConfig` `useState('vi')`),
  sau đó lấy ngôn ngữ của lượt lồng tiếng trước. Nó **không** nhìn bản dịch → đây là gốc của bug raise.

## Phản biện

### 1. Cho sửa ngôn ngữ lồng tiếng = cho phép một lượt chắc chắn hỏng

Vì giọng đọc chữ của bản dịch, nên lúc bấm Tạo mà ngôn ngữ lồng tiếng ≠ ngôn ngữ bản dịch
thì đó là **giọng Bồ đọc chữ Việt**. Google sẽ đọc sai hoặc báo lỗi, Vbee/CapCut đọc ra
âm vô nghĩa. Người dùng vẫn bị trừ credit cho lượt đó.

Tức là ô ngôn ngữ lồng tiếng hiện giờ chỉ có **đúng 1 giá trị hợp lệ**: ngôn ngữ của bản dịch.
Mọi giá trị khác đều là bẫy. Một ô chọn mà chỉ có 1 lựa chọn đúng thì không nên là ô chọn.
Khó chịu vì bị khoá vẫn nhẹ hơn mất tiền vì chọn sai.

### 2. Kịch bản "tiếng Bồ, sub Việt" không nhờ ô ngôn ngữ mà có

Kịch bản này có được là vì **audio Bồ cũ vẫn nằm lại** sau khi dịch lại sang Việt,
không phải vì ô ngôn ngữ lồng tiếng để Bồ. Bằng chứng: lúc đó mà bấm "Tạo lại lồng tiếng"
với ngôn ngữ Bồ thì giọng Bồ sẽ đọc chữ Việt (mục 1) → hỏng.

Nên khoá hay không khoá ô ngôn ngữ **không ảnh hưởng** kịch bản này:
- Không bấm tạo lại → audio Bồ giữ nguyên, sub Việt. Khoá ô cũng không đụng tới.
- Bấm tạo lại → dù ô để gì cũng không ra tiếng Bồ được, vì chữ đã là tiếng Việt.

Muốn hỗ trợ "tiếng Bồ, sub Việt" một cách đàng hoàng thì cần **2 track chữ** (chữ sub và chữ
lồng tiếng tách nhau). Đó là tính năng mới, không phải chuyện mở/khoá một ô chọn.

Cần kiểm thêm khi làm: ở trạng thái "đã dịch lại, chưa lồng lại" thì xuất video có dùng
audio cũ không, hay bị chặn `dubStale`. Mình mới đọc code, chưa test xuất video ở trạng thái này.

### 3. "Giọng xổ ra khác giọng đang dùng" là đúng, không phải lỗi

Sau khi dịch lại sang Việt, danh sách giọng chuyển sang giọng Việt là **chính xác**:
lần lồng tiếng tiếp theo sẽ đọc chữ Việt, nên phải là giọng Việt. Giọng Bồ chỉ còn ý nghĩa
là "giọng đã làm ra audio hiện tại", nên hiển thị nó như một thông tin chỉ đọc,
không phải giá trị của ô chọn.

Đề xuất xử lý state:
- Ô chọn giọng: danh sách theo ngôn ngữ bản dịch, tự chọn giọng đầu (logic đang có).
- Thêm 1 dòng chỉ đọc khi ngôn ngữ audio hiện tại khác ngôn ngữ bản dịch, VD
  "Bản lồng tiếng hiện tại: Tiếng Bồ (giọng X). Tạo lại sẽ lồng bằng Tiếng Việt."
- Không mất gì: audio cũ vẫn giữ tới khi người dùng chủ động bấm tạo lại.

### 4. Giảm khó chịu khi khoá

Khoá không có nghĩa là để một dropdown xám:
- Thay dropdown bằng chữ: "Lồng tiếng theo bản dịch: **Tiếng Anh**".
- Thêm gợi ý: "Muốn đổi ngôn ngữ? Dịch lại ở tab Dịch", kèm nút chuyển sang tab Dịch.
- Người dùng mới (không rành) gặp ít ô để chọn hơn → ít chỗ để sai hơn.

## Đề xuất chốt

1. Ngôn ngữ lồng tiếng = `translatedResult.target_language` (ngôn ngữ **đã dịch xong**, không phải
   ô chọn ở tab Dịch, vì người dùng có thể đổi ô mà chưa bấm dịch).
2. Bỏ ô chọn ngôn ngữ ở tab Lồng tiếng (desktop + mobile), hiện thành chữ + nút sang tab Dịch.
3. Chế độ nhiều giọng: ô ngôn ngữ trong modal nhân vật cũng theo quy tắc này.
4. Hiện dòng "Bản lồng tiếng hiện tại: …" khi audio cũ khác ngôn ngữ bản dịch.
5. Phần chặn "nhà cung cấp không có giọng" (commit `1556ca29`) giữ nguyên, vẫn áp dụng.

Nếu vẫn muốn cho sửa (phương án dự phòng): mặc định theo bản dịch, cho đổi, nhưng
ngôn ngữ khác bản dịch thì khoá nút Tạo + báo lý do. Kết quả y như khoá ô, chỉ là
thêm 1 bước cho người dùng tự vấp, nên không khuyến nghị.

## Câu hỏi cần Tian chốt

- Đồng ý bỏ hẳn ô ngôn ngữ ở tab Lồng tiếng (đề xuất 1–3)?
- Có cần dòng "Bản lồng tiếng hiện tại" (đề xuất 4) không, hay để sau?
- "Tiếng Bồ, sub Việt" có phải nhu cầu thật cần làm (2 track chữ) không, hay chỉ là ví dụ?

## Đã làm (2026-10-30)

- `Studio.tsx`: `dubActiveLanguage = translatedResult.target_language || targetLanguage || 'vi'`,
  bỏ state `dubLanguage`. Lượt lồng tiếng trước chỉ cho mượn provider/giọng khi cùng ngôn ngữ (`lastRunFits`).
- `StudioDubConfig` + `MobileDubControls`: bỏ dropdown ngôn ngữ, `language` thành prop bắt buộc;
  Nhà cung cấp + Giọng cùng 1 dòng.
- `StudioDubCastModal`: bỏ ô ngôn ngữ, danh sách giọng theo ngôn ngữ bản dịch.
- Câu cảnh báo đổi thành "chưa có giọng cho ngôn ngữ dịch".

## Test Chrome (project 189, dịch lại Ý → Việt, tốn 8 credit)

- Chỉ đổi ô "Ngôn ngữ dịch" mà chưa dịch → lồng tiếng vẫn tiếng Ý, không tải lại giọng. ✔
- Dịch xong sang Việt → tab Lồng tiếng tự chuyển giọng Việt (VIP · Ngọc Lan). ✔
- Banner "Tạo lại giọng 13 câu" và nút tạo lại 1 câu báo giá `vi` + `vi-VN-Chirp3-HD-Achernar`. ✔
  (Trước khi sửa: sẽ gửi `it` + giọng Ý đọc chữ Việt.)
- Mobile (iframe 390px) và modal nhân vật: không còn ô ngôn ngữ, giọng Việt. ✔
- **Kịch bản "tiếng Ý, sub Việt": không làm được.** Xuất video bị khoá với
  "Còn 13 câu chưa tạo lại giọng — hãy tạo giọng đọc trước khi xuất" (`exportBlockedRevoice`).
  Chặn này **có sẵn trên develop**, không do lần sửa này. Vẫn tải riêng được file voiceover.wav cũ.
- Project 189 hiện đang là bản dịch tiếng Việt, audio Ý cũ chờ tạo lại.
