"""The first lines of a card, the word Provisional, and that no row is lost by folding."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from test_forms import output  # noqa: E402
from test_review import edition  # noqa: E402

from testset_tools import card, front, score  # noqa: E402

TRIAL = ("draft", "confirmed", "validated", "disputed")
VALE, ORLO = "VALE M. Slow drops on warm glass[J]. Invented Fluids, 2009, 3: 5-9", "ORLO K. Salt in the harbour of Northtown[J]. Invented Seas, 2010, 4: 21-30"


def made(*status, accept=TRIAL):
    answers = edition(dict(type="complete", of="ref"), *(dict(type="ref", text=t, status=s) for t, s in zip((VALE, ORLO), status)))

    def only_one(p):
        p["refs"], p["links"] = [{"id": "r1", "page": 1, "text": VALE}], []
    out = output(only_one, answers)
    return card.make(answers, {"A": score.score(answers, out, accept)}, {"A": out}, {}, {}, accept)


class Front(unittest.TestCase):
    def test_first_lines(self):
        c = made("draft", "draft")
        lines = dict(front.table(c["groups"][0]))
        self.assertEqual(front.words(lines["References read"]["All"]), "1 of 2")
        self.assertIn("| References read | 1 of 2 |", card.markdown(c))

    def test_provisional_ends_by_itself(self):
        for status, notice in ((("draft", "draft"), "0 of 2"), (("confirmed", "draft"), "1 of 2"), (("validated", "confirmed"), None)):
            c = made(*status)
            text = card.markdown(c)
            self.assertEqual(front.state(c), "provisional" if notice else "result")
            self.assertEqual(f"PROVISIONAL: scored on draft answers written by an AI; {notice} confirmed by people." in text, bool(notice))
            self.assertEqual("PROVISIONAL" in text, bool(notice))
            self.assertEqual(front.ASK in text, bool(notice))

    def test_what_the_colours_say_stands_in_words(self):
        cell = {"n": 1, "of": 4, "left": 0, "wrong": 2, "given": 3}
        shown = front.cell_html(cell)
        self.assertIn("<b>1</b> of 4", shown)
        self.assertIn('<small class="bad">2 wrong of 3 given</small>', shown)
        self.assertIn("width:25.0%", shown)
        self.assertNotIn("wrong", front.cell_html({**cell, "wrong": 0}))
        self.assertIn('class="short"', card.web_page(made("draft", "draft")))
        self.assertNotIn("@short", card.web_page(made("draft", "draft")) + card.markdown(made("draft", "draft")))

    def test_nothing_is_taken_out(self):
        text = card.markdown(made("draft", "draft"))
        for name, *_ in card.rows():
            self.assertIn(f"| {name}", text)
        self.assertIn("<details><summary>", card.web_page(made("draft", "draft")))

    def test_a_wrong_one_stands_beside_the_right_ones(self):
        """Every first line has its row of wrong ones, of the same kind."""
        names = [r[0] for r in card.rows()]
        for _, name, wrong, left in front.LINES:
            at = names.index(name)
            row = next(r for r in card.rows()[at:] if r[0].startswith(wrong))
            self.assertEqual((row[1], row[2]), card.rows()[at][1:3], name)
            self.assertTrue(row[3][0].endswith(".wrong"), name)
            self.assertTrue(left is None or left in names, left)

    def test_released_before(self):
        for said, years, n, text in (("2027-01-01", [2019, 2025], (0, 2), "No (this version: 1 January 2027)"), ("2018-03-09", [2019, 2025], (2, 0), "Yes (this version: 9 March 2018)"),
                                     ("2020-03-09", [2019, 2025, 2020], (1, 1), "Before 1 of 3 papers, by the year (this version: 9 March 2020)")):
            got = card.released(said, years)
            self.assertEqual((got["before"], got["after"]), n)
            self.assertEqual(card._released(said, got), text)
        self.assertEqual(card._released("not stated", card.released("not stated", [2019])), "not stated")

    def test_left_out_is_said(self):
        self.assertEqual(front.words({"n": 0, "of": 15, "left": 12, "wrong": 2, "given": 2}), "0 of 15, 2 wrong of 2 given, for 12 the target was not read")
        self.assertEqual(front.words({"n": 0, "of": 0, "left": 0, "wrong": 0, "given": 0}), "none in these papers")


if __name__ == "__main__":
    unittest.main()
