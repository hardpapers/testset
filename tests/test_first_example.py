"""The smallest file on the page "Score" is the first thing a developer copies: our own check must accept it."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class FirstExample(unittest.TestCase):
    def test_is_accepted_with_the_answers_of_today(self):
        run = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "testset.py"), "check", "--output", str(ROOT / "examples/minimal/headings-only.jsonl"),
                              "--answers", str(ROOT / "data/answers.jsonl")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
