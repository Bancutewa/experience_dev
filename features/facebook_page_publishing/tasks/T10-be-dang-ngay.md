# T10: BE: `publish_jobs` + worker đăng ngay ⏸

> Plan: [03 §5](../03-tu-dong-dang-bai.md#5-thiết-kế-sơ-bộ). Phụ thuộc: T08, T09. **Sẽ sửa sau khi chốt T09.**

## Checklist (sơ bộ)

- [ ] Bảng `publish_jobs` + migration (cột theo 03 §5)
- [ ] `POST /api/publishing/jobs`: output thuộc user, Page thuộc user và `active`, video đúng thông số (theo P2) → tạo job, đẩy RabbitMQ
- [ ] Worker: upload (cách chốt ở T09) → hỏi trạng thái tới khi xong → `published` + `remote_post_id`, `remote_permalink`
- [ ] Lỗi token/quyền → không retry, gọi hàm `needs_reconnect` (T05); rate limit → retry có giới hạn; bản quyền/vi phạm → `failed`, lưu lý do
- [ ] `GET /api/publishing/jobs` xem trạng thái
- [ ] Credit theo P4 (nếu có)
- [ ] Worker cần **`JWT_SECRET`** để giải mã page token (key Fernet sinh từ nó). Hiện chỉ `docker-compose.yml` / `.env.docker.example` có; các `.env.worker.*.example` chưa có → thêm vào env worker đăng bài. Không giải mã ở Main rồi nhét token vào message RabbitMQ.
- [ ] Rate limit (mã `4`, `17`, `32`, `613`): thêm `kind` riêng trong `facebook_graph._error_kind` để worker retry

## Test
- [ ] Tạo job: Page của người khác → 403; video sai thông số → 400
- [ ] Worker (mock Graph): thành công, lỗi 190, rate limit, bị từ chối

## Xong khi
Test pass + đăng thật 1 video lên Page test.
