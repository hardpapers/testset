"""Faults found by an independent review on 29 December 2026. Each test failed before its repair."""
import copy
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from testset_tools import baselines, card, clean, files, score  # noqa: E402

EXAMPLE = ROOT / "examples" / "invented"
ANSWERS = files.only_group(files.read_answers(EXAMPLE / "answers.jsonl"), "drawn")


def edition(*items, pages=30, **paper):
    """A small invented edition of one paper, everything validated."""
    info = {"type": "paper", "id": "p001", "group": "g", "title": "An invented paper", "level": 1, "structure": True, "pages": pages,
            "licence": "invented", "sha256": "0" * 64, **paper}
    lines = [{"type": "header", "format": "testset-answers/1", "edition": "x", "date": "2027-01-01",
              "groups": [{"id": "g", "kind": "drawn", "shared": True}]}, info]
    count = {}
    everything = [dict(type="complete", of=k) for k in ("ref", "citation", "heading", "caption", "link")] + list(items)
    for x in everything:
        code = files.CODES[x["type"]]
        count[code] = count.get(code, 0) + 1
        lines.append({"id": f"p001-{code}-{count[code]:04d}", "paper": "p001", "rev": 1, "verdict": "required", "status": "validated",
                      **({"page": 1} if x["type"] not in ("complete", "match") else {}), **x})
    return files.make_answers(lines)


def side(*same, version=(), book=()):
    return {"same": list(same), "version": list(version), "book": list(book)}


def total(answers, change=lambda p: None, run="A", features=()):
    out = copy.deepcopy(baselines.perfect(answers, run))
    out.header["features"].update(features)
    change(out.papers["p001"])
    return score.score(answers, out).total()


TWIN = ["Voss T, Aldenham R. Inv Rev Lett. 2012;108:204501.", "Voss T, Aldenham R. Inv Rev Lett. 2013;110:104502."]


class Links(unittest.TestCase):
    def test_range_as_one_link_for_each_target(self):
        def change(p):
            link = next(x for x in p["links"] if x["text"] == "[2-5]")
            p["links"].remove(link)
            p["links"] += [dict(link, to=[t]) for t in link["to"]]
        c = total(ANSWERS, change)
        self.assertEqual((c["citations.right"], c["citations.wrong"]), (c["citations.required"], 0))

    def test_foreign_figure_does_not_take_a_real_place(self):
        a = edition(dict(type="caption", kind="figure", label="2", text="Fig. 2. Drops."),
                    dict(type="link", text="Fig. 2 of Orlo [3]", to=[]), dict(type="link", text="Fig. 2a", to=["p001-cap-0001"]))
        c = total(a, lambda p: p.update(links=[{"page": 1, "text": "Fig. 2", "to": ["p001-cap-0001"]}]))
        self.assertEqual((c["links.right"], c["links.wrong"]), (1, 0))

    def test_links_by_number_without_the_caption_feature(self):
        def change(p):
            p["captions"] = []
            for link in p["links"]:
                link["to"] = [{"kind": "table" if "Table" in link["text"] else "figure", "label": "2" if t.endswith("2") else "1"}
                              if "-cap-" in t else t for t in link["to"]]
        c = total(ANSWERS, change, features={"captions": "no such feature"})
        self.assertEqual((c["links.right"], c["links.required"], c["links.wrong"], c["links.unread"]), (4, 4, 0, 0))

    def test_label_of_a_figure_keeps_its_dots(self):
        a = edition(dict(type="caption", kind="figure", label="1.12", text="Fig. 1.12. Drops."),
                    dict(type="caption", kind="figure", label="11.2", text="Fig. 11.2. Threads and films.", page=9),
                    dict(type="link", text="Fig. 11.2", to=["p001-cap-0002"], page=9))
        c = total(a, lambda p: p["links"][0].update(to=[{"kind": "figure", "label": "11.2"}]))
        self.assertEqual((c["links.right"], c["links.wrong"]), (1, 0))

    def test_figure_one_of_each_chapter(self):
        a = edition(dict(type="caption", kind="figure", label="1", text="Fig. 1. Drops.", page=2),
                    dict(type="caption", kind="figure", label="1", text="Fig. 1. Threads and films.", page=20),
                    dict(type="link", text="Fig. 1", to=["p001-cap-0002"], page=19))
        c = total(a, lambda p: p["links"][0].update(to=[{"kind": "figure", "label": "1"}]))
        self.assertEqual((c["links.right"], c["links.wrong"]), (1, 0))


class Entries(unittest.TestCase):
    def test_a_repeated_entry_does_not_stand_for_its_missing_twin(self):
        a = edition(*[dict(type="ref", text=t) for t in TWIN])
        c = total(a, lambda p: p["refs"][1].update(text=TWIN[0]))
        self.assertEqual((c["refs.right"], c["refs.wrong"]), (1, 1))

    def test_right_mark_on_the_second_copy_is_not_punished(self):
        a = edition(*[dict(type="ref", text=t) for t in TWIN],
                    dict(type="match", ref="p001-ref-0001", group="ordinary", A=side("AAAA1111"), B=side()),
                    dict(type="match", ref="p001-ref-0002", group="ordinary", A=side(), B=side()))
        def change(p):
            p["refs"].append(dict(p["refs"][0], id="x"))
            p["marks"].append({"ref": "x", "items": ["AAAA1111"]})
        c = total(a, change)
        self.assertEqual((c["match.exact.ordinary.right"], c["match.exact.ordinary.false"], c["marks.no_reference"]), (1, 0, 0))

    def test_same_work_in_two_lists_is_told_apart_by_the_page(self):
        text = "Dane P. Films and threads. Invented Press; 1994."
        a = edition(dict(type="ref", text=text, page=10, label="1"), dict(type="ref", text=text, page=20, label="1"),
                    dict(type="citation", text="[1]", page=3, to=["p001-ref-0001"]), dict(type="citation", text="[1]", page=13, to=["p001-ref-0002"]))
        c = total(a, lambda p: p["refs"].reverse())
        self.assertEqual((c["citations.right"], c["citations.wrong"]), (2, 0))
        c = total(a, lambda p: (p["refs"].pop(0), p["links"].pop(0)))
        self.assertEqual((c["citations.right"], c["citations.wrong"], c["citations.unread"]), (1, 0, 1))

    def test_parts_are_tried_before_the_whole(self):
        long = "K. Orlo, A very long invented title about the colour of thin films and what becomes of it when the light changes in the evening, Inv. Chem. 2001, 7, 11"
        short = "P. Dane, Inv. Chem. 2003, 9, 40"
        a = edition(dict(type="ref", text=f"(a) {long}; (b) {short}.", parts=[{"part": "a", "text": long}, {"part": "b", "text": short}]),
                    dict(type="match", ref="p001-ref-0001", part="a", group="ordinary", A=side("AAAA1111"), B=side()),
                    dict(type="match", ref="p001-ref-0001", part="b", group="ordinary", A=side("BBBB1111"), B=side()))
        c = total(a, lambda p: p.update(refs=[{"id": "a", "text": long}, {"id": "b", "text": short}],
                                        marks=[{"ref": "a", "items": ["AAAA1111"]}, {"ref": "b", "items": ["BBBB1111"]}]))
        self.assertEqual((c["refs.right"], c["refs.wrong"], c["match.exact.ordinary.right"], c["marks.no_reference"]), (1, 0, 2, 0))
        c = total(a)
        self.assertEqual((c["refs.right"], c["refs.wrong"], c["match.exact.ordinary.right"]), (1, 0, 2), "and given whole it is still right")

    def test_label_with_spaces(self):
        a = edition(dict(type="ref", text="Vale M. Rivers. Invented; 1998.", label="Vale et al., 1998"))
        c = total(a, lambda p: p.update(refs=[{"id": "x", "text": "[Vale et al., 1998] Vale M. Rivers. Invented; 1998."}]))
        self.assertEqual((c["refs.right"], c["refs.wrong"]), (1, 0))


class Identifiers(unittest.TestCase):
    def bare(self, a):
        return total(a, lambda p: [r.pop("doi") + r.pop("url") for r in p["refs"]])

    def test_chinese_full_stop_after_a_doi(self):
        a = edition(dict(type="ref", text="王五. 液滴的虚构研究. 虚构流体, 2009, 3: 5-9. DOI:10.99999/jif.2009.001。", dois=["10.99999/jif.2009.001"]))
        c = self.bare(a)
        self.assertEqual((c["doi.right"], c["doi.wrong"]), (1, 0))
        self.assertEqual(clean.dois("见10.99999/jif.1。另见"), ["10.99999/jif.1"])

    def test_address_without_http(self):
        a = edition(dict(type="ref", text="Invented Bureau. Table of densities. invented-bureau.example/data/tables.", urls=["invented-bureau.example/data/tables"]))
        c = self.bare(a)
        self.assertEqual((c["url.right"], c["url.wrong"]), (1, 0))
        c = total(a, lambda p: p.update(refs=[{"id": "x", "text": "Invented Bureau. Table of densities. invented-bureau.example/data/ tables."}]))
        self.assertEqual(c["url.right"], 0, "a cut address is still broken")

    def test_two_dois(self):
        a = edition(dict(type="ref", text="Vale M. Rivers and rain. doi:10.99999/a.1 doi:10.99999/b.2", dois=["10.99999/a.1", "10.99999/b.2"]))
        for c in (total(a), self.bare(a)):
            self.assertEqual((c["doi.right"], c["doi.printed"], c["doi.wrong"]), (2, 2, 0))


class Marks(unittest.TestCase):
    def test_order_and_number_of_marks_do_not_matter(self):
        right, wrong = {"ref": "p001-ref-0001", "items": ["ALDE2009"]}, {"ref": "p001-ref-0001", "items": ["NEAR0001"]}
        both = {"ref": "p001-ref-0001", "items": ["ALDE2009", "NEAR0001"]}
        results = [total(ANSWERS, lambda p, m=m: p.update(marks=m))["match.exact.ordinary.wrong"] for m in ([right, wrong], [wrong, right], [both])]
        self.assertEqual(results, [1, 1, 1])
        c = total(ANSWERS, lambda p: p["marks"].append(right))
        self.assertEqual(c["match.exact.ordinary.wrong"], 0, "the same right mark twice is right")

    def test_one_mark_for_each_work_of_a_note(self):
        a = edition(dict(type="ref", text="Orlo, The colour of thin films, 2001; Dane, Rings left by coffee, 2003.",
                         parts=[{"part": "a", "text": "Orlo, The colour of thin films, 2001"}, {"part": "b", "text": "Dane, Rings left by coffee, 2003"}]),
                    dict(type="match", ref="p001-ref-0001", part="a", group="ordinary", A=side("AAAA1111"), B=side()),
                    dict(type="match", ref="p001-ref-0001", part="b", group="ordinary", A=side("BBBB1111"), B=side()))
        c = total(a, lambda p: p.update(marks=[{"ref": "p001-ref-0001", "items": ["AAAA1111"]}, {"ref": "p001-ref-0001", "items": ["BBBB1111"]}]))
        self.assertEqual((c["match.exact.ordinary.right"], c["match.exact.ordinary.missed"]), (2, 0))

    def test_ambiguous_number_needs_a_page(self):
        a = edition(dict(type="ref", text="Orlo K. Thin films.", label="3", page=10), dict(type="ref", text="Dane P. Coffee rings.", label="3", page=20))
        out = baselines.perfect(a, "A")
        out.papers["p001"]["marks"] = [{"number": "3", "items": ["AAAA1111"]}]
        lines = [out.header, *out.papers.values()]
        self.assertTrue(any("needs a page" in p for p in files.problems_in_output(lines, a)))
        out.papers["p001"]["marks"][0]["page"] = 20
        self.assertEqual(files.problems_in_output(lines, a), [])

    def test_number_with_the_page_where_the_entry_goes_on(self):
        c = total(ANSWERS, lambda p: p["marks"].__setitem__(0, {"number": "1", "page": 4, "items": ["ALDE2009"]}))
        self.assertEqual((c["match.exact.ordinary.right"], c["marks.no_reference"]), (2, 0))

    def test_place_without_regions_leaves_the_paper_out(self):
        c = total(ANSWERS, lambda p: p.update(marks=[{"page": 3, "box": [1, 1, 9, 9], "items": ["ALDE2009"]}]))
        for g in score.GROUPS:
            for outcome in ("right", "missed", "wrong", "false", "silent"):
                if g != "lookalike":  # the other paper has only look-alikes and one ordinary work
                    self.assertLessEqual(c[f"match.exact.{g}.{outcome}"], 1)
        self.assertEqual(c["marks.no_place"], 1)
        self.assertEqual(c["match.exact.ordinary.no_place"], 3)

    def test_empty_paper_is_a_failed_paper(self):
        def run(value):
            out = copy.deepcopy(baselines.perfect(ANSWERS, "A"))
            out.papers["p002"] = value
            return score.score(ANSWERS, out).total()
        self.assertEqual(run({"paper": "p002", "status": "ok"}), run({"paper": "p002", "status": "failed"}))
        self.assertEqual(run({"paper": "p002", "status": "ok", "refs": [], "page_labels": [None, None, None]}), run({"paper": "p002", "status": "failed"}))

    def test_silence_on_an_entry_that_was_not_read_is_no_merit(self):
        c = total(ANSWERS, lambda p: p.update(refs=[r for r in p["refs"] if r["label"] != "5"]))
        self.assertEqual((c["match.exact.damaged.silent"], c["match.exact.damaged.unread"]), (0, 1))


class Structure(unittest.TestCase):
    def test_caption_without_a_number(self):
        c = total(edition(dict(type="caption", kind="figure", text="A drop on warm glass, seen from the side.")))
        self.assertEqual((c["captions.right"], c["captions.required"]), (1, 1))

    def test_kind_of_a_caption_is_checked(self):
        rules = files.load_schema("output")
        from testset_tools import schema
        line = {"paper": "p001", "status": "ok", "captions": [{"id": "c", "kind": "Figure", "page": 1, "text": "x"}]}
        self.assertTrue(schema.errors(line, rules))

    def test_numbered_twin_headings(self):
        a = edition(dict(type="heading", title="Experiment 1", level=1), dict(type="heading", title="Experiment 2", level=1))
        c = total(a, lambda p: p["outline"][1].update(title="Experiment 1"))
        self.assertEqual((c["outline.right"], c["outline.wrong"]), (1, 1))


class Cleaning(unittest.TestCase):
    def test_signs_of_other_scripts_are_letters(self):
        for a, b in (("की", "का"), ("कल", "कला"), ("มือ", "มอ"), ("が", "か"), ("й", "и")):
            self.assertNotEqual(clean.letters(a), clean.letters(b), (a, b))
        self.assertEqual(clean.letters("Müller ἀρχή"), clean.letters("Muller αρχη"))
        self.assertEqual(clean.letters("ёлка"), clean.letters("елка"), "both spellings are used in print")


class Card(unittest.TestCase):
    """No error that is counted may be missing from the card."""

    def rows(self, change, run_b=False):
        outs = {r: copy.deepcopy(baselines.perfect(ANSWERS, r)) for r in ("A", "B", "C1", "C2")}
        change(outs["A"].papers["p001"])
        results = {r: score.score(ANSWERS, o) for r, o in outs.items()}
        made = card.make(ANSWERS, results, outs, {}, {}, ("validated",))
        return {r["row"]: r["cells"]["Level 1"] for r in made["groups"][0]["rows"]}

    def changed(self, change):
        before, after = self.rows(lambda p: None), self.rows(change)
        return [name for name in before if before[name] != after[name]]

    def test_every_error_moves_a_row(self):
        def mark(label, key, **more):
            def change(p):
                ref = next(r["id"] for r in p["refs"] if r["label"] == label)
                p["marks"] = [m for m in p["marks"] if m["ref"] != ref] + [{"ref": ref, "items": [key], **more}]
            return change
        for name, change, words in [
            ("false mark on a damaged work", mark("5", "NEAR0001"), "False marks"),
            ("nonsense on a look-alike", mark("2", "NEAR0001"), "Wrong record"),
            ("the book, labelled", mark("3", "HAND2001", said="book"), "any version, or the book"),
            ("DOI that is not printed", lambda p: p["refs"][1].update(doi=["10.99999/guess"]), "DOIs given"),
            ("address that is not printed", lambda p: p["refs"][1].update(url=["example.org/guess"]), "Addresses given"),
        ]:
            moved = self.changed(change)
            self.assertTrue(any(words in row for row in moved), (name, moved))

    def test_labelled_book_is_a_find_in_the_wide_count(self):
        row = next(r for r in self.rows(lambda p: None) if r.startswith("Look-alikes found") and "any version" in r)
        ref = "p001-ref-0003"
        after = self.rows(lambda p: p["marks"].append({"ref": ref, "items": ["HAND2001"], "said": "book"}))
        self.assertGreater(after[row]["n"], self.rows(lambda p: None)[row]["n"])


class BadFiles(unittest.TestCase):
    def check(self, text, name="output"):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.jsonl"
            path.write_text(text, encoding="utf-8")
            return files.check_lines(path, name)

    def test_half_a_character(self):
        line = '{"paper":"p001","status":"ok","refs":[{"id":"r","text":"\\ud835 x"}]}\n'
        self.assertTrue(any("half" in p for p in self.check(line)))

    def test_nan_is_refused(self):
        self.assertTrue(self.check('{"paper":"p001","status":"ok","marks":[{"page":1,"box":[NaN,1,2,3],"items":["AAAA1111"]}]}\n'))

    def test_page_written_with_a_point(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.jsonl"
            path.write_text('{"page": 3.0, "box": [1.5, 2.0]}\n', encoding="utf-8")
            read = files.read_lines(path)[0]
        self.assertIsInstance(read["page"], int)
        self.assertEqual(read["box"], [1.5, 2])

    def test_empty_output_and_missing_header(self):
        self.assertTrue(files.problems_in_output([], ANSWERS))
        self.assertTrue(files.problems_in_output([{"paper": "p001", "status": "ok"}], ANSWERS))


class AnyOutput(unittest.TestCase):
    """Outputs spoiled at random: sums must close, and the order of a program's lists must not matter."""

    def spoil(self, rng, run):
        out = copy.deepcopy(baselines.perfect(ANSWERS, run))
        keys = ["ALDE2009", "NEAR0001", "DANE1994", "DANE1987", "HAND2001", "FILM2001", "RING2003", "VOSS2012", "RAIN2004"]
        for p in out.papers.values():
            for r in list(p["refs"]):
                what = rng.randrange(8)
                if what == 0:
                    p["refs"].remove(r)
                    p["marks"] = [m for m in p["marks"] if m["ref"] != r["id"]]
                    for link in p["links"]:
                        link["to"] = [t for t in link["to"] if t != r["id"]]
                elif what == 1:
                    p["refs"].append(dict(r, id=r["id"] + "x"))
                    p["marks"].append({"ref": r["id"] + "x", "items": [rng.choice(keys)]})
                elif what == 2:
                    r["text"] = r["text"][:len(r["text"]) // 2]
                elif what == 3:
                    p["marks"].append({"ref": r["id"], "items": rng.sample(keys, rng.randint(1, 3)), "said": rng.choice(["work", "version", "book"])})
            p["links"] = [x for x in p["links"] if x["to"]]
            for link in p["links"]:
                if rng.random() < 0.3:
                    link["text"] = rng.choice(["x", "Fig. 2", "[1]", link["text"][:3]])
            for h in p["outline"]:
                if rng.random() < 0.2:
                    h["title"] = rng.choice(["Drops", "Methods", "Something else"])
        return out

    def test_sums_and_order(self):
        rng = random.Random(1)
        for n in range(400):
            out = self.spoil(rng, rng.choice("AB"))
            c = score.score(ANSWERS, out).total()
            mixed = copy.deepcopy(out)
            for p in mixed.papers.values():
                for name in ("refs", "marks", "links", "captions"):
                    rng.shuffle(p[name])
            other = score.score(ANSWERS, mixed).total()
            self.assertEqual({k: (c[k], other[k]) for k in {*c, *other} if c[k] != other[k]}, {}, n)
            for way in score.WAYS:
                for g in score.GROUPS:
                    x = lambda name: c[f"match.{way}.{g}.{name}"]  # noqa: E731
                    self.assertEqual(x("right") + x("wrong") + x("missed"), x("present"))
                    self.assertEqual(x("false") + x("silent"), x("absent"))
            for row in ("citations", "links"):
                self.assertEqual(c[row + ".right"] + c[row + ".wrong"] + c[row + ".aside"], c[row + ".shown"], row)
                self.assertLessEqual(c[row + ".right"], c[row + ".required"] - c[row + ".unread"])
            for row in ("refs", "outline", "captions"):
                self.assertLessEqual(c[row + ".right"], c[row + ".required"])


if __name__ == "__main__":
    unittest.main()
