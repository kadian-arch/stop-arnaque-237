"""Hand-written intake files, blind labelling and checksums."""
import json
import tempfile
import unittest
from pathlib import Path

from pipeline.annotate import kappa, make_sheet, sample, score
from pipeline.anonymize import anonymize_text
from pipeline.build import check_checksums, victim_receipt, write_checksums
from pipeline.genuine import build_genuine
from pipeline.intake import build_direct, build_examples


def write(root, name, rows):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class Intake(unittest.TestCase):
    def setUp(self):
        self.raw = Path(tempfile.mkdtemp())

    def test_multi_line_message_and_notice(self):
        write(self.raw, "genuine/a.jsonl", [
            {"sender": "MTN", "operator": "mtn", "line_type": "consumer", "month": "2026-11", "text": "Hi DOE! Two lines\nCall 670000001"},
            {"source": "public_notice", "source_url": "https://example.org/n", "operator": "company", "kind": "official_notice", "channel": "social_media", "text": "This recruitment is false."}])
        a, b = build_genuine(self.raw, [])
        self.assertIn("\n", a["message_text"])
        self.assertNotIn("670000001", a["message_text"])
        self.assertEqual((a["source"], a["channel"], a["month"]), ("contributed", "sms", "2026-11"))
        self.assertEqual((b["source"], b["message_kind"], b["sender_shown"]), ("public_notice", "official_notice", None))

    def test_direct_message_keeps_product_names(self):
        write(self.raw, "direct/a.jsonl", [{"key": "x", "channel": "social_media", "scam_types": ["investment_ponzi_crypto"], "message_text": "Technologie de Robot Cove, call 670000001"}])
        r = build_direct(self.raw, {}, lambda p, k: f"{p}-{k}", lambda t: None)[0]
        self.assertIn("Robot Cove", r["message_text"])
        self.assertNotIn("670000001", r["message_text"])
        self.assertEqual(r["source"], "direct")

    def test_bad_line_names_the_file(self):
        (self.raw / "examples").mkdir()
        (self.raw / "examples" / "bad.jsonl").write_text("{nope\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "bad.jsonl line 1"):
            build_examples(self.raw)

    def test_name_in_operator_offer(self):
        self.assertEqual(anonymize_text("1Go Alexis! if you download and log into the New MoMoApp.", cue_names=False),
                         "1Go [NAME]! if you download and log into the New MoMoApp.")

    def test_sentence_end_is_not_a_link(self):
        self.assertIn("2000F.Top 17", anonymize_text("gagne 750F-2000F.Top 17/semaine"))
        self.assertIn("win[.]top", anonymize_text("go to win.top now"))

    def test_receipt_is_not_a_scam_message(self):
        self.assertTrue(victim_receipt("You have transferred 650 XAF to [NAME]. Your new balance: 0 XAF"))
        self.assertFalse(victim_receipt("You have received 650 XAF from [NAME]. Your new balance: 650 XAF"))


class Checksums(unittest.TestCase):
    def test_changed_file_is_found(self):
        d = Path(tempfile.mkdtemp())
        (d / "details").mkdir()
        (d / "details" / "a.csv").write_text("1", encoding="utf-8")
        write_checksums(d)
        self.assertEqual(check_checksums(d), [])
        (d / "details" / "a.csv").write_text("2", encoding="utf-8")
        self.assertEqual(check_checksums(d), ["details/a.csv"])


class Annotation(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.rows = [{"id": f"{lab}{n}", "text": f"{lab} text {n}", "label": lab, "scam_types": ["fake_job"] if lab == "scam" else [],
                      "text_type": "verbatim", "wording_group": f"{lab}{n}"} for lab in ("scam", "not_scam") for n in range(5)]
        self.rows.append({**self.rows[0], "id": "ex", "text_type": "example", "wording_group": "ex"})
        write(self.root, "release/v9.0/messages.jsonl", self.rows)

    def fill(self, path, answers):
        from openpyxl import load_workbook
        wb = load_workbook(path)
        ws = wb["Label here"]
        for row in ws.iter_rows(min_row=2):
            row[2].value = answers(row[1].value)
            row[3].value = "fake_job" if row[2].value == "Scam" else None
        wb.save(path)

    def test_kappa(self):
        self.assertEqual(kappa([("a", "a"), ("b", "b")]), 1.0)
        self.assertEqual(kappa([("a", "a"), ("a", "b"), ("b", "a"), ("b", "b")]), 0.0)

    def test_sample_has_no_examples(self):
        self.assertNotIn("ex", {m["id"] for m in sample(self.rows)})

    def test_sheet_hides_the_answer_and_scores(self):
        from openpyxl import load_workbook
        truth = lambda t: "Not a scam" if t.startswith("not_scam") else "Scam"
        a, b = make_sheet(self.root, "v9.0", "A"), make_sheet(self.root, "v9.0", "B")
        header = [c.value for c in load_workbook(a)["Label here"][1]]
        self.assertNotIn("id", header)
        with self.assertRaisesRegex(RuntimeError, "not finished"):
            score(self.root, "v9.0")
        self.fill(a, truth)
        self.fill(b, lambda t: "Scam" if t == "not_scam text 0" else truth(t))
        r = score(self.root, "v9.0")
        self.assertEqual(r["annotators"]["A"]["against_dataset"]["kappa"], 1.0)
        self.assertEqual(r["between_annotators"]["A-B"]["agreement"], 0.9)
        self.assertEqual(r["annotators"]["A"]["kind_in_dataset_kinds"], 1.0)


if __name__ == "__main__":
    unittest.main()
