"""CI01 spike: chạy analyzer đủ trường (spec §8.3) trên một transcript và đo.

Usage: python spike_analyzer.py <tên transcript> <tag> [full|global]
  full   = đủ trường kể cả segment_semantics (1 call)
  global = bỏ segment_semantics (call 1 của biến thể B)
Ra: spike_out/<tên>_<tag>.json = {meta, raw, kb}
Gọi thẳng client OpenAI-compat để lấy finish_reason và usage thật (chat() chỉ trả text).
Chạy từ backend/ bằng .venv. KHÔNG sửa code repo.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[4] / "tool-reup-video" / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from openai import OpenAI  # noqa: E402

from app.domain.translate_styles import TRANSLATE_STYLE_PROMPTS  # noqa: E402
from app.pipeline.llm.gemini import gemini_backend, resolve_gemini_credentials  # noqa: E402

name, tag = sys.argv[1], sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "full"
segs = json.loads((HERE / "transcripts" / f"{name}.json").read_text(encoding="utf-8"))
payload_segments = [{"id": str(s["id"]), "text": s["text"]} for s in segs]
style = TRANSLATE_STYLE_PROMPTS["concise"]

SEMANTICS_SCHEMA = (
    '  "segment_semantics": {"<id>": {"speaker_id": "char_1|null", "speaker_confidence": 0.0, '
    '"addressee_ids": ["char_2"], "addressee_confidence": 0.0, '
    '"mentions": [{"source_term": "...", "entity_id": "char_3", "confidence": 0.0}]}}'
)
SEMANTICS_RULES = """
SEGMENT SEMANTICS
10. For each line you can resolve, give who speaks it, who it is spoken to, and who a role-title or pronoun in it refers to. Skip lines with no clear evidence: a missing entry means unknown. Never force every line to have a speaker.
11. Use only transcript evidence: self-reference, how others address the speaker, turn-taking, relationships, vocatives, the lines before and after. Third-person pronouns may be speech-recognition errors: do not rely on them.
12. Every confidence is a number from 0 to 1 that reflects the evidence: below 0.6 means a guess, so omit the entry instead."""

system = f"""\
You analyze a video transcript to prepare its translation into Vietnamese. Return ONLY a json object:
{{
  "summary": "...",
  "characters": [{{"id": "char_1", "canonical_name": "...", "source_names": ["..."], "gender": "male|female|unknown", "gender_confidence": 0.0, "roles": ["..."]}}],
  "relationships": [{{"from_character_id": "char_2", "to_character_id": "char_1", "type": "younger_sibling_to_older_sibling", "confidence": 0.0}}],
  "address_rules": [{{"speaker_id": "char_2", "addressee_id": "char_1", "self_form": "em", "address_form": "chị", "source_forms": ["姐姐"], "confidence": 0.0}}],
  "fixed_terms": [{{"source_forms": ["玄天宗"], "target": "Huyền Thiên Tông", "kind": "person_name|place|organization|technique|product|brand|title|domain_term", "confidence": 0.0}}],
  "contextual_terms": [{{"source": "老板", "type": "gender_sensitive_role", "meaning": "owner_or_boss"}}]{"," if mode == "full" else ""}
{SEMANTICS_SCHEMA if mode == "full" else ""}
}}
Write "summary", "canonical_name", "self_form", "address_form", "target" in Vietnamese. The input is a json object with "segments" [{{"id", "text"}}].

CHARACTERS AND RELATIONSHIPS
1. Do not guess. Gender is male, female or unknown: unknown is better than wrong. Infer gender from the dialogue (relationship words, how others address the person, what they say). Third-person pronouns in the transcript may be speech-recognition errors: never use them alone.
2. The same person written differently by speech recognition is ONE character: merge aliases. If unsure two names are the same person, keep them separate.
3. Relationships have a direction (from -> to).
4. Character ids are stable inside this response and every reference uses an existing id.

ADDRESS RULES
5. One entry per ordered pair (speaker -> addressee) that talks to each other: how the speaker calls themself and how they call the addressee, chosen from gender, age and relation, in the translation style. Exactly one form per field, never "or" or "/". source_forms are the source words for that address term.

TERMS
6. fixed_terms: only terms that must be translated the same way across the whole video (person names, places, brands, key terms, fixed address titles such as 老大 -> đại ca). Not common nouns that already have a usual translation. Exactly one target per entry.
7. contextual_terms: terms whose translation depends on who is meant or the scene (role titles like 老板, 老师, 师父, 姐姐 when the person is not fixed). Never put them in fixed_terms.
8. Speech recognition may misspell: different spellings of the same word get the same target; never create a new term for a misspelling.
9. Do not use words that are not in Vietnamese script for any target or form.
{SEMANTICS_RULES if mode == "full" else ""}

TRANSLATION STYLE
{style}
"""
user = json.dumps({"target_language": "vi", "segments": payload_segments}, ensure_ascii=False)
messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]

api_key, base_url, model = resolve_gemini_credentials()
request = gemini_backend.build_request(
    messages, temperature=0, max_tokens=65536, json_mode=True
)
request["model"] = model
started = time.time()
resp = OpenAI(api_key=api_key, base_url=base_url).chat.completions.create(**request)
seconds = round(time.time() - started, 1)
raw = (resp.choices[0].message.content or "").strip()
usage = getattr(resp, "usage", None)

kb, parse_error = None, None
try:
    kb = json.loads(raw)
except Exception as exc:  # noqa: BLE001
    parse_error = str(exc)[:200]

meta = {
    "transcript": name,
    "tag": tag,
    "mode": mode,
    "segments": len(segs),
    "seconds": seconds,
    "finish_reason": resp.choices[0].finish_reason,
    "prompt_tokens": getattr(usage, "prompt_tokens", None),
    "completion_tokens": getattr(usage, "completion_tokens", None),
    "json_valid": kb is not None,
    "parse_error": parse_error,
}
if isinstance(kb, dict):
    meta.update({
        "characters": len(kb.get("characters") or []),
        "relationships": len(kb.get("relationships") or []),
        "address_rules": len(kb.get("address_rules") or []),
        "fixed_terms": len(kb.get("fixed_terms") or []),
        "contextual_terms": len(kb.get("contextual_terms") or []),
        "semantic_entries": len(kb.get("segment_semantics") or {}),
    })
(HERE / "spike_out").mkdir(exist_ok=True)
(HERE / "spike_out" / f"{name}_{tag}.json").write_text(
    json.dumps({"meta": meta, "raw": raw if kb is None else None, "kb": kb}, ensure_ascii=False, indent=1),
    encoding="utf-8",
)
print(json.dumps(meta, ensure_ascii=False))
