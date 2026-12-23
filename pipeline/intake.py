"""Intake files written by hand during review, one JSON object per line (private, under raw/).

  raw/genuine/*.jsonl   genuine messages with more context than the .txt files allow:
                        sender, line_type, operator, month, text, and optionally channel, kind,
                        source ("contributed" or "public_notice") and source_url
  raw/direct/*.jsonl    scam messages handed to the project directly, without the form
  raw/examples/*.jsonl  messages somebody wrote to show a scam or an everyday message. They were
                        never received by anyone, so they get their own table and never enter the test split
"""
import hashlib
import json
from pathlib import Path

from . import anonymize as A
from . import lang

EXAMPLE_FIELDS = ["id", "label", "scam_types", "message_text", "message_language", "written_by", "source_url", "month"]


def read_jsonl(folder: Path):
    if not folder.exists():
        return
    for f in sorted(folder.glob("*.jsonl")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as e:
                    raise RuntimeError(f"{f.name} line {n}: not valid JSON ({e})")


def genuine_records(raw: Path, operator_of, kind_of):
    """Records in the same shape genuine.py builds from the .txt files."""
    for r in read_jsonl(raw / "genuine"):
        notice = r.get("source") == "public_notice"
        text = A.anonymize_text(r["text"], cue_names=False)
        yield {
            "id": "G-" + hashlib.sha1(text.encode()).hexdigest()[:8],
            "record_type": "genuine_message", "label": "not_scam",
            "operator": r.get("operator") or operator_of(r["text"], r.get("sender") or ""),
            "sender_shown": r.get("sender") or (None if notice else "unknown"),
            "line_type": r.get("line_type") or (None if notice else "unknown"),
            "message_kind": r.get("kind") or kind_of(r["text"]),
            "message_text": text, "message_language": r.get("language") or lang.detect(r["text"]),
            "channel": r.get("channel") or "sms", "month": r.get("month"), "times_seen": 1,
            "source": r.get("source") or "contributed", "source_url": r.get("source_url"),
        }


def build_direct(raw: Path, empty_report: dict, hid, cluster):
    out = []
    for r in read_jsonl(raw / "direct"):
        text = A.anonymize_text(r["message_text"], cue_names=False)  # adverts: "de Robocove" is a product, not a person
        out.append({**empty_report, "id": hid("R", r["key"]), "record_type": "report", "source": "direct",
                    "submitted_month": r.get("month"), "channel": r["channel"], "scam_types": r["scam_types"], "multi_scam": False,
                    "message_text": text, "text_origin": r.get("text_origin") or "reviewed", "message_language": r.get("language") or lang.detect(r["message_text"]),
                    "sender": A.anonymize_text(r.get("sender")), "sender_type": r.get("sender_type"),
                    "phone_ids": A.extract_phones(r["message_text"]), "domains": A.extract_domains(r["message_text"]),
                    "outcome": r.get("outcome"), "message_cluster": cluster(text)})
    return out


def build_examples(raw: Path):
    out = []
    for r in read_jsonl(raw / "examples"):
        text = A.anonymize_text(r["text"], cue_names=False)
        out.append({"id": "E-" + hashlib.sha1(text.encode()).hexdigest()[:8], "label": r["label"], "scam_types": r.get("scam_types") or [],
                    "message_text": text, "message_language": r.get("language") or lang.detect(r["text"]),
                    "written_by": r["written_by"], "source_url": r.get("source_url"), "month": r.get("month")})
    return out
