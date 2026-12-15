# 4KStudio · Danh sách việc sau đợt QA chỉnh sửa Studio

**15 mã lỗi · 5 cải tiến · Bản kiểm 14–15/12/2026 · Gate D: chờ duyệt từng việc.**

| Loại việc | Số lượng | Chọn khi nào? |
| --- | ---: | --- |
| [I. Lỗi đã xác nhận](#loi) | **15** | Đã tái hiện bằng trình duyệt. Chọn mã QA để sửa đúng hành vi mô tả. Có 7 lỗi P2 và 8 lỗi P3. |
| [II. Cải tiến đề xuất](#cai-tien) | **5** | Chọn mã ENH nếu muốn đổi cách làm hoặc thêm tiện ích. Đây không phải lỗi mới. |
| [III. Kết quả kiểm](#kiem-tra) | **25 ca** | 23 đạt hoặc ghi nhận, 1 không đạt (tablet), 1 chưa kết luận. Kèm danh sách phần chưa kiểm. |

**Phạm vi:** luồng chỉnh sửa trong Studio (chế độ Advanced): layer Text, Blur, Image, Audio, Video, timeline, transcript, dịch, phụ đề, lồng tiếng giọng đơn, tải lại trang, màn hình điện thoại và tablet. **Không gồm** Download/xuất file.

**Môi trường:** nhánh `fix/optimize-ux-advance-studio` (commit `cf174e283`), chạy cục bộ `http://127.0.0.1:5173`, Chromium. Cỡ màn hình đã thử: 1440x900, 390x844, 820x1180. Dùng 2 dự án thử do em tạo (id 137 và 138), không đụng dữ liệu có sẵn. Video thử là video tổng hợp 16 giây, giọng đọc máy tiếng Anh. Không phải dữ liệu khách hàng.

**Chi phí thực tế:** dùng 26 credit (ví 43.979.249 xuống 43.979.223), trong ngân sách 2.000 anh cho phép. Gồm transcript 3, dịch 19, lồng tiếng 1, upload âm thanh và video 1 mỗi lần, còn lại là các khoản nhỏ kèm theo.

**Giới hạn cần biết:** chưa chạy snap, chọn nhiều clip, lồng tiếng đa giọng, quét phụ đề trên màn hình (OCR), accessibility (không có axe hay screen reader). Mới thử Chromium. Đây chưa phải kết luận GO hay NO_GO cho cả Studio.

## Chọn việc theo mục tiêu

| Nếu đang gặp tình huống này | Nên xem |
| --- | --- |
| Dùng iPad hoặc cửa sổ hẹp, không thấy video và timeline | [QA-015](#qa-015) |
| Vừa thêm chữ nhưng không thấy chữ đâu trên video | [QA-001](#qa-001) |
| Đang chỉnh vùng mờ nhưng bảng cài đặt che mất hình | [QA-002](#qa-002) |
| Nhiều layer nhưng timeline chỉ thấy hai hàng, không biết layer tên gì | [QA-003](#qa-003) |
| Bấm nút thêm layer xong, phím Ctrl+B hoặc Ctrl+Shift+B không chạy | [QA-006](#qa-006) và [QA-004](#qa-004) |
| Vừa dịch hoặc lồng tiếng xong, số credit trên đầu trang không đổi | [QA-008](#qa-008) và [QA-010](#qa-010) |

**Cách chọn:** gửi danh sách mã, ví dụ `QA-015, QA-006`. Mỗi mã duyệt riêng. Chọn một mã không có nghĩa là duyệt mã liên quan, thay đổi phí hay quy tắc sản phẩm. Mọi việc đều là đề xuất, em chưa sửa dòng code nào của ứng dụng.

**Cách đọc:** P2 ảnh hưởng thao tác hoặc kết quả công việc. P3 là chi tiết gây khó chịu hoặc thiếu rõ ràng. "Nghiệm thu" là điều phải kiểm lại sau khi sửa. "Điểm đối chiếu" là gợi ý chỗ tìm trong code (đường dẫn tính từ `frontend/src/`), chưa phải kết luận nguyên nhân.

**Từ ngữ:** layer là một lớp trên timeline (Text, Blur, Image, Audio, Video, bản dịch). Clip là một đoạn trên layer. Playhead là vạch chỉ giây đang xem. Inspector là cột bên phải.

## Tra nhanh theo nhóm

| Nhóm | Mã để chọn |
| --- | --- |
| Màn hình hẹp và điện thoại | [QA-015](#qa-015), [QA-012](#qa-012) |
| Layer Text, Blur, Image: thấy, chọn, chỉnh | [QA-001](#qa-001), [QA-002](#qa-002), [QA-007](#qa-007) |
| Timeline: chỗ hiển thị, tên layer, thước | [QA-003](#qa-003), [QA-005](#qa-005), [QA-014](#qa-014) |
| Phím tắt | [QA-006](#qa-006), [QA-004](#qa-004) |
| Credit, giá và thông báo | [QA-008](#qa-008), [QA-010](#qa-010), [QA-011](#qa-011), [QA-009](#qa-009) |
| Phụ đề và ngôn ngữ giao diện | [QA-013](#qa-013) |

<a id="loi"></a>

## I. Lỗi đã xác nhận · 7 P2 và 8 P3

<a id="qa-015"></a>

### QA-015 · P2 · Cỡ tablet dọc (820px): không có khung video và timeline

**Vấn đề đã thấy:**

- **Thao tác:** Mở Studio ở cửa sổ rộng 820px (iPad dọc), tải lại trang ở đúng cỡ này. Thử cả chế độ thường lẫn Advanced.
- **Mong đợi và thực tế:** Phải thấy video xem trước và các hàng timeline. Thực tế chỉ thấy một thanh công cụ timeline bị cắt cạnh và panel Dịch. Không có khung video, không có hàng clip. Tiêu đề trang bị cắt ở mép trên, nút tài khoản và ngôn ngữ tràn khỏi mép phải.
- **Ảnh hưởng:** Trên cỡ màn hình này người dùng không chỉnh được layer nào. Cỡ 390px (điện thoại) lại dùng bố cục riêng và hiển thị bình thường, nên lỗi nằm ở khoảng giữa.
- **Đề xuất:** Dùng bố cục gọn (như điện thoại) cho đến khi đủ chỗ cho sidebar, khung video và cột bên phải. Hoặc cho thu gọn sidebar tự động ở cỡ này.
- **Nghiệm thu:** Ở 820, 900, 1024 và 1280px đều thấy video và timeline, không bị cắt tiêu đề, không tràn ngang.
- **Điểm đối chiếu:** `hooks/useMediaQuery.ts:62` (chỉ coi là hẹp khi dưới 640px), `features/studio/studioWorkspace.ts:5` (cột phải mặc định 420px), `pages/Studio.tsx` (bố cục chính).
- **Bằng chứng:** `screenshots/before/u11-tablet-reload.png` (820px), `m1-mobile.png` (390px, bình thường).
- **Cách tránh:** Dùng cửa sổ rộng từ 1024px hoặc dùng điện thoại.

<a id="qa-001"></a>

### QA-001 · P2 · Layer Text mới tạo quá nhỏ, khó thấy và khó chỉnh

**Vấn đề đã thấy:**

- **Thao tác:** Bật Advanced, bấm "Add text layer".
- **Mong đợi và thực tế:** Chữ mặc định phải đọc được và nắm được bằng chuột. Thực tế chữ nằm ở góc trái trên, to khoảng 20px, đè lên đồng hồ burn-in của video. Khi chọn, khung chọn che chữ, chỉ còn thấy "ex". Khi chưa chọn, chữ gần như lẫn vào nền.
- **Ảnh hưởng:** Người dùng tưởng thêm layer không thành công, hoặc không biết kéo vào đâu để chỉnh.
- **Đề xuất:** Đặt chữ mới ở khoảng giữa phía dưới khung hình với cỡ chữ dễ đọc, khung chọn có kích thước tối thiểu dễ nắm.
- **Nghiệm thu:** Thêm layer Text trên video 720p và 1080p: chữ nằm trong vùng an toàn, đọc rõ, không đè góc trái trên, khung chọn không che chữ.
- **Điểm đối chiếu:** `features/studio/StudioAddLayerTab.tsx`, `features/studio/studioClips.ts` (nơi tạo clip Text mặc định).
- **Bằng chứng:** `screenshots/before/text-selected.png`, `tab1.png`.
- **Cách tránh:** Sau khi thêm, mở bảng chỉnh Text và đổi cỡ chữ, vị trí.

<a id="qa-002"></a>

### QA-002 · P2 · Bảng chỉnh layer Blur che hơn nửa khung video

**Vấn đề đã thấy:**

- **Thao tác:** Thêm layer Blur, bảng "Blur" mở ra.
- **Mong đợi và thực tế:** Vừa chỉnh vừa thấy vùng mờ trên hình. Thực tế bảng nổi phủ khoảng nửa phải khung video, đúng chỗ vùng mờ nằm.
- **Ảnh hưởng:** Phải đóng bảng mới xem được kết quả, rồi lại mở để chỉnh tiếp.
- **Đề xuất:** Đưa nội dung bảng vào cột bên phải (inspector) hoặc cho thu nhỏ/kéo đi nơi khác.
- **Nghiệm thu:** Vừa chỉnh độ mờ, thời gian vừa thấy toàn bộ khung video.
- **Điểm đối chiếu:** `features/studio/StudioBlurPanel.tsx`.
- **Bằng chứng:** `screenshots/before/adv-text-blur-added.png`, `p138-blur-by-lines3.png`.
- **Cách tránh:** Đóng bảng bằng nút X để xem hình, mở lại khi cần chỉnh.

<a id="qa-003"></a>

### QA-003 · P2 · Timeline mặc định chỉ thấy 2 hàng và tên layer bị ẩn

**Vấn đề đã thấy:**

- **Thao tác:** Thêm vài layer (Blur, Text, Image, Audio). Thanh timeline để nguyên chiều cao mặc định.
- **Mong đợi và thực tế:** Thấy được các layer đang có và tên của chúng. Thực tế chỉ thấy 2 hàng, hàng Source video bị đẩy khỏi tầm nhìn. Cột tên layer rộng 104px nhưng chỉ hiện icon, không thấy chữ "Blur", "Text". Bấm Tab tới một clip nằm ngoài vùng nhìn thì timeline không cuộn tới, chỉ thấy một vệt xanh 3px.
- **Ảnh hưởng:** Người dùng không biết mình đã có bao nhiêu layer và đang chọn layer nào.
- **Đề xuất:** Tự tăng chiều cao theo số layer (có trần), hoặc cuộn tới clip vừa chọn. Cho tên layer hiện đủ hoặc có chú thích khi rê chuột.
- **Nghiệm thu:** Có 6 layer: thấy ít nhất tên mỗi layer và cuộn tới được clip được chọn bằng Tab.
- **Điểm đối chiếu:** `features/studio/studioWorkspace.ts:9` (chiều cao mặc định 260), `pages/Studio.tsx:243` và `:4210`, `features/studio/StudioTimelineFrame.tsx` (chọn clip bằng Tab).
- **Bằng chứng:** `screenshots/before/adv-text-blur-added.png`, `t9-audio-layer.png`. Sau khi kéo thanh "Resize timeline" lên thì thấy đủ 9 layer (`u1-resized.png`), nên có cách khắc phục nhưng khó tìm.
- **Cách tránh:** Kéo thanh chia "Resize timeline" lên cao hơn.

<a id="qa-006"></a>

### QA-006 · P2 · Ngay sau khi bấm nút trên thanh công cụ, phím Ctrl+B và Ctrl+Shift+B không chạy

**Vấn đề đã thấy:**

- **Thao tác:** Bấm "Add blur layer" (hoặc "Add text layer"), rồi nhấn Ctrl+Shift+B (hoặc Ctrl+B để cắt clip).
- **Mong đợi và thực tế:** Phím tắt phải chạy vì layer vừa tạo đang được chọn. Thực tế không có gì xảy ra, kể cả sau khi nhấn Esc. Bấm vào một clip trên timeline trước thì phím chạy bình thường: Ctrl+Shift+B tạo đúng 5 clip theo 5 câu transcript, Ctrl+B cắt đúng 1 clip thành 2.
- **Ảnh hưởng:** Người dùng tưởng phím tắt hỏng. Gặp 2 lần với 2 phím khác nhau.
- **Đề xuất:** Phím tắt vẫn chạy khi focus đang ở nút của thanh công cụ (trừ khi đang gõ chữ), hoặc trả focus về timeline sau khi thêm layer.
- **Nghiệm thu:** Bấm một nút thêm layer rồi nhấn phím tắt tương ứng: kết quả giống khi đã bấm vào clip.
- **Điểm đối chiếu:** `features/studio/StudioTimelineFrame.tsx:1806–1814` (cách chặn phím khi focus đang ở nút). Em mới đọc đoạn xử lý Enter, chưa xác nhận đây là nguyên nhân của Ctrl+B.
- **Bằng chứng:** `screenshots/before/p138-blur-by-lines.png` (không chạy) so với `p138-blur-by-lines3.png` (chạy), `t2-after-split.png` so với `t3-split-after-click.png`.
- **Cách tránh:** Bấm một clip trên timeline trước khi dùng phím tắt.

<a id="qa-008"></a>

### QA-008 · P2 · Số credit trên đầu trang không cập nhật sau khi trả phí

**Vấn đề đã thấy:**

- **Thao tác:** Dịch 5 câu (nút ghi 19 credit). Nhìn số credit trên thanh đầu trang.
- **Mong đợi và thực tế:** Số giảm ngay 19. Thực tế vẫn hiện 43.979.244. Tải lại trang mới ra 43.979.225. Cũng gặp sau transcript và sau lồng tiếng.
- **Ảnh hưởng:** Người dùng không biết vừa bị trừ bao nhiêu, dễ bấm lại vì tưởng chưa trừ.
- **Đề xuất:** Làm mới số dư ngay khi một thao tác trả phí hoàn tất.
- **Nghiệm thu:** Sau transcript, dịch, lồng tiếng, upload có phí: số trên đầu trang giảm đúng số credit mà không cần tải lại.
- **Điểm đối chiếu:** chưa xác định. Cần tìm nơi dựng liên kết "Available … credits" ở thanh đầu trang và nơi các thao tác trả phí gọi làm mới số dư.
- **Bằng chứng:** `screenshots/before/p138-translated.png` (số cũ), số mới đọc sau khi tải lại.
- **Cách tránh:** Tải lại trang để xem số dư thật.

<a id="qa-010"></a>

### QA-010 · P2 · Nút "Generate voiceover" không ghi giá và trừ credit ngay khi bấm

**Vấn đề đã thấy:**

- **Thao tác:** Tab Translate & Dub, Dub, giọng đơn, nhà cung cấp Economy. Bấm "Generate voiceover".
- **Mong đợi và thực tế:** Biết trước giá như nút Transcript ("Generate · 3 credits") và nút Dịch ("Translate · 19 credits"), hoặc có hộp xác nhận như khi upload âm thanh. Thực tế nút không ghi giá, bấm là chạy luôn. Ví giảm 1 credit.
- **Ảnh hưởng:** Phí lồng tiếng bị trừ mà người dùng chưa biết. Với văn bản dài hoặc nhà cung cấp đắt hơn, số tiền có thể lớn hơn nhiều so với 1 credit đã thấy.
- **Đề xuất:** Ghi giá trên nút giống Transcript và Dịch, hoặc hỏi xác nhận khi vượt một ngưỡng. Em chưa thử các nhà cung cấp khác, nên chưa biết giá ở đó.
- **Nghiệm thu:** Trước khi bấm tạo giọng đã thấy giá (hoặc hộp xác nhận), và con số khớp với số bị trừ.
- **Điểm đối chiếu:** `i18n/locales/en.json:630` (`generateAllDub`) và `:847` (`generateVoiceover`), nơi dựng nút trong `pages/Studio.tsx`.
- **Bằng chứng:** `screenshots/before/t11-dub.png`, `t12-dub-click.png`.
- **Cách tránh:** Xem ví trước và sau khi bấm.

<a id="qa-004"></a>

### QA-004 · P3 · Ctrl+Shift+B im lặng khi không chạy được

**Vấn đề đã thấy:**

- **Thao tác:** Nhấn Ctrl+Shift+B khi chưa chọn layer Blur, hoặc chưa có transcript.
- **Mong đợi và thực tế:** Có thông báo lý do. Thực tế không có phản hồi. Phím này cố ý chỉ chạy với layer Blur (đã đối chiếu trong code `StudioTimelineFrame.tsx` hàm `splitBlurLayerByLines`), nên đây không phải lỗi logic, chỉ thiếu thông báo.
- **Đề xuất:** Hiện một dòng ngắn "Chọn layer Blur trước" hoặc "Chưa có dòng transcript".
- **Nghiệm thu:** Mỗi trường hợp không chạy đều có thông báo đúng lý do.
- **Điểm đối chiếu:** `features/studio/StudioTimelineFrame.tsx` (`splitBlurLayerByLines`, khoảng dòng 1669), `features/studio/studioClips.ts` (`clipsFromLines`).
- **Bằng chứng:** `screenshots/before/ctrl-shift-b-notranscript.png`.

<a id="qa-005"></a>

### QA-005 · P3 · Nhãn đầu thước thời gian bị playhead đè

**Vấn đề đã thấy:** Khi playhead ở 0, nhãn "00:00.00" đầu thước hiện thành "0:.00" vì vạch chỉ che mất. Chỉ là chi tiết hiển thị, không ảnh hưởng thao tác.

- **Đề xuất:** Dịch nhãn đầu thước sang phải vài pixel hoặc đặt vạch chỉ dưới nhãn.
- **Nghiệm thu:** Nhãn đầu thước đọc được ở mọi mức zoom.
- **Bằng chứng:** `screenshots/before/studio-initial.png`.

<a id="qa-007"></a>

### QA-007 · P3 · Clip blur tạo theo câu lệch 0,01 giây so với câu gốc

**Vấn đề đã thấy:** Sau Ctrl+Shift+B, clip #2 chạy 2,87 đến 4,82 trong khi câu gốc là 2,88 đến 4,82. Clip #3 chạy 5,75 đến 8,17 so với 5,76 đến 8,18. Có thể do làm tròn khi đổi đơn vị. Lệch 0,01 giây thường không thấy được, nhưng làm tổng khớp không chính xác.

- **Đề xuất:** Dùng đúng mốc của câu, hoặc ghi rõ cách làm tròn.
- **Nghiệm thu:** Mốc bắt đầu và kết thúc của clip blur khớp đúng câu transcript.
- **Điểm đối chiếu:** `features/studio/studioClips.ts` (`clipsFromLines`).
- **Bằng chứng:** `screenshots/before/p138-blur-by-lines3.png`.

<a id="qa-009"></a>

### QA-009 · P3 · Nút Dịch bị cắt chữ giá và Advanced tắt lại sau khi đăng nhập

**Vấn đề đã thấy:** Ở cột phải hẹp, nút hiện "Translate · 19 cr…" và "Retranslate · 19 …", giá bị cắt. Chế độ Advanced cũng tắt lại sau khi đăng nhập lại (tải lại trang thì còn).

- **Đề xuất:** Cho nút xuống dòng hoặc rút gọn chữ nhưng giữ giá. Cân nhắc nhớ chế độ Advanced theo tài khoản.
- **Nghiệm thu:** Giá hiện đủ ở độ rộng cột nhỏ nhất.
- **Bằng chứng:** `screenshots/before/p138-translate-tab.png`.

<a id="qa-011"></a>

### QA-011 · P3 · Thanh "Loading model..." đẩy cả màn hình xuống

**Vấn đề đã thấy:** Khi tạo giọng, một thanh tiến trình chèn lên đầu vùng làm việc, làm khung video và cột bên phải bị đẩy xuống khoảng 34px rồi kéo lên lại khi xong. Mất ổn định bố cục đúng lúc người dùng đang thao tác.

- **Đề xuất:** Đặt thanh này ở chỗ cố định, không đẩy bố cục.
- **Nghiệm thu:** Khi tạo giọng, vị trí khung video và các nút không đổi.
- **Điểm đối chiếu:** `i18n/locales/en.json:1041` (`loading_model`), nơi dựng thanh trong `pages/Studio.tsx`.
- **Bằng chứng:** `screenshots/before/t12-dub-click.png`.

<a id="qa-012"></a>

### QA-012 · P3 · Điện thoại: tab Blur, Text, Image bị cuộn ra ngoài và không có Advanced

**Vấn đề đã thấy:** Ở 390px, thanh tab chỉ thấy Transcript, Translate & Dub, Subtitles. Blur, Text, Image nằm ngoài mép phải, không có dấu hiệu cuộn được. Không có công tắc Advanced. Không tràn ngang trang (rộng 380 so với 390).

- **Đề xuất:** Hiện nửa tab kế tiếp hoặc bóng mờ ở mép để gợi ý cuộn.
- **Nghiệm thu:** Người dùng mới nhìn vào là biết còn tab khác.
- **Bằng chứng:** `screenshots/before/m1-mobile.png`.

<a id="qa-013"></a>

### QA-013 · P3 · Tên mẫu phụ đề luôn tiếng Việt, nhãn Background bị che

**Vấn đề đã thấy:** Khi giao diện tiếng Anh, 8 mẫu phụ đề vẫn tên "Cổ điển", "Viral TikTok", "Điện ảnh", "Hộp đen", "Truyện tranh", "Neon Cyan", "Đỏ nổi bật", "Hộp vàng". Nhãn "Background" trong tab Phụ đề bị công tắc đè mất chữ cuối ("Backgroun").

- **Đề xuất:** Đưa tên mẫu vào file ngôn ngữ. Chừa chỗ cho nhãn.
- **Nghiệm thu:** Đổi ngôn ngữ giao diện thì tên mẫu đổi theo. Nhãn đọc đủ chữ.
- **Điểm đối chiếu:** `features/studio/studioSubtitleEffects.ts:38`.
- **Bằng chứng:** `screenshots/before/t10-subtitles.png`.

<a id="qa-014"></a>

### QA-014 · P3 · Thêm audio dài hơn video làm timeline tự kéo dài mà không báo

**Vấn đề đã thấy:** Thêm âm thanh 14,4 giây vào vị trí 2,02 giây, tổng thời lượng đổi từ 16,00 lên 16,44. Thêm video 24 giây tại 10,75 giây, tổng lên 34,75. Có thể đây là thiết kế, nhưng người dùng không được báo.

- **Đề xuất:** Báo ngắn "Bản dựng dài thêm …" hoặc hỏi có muốn cắt phần thừa.
- **Nghiệm thu:** Mỗi lần thời lượng đổi có thông báo.
- **Bằng chứng:** `screenshots/before/t9-audio-layer.png`, `u7-video-layer2.png`.

<a id="cai-tien"></a>

## II. Cải tiến sản phẩm · 5 lựa chọn, không cộng vào số lỗi

### ENH-01 · Timeline tự cao theo số layer

Hiện chiều cao cố định 260px. Gợi ý: tự tăng theo số layer đến một trần, kèm nút "Thu gọn tất cả". Liên quan [QA-003](#qa-003).

### ENH-02 · Ghi giá trên mọi nút trả phí

Một quy tắc chung: nút nào trừ credit đều ghi giá hoặc ước tính. Liên quan [QA-010](#qa-010), [QA-008](#qa-008).

### ENH-03 · Hiển thị nhanh danh sách phím tắt gần nút thêm layer

Chỉ có trong hộp trợ giúp. Gợi ý: gợi ý một dòng "Ctrl+B cắt tại đầu đọc" khi chọn clip. Liên quan [QA-006](#qa-006).

### ENH-04 · Bản xem trước nổi cho layer Text và Image

Khi chọn, hiện kích thước và vị trí bằng số cạnh khung. Giúp canh nhanh và bù cho [QA-001](#qa-001).

### ENH-05 · Quy tắc chung cho thông báo khi một phím tắt không chạy

Thay vì chỉ sửa [QA-004](#qa-004), dùng một thông báo ngắn chung cho mọi phím tắt không áp dụng được.

<a id="kiem-tra"></a>

## III. Kết quả kiểm · 25 ca

### Đạt (22)

| Ca | Nội dung | Kết quả quan sát |
| --- | --- | --- |
| C-01 | Bật Advanced, thêm layer Text và Blur | Hai hàng xuất hiện trên timeline |
| C-02 | Kéo vùng blur trên video rồi Ctrl+Z một lần | Một lần kéo là một bước hoàn tác, trả đúng vị trí cũ |
| C-03 | Tab / Shift+Tab đi qua các clip | Text, Source video, Text đúng thứ tự |
| C-05 | Transcript tiếng Anh từ giọng đọc 16 giây | 5 câu, chữ khớp đúng câu đã đọc |
| C-06 | Ctrl+Shift+B trên layer Blur đang chọn | Tạo 5 clip, một clip một câu; Ctrl+Z gỡ cả 5 |
| C-07 | Tải lại trang | Layer Blur và chế độ Advanced còn nguyên |
| C-08 | Dịch sang tiếng Việt, chế độ Standard (19 credit) | Bản dịch đúng nghĩa, hiện trên video và timeline |
| C-09 | Bấm Dịch khi chưa chọn chế độ | Hiện hộp thoại bắt chọn chế độ |
| C-10 | Ctrl+B cắt clip Text | 1 clip thành 2; Ctrl+Z gộp lại |
| C-11 | Ctrl+D nhân đôi clip | Bản sao nằm sau clip gốc; Ctrl+Z gỡ |
| C-12 | Khóa layer rồi thử cắt | Không cắt được, nút sửa/xóa mờ đi |
| C-13 | Ẩn layer Text | Chữ biến khỏi video, hiện lại được |
| C-14 | Thêm layer Image (PNG) | Ảnh hiện trên video và timeline |
| C-15 | Thêm layer Audio (mp3) | Có hộp xác nhận 1 credit lưu trữ; hàng Audio xuất hiện |
| C-16 | Tab Phụ đề | 8 mẫu, phông, cỡ, màu, vị trí; video đổi theo |
| C-17 | Lồng tiếng giọng đơn, Economy | 5 câu "Ready", hàng Voiceover xuất hiện |
| C-18 | Điện thoại 390x844 | Không tràn ngang; xem QA-012 |
| C-19 | Kéo cạnh phải clip Text | Clip dài ra; Ctrl+Z trả lại |
| C-20 | Ctrl+C rồi Ctrl+V tại đầu đọc | Clip dán đúng vị trí playhead; Ctrl+Z gỡ |
| C-21 | Kéo đổi thứ tự layer | Text lên trên Image |
| C-22 | Thêm layer Video (mp4) | Có xác nhận 1 credit; hàng mới; timeline dài ra |
| C-23 | Kéo thanh "Resize timeline" lên | Thấy đủ 9 layer |

### Không đạt (1)

| Ca | Nội dung | Kết quả |
| --- | --- | --- |
| C-24 | Tablet 820x1180, đã tải lại | Không thấy video và timeline. Xem [QA-015](#qa-015) |

### Ghi nhận, cần thêm công cụ (2)

| Ca | Nội dung | Ghi chú |
| --- | --- | --- |
| C-04 | Ctrl+Shift+B khi chưa chọn Blur | Không chạy, đúng thiết kế, im lặng. Xem [QA-004](#qa-004) |
| C-25 | Chọn nhiều clip bằng Shift+Click | **Chưa kết luận.** Công cụ không giả lập được phím Shift, nên không tính đạt hay lỗi |

### Chưa kiểm

- Snap (hút mép khi kéo clip).
- Chọn nhiều clip.
- Lồng tiếng đa giọng và các nhà cung cấp khác Economy (xem lưu ý trong [QA-010](#qa-010)).
- Quét phụ đề trên màn hình (OCR).
- Accessibility: chưa chạy axe, chưa dùng screen reader.
- Trình duyệt khác ngoài Chromium.
- Download và xuất file, theo yêu cầu bỏ qua.

## Nguồn đối chiếu và dữ liệu thử

- **Run:** `.design-kit/runs/20261214-2030-studio-edit-audit/`. Báo cáo gốc `audit-report.md`, ảnh trong `screenshots/before/`.
- **Dữ liệu thử còn lại trong tài khoản admin:** dự án 137 (`QA-studio-edit-01`) và 138 (`QA-studio-edit-02`, có layer Text, Image, Audio, Video, Blur, bản dịch và giọng lồng tiếng). Nên xóa khi không cần.
- **Toàn vẹn mã nguồn:** thư mục ứng dụng chỉ đọc. Băm mã nguồn trước và sau khi kiểm đã được ghi trong `run.json`.
- **Chưa làm:** chưa có `coverage.json` và `findings.json` đầy đủ theo định dạng của bộ công cụ. Run hiện ở trạng thái đang dở, không công bố GO hay NO_GO.


- Blur để End = 0 (hoặc trống) thì làm mờ cả video → giờ tự điền End bằng cuối video. Ô Start/End cũng lưu khi bấm Enter, không chỉ khi bấm ra ngoài.
- Ctrl+D / Ctrl+V xong chỉnh lại trúng bản gốc → giờ bản sao được chọn sẵn, chỉnh là sửa bản mới.
- Khóa lớp Blur nhưng bấm vào chữ "Làm mờ video" vẫn bật/tắt được → giờ khóa chặn cả hàng (công tắc, nhãn, mô tả).
- Bấm clip Blur là bảng chỉnh bật lên che mất 3 tay kéo bên phải → giờ bấm chỉ chọn clip, muốn mở bảng thì bấm nút bút chì hoặc Enter.
- Vùng Blur chưa tới giờ hoặc đã hết giờ vẫn hiện khung như đang có hiệu lực → giờ ẩn đi, chỉ vùng đang chọn mới luôn hiện.
- Thanh độ mờ không có tên, hai nút đồng hồ trùng tên → giờ có đủ tên ("Độ mờ", "Đặt điểm đầu/cuối tại playhead"), nhiều vùng thì thêm số #n.
- Trên điện thoại, kéo giữa hộp chữ nhỏ lại thành phóng to → giờ kéo giữa là di chuyển, muốn đổi cỡ thì kéo góc.
- Dòng "Chưa có phụ đề" đè lên clip Source trên timeline → giờ chỉ hiện khi timeline chưa có clip nào.
- Lớp Blur đã khóa vẫn hiện 8 tay kéo như sửa được → giờ chỉ còn viền, không còn tay kéo, kéo không đổi gì.
- Mở lại dự án có clip bị đảo thì hình đầu sai, bấm Phát nhảy tới giữa video → giờ mở lên đúng đầu timeline, phát bình thường.
- Bấm thước ra phần sau khi hết video thì preview giữ hình của chỗ vừa dừng → giờ luôn hiện nền trống (mặc định đen).