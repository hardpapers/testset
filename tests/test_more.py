"""What errors cost in equations, notes, metadata, fields of a reference, table cells and links to equations and sections."""
import copy
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from testset_tools import baselines, card, compare, files, more, score  # noqa: E402

EXAMPLE = ROOT / "examples" / "invented"
EVERYTHING = files.read_answers(EXAMPLE / "answers.jsonl")
ANSWERS = files.only_group(EVERYTHING, "drawn")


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
        for row in ("equations", "notes", "tables", "cells", "part_links"):
            self.assertGreater(c[row + ".required"], 0, row)
            self.assertEqual((c[row + ".right"], c[row + ".wrong"]), (c[row + ".required"], 0), row)
        for name in ("title", "doi"):
            self.assertGreater(c[f"metadata.{name}.required"], 0, name)
            self.assertEqual((c[f"metadata.{name}.right"], c[f"metadata.{name}.wrong"]), (c[f"metadata.{name}.required"], 0), name)
        self.assertEqual(c["fields.title.right"], c["fields.title.required"])
        self.assertEqual(sum(c[f"fields.{f}.wrong"] for f in more.FIELDS), 0)
        self.assertEqual(c["equations.place"], c["equations.placed"])
        self.assertEqual((c["notes.mark"], c["notes.page"], c["notes.called"]), (c["notes.right"],) * 3)

    # equations
    def test_equation_missed_or_wrong(self):
        gone = self.p["equations"].pop(0)
        self.assertEqual(self.moved(), {"equations.right": -1, "equations.shown": -1, "equations.placed": -1, "equations.place": -1})
        self.p["equations"].insert(0, dict(gone, label="7"))
        got = self.moved()
        self.assertEqual((got["equations.right"], got.get("equations.wrong", 0)), (-1, 0), "seen at its place, but with a wrong number: one error")
        self.p["equations"][0]["label"] = gone["label"]
        self.p["equations"].append({"page": 1, "label": "9", "box": [1, 1, 50, 20]})
        self.assertEqual(self.moved(), {"equations.shown": 1, "equations.wrong": 1})

    def test_equation_on_a_wrong_page(self):
        self.p["equations"][0]["page"] = 4
        got = self.moved()
        self.assertEqual((got["equations.right"], got.get("equations.wrong", 0)), (-1, 0))

    def test_place_of_an_equation(self):
        x1, y1, x2, y2 = self.p["equations"][0]["box"]
        self.p["equations"][0]["box"] = [x1, y1, (x1 + x2) / 2, y2]
        self.assertEqual(self.moved(), {}, "with or without the number at the end of the line")
        self.p["equations"][0]["box"] = [0, 0, 600, 800]
        self.assertEqual(self.moved(), {"equations.place": -1}, "a whole page is no place")
        del self.p["equations"][0]["box"]
        self.assertEqual(self.moved(), {"equations.place": -1, "equations.placed": -1}, "a program without places loses nothing else")

    def test_equation_without_number_is_set_aside(self):
        self.p["equations"].append({"page": 3})
        self.assertEqual(self.moved(), {"equations.shown": 1, "equations.aside": 1})

    # notes
    def test_note_errors(self):
        n = next(x for x in self.p["notes"] if x["mark"] == "†")
        n["mark"] = "‡"
        self.assertEqual(self.moved(), {"notes.mark": -1})
        n["mark"], n["called"] = "†", 3
        self.assertEqual(self.moved(), {"notes.called": -1})
        n["called"] = 2
        n["text"] = "The glass"
        self.assertEqual(self.moved()["notes.right"], -1)
        self.p["notes"].remove(n)
        self.p["notes"].append({"mark": "9", "page": 2, "text": "This sentence of the article is no note at all."})
        got = self.moved()
        self.assertEqual((got["notes.right"], got["notes.wrong"]), (-1, 1))

    def test_note_with_its_mark_in_the_text(self):
        n = next(x for x in self.p["notes"] if x["mark"] == "†")
        n["text"] = "† " + n["text"]
        self.assertEqual(self.moved(), {})

    def test_address_of_an_author_is_set_aside(self):
        self.p["notes"].append({"mark": "*", "page": 1, "text": "Address: Invented University, Department of Drops."})
        self.assertEqual(self.moved(), {"notes.shown": 1, "notes.aside": 1})

    # metadata
    def test_metadata(self):
        m = self.p["metadata"]
        m["title"] = "J Invented Fluids"
        self.assertEqual(self.moved(), {"metadata.title.right": -1, "metadata.title.wrong": 1})
        del m["title"]
        self.assertEqual(self.moved(), {"metadata.title.right": -1})
        self.setUp()
        self.p["metadata"]["doi"] = "https://doi.org/10.99999/JIF.2020.0011"
        self.assertEqual(self.moved(), {})
        self.out.papers["p002"]["metadata"]["doi"] = "10.99999/not.printed"
        self.assertEqual(self.moved(), {"metadata.doi.wrong": 1})

    def test_authors(self):
        self.p["metadata"]["authors"] = ["Vale, M.", "Voss, T."]
        got = self.moved()
        self.assertEqual((got.get("authors.right", 0), got["authors.wrong"]), (0, 1))

    def test_names(self):
        vale = {"family": "Vale", "given": "Mira"}
        for shown in ("Mira Vale", "Vale M", "Vale, M.", "M. Vale", "VALE", {"family": "Vale", "given": "M."}):
            self.assertTrue(more.same_name(vale, shown), shown)
        for shown in ("Tom Vale", "Mira", "Valentin M", {"family": "Mira", "given": "Vale"}):
            self.assertFalse(more.same_name(vale, shown), shown)
        self.assertTrue(more.same_name({"family": "van der Berg", "given": "J"}, "J. van der Berg"))
        self.assertTrue(more.same_name({"family": "van der Berg", "given": "J"}, {"family": "Berg", "given": "J. van der"}))
        self.assertTrue(more.same_name({"family": "王", "given": "五"}, "王五"))
        self.assertTrue(more.same_name({"name": "Invented Bureau of Weights"}, "Invented Bureau of Weights."))

    # fields of a reference
    def test_fields(self):
        r = next(x for x in self.p["refs"] if x.get("label") == "1")
        r["fields"]["year"] = "2010"
        self.assertEqual(self.moved(), {"fields.year.right": -1, "fields.year.wrong": 1})
        r["fields"]["year"] = "2009"
        del r["fields"]["volume"]
        self.assertEqual(self.moved(), {"fields.volume.right": -1})
        r["fields"].update(volume="3", publisher="Invented Press")
        self.assertEqual(self.moved(), {"fields.publisher.wrong": 1}, "a publisher that is not printed")
        del r["fields"]["publisher"]
        r["fields"]["authors"] = [{"family": "Voss"}, {"family": "Aldenham"}]
        self.assertEqual(self.moved(), {}, "each author is looked for by itself")

    def test_fields_of_an_entry_that_was_not_read(self):
        self.p["refs"] = [x for x in self.p["refs"] if x.get("label") != "1"]
        got = self.moved()
        self.assertLess(got["fields.title.required"], 0)
        self.assertFalse([k for k in got if k.startswith("fields.") and k.endswith(".wrong")])
        self.assertEqual(got["fields.unread"], 1)

    def test_last_page_shortened_or_whole(self):
        self.assertTrue(more.same_field("last_page", "9", "509", {"first_page": "501"}))
        self.assertTrue(more.same_field("last_page", "509", "9", {"first_page": "501"}))
        self.assertFalse(more.same_field("last_page", "9", "519", {"first_page": "501"}))
        self.assertTrue(more.same_field("year", "2004a", "2004", {}))

    # tables
    def test_table_not_found_counts_once(self):
        cells = self.before["cells.required"]
        self.p["tables"] = []
        got = self.moved()
        self.assertEqual((got["tables.right"], got["cells.required"], got["cells.right"]), (-1, -cells, -cells))

    def test_wrong_number_in_a_cell(self):
        rows = self.p["tables"][0]["rows"]
        rows[-1][-1] = {"text": "1.2"}
        got = self.moved()
        self.assertEqual((got["cells.right"], got["cells.wrong"]), (-2, 2), "−1.2 is not 1.2: wrong beside its left and its upper neighbour")

    def test_two_columns_run_together(self):
        for row in self.p["tables"][0]["rows"]:
            row[:] = [{"text": " ".join(c["text"] for c in row)}]
        got = self.moved()
        self.assertEqual(got["cells.right"], -self.before["cells.right"])
        self.assertGreater(got["cells.wrong"], 0)

    def test_neighbours(self):
        rows = [[{"text": "Speed", "colspan": 2}], ["slow", "fast"], ["1", ""], ["2", "3"]]
        self.assertEqual(sorted(more.neighbours(rows)), sorted([("speed", "slow", "below"), ("speed", "fast", "below"), ("slow", "fast", "right"),
                                                                ("slow", "1", "below"), ("1", "2", "below"), ("2", "3", "right"), ("fast", "3", "below")]))
        self.assertEqual(more.neighbours([["a", {"text": "b", "rowspan": 2}], ["c"]]), more.neighbours([[{"text": "a"}, {"text": "b", "rowspan": 2}], ["c"]]))
        self.assertIn(("c", "b", "right"), more.neighbours([["a", {"text": "b", "rowspan": 2}], ["c"]]))
        self.assertEqual(more.neighbours([]), [])

    # links to equations and sections
    def test_part_links(self):
        self.p["links"] = [x for x in self.p["links"] if x["text"] != "Eq. (1)"]
        self.assertEqual(self.moved(), {"part_links.right": -1, "part_links.shown": -1})
        self.p["links"].append({"page": 3, "text": "Eq. (1)", "to": [{"kind": "equation", "label": "2"}]})
        self.assertEqual(self.moved(), {"part_links.right": -1, "part_links.wrong": 1})
        self.p["links"][-1]["to"] = [{"kind": "equation", "label": "1"}]
        self.p["links"].append({"page": 3, "text": "Results", "to": [{"kind": "section", "label": "3"}]})
        self.assertEqual(self.moved(), {"part_links.shown": 1, "part_links.wrong": 1})

    def test_features_are_apart(self):
        for f in ("equations", "notes", "metadata", "fields", "tables", "part_links"):
            del self.out.header["features"][f]
        c = score.score(ANSWERS, self.out).total()
        self.assertFalse([k for k in c if k.split(".")[0] in ("equations", "notes", "metadata", "fields", "tables", "cells", "part_links")])


def spoil(paper, rng):
    """Any mixture of faults in the new kinds."""
    for name in ("equations", "notes", "tables", "links"):
        things = paper[name]
        for _ in range(rng.randrange(4)):
            if not things:
                break
            x = copy.deepcopy(rng.choice(things))
            what = rng.randrange(5)
            if what == 0:
                things.remove(rng.choice(things))
            elif what == 1:
                things.append(x)
            elif what == 2:
                things.append(dict(x, page=rng.randint(1, 3)))
            elif what == 3:
                x.pop(rng.choice([k for k in x if k in ("box", "label", "mark", "called")] or ["none"]), None)
                things.append(x)
            elif "label" in x:
                things.append(dict(x, label=rng.choice(["1", "2", "3"])))
            elif "rows" in x:
                x["rows"].pop()
                things.append(x)
            elif "mark" in x:
                things.append(dict(x, mark=rng.choice("12†"), text=rng.choice(things).get("text", "")))
    for r in paper["refs"]:
        if "fields" in r and rng.random() < 0.5:
            r["fields"].pop(rng.choice(sorted(r["fields"])))
        if "fields" in r and rng.random() < 0.3:
            r["fields"]["authors"] = [{"family": rng.choice(["Voss", "Dane", "Orlo"])} for _ in range(rng.randrange(4))]


class AnyOutput(unittest.TestCase):
    def test_sums_and_order(self):
        for seed in range(300):
            rng = random.Random(seed)
            out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
            for p in out.papers.values():
                spoil(p, rng)
            c = score.score(ANSWERS, out).total()
            for row in ("equations", "notes", "tables", "part_links"):
                self.assertLessEqual(c[row + ".right"], c[row + ".required"], (seed, row))
                self.assertLessEqual(c[row + ".right"] + c[row + ".wrong"] + c[row + ".aside"], c[row + ".shown"], (seed, row))
            self.assertLessEqual(c["cells.right"], c["cells.required"], seed)
            self.assertLessEqual(c["equations.place"], c["equations.placed"], seed)
            for f in more.FIELDS:
                self.assertLessEqual(c[f"fields.{f}.right"], c[f"fields.{f}.required"], (seed, f))
            for p in out.papers.values():
                for name in ("refs", "equations", "notes", "tables", "links", "captions"):
                    rng.shuffle(p[name])
            self.assertEqual({k: v for k, v in c.items() if v}, {k: v for k, v in score.score(ANSWERS, out).total().items() if v}, f"another order, seed {seed}")

    def test_what_was_solved_and_is_lost(self):
        old = baselines.perfect(ANSWERS, "A")
        new = copy.deepcopy(old)
        p = new.papers["p001"]
        p["equations"].pop(0)
        p["notes"][0]["mark"] = "‡"
        p["tables"][0]["rows"][1][1] = {"text": "41"}
        next(r for r in p["refs"] if r.get("label") == "1")["fields"]["year"] = "2010"
        p["metadata"]["doi"] = "10.99999/other"
        lost = {(x["row"], x["item"]) for x in compare.compare(ANSWERS, old, new)["lost"]}
        self.assertEqual(lost, {("equation", "p001-equ-0001"), ("note mark", "p001-not-0002"), ("table cells", "p001-tab-0001"),
                                ("fields year", "p001-fie-0001"), ("metadata doi", "p001-met-0001")})

    def test_an_older_output_without_the_new_kinds(self):
        old = baselines.perfect(ANSWERS, "A")
        for f in ("equations", "notes", "metadata", "fields", "tables", "part_links"):
            del old.header["features"][f]
        result = compare.compare(ANSWERS, old, baselines.perfect(ANSWERS, "A"))
        self.assertEqual((result["lost"], result["new_faults"]), ([], []))


class Card(unittest.TestCase):
    def cells(self, answers, group="drawn", accept=("validated",)):
        outs = {r: baselines.perfect(answers, r) for r in ("A", "B", "C1", "C2")}
        made = card.make(answers, {r: score.score(answers, o, accept) for r, o in outs.items()}, outs, {}, {}, accept)
        return {r["row"]: r["cells"] for g in made["groups"] if g["id"] == group for r in g["rows"]}

    def test_a_kind_without_validated_items_says_so(self):
        answers = copy.deepcopy(EVERYTHING)
        for p in answers.papers.values():
            for x in p.items["equation"]:
                x["status"] = "confirmed"
        rows = {k: v for k, v in self.cells(answers).items() if "equations" in k.lower() and "links" not in k.lower()}
        self.assertGreaterEqual(len(rows), 4)
        for name, cells in rows.items():
            self.assertEqual({c.get("state") for c in cells.values()}, {"no validated items yet"}, name)
        trial = self.cells(answers, accept=score.DRAFTS)
        self.assertTrue(any("of" in c for name in rows for c in trial[name].values()))

    def test_all_kinds_in_the_example_have_a_figure(self):
        for name, cells in self.cells(EVERYTHING).items():
            self.assertFalse([c for c in cells.values() if c.get("state") == "no validated items yet"], name)

    def test_feature_not_stated(self):
        outs = {r: baselines.nothing(ANSWERS, r) for r in ("A", "B", "C1", "C2")}
        for o in outs.values():
            o.header["features"].pop("equations", None)
        made = card.make(ANSWERS, {r: score.score(ANSWERS, o) for r, o in outs.items()}, outs, {}, {}, ("validated",))
        states = {c["state"] for g in made["groups"] for r in g.get("rows", []) if "equations found" in r["row"] for c in r["cells"].values()}
        self.assertEqual(states, {"not stated"})


class Files(unittest.TestCase):
    def test_faults_are_named(self):
        def find(lines, typ, n=0):
            return [x for x in lines if x["type"] == typ][n]
        cases = {"rows of different length": lambda x: find(x, "table")["rows"][0].pop(),
                 "a second metadata": lambda x: x.append(dict(find(x, "metadata"), id="p001-met-0009")),
                 "a second fields": lambda x: x.append(dict(find(x, "fields"), id="p001-fie-0009")),
                 "called on page": lambda x: find(x, "note").update(called=99)}
        for words, change in cases.items():
            lines = files.read_lines(EXAMPLE / "answers.jsonl")
            change(lines)
            self.assertTrue(any(words in p for p in files.problems_in_answers(lines)), words)


if __name__ == "__main__":
    unittest.main()
