"""Faults found by the independent reading of the author forms on 30 December 2026. Each test fails on the scorer of that day."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_forms import TWO, both, english, output  # noqa: E402
from test_review import edition  # noqa: E402

from testset_tools import compare, files, score  # noqa: E402

A1, A2 = "p001-aff-0001", "p001-aff-0002"
ALL = (dict(type="complete", of="author"), dict(type="complete", of="affiliation"))
UNI, RAIN = "Invented University, Northtown", "Rain Institute, Southport"


def person(family, given, to=(), **more):
    return dict(type="author", name={"family": family, "given": given}, to=list(to), **more)


def said(family, given, to=(), **more):
    return {"family": family, "given": given, "affiliations": list(to), **more}


def count(answers, change=lambda p: None):
    return score.score(answers, output(change, answers)).total()


def names(*people, affiliations=None):
    def change(p):
        p["metadata"]["authors"] = [copy.deepcopy(x) for x in people]
        if affiliations is not None:
            p["affiliations"] = copy.deepcopy(affiliations)
    return change


def lost(answers, old, new):
    x = compare.compare(answers, output(old, answers), output(new, answers))
    return {(y["row"], y["item"]) for y in x["lost"]}, x["new_faults"]


class BothLanguages(unittest.TestCase):
    def test_links_given_in_one_language_only(self):
        def bare(which):
            def change(p):
                both(p)
                for a in p["metadata"]["authors"][which]:
                    a.pop("affiliations", None)
                    a.pop("corresponding", None)
            return change
        for which in (slice(0, 2), slice(2, 4)):
            c = count(TWO, bare(which))
            self.assertEqual((c["joined.right"], c["joined.wrong"], c["corresponding.right"], c["corresponding.wrong"]), (3, 0, 1, 0), which)
        # a program that adds the second language, without links, has lost nothing
        self.assertEqual(lost(TWO, lambda p: None, bare(slice(2, 4))), (set(), []))

    def test_wrong_links_in_the_second_language_count(self):
        def change(p):
            both(p)
            first, second = p["metadata"]["authors"][2:]
            first.update(affiliations=["e2"], corresponding=False)
            second.update(affiliations=["e1", "e2"], corresponding=True)
        c = count(TWO, change)
        self.assertEqual((c["joined.right"], c["joined.wrong"], c["corresponding.wrong"]), (3, 1, 1))

    def test_a_lost_language_and_a_lost_author(self):
        rows = {(f"{x}, form 1", f"p001-{y}-000{n}") for x, y in (("author", "aut"), ("affiliation", "aff")) for n in (1, 2)}
        self.assertEqual(lost(TWO, both, english), (rows, []))

        def without(p):
            both(p)
            p["metadata"]["authors"] = [p["metadata"]["authors"][n] for n in (0, 2)]
        self.assertEqual({row for row, item in lost(TWO, both, without)[0] if item == "p001-aut-0002"}, {"author"})

    def test_misread_second_form_is_set_aside_once(self):
        def change(p):
            both(p)
            p["affiliations"][2]["text"] = "School of Bridges, River University"
        c = count(TWO, change)
        self.assertEqual((c["affiliations.right"], c["affiliations.text"], c["affiliations.wrong"]), (2, 2, 0))

        def twice(p):
            change(p)
            p["affiliations"].append({"id": "x", "page": 9, "text": "School of Bridges, River Univ"})
        self.assertEqual(count(TWO, twice)["affiliations.wrong"], 1)

    def test_three_forms_without_authors(self):
        texts = ["河流大学桥梁学院，北城 100000", "School of Bridges, River University, Northtown 100000", "Школа мостов, Речной университет, Северный город 100000"]
        a = edition(*ALL, dict(type="affiliation", text=texts[0], also=[{"language": x, "page": 9 + n, "text": t} for n, (x, t) in enumerate(zip(("en", "ru"), texts[1:]))]))
        c = count(a, names(affiliations=[{"id": f"a{n}", "page": 1, "text": t} for n, t in enumerate(texts)]))
        self.assertEqual((c["affiliations.right"], c["affiliations.wrong"]), (1, 0))


class NamesThatFitEachOther(unittest.TestCase):
    def test_initials_and_full_names(self):
        a = edition(*ALL, *[person(f, g[0] + ".", also=[{"page": 9, "name": {"family": f, "given": g}}]) for f, g in (("Vale", "Mira"), ("Rousset", "Lena"))])
        short, full = [said("Vale", "M."), said("Rousset", "L.")], [said("Vale", "Mira"), said("Rousset", "Lena")]
        for people in (short, full, short + full):
            c = count(a, names(*people))
            self.assertEqual((c["authors.right"], c["authors.wrong"], c["authors.order"]), (2, 0, 2), people)
        self.assertEqual(count(a, names(*short, *full, said("Vale", "Mira")))["authors.wrong"], 1)

    def test_co_author_spelled_the_same_in_both_bylines(self):
        a = edition(*ALL, person("河", "一", also=[{"language": "en", "page": 9, "name": {"family": "He", "given": "Yi"}}]), person("Smith", "John"))
        people = [said("河", "一"), said("Smith", "John"), said("He", "Yi"), said("Smith", "John")]
        c = count(a, names(*people))
        self.assertEqual((c["authors.right"], c["authors.wrong"]), (2, 0))
        self.assertEqual(count(a, names(*people, said("Smith", "John")))["authors.wrong"], 1)

    def test_same_name_twice_in_one_language(self):
        """Two authors of one name keep their own addresses, also if only the second byline is given."""
        a = edition(*ALL, dict(type="affiliation", text=UNI), dict(type="affiliation", text=RAIN),
                    *[person(z, "一", [t], also=[{"language": "en", "page": 9, "name": {"family": "He", "given": "Yi"}}]) for z, t in (("河", A1), ("何", A2))])
        given = [{"id": "a", "page": 1, "text": UNI}, {"id": "b", "page": 1, "text": RAIN}]
        for people in ([said("He", "Yi", "a"), said("He", "Yi", "b")], [said("河", "一", "a"), said("何", "一", "b"), said("He", "Yi", "a"), said("He", "Yi", "b")]):
            c = count(a, names(*people, affiliations=given))
            self.assertEqual((c["joined.right"], c["joined.wrong"], c["authors.wrong"]), (2, 0, 0))


class Order(unittest.TestCase):
    def test_optional_names_do_not_break_the_row(self):
        a = edition(*ALL, person("河", "一"), person("桥", "二"), *[person(f, g, verdict="optional") for f, g in (("He", "Yi"), ("Qiao", "Er"))])
        c = count(a, names(*[said(*x) for x in (("He", "Yi"), ("Qiao", "Er"), ("河", "一"), ("桥", "二"))]))
        self.assertEqual(c["authors.order"], 2)


class Addresses(unittest.TestCase):
    def test_fuller_form_is_no_loss(self):
        full = "Invented University, 12 Mill Street, Northtown, Inland"
        a = edition(*ALL, dict(type="affiliation", text="Invented University, Northtown", also=[{"page": 1, "text": full}]))
        given = lambda t: names(affiliations=[{"id": "a", "page": 1, "text": t}])  # noqa: E731
        self.assertEqual(lost(a, given(UNI), given(full)), (set(), []))

    def test_one_short_form_for_two_addresses(self):
        a = edition(*ALL, *[dict(type="affiliation", text=UNI, also=[{"page": 1, "text": f"Department of {d}, Invented University, 12 Mill Street, Northtown"}]) for d in ("Rivers", "Bridges and Roads")],
                    person("Vale", "Mira", [A1]), person("Rousset", "Lena", [A2]))
        one, two = [{"id": "a", "page": 1, "text": UNI}], [{"id": x, "page": 1, "text": UNI} for x in "ba"]
        for people, given in (([said("Vale", "Mira", "a"), said("Rousset", "Lena", "a")], one), ([said("Vale", "Mira", "a"), said("Rousset", "Lena", "b")], two)):
            c = count(a, names(*people, affiliations=given))
            self.assertEqual([c[x] for x in ("affiliations.right", "affiliations.wrong", "joined.right", "joined.wrong")], [2, 0, 2, 0])

    def test_on_leave_from_the_address_of_a_co_author(self):
        a = edition(*ALL, dict(type="affiliation", text=UNI), dict(type="affiliation", text=RAIN), person("Vale", "Mira", [A1], to_optional=[A2]), person("Rousset", "Lena", [A2]))
        for to in ("a", "ab"):
            c = count(a, names(said("Vale", "Mira", to), said("Rousset", "Lena", "b"), affiliations=[{"id": "a", "page": 1, "text": UNI}, {"id": "b", "page": 1, "text": RAIN}]))
            self.assertEqual((c["joined.required"], c["joined.right"], c["joined.wrong"]), (2, 2, 0))

    def test_words_in_front(self):
        a = edition(*ALL, dict(type="affiliation", text="RIVERLAB"))
        for words in ("On leave from RIVERLAB", "Address: RIVERLAB", "RIVERLAB"):
            c = count(a, names(affiliations=[{"id": "a", "page": 1, "text": words}]))
            self.assertEqual((c["affiliations.text"], c["affiliations.wrong"]), (1, 0), words)


class Checks(unittest.TestCase):
    def problems(self, change=lambda author, address: None):
        items = [copy.deepcopy(x) for kind in TWO.papers["p001"].items.values() for x in kind if x["type"] in ("author", "affiliation")]
        change(*(next(x for x in items if x["type"] == t) for t in ("author", "affiliation")))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "answers.jsonl"
            path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
            form = files.check_lines(path, "answers")
        if form:
            return form
        return files.problems_in_answers([{"type": "header", "groups": [{"id": "g", "kind": "drawn", "shared": True}]},
                                          {"type": "paper", "id": "p001", "group": "g", "level": 1, "pages": 30, "licence": "invented"}] + items)

    def test_useless_forms_are_refused(self):
        self.assertEqual(self.problems(), [])
        for name in ({}, {"given": "Yi"}, {"family": ""}, {"family": "He", "name": "Rivers Group"}):
            self.assertTrue(self.problems(lambda a, b: a["also"][0].update(name=name)), name)
        self.assertTrue(self.problems(lambda a, b: b["also"][0].update(text=" - ")))
        self.assertTrue(self.problems(lambda a, b: b["also"].append(b["also"][0])))
        self.assertTrue(self.problems(lambda a, b: b["also"][0].update(text=b["text"])))
        self.assertTrue(self.problems(lambda a, b: b.update(page=10)))
        self.assertTrue(self.problems(lambda a, b: a.update(to_optional=[A1])))
        self.assertTrue(self.problems(lambda a, b: a.update(to_optional=["p001-aff-0009"])))
        self.assertEqual(self.problems(lambda a, b: a.update(to_optional=[A2])), [])
        self.assertEqual(self.problems(lambda a, b: b["also"][0].update(texts=["Schoo1 of Bridges, River University, Northtown 100000"])), [])

    def test_unknown_without_an_address(self):
        a = edition(person("Vale", "Mira", link="unknown"))
        items = [x for kind in a.papers["p001"].items.values() for x in kind]
        found = files.problems_in_answers([{"type": "header", "groups": [{"id": "g", "kind": "drawn", "shared": True}]},
                                           {"type": "paper", "id": "p001", "group": "g", "level": 1, "pages": 30, "licence": "invented"}] + items)
        self.assertTrue(any("without any address" in x for x in found))


class RunsC(unittest.TestCase):
    def test_papers_without_tags_are_left_out_of_c2(self):
        a = edition(dict(type="ref", page=3, text="Vale M. Slow drops. J Rain. 2001;1:2-3."))
        for run, tagged, papers in (("C1", False, 1), ("C2", True, 1), ("C2", False, 0)):
            a.papers["p001"].info["tagged"] = tagged
            out = output(lambda p: None, a)
            out.header["run"] = run
            c = score.score(a, out).total()
            self.assertEqual((c["papers.all"], c["refs.required"]), (papers, papers), (run, tagged))


if __name__ == "__main__":
    unittest.main()
