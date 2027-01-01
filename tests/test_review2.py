"""Faults found by a second independent review on 30 December 2026, in the kinds added that night. Each case was wrong before its repair."""
import copy
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_review import edition  # noqa: E402

from testset_tools import baselines, card, clean, compare, files, more, pairing, score  # noqa: E402

P = "Department of Physics, Invented University, 12 Mill Street, Northtown, Inland"
MATHS = "Department of Applied Mathematics, Invented University, 12 Mill Street, Northtown, Inland"
CHEMISTRY = "Department of Chemistry, Invented University, 3 Rain Street, Eastville, Inland"
RAIN = "Rain Institute, 4 Quay Road, Southport, Outland"
A1, A2 = "p001-aff-0001", "p001-aff-0002"


def full(*kinds):
    return [dict(type="complete", of=k) for k in kinds]


def person(family, given, *to, **more_of_it):
    return dict(type="author", name={"family": family, "given": given}, to=list(to), **more_of_it)


def address(mark, text, **more_of_it):
    return dict(type="affiliation", mark=mark, text=text, **more_of_it)


def result(answers, change=lambda p: None):
    out = copy.deepcopy(baselines.perfect(answers, "A"))
    change(out.papers["p001"])
    return score.score(answers, out)


def counts(answers, change, *names):
    c = result(answers, change).total()
    return tuple(c[n] for n in names)


class Equations(unittest.TestCase):
    ROW = ("equations.right", "equations.wrong", "equations.aside")

    def test_without_number_on_something_that_is_none(self):
        a = edition(dict(type="equation", label="7", regions=[[1, 10, 10, 200, 40]], verdict="none"), *full("equation"))
        self.assertEqual(counts(a, lambda p: p.update(equations=[{"page": 1, "box": [10, 10, 200, 40]}]), *self.ROW), (0, 0, 1))

    def test_stray_one_takes_no_place(self):
        block = [[3, 10, 10, 200, 60]]
        a = edition(dict(type="equation", label="4a", page=3, regions=block), dict(type="equation", label="4b", page=3, regions=block), *full("equation"))
        right = {"page": 3, "label": "4a", "box": [10, 10, 200, 60]}
        self.assertEqual(counts(a, lambda p: p.update(equations=[right, {"page": 7, "label": "4a"}]), *self.ROW), (1, 1, 0))

    def test_word_in_front(self):
        a = edition(dict(type="equation", label="2.7a"), *full("equation"))
        for label in ("Eq. (2.7a)", "(2.7 a)", "Equation 2.7a"):
            self.assertEqual(counts(a, lambda p: p.update(equations=[{"page": 1, "label": label}]), *self.ROW), (1, 0, 0), label)

    def test_signs_and_primes(self):
        a = edition(dict(type="equation", label="*"), dict(type="equation", label="**"), *full("equation"))
        self.assertEqual(counts(a, lambda p: p.update(equations=[{"page": 1}, {"page": 1}]), *self.ROW), (0, 0, 2))
        self.assertEqual(counts(a, lambda p: p.update(equations=[{"page": 1, "label": "(∗)"}, {"page": 1, "label": "(∗∗)"}]), *self.ROW), (2, 0, 0))
        a = edition(dict(type="equation", label="4"), dict(type="equation", label="4′"), *full("equation"))
        self.assertEqual(counts(a, lambda p: p.update(equations=[{"page": 1, "label": "4"}, {"page": 1, "label": "4"}]), *self.ROW), (1, 1, 0))


class Notes(unittest.TestCase):
    ROW = ("notes.right", "notes.wrong")

    def test_e_mail(self):
        a = edition(dict(type="note", where="author", says="contact", mark="*", text="E-mail: [e-mail]"),
                    dict(type="note", where="foot", mark="1", called=1, text="Data on request from [e-mail]."), *full("note"))
        given = [{"mark": "*", "page": 1, "text": "E-mail: mira.vale@northtown.example"}, {"mark": "1", "page": 1, "called": 1, "text": "Data on request from mira.vale@northtown.example."}]
        self.assertEqual(counts(a, lambda p: p.update(notes=given), *self.ROW), (1, 0))

    def test_addresses_given_as_notes(self):
        a = edition(address("a", RAIN), address("b", P), *full("note"))
        for text in ("* Address: " + RAIN + ". E-mail: mira.vale@northtown.example", "a " + RAIN + "; b " + P):
            self.assertEqual(counts(a, lambda p: p.update(notes=[{"page": 1, "text": text}]), *self.ROW), (0, 0), text)

    def test_mark_in_front_of_a_short_note(self):
        a = edition(dict(type="note", where="foot", mark="12", called=1, text="Ibid."), dict(type="note", where="foot", mark="13", called=1, text="Vale, 45."), *full("note"))
        for given in ([{"text": "12 Ibid."}, {"text": "13 Vale, 45."}], [{"mark": "12", "text": "[12] Ibid."}, {"mark": "13", "text": "13. Vale, 45."}]):
            self.assertEqual(counts(a, lambda p: p.update(notes=[{"page": 1, **g} for g in given]), *self.ROW), (2, 0))


class Tables(unittest.TestCase):
    @staticmethod
    def table(*rows, **more_of_it):
        return dict(type="table", rows=[[{"text": c} for c in r] for r in rows], **more_of_it)

    def test_a_piece_takes_no_place(self):
        a = edition(dict(type="caption", kind="table", label="1", text="Table 1. One."), dict(type="caption", kind="table", label="2", text="Table 2. Two."),
                    self.table(("Test", "Speed"), ("1", "41"), ("2", "42"), caption="p001-cap-0001"), self.table(("Test", "Speed"), ("7", "91"), ("8", "92"), caption="p001-cap-0002"), *full("table"))
        one = {"page": 1, "label": "1", "rows": [["Test", "Speed"], ["1", "41"], ["2", "42"]]}
        names = ("tables.right", "cells.right", "cells.wrong", "tables.wrong")
        self.assertEqual(counts(a, lambda p: p.update(tables=[one]), *names), (1, 7, 0, 0))
        self.assertEqual(counts(a, lambda p: p.update(tables=[one, {"page": 1, "rows": [["1", "41"], ["x", "y"]]}]), *names), (1, 7, 0, 1))

    def test_tables_that_have_no_two_cells(self):
        for t in (dict(type="table", picture=True), self.table(("only one cell",))):
            self.assertEqual(counts(edition(t, *full("table")), lambda p: None, "tables.right", "tables.wrong"), (1, 0))
        a = edition(self.table(("Speed", "41"), ("Mass", "7")), *full("table"))
        self.assertEqual(counts(a, lambda p: p["tables"][0].update(rows=[["Speed 41"], ["Mass 7"]]), "tables.right", "tables.wrong", "cells.right"), (1, 0, 0))

    def test_star(self):
        a = edition(self.table(("p", "0.12**")), *full("table"))
        self.assertEqual(counts(a, lambda p: p["tables"][0].update(rows=[["p", "0.12∗∗"]]), "cells.right", "cells.wrong"), (1, 0))


class Names(unittest.TestCase):
    def test_wei_and_wen(self):
        a = edition(person("Wang", "Wei", A1), person("Wang", "Wen", A2), address("a", P), address("b", RAIN), *full("author", "affiliation"))
        names = ("authors.right", "authors.wrong", "joined.right", "joined.wrong")
        r = result(a, lambda p: p["metadata"]["authors"].pop(0))
        self.assertEqual(tuple(r.total()[n] for n in names), (1, 0, 1, 0))
        self.assertEqual(r.items["p001", "author", "p001-aut-0002"], "right")
        self.assertEqual(counts(a, lambda p: p["metadata"]["authors"].reverse(), *names, "authors.order"), (2, 0, 2, 0, 1))
        self.assertFalse(more.same_name({"family": "王", "given": "小五"}, {"family": "王", "given": "小六"}))

    def test_a_mark_in_the_name(self):
        t = {"family": "Vale", "given": "Mira"}
        for s in ("Mira Vale1", "Mira Vale 1,2,*", {"family": "Vale1", "given": "Mira"}, "Mira Vale†", "Mira Vale∗", "Mira Vale¹"):
            self.assertFalse(more.same_name(t, s), s)
        self.assertTrue(more.same_name({"name": "Group 7"}, "Group 7"))

    def test_other_forms_of_a_right_name(self):
        for t, s in ((("O'Brien", "Ann"), {"family": "OBrien", "given": "Ann"}), (("O'Brien", "Ann"), "A. OBrien"), (("Alden-Voss", "Ann"), {"family": "AldenVoss", "given": "A."}),
                     (("Vale", "Ann Marie"), "ANN VALE"), (("Vale", "Ann Marie"), "Vale AM"), (("Vale", "T. R."), "T. R. Vale Jr."), (("Wang", "Wei-Ming"), "Weiming Wang")):
            t = {"family": t[0], "given": t[1]}
            self.assertTrue(more.same_name(t, s), (t, s))
            self.assertEqual(more.pair_people([t], [s]), [(0, 0)], (t, s))
        self.assertFalse(more.same_name({"family": "Vale", "given": "Marc"}, "Vale MR"))
        self.assertFalse(more.same_name({"family": "Wang", "given": "Wei"}, "Wen Wang"))

    def test_groups(self):
        self.assertFalse(more.same_name({"name": "CMS Collaboration"}, "CDF Collaboration"))
        self.assertFalse(more.same_name({"name": "The CMS Collaboration"}, "The LHCb Collaboration"))
        self.assertTrue(more.same_name({"name": "The CMS Collaboration"}, "CMS Collaboration"))

    def test_order(self):
        a = edition(*(person(f, "A") for f in ("Vale", "Voss", "Orlo", "Dane", "Berg")), *full("author"))
        for change in (lambda x: x.append(x.pop(0)), lambda x: x.insert(0, x.pop())):
            self.assertEqual(counts(a, lambda p: change(p["metadata"]["authors"]), "authors.right", "authors.order"), (5, 4))

    def test_corresponding_author_not_read(self):
        a = edition(person("Vale", "Mira", A1, corresponding=True), person("Voss", "Tom", A1), address("1", P), *full("author", "affiliation"))
        self.assertEqual(counts(a, lambda p: p["metadata"]["authors"].pop(0), "authors.right", "corresponding.required", "corresponding.right"), (1, 0, 0))


class Addresses(unittest.TestCase):
    ROW = ("affiliations.right", "affiliations.wrong", "affiliations.aside", "joined.right")

    def setUp(self):
        self.one = edition(person("Vale", "Mira", A1), address("a", P), *full("author", "affiliation"))

    def test_another_address_is_no_copy(self):
        self.assertEqual(counts(self.one, lambda p: p["affiliations"].append({"id": "now", "text": CHEMISTRY, "page": 1}), *self.ROW), (1, 1, 0, 1))

        def only_there(p):
            p["affiliations"].append({"id": "now", "text": CHEMISTRY, "page": 1})
            p["metadata"]["authors"][0]["affiliations"] = ["now"]
        self.assertEqual(counts(self.one, only_there, *self.ROW), (1, 1, 0, 0))

    def test_guessing_does_not_pay(self):
        def guess(p):
            p["affiliations"] = [{"id": f"x{m}{g}", "text": P, "mark": m, "page": g} for m in "abc123*" for g in (1, 2, 3, 4)]
        self.assertEqual(counts(self.one, guess, "affiliations.right", "affiliations.mark", "affiliations.aside", "affiliations.wrong"), (1, 0, 2, 25))

    def test_the_mark_tells_two_shortened_ones_apart(self):
        a = edition(person("Vale", "Mira", A1), person("Voss", "Tom", A2), address("a", P), address("b", MATHS), *full("author", "affiliation"))

        def short(p):
            for x in p["affiliations"]:
                x["text"] = x["text"].split(", ", 1)[1]
        self.assertEqual(counts(a, short, *self.ROW, "joined.wrong"), (2, 0, 0, 2, 0))

    def test_order_of_copies_does_not_matter(self):
        a = edition(person("Vale", "Mira", A1), address("a", P, parts={"city": "Northtown"}), *full("author", "affiliation"))

        def copies(p, turn):
            x = p["affiliations"][0]
            p["affiliations"] = [x, {"id": "c", **{k: v for k, v in x.items() if k not in ("id", "parts")}}][::turn]
        self.assertEqual([counts(a, lambda p: copies(p, turn), "parts.city.right") for turn in (1, -1)], [(1,), (1,)])

    def test_star_sign(self):
        a = edition(person("Vale", "Mira", A1), address("*", P), *full("author", "affiliation"))
        self.assertEqual(counts(a, lambda p: p["affiliations"][0].update(mark="∗"), "affiliations.mark"), (1,))

    def test_optional_address_in_the_perfect_output(self):
        a = edition(person("Vale", "Mira", A1), address("a", P, verdict="optional"))
        out = baselines.perfect(a, "A")
        self.assertEqual(files.problems_in_output([out.header, *out.papers.values()], a), [])

    def test_many_copies_are_fast(self):
        begin = time.monotonic()
        self.assertEqual(pairing.best_pairs({(0, j): 5 for j in range(5000)}), [(0, 0)])
        self.assertLess(time.monotonic() - begin, 2)


class Rest(unittest.TestCase):
    def test_compare_names_a_new_wrong_joint_and_order(self):
        a = edition(person("Vale", "Mira", A1), person("Voss", "Tom", A2), address("a", P), address("b", RAIN), *full("author", "affiliation"))
        old, new = baselines.perfect(a, "A"), copy.deepcopy(baselines.perfect(a, "A"))
        new.papers["p001"]["metadata"]["authors"][0]["affiliations"].append(A2)
        self.assertEqual([x["fault"] for x in compare.compare(a, old, new)["new_faults"]], ["author joined to a wrong one"])
        new = copy.deepcopy(old)
        new.papers["p001"]["metadata"]["authors"].reverse()
        self.assertEqual([x["row"] for x in compare.compare(a, old, new)["lost"]], ["author order"])

    def test_author_rows_without_a_metadata_item(self):
        a = edition(person("Vale", "Mira", A1), address("1", P), *full("author", "affiliation"))
        outs = {r: baselines.perfect(a, r) for r in ("A", "B", "C1", "C2")}
        made = card.make(a, {r: score.score(a, o) for r, o in outs.items()}, outs, {}, {}, ("validated",))
        cells = [c for r in made["groups"][0]["rows"] if r["row"].startswith("Authors of the paper itself") for c in r["cells"].values()]
        self.assertTrue(cells and all("state" not in c for c in cells), cells)

    def test_fields_of_an_entry_given_twice(self):
        text = "Dane P. Films and threads. Inv J Flow 1994; 3: 12-19."
        a = edition(dict(type="ref", text=text), dict(type="fields", ref="p001-ref-0001", fields={"year": "1994", "volume": "3"}))

        def twice(p, turn):
            r = p["refs"][0]
            p["refs"] = [r, {**r, "id": "again", "fields": {"year": "1999"}}][::turn]
        self.assertEqual(*(counts(a, lambda p: twice(p, turn), "fields.year.right", "fields.volume.right", "fields.year.wrong") for turn in (1, -1)))

    def test_doi_forms(self):
        for x in ("doi.org/10.99999/x.1", "https://www.doi.org/10.99999/x.1", "http://dx.doi.org/10.99999/X.1", "doi:10.99999/x.1"):
            self.assertEqual(clean.doi(x), "10.99999/x.1", x)

    def test_e_mail_forms(self):
        for x in ("{m.vale,t.voss}@northtown.example", "m.vale @ northtown.example", "m.vale@north-\ntown.example", "m.vale@northtown.\nexample", "m.vale＠northtown.example",
                  "m.vale(at)northtown.example", "m.vale [at] northtown [dot] example", "mira.vale@northtown.example"):
            self.assertEqual(clean.EMAIL.sub("[e-mail]", f"Write to {x}, please."), "Write to [e-mail], please.", x)
        self.assertEqual(clean.EMAIL.sub("[e-mail]", "通信作者：河一，Email：m.vale@northtown.example"), "通信作者：河一，Email：[e-mail]")
        for x in ("Core i7 @ 3.2 GHz", "flow @ 20.5 C", "at home (at) 5", "see [12] at northtown.", "10.1000/x@y"):
            self.assertEqual(clean.EMAIL.sub("[e-mail]", x), x)

    def test_e_mail_in_the_header_or_the_paper(self):
        lines = files.read_lines(ROOT / "examples" / "invented" / "answers.jsonl")
        for kind in ("header", "paper"):
            bad = copy.deepcopy(lines)
            next(x for x in bad if x["type"] == kind)["note"] = "ask mira.vale@northtown.example"
            self.assertTrue(any("e-mail" in p for p in files.problems_in_answers(bad)), kind)

    def test_a_table_too_large(self):
        out = [{"format": "testset-output/1"}, {"paper": "p001", "tables": [{"page": 1, "rows": [[{"text": "x", "colspan": 3000000}]]}]}]
        self.assertTrue(any("places" in p for p in files.problems_in_output(out)))


if __name__ == "__main__":
    unittest.main()
