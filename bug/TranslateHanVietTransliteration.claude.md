# Dịch ra "phiên âm Hán-Việt" thay vì dịch nghĩa (cả 1 lô 40 câu)

> Trạng thái: **ĐÃ ĐIỀU TRA, CHƯA SỬA CODE**. Ghi ngày 2026-09-24.
> Repo: `tool-reup-video`. Project gặp lỗi: `storage/projects/8/studio/translate.json` (156 câu, zh → vi, phim Tôn Ngộ Không / âm phủ).
> Nguồn: 🧪 đã chạy/kiểm tra thật · 💻 code trong repo · ⚠️ suy luận chưa chứng minh được

---

## 1. Hiện tượng

Đoạn đầu dịch ổn, nhưng một đoạn giữa ra câu "đọc không hiểu". Thực ra đó **không phải chữ Hán**, mà là **phiên âm Hán-Việt**: giữ nguyên câu Trung rồi đọc từng chữ theo âm Hán-Việt.

| # | Gốc (Whisper) | App dịch ra (SAI) | Dịch đúng (🧪 chạy lại) |
|---|---|---|---|
| 86 | 阎君已经得知祖士来意 | Diêm Quân dĩ kinh đắc tri tổ sư lai ý | Diêm Quân đã biết rõ ý định của Tổ Sư |
| 90 | 已传讯其余九殿 | Dĩ truyền tấn kỳ dư cửu điện | đã truyền tin cho chín điện còn lại |
| 113 | 祖師请随我来 | Tổ sư thỉnh tùy ngã lai | — |
| 119 | 共有十三万七千四百二十一魂 | Cộng hữu thập tam vạn thất thiên tứ bách nhị thập nhất hồn | có tổng cộng mười ba vạn bảy nghìn bốn trăm hai mươi mốt hồn |

**Vùng lỗi: câu 80 → 119, liền mạch, đúng 40 câu.** Trước 80 và sau 119 dịch bình thường.

---

## 2. Nguyên nhân (đã kiểm chứng)

### 2.1 Lỗi trùng khít một lô dịch
- 💻 `backend/app/pipeline/translator.py:333`: `max_items_per_batch = 40`. 156 câu chia thành 4 lô: `0–39`, `40–79`, **`80–119`**, `120–155`.
- Vùng lỗi 80–119 = **đúng lô thứ 3**. Mỗi lô là 1 lần gọi LLM riêng (`_translate_batch`, 💻 `translator.py:158`), nên cả lần gọi đó bị model trả phiên âm.

### 2.2 Vì sao lỗi lọt qua, không bị dịch lại
- Kiểm tra sau khi dịch duy nhất: 💻 `_repair_unspeakable` (`translator.py:238`). Nó chỉ bắt câu **không có ký tự Latin** (còn sót chữ Hán, TTS không đọc được) rồi dịch lại riêng câu đó bằng `translate_one`.
- Phiên âm Hán-Việt **toàn chữ Latin**, nên được coi là "đã dịch" và cho qua.
- Ngoài ra `_translate_batch` chỉ thử lại khi **số phần tử JSON không khớp**. Số phần tử đúng (40/40) nên không thử lại.
- → **Không có bước nào kiểm tra "đã dịch nghĩa hay chỉ phiên âm".**

### 2.3 Là lỗi ngẫu nhiên của model, không lặp lại được
🧪 Chạy lại **đúng lô 80–119** qua đúng hàm `_translate_batch` của app, với cùng context app dùng (`extract_global_context` trên toàn bộ 156 câu + 5 câu trước 75–79), **2 lần**: **cả 2 lần đều dịch đúng** (ví dụ ở bảng §1).

Cấu hình lúc chạy lại (💻 `backend/.env`, `app/pipeline/llm/gemini.py:81`):
- `LOCALIZATION_PROVIDER=gemini`, `GEMINI_MODEL=gemini-3.5-flash-lite`
- `temperature=0.3` (mặc định). Khác 0 nên **cùng input, mỗi lần gọi có thể ra khác**.
- ⚠️ Không biết chắc lần dịch gốc dùng model nào: `.env` từng có `GEMINI_MODEL=gemini-3.5-flash` lúc đầu phiên làm việc, sau đó thấy là `-lite`.

Glossary do app tự trích lúc chạy lại (🧪) vẫn đúng: `阎君→Diêm Quân`, `崔夫君→Thôi Phu Quân`, `生死簿→Sinh Tử Bút` (sai, đúng phải là Sinh Tử Bộ/Sổ), `幽冥天书→U Minh Thiên Thư`…

---

## 3. Vì sao model "trượt" dù đã có tóm tắt + glossary + system prompt (⚠️ suy luận có căn cứ)

Context chỉ **tăng xác suất** dịch đúng (tên riêng, xưng hô đúng ở các lô khác), **không ép** được model lần nào cũng đúng. Các yếu tố góp phần:

1. **Prompt có kẽ hở, model có thể hiểu theo nghĩa đen.** 💻 `SCRIPT_RULES["vi"]` (`translator.py:77-81`):
   > "tên riêng chữ Hán chuyển sang âm Hán-Việt … Không để sót ký tự của các hệ chữ đó"

   Phiên âm cả câu **thoả mãn đúng từng chữ** 2 vế đó. Prompt không có câu nào nói *"phần không phải tên riêng thì PHẢI dịch nghĩa"*.
2. **Lô 80–119 là đoạn khó nhất video:** đoạn âm phủ, câu nào cũng có tên riêng Hán-Việt (Diêm Quân, Âm ti, Thôi Phủ Quân, Thập điện Diêm La, Sinh Tử Bộ…).
3. **Nguồn Whisper sai chữ dày đặc trong đúng lô này.** Chữ đúng ⚠️ là tôi đoán:

   | Whisper ghi | Có lẽ đúng là |
   |---|---|
   | 祖**士** | 祖**师** |
   | **石**殿阎罗 | **十**殿阎罗 |
   | 东**社**神州**侯鼠** | 东**胜**神洲**猴属** |
   | 阴**寺** | 阴**司** |
   | 望秦王罚旨 | 奉秦广王法旨 (?) |
   | 没有灵敏嗜好 | câu vô nghĩa |

   Gặp câu gốc vô nghĩa, model dễ **lùi về phiên âm từng chữ**.
4. **Sai đầu lô kéo sai cả lô.** Model sinh mảng JSON tuần tự. Vài câu đầu (80–85: "Vong Tần Vương phạt chỉ", "Quỷ môn khai"…) đã phiên âm thì các câu sau **bắt chước kiểu đó** để nhất quán. Điều này giải thích vì sao lỗi đồng loạt đúng 40 câu, còn lô sau (lần gọi mới) lại bình thường.

⚠️ Lần chạy gốc **không lưu raw output của model**, nên không chứng minh được ý 1–4.

---

## 4. Cách xử lý

### Sửa ngay cho project 8
- Bấm **dịch lại** trên Studio. Lỗi ngẫu nhiên nên lần sau nhiều khả năng đúng. Hoặc sửa tay câu 80–119.

### Phòng lỗi lặp lại (chưa làm, chờ chốt)

| # | Cách | File | Ưu | Nhược |
|---|---|---|---|---|
| 1 | **Sửa prompt**: "CHỈ tên riêng mới phiên âm Hán-Việt; phần còn lại PHẢI dịch nghĩa sang tiếng Việt hiện đại", kèm ví dụ sai/đúng (câu 86 / 119 ở trên) | 💻 `translator.py:77` `SCRIPT_RULES["vi"]` | Sửa 1–2 dòng, đúng nguyên nhân khả dĩ nhất | Giảm khả năng lỗi, không đảm bảo hết |
| 2 | **Hạ `temperature`** cho bước dịch xuống 0–0.1 | chỗ gọi `.chat(...)` trong `_translate_batch` (`translator.py:~203`) | Ít ngẫu nhiên hơn | Không sửa được nếu model "chắc chắn" sai |
| 3 | **Dùng `gemini-3.5-flash` thay `-lite`** cho bước dịch | `backend/.env` `GEMINI_MODEL` | Model mạnh hơn, ít trượt hơn | Đắt hơn |
| 4 | **Kiểm tra sau khi dịch**: lô có nhiều câu mang dấu hiệu phiên âm (dày từ Hán-Việt chức năng: *dĩ, đắc, tri, lai, hữu, bất, tảo, đương niên, thỉnh, tùy, ngã…*) thì dịch lại lô đó | 💻 `translator.py` cạnh `_repair_unspeakable` | Bắt được lỗi kể cả khi model trượt | Heuristic dễ báo nhầm với phim tiên hiệp nhiều từ Hán-Việt; cần test trên nhiều bản dịch thật |
| 5 | **Log raw output** của model khi dịch (ít nhất lúc có nghi vấn) | `_translate_batch` | Lần sau có bằng chứng để debug | Tốn chỗ log |

Đề xuất thứ tự: **1 → 2** (rẻ). Nếu vẫn gặp lại thì mới **4**. Có thể cân nhắc **3** nếu chi phí cho phép.

Cách test khi sửa: chạy lại lô 80–119 của project 8 **nhiều lần** (ví dụ 5–10 lần) trước và sau khi sửa, đếm số lần ra phiên âm. Lỗi ngẫu nhiên nên phải đo tỉ lệ, không thể kết luận từ 1 lần chạy.

---

## 5. Cách tái hiện / kiểm tra lại

```bash
cd tool-reup-video/backend
PYTHONIOENCODING=utf-8 .venv/Scripts/python - <<'PY'
import json
from app.pipeline import translator as tr
segs = json.load(open("../storage/projects/8/studio/translate.json", encoding="utf-8"))["segments"]
src = [s["originalText"] for s in segs]
ctx = tr.extract_global_context("\n".join(src), "vi")          # tốn 1 lần gọi LLM
out = tr._translate_batch(src[80:120], "vi", global_context=ctx, previous_5_sentences=src[75:80])
for i in (6, 10, 39): print(80 + i, src[80 + i], "→", out[i])
PY
```
Mỗi lần chạy tốn vài nghìn token Gemini.

---

## 6. Ghi chú liên quan
- Không liên quan tới Google Cloud TTS (feat đang làm cùng thời điểm). Nếu sửa thì nên để **commit / PR riêng**.
- Lỗi nhận dạng của Whisper (§3.3) là vấn đề riêng của bước transcript, ảnh hưởng chất lượng dịch nói chung. Có thể xem thêm `experience/Whisper.md`.
