"""Files of the second draft, turned into this format: a perfect output stays perfect, and each fault stays a fault."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_command import run  # noqa: E402

from testset_tools import compare, convert, files, score  # noqa: E402

OLD = ROOT / "examples" / "second-draft"


def spoil(p, what):
    if what == "entry":
        p["refs"][1]["text"] = "Nothing of the kind"
    elif what == "mark":
        p["marks"][0]["items"] = ["ZZZZ9999"]
    elif what == "citation":
        p["links"][1]["to"] = [p["refs"][0]["id"]]
    elif what == "link to a caption":
        p["links"][4]["to"] = [p["captions"][1]["id"]]
    elif what == "link to an equation":
        p["links"].pop(6)
    elif what == "heading":
        p["outline"].pop(2)
    elif what == "caption":
        p["captions"][0]["label"] = "7"
    elif what == "equation":
        p["equations"][0]["page"] = 3
    elif what == "note":
        p["notes"].pop()
    elif what == "page label":
        p["pages"][1] = "9"
    elif what == "title":
        p["meta"]["title"] = "Something else entirely"
    elif what == "doi":
        p["meta"]["doi"] = "10.9999/other"
    elif what == "author":
        p["meta"]["authors"].pop()
    elif what == "joined":
        p["meta"]["authors"][0]["to"] = [p["meta"]["affiliations"][1]["id"]]
    elif what == "address":
        p["meta"]["affiliations"][0]["label"] = "z"
    elif what == "field":
        p["refs"][0]["fields"]["pages"] = "5-8"
    elif what == "cell":
        p["tables"][0]["cells"][3]["text"] = "15"


SPOILS = ("entry", "mark", "citation", "link to a caption", "link to an equation", "heading", "caption", "equation", "note", "page label", "title", "doi", "author", "joined", "address", "field", "cell")


class Convert(unittest.TestCase):
    def setUp(self):
        self.old = files.read_lines(OLD / "answers.jsonl")
        self.good = files.read_lines(OLD / "output-good-A.jsonl")

    def both(self, old=None, *outputs):
        new, papers, ids, lost = convert.answers(old or self.old, "2026-12-31")
        answers = files.make_answers(new)
        pages = {x["id"]: x["pages"] for x in new if x["type"] == "paper"}
        outs = []
        for o in outputs or [self.good]:
            made, _ = convert.output(o, papers, pages, new[0]["edition"])
            self.assertEqual(files.problems_in_output(made, answers), [])
            outs.append(files.Output(made[0], {x["paper"]: x for x in made[1:]}))
        return new, answers, outs, papers, ids, lost

    def test_the_command(self):
        with tempfile.TemporaryDirectory() as folder:
            done = run("convert", "--answers", OLD / "answers.jsonl", "--to", folder, "--date", "2026-12-31", OLD / "output-good-A.jsonl", OLD / "output-poor-A.jsonl")
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("not scored here", done.stdout)
            done = run("compare", "--answers", Path(folder) / "answers.jsonl", "--before", Path(folder) / "output-good-A.jsonl", "--after", Path(folder) / "output-poor-A.jsonl")
            self.assertEqual(done.returncode, 1, done.stderr)
            done = run("convert", "--answers", Path(folder) / "answers.jsonl", "--to", folder)
            self.assertEqual(done.returncode, 2)

    def test_never_over_the_old_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "answers.jsonl"
            data = (OLD / "answers.jsonl").read_bytes()
            path.write_bytes(data)
            self.assertEqual(run("convert", "--answers", path, "--to", folder).returncode, 2)
            self.assertEqual(path.read_bytes(), data)

    def test_a_perfect_output_stays_perfect(self):
        _, answers, (out,), *_ = self.both()
        result = score.score(answers, out, score.DRAFTS)
        # the old output marks exact works only, and gives the address in its first language only
        self.assertEqual({k[1] for k, v in result.items.items() if v != "right"}, {"record, any version or the book", "affiliation, form 2"})
        self.assertEqual(result.faults, [])
        rows = {k[1] for k in result.items}
        for row in ("reference", "doi", "url", "record, exact work", "heading level", "caption label", "equation", "note called", "page label", "metadata title", "author", "affiliation city", "corresponding", "table cells", "fields last_page"):
            self.assertIn(row, rows)

    def test_each_fault_is_seen(self):
        for what in SPOILS:
            bad = copy.deepcopy(self.good)
            spoil(bad[1], what)
            _, answers, (good, out), *_ = self.both(None, self.good, bad)
            result = compare.compare(answers, good, out)
            self.assertTrue(result["lost"] or result["new_faults"], what)

    def test_every_item_has_its_place(self):
        new, _, _, papers, ids, lost = self.both()
        self.assertEqual(files.problems_in_answers(new), [])
        without = [x for x in self.old[1:] if x["type"] != "paper" and x["id"] not in ids]
        self.assertEqual({x["type"] for x in without}, {"author-note", "contact", "page"})
        self.assertFalse(any(x.get("label") for x in without if x["type"] == "page"), "only pages without a printed label")
        self.assertEqual(sum(v for k, v in lost.items() if k.endswith("not scored here")), sum(x["type"] != "page" for x in without))
        self.assertEqual({x["id"] for x in new if "id" in x and x["type"] != "paper"}, set(ids.values()))

    def test_a_none(self):
        old = [*self.old, {"type": "heading", "id": "n1", "paper": "inv001", "status": "as-read", "source": {"program": "Example Reader", "version": "1", "date": "2026-12-30"}, "verdict": "none", "title": "Journal of Invented Drops"},
               {"type": "citation", "id": "n2", "paper": "inv001", "status": "draft", "verdict": "none", "page": 2, "text": "[1990]"}]
        shown, linked = copy.deepcopy(self.good), copy.deepcopy(self.good)
        shown[1]["outline"].insert(0, {"id": "zz", "title": "Journal of Invented Drops", "level": 1, "page": 3})
        linked[1]["links"].append({"page": 2, "text": "[1990]", "to": ["inv001-r1"]})
        new, answers, (good, a, b), *_ = self.both(old, self.good, shown, linked)
        self.assertEqual([x for x in new if x.get("verdict") == "none"][0].get("page"), None)
        self.assertEqual(compare.compare(answers, good, good)["new_faults"], [])
        for out in (a, b):
            self.assertTrue(compare.compare(answers, good, out)["new_faults"])

    def test_names(self):
        for text, want in (("Ada Moss", ("Moss", "Ada")), ("Moss, Ada", ("Moss", "Ada")), ("Moss A", ("Moss", "A")), ("Moss A.B.", ("Moss", "A.B.")), ("Jan van der Berg", ("van der Berg", "Jan")), ("Moss", ("Moss", None)), ("王五", ("王五", None))):
            got = convert.person(text)
            self.assertEqual((got["family"], got.get("given")), want)
        names = convert._paper_names(["p001", "10.1/a", "x001", "b"])
        self.assertEqual((names["p001"], names["x001"], len(set(names.values()))), ("p001", "x001", 4))

    def test_cells(self):
        cells = [{"row": 1, "col": 1, "text": "a", "colspan": 2}, {"row": 2, "col": 1, "text": "b", "rowspan": 2}, {"row": 2, "col": 2, "text": "c"}, {"row": 3, "col": 3, "text": "d"}]
        self.assertEqual(convert.rows(cells), [[{"text": "a", "colspan": 2}, {"text": ""}], [{"text": "b", "rowspan": 2}, {"text": "c"}, {"text": ""}], [{"text": ""}, {"text": "d"}]])


class Licence(unittest.TestCase):
    def test_a_licence_from_a_record(self):
        from test_review import edition
        def problems(**paper):
            a = edition(**paper)
            return [x for x in files.problems_in_answers([a.header, a.papers["p001"].info, *a.papers["p001"].items["complete"]]) if "record" in x]
        record = {"url": "https://example.org/r.json", "words": "license_code: CC BY", "read_at": "2026-12-30 03:53"}
        self.assertEqual(problems(), [])
        self.assertEqual(problems(licence_from="record", licence_record=record, url="https://example.org/p"), [])
        for bad in (dict(licence_from="record", url="u"), dict(licence_record=record), dict(licence_from="record", licence_record=record)):
            self.assertTrue(problems(**bad), bad)


if __name__ == "__main__":
    unittest.main()
