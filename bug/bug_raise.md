# 4KStudio · Danh sách việc để chọn cho Studio

**50 mã · Bản cập nhật sau khi kiểm 11 mục QA, 13/12/2026 · Gate D: chờ duyệt từng việc.**

| Loại việc | Số lượng | Chọn khi nào? |
| --- | ---: | --- |
| [I. Lỗi đã xác nhận](#loi) | **28** | Đã tái hiện. Chọn mã UX để sửa đúng hành vi mô tả. Có 18 lỗi P2 và 10 lỗi P3. |
| [II. Cải tiến đề xuất](#cai-tien) | **10** | Chọn mã ENH nếu muốn thay đổi cách làm hoặc thêm tiện ích. Đây không phải 10 lỗi mới. |
| [III. Cần kiểm chứng](#kiem-tra) | **12** | 11 mục vừa rà: 3 đạt, 3 một phần, 1 bị chặn, 4 không có thao tác tương ứng trong luồng đã kiểm. E02b đạt từ trước, không chạy lại. |

**Cập nhật QA:** [Phần III](#kiem-tra) ghi rõ kết quả, giới hạn và tệp bằng chứng cho từng mã. [Bản 50 việc chi tiết trước đợt này](https://chatgpt.com/api/library/files/libfile_4395822a41188191b6834749ca4b532f/download) được giữ nguyên. Nội dung 28 lỗi và 10 cải tiến dưới đây không thay đổi.

**Bối cảnh bản chi tiết:** Giữ nguyên 50 mã và mức ưu tiên từ [danh sách trước](https://chatgpt.com/api/library/files/libfile_f9a6995793d4819180fead7611b0c221/download). Mỗi việc giải thích tình huống người dựng gặp, kết quả và ảnh hưởng. Năm lượt Astra 6.3 Extra High bổ sung bằng chứng cho [UX-028](#ux-028), [UX-029](#ux-029), [UX-027](#ux-027), [UX-026](#ux-026) và [UX-022](#ux-022): 16/25 kịch bản đạt, 9 không đạt, không thêm mã. Không sửa ứng dụng.

**Phân biệt nhanh:** [UX-011](#ux-011) đã thấy sai trong **MP4**. Ở UX-028 và UX-029, màn hình **xem trước** sai nhưng tệp tải từ từng dự án thử mới không lặp lỗi tại những mốc đã kiểm. Với UX-026 và UX-027, thay đổi nhầm **được ghi vào dữ liệu**. UX-022 làm mất **chỗ đang làm việc**, không mất bản dựng.

## Chọn việc theo mục tiêu

| Nếu đang gặp tình huống này | Nên xem |
| --- | --- |
| File giao khách bị mờ trước lúc cần che | [UX-011](#ux-011). Tạm điền End bằng số lớn hơn Start. Cần chốt riêng cách xử lý hai mốc dương trùng nhau. |
| Mở lại dự án, bấm Phát nhảy sang đoạn khác | [UX-028](#ux-028). Tạm bấm thước gần giây 0 trước khi phát. |
| Vừa sao chép vùng mờ hoặc chữ, sửa lại trúng bản gốc | [UX-027](#ux-027). Tạm chọn lại bản sao trước khi chỉnh. |
| Lớp đã khóa nhưng hiệu ứng bị tắt | [UX-026](#ux-026). Tránh bấm nhãn và mô tả công tắc Blur khi khóa. |
| Tua vào đoạn sau clip cuối mà hình thay đổi theo lần tua | [UX-029](#ux-029). Tạm dùng thanh tua toàn màn hình. |
| Chỉ muốn kéo vùng mờ, không muốn bảng che tay kéo | [UX-012](#ux-012) + [UX-010](#ux-010). Để canh nhanh theo câu, xem [ENH-03](#enh-03) đến [ENH-07](#enh-07). |
| Đã có file lồng tiếng nhưng khi mở lại Studio báo cần tạo lại | [UX-019](#ux-019) cho trường hợp nhập câu dịch thiếu mã riêng. |

**Cách chọn:** gửi danh sách mã, ví dụ `UX-011, UX-028`. Mỗi mã duyệt riêng. Chọn một mã không đồng nghĩa duyệt mã liên quan, thay đổi phí, nhà cung cấp hay quy tắc sản phẩm còn để ngỏ. UX-003 là thông tin về phụ đề đã có câu; ENH-10 là quyết định riêng về xuất video chưa có câu nào.

**Cách đọc:** P2 ảnh hưởng thao tác hoặc kết quả, P3 thường liên quan thông tin và phục hồi. “Nghiệm thu” là điều phải kiểm lại sau khi sửa, trừ E02b đã đạt. “Điểm đối chiếu” dành cho người cần tìm bằng chứng hoặc vị trí trong mã nguồn.

**Từ ngữ trong danh sách:** timeline là thước thời gian của bản dựng; playhead là vạch chỉ lúc đang xem. Mốc này có thể khác số giây trong file gốc sau khi cắt và đảo đoạn. Layer/track là lớp hoặc hàng trên timeline; cue là một câu có giờ bắt đầu và kết thúc. Inspector là bảng chỉnh chi tiết. Focus là nơi đang nhận thao tác bàn phím. ID là mã dùng để phân biệt từng mục.

**Phạm vi:** từ Projects đến Studio, không gồm quản lý thư mục và hồ sơ. Bản kiểm `develop@99c014d86c216f5aad30d1e3f0b5b51a9cdc88aa`, dự án thử cục bộ, không phải dữ liệu khách hàng thật. Tên nhóm giọng và điều kiện trên giao diện được ghi theo bản này.

## Tra nhanh theo nhóm

| Nhóm | Mã để chọn |
| --- | --- |
| Chọn, kéo, sao chép và canh Blur hoặc lớp hình | [UX-011](#ux-011), [UX-012](#ux-012), [UX-010](#ux-010), [UX-014](#ux-014), [UX-020](#ux-020), [UX-021](#ux-021), [UX-024](#ux-024), [UX-026](#ux-026), [UX-027](#ux-027); [ENH-01](#enh-01), [ENH-02](#enh-02), [ENH-03](#enh-03), [ENH-04](#enh-04), [ENH-05](#enh-05), [ENH-06](#enh-06), [ENH-07](#enh-07) |
| Xem lại sau khi đảo hoặc xén clip, tua vào phần trống cuối | [UX-028](#ux-028), [UX-029](#ux-029) |
| Câu dịch, lồng tiếng, tệp âm thanh | [UX-019](#ux-019), [UX-007](#ux-007), [UX-018](#ux-018); [ENH-08](#enh-08) |
| Phụ đề, xuất file và tải lại | [UX-003](#ux-003), [UX-013](#ux-013), [UX-017](#ux-017); [ENH-09](#enh-09), [ENH-10](#enh-10) |
| Bàn phím, hộp thoại và đổi bố cục | [UX-002](#ux-002), [UX-006](#ux-006), [UX-009](#ux-009), [UX-015](#ux-015), [UX-022](#ux-022), [UX-023](#ux-023), [UX-025](#ux-025) |
| Chọn nguồn, nhận dạng và thông báo | [UX-016](#ux-016), [UX-004](#ux-004), [UX-005](#ux-005), [UX-008](#ux-008) |
| Các bước cần kiểm riêng | [Phần III](#kiem-tra) |

<a id="loi"></a>

## I. Lỗi đã xác nhận · 18 P2 và 10 P3

Các đường dẫn “Điểm đối chiếu” là gợi ý để tìm đúng logic; đường không có tiền tố backend tính từ `frontend/src/`. Khi nghiệm thu, đi lại bằng giao diện ở kích thước màn hình đã phát hiện, rồi kiểm đối chứng ở kích thước còn lại nếu có cùng chức năng.

<a id="ux-011"></a>

### UX-011 · P2 · MP4 làm mờ sai thời điểm khi End trống hoặc bằng Start dương

**Vấn đề đã thấy:**

- **Thao tác:** Trong Edit nâng cao, đặt một vùng Blur bắt đầu ở giây 10 của clip 34 giây. Ở ô End, nhấn Ctrl+A rồi Backspace để xóa, lưu, mở lại và xuất MP4. So cùng vị trí trên hình ở giây 3 và 8.
- **Mong đợi và thực tế:** Trước giây 10, cả màn hình xem trước và file giao khách đều phải rõ. Màn hình đúng, nhưng MP4 đã mờ ở cả hai mốc. Ô End gợi ý 34,0 trong khi dữ liệu lưu là 0. Khi nhập hẳn số 34 cho cùng vùng, file lại đúng.
- **Ảnh hưởng:** Người dựng có thể duyệt một đoạn hoàn toàn rõ trên màn hình nhưng gửi đi file che mất chi tiết. Một biến thể khác là nhập cả Start và End bằng 5 giây: preview chỉ mờ tại mốc 5 nhưng file mờ ở cả 15 mốc đã lấy mẫu. Đây là lỗi trên file, khác đường viền gây hiểu nhầm ở UX-010.

- **Bằng chứng bổ sung:** Worker FFmpeg thật chia video 60,80 giây thành ba phần tại giây 10 và 34. Ở 9,833 giây, [MP4 A · bỏ trống End](https://chatgpt.com/api/library/files/libfile_05cf77d357f081919bef278ac83e0501/download) đã mờ, [MP4 B · End 34](https://chatgpt.com/api/library/files/libfile_953f5d87531c8191b4faffe1a71da232/download) còn nét. Vùng riêng **5/5** chỉ mờ ở giây 5 trên preview nhưng mờ ở cả 15 mốc lấy mẫu trên hai file, kể cả trước và sau giây 5. Vùng **0/0** theo quy ước cũ mờ suốt là đúng.
- **Đề xuất:** Phân biệt rõ 0/0, Start dương + End mở, hai mốc dương trùng nhau và khoảng hữu hạn. Dùng cùng quy tắc cho ô nhập, dữ liệu lưu, preview và xuất, kể cả nhánh dự phòng. **Cần chọn riêng cho 5/5:** từ chối và giải thích, hoặc cho hiệu lực đúng một khung hình; không ngầm làm mờ toàn clip.
- **Nghiệm thu:** Lưu, mở lại, so preview với MP4 khi xuất một phần và ba phần. Với 10/trống và 10/34, trước 10 phải nét, tại 10 và 22 phải mờ. 10/34 vẫn mờ ở 34 và nét ở 34,208; 10/trống tiếp tục mờ trong phần kéo dài như đối chứng. Kiểm 5/5 trước, tại và sau giây 5 theo lựa chọn đã duyệt, giữ 0/0 toàn thời gian. Không đổi ID hoặc vị trí vùng khác.
- **Điểm đối chiếu:** R3-RENDER-01…04 trong ma trận 13 kịch bản; `StudioVideoPlayer.tsx:1935–1936`, `backend/app/services/projects/studio/operations/render_plan.py:139–147`, `backend/app/pipeline/blur_masks.py:57–61,88–107`, `backend/app/pipeline/editor.py:371–391`. [Đối chiếu hình ảnh](https://chatgpt.com/api/library/files/libfile_a78f319874ec819199490bca1285940c/download)
- **Cách tránh đã thử:** Nhập End bằng số lớn hơn Start, chẳng hạn 10–34. Kiểm lại đoạn trước Start trong file tải về. End hữu hạn không tự tăng khi kéo dài timeline.

<a id="ux-028"></a>

### UX-028 · P2 · Mở lại sau khi đảo clip: hình đầu sai, bấm Phát nhảy sang đoạn sau

**Vấn đề đã thấy:**

- **Thao tác:** Cắt một video 34 giây rồi đưa phần sau lên đầu. Bản dựng phải phát phần nguồn từ 13,055 đến 34 giây trước, sau đó mới quay về phần nguồn từ 0 đến 10 giây. Lưu và mở lại. Chờ tải xong, không đụng vào thước thời gian, nhấn Space hoặc nút Phát rồi dừng sau khoảng một giây.
- **Mong đợi và thực tế:** Đồng hồ phải ở gần giây 1 và hình phải thuộc đoạn đầu đã xén. Thực tế, ngay khi đồng hồ báo 0, hình đã giống đầu file gốc. Sau lần phát ngắn, đồng hồ nhảy tới **21,75 giây khi dùng Space** và **21,76 giây khi dùng nút Phát**, qua cả điểm nối 20,945 giây.
- **Ảnh hưởng:** Người dựng có thể tưởng đã cắt nhầm hoặc mất gần cả đoạn đầu. Thứ tự và mốc cắt đã lưu vẫn đúng. Khi kiểm file tải từ chính dự án QA tái hiện lỗi, **10/10 mẫu** khớp thứ tự đã dựng hơn thứ tự nguồn. Lỗi thấy trong preview; chưa thấy MP4 này nhảy theo.

- **Đề xuất:** Khi mở, xác định clip tại playhead và đưa video tới đúng mốc nguồn của clip đó trước khi đồng bộ sự kiện phát đầu tiên. Không lấy đồng hồ video gốc làm đồng hồ toàn bản dựng.
- **Nghiệm thu:** Mở lại và phát ngay bằng cả hai cách, không cần chạm thước. Ở 0 thấy đầu đoạn đã xén; sau một giây vẫn ở đoạn đầu và đồng hồ xấp xỉ một giây. Tua về 0, phát qua điểm nối và chuyển dự án không làm lệch mốc. Sau sửa, xuất lại MP4 của chính dự án kiểm để so với preview và bản đối chứng X1-04.
- **Điểm đối chiếu:** T63-7, `time/T7.json`, `time/T7-control.json`: hai lần thử trước nhảy đến 21,89 và 21,98 giây. **Kiểm bổ sung X1-01…04:** dự án QA #1 dựng lại đúng cấu trúc T63-7 vì môi trường cũ đã dọn. Trên chính #1 bản lưu 5, lỗi vẫn tái hiện sau khi xuất. MP4 tải từ #1 (743 khung, 24 hình/giây) được so ở 10 mốc gồm đầu và hai phía điểm nối, xem `startup/frames.json`. Không lấy MP4 từ dự án R02 trước đây để thay thế. Kết quả không áp dụng cho mọi file. Không mở lại UX-001 về video thay thế.
- **Cách tránh đã thử:** Sau khi mở lại, bấm thước gần đầu (0,02 giây) rồi phát. Vạch phát dừng đúng đoạn đầu ở 0,84 giây trong X1-03 và 0,96 giây ở lượt trước.

<a id="ux-027"></a>

### UX-027 · P2 · Nhân đôi hoặc dán: timeline chọn bản sao nhưng bảng chỉnh vẫn sửa bản gốc

**Vấn đề đã thấy:**

- **Thao tác:** Chọn vùng Blur từ giây 2 đến 10, mở bảng chỉnh và nhấn Ctrl+D. Timeline tô bản sao từ giây 10 đến 18. Không bấm chọn lại, tăng độ mờ ngay trên thẻ đang sáng. Thử tương tự khi dán bằng Ctrl+V hoặc nhân đôi một đoạn chữ.
- **Mong đợi và thực tế:** Khi bản sao được chọn, chỉ bản sao được phép đổi. Thực tế, bảng và khung trên video còn chỉ vào bản gốc. Ở ca đầu, độ mờ gốc từ 20 lên 40 còn bản sao vẫn 20. Trong một phép thử riêng, lệnh Delete lại xóa đúng bản sao. Ở ca chữ, sau Ctrl+D, bản gốc từ “FIRST” thành “Edited” trong khi bản sao vẫn là “FIRST”.
- **Ảnh hưởng:** Đây là chỉnh nhầm dữ liệu, không chỉ tô sáng nhầm. Khi tạo nhiều vùng giống nhau, người dựng có thể vô tình thay một vùng đã hoàn tất. Đóng bảng trước khi sao chép cũng không ngăn lựa chọn trên khung hình lệch với timeline.

- **Đề xuất:** Sau khi nhân đôi hoặc dán, dùng cùng mã mục và lớp đang chọn cho timeline, bảng chỉnh sửa và khung hình. Đưa thẻ đích và mốc thời gian vào tầm nhìn. Áp dụng cho hai loại đã tái hiện lỗi: Blur và chữ.
- **Nghiệm thu:** Sau Ctrl+D, cả ba nơi cùng chọn 10–18 giây. Chỉnh lên 40 rồi mở lại, vùng 2–10 vẫn 20, bản sao là 40. Kiểm Delete, Undo, Redo và đổi track: không còn thao tác trỏ vào ID cũ. Lặp với Ctrl+V, vùng ngắn trên lớp cũ và vùng trọn video tạo lớp mới, bảng đang mở và đang đóng. Khi nhân đôi chữ, chỉ nội dung bản sao được đổi. Không tự mở bảng đang đóng.
- **Điểm đối chiếu:** H03, `history/03-duplicate.json`, `history/06-strength.json`; ảnh 06–08 trong `history/screenshots/`. **X3-01…06:** với vùng chiếm trọn video, nhân đôi sang lớp mới rồi chỉnh làm gốc 20→41, bản sao 20. Với vùng ngắn dán cùng lớp rồi chỉnh, gốc 20→30, bản sao 20. Ctrl+D và Ctrl+V đều có ca lệch lựa chọn. Undo/Redo khôi phục đúng dữ liệu Blur ở ca đối chứng, chưa khẳng định lựa chọn sau Redo.
- **Cách tránh đã thử:** Bấm lại chính bản sao trên timeline, kiểm mốc và nội dung trong bảng rồi mới sửa. Sau mở lại, cặp Blur giữ mức gốc 30 và bản sao 48; hai dòng chữ giữ riêng “Edited” và “Copy”.

<a id="ux-026"></a>

### UX-026 · P2 · Bấm nhãn hoặc mô tả vẫn bật tắt được Blur của lớp đã khóa

**Vấn đề đã thấy:**

- **Thao tác:** Chọn một vùng Blur đang có hiệu lực, khóa lớp chứa nó rồi mở bảng chỉnh. Bấm trực tiếp công tắc, sau đó thử bấm chữ “Làm mờ video” và dòng mô tả bên dưới. Tải lại dự án sau khi tắt bằng nhãn.
- **Mong đợi và thực tế:** Khi lớp đã khóa, cả ba chỗ phải chỉ cho xem. Nút gạt đúng là không bấm được, nhưng bấm nhãn lại làm hiệu ứng biến mất. Tải lại vẫn thấy lớp khóa và hiệu ứng tắt. Bấm dòng mô tả còn bật được hiệu ứng trở lại trong lúc khóa.
- **Ảnh hưởng:** Người dựng có thể tắt nhầm vùng cần che mà vẫn thấy biểu tượng khóa. Dữ liệu thay đổi và được lưu, khác với UX-024 chỉ hiện các điểm kéo không dùng được. Chưa dùng ca này để kết luận file xuất bị ảnh hưởng.

- **Đề xuất:** Cùng kiểm tra trạng thái khóa cho công tắc, nhãn, dòng mô tả và cả hàng. Cho phép chọn để xem nhưng không ghi dữ liệu hoặc thêm bước hoàn tác khi lớp bị khóa.
- **Nghiệm thu:** Khóa rồi thử bấm nút, nhãn và nền hàng. Hiệu ứng, phiên bản lưu và lịch sử phải giữ nguyên sau khi mở lại. Mở khóa, bật/tắt chỉ sinh một bước mỗi lần. Kiểm trong và ngoài thời gian hiệu lực, không đổi lớp khác. Thử riêng dòng mô tả dưới nhãn. Kiểm Tab khi khóa và Enter khi mở khóa; giữ hành vi đúng của chữ và ảnh.
- **Điểm đối chiếu:** H02, `history/02-label.json`, `history/05-control.json`; ảnh 03–05 trong `history/screenshots/`. **X4-01…06:** khi lớp đang khóa, nhãn tắt hiệu ứng (bản lưu 2→3), mô tả bật lại (3→4). Tab bỏ qua nút bị khóa; khi mở khóa, Enter bật/tắt đúng. Nền chữ và hai điều khiển ảnh đã thử không đổi khi khóa; ảnh không có công tắc giống Blur.
- **Cách tránh đã thử:** Không bấm nhãn hoặc mô tả khi khóa. Tải lại không phục hồi hiệu ứng đã tắt. Ở ca đối chứng, sau khi mở khóa có thể dùng Enter trên công tắc để bật/tắt đúng.

<a id="ux-029"></a>

### UX-029 · P2 · Tua vào cùng một mốc sau khi hết video lại thấy hai hình khác nhau

**Vấn đề đã thấy:**

- **Thao tác:** Dùng bản dựng có hình nguồn kết thúc ở giây 25,70 nhưng một vùng Blur còn nằm từ 27,20 đến 30,80 giây. Tạm dừng ở 22,60 rồi bấm thước timeline đến 28,05. Quay lại 24,40, tạm dừng và bấm đúng mốc 28,05 lần nữa.
- **Mong đợi và thực tế:** Cùng thời điểm phải cho cùng một hình. Lần đầu Studio giữ hình của 22,60, lần sau giữ hình của 24,40. Trong vùng ảnh đo được, mỗi ảnh đích trùng hoàn toàn với ảnh ngay trước lần tua đó. Ở lần kiểm trước, chờ thêm 2,3 giây cũng không thay đổi.
- **Ảnh hưởng:** Người dựng có thể tưởng đoạn đã cắt vẫn còn ở cuối video. Tua bằng thanh trong chế độ toàn màn hình hoặc phát liên tục lại thấy nền đen. MP4 cùng dự án thử cũng chỉ có nền đen và dấu 4KStudio ở hai khung gần mốc đã chọn. Cần chốt riêng cách sản phẩm muốn hiển thị phần trống.

- **Đề xuất:** Cùng bản dựng và cùng thời điểm phải cho cùng hình, không phụ thuộc lần tua trước. Tính lại hình nền khi không có clip video và giữ lớp phủ đúng lịch. **Quyết định riêng:** dùng nền trống hay giữ một khung cuối cố định. Không coi một trong hai là mặc định đã duyệt.
- **Nghiệm thu:** Lặp hai đường tua trên, phát rồi dừng tại cùng 28,05, tải lại và tua từ cuối về. Ảnh đích phải nhất quán theo quy tắc đã chọn, không giữ khung ngẫu nhiên. Kiểm hai phía mốc 25,70 và lớp phủ đang chạy. Sau sửa, đối chiếu lại thanh tua toàn màn hình và MP4 từ đúng dự án tại các mốc quanh 28,05 giây.
- **Điểm đối chiếu:** T63-6, `time/gap-repeat.json`, `time/gap-comparison.json`, `time/gap-play.json`. **X2-01…04:** dự án QA #2 bản lưu 7. Tại 28,05 giây, hai ảnh khác nhau trung bình 5,52 trên thang 255 ở vùng đo. Video tải từ chính dự án này có 739 khung: 25,625 giây còn hình nguồn, 28,042 và 28,083 giây là nền đen có dấu, xem `tail/frames.json`. Chỉ kết luận cho bản thử này.
- **Cách tránh đã thử:** Dùng thanh tua ở chế độ toàn màn hình. Từ cả hai mốc, hình tại 28,05 giây đều là nền đen, khớp vùng đo khi phát liên tục đến 28,02 giây. Thoát toàn màn hình vẫn giữ hình đó.

<a id="ux-019"></a>

### UX-019 · P2 · Mở lại dự án bị mất liên kết giọng đọc khi câu dịch nhập từ JSON thiếu ID

**Vấn đề đã thấy:**

- **Thao tác:** Trong phần dịch, nhập một file JSON có dòng dịch chưa có mã riêng (ID). Studio chấp nhận file. Tạo lồng tiếng bằng Google Standard rồi mở lại dự án trong phiên mới.
- **Mong đợi và thực tế:** Vì file tiếng đã tạo thành công, dòng đó phải tiếp tục cho nghe đúng bản cũ. Thực tế, file WAV vẫn còn nhưng Studio không nối được nó với dòng dịch khi mở lại và báo cần lồng tiếng lại.
- **Ảnh hưởng:** Người dùng có thể bấm tạo lần nữa, mất thời gian và có nguy cơ tốn thêm phí. Chưa ghi nhận khoản trừ trùng trong ca này. Không suy rộng ra mọi dự án, nhất là các dòng dịch đã có ID.

- **Phạm vi xác nhận:** bằng chứng Studio trước đó với Google Standard thật. Lượt kiểm 149 thao tác Advanced không chạy lại nhà cung cấp và không phủ định lỗi này.
- **Đề xuất:** Gán ID ổn định cho cue trước khi tạo TTS và dùng cùng ID khi dựng lại project. Không tự tạo lại giọng, không tính tiền để “sửa” màn hình. Kiểm riêng dữ liệu cũ trước khi quyết định có cần migration.
- **Nghiệm thu:** Import row không ID → phát Google Standard → reload thấy đúng row Ready, âm thanh/hash vẫn của job cũ, không thêm job và không charge lại. ID ổn định qua lần reload; row có ID sẵn không đổi; phương án tương thích kho cũ xem xét riêng, không đổi ID sau khi đã có liên kết test.
- **Điểm đối chiếu:** `features/studio/StudioContext.tsx`, `backend/app/services/projects/studio/document_view.py` và luồng chuẩn hóa import; giới hạn sửa theo phạm vi được duyệt.

<a id="ux-012"></a>

### UX-012 · P2 · Chọn vùng Blur trên timeline mà không chắn tay kéo

**Vấn đề đã thấy:**

- **Thao tác:** Trong Edit nâng cao trên máy tính, bấm một đoạn Blur trên timeline để chỉnh kích thước vùng ở bên phải khung hình. Thử kéo góc trên phải, cạnh phải hoặc góc dưới phải mà không mở thêm lệnh nào.
- **Mong đợi và thực tế:** Người dựng muốn kéo ngay vùng vừa chọn. Studio tự mở một bảng chỉnh chi tiết 352 × 499 px phủ lên phía phải video. Ba trong tám điểm kéo nằm dưới bảng nên thao tác rơi vào bảng, không vào vùng Blur.
- **Ảnh hưởng:** Mỗi lần đổi vùng lại có thể phải đóng bảng mới chỉnh được. Đây là bảng nổi, không khóa toàn màn hình. **Cách tránh đã thử:** nhấn Escape, vùng vẫn được chọn và cả 8 điểm đều nhận thao tác. Chọn trực tiếp đường viền trên hình cũng không tự mở lại bảng trong ca này.

- **Đề xuất:** Một click chỉ chọn vùng và hiện tay nắm; muốn cấu hình chi tiết thì dùng nút bút chì/Sửa hoặc Enter. Giữ lựa chọn sau Escape.
- **Nghiệm thu:** Click chỉ chọn và kéo được cả 8 tay nắm. Nút Sửa/bút chì hoặc Enter mở chi tiết có chủ đích; Escape đóng và giữ vùng chọn. Không kéo các tool khác vào đổi hành vi.
- **Điểm đối chiếu:** `features/studio/StudioTimelineFrame.tsx`, `pages/Studio.tsx`, `features/studio/StudioLayerPanel.tsx`.

<a id="ux-010"></a>

### UX-010 · P2 · Phân biệt vùng Blur đang có hiệu lực với vùng ngoài thời gian

**Vấn đề đã thấy:**

- **Thao tác:** Tạo ba vùng làm mờ khác vị trí, lần lượt chạy ở giây 2–5, 10–13 và 20–24. Mở phần chỉnh Blur nâng cao, dừng ở giây 0 rồi lần lượt chuyển đến 3, 8, 11, 16, 22 và 27.
- **Mong đợi và thực tế:** Ở giây 0 không vùng nào đang chạy; giây 11 chỉ có vùng thứ hai. Tuy vậy cả ba khung viền trông như đang có hiệu lực tại cả bảy mốc. Khi so các điểm ảnh, phần hình thực sự bị mờ chỉ xuất hiện đúng lúc tại 3, 11 và 22 giây.
- **Ảnh hưởng:** Người dựng khó biết đang che phần nào, có thể kéo nhầm vùng của một cảnh khác hoặc tưởng cả video bị làm mờ. Các khoảng trong ca này đều có điểm kết thúc cụ thể. Lỗi ở dấu hướng dẫn chỉnh sửa, không phải lịch áp dụng hiệu ứng trong MP4.

- **Ranh giới:** Bảy mốc kiểm với ba khoảng **có End hữu hạn** cho pixel và file đúng thời điểm nhưng guide sai. Khi **End trống hoặc trùng Start dương**, file xuất có thể sai thật: xem UX-011. Không sửa renderer dưới danh nghĩa UX-010.
- **Đề xuất:** Chỉ vùng có hiệu lực tại playhead mới dùng kiểu hiển thị active. Danh sách timeline vẫn giữ tất cả vùng; khi người dùng sửa một vùng, cập nhật theo ID thay vì ghi đè danh sách đang thấy. Không sửa bộ render. Có thể chọn ENH-02 để vẫn cho nhìn thấy nét đứt ngoài thời gian.
- **Nghiệm thu:** Giờ active ở 3/11/22s đúng vùng; 0/8/16/27s không giả active. Sửa, lưu và reload vẫn giữ nguyên ID vùng off-time, hidden/locked. Không lọc mất dữ liệu hay đổi renderer.
- **Điểm đối chiếu:** `features/studio/BlurOverlay.tsx`, `features/studio/StudioVideoPlayer.tsx`, `pages/Studio.tsx`.

<a id="ux-003"></a>

### UX-003 · P2 · Nói đúng điều kiện và phí khi áp dụng phụ đề

**Vấn đề đã thấy:**

- **Thao tác:** Ở giao diện hẹp 390 px, mở mục Phụ đề của dự án có năm câu nguyên ngữ nhưng chưa dịch. Đọc hướng dẫn rồi thử nút “Áp dụng · 3 credit”.
- **Mong đợi và thực tế:** Hướng dẫn nói phải có bản dịch trước. Nút vẫn cho chạy, hệ thống tính 3 credit trong ca thử và tạo file phụ đề ASS gồm năm câu bằng ngôn ngữ gốc. Lẽ ra trước khi bấm, người dùng phải biết có được dùng bản gốc hay không, sẽ nhận gì và mất bao nhiêu.
- **Ảnh hưởng:** Người dựng có thể dịch thêm chỉ vì nghĩ đó là bắt buộc, hoặc trả phí trong khi chờ một bản phụ đề khác. Dự án ở đây đã có lời gốc. Trường hợp chưa có câu nào nằm riêng ở ENH-10.

- **Đề xuất:** Tách hai lựa chọn “Dùng phụ đề gốc” và “Dùng bản dịch” trong hướng dẫn trước nút Áp dụng. Chỉ nói bắt buộc dịch khi thật sự cần; cho thấy phí và đầu ra trước khi gửi job. Không đổi giá hoặc mở thêm loại export trong ticket này.
- **Nghiệm thu:** Chạy riêng dự án chỉ có phụ đề gốc và dự án đã dịch. Phần hướng dẫn, nội dung ASS thực tạo và giá báo trước CTA phải khớp từng trường hợp ở VI/EN; Cancel không trừ credit. Không thay điều kiện xuất video không có cue trong ticket này.
- **Điểm đối chiếu:** `features/studio/mobile/MobileSubtitlePanel.tsx`, `features/studio/StudioExportModal.tsx`, locale VI/EN.

<a id="ux-016"></a>

### UX-016 · P2 · Không để báo giá treo khi chọn lại Original

**Vấn đề đã thấy:**

- **Thao tác:** Ở Studio trên máy tính, thêm video bằng “From project”, chọn bản “Original”. Chờ đến khi hiện báo giá 1 credit, sau đó chọn lại đúng “Original” của cùng nguồn.
- **Mong đợi và thực tế:** Người dùng chưa đổi nguồn hoặc phiên bản nên phải tiếp tục thấy một mức phí hợp lệ. Thực tế báo giá biến mất, trạng thái tải kéo dài hơn 15 giây và nút Confirm không bấm được trong thời gian quan sát.
- **Ảnh hưởng:** Không thể nhập tiếp ngay từ màn hình này. **Cách tránh đã thử:** bấm Cancel, mở lại hộp và chọn nguồn; báo giá trở lại và nhập được. Ca thử không chứng minh yêu cầu bị treo vĩnh viễn hay đã trừ phí.

- **Đề xuất:** Xem thao tác chọn lại đúng phiên bản là không đổi. Giữ báo giá hợp lệ hoặc lấy lại minh bạch; chỉ gửi yêu cầu mới khi đổi lựa chọn, có nút thử lại khi lỗi.
- **Nghiệm thu:** Giữ báo giá hợp lệ cho cùng version; đổi version lấy quote mới; lỗi thật có retry, không charge trước Confirm; chọn Original/Latest và Undo vẫn đúng.
- **Điểm đối chiếu:** `features/studio/StudioVideoSourceDialog.tsx`.

<a id="ux-002"></a>

### UX-002 · P2 · Giữ focus trong hộp Xuất video

**Vấn đề đã thấy:**

- **Thao tác:** Trên máy tính, dùng bàn phím đến Download, nhấn Enter để mở hộp Xuất video rồi nhấn Tab và Space. Thử đóng bằng Close. Trên giao diện 390 px, thử lại khi con trỏ bàn phím đang ở Close.
- **Mong đợi và thực tế:** Khi hộp mở, bàn phím chỉ nên tác động vào các nút trong hộp. Trên máy tính, Tab đi sang Fullscreen phía sau, Space làm video chạy từ 3,93 đến 4,58 giây. Đóng hộp bằng Close xong, bàn phím không trở về Download.
- **Ảnh hưởng:** Người dùng tưởng mình xác nhận hoặc đóng hộp, nhưng lại làm thay đổi đoạn đang xem. Trên màn hình 390 px, Tab ở đúng trong hộp mà một số phím vẫn điều khiển video phía dưới. Cần kiểm cả vị trí bàn phím lẫn tác dụng thật của phím.

- **Bổ sung từ Advanced:** Desktop Enter mở Download nhưng focus không vào hộp. Ở 390px, Tab/Shift+Tab **giữ trong hộp đúng**, nhưng Shift+mũi tên vẫn tua nền. Khi focus ngay nút Close, Space phát video dưới hộp thay vì đóng.
- **Đề xuất:** Đặt focus vào hộp khi mở, giữ Tab/Shift+Tab trong hộp và tạm chặn phím điều khiển player bên dưới. Khi đóng, trả focus về nút Xuất.
- **Nghiệm thu:** Focus vào modal, Tab hai chiều không thoát, Escape trả trigger, không phát/tua nền; trên 390px, Tab/Shift+Tab tiếp tục được giữ trong hộp và Space trên Close phải đóng, không phát video nền.
- **Điểm đối chiếu:** `features/studio/StudioExportModal.tsx`, tái dùng `hooks/useDialogFocusTrap.ts`.

<a id="ux-023"></a>

### UX-023 · P2 · Hộp trợ giúp phím phải chặn thao tác vào timeline phía sau

**Vấn đề đã thấy:**

- **Thao tác:** Trong timeline, dùng bàn phím chọn thanh kéo chỉnh độ rộng cột tên lớp. Nhấn `?` để mở trợ giúp phím tắt. Khi hộp vẫn mở, nhấn Shift+→ rồi Tab.
- **Mong đợi và thực tế:** Người dùng đang đọc trợ giúp nên bố cục phía dưới phải đứng yên. Thực tế, cột tên lớp rộng từ 136 lên 160 px. Tab còn đi tới nút Hide layer nằm sau hộp. Escape đóng được trợ giúp.
- **Ảnh hưởng:** Chỉ cần thử một tổ hợp phím khi đang đọc hướng dẫn đã có thể làm đổi bố cục. Sau đó người dùng có thể thao tác vào một nút không thấy rõ thay vì vào hộp trợ giúp.

- **Đề xuất:** Chuyển focus vào hộp, giữ Tab/Shift+Tab, chặn shortcut nền khi mở và trả focus khi đóng. Có thể dùng cơ chế chung với Export, nhưng giữ ticket riêng vì đây là component và đường mở khác.
- **Nghiệm thu:** Mở bằng bàn phím tại splitter, thử Shift+Right, Tab hai chiều và Space: kích thước, playhead và playback không đổi; Escape trả focus. Sau khi đóng, phím splitter lại hoạt động.
- **Điểm đối chiếu:** `frontend/src/features/studio/StudioShortcutHelp.tsx`, điểm đăng ký phím của Studio.

<a id="ux-009"></a>

### UX-009 · P2 · Phím mũi tên tua video khi người dùng muốn đổi kích thước bảng

**Vấn đề đã thấy:**

- **Thao tác:** Trên máy tính, dùng bàn phím chọn đường phân cách của bảng chỉnh bên cạnh video, nhấn mũi tên trái. Thử tương tự với phím lên/xuống ở thanh chỉnh chiều cao timeline. Sau đó kéo hai thanh bằng chuột để so sánh.
- **Mong đợi và thực tế:** Phím mũi tên phải chỉnh kích thước vùng đang chọn. Hai khung vẫn giữ kích thước cũ. Trong một lần bấm trái ở bảng chỉnh, video lại lùi từ 3,31 về 3,25 giây. Kéo chuột vẫn thay đổi được kích thước.
- **Ảnh hưởng:** Người dựng muốn mở rộng vùng làm việc lại đánh mất đúng khung hình vừa canh. Lỗi giới hạn ở hai thanh này trong phép thử; thanh chỉnh cột tên lớp vẫn hoạt động bằng bàn phím.

- **Bổ sung từ Advanced:** Resize timeline và Resize inspector vẫn đứng ở 180px/340px khi dùng phím, dù có phím làm playhead đổi. Kéo chuột đổi được cả hai. Riêng Resize layer names, Arrow và Shift+Arrow thực sự nới cột +8/+24px: giữ đối chứng này.
- **Đề xuất:** Khi thanh phân cách đang có focus, để nó xử lý phím theo hướng resize; ngoài thanh phân cách, giữ nguyên phím tua của player.
- **Nghiệm thu:** Trái/phải đổi chiều rộng; lên/xuống đổi chiều cao; không tua khi focus separator. Pointer resize và Resize layer names có đối chứng.
- **Điểm đối chiếu:** `features/studio/StudioSplitter.tsx`, `pages/Studio.tsx`.

<a id="ux-020"></a>

### UX-020 · P2 · Đặt tên riêng cho năm điều khiển Blur

**Vấn đề đã thấy:**

- **Thao tác:** Trên máy tính, mở bảng Blur và tìm nơi chỉnh độ mờ, hai ô Start/End, hai nút đồng hồ. Đối chiếu tên mà trình duyệt cung cấp cho công cụ hỗ trợ, sau đó bấm hai đồng hồ tại hai vị trí khác nhau trên timeline.
- **Mong đợi và thực tế:** Phải phân biệt được đâu là thời điểm bắt đầu và đâu là kết thúc mà không cần đoán theo vị trí. Thanh độ mờ và hai ô thiếu tên mô tả; hai đồng hồ có cùng tên và lời gợi ý. Một nút đổi Start từ 0 đến 9,91 giây, nút kia đổi End từ 34 về 13,43 giây.
- **Ảnh hưởng:** Chọn nhầm nút sẽ thay đổi hẳn khoảng cần che. Lỗi xác nhận bằng thông tin truy cập của trình duyệt và thao tác thật, chưa thử với người dùng trình đọc màn hình.

- **Đề xuất:** Gắn nhãn VI/EN cho strength, Start, End, “Đặt điểm đầu tại playhead” và “Đặt điểm cuối tại playhead”. Dùng vùng bao có tên hoặc thêm số vùng nếu có nhiều mask.
- **Nghiệm thu:** Trong cây accessibility, nhận diện và thao tác đúng cả 5 control mà không dựa vào vị trí. Kiểm set Start/End thật tại hai mốc khác nhau; không đổi cơ chế tính thời gian. Đây không phải UX-013 (sáu control kiểu phụ đề).
- **Điểm đối chiếu:** `frontend/src/features/studio/StudioBlurPanel.tsx:270–353`; chưa tuyên bố đã kiểm bằng trình đọc màn hình vật lý.

<a id="ux-006"></a>

### UX-006 · P2 · Điều khiển OCR nâng cao bằng bàn phím

**Vấn đề đã thấy:**

- **Thao tác:** Trong phần nhận dạng chữ trên hình (OCR) ở máy tính, mở Advanced settings. Kiểm tra bàn phím đang điều khiển vị trí nào, nhấn Tab rồi Escape.
- **Mong đợi và thực tế:** Đáng lẽ bàn phím chuyển vào hộp cài đặt và Escape đóng hộp. Cả hai lần thử, bàn phím vẫn ở nút Advanced settings phía ngoài khi hộp xuất hiện. Tab mới đến Close, nhưng nhấn Escape tại đó vẫn để hộp mở.
- **Ảnh hưởng:** Người dùng phải tìm lại nút đóng bằng tay thay vì thoát nhanh để quay về thao tác trước. Đây là vấn đề điều khiển hộp cài đặt, chưa có dấu hiệu nhận dạng sai chữ từ ca này.

- **Đề xuất:** Đưa focus vào trường đầu tiên khi mở; giữ focus trong hộp và dùng Escape như nút Đóng, không chạy OCR.
- **Nghiệm thu:** Bàn phím vào, vòng focus, Escape ra đúng trigger; không sửa cấu hình hoặc tạo job OCR.
- **Điểm đối chiếu:** `features/studio/StudioTranscriptSettingsModal.tsx`, tái dùng focus hook.

<a id="ux-013"></a>

### UX-013 · P2 · Đặt tên cho sáu điều khiển kiểu phụ đề

**Vấn đề đã thấy:**

- **Thao tác:** Trên máy tính, mở phần chỉnh kiểu phụ đề. Kiểm tra tên mà trình duyệt gắn cho từng thanh trượt và ô chọn màu, rồi thử đổi giá trị bằng phím mũi tên.
- **Mong đợi và thực tế:** Mỗi điều khiển cần có tên riêng để nhận ra nó chỉnh thuộc tính gì. Ba thanh trượt và ba ô màu đều không có tên truy cập, dù một điều khiển khác là vị trí dọc đã có tên. Các thanh trượt vẫn phản hồi với phím.
- **Ảnh hưởng:** Người dùng dựa vào tên do trình duyệt cung cấp khó biết đang đổi phần nào của phụ đề mà không nhìn vị trí. Chưa thử bằng trình đọc màn hình thực; không kết luận cả sáu nút đều hỏng chức năng.

- **Đề xuất:** Liên kết các slider/picker với nhãn đúng chức năng trong VI/EN, để tên đọc được ngay cả khi người dùng không nhìn thấy nhãn cạnh trường.
- **Nghiệm thu:** Mỗi input có tên VI/EN đúng mục đích trong accessibility tree; thao tác phím và persist của style còn nguyên.
- **Điểm đối chiếu:** `features/studio/StudioSubtitleStyleForm.tsx`, locale VI/EN.

<a id="ux-014"></a>

### UX-014 · P2 · Tách vùng kéo và vùng resize chữ nhỏ trên mobile

**Vấn đề đã thấy:**

- **Thao tác:** Ở khung nhìn 390 × 844 px, chọn một đoạn chữ ngắn trên video. Đặt điểm chạm ngay giữa hộp chữ nhỏ khoảng 41 × 8 px rồi kéo để di chuyển. Lặp lại với một hộp chữ rộng hơn.
- **Mong đợi và thực tế:** Kéo giữa phải đưa chữ đến vị trí khác mà không đổi cỡ. Với hộp nhỏ, Studio nhận điểm giữa thành góc dưới phải để kéo giãn. Hộp lớn lên khoảng 67 × 13 px nhưng gốc hộp vẫn đứng yên. Hộp rộng hơn di chuyển đúng.
- **Ảnh hưởng:** Người dựng càng cố căn một nhãn ngắn càng có thể làm chữ to lên, rồi phải sửa lại kích thước. Đây là kết quả thử thao tác chạm ở kích thước giao diện trên, chưa suy ra mọi điện thoại.

- **Đề xuất:** Giữ vùng giữa cho di chuyển; bố trí tay nắm ra ngoài hoặc dùng tay nắm riêng để nó không lấy toàn bộ điểm chạm của hộp chữ ngắn.
- **Nghiệm thu:** Test box nhỏ ≈41×8 và box lớn đối chứng, kéo tâm đổi tọa độ không đổi size, kéo góc mới resize; chạm vùng khác không huỷ chọn bất ngờ.
- **Điểm đối chiếu:** `features/studio/LogoOverlay.tsx`, `features/studio/studioOverlayHandles.ts`.

<a id="ux-015"></a>

### UX-015 · P2 · Giữ focus trong Cài đặt Studio trên mobile

**Vấn đề đã thấy:**

- **Thao tác:** Trong giao diện Studio rộng 390 px, mở Studio Settings, dùng Tab và thử Escape hai lần. So với việc mở Video settings hoặc Download trên cùng giao diện.
- **Mong đợi và thực tế:** Trong lúc cài đặt mở, Tab cần đi giữa các mục trong hộp và Escape phải đóng được hộp. Thực tế, bàn phím vẫn ở nút mở rồi đi đến Download hoặc Text phía sau. Cả hai lần Escape đều không đóng Studio Settings.
- **Ảnh hưởng:** Người dùng bàn phím có thể điều khiển nhầm công cụ nằm dưới hộp. Hai hộp đối chứng giữ Tab bên trong và thoát được bằng Escape. Đây không phải kết luận mọi phím của Download đều đúng; xem UX-002.

- **Đề xuất:** Cho mobile Settings dùng cùng quy tắc bàn phím với một hộp thoại đúng: vào trong khi mở, không Tab ra nền, đóng và trả focus đúng chỗ.
- **Nghiệm thu:** Focus trong modal, Tab hai chiều không thoát, Escape/Close trả trigger; đối chứng mobile Video Settings/Download vẫn hoạt động.
- **Điểm đối chiếu:** `features/studio/StudioSettingsModal.tsx`, tái dùng focus hook.

<a id="ux-021"></a>

### UX-021 · P3 · Thông báo chưa có phụ đề che lên đoạn video nguồn

**Vấn đề đã thấy:**

- **Thao tác:** Trong Edit nâng cao trên máy tính, mở dự án đã có đoạn video nguồn và một lớp Blur nhưng chưa có lời thoại. Nhìn vào timeline khi khoảng chiều cao cho các hàng bị thu hẹp.
- **Mong đợi và thực tế:** Dòng “No subtitle segments yet” chỉ nên xuất hiện ở nơi dành cho phụ đề. Nó lại nằm đè lên đoạn Source đã có hình. Trong ảnh đo được, chữ nằm từ dòng điểm ảnh 847–862 trong khi đoạn Source chiếm 849–876.
- **Ảnh hưởng:** Người dựng khó đọc nội dung trên đoạn video và có thể hiểu nhầm cả timeline đang trống. Bấm chỗ bị chữ che vẫn chọn được đoạn video. Đây là lỗi trình bày, không mất clip hay mất thao tác.

- **Đề xuất:** Đặt trạng thái trống ở panel phụ đề hoặc một lane phụ đề thực sự rỗng; không phủ chữ lên toàn timeline đang có layer khác.
- **Nghiệm thu:** Ở 1440px với timeline thấp và bình thường: thêm Source + Blur khi không có cue, không có chữ đè clip. Khi vùng phụ đề thực sự trống, người dùng vẫn tìm thấy hướng dẫn phù hợp.
- **Điểm đối chiếu:** `frontend/src/features/studio/StudioTimelineFrame.tsx:2159–2166`.

<a id="ux-022"></a>

### UX-022 · P3 · Giữ vị trí dựng khi chiều rộng qua mốc 640px

**Vấn đề đã thấy:**

- **Thao tác:** Trên bản dựng đã xén, phóng to timeline 2×, chọn Blur rồi dừng ở giây 11,82. Đang sửa mốc của vùng, thu cửa sổ từ 640 xuống 639 px để Studio chuyển bố cục, sau đó mở rộng trở lại. Lặp lại với bảng chỉnh đã đóng.
- **Mong đợi và thực tế:** Quay lại cùng dự án phải tiếp tục ở đúng cảnh đang chỉnh. Thực tế đồng hồ trở về 0, mức phóng về 1×, mất vùng chọn và bàn phím không còn ở ô vừa nhập. Ở lần thử đóng bảng, giây 3,80 trên bản dựng tương ứng với giây 18,50 của video gốc do đã xén đầu. Sau khi đổi bố cục lại thấy khung đầu file gốc.
- **Ảnh hưởng:** Người dựng phải tìm lại đúng cảnh và lớp vừa chọn. **Không mất bản dựng:** hai clip cùng thứ tự, mốc xén và vùng Blur 8–15 giây vẫn còn nguyên sau khi mở lại. Chỉ thay chiều rộng mà không chuyển sang giao diện hẹp không gây ra lỗi trong ca đối chứng.

- **Bằng chứng bổ sung:** B04 và T63-5 đã lặp lỗi trước đó. **X5-1…5:** khi chỉ đổi 1440→1100→800→640→800→1440 px, vị trí 11,82 giây, zoom 2×, lựa chọn và ô nhập vẫn giữ. Vừa chuyển từ 640 sang 639 px thì mất ngữ cảnh. Với đoạn bắt đầu ở 14,697 giây nguồn, hình tại 3,80 giây bản dựng từ khung nguồn 444 trở về khung số 0. Mở dự án #6 không thấy lựa chọn từ #5 đi theo.
- **Đề xuất:** Giữ ngữ cảnh theo project trong khi chuyển layout; khi quay về, khôi phục playhead, zoom và ID clip nếu nó còn tồn tại. Không xây Advanced timeline cho mobile trong task này.
- **Nghiệm thu:** Chọn một clip và zoom tại mốc khác 0, đi 1440→640→639→390→640→1440. Sửa text đã lưu phải còn; khôi phục playhead, zoom, lựa chọn, bảng chỉnh và focus ô End nếu vẫn hợp lệ. Không trỏ vào clip đã xóa hoặc lấy trạng thái của dự án khác. Kiểm cả lúc bảng đã đóng: ảnh phải đúng khung của clip đã xén theo mốc timeline, không dùng số giây đó trực tiếp làm thời gian file nguồn.
- **Điểm đối chiếu:** `frontend/src/pages/Studio.tsx`, nhánh render Studio desktop/mobile; đối chiếu AR02 trong run Advanced.
- **Cách tránh trong ca thử:** Để giữ chỗ đang chỉnh, đừng thu cửa sổ Studio xuống dưới 640 px. Nếu cần thu hẹp thêm, ghi lại mốc thời gian trước.

<a id="ux-024"></a>

### UX-024 · P3 · Không mời resize một vùng Blur đã khóa

**Vấn đề đã thấy:**

- **Thao tác:** Chọn một vùng Blur, khóa lớp chứa vùng đó rồi nhìn các góc và cạnh của khung trên video. Thử kéo một điểm, sau đó mở khóa và kéo lại để đối chiếu.
- **Mong đợi và thực tế:** Khi khóa, màn hình cần thể hiện rõ không thể đổi kích thước. Studio vẫn vẽ đủ tám điểm kéo như khi mở khóa. Kéo trong lúc khóa không đổi tọa độ đã lưu; mở khóa rồi kéo mới có tác dụng. Với lớp ảnh, các điểm này đã ẩn khi khóa.
- **Ảnh hưởng:** Người dùng có thể kéo nhiều lần vì tưởng chuột không nhận. Ca này chỉ gây hiểu nhầm về khả năng chỉnh kích thước. Việc bật/tắt hiệu ứng khi đang khóa và ghi dữ liệu thật là UX-026.

- **Đề xuất:** Giữ vùng đã chọn có dấu khóa và viền nhận biết, nhưng bỏ hoặc vô hiệu hóa tay nắm/cursor resize. Đừng đánh đồng khóa với ẩn: khóa không làm biến mất hiệu ứng.
- **Nghiệm thu:** Lock → nhìn rõ trạng thái, không có tay nắm gợi chỉnh được, kéo không đổi geometry; Hide/Show vẫn điều khiển hiệu ứng riêng. Unlock → 8 tay nắm hoạt động lại, geometry cũ còn nguyên.
- **Điểm đối chiếu:** `frontend/src/pages/Studio.tsx:1427–1439`, `frontend/src/features/studio/StudioVideoPlayer.tsx:1996–2007`, `BlurOverlay.tsx`.

<a id="ux-025"></a>

### UX-025 · P3 · Thoát toàn màn hình bằng Enter làm mất vị trí bàn phím

**Vấn đề đã thấy:**

- **Thao tác:** Trên máy tính, dùng bàn phím tới Fullscreen, nhấn Enter. Trong chế độ toàn màn hình, chọn Exit fullscreen và nhấn Enter lần nữa.
- **Mong đợi và thực tế:** Video thoát toàn màn hình và giữ đúng thời điểm xem. Nhưng thay vì trở lại nút Fullscreen, vị trí nhận phím chuyển về trang chung, không còn nằm trên một nút nào.
- **Ảnh hưởng:** Người dùng muốn nhấn Tab để tiếp tục từ thanh phát phải tìm lại chỗ vừa đứng. Ca này chỉ xác nhận đường mở và đóng bằng Enter, không kết luận về chuột hay phím Escape.

- **Đề xuất:** Lưu control đã mở fullscreen và trả focus khi thoát nếu control còn tồn tại; giữ đường native và fallback như hiện tại. Không đổi hành vi export modal.
- **Nghiệm thu:** Đi toàn bộ bằng phím: mở → thoát → Tab. Sau thoát focus đúng nút, timecode không đổi; thử riêng đường chuột/Escape và không đổi play/pause ngoài ý muốn.
- **Điểm đối chiếu:** `frontend/src/features/studio/StudioVideoPlayer.tsx`; thao tác S04e trong ma trận 149.

<a id="ux-004"></a>

### UX-004 · P3 · Sửa nhãn nhận diện ngôn ngữ Whisper

**Vấn đề đã thấy:**

- **Thao tác:** Ở bước tạo lời thoại bằng Whisper, đọc hướng dẫn về nhận dạng ngôn ngữ, để trống ngôn ngữ nguồn rồi thử bắt đầu. Sau đó chọn Tiếng Anh để so sánh.
- **Mong đợi và thực tế:** Nếu hướng dẫn nói tự nhận diện, người dùng có lý do để bỏ trống. Thực tế nút chạy chưa bật. Sau khi chọn Tiếng Anh, nút mới cho chạy và hiển thị mức 6 credit của dự án thử.
- **Ảnh hưởng:** Người dựng có thể chờ nhầm vì không biết còn thiếu một lựa chọn bắt buộc. Ca này xác nhận lời hướng dẫn không khớp điều kiện trên màn hình, không đánh giá khả năng nhận dạng của Whisper.

- **Đề xuất:** Nếu luồng hiện tại cần ngôn ngữ nguồn, yêu cầu chọn ngay tại ô này, bỏ lời hứa tự dò. Không bật chế độ tự nhận dạng ngầm.
- **Nghiệm thu:** Câu nhắc phản ánh đúng điều kiện thực, CTA bật sau chọn, Whisper và phí không đổi.
- **Điểm đối chiếu:** `features/studio/mobile/MobileTranscriptPanel.tsx`, locale VI/EN.

<a id="ux-005"></a>

### UX-005 · P3 · Giải thích đúng lỗi video không có track hình

**Vấn đề đã thấy:**

- **Thao tác:** Khi thêm nguồn ở danh sách dự án, chọn một file có đuôi MP4 và có âm thanh nhưng không chứa hình ảnh video.
- **Mong đợi và thực tế:** Studio từ chối file là đúng, nhưng thông báo chỉ liệt kê các định dạng được hỗ trợ như MP4, MOV và WebM. Người dùng đang cầm chính một file MP4 nên cần biết nó thiếu phần hình, không phải sai đuôi.
- **Ảnh hưởng:** Người dùng có thể thử đổi đuôi hoặc nén lại cùng một file audio mà vẫn không nhập được. Việc cần làm là chọn bản có hình. Đây không phải bằng chứng mọi MP4 lỗi đều thiếu hình.

- **Đề xuất:** Phân biệt “file có âm thanh nhưng thiếu hình” với “định dạng chưa hỗ trợ”; hướng dẫn chọn lại video mà không mất phiên nhập.
- **Nghiệm thu:** Báo thiếu track hình, đổi file đúng thoát lỗi; định dạng không hỗ trợ vẫn giữ quy tắc hiện có, không gửi job trùng.
- **Điểm đối chiếu:** `backend/app/domain/errors.py`, `components/projects/AddSourceModal.tsx`, locale VI/EN.

<a id="ux-007"></a>

### UX-007 · P3 · Báo lỗi JSON theo đúng ngôn ngữ giao diện

**Vấn đề đã thấy:**

- **Thao tác:** Đặt giao diện sang English ở khung nhìn 390 px. Trong mục dịch, nhập JSON có danh sách `segments` rỗng rồi thử lại với file chứa đủ các câu.
- **Mong đợi và thực tế:** Thông báo cần giải thích bằng tiếng Anh vì sao chưa nhập được. Studio lại hiện “JSON phải có segments (mảng không rỗng).” bằng tiếng Việt. Khi nhập file hợp lệ, người dùng vẫn tiếp tục được.
- **Ảnh hưởng:** Người không đọc được tiếng Việt khó biết cần sửa danh sách câu trong file. Yêu cầu ở đây là dịch đúng thông báo, không phải nới điều kiện nhận JSON rỗng.

- **Đề xuất:** Ánh xạ lỗi cấu trúc dữ liệu thành bản dịch VI/EN, ví dụ thiếu danh sách segments; cho chọn lại file trong cùng bước.
- **Nghiệm thu:** File rỗng bị từ chối đúng ngôn ngữ cả hai locale; file đúng đi tiếp, không đổi contract của client khác.
- **Điểm đối chiếu:** `features/studio/StudioAssetsPanel.tsx`, locale VI/EN, `backend/app/services/projects/studio/operations/service.py` chỉ nếu cần ánh xạ lỗi ổn định.

<a id="ux-008"></a>

### UX-008 · P3 · Dịch nút xác nhận báo giá upload

**Vấn đề đã thấy:**

- **Thao tác:** Trong giao diện English trên máy tính, chọn tải thêm nguồn video ở Studio. Dừng tại hộp báo giá trước khi xác nhận và đọc hai lựa chọn bên dưới.
- **Mong đợi và thực tế:** Tiêu đề, chi phí và nút Cancel đều bằng tiếng Anh. Riêng nút đồng ý trừ credit vẫn ghi “Xác nhận” bằng tiếng Việt thay vì hiển thị cùng ngôn ngữ.
- **Ảnh hưởng:** Ngay lúc quyết định trả phí, người dùng cần phân biệt chắc chắn nút tiếp tục với nút hủy. Ca này cho thấy nhãn sai ngôn ngữ, không chứng minh con số báo giá sai.

- **Đề xuất:** Dùng khóa bản dịch cho nút xác nhận trên cả hai locale. Giữ nguyên số credit, luồng Cancel/Confirm.
- **Nghiệm thu:** Confirm/Xác nhận đúng locale, giữ quote và Cancel không gửi upload.
- **Điểm đối chiếu:** `pages/Studio.tsx`, locale VI/EN.

<a id="ux-017"></a>

### UX-017 · P3 · Cho biết khi file xuất chưa tải được

**Vấn đề đã thấy:**

- **Thao tác:** Dùng một bản video đã xuất xong, bấm tải xuống. Trong môi trường thử, ngắt riêng lượt tải trước khi trình duyệt nhận được nội dung file. Kiểm tra thư mục đích và quay lại Studio.
- **Mong đợi và thực tế:** Đáng lẽ người dùng được báo file chưa lưu và biết có thể tải lại bản vừa xuất. Thực tế lần tải thất bại, không có file ở nơi lưu và Studio không đưa ra thông báo giúp tiếp tục.
- **Ảnh hưởng:** Người dùng có thể tưởng đã có file hoặc chọn xuất lại không cần thiết. Tình huống ở đây là lỗi chuyển file sau khi đã xuất, khác với lỗi dựng video hoặc việc tự đóng bảng tải.

- **Đề xuất:** Nếu tải bị ngắt, thông báo file chưa lưu và cho tải lại chính bản đã render. Tách trạng thái đóng bảng tải với hủy truyền; không tự render lại.
- **Nghiệm thu:** Chặn riêng GET trước body, UI báo chưa lưu và cho thử lại file sẵn, không render/charge; thành công không báo nhầm, đóng sheet không gọi là hủy transfer.
- **Điểm đối chiếu:** `features/studio/StudioExportModal.tsx`, `features/studio/exportDownload.ts` chỉ khi cần và được duyệt.

<a id="ux-018"></a>

### UX-018 · P3 · Thẻ ghi WAV nhưng file tải về là FLAC

**Vấn đề đã thấy:**

- **Thao tác:** Sau khi lồng tiếng bằng Google Standard, xem nhãn định dạng trên thẻ âm thanh trong Studio. Tải chính file đó từ giao diện rồi mở và kiểm tra định dạng bên trong.
- **Mong đợi và thực tế:** Thẻ hiện WAV. File nhận được thực chất là FLAC hợp lệ, hai kênh, 48 kHz, dài 10,718 giây và giải mã được. Nhãn trên thẻ phải mô tả đúng file người dùng sắp nhận.
- **Ảnh hưởng:** Người dựng có thể chọn nhầm file cho phần mềm chỉ nhận WAV hoặc phải chuyển định dạng ngoài dự kiến. Ca thử xác nhận nhãn sai ở tài sản này, không phải âm thanh hỏng hoặc mọi file lồng tiếng đều là FLAC.

- **Đề xuất:** Hiện định dạng theo metadata của asset thay vì gắn sẵn WAV. Dùng nhãn “Âm thanh” nếu chưa xác định; giữ nguyên file.
- **Nghiệm thu:** FLAC/WAV thân thiện và đúng metadata, unknown dùng nhãn trung tính. Không sửa bytes, đuôi, đường tải hay âm thanh mix.
- **Điểm đối chiếu:** `features/studio/StudioAssetsPanel.tsx`.

<a id="cai-tien"></a>

## II. Cải tiến sản phẩm · 10 lựa chọn, không cộng vào số lỗi

Ưu tiên dưới đây là đề nghị để chọn việc, không phải mức độ nghiêm trọng của một lỗi. Các ca nghiệm thu là điều cần kiểm *sau khi* triển khai, không phải kết quả đã đạt.

<a id="enh-01"></a>

### ENH-01 · Quy tắc chọn và kéo trực tiếp cho các lớp hình

- **Ưu tiên đề nghị:** Nên làm sớm.

**Vấn đề / nhu cầu:**

- **Tình huống:** Khi dựng một khung hình, người dùng có thể vừa chỉnh vùng che, vừa kéo logo và dời một dòng chữ. Cùng một thao tác bấm vào đối tượng có thể nhằm chọn nó để kéo, chưa chắc người dùng muốn mở bảng thuộc tính.
- **Điểm bất tiện:** Với Blur, đã thấy bảng hiện ra chắn điểm kéo (UX-012). Với chữ ngắn, đã thấy kéo giữa lại đổi cỡ (UX-014). Nếu mỗi loại lớp phản hồi khác nhau, người dùng phải dừng để nhớ cách thao tác trước khi chạm vào hình.
- **Điều người dựng cần:** Đề nghị thống nhất cách chọn, di chuyển và đổi kích thước ở những lớp cho phép làm vậy. Chưa có bằng chứng mọi loại lớp đều hỏng. Nếu phụ đề chỉ có các vị trí đặt sẵn, cải tiến này không tự mở rộng sang kéo thả tự do.

- **Đề xuất:** Mở rộng quy tắc click/chạm để chọn, kéo thân để di chuyển, kéo tay nắm để đổi kích thước cho chữ, logo/ảnh và các lớp có hỗ trợ hình học. Chỉ mở thuộc tính bằng Sửa/Enter. Với phụ đề chỉ có preset vị trí, giữ đúng giới hạn thay vì hứa kéo tự do.
- **Nghiệm thu:** Đối chiếu từng loại lớp desktop/mobile; click không đổi dữ liệu; kéo tâm không resize, kéo góc không mở bảng. Lớp ẩn/khóa không bị sửa; Escape và undo giữ hành vi đã công bố.
- **Liên quan:** UX-012 chỉ sửa riêng Blur; UX-014 chỉ giải quyết điểm chạm chữ nhỏ. Không tính hai việc đó lần nữa.

<a id="enh-02"></a>

### ENH-02 · Tùy chọn hiện vùng Blur ngoài thời gian bằng nét đứt

- **Ưu tiên đề nghị:** Nên làm sớm.

**Vấn đề / nhu cầu:**

- **Tình huống:** Ví dụ ở giây 3, người dựng đang chỉnh vùng che thứ nhất và muốn so vị trí với vùng sẽ xuất hiện từ giây 10. Muốn tránh che lệch giữa hai cảnh, người dựng cần nhìn thấy cả vị trí hiện tại lẫn vị trí sắp tới.
- **Điểm bất tiện:** Nếu mọi viền giống nhau, người dùng tưởng cả hai đang làm mờ. Nếu ẩn hẳn khung tương lai, người dựng lại phải tua qua lại để so hai vị trí.
- **Điều người dựng cần:** Đây là lựa chọn bổ sung cho người cần canh vùng theo nhiều cảnh. UX-010 xử lý nhầm lẫn về vùng đang chạy; ENH-02 cho phép nhìn thêm các vùng khác khi có nhu cầu, không thêm hiệu ứng vào video.

- **Đề xuất:** Thêm “Hiện vùng ngoài thời gian”: đường bao nét đứt, mờ hơn và có chú giải; vùng trong thời gian dùng nét liền. Khi tắt thì không hiện guide ngoài thời gian. Không trộn nét hướng dẫn vào preview sạch hoặc MP4.
- **Nghiệm thu:** Với ba vùng 2–5/10–13/20–24s, kiểm 0/3/8/11/16/22/27s; thêm ca hai vùng trùng thời gian. Xuất trước/sau không thêm mờ hay đường viền, giữ đủ ID/geometry sau reload.
- **Liên quan:** Dùng nền tảng của UX-010; độc lập với cách mở inspector.

<a id="enh-03"></a>

### ENH-03 · Nút “Đến đoạn này” (View at cue)

- **Ưu tiên đề nghị:** Nên làm sớm.

**Vấn đề / nhu cầu:**

- **Tình huống:** Đang dừng ở giây 0, người dùng chọn một vùng Blur áp dụng từ giây 10 đến 13 để xem nó che đúng chỗ chưa. Với một câu dịch ở đoạn sau, nhu cầu xem đúng cảnh cũng tương tự.
- **Điểm bất tiện:** Chọn được mục và đọc thông số chưa cho thấy cảnh ở giây 10. Người dùng phải tìm mốc rồi kéo vạch phát tới đó. Nếu cứ chọn là tự tua, người đang so hai vùng ở cùng một khung hình lại bị mất chỗ.
- **Điều người dựng cần:** Muốn có một cách chủ động để đến đúng đầu mục đã chọn mà không thay đổi hành vi của mọi lần bấm. Đây là cải tiến điều hướng, không phải kết luận thời gian áp dụng Blur bị sai.

- **Đề xuất:** Thêm nút có nhãn vào vùng Blur hoặc dòng bản dịch đang chọn. Chỉ khi bấm mới đưa playhead đến thời điểm bắt đầu của mục; giữ zoom và trạng thái chọn, không chạy/dừng bất ngờ.
- **Nghiệm thu:** Đang dừng ở 0s chọn Blur 10–13s không tự nhảy; bấm “Đến đoạn này” thấy đúng vùng ở 10s. Thử lại cho cue dịch, ở đầu/cuối video và bằng bàn phím.

<a id="enh-04"></a>

### ENH-04 · Trước/Sau theo track Blur hoặc bản dịch đang chỉnh

- **Ưu tiên đề nghị:** Nên làm sớm.

**Vấn đề / nhu cầu:**

- **Tình huống:** Sau khi kiểm xong vùng Blur thứ nhất, người dựng muốn đến ngay vùng kế tiếp, rồi có thể quay lại vùng vừa sửa. Trên timeline còn có các câu dịch chen giữa; khi rà bản dịch thì nhu cầu ngược lại.
- **Điểm bất tiện:** Hiện phải dò từng khối, chọn và tìm cảnh tương ứng. Khi có nhiều lớp, dễ nhảy sang một câu dịch dù đang rà Blur. Dùng Tab cho việc này lại lấy mất phím chuyển giữa các ô và nút.
- **Điều người dựng cần:** Muốn duyệt tuần tự riêng trong lớp đang làm, bằng nút hoặc phím tắt không trùng thao tác soạn thảo. ENH-03 đi đến mục đã chọn; việc này còn chọn được mục trước hoặc sau.

- **Đề xuất:** Thêm hai nút có nhãn “Mục trước/Mục sau” duyệt theo thời gian trong đúng track đang chọn, đồng thời đưa playhead đến cue; tùy chọn phím tắt không xung đột, có trong trợ giúp. Không bắt phím khi nhập chữ hoặc đang mở modal.
- **Nghiệm thu:** Ba Blur xen ba cue: khi ở Blur chỉ duyệt Blur, khi ở bản dịch chỉ duyệt cue dịch. Biên đầu/cuối vô hiệu hóa nút tương ứng; Tab/Shift+Tab và soạn tiếng Việt hoạt động như cũ.
- **Liên quan:** Có thể dùng chung hàm seek của ENH-03 nhưng hai nút là một lựa chọn riêng.

<a id="enh-05"></a>

### ENH-05 · Khớp một vùng Blur với một cue transcript/OCR

- **Ưu tiên đề nghị:** Nên làm sớm.

**Vấn đề / nhu cầu:**

- **Tình huống:** Trong video đã có chữ gắn vào hình, người dựng đặt một khung Blur vừa đủ che chữ. Sau đó phải kéo hoặc nhập cả giờ bắt đầu lẫn kết thúc sao cho khớp với đúng câu xuất hiện.
- **Điểm bất tiện:** Canh bằng mắt dễ để lộ vài khung chữ đầu hoặc làm mờ thêm khi chữ đã biến mất. Mốc nhận dạng tiếng nói của Whisper có thể khác mốc OCR đọc được chữ trên hình, nên chỉ lấy tự động một nguồn cũng có thể lệch.
- **Điều người dựng cần:** Muốn chỉ định một câu có sẵn, tự chọn mốc theo lời nói hay theo chữ trên hình và duyệt trước khi đổi giờ. Không yêu cầu chạy lại nhận dạng hoặc thay vị trí vùng che.

- **Đề xuất:** Cho chọn cue nguồn rồi “Khớp thời gian”. Với chữ dính hình, ưu tiên đề xuất OCR nếu có; transcript là lựa chọn có tên rõ ràng. Hiện giờ cũ → mới trước khi xác nhận. Chỉ đổi in/out, giữ vị trí và độ mờ.
- **Nghiệm thu:** Dùng một cặp OCR/Whisper lệch mốc: chọn OCR dùng đúng mốc OCR, transcript dùng đúng mốc transcript; không tự chạy OCR/không thu credit, Cancel không đổi gì, undo trả lại cửa sổ cũ.

<a id="enh-06"></a>

### ENH-06 · Khớp hàng loạt Blur theo cue, có xem trước và hoàn tác

- **Ưu tiên đề nghị:** Sau thử nghiệm một vùng.

**Vấn đề / nhu cầu:**

- **Tình huống:** Khi video có nhiều câu đã gắn vào hình và nhiều vùng Blur tương ứng, người dựng cần căn lại từng cặp sau khi sửa thời gian của các câu. Mỗi cặp hiện đòi hỏi đối chiếu riêng hai đầu.
- **Điểm bất tiện:** Lặp bằng tay tốn công và dễ lấy nhầm giờ của câu bên cạnh. Kéo một vùng từ đầu câu thứ nhất tới cuối câu thứ ba lại che cả hai khoảng không có chữ. Nếu số vùng và số câu khác nhau, ghép theo thứ tự có thể sai.
- **Điều người dựng cần:** Muốn duyệt các cặp khớp theo lô, bỏ qua chỗ mơ hồ và hoàn tác được cả lượt. Đây là bước mở rộng của ENH-05, không phải đề nghị tự tạo hay xóa mọi vùng.

- **Đề xuất:** Cho chọn cue/vùng rõ ràng, hiện bảng trước–sau, cách xử lý khi thiếu hoặc trùng cặp; chỉ áp dụng các cặp đã xác nhận. Mỗi vùng có cửa sổ riêng; không tự gộp khoảng trống và không tự tạo/xóa vùng ngoài danh sách.
- **Nghiệm thu:** Ba cue không liền nhau: vùng che tương ứng đúng giờ, khoảng giữa không mờ; geometry/độ mờ/ID giữ nguyên, hidden/locked hoặc không chọn không đổi. Một Undo hoàn tác cả lô sau Apply, Cancel không ghi.
- **Liên quan:** Chọn quy tắc ghép cho ENH-05 trước; không mặc định thứ tự nếu có cặp mơ hồ.

<a id="enh-07"></a>

### ENH-07 · Tùy chọn hút mép thời gian khi kéo (snapping)

- **Ưu tiên đề nghị:** Có thể để sau.

**Vấn đề / nhu cầu:**

- **Tình huống:** Người dựng thích kéo trực tiếp mép đầu hoặc cuối của một vùng Blur tới sát đầu câu trên timeline. Đôi lúc cần dừng sớm hơn một chút vì chữ đã lên hình trước lời nói.
- **Điểm bất tiện:** Khi thu nhỏ timeline, một dịch chuyển chuột rất ngắn cũng có thể làm hai mốc lệch nhau. Nếu luôn ép sát vào câu gần nhất, người dựng lại không đặt được khoảng chênh có chủ ý.
- **Điều người dựng cần:** Muốn có tùy chọn bám đúng biên khi kéo gần, đồng thời có cách bỏ bám để chỉnh tự do. Khác ENH-05, thao tác này chỉ tác động vào một mép đang kéo, không ghép cả khoảng theo câu.

- **Đề xuất:** Thêm công tắc hút mép vào đầu/cuối cue gần nhất, chỉ báo rõ mốc đang hút; có cách tạm bỏ hút cho một lần kéo. Dùng ngưỡng theo vùng nhìn/zoom thay vì đoán số giây cố định.
- **Nghiệm thu:** Khi bật, mép gần cue chạm đúng mốc; khi tắt có thể đặt giữa hai mốc. Không nhảy khi zoom, không đổi đầu còn lại, không thay vị trí trên khung hình. Thử bằng chuột và touch.

<a id="enh-08"></a>

### ENH-08 · Nghe đối chiếu hai bản lồng tiếng của một câu rồi mới áp dụng

- **Ưu tiên đề nghị:** Nên làm sớm sau khi ổn định ID.

**Vấn đề / nhu cầu:**

- **Tình huống:** Một câu dịch thử dài 138 ký tự phải đọc trong 2,70 giây. Bản gốc dài khoảng 6,61 giây, phát nhanh 2× vẫn quá khung. Sau khi chọn áp dụng bản rút gọn 49 ký tự, bản đọc mới dài khoảng 2,55 giây ở tốc độ thường.
- **Điểm bất tiện:** Thời lượng vừa không bảo đảm câu mới còn đủ nghĩa, đúng sắc thái hoặc nghe tự nhiên cạnh câu trước. Người dựng muốn nghe đối chiếu bản cũ với bản thử của chính câu đó trước khi quyết định thay.
- **Điều người dựng cần:** Ca thử đã cho thấy bỏ qua và áp dụng bản rút gọn đều hoạt động. Đề nghị bổ sung bước so sánh và khả năng quay lại bản cũ, không báo lỗi tính năng rút gọn hoặc đánh giá chất giọng.

- **Đề xuất:** Hiện A hiện tại, B đề xuất, voice/tốc độ/thời lượng và chi phí tạo B nếu có. Nghe từng bản trên cùng cue; chỉ Apply mới thay A. Giữ bản cũ để Undo sau Apply, không tự generate lại.
- **Nghiệm thu:** Skip giữ text + hash file A. Apply đổi đúng một cue; các cue khác giữ text, file và timing. Undo phục hồi A không gọi provider lần nữa; reload không mất file đã chọn; cảnh báo nếu B vẫn dài hơn cue.
- **Liên quan:** Nên làm UX-019 trước để liên kết A/B và Undo ổn định với JSON nhập thiếu ID.

<a id="enh-09"></a>

### ENH-09 · Bảng tóm tắt trước khi xuất

- **Ưu tiên đề nghị:** Nên làm sớm.

**Vấn đề / nhu cầu:**

- **Tình huống:** Sau khi đổi lớp hình, loại phụ đề và mức âm, người dùng sắp xác nhận xuất. Cùng một video thử đã cho hai file khác nhau khi chỉ giữ giọng AI hoặc khi phối cả âm gốc.
- **Điểm bất tiện:** Muốn biết chính xác bản sắp tải có gì, người dùng phải nhớ lựa chọn từ nhiều màn hình. Ví dụ, tài khoản QA thấy dấu 4KStudio trên file NASA; điều này không xác nhận mọi gói đều có dấu đó.
- **Điều người dựng cần:** Muốn kiểm một lần ngay trước khi phát sinh phí: câu gốc hay câu dịch, lớp nào bật, âm nào còn, có dấu theo gói hay không, và đây là xuất mới hay tải bản đã có. Đây là đề nghị bổ sung thông tin, không phải báo lỗi phối âm.

- **Đề xuất:** Tại bước xác nhận, tóm tắt nguồn, thời lượng/kích thước, phụ đề gốc/dịch/không có, lớp đang bật, kênh âm đang dùng, watermark theo gói nếu biết và phí của lần render này. Tách “render mới” với “tải bản đã có”.
- **Nghiệm thu:** Đối chiếu tóm tắt với hai bản xuất cùng clip nhưng mix khác nhau; khớp setting, quote và file tải về. Không khẳng định có watermark/miễn phí khi chưa biết; Cancel không tạo job.
- **Liên quan:** UX-003 sửa thông tin sai hiện có; bảng này là tính năng mở rộng.

<a id="enh-10"></a>

### ENH-10 · Quyết định sản phẩm: cho xuất video không có transcript

- **Ưu tiên đề nghị:** Cần chốt điều kiện xuất trước.

**Vấn đề / nhu cầu:**

- **Tình huống:** Người dựng có clip NASA khoảng 30 giây không có lời thoại, chỉ muốn thêm tiêu đề rồi tải video. Với nguồn và tiêu đề, nút xuất ban đầu chưa dùng được. Sau khi chạy Whisper, kết quả là 0 câu.
- **Điểm bất tiện:** Nút xuất lúc này cho bấm nhưng Studio báo không có văn bản phụ đề và dừng trước khi chạy tác vụ xuất. Trong bài thử, phải tự thêm một câu mô tả cảnh, không giả là lời thoại, mới tạo và tải được MP4.
- **Điều người dựng cần:** Người chỉ cần video và tiêu đề có thể mất công nhận dạng vô ích hoặc phải thêm chữ không muốn có. Cần quyết định có hỗ trợ xuất không phụ đề hay giữ điều kiện phải có ít nhất một câu. UX-003 không tự quyết định thay việc này.

- **Đề xuất:** Chọn 1 trong 2: (A) hỗ trợ “Xuất không phụ đề” cho source/title/blur/logo hợp lệ; hoặc (B) giữ yêu cầu có cue và giải thích ngay cùng đường thêm cue thủ công trước khi thu phí, không buộc chạy ASR vô ích. Không tự tạo phụ đề giả.
- **Nghiệm thu:** Chạy clip không lời, clip nói có cue và clip chỉ có title. A: file thật không có sub giả, có title đúng giờ và đúng phí. B: giải thích sớm, tạo cue thủ công rồi tiếp tục được; không charge một render không thể chạy.
- **Liên quan:** Độc lập UX-003. Duyệt UX-003 không phải duyệt thay đổi chính sách export hoặc giá.

<a id="kiem-tra"></a>

## III. Cần kiểm chứng · Kết quả 11 mục và đối chứng cũ

**11 mục lần này:** 3 đạt, 3 kiểm được một phần, 1 bị chặn bởi giới hạn môi trường, 4 không có thao tác như mô tả trên luồng đã kiểm. E02b đã đạt từ trước, không tính vào 11.

| Kết quả | Mã | Điều có thể kết luận |
| --- | --- | --- |
| Đạt | S02c · P03n · L01i | Đổi tên từ Studio, xóa nhiều dự án thử và bắt đầu dịch lần đầu đều có bằng chứng sau thao tác. |
| Một phần | P05c · P05d · D04d | Đã phân tích và chọn chất lượng nhưng chưa nhập được file. ZIP có nhạc nền, không có giọng gốc. |
| Bị chặn | D01e | Mẫu thật trỏ tới CDN production. Đối chứng bằng tệp Google tại máy thử không thay thế bằng chứng trên tệp chính thức. |
| Không có trên luồng này | D01d · D01f · D04b · J01c | Không có Base cho dự án mới, lệnh tách độc lập lần đầu hay Retry ở chính thanh hoạt động thủ công. Không đánh dấu các thao tác này là đạt. |
| Đã đạt từ trước | E02b | Sau lỗi có thể xuất lại từ Download. Khác Retry ở thanh hoạt động. |

**Việc còn cần quyết định:** Có cần đưa cả giọng gốc vào gói Download all và cho tải từng bản âm không? Nếu có, D04d là điểm cần xem trước. Nên kiểm lại việc nhập video từ URL trên môi trường tải hỗ trợ nguồn đó; không cần bật production để thử nghe nếu chuẩn bị được kho mẫu QA đúng nội dung.

Các đường dẫn sau mỗi mã tính từ thư mục gốc của ZIP bằng chứng. Mỗi mã chỉ đại diện cho đúng thao tác nêu bên dưới. Các mã cùng dùng một bài thử không phải các lỗi độc lập.

**Đến mục:** [S02c](#s02c), [P03n](#p03n), [L01i](#l01i), [P05c](#p05c), [P05d](#p05d), [D04d](#d04d), [D01e](#d01e), [D01d](#d01d), [D01f](#d01f), [D04b](#d04b), [J01c](#j01c), [E02b](#e02b).

### Đạt (3)

<a id="s02c"></a>

#### S02c · Đổi tên từ Studio và kiểm tra sau reload · Đạt

- **Mục tiêu:** Đổi tên ngay trong Studio rồi mở lại và kiểm tên tại Projects.
- **Kết quả thực tế:** Trên dự án #4, bấm bút Rename, gõ tên có dấu và nhấn Enter. Ở 1440 × 1000 tên đổi từ “QA Rename” sang “QA 11 · Bản dựng 01”; ở 390 × 844 đổi tiếp thành “QA 11 · Từ điện thoại”. Mỗi lần tải lại Studio, mở Projects và đọc dữ liệu đã lưu đều khớp.
- **Kết luận và giới hạn:** Đã đủ bằng chứng cho đổi tên từ Studio ở hai kích thước thử. Không suy ra đã kiểm trên điện thoại vật lý.
- **Bằng chứng:** `projects/S02c-desk.json`, `projects/S02c-mobile.json`, `projects/S02c-mobile-list.png`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Dùng project QA riêng, tìm điểm vào hợp lệ trên desktop/mobile; nếu khả dụng, lưu tên mới và mở lại.
- **Đủ bằng chứng khi:** Tên mới đúng ở Studio và thư viện sau reload, không đổi project khác. Nếu không có điểm vào, ghi rõ viewport/quyền và coi là không cung cấp, không suy ra lỗi.

<a id="p03n"></a>

#### P03n · Xác nhận xóa nhiều project · Đạt

- **Mục tiêu:** Chọn hai dự án dùng một lần trong Projects, thử Hủy rồi Xác nhận và so từng mã sau tải lại.
- **Kết quả thực tế:** Ứng dụng cần có nguồn. Vì vậy ba dự án mới #5, #6, #7 chỉ có ba clip màu tự tạo dài 0,8 giây, chưa có chỉnh sửa. Chọn #5 và #6 rồi Cancel giữ nguyên bảy dự án. Chọn lại và xác nhận “Delete 2 videos”, danh sách sau tải lại và dữ liệu máy chủ chỉ còn #1–#4 và #7.
- **Kết luận và giới hạn:** Đã kiểm đúng phạm vi xóa khỏi danh sách, không kết luận về việc dọn tệp vật lý. Không xóa dự án có sẵn của người dùng.
- **Bằng chứng:** `projects/P03n-created.json`, `projects/P03n-after-cancel.json`, `projects/P03n-confirm-reload.json`, `projects/P03n-confirm-reload.png`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Chỉ trên hai project rỗng dùng một lần trong sandbox có phê duyệt xóa và có đối chứng thứ ba. Không thử trên thư viện cá nhân.
- **Đủ bằng chứng khi:** Cancel không đổi gì; Confirm chỉ loại đúng hai ID đã chọn, project đối chứng còn nguyên sau reload.

<a id="l01i"></a>

#### L01i · Bắt đầu dịch lần đầu bằng Start và đợi kết quả · Đạt

- **Mục tiêu:** Bắt đầu dịch lần đầu trên dự án chưa từng dịch. Kiểm yêu cầu, câu dịch, chi phí và tải lại.
- **Kết quả thực tế:** Ở #2, nhập hai câu tiếng Anh tại 2–6 và 9–13 giây. Chọn Translate & Dub → Translate, tiếng Việt, Standard. Nút bắt đầu ở bản này ghi **Translate**, không phải Retry. Bấm đúng một lần: máy chủ trả 202, tác vụ `op_5f6be59d2df74a229fe457997d894fa4` từ analyzing sang done. Hai câu về chiếc thuyền và con chim vẫn còn sau tải lại.
- **Kết luận và giới hạn:** Hệ thống tính 0 credit thử cho việc dịch. Một thao tác người dùng phát sinh hai yêu cầu DeepSeek trả 200; không kiểm hóa đơn nhà cung cấp và không dùng kết quả này để chấm chất lượng dịch.
- **Bằng chứng:** `translation/02-standard.png`, `translation/request.json`, `translation/03-start-action.json`, `translation/05-reload.png`, `translation/confirmed.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Từ project QA mới có transcript nhưng chưa dịch, bấm Start một lần rồi đợi kết quả, nếu quota/provider còn được duyệt.
- **Đủ bằng chứng khi:** Có request của chính Start, cue dịch hiện và còn sau reload; so job ID/credit, không đếm lại lượt Retry.


### Một phần (3)

<a id="p05c"></a>

#### P05c · Phân tích và nhập video từ URL · Một phần

- **Mục tiêu:** Nhập video từ liên kết bằng Analyze rồi thêm video vào dự án. Phải có cả kết quả phân tích lẫn file nguồn thật.
- **Kết quả thực tế:** Dùng [NASA Celebrates Earth Day](https://www.youtube.com/watch?v=NFJ50KZDTrc). Analyze nhận đúng video 30 giây, 1280 × 720, 60 hình/giây. Bấm thêm video và chờ tải, cả #8 và #9 đều kết thúc ở `download_format_unavailable`. Không có file nguồn nào được lưu cho hai dự án. Phân tích quyết toán 0 credit và hai lần này không phát sinh phí nhập nguồn.
- **Kết luận và giới hạn:** Đã thấy thất bại khi nhập, chưa xác định do nền tảng nguồn, định dạng, thư viện tải hay giới hạn mạng QA. Dùng mạng giới hạn, không có phiên đăng nhập YouTube. Tải trực tiếp clip QA từ máy lên thành công ở #1, nhưng đó không phải đường nhập bằng URL. Cần đối chiếu lại với nguồn hỗ trợ và tệp tải thật.
- **Bằng chứng:** `url/03-analysis.json`, `url/03-analysis.png`, `url/06-after.png`, `url/diagnostic.json`, `url/09-result720.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Dùng URL thuộc quyền kiểm soát/được duyệt và provider intake ở môi trường test; bấm Analyze rồi tải.
- **Đủ bằng chứng khi:** Ghi URL mẫu được phép, kết quả Analyze, job và file thực nhập; URL không hỗ trợ báo lỗi mà không charge nhầm.

<a id="p05d"></a>

#### P05d · Chọn chất lượng sau khi Analyze URL · Một phần

- **Mục tiêu:** Sau Analyze, chọn hai mức chất lượng rồi đối chiếu độ phân giải của từng file thực nhận.
- **Kết quả thực tế:** Giao diện cho đổi giữa 360p và 720p. Lần đầu gửi mức 360p vào #8, lần sau 720p vào #9. Nhật ký máy chủ ghi nhận đúng từng mức, sau đó thử mức dự phòng `best`. Cả lựa chọn ban đầu và dự phòng đều báo không có định dạng phù hợp.
- **Kết luận và giới hạn:** Đã kiểm lựa chọn truyền tới máy chủ, chưa đo được độ phân giải file vì không có đầu ra. Đây là cùng hai lượt nhập với P05c, không phải hai lần thất bại khác. Chưa thử riêng nguồn chỉ có một mức.
- **Bằng chứng:** `url/04-choices.png`, `url/07-reconcile360.json`, `url/08-confirm720.png`, `url/09-result720.json`, `url/diagnostic.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Dùng cùng nguồn có ≥2 chất lượng, chọn từng phương án trên UI.
- **Đủ bằng chứng khi:** Chất lượng đã chọn khớp metadata của file tải về; trường hợp chỉ một mức hoặc không có mức không có menu giả. Phụ thuộc P05c.

<a id="d04d"></a>

#### D04d · Tải riêng và đối chiếu cả hai stem · Một phần

- **Mục tiêu:** Trên dự án đã tách giọng, thử tải riêng giọng gốc và nhạc nền. File phải khớp hai bản âm trong cùng dự án.
- **Kết quả thực tế:** Sau khi kiểm D04b, riêng dự án #3 được chuẩn bị bằng Demucs cục bộ, không tạo lồng tiếng. Hai bản âm đều tồn tại. Ở mục Download trên máy tính và giao diện hẹp, không thấy nút tải riêng từng bản. Bấm tiêu đề hoặc đoạn âm trên timeline cũng chỉ thấy điều khiển lớp. File Download all (ZIP) tải thật chứa `background.flac` cùng `translate_output.json`, không có phần giọng gốc.
- **Kết luận và giới hạn:** Chỉ lấy được 1/2 bản âm. Tệp nền 1.414.689 byte khớp mã băm bản #12, giải mã trọn 34,005 giây, stereo 44,1 kHz. Bản giọng #13 có 845.948 byte nhưng không nằm trong ZIP. Cần chốt có muốn đưa cả hai tệp vào gói hoặc thêm nút tải từng bản. Chưa coi đây là lỗi âm thanh hoặc mất dữ liệu.
- **Bằng chứng:** `stems/06-fixture.json`, `stems/07-mobile-assets.png`, `stems/08-desktop-assets.png`, `stems/10-zip-check.json`, `stems/11-clip.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Tìm hành động tải vocal và nền từ Studio; tải hai file nếu có, mở và đối chiếu với chính asset của project.
- **Đủ bằng chứng khi:** Mỗi file có đúng kênh, thời lượng và decode được; nếu UI chỉ hỗ trợ nghe, ghi rõ phần không cung cấp thay vì ghi PASS tải.


### Bị chặn (1)

<a id="d01e"></a>

#### D01e · Nghe bản mẫu của giọng trong danh sách · Bị chặn

- **Mục tiêu:** Mở danh sách giọng, bấm nghe thử mẫu, dừng rồi chuyển sang giọng khác. Không tạo lồng tiếng cả dự án.
- **Kết quả thực tế:** Ở nhóm Bình dân (Google Standard), bấm nghe mẫu Thu Trang và Quang Vinh. Danh sách thật trỏ đến CDN 4KStudio đang vận hành. Theo yêu cầu không chạm production, môi trường thử không cho lấy hai tệp đó. Đồng hồ cả hai dừng ở 0, không có phản hồi HTTP từ CDN. Không suy ra CDN hỏng.
- **Kết luận và giới hạn:** **Đối chứng riêng, không thay cho bài kiểm thật:** chỉ trong tab thử, thay hai đường dẫn bằng tệp mẫu Google công khai cùng mã Standard A/B phục vụ từ localhost. Nút nghe chuyển thành Stop playback, đồng hồ tới 1,16 và 1,18 giây; đã bấm dừng trước khi đổi giọng. Bộ đo không giữ được đối tượng âm thanh sau lúc dừng để xác nhận trạng thái pause. Không có tác vụ tạo giọng. Cần máy chủ mẫu thử được phép với file đúng bản cần kiểm và thêm phép đo sau dừng.
- **Bằng chứng:** `voices/sample-requests.json`, `voices/summary.json`, `voices/fixture-origin.json`, `voices/fixture-play-0.png`, `voices/fixture-play-1.png`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Ở tier/provider đã chốt, bấm nút preview của một giọng, dừng và đổi giọng.
- **Đủ bằng chứng khi:** Ghi sự kiện play/time advancing, âm thanh đúng giọng đã chọn và Stop hoạt động; không phát sinh job lồng tiếng toàn dự án.


### Không có trên luồng này (4)

<a id="d01d"></a>

#### D01d · Chọn một giọng thuộc đúng tier Base · Không có trên luồng này

- **Mục tiêu:** Mở danh sách nhóm giọng trong dự án mới để chọn một giọng Cơ bản (Base), lưu rồi tải lại.
- **Kết quả thực tế:** Ở 1440 px và 390 px chỉ có Popular, Community, 4kstudio, Economy và VIP. Không có Cơ bản. Danh sách trong `backend/app/pipeline/tts_providers/__init__.py:34–50` chủ động bỏ Edge/Cơ bản khỏi các lựa chọn mới. Hỗ trợ dữ liệu cũ là trường hợp riêng.
- **Kết luận và giới hạn:** Không có thao tác chọn mới để thử lưu. Không chọn Bình dân hoặc Phổ biến thay thế, không gọi Edge. Nếu muốn kiểm dự án cũ đã dùng Base, cần một bộ dữ liệu cũ và phạm vi riêng.
- **Bằng chứng:** `voices/options.json`, `voices/02-tiers.png`, `voices/mobile-options.json`, `voices/mobile-options.png`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Chỉ mở tier Base với nhà cung cấp được duyệt riêng, chọn một giọng và lưu trong project QA.
- **Đủ bằng chứng khi:** Ghi tên tier/provider/voice thật trên UI, reload vẫn đúng. Không dùng Google Bình dân hay VBee thay thế để ghi PASS.

<a id="d01f"></a>

#### D01f · Tạo, nghe và đo thời lượng bằng tier Base · Không có trên luồng này

- **Mục tiêu:** Tạo và nghe hai câu bằng chính nhóm Cơ bản, đối chiếu thời gian và phí.
- **Kết quả thực tế:** Dự án thử #2 đã sẵn hai câu tiếng Việt, nhưng không chọn được Cơ bản từ danh sách như D01d. Nút Generate voiceover đang áp dụng cho nhóm khác. Không bấm nút này để thay cho việc tạo bằng Cơ bản.
- **Kết luận và giới hạn:** Không có bản đọc Base để đo độ dài, nghe, kiểm phí hoặc tài sản đã lưu. Nếu sản phẩm muốn duy trì hỗ trợ cho dự án cũ, cần kiểm riêng theo đúng nhóm giọng, không coi thử mẫu Google là đạt.
- **Bằng chứng:** `voices/01-list.png`, `voices/02-tiers.png`, `voices/mobile-options.png`, `voices/summary.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Dùng hai cue QA ngắn và tài khoản test được cấp Base, bấm Generate; so asset, timing, phí.
- **Đủ bằng chứng khi:** Bản đúng provider decode được, UI phát được, khớp cue và quote. Trạng thái của Google Standard giữ ở phần đã kiểm, không gộp hai tier.

<a id="d04b"></a>

#### D04b · Tách giọng trực tiếp bằng UI, không đi qua Generate TTS · Không có trên luồng này

- **Mục tiêu:** Từ dự án có nguồn và lời dịch nhưng chưa tạo giọng, tìm nút chỉ tách lời nói khỏi nền.
- **Kết quả thực tế:** Nhập năm câu dịch tiếng Việt vào #3. Mở Translate & Dub → Dub trên 1440 px và 390 px trước khi có bản đọc. Chỉ có thao tác tạo giọng, không thấy nút tách độc lập lần đầu. Mã giao diện khởi động tách sau khi gửi yêu cầu lồng tiếng, hoặc cho thử lại nếu lần tách trước lỗi.
- **Kết luận và giới hạn:** Không tính tác vụ chuẩn bị dữ liệu D04d là một lần tách qua giao diện. Nếu cần tách riêng trước khi tạo giọng, đây là quyết định thêm tính năng. Đối chiếu `frontend/src/pages/Studio.tsx:2272–2318,2364–2371,2466–2474`.
- **Bằng chứng:** `stems/03-desktop-before.png`, `stems/04-mobile-before.png`, `stems/05-before-fixture.json`, `stems/cases.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Xác định sản phẩm có hứa điểm vào standalone hay chỉ tự tách. Nếu có, kiểm đúng điều kiện để hiển thị, bấm một lần rồi đợi.
- **Đủ bằng chứng khi:** Có job do đúng thao tác UI tạo và hai stem sẵn dùng; nếu contract chỉ có tự động, sửa phân loại inventory thay vì mở ticket lỗi giả.

<a id="j01c"></a>

#### J01c · Retry từ danh sách hoạt động sau khi worker thật thất bại · Không có trên luồng này

- **Mục tiêu:** Sau khi bộ xử lý thật báo lỗi, tìm Retry tại chính thanh hoạt động của Studio, không chuyển sang xuất lại trong hộp Download.
- **Kết quả thực tế:** Ở dự án thủ công #1, tạm làm tham chiếu tới nguồn thử không khả dụng, không xóa file. Bấm Export video. Thanh hoạt động báo đang chờ; bộ xử lý trả `source_asset_not_found` (HTTP 404). Hộp xuất báo lỗi và hoàn đủ 3 credit, tính 0. Đã khôi phục đúng tham chiếu. Đóng hộp, tải lại và kiểm thêm trên giao diện hẹp: không có dòng lỗi với nút Retry tại thanh hoạt động.
- **Kết luận và giới hạn:** `StudioActivityBar.tsx` hiển thị tiến trình hoặc điều khiển tự động hóa như Resume, không có Retry cho lượt xuất thủ công đã lỗi. Vì vậy không có lần bấm lại tại đây để so phí. E02b chứng minh xuất lại từ Download, không chứng minh Retry. Không mở rộng sang các luồng tự động.
- **Bằng chứng:** `retry/02-processing.json`, `retry/03-result.png`, `retry/04-activity.json`, `retry/05-reload.png`, `retry/06-mobile.png`, `retry/outcome.json`.

**Đường kiểm và tiêu chí gốc**

- **Đề xuất kiểm:** Mở đúng mục công việc thất bại trong thanh hoạt động của project QA, bấm Retry tại đó nếu có, đối chiếu ý định và kết quả cùng dự án. Nếu sản phẩm không cung cấp đường này, xác nhận hợp đồng thay vì dựng lỗi giả.
- **Đủ bằng chứng khi:** Có receipt cho control ở đúng nơi, worker/operation trước và sau, trạng thái kết quả và phí. Không đòi trùng job ID trừ khi hợp đồng sản phẩm quy định. Không làm hỏng dịch vụ dùng chung.

### Đã kiểm ở đợt trước (1)

<a id="e02b"></a>

#### E02b · Khôi phục cùng yêu cầu xuất sau lỗi worker · đã kiểm, không phải việc sửa

**Vấn đề cần phân biệt:**

- **Điểm bắt đầu:** Ở bản dựng thử P6, chỉ nguồn của dự án này tạm thời không khả dụng; file không bị xóa. Người dùng yêu cầu xuất, thấy thất bại, đợi nguồn được khôi phục rồi mở Download và bấm Export video lần nữa với cùng bản dựng.
- **Kết quả đã xác minh:** Đã kiểm được đường này: lần đầu báo lỗi và hoàn phần credit giữ trước, lần sau có MP4 và chỉ tính một lần thành công. Chi tiết hai lượt xử lý ở dưới.
- **Giới hạn kết luận:** Đây là người dùng tự yêu cầu xuất lại. Không thiếu bằng chứng cho thao tác đó và không cần thêm việc sửa. Chưa dùng kết quả này để khẳng định hệ thống tự chạy lại, dùng chung mã tác vụ hoặc có nút Retry trong danh sách hoạt động.

- **Đã kiểm:** Trên P6 QA, Preparing/Processing → worker trả HTTP 404 do fixture thử → UI báo Failed, hoàn lại 1 credit, không charge. Khôi phục tham chiếu nguồn rồi bấm đúng **Export video**. Lần mới chuyển Preparing → Processing → MP4 ready; file 20.024 byte, chỉ lần thành công quyết toán 1 test credit. Đây là **hai operation / hai worker job**, không phải auto-retry và không phải nút có chữ Retry.
- **Nghiệm thu đã đạt:** Người dùng thấy lỗi, biết không bị trừ tiền và xuất lại được sau khi nguồn phục hồi. Giữ đối chứng này khi sửa export/billing; E02b không thay cho J01c. Đợt mới đã kiểm riêng J01c và không tìm thấy nút đó trên thanh hoạt động thủ công.
- **Ưu tiên:** Đã có bằng chứng. Không cần chọn để triển khai.

## Nguồn đối chiếu và những việc không đưa vào backlog

- **Astra 6.3 Extra High, 13/12/2026:** [Báo cáo 5 lượt](https://chatgpt.com/api/library/files/libfile_172d67c33ac4819193c1491f45254fa2/download) · [Ma trận 25 kịch bản](https://chatgpt.com/api/library/files/libfile_b94caba72f2081919f643685e1de9bac/download) · [Bằng chứng và hai MP4](https://chatgpt.com/api/library/files/libfile_05d85ec8baf481918aee07cc6b7f6ff2/download). X1: UX-028, X2: UX-029, X3: UX-027, X4: UX-026, X5: UX-022. Sáu dự án QA mới, không chạy lại nhà cung cấp dịch hoặc giọng đọc. Hai file của X1 và X2 lấy từ đúng dự án tái hiện trong lượt này. Không gộp số ca với các ma trận cũ.

- [Bản 46 mã lưu nguyên](https://chatgpt.com/api/library/files/libfile_2eb2508d08cc8191a974388f7e9c9dc6/download). Bản 50 đã thêm bốn mã UX-026 đến UX-029 vào phần I; không thay đổi mã QA hay cải tiến.
- **Astra 6.3 High, 13/12/2026:** [Báo cáo ba lượt](https://chatgpt.com/api/library/files/libfile_8e137a8aaba48191b6406ae4a48a7e18/download) · [Ma trận 19 kịch bản](https://chatgpt.com/api/library/files/libfile_e382b74e27388191b0d3c875ea6623f0/download) · [Ảnh, phép đo và hai MP4 của dự án R](https://chatgpt.com/api/library/files/libfile_64fe72f6dee48191935a2a541cbb1484/download). 13 đạt, 6 không đạt: H02 và H03 là UX-026/027; T63-7 và R02 cùng UX-028 nhưng chỉ T63-7 kiểm nhảy thời gian; T63-6 là UX-029; T63-5 lặp UX-022. Các đường dẫn bằng chứng của bốn lỗi mới nằm trong tệp ZIP.
- **Stress trước đó:** [Báo cáo ba lượt](https://chatgpt.com/api/library/files/libfile_70313fa372648191a4a92e1851a7b92f/download) · [Ma trận 13 kịch bản](https://chatgpt.com/api/library/files/libfile_5446e156270081918736a01d6f110a1b/download) · [Đề xuất nghiệm thu](https://chatgpt.com/api/library/files/libfile_7f57b96ff27c819196eca0398ae1508c/download). 10 đạt, 3 không đạt, bổ sung bằng chứng cho UX-011 và UX-022. Không cộng các lượt kiểm thành số thao tác duy nhất.
- [Bản gốc 39 mã](https://chatgpt.com/api/library/files/libfile_6da33ef5d41481919009b069fe3b0ab0/download) còn nguyên; việc thêm 7 ticket UX không đổi tên hoặc số của 39 mã đó.
- **Advanced Edit:** [Báo cáo kiểm đủ](https://chatgpt.com/api/library/files/libfile_1e0fefc9e9f08191af4344bc6ec59e9e/download), [Gate D](https://chatgpt.com/api/library/files/libfile_23d55ccfd0008191af715275f508b23e/download), [ma trận 149](https://chatgpt.com/api/library/files/libfile_8280cd68e8688191a0e379faace9afb8/download). 132 đạt, 12 thao tác có lỗi, 5 không áp dụng (gồm hai mã dùng chung bằng chứng đã chạy); không còn mục chờ trong **149 này**. So với bản 39: UX-020…024 ở vòng tập trung, UX-025 ở vòng khép đủ; UX-011 nâng từ giả thuyết renderer lên lỗi xác nhận trên đường dùng và file xuất. **Không cộng 149 + 307** vì các ma trận chồng lấp.
- Ba tệp cùng bộ: [Báo cáo tổng hợp](https://chatgpt.com/api/library/files/libfile_14a3a88ace488191bf57db6c801a837f/download), [Kế hoạch Gate D gốc](https://chatgpt.com/api/library/files/libfile_0c09c32cf6f4819186d9ed598fe9dec1/download), [Ma trận 307 thao tác](https://chatgpt.com/api/library/files/libfile_5fb8362094a481919d2eefd7fc33354e/download). Bản chứng cứ trong WSL: `.design-kit/runs/20261213-studio-shorten-positive/`; các run trước được giữ nguyên.
- **Mốc lịch sử, trước hai lượt Advanced:** 307 thao tác = 258 đạt, 21 có lỗi, 9 bị chặn, 3 chưa đủ bằng chứng, 16 không áp dụng trong bảng tổng hợp. 21 thao tác có lỗi **không phải** 21 lỗi độc lập. Tại mốc cũ có 17 phát hiện độc lập, chưa xác nhận P0/P1. Kịch bản mobile dùng Chromium 390px; không đồng nghĩa đã kiểm trên điện thoại vật lý hoặc với người dùng trình đọc màn hình.
- **Không biến thành ticket:** UX-001 (nghi hiển thị sai video) không tái hiện khi thao tác đúng đường Studio và mở lại. Riêng UX-011 nay **đã được đưa vào backlog** vì có đối chứng UI + MP4; không còn là giả thuyết chỉ ở renderer. Quan sát catalogue khác nhau giữa hai phiên không chứng minh reload chung bị lỗi; chỉ UX-019 có điều kiện tái hiện cụ thể.
- Watermark trên bản NASA là quan sát của tài khoản QA, không kết luận mọi gói; ENH-09 đề nghị nói rõ nếu biết. Shorten có bằng chứng Skip/Apply thành công; ENH-08 là nâng cấp thao tác nghe đối chiếu, không phải yêu cầu sửa Shorten.
