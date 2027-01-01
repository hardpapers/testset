"""What errors cost in authors and affiliations. Rules: docs/definitions/affiliations.md."""
import copy
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from testset_tools import baselines, card, compare, files, more, score  # noqa: E402

EXAMPLE = ROOT / "examples" / "invented"
ANSWERS = files.only_group(files.read_answers(EXAMPLE / "answers.jsonl"), "drawn")


class Costs(unittest.TestCase):
    """p002: Mira Vale a,b,*; Lena Rousset b; Tom Lehmann a. Address b, two joint institutions, stands at the end of the paper."""

    def setUp(self):
        self.out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
        self.p = self.out.papers["p002"]
        self.affs, self.authors = self.p["affiliations"], self.p["metadata"]["authors"]
        self.before = score.score(ANSWERS, self.out).total()

    def moved(self, prefix=""):
        after = score.score(ANSWERS, self.out).total()
        return {k: after[k] - self.before[k] for k in sorted({*after, *self.before}) if after[k] != self.before[k] and k.startswith(prefix)}

    def test_perfect(self):
        c = self.before
        self.assertEqual((c["affiliations.required"], c["affiliations.right"], c["affiliations.wrong"]), (3, 3, 0))
        for name in ("text", "mark", "page"):
            self.assertEqual(c["affiliations." + name], c["affiliations.right"], name)
        self.assertEqual((c["joined.required"], c["joined.right"], c["joined.wrong"], c["joined.unread"]), (5, 5, 0, 0))
        self.assertEqual((c["authors.required"], c["authors.right"], c["authors.wrong"]), (4, 4, 0))
        self.assertEqual((c["corresponding.required"], c["corresponding.right"], c["corresponding.wrong"]), (1, 1, 0))
        self.assertEqual((c["parts.institutions.required"], c["parts.institutions.right"], c["parts.institutions.wrong"]), (4, 4, 0))
        self.assertGreater(c["parts.city.required"], 0)

    def test_address_missed(self):
        self.p["affiliations"] = [x for x in self.affs if x["mark"] != "b"]
        for a in self.authors:
            a["affiliations"] = [x for x in a["affiliations"] if not x.endswith("0002")]
        got = self.moved()
        self.assertEqual((got["affiliations.right"], got["joined.unread"], got["joined.right"]), (-1, 2, -2))
        self.assertNotIn("joined.wrong", got)

    def test_text_cut_at_a_line_end(self):
        b = next(x for x in self.affs if x["mark"] == "b")
        b["text"] = b["text"][:len(b["text"]) * 6 // 10]
        self.assertEqual(self.moved(), {"affiliations.text": -1})

    def test_mark_in_front_and_contact(self):
        a = next(x for x in self.affs if x["mark"] == "a")
        a["text"] = "a" + a["text"] + ". E-mail: somebody@example.org"
        self.assertEqual(self.moved(), {})

    def test_wrong_author(self):
        rousset, lehmann = self.authors[1], self.authors[2]
        rousset["affiliations"], lehmann["affiliations"] = lehmann["affiliations"], rousset["affiliations"]
        self.assertEqual(self.moved(), {"joined.right": -2, "joined.wrong": 2})

    def test_second_mark_not_seen(self):
        self.authors[0]["affiliations"].pop()
        self.assertEqual(self.moved(), {"joined.right": -1})

    def test_copy_of_an_address_for_each_author(self):
        b = next(x for x in self.affs if x["mark"] == "b")
        self.affs.append(dict(b, id="copy"))
        self.authors[1]["affiliations"] = ["copy"]
        self.assertEqual(self.moved(), {"affiliations.shown": 1, "affiliations.aside": 1})

    def test_mark_kept_in_the_name(self):
        self.authors[1].update(family="Rousset b")
        got = self.moved()
        self.assertEqual((got["authors.right"], got["authors.wrong"], got["joined.unread"]), (-1, 1, 1))
        self.assertFalse(more.same_name({"family": "Rousset", "given": "Marc"}, "Marc Rousset b"))
        self.assertFalse(more.same_name({"family": "Rousset", "given": "Marc"}, "M. Rousset b"))

    def test_present_address_is_no_affiliation(self):
        self.affs.append({"id": "now", "text": "Rain Office, Eastville", "page": 1})
        self.authors[2]["affiliations"].append("now")
        self.assertEqual(self.moved(), {"affiliations.shown": 1, "affiliations.wrong": 1})
        self.affs[-1]["kind"] = "present address"
        self.assertEqual(self.moved(), {"affiliations.shown": 1, "affiliations.aside": 1})

    def test_country_that_is_not_printed(self):
        b = next(x for x in self.affs if x["mark"] == "b")
        self.assertNotIn("country", b["parts"])
        b["parts"]["country"] = "Inland"
        self.assertEqual(self.moved(), {"parts.country.wrong": 1})
        b["parts"] = {"institutions": b["parts"]["institutions"][:1]}
        self.assertEqual(self.moved(), {"parts.institutions.right": -1, "parts.departments.right": -1, "parts.city.right": -1})

    def test_no_parts_given(self):
        for p in self.out.papers.values():
            for x in p["affiliations"]:
                x.pop("parts", None)
        got = self.moved()
        self.assertTrue(got and all(k.startswith("parts.") for k in got), "the optional layer costs nothing elsewhere")

    def test_corresponding(self):
        self.authors[0]["corresponding"], self.authors[1]["corresponding"] = False, True
        self.assertEqual(self.moved(), {"corresponding.right": -1, "corresponding.wrong": 1})

    def test_order_of_authors(self):
        self.p["metadata"]["authors"] = [self.authors[i] for i in (1, 0, 2)]
        self.assertEqual(self.moved(), {"authors.order": -1})

    def test_same_name_twice(self):
        truth = [{"family": "Wang", "given": "L"}, {"family": "Li", "given": "X"}, {"family": "Wang", "given": "L"}]
        self.assertEqual(more.pair_people(truth, ["L Wang", "X Li", "L Wang"]), [(0, 0), (1, 1), (2, 2)])
        self.assertEqual(more.pair_people(truth, ["X Li", "L Wang"]), [(1, 0), (2, 1)])

    def test_a_collaboration_of_thousands(self):
        truth = [{"family": f"Name{chr(97 + n % 26)}{chr(97 + n // 26 % 26)}", "given": chr(65 + n // 676)} for n in range(3000)]
        shown = truth[:1500] + truth[1501:]
        begin = time.monotonic()
        pairs = more.pair_people(truth, shown)
        self.assertLess(time.monotonic() - begin, 20)
        self.assertEqual(pairs, [(n, n - (n > 1500)) for n in range(3000) if n != 1500])

    def test_no_such_feature_is_not_wrong(self):
        for state in ("no such feature", "exists, not run"):
            outs = {r: baselines.perfect(ANSWERS, r) for r in ("A", "B", "C1", "C2")}
            for o in outs.values():
                o.header["features"]["affiliations"] = state
                for p in o.papers.values():
                    del p["affiliations"]
                    p["metadata"]["authors"] = ["Mira Vale"]
            made = card.make(ANSWERS, {r: score.score(ANSWERS, o) for r, o in outs.items()}, outs, {}, {}, ("validated",))
            states = {c.get("state") for r in made["groups"][0]["rows"] if "ffiliation" in r["row"] for c in r["cells"].values()}
            self.assertEqual(states, {state})

    def test_authors_only_count_as_metadata(self):
        del self.out.header["features"]["affiliations"]
        c = score.score(ANSWERS, self.out).total()
        self.assertEqual(c["authors.right"], 4)
        self.assertFalse([k for k in c if k.split(".")[0] in ("affiliations", "joined", "parts", "corresponding")])

    def test_what_is_lost_is_named(self):
        old = copy.deepcopy(self.out)
        self.authors[1]["affiliations"] = []
        self.affs[0]["mark"] = "c"
        lost = {(x["row"], x["item"]) for x in compare.compare(ANSWERS, old, self.out)["lost"]}
        self.assertEqual(lost, {("joined to p002-aff-0002", "p002-aut-0002"), ("affiliation mark", "p002-aff-0001")})


class Names(unittest.TestCase):
    def test_initials(self):
        person = {"family": "Vale", "given": "J.-L."}
        for shown in ("JL Vale", "J. Vale", "Vale J L", {"family": "Vale", "given": "J.-L."}):
            self.assertTrue(more.same_name(person, shown), shown)
        for shown in ("J. L. K. Vale", "L. Vale"):
            self.assertFalse(more.same_name(person, shown), shown)
        self.assertTrue(more.same_name({"family": "Vale", "given": "Ana"}, "ANA VALE"))
        self.assertTrue(more.same_name({"family": "Vale", "given": "JL"}, "J. L. Vale"))


class NoAddresses(unittest.TestCase):
    def test_the_check_refuses_an_e_mail(self):
        lines = files.read_lines(EXAMPLE / "answers.jsonl")
        next(x for x in lines if x["type"] == "affiliation")["text"] += ", somebody@example.org"
        self.assertTrue(any("e-mail" in p and "example.org" not in p for p in files.problems_in_answers(lines)))

    def test_faults_hide_them(self):
        out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
        out.papers["p002"]["affiliations"].append({"id": "x", "page": 1, "text": "Contact: somebody@example.org for all questions"})
        result = score.score(ANSWERS, out)
        self.assertTrue(any("[e-mail]" in f[4] for f in result.faults))
        self.assertNotIn("example.org", json.dumps(result.faults))


class Form(unittest.TestCase):
    def test_the_perfect_output_fits_its_form(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "o.jsonl"
            out = baselines.perfect(ANSWERS, "A")
            path.write_text("".join(json.dumps(x) + "\n" for x in [out.header, *out.papers.values()]), encoding="utf-8")
            self.assertEqual(files.check_lines(path, "output"), [])
            self.assertEqual(files.problems_in_output(files.read_lines(path), ANSWERS), [])

    def test_faults_are_named(self):
        def find(lines, typ, n=0):
            return [x for x in lines if x["type"] == typ][n]
        cases = {"is a ref": lambda x: find(x, "author").update(to=["p001-ref-0001"]),
                 "is not marked as corresponding": lambda x: next(y for y in x if y["type"] == "author" and y.get("corresponding")).pop("corresponding"),
                 "says": lambda x: next(y for y in x if y["type"] == "note" and y["where"] == "author").pop("says")}
        for words, change in cases.items():
            lines = files.read_lines(EXAMPLE / "answers.jsonl")
            change(lines)
            self.assertTrue(any(words in p for p in files.problems_in_answers(lines)), words)

    def test_an_affiliation_that_does_not_exist(self):
        out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
        out.papers["p002"]["metadata"]["authors"][0]["affiliations"] = ["nowhere"]
        self.assertTrue(any("nowhere" in p for p in files.problems_in_output([out.header, *out.papers.values()], ANSWERS)))


class OnTheCard(unittest.TestCase):
    def rows(self, answers, accept=("validated",)):
        outs = {r: baselines.perfect(answers, r) for r in ("A", "B", "C1", "C2")}
        made = card.make(answers, {r: score.score(answers, o, accept) for r, o in outs.items()}, outs, {}, {}, accept)
        return {r["row"]: r["cells"] for r in made["groups"][0]["rows"] if "ffiliation" in r["row"]}

    def test_rows(self):
        self.assertGreaterEqual(len(self.rows(ANSWERS)), 8)
        answers = copy.deepcopy(ANSWERS)
        for p in answers.papers.values():
            for x in p.items["affiliation"]:
                x["status"] = "draft"
        for name, cells in self.rows(answers).items():
            self.assertEqual({c.get("state") for c in cells.values()}, {"no validated items yet"}, name)


if __name__ == "__main__":
    unittest.main()
