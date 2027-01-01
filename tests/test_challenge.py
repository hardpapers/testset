"""Cases that people gave: who may confirm them, and the Challenge figure. The rule: docs/scoring.md."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from testset_tools import baselines, card, challenge, files, score, status  # noqa: E402

INFO = {"type": "paper", "title": "Invented", "group": "given", "structure": True, "pages": 3, "licence": "invented", "sha256": "0" * 64}
WORDS = ["Aldenham R. Slow drops on cold glass. J Invented Fluids. 2009;3:5-9.", "Dane P. Films and threads. Invented Press; 1994.",
         "Orlo K. Why do threads break? Invented Chem. 2001;7:11.", "Prior S. A note on coffee rings. Inv Rev Lett. 2014;110:204501.",
         "Vale M. Who owns the rain? Invented Law Review 2004;7:101-115.", "Lisle K. Rain on a tin roof. Invented Acoust. 2020;52:301-15."]


def lines(*cases):
    """cases: (giver, program, status) or the same with a verdict; one reference each."""
    out = [{"type": "header", "format": "testset-answers/1", "edition": "t", "date": "2027-01-01", "groups": [{"id": "given", "kind": "contributed", "shared": True}]},
           {**INFO, "id": "con001"}, {"type": "complete", "id": "con001-com-0001", "paper": "con001", "rev": 1, "verdict": "required", "status": "validated", "of": "ref"}]
    for n, (by, program, state, *verdict) in enumerate(cases, 1):
        out.append({"type": "ref", "id": f"con001-ref-{n:04}", "paper": "con001", "rev": 1, "verdict": (verdict or ["required"])[0], "status": state, "page": 1, "text": WORDS[n - 1]})
        out.append({"type": "case", "id": f"con001-cas-{n:04}", "paper": "con001", "by": by, "program": program, "hard": [f"kind-{n}"], "items": [f"con001-ref-{n:04}"]})
    return out


def figure(all_lines, missed=(), program="Alder", change=None, accept=("validated",), makers=()):
    answers = files.make_answers(all_lines)
    out = copy.deepcopy(baselines.perfect(answers, "A"))
    out.header["program"] = program
    paper = out.papers["con001"]
    paper["refs"] = [r for r in paper["refs"] if int(r["id"][-4:]) not in missed]
    if change:
        change(out, paper)
    return challenge.make(answers, {"A": score.score(answers, out, accept)}, out.header, accept, makers)


OK = "validated"


class Figure(unittest.TestCase):
    def test_every_giver_weighs_the_same_however_many_cases(self):
        x = figure(lines(("c0001", "Alder", OK), ("c0001", "Alder", OK), ("c0001", "Alder", OK), ("c0002", "Birch", OK)), missed=[4])
        self.assertEqual((x["all"]["percent"], x["all"]["solved"], x["all"]["of"], x["all"]["givers"]), (50.0, 3, 4, 2))
        self.assertEqual((x["given_by_others"]["percent"], x["given_by_others"]["givers"]), (0.0, 1))

    def test_people_of_one_program_are_one_giver(self):
        x = figure(lines(("c0001", "Alder", OK), ("c0003", " alder ", OK), ("c0002", "Birch", OK)), missed=[3])
        self.assertEqual((x["all"]["percent"], x["all"]["givers"]), (50.0, 2))

    def test_people_of_no_program_stand_alone(self):
        x = figure(lines(("c0001", "none", OK), ("c0002", "none", OK)), missed=[1], program="none")
        self.assertEqual((x["all"]["percent"], x["all"]["givers"], x["given_by_others"]["givers"]), (50.0, 2, 2))

    def test_what_the_test_set_prepared_is_never_given_by_others_for_its_makers(self):
        shown = lines(("c0001", "this test set", OK), ("c0002", "Birch", OK))
        x = figure(shown, program="Alder")
        self.assertEqual((x["all"]["givers"], x["given_by_others"]["givers"]), (2, 2))
        x = figure(shown, program="Alder", makers=["alder "])
        self.assertEqual((x["all"]["givers"], x["given_by_others"]["givers"]), (2, 1))

    def test_the_makers_do_not_confirm_what_they_prepared(self):
        item, case = {"type": "ref", "rev": 1, "verdict": "required"}, {"by": "c0001", "program": "this test set"}
        vote = lambda who, program: {"who": who, "program": program, "vote": "same", "rev": 1, "saw": "draft"}
        self.assertEqual(status.derive(item, [vote("c0002", "this test set"), vote("c0003", "none")], case), "confirmed")
        self.assertEqual(status.derive(item, [vote("c0002", "Birch"), vote("c0003", "none")], case), "validated")

    def test_what_is_not_confirmed_is_left_out(self):
        x = figure(lines(("c0001", "Alder", OK), ("c0002", "Birch", "confirmed"), ("c0002", "Birch", "disputed")), missed=[2, 3])
        self.assertEqual(x["all"]["percent"], 100.0)
        self.assertEqual(x["left_out"], {"disputed": 1, "waiting for confirmation": 1})
        self.assertIsNone(x["given_by_others"]["percent"])

    def test_a_look_alike_is_solved_by_not_giving_it(self):
        two = lines(("c0001", "Birch", OK, "none"), ("c0001", "Birch", OK))
        self.assertEqual(figure(two)["all"]["percent"], 100.0)
        for text in (WORDS[0], WORDS[0][:45]):  # whole, or a piece of it
            given = figure(two, change=lambda out, p: p["refs"].append({"id": "x", "text": text, "page": 1}))
            self.assertEqual(given["all"]["percent"], 50.0, text)

    def test_a_feature_that_does_not_exist_is_left_out_one_that_was_not_run_is_not_solved(self):
        one = lines(("c0001", "Birch", OK))
        x = figure(one, change=lambda out, p: out.header["features"].update(references="no such feature"))
        self.assertEqual((x["all"]["percent"], x["left_out"]), (None, {"no such feature": 1}))
        x = figure(one, change=lambda out, p: out.header["features"].update(references="exists, not run"))
        self.assertEqual(x["all"]["percent"], 0.0)

    def test_a_failed_paper_solves_nothing(self):
        x = figure(lines(("c0001", "Birch", OK, "none"), ("c0001", "Birch", OK)), change=lambda out, p: p.update(status="failed"))
        self.assertEqual(x["all"]["percent"], 0.0)

    def test_everything_about_an_answer_must_be_right(self):
        text = lines(("c0001", "Birch", OK))
        text[3]["text"] += " doi:10.99999/jif.1"
        text[3]["dois"] = ["10.99999/jif.1"]
        self.assertEqual(figure(text)["all"]["percent"], 100.0)
        self.assertEqual(figure(text, change=lambda out, p: p["refs"][0].update(doi=["10.99999/jif"]))["all"]["percent"], 0.0)

    def test_the_card_has_it_only_with_cases_and_prints_both_figures(self):
        answers = files.make_answers(lines(("c0001", "Alder", OK), ("c0002", "Birch", OK)))
        out = baselines.perfect(answers, "A")
        made = card.make(answers, {"A": score.score(answers, out)}, {"A": out}, {}, {}, ("validated",))
        text = card.markdown(made)
        self.assertIn("All confirmed cases | **100.0 %** (2 of 2 cases solved, from 2 givers)", text)
        self.assertIn("Only cases given by others", text)
        bare = files.make_answers([x for x in lines(("c0001", "Alder", OK)) if x["type"] != "case"])
        out = baselines.perfect(bare, "A")
        self.assertNotIn("Challenge", card.markdown(card.make(bare, {"A": score.score(bare, out)}, {"A": out}, {}, {}, ("validated",))))


class WhoConfirms(unittest.TestCase):
    ITEM = {"type": "ref", "rev": 1, "verdict": "required"}
    CASE = {"by": "c0001", "program": "Alder"}

    def derive(self, *votes, case=CASE):
        return status.derive(self.ITEM, [{"who": w, "program": p, "rev": 1, "vote": "same", "saw": "draft"} for w, p in votes], case)

    def test_the_giver_and_their_program_do_not_confirm(self):
        self.assertEqual(self.derive(("c0001", "Alder"), ("c0002", "alder")), "draft")
        self.assertEqual(self.derive(("c0001", "Alder"), ("c0003", "none")), "confirmed")
        self.assertEqual(self.derive(("c0003", "none"), ("c0004", "Birch")), "validated")
        self.assertEqual(self.derive(("c0001", "Alder"), ("c0003", "none"), case=None), "validated")

    def test_a_giver_of_no_program_shuts_out_only_themselves(self):
        self.assertEqual(self.derive(("c0001", "none"), ("c0003", "none"), ("c0004", "none"), case={"by": "c0001", "program": "none"}), "validated")
        self.assertEqual(self.derive(("c0001", "none"), ("c0003", "none"), case={"by": "c0001", "program": "none"}), "confirmed")


class Sense(unittest.TestCase):
    def test_what_a_case_must_be(self):
        good = lines(("c0001", "Alder", "draft"), ("c0002", "Birch", "draft"))
        self.assertEqual(files.problems_in_answers(good), [])
        for change, words in ((lambda x: x[6].update(items=["con001-ref-0001"]), "belongs to con001-cas-0001 already"), (lambda x: x[4].update(items=["con001-ref-0009"]), "does not exist"),
                              (lambda x: x[3].update(verdict="optional"), "no definite answer"), (lambda x: x[6].update(id="con001-cas-0001"), "used twice"),
                              (lambda x: x[0]["groups"][0].update(kind="drawn"), "only for papers of a contributed group")):
            bad = copy.deepcopy(good)
            change(bad)
            self.assertTrue(any(words in p for p in files.problems_in_answers(bad)), words)

    def test_credits_are_gifts(self):
        answers = files.make_answers(lines(("c0001", "Alder", OK), ("c0001", "Alder", "draft"), ("c0002", "none", OK)))
        people = challenge.credits(answers, [{"id": "c0001", "name": "A. Reader", "program": "Alder"}])
        self.assertEqual(people, [{"name": "A. Reader", "program": "Alder", "confirmed": 1, "waiting": 1, "kinds": ["kind-1"]},
                                  {"name": "People who want no name", "confirmed": 1, "waiting": 0, "kinds": ["kind-3"]}])


if __name__ == "__main__":
    unittest.main()
