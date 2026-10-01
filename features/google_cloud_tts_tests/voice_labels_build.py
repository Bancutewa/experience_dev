"""Sinh backend/app/pipeline/tts_providers/google_voice_labels.json.

Mỗi giọng → {"name": <tên riêng>, "category": <mã tính cách>}. Theo đúng pattern
Vbee: backend KHÔNG trả chữ hiển thị theo ngôn ngữ giao diện —
- name     = tên riêng (proper noun), đọc được ở mọi ngôn ngữ UI, như Vbee
             "HN - Ngọc Huyền" / "Qīng Yǎ". VIP tiếng Anh giữ tên sao (user chốt).
- category = mã thô, FE dịch qua i18n `studio.dub.voiceCategory.<mã>`
             (frontend/src/i18n/locales/{vi,en}.json).

Nguồn tính cách:
- VIP (Chirp3): mô tả chính thức của Google cho 30 giọng
  (ai.google.dev/gemini-api/docs/speech-generation → Voice options). Số đo tiếng
  Việt/Trung (voice_profile.py, 2026-09-25) khớp: Gacrux "Mature" & Pulcherrima
  "Forward" là 2 giọng nữ trầm nhất, Algieba "Smooth" là giọng nam trầm nhất.
- Bình dân (Standard): Google không mô tả → chọn theo số đo cao độ / tốc độ /
  độ lên xuống của voice_profile.py.

  python voice_labels_build.py <out.json>
"""
import json
import sys

# Mã tính cách Google (Soft, Warm, ...) của 30 giọng Chirp3 — giống nhau mọi ngôn ngữ
TRAIT = {
    "Achernar": "soft", "Achird": "friendly", "Algenib": "gravelly", "Algieba": "smooth",
    "Alnilam": "firm", "Aoede": "breezy", "Autonoe": "bright", "Callirrhoe": "easygoing",
    "Charon": "informative", "Despina": "smooth", "Enceladus": "breathy", "Erinome": "clear",
    "Fenrir": "excitable", "Gacrux": "mature", "Iapetus": "clear", "Kore": "firm",
    "Laomedeia": "upbeat", "Leda": "youthful", "Orus": "firm", "Puck": "upbeat",
    "Pulcherrima": "forward", "Rasalgethi": "informative", "Sadachbia": "lively",
    "Sadaltager": "knowledgeable", "Schedar": "even", "Sulafat": "warm", "Umbriel": "easygoing",
    "Vindemiatrix": "gentle", "Zephyr": "bright", "Zubenelgenubi": "casual",
}

# Tên riêng cho giọng VIP theo ngôn ngữ (không dùng tên đã có ở Vbee:
# Ngọc Huyền, Minh Quân, Mạnh Dũng, Mai Phương, Qīng Yǎ, Jùn Lǎng, Yì Xuān, Wǎn Tóng)
VIP_NAMES = {
    "vi-VN": {
        "Achernar": "Ngọc Lan", "Aoede": "Thu Hà", "Autonoe": "Bảo Ngọc", "Callirrhoe": "Khánh Linh",
        "Despina": "Hồng Nhung", "Erinome": "Minh Thư", "Gacrux": "Thanh Tâm", "Kore": "Quỳnh Chi",
        "Laomedeia": "Hà My", "Leda": "Tú Anh", "Pulcherrima": "Kim Ngân", "Sulafat": "Lan Hương",
        "Vindemiatrix": "Thảo Vy", "Zephyr": "Mai Anh",
        "Achird": "Gia Huy", "Algenib": "Trung Kiên", "Algieba": "Hoàng Long", "Alnilam": "Quốc Bảo",
        "Charon": "Đức Anh", "Enceladus": "Khôi Nguyên", "Fenrir": "Tuấn Kiệt", "Iapetus": "Nhật Minh",
        "Orus": "Thành Nam", "Puck": "Đăng Khoa", "Rasalgethi": "Việt Hoàng", "Sadachbia": "Bảo Lâm",
        "Sadaltager": "Minh Khang", "Schedar": "Hải Đăng", "Umbriel": "Anh Tuấn", "Zubenelgenubi": "Phúc Hưng",
    },
    "cmn-CN": {
        "Achernar": "Ruò Xī", "Aoede": "Xiǎo Yǔ", "Autonoe": "Xīn Yí", "Callirrhoe": "Jiā Yí",
        "Despina": "Shī Hán", "Erinome": "Wén Jìng", "Gacrux": "Huì Lán", "Kore": "Yǎ Tíng",
        "Laomedeia": "Mèng Qí", "Leda": "Zǐ Hán", "Pulcherrima": "Yù Zhēn", "Sulafat": "Chūn Huá",
        "Vindemiatrix": "Lín Xuě", "Zephyr": "Qiū Yuè",
        "Achird": "Jiā Lè", "Algenib": "Dōng Hǎi", "Algieba": "Hào Rán", "Alnilam": "Lì Chéng",
        "Charon": "Wén Bó", "Enceladus": "Chén Yì", "Fenrir": "Kǎi Wén", "Iapetus": "Míng Hào",
        "Orus": "Jùn Jié", "Puck": "Tiān Yǔ", "Rasalgethi": "Zhì Yuǎn", "Sadachbia": "Zé Yǔ",
        "Sadaltager": "Shí Qiān", "Schedar": "Yì Fán", "Umbriel": "Zǐ Háo", "Zubenelgenubi": "Hóng Yù",
    },
}

# Bình dân: tên riêng + mã tính cách chọn theo số đo (voice_profile.py)
STANDARD = {
    # vi: A/C nữ ~222/224Hz (A sáng hơn), B nam 206Hz (cao), D nam 138Hz (trầm)
    "vi-VN-Standard-A": ("Thu Trang", "bright"),
    "vi-VN-Standard-C": ("Ngọc Ánh", "warm"),
    "vi-VN-Standard-B": ("Quang Vinh", "youthful"),
    "vi-VN-Standard-D": ("Duy Khánh", "deep"),
    # zh: A nữ 190Hz (trầm), D nữ 228Hz, B nam 126Hz (trầm), C nam 140Hz
    "cmn-CN-Standard-A": ("Yuè Hán", "warm"),
    "cmn-CN-Standard-D": ("Líng Ěr", "bright"),
    "cmn-CN-Standard-B": ("Yǔ Xuān", "deep"),
    "cmn-CN-Standard-C": ("Rén Jié", "casual"),
    # en: nữ C/E/G trầm (E đều giọng), F vừa, H cao + nhanh; nam D biểu cảm nhất,
    # I nhanh nhất, B chậm nhất, A cao nhất
    "en-US-Standard-C": ("Olivia", "deep"),
    "en-US-Standard-E": ("Grace", "even"),
    "en-US-Standard-G": ("Emma", "warm"),
    "en-US-Standard-F": ("Chloe", "breezy"),
    "en-US-Standard-H": ("Lily", "youthful"),
    "en-US-Standard-D": ("Noah", "excitable"),
    "en-US-Standard-I": ("Ethan", "lively"),
    "en-US-Standard-J": ("Daniel", "casual"),
    "en-US-Standard-B": ("James", "calm"),
    "en-US-Standard-A": ("Lucas", "youthful"),
}


def main(out_path):
    labels = {}
    for locale, names in VIP_NAMES.items():
        for star, name in names.items():
            labels[f"{locale}-Chirp3-HD-{star}"] = {"name": name, "category": TRAIT[star]}
    for star, trait in TRAIT.items():  # VIP tiếng Anh: giữ tên sao
        labels[f"en-US-Chirp3-HD-{star}"] = {"name": star, "category": trait}
    for voice_id, (name, trait) in STANDARD.items():
        labels[voice_id] = {"name": name, "category": trait}

    # Không trùng tên trong cùng ngôn ngữ (xét chung cả 2 gói cho dễ phân biệt)
    by_lang = {}
    for voice_id, label in labels.items():
        by_lang.setdefault(voice_id.split("-")[0], []).append(label["name"])
    dups = {k: sorted({n for n in v if v.count(n) > 1}) for k, v in by_lang.items()}
    assert not any(dups.values()), f"tên trùng: {dups}"

    json.dump(dict(sorted(labels.items())), open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(labels)} giọng, {len({l['category'] for l in labels.values()})} mã tính cách → {out_path}")
    print("mã:", sorted({l["category"] for l in labels.values()}))


if __name__ == "__main__":
    main(sys.argv[1])
