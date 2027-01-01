"""Files of contributed cases: every example of the instructions for an AI passes, and each fault is named."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from testset_tools import cases  # noqa: E402

HEADER = {"format": "testset-cases/1", "program": "none", "ai": "none"}
GOOD = {"doi": "10.99999/x.1", "licence": "unknown", "page": 3, "kind": "reference", "read_from": "page image", "answer": {"label": "4", "text": "Voss T. A drop. 2012."}}


def check(*lines):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "cases.jsonl"
        path.write_text("\n".join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
        return cases.check(path)[0]


class Cases(unittest.TestCase):
    def names(self, word, *lines):
        found = check(*lines)
        self.assertEqual(len(found), 1, found)
        self.assertIn(word, found[0])

    def test_every_example_of_the_instructions_passes(self):
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        lines = [x for block in re.findall(r"```\n(\{.*?)\n```", text, re.S) for x in block.splitlines()]
        self.assertGreaterEqual(len(lines), 8)
        self.assertEqual(check(*lines), [])
        for kind, answer in re.findall(r"^\| `([a-z-]+)` \| `(\{.*?\})`", text, re.M):
            self.assertEqual(check(HEADER, {**GOOD, "kind": kind, "answer": json.loads(answer)}), [], kind)

    def test_a_doi_alone_is_enough(self):
        self.assertEqual(check(HEADER, {"doi": "10.99999/x.1"}), [])
        self.assertEqual(check(HEADER, {"url": "https://www.example.org/a.pdf"}), [])
        self.names("no paper", HEADER, {"why": "hard"})

    def test_form(self):
        self.names("first line must be the header", GOOD)
        self.names("not JSON", HEADER, GOOD, "{'doi': 1}")
        self.names("no case", HEADER)
        self.names("same case as line 2", HEADER, GOOD, GOOD)
        self.names("at most 20", HEADER, *({**GOOD, "page": n + 1} for n in range(21)))
        self.names("'colour' is not known", HEADER, {**GOOD, "colour": "red"})

    def test_an_open_licence_needs_its_words(self):
        self.names("licence_line", HEADER, {**GOOD, "licence": "CC-BY-4.0"})
        self.assertEqual(check(HEADER, {**GOOD, "licence": "CC-BY-4.0", "licence_line": "CC BY 4.0"}), [])

    def test_nothing_private_and_nothing_long(self):
        self.names("e-mail", HEADER, {**GOOD, "why": "write to vale@example.org"})
        for path in ("C:\\papers\\a.pdf", "/home/vale/a.pdf", "file:///a.pdf"):
            self.names("path", HEADER, {**GOOD, "why": "see " + path})
        self.names("at most 1000", HEADER, {**GOOD, "answer": {"text": "a" * 1001}})
        self.assertEqual(check(HEADER, {**GOOD, "answer": {"text": "Vale M. https://www.example.org/home/a 2001"}}), [])

    def test_answers(self):
        self.names("needs `points_to`", HEADER, {**GOOD, "kind": "citation", "answer": {"text": "[2]"}})
        self.names("without `page`", HEADER, {k: v for k, v in GOOD.items() if k != "page"})
        self.names("looked at as an image", HEADER, {**GOOD, "read_from": "text of the file"})
        self.names("stands alone", HEADER, {**GOOD, "answer": {"cannot_tell": "blurred", "text": "x"}})
        self.names("does not stand in its `text`", HEADER, {**GOOD, "answer": {"text": "Voss 2012", "doi": "10.99999/other"}})
        self.assertEqual(check(HEADER, {**GOOD, "answer": {"cannot_tell": "the print is blurred"}}), [])
        two = {"text": "(a) X, doi:10.99999/a; (b) Y, doi:10.99999/b.", "doi": ["10.99999/a", "10.99999/b"]}
        self.assertEqual(check(HEADER, {**GOOD, "answer": two}), [])
        self.names("does not stand in its `text`", HEADER, {**GOOD, "answer": {**two, "doi": ["10.99999/a", "10.99999/c"]}})

    def test_command(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "c.jsonl"
            path.write_text(json.dumps(HEADER) + "\n" + json.dumps(GOOD) + "\n", encoding="utf-8")
            run = subprocess.run([sys.executable, str(ROOT / "testset.py"), "check", "--cases", str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual((run.returncode, run.stdout.strip()), (0, "1 cases, no problem found"))


if __name__ == "__main__":
    unittest.main()
