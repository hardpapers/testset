"""An output made with an earlier edition: refused, unless that is said openly; then the card says it too."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from testset_tools import files  # noqa: E402


def score(to, *more):
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "testset.py"), "score", "--answers", str(ROOT / "data" / "answers.jsonl"), "--count-drafts", *more, "--to", str(to)], capture_output=True, text=True, encoding="utf-8")


class EarlierEdition(unittest.TestCase):
    def test_only_when_it_is_said(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "out.jsonl")
            made = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "testset.py"), "baseline", "nothing", "--run", "A", "--answers", str(ROOT / "data" / "answers.jsonl"), "--to", str(out)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(made.returncode, 0, made.stderr + made.stdout)
            head, rest = out.read_text(encoding="utf-8").split("\n", 1)
            out.write_text(json.dumps({**json.loads(head), "edition": "0.3"}) + "\n" + rest, encoding="utf-8")
            for more in ([], ["--output-edition", "0.2"]):
                self.assertNotEqual(score(Path(d, "no"), *more, str(out)).returncode, 0)
            self.assertFalse(Path(d, "no").exists())
            done = score(Path(d, "yes"), "--output-edition", "0.3", str(out))
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertEqual(json.loads(Path(d, "yes", "card.json").read_text(encoding="utf-8"))["output_edition"], "0.3")
            self.assertIn("the output was made with data 0.3", Path(d, "yes", "card.md").read_text(encoding="utf-8"))

    def test_every_pdf_must_be_the_same_file(self):
        answers = files.make_answers(files.read_lines(ROOT / "data" / "answers.jsonl"))
        known = json.loads((ROOT / "data" / "editions.json").read_text(encoding="utf-8"))
        now = {pid: p.info["sha256"] for pid, p in answers.papers.items()}
        self.assertEqual(known["editions"][answers.header["edition"]], now, "data/editions.json is not up to date")
        self.assertEqual(files.other_papers(answers, "0.3", known), [])
        other = {"editions": {"x": {**now, "exa002": "0" * 64}}}
        self.assertEqual(files.other_papers(answers, "x", other), ["exa002: its PDF is another file than in edition 'x'; run the program again"])
        self.assertEqual(files.other_papers(answers, "0.2", known), ["exa005: this paper is not in edition '0.2'; run the program again"])
        self.assertEqual(len(files.other_papers(answers, "9", known)), 1)
        self.assertEqual(len(files.other_papers(answers, "0.3", None)), 1)


if __name__ == "__main__":
    unittest.main()
