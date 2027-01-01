"""What each error costs. The numbers here are the rules of docs/definitions, written as tests."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from testset_tools import baselines, compare, files, score  # noqa: E402

EXAMPLE = ROOT / "examples" / "invented"
EVERYTHING = files.read_answers(EXAMPLE / "answers.jsonl")
ANSWERS = files.only_group(EVERYTHING, "drawn")
LIBRARY = {x: files.read_library(EXAMPLE / f"library-{x.lower()}.jsonl") for x in "AB"}


class Costs(unittest.TestCase):
    """Start from the perfect output, spoil one thing, look at every number that moved."""

    def setUp(self):
        self.run = "A"
        self.fresh()

    def fresh(self, run="A", answers=None):
        self.run = run
        self.answers = answers or ANSWERS
        self.out = copy.deepcopy(baselines.perfect(self.answers, run))
        self.before = self.count()

    def paper(self, pid="p001"):
        return self.out.papers[pid]

    def ref(self, label, pid="p001"):
        return next(r for r in self.paper(pid)["refs"] if r.get("label") == label)

    def count(self):
        return score.score(self.answers, self.out).total()

    def moved(self):
        after = self.count()
        return {k: after[k] - self.before[k] for k in sorted(set(after) | set(self.before)) if after[k] != self.before[k]}

    def assertMoved(self, **expected):
        got = self.moved()
        want = {k.replace("__", "."): v for k, v in expected.items()}
        self.assertEqual({k: v for k, v in got.items() if not k.startswith("fault.")}, want)

    # the ends of the scale
    def test_perfect_output_is_perfect(self):
        for run in ("A", "B", "C1", "C2"):
            self.fresh(run)
            c = self.before
            self.assertEqual(c["refs.right"], 9)
            self.assertEqual(c["refs.required"], 9)
            for row in ("refs", "citations", "links", "outline", "captions"):
                self.assertEqual(c[row + ".wrong"], 0, row)
                self.assertEqual(c[row + ".right"], c[row + ".required"], row)
                self.assertGreater(c[row + ".required"], 0, row)
            self.assertEqual(c["page_labels.right"], 7)
            self.assertEqual(c["outline.level"], c["outline.right"])
            self.assertEqual(c["outline.parent"], c["outline.right"])
            self.assertEqual((c["doi.right"], c["doi.wrong"], c["doi.missing"]), (2, 0, 0))
            self.assertEqual((c["url.right"], c["url.wrong"], c["url.missing"]), (1, 0, 0))
            if run in ("A", "B"):
                self.assertEqual(sum(c[f"match.exact.{g}.{x}"] for g in score.GROUPS for x in ("wrong", "missed", "false")), 0)
                # the perfect output marks exact works only, so it is silent on a book or another version alone
                self.assertEqual(sum(c[f"match.wide.{g}.missed"] for g in score.GROUPS), 1)

    def test_nothing_given(self):
        out = baselines.nothing(ANSWERS, "A")
        for p in out.papers.values():
            p.update(refs=[], marks=[], outline=[], captions=[], links=[], page_labels=[None] * 9)
        c = score.score(ANSWERS, out).total()
        for row in ("refs", "citations", "links", "outline", "captions", "page_labels"):
            self.assertEqual(c[row + ".right"], 0)
        self.assertEqual(c["refs.wrong"], 0)

    # references
    def test_missed_reference(self):
        self.paper()["refs"].remove(self.ref("3"))
        # citation [2-5] loses one target, shown apart and not as missed; no record of it in A as exact work
        got = self.moved()
        self.assertEqual(got["refs.right"], -1)
        self.assertEqual(got["refs.shown"], -1)
        self.assertNotIn("refs.wrong", got)
        self.assertEqual(got["citations.unread"], 1)
        self.assertNotIn("citations.wrong", got)

    def test_split_entry(self):
        r = self.ref("5", )
        text = r["text"]
        r["text"], r["doi"] = text[:len(text) // 2], ""
        self.paper()["refs"].append({"id": "x", "text": text[len(text) // 2:]})
        got = self.moved()
        self.assertEqual((got["refs.right"], got["refs.wrong"]), (-1, 2))
        self.assertEqual(got["doi.unread"], 1, "the DOI of an entry that was not read is not counted again")
        self.assertNotIn("doi.missing", got)

    def test_glued_entries(self):
        a, b = self.ref("2"), self.ref("3")
        a["text"] = a["text"] + " " + b["text"]
        b_text = b["text"]
        self.paper()["refs"].remove(b)
        got = self.moved()
        # the longer of the two has 60 % of the glued text, so neither is right
        self.assertLess(len(b_text), 0.8 * len(a["text"]))
        self.assertEqual((got["refs.right"], got["refs.wrong"]), (-2, 1))

    def test_invented_reference(self):
        self.paper()["refs"].append({"id": "x", "text": "The drops were filmed at two thousand images each second (see above)."})
        self.assertMoved(refs__shown=1, refs__wrong=1, refs__wrong70=1, refs__wrong90=1)

    def test_lookalike_text_is_wrong_and_optional_text_is_set_aside(self):
        self.paper()["refs"].append({"id": "x", "text": "How to cite this article: Vale M. Slow drops on warm glass: an invented article. J Invented Fluids. 2020;14:11-14."})
        self.assertMoved(refs__shown=1, refs__wrong=1, refs__wrong70=1, refs__wrong90=1)
        self.fresh()
        self.paper()["refs"].append({"id": "x", "text": "7. All values are given at 20 °C unless stated otherwise in the text."})
        self.assertMoved(refs__shown=1, refs__aside=1)

    def test_same_entry_twice(self):
        self.paper()["refs"].append(dict(self.ref("2"), id="x"))
        self.assertMoved(refs__shown=1, refs__wrong=1, refs__wrong70=1, refs__wrong90=1)

    def test_label_and_hyphens_do_not_matter(self):
        r = self.ref("2")
        r["text"] = "[2] Dane P. Films and th-\nreads. 2nd ed. Invented Press; 1994."
        self.assertMoved()

    def test_several_works_whole_or_fully_separated(self):
        whole = self.ref("4")
        i = self.paper()["refs"].index(whole)
        a = {"id": "a", "text": "K. Orlo, The colour of thin films, Inv. Chem. 2001, 7, 11"}
        b = {"id": "b", "text": "(b) K. Orlo, P. Dane, Rings left by coffee and tea, Inv. Chem. 2003, 9, 40."}
        self.paper()["refs"][i:i + 1] = [a, b]
        self.paper()["marks"] = [m for m in self.paper()["marks"] if m["ref"] != whole["id"]] + [{"ref": "a", "items": ["FILM2001"]}]
        for link in self.paper()["links"]:
            link["to"] = ["a" if t == whole["id"] else t for t in link["to"]]
        self.assertMoved(refs__shown=1, refs__number__right=-1)  # the parts came without the number
        self.paper()["refs"].remove(b)
        got = self.moved()
        self.assertEqual(got["refs.right"], -1)
        self.assertNotIn("refs.wrong", got)

    def test_broken_doi_costs_the_doi_only(self):
        r = self.ref("5")
        r["text"] = r["text"].replace("invrevlett.108", "invrevlett. 108")
        r.pop("doi", None)
        self.assertMoved(doi__right=-1, doi__wrong=1)
        r["doi"] = "10.99999/invrevlett.108.204501"
        self.assertMoved()

    def test_doi_not_given_and_doi_not_printed(self):
        self.ref("5")["doi"] = ""
        self.assertMoved(doi__right=-1, doi__missing=1)
        self.fresh()
        self.ref("2")["doi"] = "10.99999/added"
        self.assertMoved(doi__wrong=1)

    def test_broken_address(self):
        r = self.ref("6")
        r.pop("url", None)
        r["text"] = r["text"].replace("tables/density", "tables/\ndensity")
        self.assertMoved(url__right=-1, url__wrong=1)

    # what is not validated yet
    def test_draft_item_is_set_aside(self):
        self.paper("p002")["refs"].append({"id": "x", "text": "Case of the Two Mills [1911] 2 Inv LR 55 (HC)."})
        self.assertMoved(refs__shown=1, refs__aside=1)

    def test_extra_is_set_aside_while_completeness_is_not_validated(self):
        answers = copy.deepcopy(ANSWERS)
        for x in answers.papers["p001"].items["complete"]:
            x["status"] = "confirmed"
        self.fresh(answers=answers)
        self.paper()["refs"].append({"id": "x", "text": "An entry that nobody has listed yet, which may well be real. 1999."})
        self.assertMoved(refs__shown=1, refs__aside=1)

    # matching
    def mark(self, label, pid="p001"):
        ref = self.ref(label, pid)["id"]
        return next((m for m in self.paper(pid)["marks"] if m["ref"] == ref), None)

    def test_missed_and_wrong_record(self):
        self.paper()["marks"].remove(self.mark("1"))
        self.assertMoved(**{"match__exact__ordinary__right": -1, "match__exact__ordinary__missed": 1,
                            "match__wide__ordinary__right": -1, "match__wide__ordinary__missed": 1, "marks__given": -1})
        self.fresh()
        self.mark("1")["items"] = ["NEAR0001"]
        self.assertMoved(**{"match__exact__ordinary__right": -1, "match__exact__ordinary__wrong": 1,
                            "match__wide__ordinary__right": -1, "match__wide__ordinary__wrong": 1})

    def test_right_and_wrong_record_together_is_wrong(self):
        self.mark("1")["items"] = ["ALDE2009", "NEAR0001"]
        self.assertEqual(self.moved()["match.exact.ordinary.wrong"], 1)

    def test_false_mark(self):
        self.paper()["marks"].append({"ref": self.ref("5")["id"], "items": ["NEAR0001"]})
        self.assertMoved(**{"match__exact__damaged__silent": -1, "match__exact__damaged__false": 1,
                            "match__wide__damaged__silent": -1, "match__wide__damaged__false": 1, "marks__given": 1})

    def test_book_and_version_are_counted_both_ways(self):
        # in A only the book of chapter 3 is there: exact = absent, wide = present
        self.fresh("A")
        c = self.before
        self.assertEqual(c["match.exact.lookalike.absent"], 2)
        self.assertEqual(c["match.wide.lookalike.absent"], 1)
        m = self.mark("3")
        self.assertIsNone(m, "the perfect output of the exact count is silent")
        self.assertEqual(c["match.wide.lookalike.missed"], 1, "in the wide count the book is there to be found")
        self.paper()["marks"].append({"ref": self.ref("3")["id"], "items": ["HAND2001"], "said": "book"})
        got = self.moved()
        self.assertEqual(got["match.exact.lookalike.false"], 1)
        self.assertEqual(got["match.exact.lookalike.other_version"], 1)
        self.assertNotIn("match.exact.lookalike.not_labelled", got)
        self.assertEqual(got["match.wide.lookalike.right"], 1)
        self.paper()["marks"][-1].pop("said")
        self.assertEqual(self.moved()["match.exact.lookalike.not_labelled"], 1)

    def test_mark_on_whole_note(self):
        self.fresh("A")
        self.mark("4")["items"] = ["FILM2001", "NEAR0002"]
        got = self.moved()
        self.assertEqual(got.get("match.exact.ordinary.false"), 1, "part (b) is absent from A and got a mark")
        self.assertNotIn("match.exact.ordinary.right", got)

    def test_mark_on_invented_text(self):
        self.paper()["refs"].append({"id": "x", "text": "The drops were filmed at two thousand images each second (see above)."})
        self.paper()["marks"].append({"ref": "x", "items": ["NEAR0001"]})
        got = self.moved()
        self.assertEqual(got["marks.no_reference"], 1)

    def test_right_mark_on_badly_read_text(self):
        r = self.ref("1")
        r["text"] = "some words of the article that ran into the list, then Slow drops on warm glass, and more words of the article after it"
        got = self.moved()
        self.assertEqual(got["refs.right"], -1)
        self.assertNotIn("match.exact.ordinary.right", got)
        r["text"] = "some words of the article that have nothing to do with the entry"
        r["doi"] = ""
        got = self.moved()
        self.assertEqual(got["match.exact.ordinary.right"], -1)
        self.assertEqual(got["marks.no_reference"], 1)

    def test_two_fields_are_enough(self):
        self.fresh("B")
        r = self.ref("5")
        r["text"], r["doi"] = "Voss and others, a line of other words here, 108, 204501, with more words that do not belong", ""
        self.assertNotIn("match.exact.damaged.right", self.moved())

    def test_second_mark_is_judged_with_the_first(self):
        self.paper()["marks"].append({"ref": self.ref("1")["id"], "items": ["NEAR0001"]})
        self.assertMoved(**{"match__exact__ordinary__right": -1, "match__exact__ordinary__wrong": 1,
                            "match__wide__ordinary__right": -1, "match__wide__ordinary__wrong": 1, "marks__given": 1})

    def test_mark_by_number_and_by_place(self):
        m = self.mark("1")
        m.pop("ref")
        m["number"] = "1"
        self.assertMoved()
        answers = copy.deepcopy(ANSWERS)
        answers.papers["p001"].items["ref"][0]["regions"] = [[3, 50, 600, 300, 640]]
        self.fresh(answers=answers)
        m = self.mark("1")
        m.pop("ref")
        m.update(page=3, box=[60, 610, 200, 620])
        self.assertMoved()
        m["box"] = [400, 10, 420, 20]
        self.assertEqual(self.moved()["marks.no_reference"], 1)

    def test_run_c_scores_no_mark(self):
        for run in ("C1", "C2"):
            self.fresh(run)
            self.assertFalse([k for k in self.before if k.startswith("match.")])

    # structure
    def test_missed_heading(self):
        self.paper()["outline"] = [h for h in self.paper()["outline"] if h["title"] != "Methods"]
        got = self.moved()
        self.assertEqual((got["outline.right"], got.get("outline.wrong", 0)), (-1, 0))
        self.assertEqual(got["outline.parent_unread"], 2, "its two sub-headings are shown apart")
        self.assertEqual(got["outline.parent"], -3)

    def test_heading_too_many(self):
        self.paper()["outline"].insert(2, {"title": "Research article", "level": 1, "page": 1})
        self.assertMoved(outline__shown=1, outline__wrong=1)

    def test_flat_outline_loses_level_and_parent(self):
        for h in self.paper()["outline"]:
            h["level"] = 1
        self.assertMoved(outline__level=-2, outline__parent=-2)

    def test_paper_title_as_root_costs_nothing(self):
        o = self.paper()["outline"]
        o[:] = [h for h in o if "invented article" not in h["title"]]
        for h in o:
            h["level"] += 1
        o.insert(0, {"title": "Slow drops on warm glass: an invented article", "level": 1, "page": 1})
        got = self.moved()
        self.assertEqual({k: v for k, v in got.items() if not k.endswith(("shown", "aside"))}, {})

    def test_page_must_be_exact(self):
        next(h for h in self.paper()["outline"] if h["title"] == "Results")["page"] = 2
        self.assertMoved(outline__page=-1)

    def test_caption_cut_short(self):
        c = next(c for c in self.paper()["captions"] if c["label"] == "1" and c["kind"] == "figure")
        c["text"] = "Fig. 1. The warm plate."
        self.assertMoved(captions__right=-1, captions__text=-1)

    def test_sentence_given_as_caption(self):
        self.paper()["captions"].append({"id": "x", "kind": "figure", "label": "2", "page": 2, "text": "Figure 2 shows that the drop moves."})
        self.assertMoved(captions__shown=1, captions__wrong=1)

    def test_range_with_the_middle_lost(self):
        link = next(x for x in self.paper()["links"] if x["text"] == "[2-5]")
        link["to"] = [link["to"][0], link["to"][-1]]
        self.assertMoved(citations__right=-2, citations__shown=-2)

    def test_range_in_two_pieces_costs_nothing(self):
        links = self.paper()["links"]
        link = next(x for x in links if x["text"] == "[2-5]")
        links.remove(link)
        links += [dict(link, text="[2", to=link["to"][:2]), dict(link, text="5]", to=link["to"][2:])]
        self.assertMoved()

    def test_two_years_swapped_are_two_errors(self):
        a, b = [x for x in self.paper("p002")["links"] if x["text"].startswith("Vale")]
        a["to"], b["to"] = b["to"], a["to"]
        self.assertMoved(citations__right=-2, citations__wrong=2)

    def test_figure_of_another_paper(self):
        fig2 = next(c for c in self.paper()["captions"] if c["label"] == "2")
        self.paper()["links"].append({"page": 3, "text": "Fig. 2", "to": [fig2["id"]]})
        self.assertMoved(links__shown=1, links__wrong=1)

    def test_optional_link_is_set_aside(self):
        fig2 = next(c for c in self.paper()["captions"] if c["label"] == "2")
        self.paper()["links"].append({"page": 3, "text": "the figure above", "to": [fig2["id"]]})
        self.assertMoved(links__shown=1, links__aside=1)

    def test_link_by_kind_and_number(self):
        for link in self.paper()["links"]:
            if link["text"] == "Table 1":
                link["to"] = [{"kind": "table", "label": "1"}]
        self.assertMoved()

    def test_page_label(self):
        self.paper("p002")["page_labels"][1] = "V"
        self.assertMoved()
        self.paper("p002")["page_labels"][1] = "2"
        self.assertMoved(page_labels__right=-1)

    # whole papers and features
    def test_failed_and_absent_paper(self):
        del self.out.papers["p002"]
        gone = self.moved()
        self.fresh()
        self.out.papers["p002"] = {"paper": "p002", "status": "failed"}
        self.assertEqual(self.moved(), gone)
        self.assertEqual(gone["papers.failed"], 1)
        self.assertEqual(gone["refs.right"], -3)
        self.assertEqual(gone["match.exact.lookalike.missed"], 1)
        self.assertEqual(gone["match.exact.lookalike.silent"], -1)
        self.assertNotIn("match.exact.lookalike.false", gone)
        self.assertEqual(gone["match.exact.lookalike.not_run"], 1, "silence of a crash is not a right silence")

    def test_feature_that_does_not_exist_is_no_zero(self):
        self.out.header["features"]["outline"] = "no such feature"
        c = self.count()
        self.assertFalse([k for k in c if k.startswith("outline.")])


class AsRead(unittest.TestCase):
    """Answers that only say what a program gave one day."""

    def test_never_in_a_score(self):
        dev = files.only_group(EVERYTHING, "dev-example")
        out = baselines.perfect(dev, "A")
        for accept in (("validated",), score.DRAFTS):
            c = score.score(dev, out, accept).total()
            self.assertEqual((c["refs.required"], c["refs.right"], c["refs.aside"], c["refs.wrong"]), (1, 1, 1, 0), accept)

    def test_seen_by_the_comparison(self):
        dev = files.only_group(EVERYTHING, "dev-example")
        out = baselines.perfect(dev, "A")
        self.assertEqual(score.score(dev, out, score.COMPARED).total()["refs.required"], 2)


class Compare(unittest.TestCase):
    def lost(self, change, run="A"):
        old = baselines.perfect(EVERYTHING, run)
        new = copy.deepcopy(old)
        change(new.papers)
        return compare.compare(EVERYTHING, old, new)

    def names(self, change, run="A"):
        return [(x["row"], x["item"]) for x in self.lost(change, run)["lost"]]

    def test_no_change_no_loss(self):
        for run in ("A", "B", "C1", "C2"):
            result = self.lost(lambda p: None, run)
            self.assertEqual((result["lost"], result["gained"]), ([], []))

    def test_lost_entry_is_named_once(self):
        def change(p):
            p["p001"]["refs"] = [r for r in p["p001"]["refs"] if r["label"] != "5"]
            for link in p["p001"]["links"]:
                link["to"] = [t for t in link["to"] if t != "p001-ref-0005"]
            p["p001"]["links"] = [x for x in p["p001"]["links"] if x["to"]]
        self.assertEqual(self.names(change), [("reference", "p001-ref-0005")], "its DOI and its citations are not named again")

    def test_lost_as_read_entry_is_named_with_its_status(self):
        lost = self.lost(lambda p: p["dev001"]["refs"].pop())["lost"]
        self.assertEqual([(x["item"], x["status"]) for x in lost], [("dev001-ref-0002", "as-read")])

    def test_each_row_can_be_lost(self):
        def doi(p):
            p["p001"]["refs"][4].update(doi="10.99999/invrevlett")
        def record(p):
            p["p001"]["marks"][0]["items"] = ["NEAR0001"]
        def false_mark(p):
            p["p001"]["marks"].append({"ref": "p001-ref-0006", "items": ["NEAR0001"]})
        def level(p):
            next(h for h in p["p001"]["outline"] if h["title"] == "Drops")["level"] = 3
        def page(p):
            next(h for h in p["p001"]["outline"] if h["title"] == "Results")["page"] = 4
        def caption(p):
            p["p001"]["captions"][0]["text"] = "Fig. 1. The warm plate."
        def citation(p):
            p["p002"]["links"][-1]["to"] = ["p002-ref-0002"]
        def label(p):
            p["p002"]["page_labels"][1] = "2"
        cases = [(doi, ("doi", "p001-ref-0005")), (record, ("record, exact work", "p001-mat-0001")), (false_mark, ("record, exact work", "p001-mat-0007")),
                 (level, ("heading level", "p001-hea-0006")), (page, ("heading page", "p001-hea-0007")), (caption, ("caption text", "p001-cap-0001")),
                 (citation, ("citation to p002-ref-0003", "p002-cit-0005")), (label, ("page label", "p002-pag-0002"))]
        for change, name in cases:
            self.assertIn(name, self.names(change), change.__name__)

    def test_new_invented_entry_is_named(self):
        text = "The drops were filmed at two thousand images each second (see above)."
        result = self.lost(lambda p: p["p001"]["refs"].append({"id": "x", "text": text}))
        self.assertEqual(result["lost"], [])
        self.assertEqual([(x["paper"], x["given"]) for x in result["new_faults"]], [("p001", text)])

    def test_gain_is_no_loss(self):
        old = baselines.perfect(EVERYTHING, "A")
        new = copy.deepcopy(old)
        old.papers["p001"]["refs"].pop(1)
        result = compare.compare(EVERYTHING, old, new)
        self.assertEqual(result["lost"], [])
        self.assertIn(("reference", "p001-ref-0002"), [(x["row"], x["item"]) for x in result["gained"]])

    def test_crash_and_lost_feature_are_losses(self):
        self.assertIn(("paper", "p002"), self.names(lambda p: p.pop("p002")))
        old = baselines.perfect(EVERYTHING, "A")
        new = copy.deepcopy(old)
        new.header["features"]["outline"] = "exists, not run"
        self.assertTrue(any(x["row"] == "feature" and x["item"] == "outline" for x in compare.compare(EVERYTHING, old, new)["lost"]))


class Separation(unittest.TestCase):
    """The two baselines must land at the two ends."""

    def test_two_ends(self):
        nothing = score.score(ANSWERS, baselines.nothing(ANSWERS, "A")).total()
        nearest = score.score(ANSWERS, baselines.nearest_title(ANSWERS, "A", LIBRARY["A"])).total()
        total = lambda c, what: sum(c[f"match.exact.{g}.{what}"] for g in score.GROUPS)  # noqa: E731
        self.assertEqual((total(nothing, "right"), total(nothing, "false")), (0, 0))
        self.assertGreater(total(nearest, "right"), 0)
        self.assertGreater(total(nearest, "false"), 0)
        self.assertEqual(total(nearest, "silent"), 1, "it marks every entry; only the second work of a note stays silent")
        self.assertEqual(total(nothing, "silent"), total(nothing, "absent"))


class Files(unittest.TestCase):
    def problems(self, change):
        lines = [json.loads(x) for x in (EXAMPLE / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
        change(lines)
        return files.problems_in_answers(lines, votes=None, libraries=LIBRARY)

    def test_example_has_no_problem(self):
        votes = files.read_lines(EXAMPLE / "votes.jsonl")
        lines = files.read_lines(EXAMPLE / "answers.jsonl")
        self.assertEqual(files.problems_in_answers(lines, votes=votes, libraries=LIBRARY), [])

    def test_faults_are_named(self):
        def find(lines, typ, n=0):
            return [x for x in lines if x["type"] == typ][n]
        cases = {
            "used twice": lambda x: x.append(dict(find(x, "ref"))),
            "does not exist": lambda x: find(x, "citation")["to"].append("p001-ref-0099"),
            "beyond the last page": lambda x: find(x, "ref").update(page=9),
            "not in library": lambda x: find(x, "match")["A"]["same"].append("ZZZZZZZZ"),
            "belongs to another paper": lambda x: find(x, "citation")["to"].append("p002-ref-0001"),
            "same in both libraries": lambda x: find(x, "match")["B"]["same"].append("ALDE2009"),
            "no paper": lambda x: find(x, "ref").update(paper="p777"),
            "no group": lambda x: find(x, "paper").update(group="nobody"),
            "as-read is only for development": lambda x: find(x, "ref").update(status="as-read"),
            "may not be shared": lambda x: find(x, "paper").update(licence="not-shared"),
            "without a level": lambda x: find(x, "paper").pop("level"),
            "without the name of its program": lambda x: x[0]["groups"][1].pop("program"),
        }
        for words, change in cases.items():
            self.assertTrue(any(words in p for p in self.problems(change)), (words, self.problems(change)))

    def test_status_must_follow_the_votes(self):
        lines = files.read_lines(EXAMPLE / "answers.jsonl")
        votes = files.read_lines(EXAMPLE / "votes.jsonl")[2:]
        self.assertTrue(any("the votes say draft" in p for p in files.problems_in_answers(lines, votes=votes, libraries=None)))


if __name__ == "__main__":
    unittest.main()
