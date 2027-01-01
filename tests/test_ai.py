"""The question about AI: in the list of tools and on the card, the same words; never filled in for somebody."""
import unittest

from testset_tools import ai, card
from tests.test_tools import GOOD, check


class Ai(unittest.TestCase):
    def test_right_answers(self):
        for said in ({"uses": "no", "pdf_leaves": "no"}, {"uses": "trained", "model": "Oak 2", "pdf_leaves": "choice"}, {"uses": "generative", "model": "Elm 5.1", "pdf_leaves": "yes"}):
            self.assertEqual((ai.problems(said), check({**GOOD, "ai": said})), ([], ([], 1)), said)

    def test_wrong_or_half_answers_are_refused(self):
        for said in ({}, {"uses": "no"}, {"uses": "a little", "pdf_leaves": "no"}, {"uses": "generative", "pdf_leaves": "yes"}, {"uses": "trained", "model": " ", "pdf_leaves": "no"},
                     {"uses": "no", "model": "Oak 2", "pdf_leaves": "no"}, {"uses": "no", "pdf_leaves": "no", "rank": 1}):
            self.assertTrue(ai.problems(said), said)
            self.assertTrue(check({**GOOD, "ai": said})[0], said)

    def test_a_tool_from_before_the_question_says_so(self):
        self.assertEqual(check(GOOD), ([], 1))
        self.assertEqual(ai.words(None), ("AI: not stated yet", ""))

    def test_the_card_says_it(self):
        made = {"program": "Alder", "version": "1", "partial": [], "statuses_counted": ["draft"], "answers": {"confirmed": 0, "of": 1}, "edition": "9", "scorer": "0.1", "mode": "offline",
                "stated": {"run_date": "2027-01-31"}, "groups": [], "fingerprints": {"answers": "00"}}
        self.assertIn("AI: not stated yet", card.markdown(made))
        text = card.web_page({**made, "ai": {"uses": "generative", "model": "Elm 5.1", "pdf_leaves": "yes"}})
        for part in ("Generative AI", "Elm 5.1", "its answer can change", "the PDF leaves the user&#x27;s computer"):
            self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
