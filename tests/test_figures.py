"""Figures and the place of tables: what errors cost, what the check refuses, and what readings do to them."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "community")]

import build_page  # noqa: E402
from testset_tools import baselines, card, challenge, files, more, reading, score  # noqa: E402

LINES = files.read_lines(ROOT / "examples/invented/answers.jsonl")
ANSWERS = files.only_group(files.make_answers(LINES), "drawn")


class Costs(unittest.TestCase):
    def setUp(self):
        self.out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
        self.p = self.out.papers["p001"]
        self.before = score.score(ANSWERS, self.out).total()

    def moved(self):
        after = score.score(ANSWERS, self.out).total()
        return {k: after[k] - self.before[k] for k in sorted({*after, *self.before}) if after[k] != self.before[k]}

    def test_perfect(self):
        c = self.before
        self.assertEqual([c["figures." + x] for x in ("required", "right", "close", "numbered", "number", "wrong")], [2, 2, 2, 2, 2, 0])
        self.assertEqual((c["tables.placed"], c["tables.place"]), (1, 1))

    def test_frame_with_the_caption_still_found_but_not_close(self):
        x1, y1, x2, y2 = self.p["figures"][0]["box"]
        self.p["figures"][0]["box"] = [x1, y1 - 120, x2, y2]  # 240 of 360
        self.assertEqual(self.moved(), {"figures.close": -1})

    def test_whole_page_is_no_frame_and_one_error(self):
        self.p["figures"][0]["box"] = [0, 0, 600, 800]
        self.assertEqual(self.moved(), {"figures.right": -1, "figures.close": -1, "figures.numbered": -1, "figures.number": -1})

    def test_panels_given_one_by_one(self):
        x1, y1, x2, y2 = self.p["figures"][0]["box"]
        third = (x2 - x1) / 3
        self.p["figures"][:1] = [{"page": 2, "box": [x1 + n * third, y1, x1 + (n + 1) * third, y2]} for n in range(3)]
        got = self.moved()
        self.assertEqual((got["figures.right"], got["figures.wrong"]), (-1, 3))

    def test_wrong_number(self):
        self.p["figures"][0]["label"] = "2"
        self.assertEqual(self.moved(), {"figures.number": -1})

    def test_number_of_the_caption_it_names(self):
        del self.p["figures"][0]["label"]
        self.p["figures"][0]["caption"] = "p001-cap-0001"
        self.assertEqual(self.moved(), {})

    def test_second_page_of_a_figure_costs_nothing(self):
        self.p["figures"].append({"page": 4, "box": [80, 500, 520, 700]})
        self.assertEqual(self.moved(), {"figures.shown": 1, "figures.aside": 1})
        del self.p["figures"][1]
        self.assertEqual(self.moved(), {"figures.number": -1}, "either page finds it; no number was given")

    def test_logo(self):
        self.p["figures"].append({"page": 1, "box": [10, 700, 60, 750]})
        self.assertEqual(self.moved(), {"figures.shown": 1, "figures.wrong": 1})

    def test_table_found_by_its_frame_alone(self):
        self.p["tables"] = [{"page": 3, "box": self.p["tables"][0]["box"]}]
        self.assertNotIn("tables.right", self.moved())
        self.out.header["features"]["table_cells"] = "no such feature"
        c = score.score(ANSWERS, self.out).total()
        self.assertEqual((c["tables.right"], c["tables.place"], c["cells.required"]), (1, 1, 0), "a program that reads no cells is not asked for them")

    def test_table_in_a_wrong_place(self):
        self.p["tables"][0]["box"] = [0, 0, 600, 800]
        self.assertEqual(self.moved(), {"tables.place": -1})

    def test_place_settled_before_the_cells(self):
        answers = copy.deepcopy(ANSWERS)
        answers.papers["p001"].items["table"][0]["status"] = "draft"
        c = score.score(answers, self.out).total()
        self.assertEqual((c["tables.required"], c["tables.right"], c["tables.place"], c["cells.required"]), (1, 1, 1, 0))

    def test_cells_settled_before_the_place(self):
        answers = copy.deepcopy(ANSWERS)
        del answers.papers["p001"].items["table"][0]["place"]  # nobody has voted on it yet
        at = {top[0]: n for n, (_, run, _, top, _) in enumerate(card.rows()) if run == "A"}
        for accept, placed in (("validated",), 0), (score.DRAFTS, 1):
            result = score.score(answers, self.out, accept)
            c = result.total()
            self.assertEqual((c["tables.required"], c["tables.right"], c["tables.placed"]), (1, 1, placed))
            made = card.make(answers, {"A": result}, {"A": self.out}, {}, {}, accept)
            rows = next(g["rows"] for g in made["groups"] if g.get("rows") and g["rows"][0]["cells"])
            place, cells = (next(iter(rows[at[x]]["cells"].values())) for x in ("tables.place", "cells.right"))
            self.assertEqual(place.get("state"), None if placed else "no validated items yet")
            self.assertGreater(cells["of"], 0)

    def test_shares(self):
        t = {"regions": [[1, 0, 0, 10, 10]]}
        self.assertEqual(more.overlap(t, {"page": 1, "box": [0, 0, 10, 10]}), 1)
        self.assertEqual(more.overlap(t, {"page": 1, "box": [5, 0, 15, 10]}), 50 / 150)
        self.assertEqual(more.overlap(t, {"page": 2, "box": [0, 0, 10, 10]}), 0)
        self.assertIsNone(more.overlap(t, {"page": 1}))

    def test_card_row_for_cells_follows_the_tables(self):
        self.assertEqual(score.stated({"tables": "run"})["table_cells"], "run")
        self.assertNotIn("table_cells", score.stated({}))

    def test_a_case_about_a_figure_or_an_equation_without_a_place(self):
        fig = ANSWERS.papers["p001"].items["figure"][0]
        equ = {**ANSWERS.papers["p001"].items["equation"][0]}
        items = {fig["id"]: fig, equ["id"]: equ}
        for e in self.p["equations"]:
            e.pop("box", None)
        results = {"A": score.score(ANSWERS, self.out)}
        for i in items:
            self.assertEqual(challenge.outcome({"items": [i]}, items, results, self.out.header["features"]), "solved", i)


class Check(unittest.TestCase):
    def found(self, change):
        lines = copy.deepcopy(LINES)
        change({x["id"]: x for x in lines if "id" in x})
        return " | ".join(files.problems_in_answers(lines))

    def test_faults_are_named(self):
        self.assertEqual(self.found(lambda x: None), "")
        cases = {"without its frame": lambda x: x["p001-fig-0001"].pop("regions"),
                 "its first region is on page 2": lambda x: x["p001-fig-0001"].update(page=1),
                 "two regions on one page": lambda x: x["p001-fig-0001"]["regions"].append([2, 1, 1, 5, 5]),
                 "is the caption of a table": lambda x: x["p001-fig-0001"].update(caption="p001-cap-0003"),
                 "is the caption of a figure": lambda x: x["p001-tab-0001"].update(caption="p001-cap-0001"),
                 "`place` without a frame": lambda x: x["p001-tab-0001"].pop("regions")}
        for words, change in cases.items():
            self.assertIn(words, self.found(change))

    def test_box_of_an_output(self):
        out = [{"format": "testset-output/1", "features": {"tables": "no such feature", "table_cells": "run"}}, {"paper": "p001", "figures": [{"page": 1, "box": [5, 5, 1, 1], "caption": "c9"}]}]
        found = " | ".join(files.problems_in_output(out))
        for words in ("x1 < x2", "'c9', which does not exist", "only be run together"):
            self.assertIn(words, found)


def head(who="c0007"):
    return {"type": "header", "format": "testset-reading/1", "pack": "t", "who": who, "program": "none", "saved": "2027-01-01 10:00"}


def fresh():
    lines = [copy.deepcopy(x) for x in LINES if x["type"] == "header" or x.get("paper", x.get("id")) == "p001"]
    for x in lines:
        x.pop("place", None)
        if "status" in x:
            x["status"] = "draft"
    return [x for x in lines if x["type"] != "match"]


def take(lines, *files_, votes=()):
    t = reading.Taking(lines, votes)
    for f in files_:
        t.take(f)
    return t, {x["id"]: x for x in t.finish() if "id" in x}


class Readings(unittest.TestCase):
    def vote(self, item, vote="same", who="c0007", about=None, rev=1, saw="draft"):
        return {"type": "vote", "item": item, **({"about": about} if about else {}), "rev": rev, "vote": vote, "who": who, "program": "none", "saw": saw, "at": "2027-01-01", "seconds": 5}

    def test_place_and_cells_are_two_questions(self):
        t, new = take(fresh(), [head(), self.vote("p001-tab-0001", about="place"), self.vote("p001-tab-0001", "cannot tell")])
        self.assertEqual((new["p001-tab-0001"]["status"], new["p001-tab-0001"]["place"]), ("disputed", {"rev": 1, "status": "confirmed"}))
        self.assertEqual(files.problems_in_answers(t.lines, t.votes), [])
        with self.assertRaises(reading.Refused):
            take(t.lines, [head(), self.vote("p001-tab-0001", about="place")], votes=t.votes)

    def test_a_new_frame_leaves_the_cells_confirmed(self):
        lines = [head(), self.vote("p001-tab-0001", "wrong", about="place"), self.vote("p001-tab-0001"),
                 {"type": "correction", "item": "p001-tab-0001", "about": "place", "rev": 2, "content": {"page": 3, "label": "1", "caption": "p001-cap-0003"}, "regions": [[3, 310, 50, 520, 260]]}]
        t, new = take(fresh(), lines)
        x = new["p001-tab-0001"]
        self.assertEqual((x["rev"], x["status"], x["place"]["rev"], x["place"]["status"], x["regions"]), (1, "confirmed", 2, "confirmed", [[3, 310, 50, 520, 260]]))
        self.assertTrue(x["rows"])
        self.assertNotIn("label", x)
        self.assertEqual(files.problems_in_answers(t.lines, t.votes), [])

    def test_no_table_at_all(self):
        t, new = take(fresh(), [head(), self.vote("p001-tab-0001", "wrong", about="place"), {"type": "correction", "item": "p001-tab-0001", "about": "place", "rev": 2, "verdict": "none"}])
        self.assertEqual((new["p001-tab-0001"]["verdict"], new["p001-tab-0001"]["rev"]), ("none", 2))

    def test_figure_without_a_proposal(self):
        def one(regions, label="1", caption="p001-cap-0001"):
            return [head(), {"type": "answer", "paper": "p001", "of": "figure", "n": 1, "saw": "nothing", "verdict": "required", "at": "2027-01-01", "content": {"kind": "figure", "label": label, **({"caption": caption} if caption else {}), "page": 2}, "regions": regions}]
        t, new = take(fresh(), one([[2, 85, 485, 515, 715]]))
        self.assertEqual((new["p001-fig-0001"]["status"], t.differences), ("confirmed", []), "a few points are no difference")
        t, _ = take(fresh(), one([[2, 80, 340, 520, 720]]))
        self.assertIn("frame", t.differences[0]["what"])
        t, new = take(fresh(), one([[2, 80, 20, 520, 200]], "9", None))
        self.assertIn("is not on file", [d["what"] for d in t.differences])
        self.assertEqual(new["p001-fig-0003"]["regions"], [[2, 80, 20, 520, 200]])

    def test_a_caption_that_was_added_in_the_same_file(self):
        lines = [head(), {"type": "answer", "paper": "p001", "of": "caption", "n": 2, "saw": "draft", "verdict": "required", "at": "2027-01-01", "content": {"kind": "figure", "label": "3", "text": "Fig. 3. More.", "page": 4}},
                 {"type": "answer", "paper": "p001", "of": "figure", "n": 1, "saw": "draft", "verdict": "required", "at": "2027-01-01", "content": {"kind": "figure", "label": "3", "caption": "own:caption:2", "page": 4}, "regions": [[4, 80, 100, 520, 300]]}]
        t, new = take(fresh(), lines)
        self.assertEqual(new["p001-fig-0003"]["caption"], "p001-cap-0004")
        self.assertEqual(files.problems_in_answers(t.lines, t.votes), [])

    def test_a_newer_revision_is_a_new_question(self):
        t, _ = take(fresh(), [head(), self.vote("p001-ref-0001"), self.vote("p001-ref-0002")])
        lines = copy.deepcopy(t.lines)
        x = next(x for x in lines if x.get("id") == "p001-ref-0001")
        x["rev"], x["status"] = 2, "draft"
        t2, new = take(lines, [head(), self.vote("p001-ref-0001", rev=2), self.vote("p001-ref-0002")], votes=t.votes)
        self.assertEqual(new["p001-ref-0001"]["status"], "confirmed")
        self.assertEqual(len(t2.votes), 3, "what was sent before is passed over")
        with self.assertRaises(reading.Refused):
            take(lines, [head(), self.vote("p001-ref-0001", rev=2), self.vote("p001-ref-0002", "wrong")], votes=t.votes)
        with self.assertRaises(reading.Refused):
            take(lines, [head(), self.vote("p001-ref-0002")], votes=t.votes)

    def test_an_answer_sent_before_is_only_pointed_to(self):
        cap = {"type": "answer", "paper": "p001", "of": "caption", "n": 1, "saw": "draft", "verdict": "required", "at": "2027-01-01", "content": {"kind": "figure", "label": "3", "text": "Fig. 3. More.", "page": 4}}
        fig = {"type": "answer", "paper": "p001", "of": "figure", "n": 1, "saw": "draft", "verdict": "required", "at": "2027-01-01", "content": {"kind": "figure", "label": "3", "caption": "own:caption:1", "page": 4}, "regions": [[4, 80, 100, 520, 300]]}
        t, _ = take(fresh(), [head(), cap])
        t2, new = take(t.lines, [head(), {**cap, "again": True}, fig], votes=t.votes)
        self.assertEqual((new["p001-fig-0003"]["caption"], "p001-cap-0005" in new, len(t2.votes)), ("p001-cap-0004", False, 2))
        with self.assertRaises(reading.Refused):
            take(fresh(), [head(), {**cap, "again": True}, fig])

    def test_about_is_for_tables_only(self):
        with self.assertRaises(reading.Refused):
            take(fresh(), [head(), self.vote("p001-fig-0001", about="place")])

    def test_the_page_asks_for_the_revision_of_the_place(self):
        lines = fresh()
        x = next(x for x in lines if x["id" if "id" in x else "type"] == "p001-tab-0001")
        x["place"] = {"rev": 4, "status": "draft"}
        by_id = {i["id"]: i for i in lines if "id" in i}
        self.assertEqual(build_page.kind_of({"type": "table-place", "way": "draft"}, lines, by_id, None, {})["items"][0]["rev"], 4)
        self.assertEqual(build_page.kind_of({"type": "table", "way": "draft"}, lines, by_id, None, {})["items"][0]["rev"], 1)


if __name__ == "__main__":
    unittest.main()
