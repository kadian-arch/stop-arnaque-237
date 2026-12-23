"""python -m pipeline build [--version v1.0] [--no-screens]
python -m pipeline test
python -m pipeline pull     (form submissions straight from Tally; needs TALLY_API_KEY in .env)
python -m pipeline taxonomy (rewrite TAXONOMY.md from the code)
python -m pipeline publish v1.0  (copy a checked release into data/, the folder that is committed)
python -m pipeline huggingface v1.0  (dataset card + train/test files in release/hf/ for Hugging Face)
python -m pipeline annotate-sheet v2.0 --name A  (blank sheet for blind second labels)
python -m pipeline annotate-score v2.0  (agreement between the filled sheets and the dataset)"""
import argparse
import json
import sys
import unittest
from pathlib import Path


def main():
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="raw/ -> release/<version>/")
    b.add_argument("--version", default="dev")
    b.add_argument("--no-screens", action="store_true", help="skip screenshot download + OCR")
    sub.add_parser("test", help="run the test suite")
    sub.add_parser("pull", help="download all form submissions from the Tally API")
    sub.add_parser("taxonomy", help="rewrite TAXONOMY.md from taxonomy.py and schema.py")
    pb = sub.add_parser("publish", help="copy release/<version>/ into data/ for committing")
    pb.add_argument("version")
    hb = sub.add_parser("huggingface", help="release/<version>/ -> release/hf/ (dataset card + train/test files)")
    hb.add_argument("version")
    hb.add_argument("--repo-id", default="kadian-arch/stop-arnaque-237", help="the Hugging Face dataset id, owner/name")
    an = sub.add_parser("annotate-sheet", help="blank workbook for blind second labels")
    an.add_argument("version")
    an.add_argument("--name", required=True, help="short name of the person, used in the file name only")
    sub.add_parser("annotate-score", help="agreement of the filled sheets -> annotations/").add_argument("version")
    a = p.parse_args()

    if a.cmd == "test":
        import os
        os.environ.setdefault("STOPARNAQUE_ALLOW_NEW_KEY", "1")  # a fresh clone has no key; tests may make a throwaway one
        root = Path(__file__).resolve().parent.parent
        suite = unittest.defaultTestLoader.discover(str(root / "pipeline" / "tests"), top_level_dir=str(root))
        sys.exit(0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1)

    if a.cmd == "pull":
        from .pull_tally import pull
        pull(Path(__file__).resolve().parent.parent)
        return

    if a.cmd == "huggingface":
        from .hf import build_hf
        print(build_hf(Path(__file__).resolve().parent.parent, a.version, a.repo_id))
        return

    if a.cmd.startswith("annotate"):
        from .annotate import make_sheet, score
        root = Path(__file__).resolve().parent.parent
        print(make_sheet(root, a.version, a.name) if a.cmd == "annotate-sheet" else json.dumps(score(root, a.version), indent=2))
        return

    if a.cmd == "publish":
        from .build import publish
        print(publish(a.version))
        return

    if a.cmd == "taxonomy":
        from .docs import write_taxonomy
        print(write_taxonomy(Path(__file__).resolve().parent.parent))
        return

    from .build import build
    res = build(a.version, with_screens=not a.no_screens)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
