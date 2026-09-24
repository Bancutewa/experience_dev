
Đánh giá khách quan: trực giác đúng, tầng áp dụng sai. Nó tối ưu một đường mà lẽ ra phải tắt, và con số làm nó trông hấp dẫn thì không có đo đạc nào đỡ.

---

1. Bảng so sánh có 3 chỗ sai sự thật

Bảng "ăn đứt cách cũ" đang so với một phiên bản không tồn tại.

"1 câu chậm làm kẹt cả hàng đợi" — sai. _run_batch dùng ThreadPoolExecutor + as_completed (adapter.py:153-157). Một câu chậm chiếm 1 trong 3 worker, hai worker kia vẫn rút câu tiếp theo. Và as_completed vốn đã trả về out-of-order — câu nào xong trước lấy trước. Đúng cái mà bảng ghi là ưu điểm riêng của thiết kế mới.

"Retry mù quáng / lăn ra báo lỗi toàn bộ" — sai. Đã có 2 tầng retry nhắm đúng câu lỗi: synthesize(attempts=2) cho từng câu, rồi adapter.py:256-276 gom chỉ những câu fail vào pass2. Không câu nào thành công bị làm lại.

"~20–40 giây cho 100 câu" — không có cơ sở. Đây là con số quyết định cả lập luận, và nó được đoán. Số thật tôi có:

┌───────────────────────────────────────────────┬────────────────────────┐
│                    Đo được                    │        Kết quả         │
├───────────────────────────────────────────────┼────────────────────────┤
│ 37 cue, 1 bulk task                           │ 134,5s (3,64 s/cue)    │
├───────────────────────────────────────────────┼────────────────────────┤
│ 20 cue, 20 request lẻ, 3 worker (phase-1 doc) │ 35,7s (1,8 s/cue wall) │
└───────────────────────────────────────────────┴────────────────────────┘

Vibi có concurrency_group: "standard". Bắn 100 task không có nghĩa Vibi chạy 100 song song — nó xếp hàng. Giả định "server Vibi tự làm song song hết" chưa ai kiểm chứng, mà toàn bộ lợi ích của thiết kế đứng trên đúng giả định đó.

---

2. Lỗ hổng chí mạng không ai nhắc: chính cái monitor sẽ bị 429

Đây là chỗ nặng nhất.

100 task × poll mỗi 2 giây = 50 GET/giây, duy trì liên tục. Mỗi GET /v1/history/{id} đo được mất 0,7 giây → muốn kịp nhịp 2s phải mở ~35 kết nối đồng thời.

Nghĩa là: thiết kế sinh ra để tránh rate limit lại tạo ra tải gấp 100 lần hiện tại (giờ là 1 GET / 2s cho cả lô). Rồi khi bị 429, logic retry lại bắn thêm request. Vòng xoáy tự bồi.

Nếu vẫn muốn làm, đây là cách chữa: GET /v1/history?page_size=100&page=0 tồn tại và trả về object đầy đủ cho tới 100 task trong 1 request — có status, progress, result.audio_url, error, cả credits_deducted. Poll danh sách, đừng poll từng id. 1 request/2s thay vì 100.

---

3. Vấn đề lớn hơn: nhắm sai mục tiêu

Fallback kích hoạt chính xác vào lúc Vibi đang quá tải — timeout nghĩa là vậy. Phản ứng của thiết kế này với "Vibi đang quá tải" là bắn 100 request cùng lúc vào nó. Đúng cái phase-2 doc gọi là đổ dầu vào lửa.

Và về tiền:

┌────────────────────────────────────┬──────────────┐
│                                    │ Số task Vibi │
├────────────────────────────────────┼──────────────┤
│ Task bulk (đã trừ tiền dù timeout) │ 1            │
├────────────────────────────────────┼──────────────┤
│ Fallback 100 câu                   │ +100         │
├────────────────────────────────────┼──────────────┤
│ Retry tối đa 3 lần/câu             │ tới +300     │
└────────────────────────────────────┴──────────────┘

Tôi vừa đọc docs: POST /v1/history/{id}/retry ghi rõ "re-deducts credits". Không có retry miễn phí. Thiết kế này biến một lần timeout thành hoá đơn tối đa 301 task — trong khi cách đúng là 0.

---

4. Phần đúng, ghi nhận đủ

- Nhận ra 3 worker là quá ít — đúng, và đây là insight thật.
- Tách "số task gửi đi" khỏi "số luồng chờ" — đúng về mặt kiến trúc cho API bất đồng bộ.
- Throttle POST 50–100ms — nhận thức tốt, nhiều người quên.
- Max retries — bắt buộc, có nghĩ tới.
- Harvest out-of-order vào cache — đúng, nhưng đã có sẵn.

---

5. Nhưng: lợi ích chính của nó hiện là 2 ký tự trong .env

Đây là điểm quyết định. Muốn nhiều song song hơn thì không cần viết lại gì cả:

# backend/.env
TTS_CONCURRENCY=8      # đang là 3

adapter.py:64-65 đọc thẳng từ đó, đã clamp sẵn 1–8. Gấp 2,7 lần song song, 0 dòng code.

Còn nếu 8 vẫn ít? Nâng trần là 2 con số (config.py:426 và adapter.py:65), không phải viết lại executor. Vì các luồng này ngủ chờ I/O chứ không tính toán — 100 thread đang sleep(2) trong Python gần như không tốn gì. ThreadPoolExecutor chạy tới cỡ vài trăm vẫn ổn.

Bể RAM chỉ bắt đầu có lý khi bạn cần hàng nghìn task đồng thời. Dưới ngưỡng đó, nó là thread pool viết tay.

---

6. Cân đối chi phí

┌─────────────────┬───────────────────────────────────────────────────────────────────────┬──────────────────┐
│                 │                                Đề xuất                                │    Cách lười     │
├─────────────────┼───────────────────────────────────────────────────────────────────────┼──────────────────┤
│ Code mới        │ ~250–300 dòng (dispatcher, RAM pool, poll loop, state machine retry,  │ 1 biến env + ~10 │
│                 │ throttle, max-retry, huỷ, báo tiến trình)                             │  dòng            │
├─────────────────┼───────────────────────────────────────────────────────────────────────┼──────────────────┤
│ Nguồn sự thật   │ Thêm mảng RAM, mất khi restart                                        │ Đĩa (cache) — đã │
│                 │                                                                       │  bền sẵn         │
├─────────────────┼───────────────────────────────────────────────────────────────────────┼──────────────────┤
│ Rủi ro mới      │ 429 do tự poll, vòng lặp vô hạn, task mồ côi vẫn tính tiền            │ không            │
├─────────────────┼───────────────────────────────────────────────────────────────────────┼──────────────────┤
│ Giải quyết      │ ❌ làm tệ hơn                                                         │ ✅ triệt tiêu    │
│ credit burn     │                                                                       │                  │
└─────────────────┴───────────────────────────────────────────────────────────────────────┴──────────────────┘

Mảng RAM còn trùng vai với cache đĩa: adapter.py:238-242 đã quét lại đĩa bằng _is_ready() sau bulk, đó chính là cơ chế "harvest" — và nó sống sót qua restart, mảng RAM thì không.

---

Tôi đề nghị

1. Phase-2 bước 3: timeout thì KHÔNG fallback. ~10 dòng, 1 file. Biến "tới 301 task" thành "1 task". Đây mới là thứ cầm máu.
2. TTS_CONCURRENCY=8 nếu muốn fallback nhanh hơn cho các ca fail không phải timeout (401, voice sai, 400). Không deploy.
3. Đo rồi hãy tính tiếp. Nếu sau đó 8 worker vẫn là nút thắt, nâng trần lên 20 và đo lại. Chỉ khi nào con số nói rằng thread pool mới là giới hạn thì bể RAM mới đáng tồn tại — và lúc đó nhớ dùng GET /v1/history?page_size=100 để poll.

Nói ngắn: ý tưởng này đang giải quyết rất công phu một vấn đề mà việc đúng đắn là loại bỏ nó. Làm bước 3 trước, nó khiến phần lớn thiết kế này thành không cần thiết.

Muốn tôi làm bước 3 không? ~10 dòng, adapter.py + một exception class trong vibi.py.

✻ Crunched for 1m 5s · done 5:24 PM

※ recap: We're hardening the Vibi TTS dub flow; the 500s bulk-poll timeout change is done, tested, and uncommitted. Next: your call on whether I implement phase-2 step 3, blocking the per-cue fallback on timeout, roughly 10 lines.