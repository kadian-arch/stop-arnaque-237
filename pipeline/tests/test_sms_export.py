import json
import tempfile
import unittest
from pathlib import Path

from pipeline.genuine import build_genuine
from pipeline.sms_export import doubtful, run, sort_messages


def msg(text, sender="MobileMoney", group="company", month="2026-11"):
    return {"group": group, "sender": sender, "month": month, "text": text}


class SmsExport(unittest.TestCase):
    def test_a_company_message_is_genuine_and_an_ordinary_number_waits_for_a_person(self):
        g, r = sort_messages([msg("You have received 2200 XAF from JOHN TEST (237670000001)."), msg("You won 500000 FCFA, call me now", "237670000002", "person")])
        self.assertEqual((len(g), len(r)), (1, 1))

    def test_a_faked_company_name_does_not_pass_as_genuine(self):
        for t in ("Your account is blocked. Call 670000003 to open it.", "Envoyez votre code PIN pour recevoir votre gain de 100000 FCFA."):
            self.assertTrue(doubtful(t), t)
        for t in ("MTN will never ask you to send your PIN code to anyone.", "Your bundle of 1 GB is active until tomorrow."):
            self.assertFalse(doubtful(t), t)

    def test_repeats_and_bad_months_are_dropped(self):
        g, _ = sort_messages([msg("Your bundle of 1 GB is active."), msg("Your bundle of 1 GB is  active.", month="yesterday")])
        self.assertEqual(len(g), 1)
        g, _ = sort_messages([msg("Your bundle of 1 GB is active.", month="2026-11-04 10:22")])
        self.assertIsNone(g[0]["month"])

    def test_the_built_record_carries_no_identity(self):
        root = Path(tempfile.mkdtemp())
        f = root / "picked.json"
        f.write_text(json.dumps({"format": "sms-picked-1", "messages": [msg("You have transferred 2200 XAF to JOHN DOE TEST (237670000001) from your mobile money account 91234567.")]}), encoding="utf-8")
        self.assertEqual(run(f, "a1", root), {"genuine": 1, "wordings": 1, "to_review": 0})
        row, = build_genuine(root, [])
        for s in ("JOHN", "670000001", "91234567"):
            self.assertNotIn(s, json.dumps(row))
        self.assertEqual((row["month"], row["operator"]), ("2026-11", "mtn"))

    def test_another_file_is_refused(self):
        f = Path(tempfile.mkdtemp()) / "x.json"
        f.write_text("{}", encoding="utf-8")
        with self.assertRaises(SystemExit):
            run(f, "a1")


if __name__ == "__main__":
    unittest.main()
