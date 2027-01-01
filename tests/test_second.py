"""Faults that a second scorer, written apart from this one, had found in itself and that were also here (31 December 2026)."""
import copy
import json
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_command import EXAMPLE, run  # noqa: E402
from test_review import edition, side, total  # noqa: E402

from testset_tools import baselines, clean, compare, files, score  # noqa: E402

RAIN = "Moss A. Slow drops on cold stone. Inv Fluids. 2009;4:11."
BOX = "How to cite this article: Quill C. Fog over invented hills. 2020;1:1."


def outputs(answers, *changes):
    made = []
    for change in changes:
        out = copy.deepcopy(baselines.perfect(answers, "A"))
        change(out.papers["p001"])
        made.append(out)
    return made


def lost(answers, new, old=lambda p: None):
    x = compare.compare(answers, *outputs(answers, old, new))
    return [(y["item"], y["row"]) for y in x["lost"]], [(y["row"], y["fault"]) for y in x["new_faults"]]


def guard(answers, new, old=lambda p: None):
    """The exit code of `compare`."""
    return int(any(lost(answers, new, old)))


def open_edition(*items, **more):
    """The same small edition, but nobody has said that anything is complete."""
    a = edition(*items, **more)
    a.papers["p001"].items["complete"] = []
    return a


class Identifiers(unittest.TestCase):
    def test_doi_with_two_prefixes(self):
        for form in ("doi:https://doi.org/X", "DOI https://doi.org/X", "https://doi.org/doi:X", "https://doi.org/https://doi.org/X", "doi: X", "https://dx.doi.org/X", "X"):
            self.assertEqual(clean.doi(form.replace("X", "10.99999/Inv.7")), "10.99999/inv.7", form)
        a = edition(dict(type="ref", text=RAIN + " doi:10.99999/inv.7", dois=["10.99999/inv.7"]))
        c = total(a, lambda p: p["refs"][0].update(doi="doi:https://doi.org/10.99999/inv.7"))
        self.assertEqual((c["doi.right"], c["doi.wrong"]), (1, 0))


class Exits(unittest.TestCase):
    """0 nothing lost, 1 something lost, 2 no answer: a crash must never look like a loss, nor a closed pipe like a crash."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.good = self.dir / "good.jsonl"
        self.assertEqual(run("baseline", "perfect", "--run", "A", "--answers", EXAMPLE / "answers.jsonl", "--to", self.good).returncode, 0)

    def stopped(self, *args):
        done = run(*args)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        self.assertTrue(done.stderr.strip())

    def test_a_folder_that_cannot_be_made(self):
        self.stopped("score", "--answers", EXAMPLE / "answers.jsonl", "--to", self.good / "card", self.good)

    def test_a_result_that_cannot_be_written(self):
        self.stopped("compare", "--answers", EXAMPLE / "answers.jsonl", "--before", self.good, "--after", self.good, "--to", self.good / "x.json")

    def test_a_file_that_is_not_there(self):
        self.stopped("compare", "--answers", self.dir / "no.jsonl", "--before", self.good, "--after", self.good)
        self.stopped("check", "--answers", self.dir / "no.jsonl")

    def test_a_library_without_keys(self):
        library = self.dir / "library.jsonl"
        library.write_text('{"title":"Fog"}\n', encoding="utf-8")
        self.stopped("baseline", "nearest-title", "--run", "A", "--answers", EXAMPLE / "answers.jsonl", "--library", library, "--to", self.dir / "o.jsonl")

    def test_a_reader_that_stops_reading(self):
        lines = [json.loads(x) for x in self.good.read_text(encoding="utf-8").splitlines()]
        next(x for x in lines if x.get("paper") == "p001")["outline"].pop(0)
        bad = self.dir / "bad.jsonl"
        bad.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        for after, code in ((self.good, 0), (bad, 1)):
            p = subprocess.Popen([sys.executable, "-I", str(ROOT / "testset.py"), "compare", "--answers", str(EXAMPLE / "answers.jsonl"), "--before", str(self.good), "--after", str(after)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            p.stdout.close()
            said = p.stderr.read()
            p.stderr.close()
            self.assertEqual((p.wait(timeout=60), said), (code, b""))


class JunkTargets(unittest.TestCase):
    A = edition(dict(type="ref", text=RAIN, label="1"), dict(type="citation", text="[1]", to=["p001-ref-0001"]))

    def test_an_invented_entry_beside_the_right_one(self):
        def change(p):
            p["refs"].append({"id": "zz", "text": "Nobody wrote these words in any list at all"})
        def linked(p):
            change(p)
            p["links"][0]["to"].append("zz")
        self.assertEqual(guard(self.A, linked, change), 1)
        c = total(self.A, linked)
        self.assertEqual((c["citations.right"], c["citations.wrong"]), (1, 1))

    def test_a_piece_of_the_right_entry_costs_nothing_more(self):
        long = RAIN + " A second line of the same entry, which is printed below the first one."
        a = edition(dict(type="ref", text=long, label="1"), dict(type="citation", text="[1]", to=["p001-ref-0001"]))
        def cut(p):
            p["refs"][0]["text"] = long[:-12]
            p["refs"].append({"id": "zz", "text": long[-40:]})
            p["links"][0]["to"].append("zz")
        c = total(a, cut)
        self.assertEqual((c["citations.right"], c["citations.wrong"]), (1, 0))

    def test_an_invented_entry_in_place_of_the_right_one_is_one_fault(self):
        def change(p):
            p["refs"].append({"id": "zz", "text": "Nobody wrote these words in any list at all"})
            p["links"][0]["to"] = ["zz"]
        c = total(self.A, change)
        self.assertEqual((c["citations.right"], c["citations.wrong"]), (0, 0))
        self.assertEqual(guard(self.A, change), 1)


class MarksOnDamagedText(unittest.TestCase):
    def test_a_wrong_mark_beside_the_right_one(self):
        a = edition(dict(type="ref", text=RAIN), dict(type="ref", text="Dane P. Films and threads. Invented Press; 1994."),
                    dict(type="match", ref="p001-ref-0001", group="ordinary", A=side("AAAA1111"), B=side()))
        def damaged(*marks):
            def change(p):
                p["refs"][0]["text"] = RAIN[:34] + " " + "q" * 70
                p["marks"] = [{"ref": p["refs"][0]["id"], "items": list(m)} for m in marks]
            return change
        c = total(a, damaged(["AAAA1111"]))
        self.assertEqual(c["match.exact.ordinary.right"], 1)
        for marks in ((["AAAA1111"], ["ZZZZ9999"]), (["ZZZZ9999"], ["AAAA1111"])):
            c = total(a, damaged(*marks))
            self.assertEqual((c["match.exact.ordinary.right"], c["match.exact.ordinary.wrong"], c["marks.no_reference"]), (0, 1, 0), marks)
            self.assertEqual(guard(a, damaged(*marks), damaged(["AAAA1111"])), 1)


class NotOne(unittest.TestCase):
    """Verdict "none": what is really there is judged first, as if the look-alike did not exist; the look-alike gets what is left."""

    def test_a_none_may_do_without_its_page(self):
        a = open_edition(dict(type="heading", title="Methods", level=1, page=2))
        lines = [a.header, a.papers["p001"].info, *a.papers["p001"].items["heading"]]
        none = {"type": "heading", "id": "p001-hea-0002", "paper": "p001", "rev": 1, "verdict": "none", "status": "validated", "title": "Inv. Journal of Fog"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.jsonl"
            for item, fine in ((none, True), (dict(none, verdict="required"), False), (dict(none, verdict="optional"), False)):
                path.write_text("".join(json.dumps(x) + "\n" for x in [*lines, item]), encoding="utf-8")
                done = run("check", "--answers", path)
                self.assertEqual(done.returncode, 0 if fine else 1, done.stdout)
        a = files.make_answers([*lines, none])
        for page in (1, 9, None):
            self.assertEqual(guard(a, lambda p: p["outline"].append({"title": "Inv. Journal of Fog", "level": 1, "page": page})), 1, page)
        self.assertEqual(guard(a, lambda p: None), 0)

    def test_every_kind_without_a_page(self):
        cases = {"ref": (dict(text=BOX), "refs", {"id": "zz", "text": BOX, "page": 4}),
                 "caption": (dict(kind="figure", label="9", text="Fig. 9 of an advertisement for lamps"), "captions", {"id": "zz", "kind": "figure", "label": "9", "text": "Fig. 9 of an advertisement for lamps", "page": 4}),
                 "equation": (dict(label="77"), "equations", {"label": "(77)", "page": 4}),
                 "note": (dict(where="foot", text="Printed in the invented north on grey paper"), "notes", {"text": "Printed in the invented north on grey paper", "page": 4}),
                 "table": (dict(rows=[["running", "head"], ["of the", "journal"]]), "tables", {"page": 4, "rows": [["running", "head"], ["of the", "journal"]]}),
                 "affiliation": (dict(text="Fog Press, 5 Invented Street, Northtown"), "affiliations", {"id": "zz", "text": "Fog Press, 5 Invented Street, Northtown", "page": 4})}
        for kind, (item, where, shown) in cases.items():
            a = open_edition(dict(type="ref", text=RAIN))
            code = files.CODES[kind]
            x = {"type": kind, "id": f"p001-{code}-0009", "paper": "p001", "rev": 1, "verdict": "none", "status": "validated", **item}
            a = files.make_answers([a.header, a.papers["p001"].info, *a.papers["p001"].items["ref"], x])
            self.assertEqual(guard(a, lambda p: p.setdefault(where, []).append(shown)), 1, kind)

    def test_a_near_alike_one_on_another_page_takes_nothing(self):
        cases = [(dict(type="heading", title="Methods", level=1), dict(title="Method", level=1), lambda p: p["outline"][0].update(title="Method"), "outline.right"),
                 (dict(type="ref", text=RAIN), dict(text=RAIN.replace("cold", "cod")), lambda p: p["refs"][0].update(text=RAIN.replace("cold", "cod")), "refs.right"),
                 (dict(type="note", where="foot", text="The glass was cold and old"), dict(where="foot", text="The glass was cod and old"), lambda p: p["notes"][0].update(text="The glass was cod and old"), "notes.right")]
        for real, none, change, row in cases:
            for order in (1, -1):
                a = edition(*[dict(real, page=5), dict(none, type=real["type"], page=1, verdict="none")][::order])
                c = total(a, change)
                self.assertEqual((c[row], c[row.replace("right", "wrong")]), (1, 0), (real["type"], order))

    def test_marks_see_the_real_entry_first(self):
        real = dict(type="ref", text=RAIN, label="1", page=9)
        none = dict(type="ref", text=BOX, label="1", page=1, verdict="none")
        for order in ([real, none], [none, real]):
            for good in ((), ("AAAA1111",)):
                ref = f"p001-ref-000{1 + order.index(real)}"
                a = edition(*order, dict(type="match", ref=ref, group="ordinary", A=side(*good), B=side()))
                for place in ({"number": "1"}, {"number": "1", "page": 8}, {"number": "1", "page": 9}):
                    old = lambda p: p.update(marks=[{**place, "items": list(good)}] if good else [])
                    self.assertEqual(guard(a, lambda p: p.update(marks=[{**place, "items": ["ZZZZ9999"]}]), old), 1, (place, good))
                    if good:
                        self.assertEqual(total(a, old)["match.exact.ordinary.right"], 1, place)

    def test_a_part_of_a_none(self):
        a = open_edition(dict(type="ref", text=RAIN), dict(type="ref", verdict="none", text="Quill C. Fog at sea, 2020; Vole E. Fog on land, 2021",
                         parts=[{"part": "a", "text": "Quill C. Fog at sea, 2020"}, {"part": "b", "text": "Vole E. Fog on land, 2021"}]))
        self.assertEqual(guard(a, lambda p: p["refs"].append({"id": "zz", "text": "Quill C. Fog at sea, 2020"})), 1)

    def test_links_by_number_go_to_the_real_caption(self):
        a = edition(dict(type="caption", kind="figure", label="1", text="Fig. 1. Drops on glass.", page=9), dict(type="caption", kind="figure", label="1", text="Fig. 1. A lamp for sale.", page=2, verdict="none"),
                    dict(type="link", text="Fig. 1", to=["p001-cap-0001"], page=2))
        c = total(a, lambda p: p["links"][0].update(to=[{"kind": "figure", "label": "1"}]))
        self.assertEqual((c["links.right"], c["links.wrong"]), (1, 0))

    def test_a_citation_that_is_none_wants_no_link(self):
        a = open_edition(dict(type="ref", text=RAIN), dict(type="citation", text="(2009)", to=[], verdict="none"))
        self.assertEqual(guard(a, lambda p: p["links"].append({"page": 1, "text": "(2009)", "to": ["p001-ref-0001"]})), 1)

    def test_the_editor_is_no_author(self):
        name = {"family": "Vole", "given": "Edda"}
        a = open_edition(dict(type="author", name={"family": "Moss", "given": "Ada"}, to=[]), dict(type="author", name=name, to=[], verdict="none"))
        self.assertEqual(guard(a, lambda p: p["metadata"]["authors"].append(name)), 1)

    def test_a_title_as_top_entry_that_must_not_be_there(self):
        a = edition(dict(type="heading", title="Methods", level=1), dict(type="heading", title="Results", level=1, page=2), dict(type="heading", title="An invented paper", level=1, verdict="none"))
        def change(p):
            p["outline"] = [{"title": "An invented paper", "level": 1, "page": 1}] + [dict(x, level=2) for x in p["outline"]]
        c = total(a, change)
        self.assertEqual((c["outline.right"], c["outline.level"], c["outline.parent"], c["outline.wrong"]), (2, 2, 2, 1))

    def test_a_look_alike_needs_its_words(self):
        """Not the number alone, nor an address that is like it by half only."""
        a = open_edition(dict(type="ref", text=RAIN), dict(type="affiliation", text="Department of Physics, University of Oslo, Norway", verdict="none"))
        other = {"id": "zz", "text": "Department of Physics, University of Southport, Inventia", "page": 1}
        self.assertEqual(guard(a, lambda p: p.setdefault("affiliations", []).append(other)), 0)
        a = edition(dict(type="heading", title="***", level=1, verdict="none"))
        lines = [a.header, a.papers["p001"].info, *a.papers["p001"].items["heading"]]
        self.assertTrue(any("never recognised" in x for x in files.problems_in_answers(lines)))

    def test_taking_junk_out_does_not_move_the_levels(self):
        a = edition(dict(type="heading", title="Methods", level=1, page=2), dict(type="heading", title="Results", level=1, page=3), dict(type="heading", title="Journal of Drops", level=1, page=1, verdict="none"))
        top = [{"title": "An invented paper", "level": 1, "page": 1}]
        rest = [{"title": "Methods", "level": 2, "page": 2}, {"title": "Results", "level": 2, "page": 3}]
        junk = [{"title": "Journal of Drops", "level": 1, "page": 1}]
        self.assertEqual(guard(a, lambda p: p.update(outline=top + rest), lambda p: p.update(outline=top + junk + rest)), 0)
        self.assertEqual(guard(a, lambda p: p.update(outline=top + junk + rest), lambda p: p.update(outline=top + rest)), 1)

    def test_nothing_points_to_a_none(self):
        a = edition(dict(type="ref", text=BOX, verdict="none"), dict(type="citation", text="[1]", to=["p001-ref-0001"]))
        lines = [a.header, a.papers["p001"].info, *(x for kind in a.papers["p001"].items.values() for x in kind)]
        self.assertTrue(any("p001-cit-0001" in x for x in files.problems_in_answers(lines)))

    def test_real_ones_are_judged_as_if_no_none_existed(self):
        """Random outlines and lists: with look-alikes on pages where nothing is shown, everything said of the real ones stays the same."""
        rnd = random.Random(31)
        words = ["Methods", "Method", "Results", "Result", "Introduction", "Glass plates", "Glass plate", "Discussion"]
        entries = [f"{n} A. Slow drops on {w} stone. Inv Fluids. 2009;4:11." for n in ("Moss", "Most") for w in ("cold", "cod", "warm")]
        for turn in range(150):
            real = [dict(type="heading", title=rnd.choice(words), level=rnd.randint(1, 2), page=rnd.randint(2, 9)) for _ in range(rnd.randint(1, 5))]
            real += [dict(type="ref", text=rnd.choice(entries), page=rnd.randint(2, 9)) for _ in range(rnd.randint(1, 4))]
            none = [dict(type="heading", title=rnd.choice(words), level=1, page=1, verdict="none") for _ in range(rnd.randint(1, 3))]
            none += [dict(type="ref", text=rnd.choice(entries), page=1, verdict="none") for _ in range(rnd.randint(1, 2))]
            outline = [{"title": rnd.choice(words), "level": rnd.randint(1, 2), "page": rnd.randint(2, 9)} for _ in range(rnd.randint(1, 6))]
            refs = [{"id": f"r{n}", "text": rnd.choice(entries), "page": rnd.randint(2, 9)} for n in range(rnd.randint(1, 5))]
            seen = []
            for items in (real, real + none):
                a = edition(*items)
                x = score.score(a, outputs(a, lambda p: p.update(outline=copy.deepcopy(outline), refs=copy.deepcopy(refs)))[0])
                ids = {t["id"] for k in ("heading", "ref") for t in a.papers["p001"].items[k] if t["verdict"] == "required"}
                seen.append({k: v for k, v in x.items.items() if k[2] in ids})
            self.assertEqual(seen[0], seen[1], turn)


class Speed(unittest.TestCase):
    def test_a_long_list(self):
        rnd = random.Random(4)
        words = ["".join(rnd.choice("etaoinshrdlucmfw") for _ in range(rnd.randint(2, 9))) for _ in range(3000)]
        a = edition(*[dict(type="ref", text=" ".join(rnd.choice(words) for _ in range(24)), page=1 + n // 20) for n in range(400)])
        def change(p):
            for r in p["refs"]:
                r["text"] = r["text"][4:]
        start = time.perf_counter()
        c = total(a, change)
        self.assertEqual(c["refs.right"], 400)
        self.assertLess(time.perf_counter() - start, 8)

    def test_the_quick_way_finds_the_same(self):
        rnd = random.Random(5)
        def text():
            return "".join(rnd.choice("abcd") for _ in range(rnd.choice([1, 3, 8, 19, 21, 40, 90])))
        def spoiled(t):
            t = list(t)
            for _ in range(rnd.randint(0, 1 + len(t) // 3)):
                t.insert(rnd.randint(0, len(t)), rnd.choice("abcd")) if rnd.random() < 0.5 or not t else t.pop(rnd.randrange(len(t)))
            return "".join(t) or "a"
        for _ in range(60):
            truth = [[text() for _ in range(rnd.randint(1, 2))] for _ in range(6)]
            shown = [(spoiled(rnd.choice(rnd.choice(truth))), text()) for _ in range(6)]
            slow = {(i, j): best for i, a in enumerate(truth) for j, b in enumerate(shown) if (best := max(clean.similarity(x, y) for x in a for y in b)) >= 700000}
            self.assertEqual(score._near(truth, shown), slow)


if __name__ == "__main__":
    unittest.main()
