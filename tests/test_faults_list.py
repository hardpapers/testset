"""faults.json: its lines add up to the figures of the card, and each can be found on the page."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_forms import output  # noqa: E402
from test_front import ORLO, TRIAL, VALE  # noqa: E402
from test_review import edition  # noqa: E402

from testset_tools import card, faults, front, score  # noqa: E402

OTHER = "DANE P. Rain on the roofs of Southport[J]. Journal of Invented Rivers, 2011, 8: 77-90"


def both(answers, out):
    results = {"A": score.score(answers, out, TRIAL)}
    return card.make(answers, results, {"A": out}, {}, {}, TRIAL), faults.make(answers, results, {"A": out}, {})


class FaultsList(unittest.TestCase):
    def adds_up(self, made, listed, parts=("references", "reference_numbers", "citations", "outline", "links", "part_links")):
        lines, seen = dict(front.table(next(g for g in made["groups"] if g.get("rows")))), 0
        for words, part in front.PART_OF.items():
            cell = lines[words]["All"]
            if part not in parts or "of" not in cell:
                continue
            mine = [x for x in listed["faults"] if x["part"] == part]
            if part != "reference_numbers":  # a wrong number is a number that is not right too
                self.assertEqual(sum(x["group"] == "missed" for x in mine), cell["of"] - cell["n"], words)
            else:
                self.assertEqual(len(mine), cell["of"] - cell["n"], words)
            self.assertEqual(sum(x["group"] == "wrong" for x in mine), cell["wrong"], words)
            seen += 1
        return seen

    def test_invented(self):
        answers = edition(dict(type="complete", of="ref"), dict(type="ref", text=VALE), dict(type="ref", text=ORLO))

        def change(p):
            p["refs"], p["links"] = [{"id": "r1", "page": 1, "text": VALE}, {"id": "r2", "page": 1, "text": OTHER + " a@b.example"}], []
        made, listed = both(answers, output(change, answers))
        self.assertTrue(self.adds_up(made, listed, ("references",)))
        missed, = [x for x in listed["faults"] if x["group"] == "missed"]
        self.assertEqual((missed["printed"], missed["page"]), (ORLO, 1))
        self.assertNotIn("gave", missed)
        wrong, = [x for x in listed["faults"] if x["group"] == "wrong"]
        self.assertEqual((wrong["gave"], wrong["gave_page"], "answer" in wrong), (OTHER + " [e-mail]", 1, False))

    def test_the_second_half_of_a_citation(self):
        """"Vale" and "2009" linked apart: the second is one link too many, and it is said that its target is right. Not so if it leads elsewhere."""
        ref = lambda n: f"exa001-ref-{n:04}"
        items = {"citation": [{"id": "c1", "type": "citation", "page": 1, "text": "Vale et al. 2009", "to": [ref(1)]}, {"id": "c2", "type": "citation", "page": 1, "text": "Orlo 2009", "to": [ref(2)]}]}
        by_id = {ref(1): {"text": VALE}, ref(2): {"text": ORLO}}
        refs = {"r1": {"text": VALE}, "r2": {"text": ORLO}, "r3": {"text": OTHER}}
        for text, to, near in (("2009", "r1", ("c1", True)), ("2009", "r2", ("c2", True)), ("2009", "r3", (None, False)), ("et al. 2009", "r2", ("c1", False)), ("Dane", "r1", (None, False))):
            self.assertEqual(faults._near({"page": 1, "text": text, "to": [to]}, "citations", items, by_id, refs), near, (text, to))

    def test_kept_results(self):
        at = ROOT / "data" / "cards"
        for r in [json.loads(x) for x in (at / "runs.jsonl").read_text(encoding="utf-8").splitlines()] if (at / "runs.jsonl").exists() else []:
            folder = next(d for d in at.iterdir() if d.is_dir() and (d / f"{r['version']}.json").exists() and json.loads((d / f"{r['version']}.json").read_text(encoding="utf-8"))["program"] == r["tool"])
            read = lambda end: json.loads((folder / (r["version"] + end)).read_text(encoding="utf-8"))
            self.assertGreaterEqual(self.adds_up(read(".json"), read(".faults.json")), 1, r)
            answers = {x["id"]: x for x in map(json.loads, (ROOT / "data" / "answers.jsonl").read_text(encoding="utf-8").splitlines()) if "id" in x}
            for x in read(".faults.json")["faults"]:
                self.assertTrue(x["page"] or x["group"] == "wrong", x)  # a program need not say on which page an entry stands
                self.assertTrue(x.get("printed") or x.get("gave"), x)
                for k in ("answer", "near"):
                    self.assertTrue(k not in x or x[k] in answers, x)


if __name__ == "__main__":
    unittest.main()
