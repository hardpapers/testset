"""Why two scorers counted 10 and 98 new faults in the same two outputs (1 January 2027): what was wrong in this one.

All texts are invented. No answer here says that a list is complete, as in an author's own file of cases.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_second import RAIN, lost, open_edition  # noqa: E402

LIFE = ["Ada Moss was born in Northtown in 1952. She studied rain at the Invented", "Institute of Glass, and has worked on slow drops since 1980, mostly at night."]
NOTE = "Notes of the editor: these pages were set in Southport by hand."
NO = "text that is no reference"


def none(*texts):
    return [dict(type="ref", text=t, verdict="none", page=9) for t in texts]


def refs(*texts, page=9):
    return lambda p: p["refs"].extend({"id": f"z{n}", "text": t, "page": page} for n, t in enumerate(texts))


class OldFaults(unittest.TestCase):
    """A fault that was there before is no new one, however the program cuts it now."""

    def test_two_pieces_joined(self):
        a = open_edition(dict(type="ref", text=RAIN), *none(*LIFE))
        self.assertEqual(lost(a, refs(" ".join(LIFE)), refs(*LIFE)), ([], []))

    def test_one_piece_cut_in_two(self):
        a = open_edition(dict(type="ref", text=RAIN), *none(" ".join(LIFE)))
        self.assertEqual(lost(a, refs(*LIFE), refs(" ".join(LIFE))), ([], []))

    def test_the_same_text_under_another_name(self):
        first, second = "1. Moss A. Drops on glass in winter. Inv Fluids 2020;22:61.", "Moss A. Drops on glass in the winter. Invented Fluids 2020;22:61."
        a = open_edition(dict(type="ref", text=RAIN), *none(second))
        self.assertEqual(lost(a, refs(first, second), refs(first)), ([], [("references", NO)]))

    def test_but_more_of_it_is_new(self):
        a = open_edition(dict(type="ref", text=RAIN), *none(*LIFE, NOTE))
        self.assertEqual(lost(a, refs(LIFE[0], NOTE), refs(LIFE[0])), ([], [("references", NO)]))
        self.assertEqual(len(lost(a, refs(NOTE, NOTE, NOTE), refs(NOTE))[1]), 2)

    def test_and_what_swallows_a_known_fault_is_new(self):
        other = "Dane P. Films and threads between two plates of warm glass. 2nd ed. Northtown: Invented Press; 1994."
        a = open_edition(dict(type="ref", text=RAIN, page=3), *none(NOTE))
        glued = refs(f"{RAIN} {other} {NOTE}", page=8)
        self.assertEqual(len(lost(a, glued, refs(NOTE))[1]), 1)

    def test_long_texts_are_compared_to_their_end(self):
        long = [x + " " + "and so on, in many more words about rain, glass and the sea" + f" {n}" for n, x in enumerate(LIFE * 2)]
        a = open_edition(dict(type="ref", text=RAIN), *none(*long))
        self.assertEqual(lost(a, refs(" ".join(long)), refs(*long)), ([], []))


class Names(unittest.TestCase):
    """What is no reference is never called an entry."""

    def test_copies_and_glued_ones(self):
        a = open_edition(dict(type="ref", text=RAIN), *none(*LIFE))
        self.assertEqual(lost(a, refs(LIFE[0], LIFE[0])), ([], [("references", NO)] * 2))
        self.assertEqual(lost(a, refs(" ".join(LIFE))), ([], [("references", NO)]))


class Pieces(unittest.TestCase):
    """The same journal is not the same entry: short texts are told apart by their numbers."""

    def test_other_numbers(self):
        a = open_edition(dict(type="ref", text="Vale M. 1980 Slow drops on warm glass. J. Inv. Fluids 98, 49-63."), dict(type="ref", text="Orlo K. 2021. The law of large drops. invXiv preprint invXiv:2107.08128 (2021)."))
        for text in ("J.Inv. Fluids 96, 1-26.", "invXiv preprint invXiv:2105.07949 (2021)."):
            self.assertEqual(lost(a, refs(text)), ([], []), text)

    def test_the_same_numbers(self):
        a = open_edition(dict(type="ref", text="Vale M. 1980 Slow drops on warm glass. J. Inv. Fluids 98, 49-63."))
        for text in ("J.Inv. Fluids 98, 49-63.", "J. Inv. Fluids 98, 4g-63.", "Slow drops on warm glass"):
            self.assertEqual(lost(a, refs(text)), ([], [("references", "piece of an entry")]), text)

    def test_one_number_alone_decides_nothing(self):
        a = open_edition(dict(type="ref", text='Worth A., "A Study of Rain," Northtown, 1963.'))
        now = lambda p: p.update(refs=[{"id": "z", "text": 'Worth A., "A Study of Rain," Northtown, information for all readers, Feb 1973.', "page": 9}])
        self.assertEqual(lost(a, now), ([("p001-ref-0001", "reference")], [("references", "entry with other text")]))


class Citations(unittest.TestCase):
    """Another citation of the same entry on the page does not stand for the one that is gone."""
    A = open_edition(dict(type="ref", text=RAIN, label="11", page=9), dict(type="citation", text="[11, Fig. 2]", page=2, to=["p001-ref-0001"]))
    LOST = [("p001-cit-0001", "citation to p001-ref-0001")]

    @staticmethod
    def links(*texts):
        return lambda p: p.update(links=[{"page": 2, "text": t, "to": ["p001-ref-0001"]} for t in texts])

    def test_it_is_gone(self):
        self.assertEqual(lost(self.A, self.links("[11]"), self.links("[11]", "[11, Fig. 2]")), (self.LOST, []))

    def test_it_is_cut_in_another_way(self):
        for now in (("[11",), ("[11]", "11"), ("[11]", "[11]")):
            self.assertEqual(lost(self.A, self.links(*now), self.links("[11]", "[11, Fig. 2]") if len(now) > 1 else self.links("[11, Fig. 2]")), ([], []), now)


if __name__ == "__main__":
    unittest.main()
