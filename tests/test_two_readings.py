"""One work printed in two languages, and a page that contradicts itself: more than one answer is right."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_forms import output  # noqa: E402
from test_review import edition  # noqa: E402

from testset_tools import compare, score  # noqa: E402

PAIRS = {
    "Chinese": ("VALE M, ORLO K. Slow drops on warm glass[J]. Invented Fluids, 2009, 3(1): 5-9", "瓦莱, 奥洛. 暖玻璃上的慢液滴[J]. 虚构流体, 2009, 3(1): 5-9"),
    "Russian": ("Vale M., Orlo K. Slow drops on warm glass. Invented Fluids, 2009, no. 3, pp. 5-9", "Вале М., Орло К. Медленные капли на тёплом стекле. Вымышленные жидкости, 2009, № 3, с. 5-9"),
    "Portuguese": ("Vale M, Orlo K. Slow drops on warm glass. Invented Fluids 2009;3:5-9", "Vale M, Orlo K. Gotas lentas sobre vidro quente. Fluidos Inventados 2009;3:5-9")}
OTHER = "DANE P. Rain on the roofs of Southport[J]. Journal of Invented Rivers, 2011, 8: 77-90"


def texts(*given):
    def change(p):
        p["refs"] = [{"id": f"r{n}", "page": 1, "text": t} for n, t in enumerate(given)]
        p["links"] = []
    return change


class TwoLanguages(unittest.TestCase):
    def test_four_outputs(self):
        for name, (one, two) in PAIRS.items():
            whole = f"{one} ({two})"
            answers = edition(dict(type="complete", of="ref"), dict(type="ref", text=whole, texts=[one, two]), dict(type="ref", text=OTHER))
            for given, right, wrong in (([whole], 2, 0), ([one], 2, 0), ([two], 2, 0), ([one, two], 2, 1)):
                result = score.score(answers, output(texts(*given, OTHER), answers))
                c = result.total()
                self.assertEqual((c["refs.required"], c["refs.right"], c["refs.wrong"]), (2, right, wrong), (name, given))
                self.assertEqual([f[2] for f in result.faults if f[1] == "references"], ["given twice"] * wrong, (name, given))


FOUR = ["VALE M. Slow drops on warm glass[J]. Invented Fluids, 2009, 3: 5-9", "ORLO K. Salt in the harbour of Northtown[J]. Invented Seas, 2010, 4: 21-30", OTHER]
R1, R2, R3 = ("p001-ref-000%d" % n for n in (1, 2, 3))


class NumberAgainstNames(unittest.TestCase):
    """[2] stands behind the names of entry 1, and [3, 1] behind those of 3 and 2."""

    def setUp(self):
        self.answers = edition(*[dict(type="complete", of=x) for x in ("ref", "citation")], *[dict(type="ref", text=t) for t in FOUR],
                               dict(type="citation", text="[3, 1]", to=[R3, R1], instead=[{"of": R1, "to": [R2]}]), dict(type="citation", text="[2]", to=[R2], instead=[{"of": R2, "to": [R1]}]))

    def links(self, *given):
        def change(p):
            texts(*FOUR)(p)
            p["links"] = [{"page": 1, "text": t, "to": to} for t, to in given]
        return output(change, self.answers)

    def count(self, *given):
        c = score.score(self.answers, self.links(*given)).total()
        return tuple(c["citations." + x] for x in ("required", "right", "wrong"))

    def test_number_or_names(self):
        for first in (["r2", "r0"], ["r2", "r1"]):
            for second in (["r1"], ["r0"], ["r1", "r0"]):
                self.assertEqual(self.count(("[3, 1]", first), ("[2]", second)), (3, 3, 0), (first, second))
                self.assertEqual(self.count(("Dane et al. [3, 1]", first), ("Vale [2]", second)), (3, 3, 0), (first, second))

    def test_neither(self):
        self.assertEqual(self.count(("[3, 1]", ["r2", "r0"]), ("[2]", ["r2"])), (3, 2, 1))
        self.assertEqual(self.count(("[3, 1]", ["r2", "r0"])), (3, 2, 0))
        self.assertEqual(self.count(("[3, 1]", ["r2"]), ("[2]", ["r1"])), (3, 2, 0))

    def test_a_change_from_one_to_the_other_is_no_loss(self):
        x = compare.compare(self.answers, self.links(("[3, 1]", ["r2", "r0"]), ("[2]", ["r1"])), self.links(("[3, 1]", ["r2", "r1"]), ("[2]", ["r0"])))
        self.assertEqual((x["lost"], x["new_faults"], x["gained"]), ([], [], []))


if __name__ == "__main__":
    unittest.main()
