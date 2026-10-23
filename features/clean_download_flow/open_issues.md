# Clean download flow — việc còn mở

> Cập nhật: 2026-10-23 · Nhánh `refactor/clean-analyze-dowload-flow` · Đi kèm `clean_download_flow_plan.md`

Chưa sửa code. Bảng dưới là trạng thái sau khi owner trả lời.

| # | Vấn đề | Chốt |
|---|--------|------|
| 1 | TikHub tắt → analyze trả 502 `download_failed` (trước: 503 `download_platform_unavailable`, chặn trước khi tạo row/giữ tiền) | Owner sửa lại luồng sau. Hiện 3 test `test_analyze_through_tikhub_without_tikhub_fails_before_any_row` fail vì chỗ này. |
| 2 | Link CDN của danh sách kênh đi sai flow | **Có lỗi thật** (đính chính 2026-10-23, kết luận "không phải lỗi" trước đó sai). Đã sửa trong proxy module (chưa commit). Xem mục 2. |
| 3 | XHS link rút gọn | Chờ owner chọn phương án. Xem mục 3. |
| 4 | Gọi TikHub XHS thật để xác nhận request `note_id` · `legacy_jobs/orchestrator.py` (Bilibili không qua proxy) | Chưa gọi API. Bỏ qua legacy vì luồng đóng băng. |
| 5 | Chạy lại toàn bộ test backend sau rebase | Chưa chạy. |

## 1. TikHub tắt

- `pick_flow` (`download_sources.py`) chỉ trả method admin chọn, không raise.
- Kiểm tra key TikHub nằm ở `tikhub_platforms._reader`, tức là chạy *sau* `allocate_analysis` + `claim_download_quote`. Lỗi xảy ra thì tiền được trả lại và row bị xoá, nên user không mất tiền.
- Mã `download_platform_unavailable` không có trong `_ANALYZE_STATUS` → `_analyze_failed` đổi thành 502 `download_failed`.
- `try/except AppError` quanh `pick_flow` trong `analyze.py` hiện là code chết.

## 2. Link CDN của kênh — CÓ lỗi (đính chính)

Kết luận cũ "không phải lỗi" **sai**: tôi chỉ xem `resolve_owned_start` (dùng cho `/start`), bỏ sót bước sau trong worker.

- `execute.py` `execute_download_job`: job có `analysis_item_id` thì `source_url = media_url_for_item(item, quality)`.
- `media_url_for_item` (`analysis.py`): trả **link CDN** của format gần `quality` nhất (nếu kênh lưu formats), không thì `item.cdn_url`, cuối cùng mới tới link trang.
- → URL đưa vào `download_single` là link CDN.

Trước refactor: `platform_for(name, url)` thấy không phải link trang → luôn đi TikHub (`base.download` tải thẳng link CDN).
Bây giờ: `pick_flow` chỉ theo admin:
- **XHS** single = Proxy → `handlers/xiaohongshu.download` → `_note_url(cdn_url)` → `normalize_xiaohongshu_url` không tìm được note → `invalid_url` → job fail `unsupported_source`. Danh sách kênh XHS chỉ đi TikHub nên **mọi** item kênh XHS fail khi admin để single = Proxy.
- **Instagram** single = Direct → `direct.download(cdn_url)` → yt-dlp generic tải link CDN. Có thể vẫn tải được, nhưng mất `ydl_options` riêng mà TikHub `_download_cdn` thêm vào (header…). Chưa kiểm chứng.

Đã sửa (owner bác A "vòng qua TikHub" và bản có `download_xiaohongshu_cdn` vì chồng chéo). Bản cuối:
- `handlers/xiaohongshu.py`: chỉ `match flow`, truyền nguyên `url`. Xoá `_note_url`; thêm `XiaohongshuUrlError` vào `_DOWNLOAD_FAILURES` để lỗi URL vẫn đổi qua `handle_xiaohongshu_failure`.
- `proxy_platforms/xiaohongshu.py` tự xử lý mọi dạng URL:
  - `download_xiaohongshu_single`: không phải host XHS (link CDN) → tải thẳng; còn lại → `normalize_xiaohongshu_url` → đọc bài → tải.
  - `extract_xiaohongshu_info`: tự `normalize_xiaohongshu_url` trước khi đọc bài.
- Instagram không sửa (direct tải thẳng link CDN bằng yt-dlp; thiếu retry options vì host CDN không khớp — chưa kiểm chứng).
- Test: `test_xiaohongshu_proxy_downloads_a_channel_cdn_link_as_is`.


| | Làm | Ghi chú |
|---|-----|---------|
| A | Trong `handlers/xiaohongshu.download` và `handlers/instagram.download`: link không phải link trang (`registered_reader(PLATFORM).is_page_url(url)` sai) → đi TikHub như cũ | Giữ đúng hành vi cũ; xử lý trong handler, không đặc cách ở file chung |
| B | XHS proxy tải thẳng link CDN (bỏ `_note_url` khi không phải link trang) | Không phụ thuộc TikHub, nhưng mất bước đổi link CDN dự phòng khi link hết hạn |

## 3. XHS link rút gọn (`xhslink.com/...`)

**Trước refactor:** router luôn giải link rút gọn qua proxy, *trước* billing, ở cả flow TikHub lẫn proxy:
- Giải được → lưu `source_url` = link chuẩn `/explore/...`.
- Giải lỗi → 502 `xiaohongshu_resolve_failed`, không tạo row, không giữ tiền.

**Bây giờ:**
- Flow proxy: `handlers/xiaohongshu._note_url` giải link *sau* khi giữ tiền. Lỗi thì trả tiền + xoá row, nhưng mã `xiaohongshu_resolve_failed` bị `_analyze_failed` đổi thành `download_failed`. FE có bản dịch riêng cho mã này (`types.ts`, `vi.json`, `en.json`) nhưng không còn nhận được.
- Flow TikHub: không giải link, gửi thẳng link rút gọn cho TikHub. TikHub có nhận link rút gọn hay không thì chưa xác nhận (mục 4).
- Cả hai flow: `source_url` lưu là link user dán, không phải `/explore/...`.
- Nhỏ: lỗi giải link bị log 2 dòng `xhs_request` (một trong `_note_url`, một ở `except` ngoài).

4 test fail: `test_xiaohongshu_analyze.py::test_analyze_unresolvable_short_link_claims_nothing`, `test_xiaohongshu_source.py::test_unresolvable_short_link_does_not_download` và các test kỳ vọng URL lưu là link chuẩn.

**Phương án:**

| | Làm | Hệ quả |
|---|-----|--------|
| A (đề xuất) | Giữ như hiện tại. Thêm `"xiaohongshu_resolve_failed": 502` vào `_ANALYZE_STATUS` (`analyze.py`). Sửa test theo URL lưu = link user dán và theo cách giữ tiền rồi trả lại. | 1 dòng code. FE nhận lại đúng thông báo. Không đặc cách nền tảng trong file chung (chỉ thêm 1 mã lỗi). Flow TikHub vẫn phụ thuộc vào việc TikHub nhận link rút gọn. |
| B | Trong `handlers/xiaohongshu.analyze`, giải link rút gọn trước `match flow` cho cả 2 flow, như hành vi cũ. Vẫn thêm mã vào `_ANALYZE_STATUS`. | Flow TikHub không còn phụ thuộc TikHub nhận link rút gọn, nhưng vẫn cần proxy XHS. Vẫn chạy sau billing. URL lưu vẫn là link dán, trừ khi `analyze` trả thêm URL đã giải (đổi chữ ký handler). |
| C | Đổi hẳn: chấp nhận `download_failed`, sửa 4 test theo mã + URL mới. | Không đụng code. FE mất thông báo riêng cho link rút gọn. |

## 4. Đã chốt bỏ qua

- **TikHub XHS `note_id`:** request đã sửa (có `note_id` → `note_id=`, không có thì lấy bài đầu). Chưa gọi API thật, khi nào owner bảo thì gọi đúng 1 request.
- **`legacy_jobs/orchestrator.py`:** gọi thẳng `downloader.download`, nên link Bilibili ở luồng Job cũ không còn qua proxy. Luồng này đóng băng, không sửa.
