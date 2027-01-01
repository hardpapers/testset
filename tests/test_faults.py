"""The list of faults speaks only about what the program does."""
import copy
import unittest
from pathlib import Path

from testset_tools import baselines, files, score

ROOT = Path(__file__).resolve().parent.parent
ANSWERS = files.only_group(files.make_answers(files.read_lines(ROOT / "examples/invented/answers.jsonl")), "drawn")
KEYS = {"references": ("refs", "marks"), "captions": ("captions",), "outline": ("outline",)}


def rows(answers, out, accept=("validated",)):
    return {f[1] for f in score.score(answers, out, accept).faults}


class Faults(unittest.TestCase):
    def test_no_fault_in_a_part_that_is_not_run(self):
        for said in ("no such feature", "exists, not run"):
            out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
            out.header["features"] = {k: "run" if k == "outline" else said for k in out.header["features"]}
            for p in out.papers.values():
                for k in [k for k in p if k not in ("paper", "status", "outline")]:
                    del p[k]
                p["outline"] = p.get("outline", [])[:1]  # so that something is missed in the part that is run
            self.assertEqual(rows(ANSWERS, out), {"outline"}, said)

    def test_the_same_parts_left_empty_but_run_are_faults(self):
        out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
        for p in out.papers.values():
            p["refs"], p["captions"] = [], []
        self.assertLessEqual({"references", "captions"}, rows(ANSWERS, out))

    def test_the_first_example_of_the_website(self):
        real = files.read_answers(ROOT / "data/answers.jsonl")
        out = files.read_output(ROOT / "examples/minimal/headings-only.jsonl")
        self.assertEqual(rows(real, out, score.DRAFTS), {"outline"})


if __name__ == "__main__":
    unittest.main()
