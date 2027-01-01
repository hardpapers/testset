"""What a paper prints about itself: one answer for each field, each scored apart."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_forms import output  # noqa: E402
from test_review import edition  # noqa: E402

from testset_tools import about, baselines, card, compare, score  # noqa: E402

A1, A2 = "p001-aut-0001", "p001-aut-0002"


def field(name, value=None, **more):
    return dict(type="metadata", field=name, **({"value": value} if value is not None else {} if more.get("verdict") else {"printed": False}), **more)


ABSTRACT = "Drops that fall slowly on warm glass spread less than drops on cold glass. We let two hundred drops fall and measured each of them."
ITEMS = [dict(type="complete", of="author"), dict(type="author", name={"family": "Vale", "given": "Mira"}, to=[]), dict(type="author", name={"family": "Orlo", "given": "Kim"}, to=[]),
         field("title", "Slow drops on warm glass"), field("title_other", "Gotas lentas sobre vidro quente"), field("journal", "Journal of Invented Fluids"), field("journal_short", "J. Inv. Fluids"),
         field("year", "2021"), field("volume", "4"), field("issue"), field("pages", "3014\u20133015"), field("doi", "10.99999/jif.1"), field("article_kind", "SHORT NOTE"),
         field("publisher", "Invented Press Limited", also=[{"value": "Invented", "page": 1}]), field("open_access", "open lock", **{"as": "sign"}),
         field("licence", "This is an open access article under the Creative Commons Attribution License.", licence="CC-BY"), field("received", "1 July 2019", date="2019-07-01"), field("revised"),
         field("accepted", "02-10-2019", date="2019-10-02"), field("published"), field("keywords", ["drops", "warm glass", "spreading"]), field("abstract", ABSTRACT),
         field("orcid", "0000-0001-2345-678X", author=A1, **{"as": "link"}), field("email", "printed", author=A2), field("corresponding", verdict="optional")]
ANSWERS = edition(*ITEMS)
GOOD = baselines.perfect(ANSWERS, "A").papers["p001"]["metadata"]


def total(answers=ANSWERS, reads=(), **given):
    """The counts if the program gives only this, or this in place of the right value."""
    def change(p):
        p["metadata"] = {k: v for k, v in given.items() if v is not None}
    out = output(change, answers)
    if reads:
        out.header["metadata_fields"] = list(reads)
    return score.score(answers, out)


def one(name, value, answers=ANSWERS, **more):
    c = total(answers, **{name: value}, **more).total()
    return tuple(c[f"metadata.{name}.{x}"] for x in ("required", "right", "wrong"))


class EachField(unittest.TestCase):
    def test_all_right(self):
        c = total(**copy.deepcopy(GOOD)).total()
        for name in ("title", "doi", *about.FIELDS):
            printed = name not in ("issue", "revised", "published")
            self.assertEqual(tuple(c[f"metadata.{name}.{x}"] for x in ("required", "right", "wrong")), (printed, printed, 0), name)

    def test_as_it_may_be_written(self):
        for name, values in {"journal": ["JOURNAL OF INVENTED FLUIDS"], "year": ["2021"], "volume": ["4"], "pages": ["3014-3015", "3014-15", "3014\u20143015"], "publisher": ["Invented Press Limited", "INVENTED"],
                             "article_kind": ["Short note"], "open_access": [True, "Open Access"], "received": ["2019-07-01", "July 1, 2019", "1st July 2019", "1 Jul 2019"],
                             "accepted": ["2019-10-02", "02.10.2019"], "licence": ["CC BY", "CC-BY", "https://creativecommons.org/licenses/by/", "Creative Commons Attribution"], "abstract": [ABSTRACT[:-12], [ABSTRACT]]}.items():
            for value in values:
                self.assertEqual(one(name, value), (1, 1, 0), (name, value))

    def test_another_value(self):
        for name, value in {"year": "2020", "volume": "5", "pages": "3014", "journal": "Annals of Rain", "received": "2019-01-07", "accepted": "2019-02-10", "article_kind": "Review", "publisher": "Other House",
                            "licence": "CC BY-NC", "abstract": "Rain on roofs."}.items():
            self.assertEqual(one(name, value), (1, 0, 1), name)
        self.assertEqual(one("licence", "CC BY 4.0"), (1, 0, 1))  # no version is printed

    def test_not_printed(self):
        for name, value in {"issue": "2", "revised": "2019-08-01", "published": "2019-11-01"}.items():
            self.assertEqual(one(name, value), (0, 0, 1), name)
            self.assertEqual(one(name, value, **{"from": {name: "Crossref"}}), (0, 0, 0), name)
        self.assertEqual(one("year", "2020", **{"from": {"year": "Crossref"}}), (1, 0, 0))

    def test_only_one_name_of_the_journal(self):
        short = edition(field("journal"), field("journal_short", "J. Inv. Fluids"))
        self.assertEqual(one("journal", "J Inv Fluids", short), (0, 0, 0))
        self.assertEqual(one("journal", "Annals of Rain", short), (0, 0, 1))

    def test_optional(self):
        free = edition(field("publisher", "Society of Rain", verdict="optional"))
        for value in ("Society of Rain", "Other House"):
            self.assertEqual(one("publisher", value, free), (0, 0, 0))

    def test_keywords_one_by_one(self):
        def words(*given):
            c = total(keywords=list(given)).total()
            return tuple(c[f"metadata.{x}"] for x in ("words.required", "words.right", "words.wrong", "keywords.right", "keywords.wrong"))
        self.assertEqual(words("Spreading", "drops", "warm glass"), (3, 3, 0, 1, 0))
        self.assertEqual(words("drops"), (3, 1, 0, 0, 0))
        self.assertEqual(words("drops", "warm glass", "spreading", "rain"), (3, 3, 1, 0, 1))

    def test_two_languages(self):
        two = edition(field("abstract", ABSTRACT, language="en"), field("abstract", "Gotas que caem devagar sobre vidro quente espalham-se menos do que gotas sobre vidro frio.", language="pt"))
        self.assertEqual(one("abstract", ABSTRACT, two), (2, 1, 0))
        self.assertEqual(one("abstract", [x["value"] for x in two.papers["p001"].items["metadata"]], two), (2, 2, 0))

    def test_beside_the_right_author(self):
        def people(first, second):
            c = total(authors=[{"family": "Vale", "given": "M", **first}, {"family": "Orlo", "given": "K", **second}]).total()
            return tuple(c[f"metadata.{f}.{x}"] for f in ("orcid", "email") for x in ("required", "right", "wrong"))
        number = "https://orcid.org/0000-0001-2345-678X"
        self.assertEqual(people({"orcid": number}, {"email": True}), (1, 1, 0, 1, 1, 0))
        self.assertEqual(people({"email": True}, {"orcid": number}), (1, 0, 1, 1, 0, 1))
        self.assertEqual(people({"orcid": "0000-0001-2345-6789"}, {}), (1, 0, 1, 0, 0, 0))


class WhatIsRead(unittest.TestCase):
    def cells(self, **given):
        reads = given.pop("reads", ())
        r = total(reads=reads, **given)
        out = output(answers=ANSWERS)
        made = card.make(ANSWERS, {"A": r}, {"A": out}, {}, {}, ("validated",))
        return {x["row"]: x["cells"]["Level 1"] for x in made["groups"][0]["rows"] if x["row"].endswith("users see it") or "right" in x["row"]}

    def test_title_and_doi_alone_lose_nothing(self):
        c = self.cells(title=GOOD["title"], doi=GOOD["doi"])
        self.assertEqual(c["Other metadata: fields right, of those that the program reads, as users see it"], {"state": "nothing in the output"})
        self.assertEqual(c["Title of the paper itself right, as users see it"]["n"], 1)
        r = total(title=GOOD["title"], doi=GOOD["doi"])
        self.assertEqual([f for f in r.faults if f[1] == "metadata" and "author" not in f[2]], [])

    def test_only_what_is_read_is_asked(self):
        c = self.cells(year="2021", volume="5")
        row = c["Other metadata: fields right, of those that the program reads, as users see it"]
        self.assertEqual((row["n"], row["of"]), (1, 2))
        self.assertEqual(self.cells(year="2021", reads=["year", "volume", "pages"])["Other metadata: fields right, of those that the program reads, as users see it"]["of"], 3)

    def test_a_change_is_seen(self):
        def out(year):
            return output(lambda p: p["metadata"].update(year=year), ANSWERS)
        x = compare.compare(ANSWERS, out("2021"), out("2020"))
        self.assertEqual([l["row"] for l in x["lost"]], ["metadata year"])


class Dates(unittest.TestCase):
    def test_day(self):
        for text in ("2019-07-01", "2019/7/1", "2019\u5e747\u67081\u65e5", "1 July 2019", "July 1, 2019", "1st July 2019", "Jul. 1, 2019"):
            self.assertEqual(about.day(text), (2019, 7, 1), text)
        for text in ("01/07/2019", "2019-13-01", "July 2019", ""):
            self.assertIsNone(about.day(text), text)

    def test_licence(self):
        for text, found in (("CC BY 4.0", ("by", "4.0")), ("http://creativecommons.org/licenses/by-nc-nd/4.0/", ("by-nc-nd", "4.0")), ("Creative Commons Attribution-NonCommercial 3.0 Unported", ("by-nc", "3.0")), ("CC0", ("0", ""))):
            self.assertEqual(about.licence(text), found, text)
        self.assertIsNone(about.licence("All rights reserved"))


if __name__ == "__main__":
    unittest.main()
