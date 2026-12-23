"""Near-duplicate groups, train/test split and version history.

Two messages with almost the same wording must sit on the same side of the split, otherwise a model is
tested on something it has already seen. Exact wording (template) is not enough: a scammer changes one line,
a fact-checker cuts the quote shorter. So messages are grouped by how many 5-character pieces they share.
"""
import csv
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

from .genuine import template

HISTORY = Path(__file__).with_name("history")
SAME = 0.60       # share of pieces in common (Jaccard) that makes two messages near-duplicates
INSIDE = 0.85     # or: this share of the shorter message is found inside the longer one
MIN_PIECES = 30   # too short to judge by containment


def _pieces(text):
    t = re.sub(r"\W+", " ", template(text)).strip()
    return frozenset(t[i:i + 5] for i in range(max(1, len(t) - 4)))


def near(a, b):
    common = len(a & b)
    short = min(len(a), len(b))
    return common / (len(a) + len(b) - common) >= SAME or (short >= MIN_PIECES and common / short >= INSIDE)


def group(texts):
    """-> a group number per text; near-duplicates share one (chains included)."""
    parent = list(range(len(texts)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    pieces = [_pieces(t) for t in texts]
    for i in range(len(texts)):
        for j in range(i):
            if root(i) != root(j) and near(pieces[i], pieces[j]):
                parent[max(root(i), root(j))] = min(root(i), root(j))
    return [root(i) for i in range(len(texts))]


def history():
    """Published versions, oldest first: {version: {message id: split}}."""
    out = {}
    for f in sorted(HISTORY.glob("messages_v*.csv"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.stem)]):
        with open(f, encoding="utf-8", newline="") as fh:
            out[f.stem.split("_")[1]] = {r["id"]: r["split"] for r in csv.DictReader(fh)}
    return out


def assign(messages, version, past=None):
    """Adds wording_group, split and added_in. Order of the rules:
    1. a message written as an example never goes to the test split, nor does anything grouped with one
    2. a group seen in an earlier version keeps its split; if it was on both sides, all of it moves to train
    3. a new group goes to test or train by a hash of its first wording (20/80)"""
    past = history() if past is None else past
    groups = group([m["text"] for m in messages])
    members = defaultdict(list)
    for g, m in zip(groups, messages):
        members[g].append(m)
    last = {}
    for seen in past.values():
        last.update(seen)
    for same in members.values():
        code = hashlib.sha1(template(same[0]["text"]).encode()).hexdigest()
        before = {last[m["id"]] for m in same if m["id"] in last}
        if any(m["origin"] == "example" for m in same) or len(before) > 1:
            split = "train"
        elif before:
            split = before.pop()
        else:
            split = "test" if int(code, 16) % 10 < 2 else "train"
        for m in same:
            m["wording_group"], m["split"] = "W-" + code[:8], split
            m["added_in"] = next((v for v, ids in past.items() if m["id"] in ids), version)
    return messages


def changes(messages, past=None):
    """What differs from the last published version, for the change log."""
    past = history() if past is None else past
    if not past:
        return {}
    last = list(past.values())[-1]
    now = {m["id"]: m for m in messages}
    return {"added": [i for i in now if i not in last], "removed": [i for i in last if i not in now],
            "split_changed": [i for i, s in last.items() if i in now and now[i]["split"] != s],
            "added_by_origin": dict(Counter(m["origin"] for m in messages if m["id"] not in last))}


def save_history(messages, version):
    HISTORY.mkdir(exist_ok=True)
    with open(HISTORY / f"messages_{version}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "split"])
        w.writerows([m["id"], m["split"]] for m in messages)
