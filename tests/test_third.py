"""Findings of the independent reading of 31 December 2026: look-alikes, optional targets, the order of equal things, the converter."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_command import EXAMPLE, run  # noqa: E402
from test_review import edition, side, total  # noqa: E402
from test_second import BOX, RAIN, guard, open_edition, outputs  # noqa: E402

from testset_tools import baselines, compare, convert, files, score  # noqa: E402

TITLE = "An invented paper"
OLD = ROOT / "examples" / "second-draft"


def H(title, page, level=1, **more):
    return dict(type="heading", title=title, page=page, level=level, **more)


def E(title, page, level=1):
    return {"title": title, "page": page, "level": level}


def problems(a):
    return files.problems_in_answers([a.header, a.papers["p001"].info, *({k: v for k, v in x.items() if v != -10 ** 9} for kind in a.papers["p001"].items.values() for x in kind)])


class LookAlikes(unittest.TestCase):
    def test_an_entry_that_is_the_none_of_another_page(self):
        for shown, page in ((BOX, 5), ("Citation for this paper: Quill C. Fog above invented hills 2020;1:1.", 1)):
            a = edition(dict(type="ref", text=RAIN, page=8), dict(type="ref", text=BOX, page=1, verdict="none"))
            more = lambda p: p["refs"].append({"id": "z", "text": shown, "page": page})
            self.assertEqual((guard(a, more), guard(a, lambda p: None, more)), (1, 0))

    def test_what_stands_elsewhere_is_no_piece_of_it(self):
        a = open_edition(dict(type="ref", text=RAIN, page=8), dict(type="ref", text=BOX, page=1, verdict="none"))
        self.assertEqual(guard(a, lambda p: p["refs"].append({"id": "z", "text": BOX, "page": 5})), 0)

    def test_the_top_entry_and_a_running_head(self):
        a = edition(H("Methods", 2), H("Results", 3), H(TITLE, 3, verdict="none"))
        tree = [E(TITLE, 1), E("Methods", 2, 2), E("Results", 3, 2)]
        self.assertEqual(guard(a, lambda p: p.update(outline=tree)), 0)
        a = edition(H("Methods", 2), H("Results", 3), H(TITLE, 1, verdict="none"))
        self.assertEqual(guard(a, lambda p: p.update(outline=tree)), 1)
        tree.insert(2, E("Journal of Drops", 5))
        counts = [total(edition(H("Methods", 2), H("Results", 3), *more), lambda p: p.update(outline=copy.deepcopy(tree))) for more in ([], [H("Journal of Drops", 9, verdict="none")])]
        self.assertEqual(counts[0], counts[1])

    def test_one_without_a_page_leaves_the_real_page_alone(self):
        a = edition(dict(type="caption", kind="figure", label="1", page=4, text="Fig. 1. Drops on warm glass at rest"), dict(type="caption", kind="figure", label="1", page=-10 ** 9, text="Fig. 1. A lamp for sale in shops", verdict="none"))
        c = total(a, lambda p: p["captions"][0].update(text="Fig. 1. A lamp for sale in shops"))
        self.assertEqual((c["captions.found"], c["captions.text"], c["captions.wrong"]), (1, 0, 0))

    def test_a_caption_number_alone_is_not_it(self):
        a = open_edition(dict(type="caption", kind="figure", label="1", page=4, text="Fig. 1. A lamp for sale in shops", verdict="none"))
        self.assertEqual(guard(a, lambda p: p["captions"].append({"id": "z", "kind": "figure", "label": "1", "page": 4, "text": "Fig. 1. Threads of syrup between two plates"})), 0)

    def test_an_address_is_not_right_and_wrong_at_once(self):
        address = "Institute of Glass, Southport, Inventia"
        a = edition(dict(type="affiliation", text=address, page=5), dict(type="affiliation", text=address, page=1, verdict="none"))
        c = total(a, lambda p: p["affiliations"][0].update(page=1))
        self.assertEqual((c["affiliations.right"], c["affiliations.wrong"]), (0, 1))

    def test_a_second_copy_of_such_an_address(self):
        a = open_edition(dict(type="affiliation", text="Fog Press, Northtown", page=1, verdict="none"))
        one = {"id": "y", "text": "Fog Press, Northtown", "page": 1}
        self.assertEqual(guard(a, lambda p: p["affiliations"].extend([one, dict(one, id="z")]), lambda p: p["affiliations"].append(one)), 1)

    def test_regions(self):
        a = edition(dict(type="ref", text=RAIN, page=8, regions=[[8, 1, 1, 9, 9]]), dict(type="ref", text=BOX, page=1, verdict="none"))
        self.assertEqual([x for x in problems(a) if "regions" in x], [])


class Targets(unittest.TestCase):
    REFS = [dict(type="ref", text=t, label=str(n), page=8) for n, t in enumerate((RAIN, "Dane P. Films and threads. Invented Press; 1994.", "Orlo K. Colours of thin glass. Inv Chem. 2001;7:11."), 1)]
    BOTH = dict(type="citation", text="[1,2]", page=2, to=["p001-ref-0001"], to_optional=["p001-ref-0002"])

    def add(self, target):
        return lambda p: p["links"][0]["to"].append(target)

    def test_an_optional_target_costs_nothing(self):
        for make in (edition, open_edition):
            a = make(*self.REFS, self.BOTH)
            self.assertEqual(guard(a, self.add("p001-ref-0002")), 0)
        a, plain = (open_edition(*self.REFS, {k: v for k, v in self.BOTH.items() if k != left_out}) for left_out in ("", "to_optional"))
        self.assertEqual((guard(a, self.add("p001-ref-0003")), guard(plain, self.add("p001-ref-0003"))), (0, 0))
        lost = lambda p: p["refs"][1].update(text="zzzz qqqq wwww")
        a = edition(*self.REFS, self.BOTH)
        self.assertEqual(guard(a, lambda p: (lost(p), self.add("p001-ref-0002")(p)), lost), 0)

    def test_an_optional_target_alone_with_other_words(self):
        a = edition(dict(type="caption", kind="figure", label="1", page=4, text="Fig. 1. Drops on glass"), dict(type="link", text="the figure", page=2, to=[], to_optional=["p001-cap-0001"]))
        for text in ("the figure", "figure"):
            self.assertEqual(guard(a, lambda p: p["links"].append({"page": 2, "text": text, "to": ["p001-cap-0001"]})), 0, text)

    def test_where_no_link_may_be_every_link_is_wrong(self):
        none = dict(type="citation", text="(2009)", page=2, to=[], verdict="none")
        a = edition(*self.REFS, none)
        bad = lambda p: p["refs"].append({"id": "z", "text": "Nobody wrote these words in any list"})
        self.assertEqual(guard(a, lambda p: (bad(p), p["links"].append({"page": 2, "text": "(2009)", "to": ["z"]})), bad), 1)
        self.assertTrue(any("optional" in x for x in problems(edition(*self.REFS, dict(none, to_optional=["p001-ref-0002"])))))

    def test_the_order_of_equal_things(self):
        cap = {"id": "x", "kind": "figure", "label": "1", "page": 4, "text": "Fig. 1. Drops on glass"}
        a = edition(dict(type="caption", kind="figure", label="1", page=4, text=cap["text"]), dict(type="link", text="Fig. 1", page=2, to=["p001-cap-0001"]))
        def two(order):
            return lambda p: p.update(captions=[cap, dict(cap, id="y")][::order], links=[{"page": 2, "text": "Fig. 1", "to": ["y"]}])
        self.assertEqual((guard(a, two(1), two(-1)), guard(a, two(-1), two(1))), (0, 0))
        self.assertEqual(total(a, two(1))["links.right"], 1)
        a = edition(dict(type="ref", text=RAIN, page=8, status="disputed"), dict(type="citation", text="[1]", page=2, to=["p001-ref-0001"]))
        def refs(order):
            return lambda p: p.update(refs=[{"id": "x", "text": RAIN, "page": 8}, {"id": "y", "text": RAIN, "page": 8}][::order], links=[{"page": 2, "text": "[1]", "to": ["y"]}])
        self.assertEqual((guard(a, refs(1), refs(-1)), guard(a, refs(-1), refs(1))), (0, 0))

    def test_sections_by_number_or_title_and_by_page(self):
        a = edition(H("Methods", 2, label="2"), dict(type="link", text="Section 2", page=3, to=["p001-hea-0001"]))
        for label in ("2", "2 Methods", "Methods", "2. Methods"):
            c = total(a, lambda p: p.update(links=[{"page": 3, "text": "Section 2", "to": [{"kind": "section", "label": label}]}]))
            self.assertEqual((c["part_links.right"], c["part_links.wrong"]), (1, 0), label)
        a = edition(H("Summary", 2), H("Summary", 8), dict(type="link", text="Summary", page=3, to=["p001-hea-0002"]))
        for page, right in ((8, 1), (2, 0)):
            c = total(a, lambda p: p.update(links=[{"page": 3, "text": "Summary", "to": [{"kind": "section", "label": "Summary", "page": page}]}]))
            self.assertEqual(c["part_links.right"], right)


class Tool(unittest.TestCase):
    def test_a_closed_pipe_for_the_problems(self):
        p = subprocess.Popen([sys.executable, "-I", str(ROOT / "testset.py"), "compare", "--answers", "no.jsonl", "--before", "no", "--after", "no"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p.stderr.close()
        p.stdout.close()
        self.assertEqual(p.wait(timeout=60), 2)

    def test_convert_overwrites_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            mine = Path(folder) / "answers.jsonl"
            mine.write_text("mine\n")
            self.assertEqual(run("convert", "--answers", OLD / "answers.jsonl", "--to", folder).returncode, 2)
            self.assertEqual(mine.read_text(), "mine\n")

    def test_perfect_with_an_equation_without_a_number(self):
        a = edition(dict(type="equation", page=1), dict(type="link", text="the equation", page=1, to=["p001-equ-0001"]))
        self.assertEqual(baselines.perfect(a, "A").papers["p001"]["links"], [])


YES = [{"by": "r1", "answer": "yes"}, {"by": "r2", "answer": "yes"}]
REF = "Moss A. Slow drops on cold stone. J Inv Drops 2009;3:5-9."
KINDS = ("references", "citations", "links", "outline", "captions", "equations", "notes", "authors", "affiliations", "tables")
FEATURES = (*[k for k in KINDS if k != "authors"], "fields", "matching", "page_labels", "metadata")


def old_answers(*items, paper=(), groups=({"id": "dev", "kind": "development", "program": "E", "shared": False},)):
    rows = [{"format": "testset-answers/1", "edition": "e", "groups": list(groups)}, {"type": "paper", "paper": "p001", **({"group": groups[0]["id"]} if "id" in groups[0] else {}), "licence": "not-shared", "pages": 9, "title": "Rain on glass", **dict(paper)}]
    for n, x in enumerate([*({"type": "complete", "kind": k} for k in KINDS), *items]):
        rows.append({"id": f"i{n}", "paper": "p001", "status": "validated", "checks": YES, **x})
    return rows


def old_output(line, run="A"):
    return [{"format": "testset-output/1", "edition": "e", "run": run, "mode": "offline", "program": "E", "version": "1", "features": dict.fromkeys(FEATURES, "run")}, {"paper": "p001", "status": "ok", **line}]


class Meaning(unittest.TestCase):
    """What the converter must not change."""

    def both(self, rows, *lines, run="A"):
        new, names, ids, self.lost = convert.answers(copy.deepcopy(rows), "2026-12-31")
        self.new = new
        rules = files.load_schema("answers"), files.load_schema("output")
        self.assertEqual([e for x in new for e in files.schema.errors(x, rules[0])] + files.problems_in_answers(copy.deepcopy(new)), [])
        answers, outs = files.make_answers(new), []
        for line in lines:
            made, lost = convert.output(old_output(copy.deepcopy(line), run), names, {x["id"]: x["pages"] for x in new if x["type"] == "paper"}, "e")
            self.assertEqual([e for x in made for e in files.schema.errors(x, rules[1])] + files.problems_in_output(made, answers), [])
            self.lost = self.lost + lost
            outs.append(files.Output(made[0], {x["paper"]: x for x in made[1:]}))
        return answers, outs

    def code(self, want, rows, before, after, run="A", name=None):
        answers, outs = self.both(rows, before, after, run=run)
        x = compare.compare(answers, *outs)
        self.assertEqual(int(bool(x["lost"] or x["new_faults"])), want, (name, x))

    def right(self, rows, line, name=None):
        answers, (out,) = self.both(rows, line)
        x = score.score(answers, out, score.DRAFTS)
        self.assertEqual(({k: v for k, v in x.items.items() if v != "right" and k[1] != "equation place"}, x.faults), ({}, []), name)  # nobody has written down the place

    def test_links_to_headings_and_equations(self):
        rows = old_answers(dict(type="heading", id="h1", title="Methods", label="2", level=1, page=2), dict(type="link", id="l1", page=3, text="Section 2", to=["h1"]))
        good = {"outline": [{"id": "o1", "title": "2 Methods", "level": 1, "page": 2}], "links": [{"page": 3, "text": "Section 2", "to": ["o1"]}]}
        self.right(rows, good)
        self.code(1, rows, good, {**good, "links": []})
        for kind, list_, word in (("heading", "outline", "title"), ("equation", "equations", "label")):
            more = {"level": 1} if kind == "heading" else {}
            rows = old_answers(*(dict(type=kind, id=f"h{n}", page=p, **{word: "1"}, **more) for n, p in ((1, 2), (2, 8))), dict(type="link", id="l1", page=3, text="see 1", to=["h1"]))
            line = lambda t: {list_: [{"id": f"o{n}", "page": p, word: "1", **more} for n, p in ((1, 2), (2, 8))], "links": [{"page": 3, "text": "see 1", "to": [t]}]}
            self.right(rows, line("o1"), kind)
            self.code(1, rows, line("o1"), line("o2"), name=kind)

    def test_not_asked_is_not_absent(self):
        doi, title = dict(type="doi", value="10.9999/a"), dict(type="title", text="Rain on glass")
        meta = lambda **k: {"meta": k}
        self.code(0, old_answers(doi), meta(doi="10.9999/a"), meta(doi="10.9999/a", title="Rain on glass"))
        self.code(0, old_answers(title), meta(title="Rain on glass"), meta(doi="10.9999/a", title="Rain on glass"))
        self.code(0, old_answers(doi, dict(title, optional=True)), meta(doi="10.9999/a", title="Rain on glass"), meta(doi="10.9999/a", title="Bad words"))
        self.code(1, old_answers(doi, title), meta(doi="10.9999/a", title="Rain on glass"), meta(doi="10.9999/a", title="Bad words"))
        ref = dict(type="ref", id="r1", text=REF, page=9)
        read = lambda **k: {"refs": [{"id": "a", "text": REF, "page": 9, "fields": k}]}
        self.code(0, old_answers(ref, dict(type="fields", ref="r1", year="2009", unsure=["title"])), read(year="2009"), read(year="2009", title="Slow drops"))
        self.code(1, old_answers(ref, dict(type="fields", ref="r1", year="2009")), read(year="2009"), read(year="2009", title="Slow drops"))
        match = old_answers(ref, dict(type="match", ref="r1", library={"A": {"work": ["AAAA1111"]}}))
        self.code(0, match, read(), {**read(), "marks": [{"ref": "a", "items": ["BBBB1111"]}]}, run="B")
        self.code(1, match, {**read(), "marks": [{"ref": "a", "items": ["AAAA1111"]}]}, read())
        author = lambda **k: meta(authors=[{"name": "Ada Moss", **k}])
        self.code(0, old_answers(dict(type="author", name="Ada Moss", order=1, to=[])), author(), author(corresponding=True))
        self.code(1, old_answers(dict(type="author", name="Ada Moss", order=1, to=[], corresponding=False)), author(), author(corresponding=True))
        address = lambda **k: meta(affiliations=[{"id": "q", "text": "Institute of Glass, Southport", "page": 1, "parts": {"city": "Southport", **k}}])
        self.code(0, old_answers(dict(type="affiliation", text="Institute of Glass, Southport", page=1, parts={"city": "Southport"})), address(), address(country="Inventia"))

    def test_captions(self):
        rows = old_answers(dict(type="caption", id="c1", kind="figure", label="1", page=2, text="Figure 1. Drops on glass."))
        line = lambda **k: {"captions": [{"id": "x", "kind": "figure", "label": "1", "page": 2, "text": "Figure 1. Drops on glass.", **k}]}
        for change in ({"kind": "Fig."}, {"kind": "Figure"}, {"kind": "Abb."}, {"label": "Fig. 1"}, {"label": "Figure 1."}, {"kind": None}):
            changed = line(**change)
            changed["captions"][0] = {k: v for k, v in changed["captions"][0].items() if v is not None}
            self.code(0, rows, line(), changed, name=change)
        self.both(old_answers(dict(type="caption", id="c1", kind="map", label="1", page=2, text="Map 1. Rain.")))
        self.assertTrue(any("map" in k for k, n in self.lost.items() if n))

    def test_a_cell_under_the_span_of_another(self):
        cells = [{"row": r, "col": c, "text": t} for r, c, t in ((1, 1, "a"), (1, 2, "b"), (2, 1, "c"), (2, 2, "d"))]
        rows = old_answers(dict(type="table", id="t1", page=2, cells=cells))
        for span in ({"colspan": 2}, {"rowspan": 2}, {"colspan": 2, "rowspan": 2}):
            self.code(0, rows, {"tables": [{"page": 2, "cells": cells}]}, {"tables": [{"page": 2, "cells": [{**cells[0], **span}, *cells[1:]]}]}, name=span)
            self.assertTrue(any("span" in k for k, n in self.lost.items() if n))

    def test_groups_without_a_name(self):
        ref = dict(type="ref", id="r1", text=REF)
        development, contributed = {"kind": "development", "program": "E", "shared": False}, {"kind": "contributed", "shared": False}
        for groups in ((development,), (development, contributed)):
            for paper in ({"group": "development"}, {}) if len(groups) == 1 else ({"group": "development"},):
                answers, _ = self.both(old_answers(ref, groups=groups, paper={"pages": 9, **paper}))
                kind = {g["id"]: g["kind"] for g in answers.header["groups"]}
                self.assertEqual(kind[answers.papers["p001"].info["group"]], "development")

    def test_names_of_people(self):
        for name in ("John Smith Jr.", "John Smith III", "World Health Organization", "van der Berg", "Smith JR", "Ada Moss, PhD", "Moss, Ada", "José Ortega y Gasset", "王五"):
            self.right(old_answers(dict(type="author", name=name, order=1, to=[], corresponding=False)), {"meta": {"authors": [{"name": name}]}}, name)
        self.assertEqual(convert.person("John Smith Jr.")["given"], "John")
        self.assertEqual(convert.person("Ada Moss, PhD"), {"family": "Moss", "given": "Ada"})

    def test_pages_with_pp(self):
        rows = old_answers(dict(type="ref", id="r1", text=REF, page=9), dict(type="fields", ref="r1", pages="5-9"))
        for pages in ("5-9", "pp. 5-9", "p. 5–9", "5--9"):
            self.right(rows, {"refs": [{"id": "a", "text": REF, "page": 9, "fields": {"pages": pages}}]}, pages)

    def test_an_empty_paper_stays_empty(self):
        rows = old_answers(dict(type="ref", id="r1", text=REF))
        self.code(0, rows, {}, {"refs": [{"id": "a", "text": REF}, {"id": "b", "text": "Nobody wrote this at all in any list"}]})

    def test_a_present_look_alike_of_an_unknown_kind_still_counts(self):
        rows = old_answers(dict(type="ref", id="r1", text=REF), dict(type="match", ref="r1", library={"A": {"work": ["AAAA1111"]}, "B": {"work": []}}, case="look-alike", trap="odd one"))
        self.both(rows)
        self.assertEqual([x["group"] for x in self.new if x["type"] == "match"], ["ordinary"])

    def test_a_match_that_does_not_say_which_work(self):
        parts = [{"id": "a", "text": "Moss A, J Inv 2001, 1, 44"}, {"id": "b", "text": "Reed B, Lett Inv 2002, 70, 9001"}]
        entry = dict(type="ref", id="r1", page=9, text="(a) Moss A, J Inv 2001, 1, 44; (b) Reed B, Lett Inv 2002, 70, 9001", parts=parts)
        self.both(old_answers(entry, dict(type="match", ref="r1", library={"A": {"work": ["AAAA1111"]}, "B": {"work": []}})))
        self.assertTrue(any("which work" in k for k, n in self.lost.items() if n))
        self.assertEqual([x for x in self.new if x["type"] == "match"], [])

    def test_nothing_is_dropped_in_silence(self):
        rows = old_answers(dict(type="ref", id="r1", text=REF, in_note=True, remark="odd"), paper={"stratum": "scan", "kinds": ["x"], "chosen": "draw"})
        rows[0]["readers"] = {"r1": {"works_on": []}}
        self.both(rows, {"refs": [{"id": "a", "text": REF, "box": [1, 2, 3, 4]}], "links": [{"page": 1, "text": "[1]", "to": ["a"], "box": [1, 2, 3, 4]}]})
        said = " | ".join(k for k, n in self.lost.items() if n)
        for word in ("in_note", "remark", "chosen", "readers", "box"):
            self.assertIn(word, said)
        self.assertEqual(next(x for x in self.new if x["type"] == "paper")["kinds"], ["scan", "x"])


if __name__ == "__main__":
    unittest.main()
