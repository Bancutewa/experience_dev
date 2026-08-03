# Kịch Bản Kiểm Thử (Test Cases) Tất Cả API Trên Swagger UI

> **Dự án:** ClipFlow AI (`tool-reup-video`)  
> **Swagger UI URL:** `http://localhost:8000/docs` (hoặc `http://localhost:5173/docs`)  
> **Tệp tài liệu:** `tian-context/SWAGGER_API_TEST_CASES.md`  
> **Ngày cập nhật:** 03/08/2026

---

## 🛠️ I. ĐIỀU KIỆN CẦN & HƯỚNG DẪN CHUẨN BỊ (PREREQUISITES)

### 1. Khởi chạy Server Backend
- Đảm bảo Backend API đã được khởi chạy thành công tại **`http://localhost:8000`** (qua lệnh `./start.sh` hoặc `uvicorn app.main:app --port 8000`).
- Mở trình duyệt và truy cập: **`http://localhost:8000/docs`**.

---

### 2. Hướng Dẫn Lấy Access Token & Ủy Quyền (Authorize)

Hầu hết các API của dự án (trừ `/api/auth/login`, `/api/auth/register`, `/api/health`) đều yêu cầu **Bearer Token Authentication**.

#### **Cách 1: Ủy quyền trực tiếp trên giao diện Swagger UI**
1. Bấm vào nút **`Authorize 🔓`** màu xanh lá ở góc trên bên phải trang Swagger.
2. Nhập Email & Password tài khoản của bạn vào mục **OAuth2PasswordBearer (http, Bearer)**:
   - **Username:** `admin@example.com` (hoặc email bạn đã đăng ký).
   - **Password:** `12345678` (hoặc mật khẩu bạn đã tạo).
3. Bấm **Authorize** $\rightarrow$ **Close**. Nút chuyển sang biểu tượng khóa đã đóng **`Authorize 🔒`**.

#### **Cách 2: Nhập Token thủ công qua BearerAuth**
1. Gọi API `POST /api/auth/login` (xem chi tiết ở Test Case 1.2).
2. Copy chuỗi `access_token` trả về từ response JSON.
3. Bấm nút **`Authorize 🔓`**, chọn mục **BearerAuth**, dán chuỗi token vào và chọn **Authorize**.

---

### 3. Cách Phân Biệt Quyền Admin & User Thường
- **Tài khoản User thường:** Tự đăng ký qua `POST /api/auth/register`. Mặc định có `project_limit = 0` (cần Admin cấp thêm quota mới tạo được project).
- **Tài khoản Admin:** Đã được tạo qua CLI (`python -m app.scripts.create_admin --email admin@example.com --password '12345678'`). Dùng để gọi các API thuộc nhóm `/api/admin/*`.

---

## 📑 II. KỊCH BẢN TEST CASES CHI TIẾT TỪNG API

---

### 🟢 1. NHÓM API AUTHENTICATION & TÀI KHOẢN (`/api/auth`)

#### **Test Case 1.1: Đăng ký tài khoản người dùng mới**
* **Method & Endpoint:** `POST /api/auth/register`
* **Mục đích:** Tạo một tài khoản người dùng mới vào hệ thống.
* **Header:** Không yêu cầu Auth.
* **Request Body (JSON):**
  ```json
  {
    "email": "user_test01@example.com",
    "password": "UserPassword123",
    "display_name": "Tester 01"
  }
  ```
* **Expected Result (Status 201 Created):**
  ```json
  {
    "id": 2,
    "email": "user_test01@example.com",
    "display_name": "Tester 01",
    "role": "user",
    "project_limit": 0,
    "is_active": true
  }
  ```

---

#### **Test Case 1.2: Đăng nhập lấy Token**
* **Method & Endpoint:** `POST /api/auth/login`
* **Mục đích:** Xác thực email/password và trả về JWT Bearer Access Token.
* **Header:** `Content-Type: application/json`
* **Request Body (JSON):**
  ```json
  {
    "email": "admin@example.com",
    "password": "12345678"
  }
  ```
* **Expected Result (Status 200 OK):**
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "email": "admin@example.com",
      "display_name": "System Ops",
      "role": "admin",
      "project_limit": 0
    }
  }
  ```

---

#### **Test Case 1.3: Lấy thông tin tài khoản hiện tại**
* **Method & Endpoint:** `GET /api/auth/me`
* **Header:** `Authorization: Bearer <access_token>`
* **Params / Body:** Không có.
* **Expected Result (Status 200 OK):** Trả về thông tin User profile của token đang ủy quyền.

---

### 🔵 2. NHÓM API QUẢN LÝ DỰ ÁN (`/api/projects`)

#### **Test Case 2.1: Tạo Project mới (Luồng Cắt Highlight)**
* **Method & Endpoint:** `POST /api/projects`
* **Mục đích:** Khởi tạo một dự án cắt highlight mới từ URL video.
* **Header:** `Authorization: Bearer <access_token>`
* **Request Body (JSON):**
  ```json
  {
    "title": "Test Highlight Douyin Video",
    "mode": "highlight",
    "source_url": "https://v.douyin.com/iRxxxxxx/",
    "target_language": "vi",
    "aspect_ratio": "9:16"
  }
  ```
* **Expected Result (Status 201 Created):** Trả về Project JSON với `id` vừa tạo, `status: "queued"` hoặc `"ingesting"`.

---

#### **Test Case 2.2: Tạo Project mới (Luồng Bản Địa Hóa - Localize)**
* **Method & Endpoint:** `POST /api/projects`
* **Header:** `Authorization: Bearer <access_token>`
* **Request Body (JSON):**
  ```json
  {
    "title": "Test Localize Douyin Video",
    "mode": "localize",
    "source_url": "https://v.douyin.com/iRxxxxxx/",
    "target_language": "vi",
    "voice_enabled": true,
    "subtitle_enabled": true,
    "aspect_ratio": "9:16"
  }
  ```
* **Expected Result (Status 201 Created):** Project được tạo thành công, tự động nạp vào Queue để tải video & tách nhạc/Whisper.

---

#### **Test Case 2.3: Lấy danh sách Dự án**
* **Method & Endpoint:** `GET /api/projects`
* **Header:** `Authorization: Bearer <access_token>`
* **Query Parameters:**
  * `skip`: `0` (bản ghi bắt đầu)
  * `limit`: `20` (số bản ghi tối đa)
* **Expected Result (Status 200 OK):** Mảng danh sách các Project của user hiện tại.

---

#### **Test Case 2.4: Xem chi tiết 1 Dự án**
* **Method & Endpoint:** `GET /api/projects/{project_id}`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1` (ID dự án vừa tạo ở 2.1)
* **Expected Result (Status 200 OK):** Chi tiết Project bao gồm `status`, `stage`, danh sách `segments` (transcript) và `outputs`.

---

#### **Test Case 2.5: Tạm dừng Dự án đang chạy**
* **Method & Endpoint:** `POST /api/projects/{project_id}/pause`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** `{"status": "paused"}`. Tiến trình worker bị dừng ngay lập tức.

---

#### **Test Case 2.6: Tiếp tục chạy Dự án đã tạm dừng**
* **Method & Endpoint:** `POST /api/projects/{project_id}/resume`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Project chuyển lại trạng thái tiếp tục công việc đang dở dang.

---

#### **Test Case 2.7: Xóa Dự án**
* **Method & Endpoint:** `DELETE /api/projects/{project_id}`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Xóa dữ liệu dự án trong DB và giải phóng slot quota.

---

### 🟡 3. NHÓM API WORKFLOW DUYỆT & TIẾN TRÌNH PIPELINE (`/api/projects/{id}/...`)

#### **Test Case 3.1: Duyệt kịch bản nguồn (Approve Source)**
* **Method & Endpoint:** `POST /api/projects/{project_id}/approve-source`
* **Mục đích:** Phê duyệt transcript gốc để chuyển sang bước Dịch/Rewrite.
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Request Body (JSON):** *(Có thể rỗng hoặc gửi danh sách segment đã sửa lời)*
  ```json
  {
    "segments": [
      {
        "id": 1,
        "text": "Câu thoại gốc đã được chỉnh sửa lại"
      }
    ]
  }
  ```
* **Expected Result (Status 200 OK):** Cập nhật transcript và kích hoạt step tiếp theo.

---

#### **Test Case 3.2: Khởi tạo Dịch kịch bản (Translate)**
* **Method & Endpoint:** `POST /api/projects/{project_id}/localization/translate`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Trạng thái project chuyển sang `translating` để LLM dịch thuật.

---

#### **Test Case 3.3: Yêu cầu AI Rewrite kịch bản**
* **Method & Endpoint:** `POST /api/projects/{project_id}/localization/rewrite`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Trạng thái project chuyển sang `rewriting_content`.

---

#### **Test Case 3.4: Render Video cuối cùng**
* **Method & Endpoint:** `POST /api/projects/{project_id}/localization/render`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Đẩy công việc render FFmpeg vào hàng chờ.

---

### 🟣 4. NHÓM API OUTPUTS & EXPORT (`/api/projects/{id}/outputs`)

#### **Test Case 4.1: Xem danh sách Video Output đã xuất**
* **Method & Endpoint:** `GET /api/projects/{project_id}/outputs`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Danh sách các file MP4 video đã render thành công kèm đường dẫn tải về.

---

#### **Test Case 4.2: Retry 1 Output bị lỗi**
* **Method & Endpoint:** `POST /api/projects/{project_id}/outputs/{output_id}/retry`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`, `output_id`: `10`
* **Expected Result (Status 200 OK):** Thử lại quá trình render cho riêng output đó.

---

#### **Test Case 4.3: Tải file ZIP tổng hợp kết quả (Export)**
* **Method & Endpoint:** `GET /api/projects/{project_id}/export`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `project_id`: `1`
* **Expected Result (Status 200 OK):** Trả về file nén `.zip` chứa video, phụ đề `.ass` và file metadata đăng bài.

---

### 🟠 5. NHÓM API QUẢN LÝ COOKIES HỆ THỐNG (`/api/cookie-profiles`)

#### **Test Case 5.1: Lấy danh sách Profile Cookie**
* **Method & Endpoint:** `GET /api/cookie-profiles`
* **Header:** `Authorization: Bearer <access_token>`
* **Expected Result (Status 200 OK):** Danh sách các profile cookie hiện có (Douyin, TikTok, YouTube...).

---

#### **Test Case 5.2: Thêm mới Cookie Profile (Netscape Format)**
* **Method & Endpoint:** `POST /api/cookie-profiles`
* **Header:** `Authorization: Bearer <access_token>`
* **Request Body (JSON):**
  ```json
  {
    "platform": "douyin",
    "name": "Douyin Main Account",
    "raw_text": "# Netscape HTTP Cookie File\n.douyin.com\tTRUE\t/\tTRUE\t1780000000\tsessionid\txxxxxxxx"
  }
  ```
* **Expected Result (Status 201 Created):** Cookie Profile được tạo và lưu vào hệ thống `storage/cookies/`.

---

#### **Test Case 5.3: Kiểm tra Cookie Profile (Test Connection)**
* **Method & Endpoint:** `POST /api/cookie-profiles/{profile_id}/test`
* **Header:** `Authorization: Bearer <access_token>`
* **Path Params:** `profile_id`: `1`
* **Expected Result (Status 200 OK):** Trả về `{"status": "ok", "message": "Cookie hợp lệ"}` hoặc cảnh báo hết hạn.

---

### 🔴 6. NHÓM API QUẢN TRỊ ADMIN (`/api/admin/*`) [Yêu cầu Token Admin]

> **⚠️ Lưu ý:** Cần sử dụng Token của tài khoản Admin (như `admin@example.com`).

#### **Test Case 6.1: Xem danh sách tất cả người dùng**
* **Method & Endpoint:** `GET /api/admin/users`
* **Header:** `Authorization: Bearer <admin_access_token>`
* **Expected Result (Status 200 OK):** Trả về danh sách tất cả các User trong DB kèm `project_limit`.

---

#### **Test Case 6.2: Cấp Hạn Mức (Project Limit) cho User**
* **Method & Endpoint:** `PATCH /api/admin/users/{user_id}`
* **Header:** `Authorization: Bearer <admin_access_token>`
* **Path Params:** `user_id`: `2` (ID của user thường)
* **Request Body (JSON):**
  ```json
  {
    "project_limit": 20,
    "is_active": true
  }
  ```
* **Expected Result (Status 200 OK):**
  ```json
  {
    "id": 2,
    "email": "user_test01@example.com",
    "project_limit": 20,
    "is_active": true
  }
  ```

---

#### **Test Case 6.3: Xem trạng thái Cookie Cron Service**
* **Method & Endpoint:** `GET /api/admin/cookies/status`
* **Header:** `Authorization: Bearer <admin_access_token>`
* **Expected Result (Status 200 OK):** Trạng thái hoạt động của Cookie Cron loop và danh sách các platform có cookie.

---

### 🟢 7. NHÓM API HEALTHCHECK (`/api/health`)

#### **Test Case 7.1: Kiểm tra sức khỏe Server**
* **Method & Endpoint:** `GET /api/health`
* **Header:** Không cần Auth.
* **Expected Result (Status 200 OK):**
  ```json
  {
    "status": "ok",
    "version": "0.2.0",
    "pot_provider": true,
    "yt_dlp": "2025.10.14"
  }
  ```

---

## 🎯 BẢNG TÓM TẮT THỨ TỰ TEST THEO LUỒNG CHUẨN (END-TO-END WORKFLOW)

Để test trôi chảy toàn bộ hệ thống từ đầu đến cuối trên Swagger UI, hãy thực hiện theo thứ tự 8 bước sau:

```
[1. POST /api/auth/login]  ---> Lấy Admin Bearer Token & Authorize nút 🔓
       │
[2. GET /api/health]       ---> Xóa tan nỗi lo Server/FFmpeg chưa chạy
       │
[3. PATCH /api/admin/users/{id}] ---> Cấp quota project_limit = 10 cho User
       │
[4. POST /api/cookie-profiles]  ---> Upload Cookie Douyin/TikTok (nếu cần tải Douyin)
       │
[5. POST /api/projects]    ---> Tạo Project từ Link Video
       │
[6. GET /api/projects/{id}]---> Theo dõi trạng thái Status tự động cập nhật
       │
[7. POST /api/projects/{id}/approve-source] ---> Duyệt kịch bản nguồn
       │
[8. GET /api/projects/{id}/export] ---------> Tải file kết quả hoàn chỉnh
```
