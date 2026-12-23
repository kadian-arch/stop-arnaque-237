"""SMS that a contributor chose on their own phone or computer (sms_to_share.json).

    python -m pipeline.sms_export sms_to_share.json contributor_key

Company messages go to raw/genuine/sms_<key>.jsonl. A company name can be faked on an SMS and a ticked message from an ordinary number
is only the contributor's opinion, so both of these wait for a person in raw/incoming_sms/review_<key>.jsonl and are not built:
- every message from an ordinary number
- a company message that asks to call or pay a personal number, or that asks for a secret code
"""
import json
import re
import sys
from pathlib import Path

from . import anonymize as A
from .genuine import template

RAW = Path(__file__).resolve().parent.parent / "raw"
KEY = re.compile(r"[a-z0-9_-]{1,30}")
ASKS = re.compile(r"\b(call|contact|appele[zr]|contactez|whatsapp|envoye[zr]|send|renvoye[zr]|refund|d[ée]pose[zr]|write to|[ée]crivez)\b", re.I)
SECRET = re.compile(r"\b(send|give|reply with|envoye[zr]|donne[zr]|communique[zr])\b[^.]{0,40}\b(pin|code|password|mot de passe)\b", re.I)
WARNS = re.compile(r"\b(never|do not|don't|jamais|ne\s+\w+\s+pas)\b", re.I)


def doubtful(text: str) -> bool:
    if SECRET.search(text) and not WARNS.search(text):
        return True
    return bool(ASKS.search(text) and A.extract_phones(text))


def sort_messages(messages):
    """-> (genuine, to_review), each message once."""
    seen, genuine, review = set(), [], []
    for m in messages:
        text, sender = " ".join(str(m.get("text") or "").split()), str(m.get("sender") or "").strip()
        if len(text) < 15 or (text, sender) in seen:
            continue
        seen.add((text, sender))
        month = m.get("month") if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", str(m.get("month") or "")) else None
        row = {"sender": sender, "line_type": "consumer", "month": month, "text": text}
        (genuine if m.get("group") == "company" and not doubtful(text) else review).append(row)
    return genuine, review


def run(path: Path, key: str, raw: Path = RAW) -> dict:
    if not KEY.fullmatch(key):
        raise SystemExit("The contributor key uses small letters, numbers, _ and - only")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != "sms-picked-1":
        raise SystemExit("This is not a file made by the SMS picker")
    genuine, review = sort_messages(data["messages"])
    for rows, out in ((genuine, raw / "genuine" / f"sms_{key}.jsonl"), (review, raw / "incoming_sms" / f"review_{key}.jsonl")):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return {"genuine": len(genuine), "wordings": len({template(r["text"]) for r in genuine}), "to_review": len(review)}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(run(Path(sys.argv[1]), sys.argv[2]))
