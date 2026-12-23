"""Second labels: do two people who cannot see our answer give the same one?

python -m pipeline annotate-sheet v2.0 --name A      a blank labelling workbook in _work/annotation/ (private until filled)
python -m pipeline annotate-score v2.0               reads the filled workbooks, writes annotations/agreement_v2.0.json

The sheet holds only a number and the anonymized text. Where the message came from, our label and its id stay in
key_<version>.csv, so nothing hints at the answer. Both people get the same messages in a different order.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

from . import taxonomy as T

LABELS = {"Scam": "scam", "Not a scam": "not_scam", "Can't tell": None}
SIZE = 120


def sample(messages, size=SIZE, seed=237):
    """Half scam, half not, one message per wording group. Written examples and retold stories are left out:
    the question is whether a received message can be judged from its words."""
    rng = random.Random(seed)
    pool = [m for m in messages if m["text_type"] == "verbatim" and len(m["text"]) <= 900]  # longer ones do not fit a cell
    rng.shuffle(pool)
    seen, by = set(), {"scam": [], "not_scam": []}
    for m in pool:
        if m["wording_group"] not in seen:
            seen.add(m["wording_group"])
            by[m["label"]].append(m)
    picked = by["scam"][:size // 2] + by["not_scam"][:size - size // 2]
    rng.shuffle(picked)
    return picked


def kappa(pairs):
    """Cohen's kappa: agreement beyond what two people would reach by chance."""
    n = len(pairs)
    if not n:
        return None
    seen = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(left[k] * right[k] for k in left) / n ** 2
    return 1.0 if chance == 1 else round((seen - chance) / (1 - chance), 3)


def _messages(root: Path, version: str):
    with open(root / "release" / version / "messages.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def make_sheet(root: Path, version: str, name: str) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    folder = root / "_work" / "annotation"
    folder.mkdir(parents=True, exist_ok=True)
    picked = sample(_messages(root, version))
    with open(folder / f"key_{version}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["no", "id", "label", "scam_types"])
        w.writerows([n, m["id"], m["label"], "|".join(m["scam_types"])] for n, m in enumerate(picked, 1))

    rows = list(enumerate(picked, 1))
    random.Random(name).shuffle(rows)
    wb = Workbook()
    guide = wb.active
    guide.title = "Read first"
    for line in ["Labelling sheet " + name, "",
                 "1. Work alone. Do not discuss a message with anybody until both sheets are finished.",
                 "2. Read the message as if it arrived on your own phone. Do not use a scam checker, a search engine or any AI tool.",
                 "3. In column C choose Scam, Not a scam or Can't tell. Judge what the message is, not whether it is annoying: a real advert is Not a scam.",
                 "4. For a scam, choose the main kind in column D. The kinds are explained in the next sheet.",
                 "5. Use column E for anything that made you hesitate. That helps us write better rules.",
                 "6. [NAME], [PHONE:676-kqbwmx] and [CODE] replace private details. They are not signs of a scam.",
                 "", "The full rules are in LABELLING.md."]:
        guide.append([line])
    guide["A1"].font = Font(bold=True, size=14)
    guide.column_dimensions["A"].width = 120
    for row in guide.iter_rows():
        row[0].alignment = Alignment(wrap_text=True, vertical="top")
    kinds = wb.create_sheet("Kinds")
    kinds.append(["kind", "meaning"])
    for k, meaning in T.SCAM_TYPES.items():
        kinds.append([k, meaning])
    kinds.column_dimensions["A"].width, kinds.column_dimensions["B"].width = 28, 90

    ws = wb.create_sheet("Label here")
    ws.append(["no", "message", "your answer", "main kind (scams only)", "what made you hesitate"])
    for n, m in rows:
        ws.append([n, m["text"], None, None, None])
    for c, width in zip("ABCDE", (6, 100, 16, 28, 44)):
        ws.column_dimensions[c].width = width
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0B132B")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        row[1].data_type = "s"
    last = len(rows) + 1
    answer = DataValidation(type="list", formula1='"' + ",".join(LABELS) + '"', allow_blank=True)
    kind = DataValidation(type="list", formula1=f"Kinds!$A$2:$A${len(T.SCAM_TYPES) + 1}", allow_blank=True)
    ws.add_data_validation(answer)
    ws.add_data_validation(kind)
    answer.add(f"C2:C{last}")
    kind.add(f"D2:D{last}")
    ws.freeze_panes = "C2"
    wb.active = 2
    out = folder / f"labels_{version}_{name}.xlsx"
    wb.save(out)
    return out


def read_sheet(path: Path) -> dict:
    from openpyxl import load_workbook
    out = {}
    for row in load_workbook(path, read_only=True)["Label here"].iter_rows(min_row=2, max_col=4, values_only=True):
        if row[0] is None:
            continue
        if row[2] is not None and row[2] not in LABELS:
            raise RuntimeError(f"{path.name}: message {row[0]} has an unknown answer {row[2]!r}")
        out[int(row[0])] = (row[2], row[3])
    return out


def score(root: Path, version: str) -> dict:
    folder = root / "_work" / "annotation"
    with open(folder / f"key_{version}.csv", encoding="utf-8", newline="") as f:
        key = {int(r["no"]): r for r in csv.DictReader(f)}
    sheets = {p.stem.rsplit("_", 1)[1]: read_sheet(p) for p in sorted(folder.glob(f"labels_{version}_*.xlsx"))}
    if not sheets:
        raise RuntimeError(f"no labels_{version}_*.xlsx in {folder}")
    for name, got in sheets.items():
        empty = [n for n in key if not got.get(n, (None,))[0]]
        if empty:
            raise RuntimeError(f"sheet {name} is not finished: {len(empty)} message(s) without an answer, first {sorted(empty)[:10]}")

    def compare(a, b):
        pairs = [(a[n], b[n]) for n in key if a[n] and b[n]]
        return {"messages_compared": len(pairs), "agreement": round(sum(x == y for x, y in pairs) / len(pairs), 3) if pairs else None,
                "kappa": kappa(pairs)}

    ours = {n: k["label"] for n, k in key.items()}
    labels = {name: {n: LABELS[got[n][0]] for n in key} for name, got in sheets.items()}
    res = {"version": version, "messages": len(key), "annotators": {}, "between_annotators": {}}
    for name, lab in labels.items():
        typed = [n for n in key if lab[n] == ours[n] == "scam" and sheets[name][n][1]]
        res["annotators"][name] = {"against_dataset": compare(lab, ours), "cannot_tell": sum(v is None for v in lab.values()),
                                   "kind_in_dataset_kinds": round(sum(sheets[name][n][1] in key[n]["scam_types"].split("|") for n in typed) / len(typed), 3) if typed else None}
    names = list(labels)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            res["between_annotators"][f"{a}-{b}"] = compare(labels[a], labels[b])
    out = root / "annotations"
    out.mkdir(exist_ok=True)
    (out / f"agreement_{version}.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    with open(folder / f"disagreements_{version}.csv", "w", newline="", encoding="utf-8-sig") as f:  # to settle one by one
        w = csv.writer(f)
        w.writerow(["no", "id", "dataset", *names])
        w.writerows([n, key[n]["id"], ours[n], *(sheets[x][n][0] for x in names)] for n in key if any(labels[x][n] != ours[n] for x in names))
    return res
