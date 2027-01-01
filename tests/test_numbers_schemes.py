"""A scheme is a target of its own, and the printed number of an entry is looked at in a row of its own."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_forms import output  # noqa: E402
from test_review import edition  # noqa: E402

from testset_tools import card, challenge, compare, files, score  # noqa: E402

TEXTS = ["VALE M. Slow drops on warm glass. Invented Fluids, 2009, 3: 5-9", "ORLO K. Salt in the harbour of Northtown. Invented Seas, 2010, 4: 21-30",
         "DANE P. Rain on the roofs of Southport. Journal of Invented Rivers, 2011, 8: 77-90"]
NUMBERED = edition(*[dict(type="ref", text=t, label=str(n)) for n, t in enumerate(TEXTS, 1)])
PLAIN = edition(*[dict(type="ref", text=t) for t in TEXTS])
FIGURE, SCHEME, TABLE = ("p001-cap-000%d" % n for n in (1, 2, 3))
DRAWN = edition(dict(type="caption", kind="figure", label="1", text="Figure 1. A drop on glass."), dict(type="caption", kind="scheme", label="1", text="Scheme 1. Two steps to salt."),
                dict(type="caption", kind="table", label="1", text="Table 1. Rain in Southport."),
                dict(type="link", text="Figure 1", to=[FIGURE]), dict(type="link", text="Scheme 1", to=[SCHEME]), dict(type="link", text="Table 1", to=[TABLE]))


def refs(*given):
    def change(p):
        p["refs"] = [{"id": f"r{n}", "page": 1, **(x if isinstance(x, dict) else {"text": x})} for n, x in enumerate(given)]
        p["links"] = []
    return change


def labelled(*labels):
    return refs(*[{"text": t, **({"label": x} if x else {})} for t, x in zip(TEXTS, labels)])


def count(answers, change):
    c = score.score(answers, output(change, answers)).total()
    return c["refs.right"], c["refs.wrong"], c["refs.number.required"], c["refs.number.right"], c["refs.number.wrong"]


def cells(answers, change, **features):
    out = output(change, answers)
    del out.header["features"]["reference_numbers"]
    out.header["features"].update(features)
    made = card.make(answers, {"A": score.score(answers, out)}, {"A": out}, {}, {}, ("validated",))
    return [r["cells"]["Level 1"] for r in made["groups"][0]["rows"] if r["row"].startswith("Printed numbers of the entries right")][0], made


class PrintedNumber(unittest.TestCase):
    def test_right_however_it_is_written(self):
        for given in (("1", "2", "3"), ("[1]", "2.", "(3)")):
            self.assertEqual(count(NUMBERED, labelled(*given)), (3, 0, 3, 3, 0), given)
        self.assertEqual(count(NUMBERED, refs(*[f"[{n}] {t}" for n, t in enumerate(TEXTS, 1)])), (3, 0, 3, 3, 0))

    def test_a_wrong_number_leaves_the_reference_right(self):
        self.assertEqual(count(NUMBERED, labelled("2", "3", "4")), (3, 0, 3, 0, 3))
        self.assertEqual(count(NUMBERED, refs(*[f"[{n}] {t}" for n, t in enumerate(TEXTS, 2)])), (3, 0, 3, 0, 3))
        self.assertEqual(count(NUMBERED, labelled("1", None, "4")), (3, 0, 3, 1, 1))

    def test_only_entries_that_were_read(self):
        self.assertEqual(count(NUMBERED, refs({"text": TEXTS[0], "label": "1"})), (1, 0, 1, 1, 0))

    def test_a_list_without_numbers_is_not_counted(self):
        self.assertEqual(count(PLAIN, labelled("7", "8", "9")), (3, 0, 0, 0, 0))

    def test_an_entry_in_parts(self):
        answers = edition(dict(type="ref", label="4", text=f"(a) {TEXTS[0]}; (b) {TEXTS[1]}", parts=[{"part": "a", "text": TEXTS[0]}, {"part": "b", "text": TEXTS[1]}]))
        for labels, right, wrong in ((("4", "4"), 1, 0), (("4a", "4b"), 1, 0), (("4", None), 1, 0), (("4", "5"), 0, 1), (("a", "b"), 0, 0), ((None, None), 0, 0)):
            self.assertEqual(count(answers, labelled(*labels)), (1, 0, 1, right, wrong), labels)
        self.assertEqual(count(answers, refs(f"(a) {TEXTS[0]}; (b) {TEXTS[1]}"))[3:], (0, 0))  # "(a)" is no number of the entry
        self.assertEqual(count(answers, refs(f"[4] (a) {TEXTS[0]}; (b) {TEXTS[1]}"))[3:], (1, 0))

    def test_no_numbers_at_all(self):
        cell, made = cells(NUMBERED, labelled(None, None, None))
        self.assertEqual(cell, {"state": "nothing in the output"})
        result = score.score(NUMBERED, output(labelled(None, None, None), NUMBERED))
        self.assertEqual([f for f in result.faults if f[1] == "reference numbers"], [])
        self.assertEqual(cells(NUMBERED, labelled("1", None, None))[0]["of"], 3)
        self.assertEqual(cells(NUMBERED, labelled(None, None, None), reference_numbers="run")[0]["n"], 0)
        self.assertEqual(cells(NUMBERED, labelled("1", "2", "3"), reference_numbers="no such feature")[0], {"state": "no such feature"})
        self.assertEqual(cells(NUMBERED, labelled("1", "2", "3"), references="exists, not run")[0], {"state": "exists, not run"})
        self.assertEqual(card.markdown(made).count("sends citations to the wrong entry"), 1)

    def test_a_change_is_seen(self):
        x = compare.compare(NUMBERED, output(labelled("1", "2", "3"), NUMBERED), output(labelled("1", "3", "3"), NUMBERED))
        self.assertEqual([(l["item"], l["row"]) for l in x["lost"]], [("p001-ref-0002", "reference number")])

    def test_a_case_is_solved_by_text_and_identifiers(self):
        item = NUMBERED.papers["p001"].items["ref"][0]
        self.assertTrue(challenge._solved(item, [score.score(NUMBERED, output(labelled("2", "3", "4"), NUMBERED))]))


class SchemeAsTarget(unittest.TestCase):
    def count(self, *given):
        def change(p):
            p["links"] = [{"page": 1, "text": t, "to": [{"kind": k, "label": n}]} for t, k, n in given]
        out = output(change, DRAWN)
        c = score.score(DRAWN, out).total()
        return c["links.required"], c["links.right"], c["links.wrong"]

    def test_by_name(self):
        rest = (("Figure 1", "figure", "1"), ("Table 1", "table", "1"))
        self.assertEqual(self.count(*rest, ("Scheme 1", "scheme", "1")), (3, 3, 0))
        self.assertEqual(self.count(*rest, ("Scheme 1", "figure", "1")), (3, 2, 1))
        self.assertEqual(self.count(*rest, ("Scheme 1", "scheme", "2")), (3, 2, 0))
        self.assertEqual(self.count(("Figure 1", "scheme", "1"), ("Scheme 1", "scheme", "1")), (3, 1, 1))

    def test_the_kinds_are_allowed(self):
        kinds = files.load_schema("output")["$defs"]["paper"]["properties"]["links"]["items"]["properties"]["to"]["items"]["anyOf"][1]["properties"]["kind"]["enum"]
        self.assertTrue(set(score.WITH_CAPTION) < set(kinds))


if __name__ == "__main__":
    unittest.main()
