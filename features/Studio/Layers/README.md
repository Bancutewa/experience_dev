# Studio Layer: timeline nhiều layer như CapCut

> Plan đầy đủ (thiết kế, lý do, quyết định): [`plan.md`](plan.md). Dữ liệu mẫu: [`mock.jsonc`](mock.jsonc). Giao diện demo: [`mockups/`](mockups/).
> Repo `tool-reup-video`. Tham khảo code: `openreel-video` (MIT).
> **Không commit**: xong mỗi task thì dừng, user đọc diff rồi tự commit.
> **Backend trước UI**: contract đổi thì BE xong trước, FE mới dùng.

## Epic

Ký hiệu: ⬜ chưa làm · 🔄 đang làm · ✅ xong · ⏸ chờ user

| Epic | Nội dung | Đụng tới | Phụ thuộc | Trạng thái |
|---|---|---|---|---|
| [E1](E1-timeline-undo.md) | Timeline mới (theo OpenReel) + undo/redo + phím tắt, giữ tính năng cũ | FE | — | ✅ |
| [E2](E2-be-tracks.md) | Schema `tracks`, dựng tracks cho project cũ, BE tự tạo layer | BE | — | ✅ |
| [E3](E3-fe-layers.md) | UI layer: header, modal theo loại, nút thêm layer trong tab, tự lưu + 409 | FE | E1, E2 | ✅ |
| [E4](E4-be-render-layers.md) | Render theo layer: bỏ layer tắt, thứ tự, phụ đề theo layer | BE + FE | E2 | ✅ |
| [E5](E5-clip-editing.md) | Cắt ghép clip video: tách, xóa dồn, kéo thả, crop, transform | BE + FE | E3, E4 | ✅ |
| [E6](E6-multi-source.md) | Chèn video / mp3 / ảnh khác: upload, credit, render overlay | BE + FE | E5 | ⬜ |
| [E7](E7-timeline-lite-cleanup.md) | Timeline lite (mặc định) / nâng cao, 2 component chung data; gộp render về một luồng theo layer | FE + BE | E4 | ⬜ |
| [E8](E8-capcut-ux.md) | Nâng cấp UX chuẩn CapCut Web: snap, chọn trực tiếp trên preview, waveform/filmstrip, chỉnh theo từng clip, transition | FE + BE | E5, E6 | ⬜ |

Thứ tự: E1 và E2 làm song song được (E1 chưa đổi contract). E3 cần cả E1 và E2. E4 làm song song với E3.

⚠️ **Deploy:** E2 → E4 lên production cùng lúc. Nếu E3 lên trước E4 thì user tắt layer trên UI nhưng file xuất vẫn có layer đó.

## Quyết định đã chốt (chi tiết ở plan §5)

- 8 loại layer: Video nguồn, Transcript, Dịch, Lồng tiếng, Hình ảnh, Chữ, Làm mờ, Âm thanh.
- Transcript / Dịch / Lồng tiếng mỗi loại **1 layer**, **BE tự tạo** khi chạy xong; chạy lại thì thay file.
- Không có layer Phụ đề riêng: bật Transcript và/hoặc Dịch thì chữ hiện lên video (bật cả hai = song ngữ), mỗi layer kiểu chữ riêng.
- Ảnh / Chữ / Làm mờ / Âm thanh / Video chèn: mỗi lần thêm là 1 layer mới. Giữ 3 tab Làm mờ / Ảnh / Chữ, nút thêm layer nằm trong tab.
- **Layer tắt bị loại khỏi bản xuất.**
- **Làm mờ chỉ làm mờ video gốc.**
- Lưu: khung layer trong `document_json.tracks`, câu thoại vẫn trong file; không migration. Giữ `blur.json` / `logo.json` một thời gian.
- Cắt video không copy file: clip = `src` + `start` + `in`/`out`.
- Xóa đoạn giữa: chỉ clip trong layer video dồn lên.
- Kéo thả: cùng layer không chồng (nhảy sát trước/sau, không đủ chỗ thì quay về); thả lên vùng trống phía trên thì tạo layer mới.
- Không có nút Lưu: tự PATCH sau ~1s. Undo/redo chỉ ở RAM, mất khi tải lại trang.
- Upload: định dạng hệ thống đang hỗ trợ, dung lượng theo gói user; tính credit bằng key `source.storage`, **hỏi xác nhận mỗi lần thêm file**.
