"""Second language, fuller form, unknown links and unexplained signs. Rules: docs/definitions/affiliations.md."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_review import edition  # noqa: E402

from testset_tools import baselines, compare, files, score  # noqa: E402

A1, A2 = "p001-aff-0001", "p001-aff-0002"
TWO = edition(
    dict(type="complete", of="author"), dict(type="complete", of="affiliation"),
    dict(type="affiliation", mark="1", text="河流大学桥梁学院，北城 100000", parts={"institutions": ["河流大学"], "city": "北城"},
         also=[{"language": "en", "page": 9, "mark": "1", "text": "School of Bridges, River University, Northtown 100000", "parts": {"institutions": ["River University"], "city": "Northtown"}}]),
    dict(type="affiliation", mark="2", text="雨水研究所，南城 200000", also=[{"language": "en", "page": 9, "mark": "2", "text": "Rain Institute, Southport 200000"}]),
    dict(type="author", name={"family": "河", "given": "一"}, marks="1,*", to=[A1], corresponding=True, also=[{"language": "en", "page": 9, "name": {"family": "He", "given": "Yi"}}]),
    dict(type="author", name={"family": "桥", "given": "二"}, marks="1,2", to=[A1, A2], also=[{"language": "en", "page": 9, "name": {"family": "Qiao", "given": "Er"}}]))


def output(change=lambda p: None, answers=TWO):
    out = copy.deepcopy(baselines.perfect(answers, "A"))
    change(out.papers["p001"])
    return out


def english(p):
    p["affiliations"] = [{"id": "e1", "mark": "1", "page": 9, "text": "School of Bridges, River University, Northtown 100000", "parts": {"institutions": ["River University"], "city": "Northtown"}},
                         {"id": "e2", "mark": "2", "page": 9, "text": "Rain Institute, Southport 200000"}]
    p["metadata"]["authors"] = [{"family": "He", "given": "Yi", "affiliations": ["e1"], "corresponding": True}, {"family": "Qiao", "given": "Er", "affiliations": ["e1", "e2"]}]


def both(p):
    first = copy.deepcopy(p)
    english(p)
    p["affiliations"] = first["affiliations"] + p["affiliations"]
    p["metadata"]["authors"] = first["metadata"]["authors"] + p["metadata"]["authors"]


class TwoLanguages(unittest.TestCase):
    def test_the_file_is_in_order(self):
        def problems(change=lambda items: None):
            items = [copy.deepcopy(x) for kind in TWO.papers["p001"].items.values() for x in kind if x["type"] in ("author", "affiliation")]
            change(items)
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "answers.jsonl"
                path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
                form = files.check_lines(path, "answers")
            head = [{"type": "header", "groups": [{"id": "g", "kind": "drawn", "shared": True}]},
                    {"type": "paper", "id": "p001", "group": "g", "level": 1, "pages": 30, "licence": "invented"}]
            return [str(x) for x in (form if isinstance(form, list) else form[1])] + files.problems_in_answers(head + items)

        def author(items):
            return next(x for x in items if x["type"] == "author")
        self.assertEqual(problems(), [])
        self.assertTrue(any("beyond" in x for x in problems(lambda i: author(i)["also"][0].update(page=31))))
        self.assertTrue(any("unknown" in x for x in problems(lambda i: author(i).update(link="unknown"))))
        self.assertTrue(problems(lambda i: author(i).update(corresponding="maybe")))
        self.assertTrue(problems(lambda i: author(i)["also"][0].pop("name")))

    def test_one_language_or_both(self):
        first = score.score(TWO, output()).total()
        self.assertEqual((first["authors.right"], first["joined.right"], first["corresponding.right"], first["affiliations.text"]), (2, 3, 1, 2))
        aside = {"affiliations.shown", "affiliations.aside"}
        for change in (english, both):
            c = score.score(TWO, output(change)).total()
            self.assertEqual({k: v for k, v in c.items() if k not in aside and v}, {k: v for k, v in first.items() if k not in aside and v}, change.__name__)

    def test_the_same_language_twice_is_wrong(self):
        c = score.score(TWO, output(lambda p: p["metadata"]["authors"].append(dict(p["metadata"]["authors"][0])))).total()
        self.assertEqual((c["authors.right"], c["authors.wrong"]), (2, 1))

    def test_a_language_that_is_lost_is_named_by_compare(self):
        old, new = (score.score(TWO, output(x)).items for x in (both, english))
        lost = {row for (_, row, item), v in old.items() if v == "right" and new[_, row, item] != "right"}
        self.assertEqual(lost, {"author, form 1", "affiliation, form 1"})


class Rest(unittest.TestCase):
    def test_fuller_form(self):
        a = edition(dict(type="complete", of="affiliation"), dict(type="complete", of="author"),
                    dict(type="affiliation", text="Invented University", also=[{"page": 1, "text": "Department of Rivers, Invented University, 12 Mill Street, Northtown"}]),
                    dict(type="author", name={"family": "Vale", "given": "Mira"}, to=[A1]))
        for text in ("Invented University", "Department of Rivers, Invented University, 12 Mill Street, Northtown"):
            c = score.score(a, output(lambda p: p["affiliations"][0].update(text=text), a)).total()
            self.assertEqual((c["affiliations.right"], c["affiliations.text"], c["joined.right"], c["affiliations.wrong"]), (1, 1, 1, 0), text)

    def test_unknown_link(self):
        items = [dict(type="affiliation", text="Invented University, Northtown"), dict(type="affiliation", text="Rain Institute, Southport"),
                 dict(type="author", name={"family": "Vale", "given": "Mira"}, to=[])]
        guess = lambda p: p["metadata"]["authors"][0].update(affiliations=[A1])  # noqa: E731
        a = edition(*items)
        self.assertEqual(score.score(a, output(guess, a)).total()["joined.wrong"], 1)
        items[2]["link"] = "unknown"
        a = edition(*items)
        self.assertEqual(score.score(a, output(guess, a)).total()["joined.wrong"], 0)

    def test_star_that_nothing_explains(self):
        a = edition(dict(type="author", name={"family": "Vale", "given": "Mira"}, marks="*", to=[], corresponding="unknown"))
        for said in (True, False):
            c = score.score(a, output(lambda p: p["metadata"]["authors"][0].update(corresponding=said), a)).total()
            self.assertEqual([c["corresponding." + x] for x in ("required", "right", "wrong")], [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
