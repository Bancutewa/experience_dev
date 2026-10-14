 kiểm tra lại hiện tại tôi đang xử lý lồng tiếng như nào. gửi batch hay ra sao, retry như nào. xem kỹ rồi báo cáo. nếu có tts nào khác biệt thì nói luôn

  Listed 1 directory, ran 5 shell commands

Đang đọc tiếp phần tạo request có backoff của Vbee, danh sách provider được bật, và tầng operation của Studio. Sau đó mình viết báo cáo.

  Ran 2 shell commands

Tóm tắt nhanh

Lồng tiếng trong Studio chạy qua cùng một bộ điều phối là create_tts_engine_callback (app/services/tts_services/engines/adapter.py). Có 3 kiểu gửi khác nhau tùy provider:

┌──────────────────────────┬────────────────────────────────────────────────────────────────────────────────────────────┬───────────────────────────────────────────────────┐
│  Provider (tên trên UI)  │                                          Cách gửi                                          │                   Retry khi lỗi                   │
├──────────────────────────┼────────────────────────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────┤
│ Vbee (Phổ Biến / Cộng    │ Callback bật: bắn dồn tối đa 20 request song song. Callback tắt: từng đoạn qua pool 3–8    │ Nhiều tầng, lỗi phần bulk thì quay về gọi lại     │
│ Đồng)                    │ luồng, polling 2s                                                                          │ từng đoạn                                         │
├──────────────────────────┼────────────────────────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────┤
│ Google (Bình dân / VIP)  │ Từng đoạn qua pool, đồng bộ (trả audio ngay request mỗi phút  │ 2 lần/đoạn, riêng 429 chờ 60s, sau đó thêm một    │
│                          │                                                                                            │ lượt pass2                                        │
├──────────────────────────┼────────────────────────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────┤
│ Vibi (4kstudio)          │ 1 request SRT cho cả timeline (chia khúc ≤50ợt)               │ Không retry, lỗi là báo thẳng cho user            │
└──────────────────────────┴────────────────────────────────────────────────────────────────────────────────────────────┴───────────────────────────────────────────────────┘

Edge, ElevenLabs và Vibi Cộng Đồng vẫn còn đăng ký trong code nhưng đã bịs/__init__.py:35). Chúng chỉ còn chạy cho project cũ.

---

Luồng chung của bộ điều phối (engine() trong adapter.py)

Studio gọi engine với trim_silence=False và strict=True (studio_operations.py:1745). Engine chạy qua các bước sau:

1. Lọc trước khi gửi
   - Đoạn text rỗng thì bỏ qua.
   - Đoạn đã có file wav trong cache (tts-raw-cache-v1/<provider>) thì không gọi lại.
   - Hai đoạn trùng text, giọng và tham số (cùng tên file cache) thì chỉ
2. Pass 0, bulk: chỉ chạy khi provider có synthesize_srt, còn ≥2 đoạn cần làm, và trim_silence tắt. Studio luôn tắt trim_silence, nên Vbee và Vibi luôn đi qua bước này.
   - Bulk lỗi và provider có bulk_fallback = True (Vbee): ghi log TTS bulk lỗi, quay về gọi từng đoạn rồi chạy tiếp pass 1.
   - Bulk lỗi và provider có bulk_fallback = False (Vibi): ném lỗi ra nga
3. Pass 1: các đoạn còn thiếu được gửi từng đoạn qua ThreadPoolExecutor, số luồng bằng TTS_CONCURRENCY. Mặc định là 3, local của bạn đang đặt 8, tối đa 8.
4. Pass 2: các đoạn lỗi ở pass 1 được gửi lại với ít luồng hơn (bằng workers // 2, riêng Edge là 1) để giảm áp lực rate-limit.
5. Chốt kết quả: Studio dùng strict=True, nên thiếu dù chỉ 1 đoạn là cả lượt lồng tiếng fail, kể cả khi tỉ lệ lỗi dưới TTS_MAX_FAIL_RATIO. Message lỗi được map ngược về số dòng (#3, #7…) để UI đánh dấu.

Ngoài ra không có retry tự động ở tầng operation. Muốn chạy lại thì user bấm lại. Lần chạy lại chỉ gửi những đoạn còn thiếu, vì các đoạn đã xong nằm trong cache.

---

Chi tiết từng provider

Vbee: phức tạp nhất, có 2 chế độ

Callback bật (local của bạn hiện đang bật): synthesize_srt (vbee.py:201)
- Mở pool VBEE_MAX_IN_FLIGHT = 20 luồng. Mỗi luồng tạo request, ngủ chờ callback, tải mp3 rồi đổi sang wav.
- Retry lúc tạo request: _create_with_backoff thử 3 lần, chờ 2s rồi 4s, ci mạng.
- Lỗi fatal (401/403/400, status: 0) thì stop.set() để dừng tạo request mới.
- Đoạn lỗi thường (timeout chờ callback, tải hỏng…) thì bỏ qua, để pass 1

Callback tắt: synthesize_srt thoát ngay, toàn bộ đi theo pass 1 / pass 2.
- Mỗi đoạn gọi synthesize với 2 attempt, chờ 2s giữa hai lần.
- Mỗi attempt gồm: tạo request, polling GET /tts/{id} mỗi 2s, tối đa 180s

Số lần một đoạn có thể bị tạo request trong trường hợp xấu nhất (callback bật): bulk 3 lần, pass 1 thêm 2 lần, pass 2 thêm 2 lần, tổng cộng 7 lần.

Google (Bình dân / VIP): đơn giản nhất

- Đồng bộ: POST /text:synthesize trả audio base64 ngay, không có job id, .
- Không có bulk, nên đi thẳng pass 1 / pass 2.
- Giới hạn tốc độ bằng _MinuteWindow: VIP 180 request/phút, Bình dân 900 request/phút. Hết quota thì luồng ngủ tới phút sau chứ không bắn tiếp.
- Mỗi đoạn có 2 attempt:
  - 429: chờ 60s
  - 5xx, lỗi mạng, hoặc 200 mà không có audio: chờ 2s
  - 400/401/403/404: không retry
- Bộ đếm quota nằm trong RAM của 1 process, giống giới hạn của callback Vbee.

Vibi (4kstudio): gửi cả SRT trong 1 request

- synthesize_srt (vibi.py:213): ghép các đoạn thành file SRT, chia khúc theo tổng ký tự đọc ≤5000. Các khúc được gửi tuần tự, mỗi khúc là 1 task, sau đó polling GET
  /history/{id} mỗi 2s.
- Sau khi xong có 2 bước kiểm tra:
  - Vibi phải trả is_srt: true.
  - Số turn_audios phải bằng số câu.

  Sai một trong hai là fail.
- Các clip được tải song song, tối đa min(TTS_CONCURRENCY × 2, 8) luồng.
- bulk_fallback = False: lỗi là báo user luôn, không gọi lại từng câu, vìyên timeline.
- Retry lúc tạo task: không có. Gặp 5xx hay 429 là cả khúc fail ngay.
- Nếu tắt VIBI_SRT_BULK=0 thì Vibi chạy kiểu từng đoạn: 2 attempt, chờ 2s, polling.

Các provider đã ẩn khỏi picker (chỉ để project cũ chạy)

┌────────────────────────────┬──────────────────────────────────────────────────┐
│          Provider          │                                     Retry                                     │
├────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ Edge                       │ 3 attempt mỗi đoạn, chờ khoảng 1.5s, 3s cộ luồng │
├────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ ElevenLabs (gọi trực tiếp) │ 2 attempt, chờ 1s. Không phân biệt lỗi fatal, sai key cũng retry              │
├────────────────────────────┼──────────────────────────────────────────────────┤
│ Vibi Cộng Đồng             │ Giống Vibi nhưng engine là elevenlabs                                         │
└────────────────────────────┴──────────────────────────────────────────────────┘

---

Những điểm khác biệt / đáng để ý (chỉ báo cáo, chưa sửa gì)

1. Vbee có thể bị tính tiền 2 lần cho cùng một đoạn. Vbee tính tiền ngay lúc tạo request. Nếu một đoạn đã tạo nhưng chờ callback hoặc polling quá 180s, hoặc tải audio_link hỏng, code sẽ tạo request mới ở attempt hoặc pass sau thay vì hỏi lại request_id cũ. Vibi thì ngược lại: chủ động không retry để tránh trả tiền 2 lần.
2. Lỗi fatal của Vbee trong bulk không dừng hẳn. stop.set() chỉ dừng phần= True, nên adapter vẫn chạy pass 1 và pass 2: mỗi đoạn còn lại gửi thêmkhoảng 2 request, và tất cả đều bị từ chối vì cùng một lỗi (sai token, hết credit…). Request bị từ chối nhiều khả năng không tốn tiền, nhưng log bị spam và người dùng phải chờ thêm.
3. Vibi không retry lúc tạo task. Chỉ cần gặp một lần 5xx hoặc 429 tạm thời là cả lượt lồng tiếng fail. Vbee (3 lần) và Google (2 lần) đều có retry cho trường hợp này.
4. Cách chịu tải khác nhau:
   - Google: tự giới hạn tốc độ theo quota/phút, nên ít khi dính 429.
   - Vbee: bắn tới 20 request cùng lúc, chỉ lùi lại khi đã dính 429.
   - Vibi: gom tất cả vào 1 request, nên gần như không có áp lực.
5. TTS_CONCURRENCY=8 ở local khác với mặc định là 3. Prod dùng giá trị mặc định thì Google, và Vbee khi tắt callback, sẽ chậm hơn local.

Bạn muốn xử lý điểm nào thì báo mình, mình sẽ nói rõ sửa file/hàm nào trước khi code.