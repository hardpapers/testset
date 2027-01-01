"""What changed between two versions, and what nobody is asked any more."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from testset_tools import changes, files, reading, status  # noqa: E402

LINES = files.read_lines(ROOT / "examples/invented/answers.jsonl")


class Changes(unittest.TestCase):
    def after(self, change):
        new = copy.deepcopy(LINES)
        change(new, {x["id"]: x for x in new if "id" in x})
        return changes.compare(LINES, new)

    def test_nothing(self):
        self.assertEqual(self.after(lambda l, x: None), [])

    def test_corrected(self):
        found = self.after(lambda l, x: x["p001-ref-0001"].update(text="Another", rev=2))
        self.assertEqual([(f["answer"], f["what"], f["rev"], list(f["fields"])) for f in found], [("p001-ref-0001", "corrected", [1, 2], ["text"])])

    def test_changed_in_silence_is_refused(self):
        with self.assertRaises(changes.Unmarked):
            self.after(lambda l, x: x["p001-ref-0001"].update(text="Another"))

    def test_added_removed_doubted(self):
        def change(lines, x):
            lines.remove(x["p001-ref-0002"])
            lines.append({**x["p001-ref-0001"], "id": "p001-ref-0099"})
            x["p001-ref-0003"]["status"] = "disputed"
        self.assertEqual({(f["answer"], f["what"]) for f in self.after(change)}, {("p001-ref-0099", "added"), ("p001-ref-0002", "removed"), ("p001-ref-0003", "doubted")})

    def test_place_of_a_table_has_its_own_revision(self):
        def change(lines, x):
            x["p001-tab-0001"]["regions"] = [[3, 320, 60, 520, 300]]
            x["p001-tab-0001"]["place"]["rev"] = 2
        self.assertEqual([f["what"] for f in self.after(change)], ["corrected"])

    def test_who_gave_a_case_is_no_answer_but_needs_a_reason(self):
        case = {"type": "case", "id": "p001-cas-0001", "paper": "p001", "program": "none", "items": ["p001-ref-0001"]}
        found = changes.compare([case], [{**case, "program": "this test set"}])
        self.assertEqual([(x["what"], x["fields"]) for x in found], [("corrected", {"program": ["none", "this test set"]})])
        with self.assertRaises(changes.Unmarked):
            changes.with_reasons(found, {}, "2", "1", "2027-01-01")
        with self.assertRaises(changes.Unmarked):
            changes.compare([case], [{**case, "program": "this test set", "items": ["p001-ref-0002"]}])

    def test_a_correction_needs_a_reason(self):
        found = self.after(lambda l, x: x["p001-ref-0001"].update(text="Another", rev=2))
        with self.assertRaises(changes.Unmarked):
            changes.with_reasons(found, {}, "2", "1", "2027-01-01")
        line, = changes.with_reasons(found, {"p001-ref-0001": {"reason": "a slip", "issue": 12}}, "2", "1", "2027-01-01")
        self.assertEqual((line["reason"], line["issue"], line["version"]), ("a slip", 12, "2"))


class Program(unittest.TestCase):
    ITEM = {"type": "ref", "verdict": "required", "rev": 1}

    def vote(self, who, **more):
        return {"item": "p001-ref-0001", "rev": 1, "vote": "same", "who": who, "saw": "draft", "at": "2027-01-01", **more}

    def test_nothing_said_is_like_anybody(self):
        self.assertEqual(status.derive(self.ITEM, [self.vote("c0001"), self.vote("c0002", program="not stated")]), "validated")
        self.assertEqual(status.derive(self.ITEM, [self.vote("c0001", program="Alder"), self.vote("c0002", program="alder")]), "confirmed")

    def test_people_of_tools_alone_settle_no_dispute(self):
        votes = [self.vote("c0001", program="Alder"), {**self.vote("c0002", program="Birch"), "vote": "wrong"}, self.vote("c0003", program="Cedar"), self.vote("c0004", program="Dogwood")]
        self.assertEqual(status.derive(self.ITEM, votes), "disputed")
        self.assertEqual(status.derive(self.ITEM, votes + [self.vote("c0005")]), "validated")
        self.assertEqual(status.derive(self.ITEM, [v for v in votes if v["vote"] == "same"]), "validated", "no dispute, no such need")

    def test_the_list_of_tools_decides(self):
        lines = [{**x, "status": "draft"} if "status" in x else dict(x) for x in LINES]
        for x in lines:
            x.pop("place", None)
        t = reading.Taking(lines, [])
        vote = {"type": "vote", **self.vote("c0005")}
        t.take([{"type": "header", "format": "testset-reading/1", "pack": "t", "who": "c0005", "saved": "2027-01-01 10:00"}, vote], "Alder")
        self.assertEqual(t.votes[0]["program"], "Alder")
        t = reading.Taking(lines, [])
        t.take([{"type": "header", "format": "testset-reading/1", "pack": "t", "who": "c0005", "saved": "2027-01-01 10:00"}, vote])
        self.assertNotIn("program", t.votes[0])


if __name__ == "__main__":
    unittest.main()
