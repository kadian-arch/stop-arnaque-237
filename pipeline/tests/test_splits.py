"""Near-duplicate groups, the split rules and version history."""
import unittest

from pipeline.splits import assign, changes, group

JOB = "La societe Carrefour Market lance une campagne de recrutement a courte duree. Envoyez votre dossier avant vendredi."
OTHER = "Vous avez gagne un bon d'achat. Appelez ce numero pour retirer votre lot avant ce soir."


def msg(i, text, origin="report"):
    return {"id": i, "text": text, "origin": origin}


class Groups(unittest.TestCase):
    def test_small_edit_is_the_same_group(self):
        g = group([JOB, JOB.replace("vendredi", "samedi"), OTHER])
        self.assertEqual(g[0], g[1])
        self.assertNotEqual(g[0], g[2])

    def test_shortened_quote_is_the_same_group(self):
        g = group([JOB, JOB[:75]])
        self.assertEqual(g[0], g[1])

    def test_amounts_and_masks_do_not_matter(self):
        g = group(["You have received 500 XAF from [NAME] ([PHONE:676-abcdef])", "You have received 92,000 XAF from [NAME] ([PHONE:651-ghjkmn])"])
        self.assertEqual(g[0], g[1])


class Split(unittest.TestCase):
    def test_group_never_straddles_and_old_split_is_kept(self):
        for old in ("train", "test"):
            rows = assign([msg("a", JOB), msg("b", JOB.replace("vendredi", "samedi")), msg("c", OTHER)], "v2.0", {"v1.0": {"a": old}})
            self.assertEqual([rows[0]["split"], rows[1]["split"]], [old, old])
            self.assertEqual([r["added_in"] for r in rows], ["v1.0", "v2.0", "v2.0"])

    def test_group_that_straddled_before_moves_to_train(self):
        rows = assign([msg("a", JOB), msg("b", JOB[:80])], "v2.0", {"v1.0": {"a": "test", "b": "train"}})
        self.assertEqual({r["split"] for r in rows}, {"train"})

    def test_examples_are_never_tested_on(self):
        for n in range(40):
            rows = assign([msg("e", f"Exemple numero {'x' * n}", "example")], "v2.0", {})
            self.assertEqual(rows[0]["split"], "train")

    def test_changes(self):
        past = {"v1.0": {"a": "test", "gone": "train"}}
        rows = assign([msg("a", JOB), msg("c", OTHER)], "v2.0", past)
        c = changes(rows, past)
        self.assertEqual((c["added"], c["removed"], c["split_changed"]), (["c"], ["gone"], []))


if __name__ == "__main__":
    unittest.main()
