"""The small parts: cleaning, similarity, pairing, schema check, status."""
import itertools
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from testset_tools import clean, pairing, schema, status  # noqa: E402

EXAMPLE = ROOT / "examples" / "invented"


def slow_distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]


class Clean(unittest.TestCase):
    def test_ligature_accent_hyphen_and_line_end_do_not_matter(self):
        self.assertEqual(clean.letters("Eﬃcient dro-\nplets, Müller"), clean.letters("efficient droplets Muller"))

    def test_other_scripts_are_kept(self):
        self.assertEqual(clean.letters("Капли на стекле, 2009."), "капли" + "на" + "стекле" + "2009")
        self.assertEqual(clean.letters("液滴 (2009)"), "液滴2009")

    def test_identifiers_are_taken_out(self):
        self.assertEqual(clean.body("Vale M. A long invented title. doi:10.99999/abc.1"),
                         clean.body("Vale M. A long invented title. https://doi.org/10.99999/ABC.1"))

    def test_identifiers_stay_when_nothing_else_is_left(self):
        self.assertIn("example", clean.body("Vale https://example.org/a"))

    def test_find_doi(self):
        self.assertEqual(clean.dois("see https://doi.org/10.99999/ABC.(1)2."), ["10.99999/abc.(1)2"])
        self.assertEqual(clean.dois("(doi:10.99999/abc)"), ["10.99999/abc"])
        self.assertEqual(clean.dois("10.99999/ab c"), ["10.99999/ab"], "a DOI cut by a space is a broken DOI")

    def test_find_url_but_not_doi(self):
        self.assertEqual(clean.urls("From https://www.example.org/a/. And https://doi.org/10.99999/x"), ["example.org/a"])


class Similarity(unittest.TestCase):
    def test_distance_equals_the_slow_way(self):
        rng = random.Random(1)
        for _ in range(400):
            a = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 90)))
            b = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 90)))
            self.assertEqual(clean.distance(a, b), slow_distance(a, b), (a, b))

    def test_inside_distance_equals_the_slow_way(self):
        rng = random.Random(2)
        for _ in range(60):
            a = "".join(rng.choice("abc") for _ in range(rng.randint(1, 8)))
            b = "".join(rng.choice("abc") for _ in range(rng.randint(0, 14)))
            best = min(slow_distance(a, b[i:j]) for i in range(len(b) + 1) for j in range(i, len(b) + 1))
            self.assertEqual(clean.distance_inside(a, b), best, (a, b))


class Pairing(unittest.TestCase):
    def test_best_pairing_equals_trying_everything(self):
        rng = random.Random(3)
        for _ in range(300):
            n, m = rng.randint(1, 5), rng.randint(1, 5)
            edges = {(i, j): rng.randint(1, 50) for i in range(n) for j in range(m) if rng.random() < 0.6}
            got = pairing.best_pairs(edges)
            self.assertEqual(len({i for i, _ in got}), len(got))
            self.assertEqual(len({j for _, j in got}), len(got))
            best = (0, 0)
            size = max(n, m)
            for perm in itertools.permutations(range(size)):
                chosen = [edges[i, perm[i]] for i in range(n) if (i, perm[i]) in edges]
                best = max(best, (len(chosen), sum(chosen)))
            self.assertEqual((len(got), sum(edges[p] for p in got)), best)


class Schema(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads((ROOT / "schema" / "answers.schema.json").read_text(encoding="utf-8"))
        self.lines = [json.loads(x) for x in (EXAMPLE / "answers.jsonl").read_text(encoding="utf-8").splitlines()]

    def spoiled(self):
        rng = random.Random(4)
        for line in self.lines:
            if line["type"] == "header":
                continue
            for key in list(line):
                if key == "type":
                    continue
                without = {k: v for k, v in line.items() if k != key}
                yield without
                yield dict(line, **{key: rng.choice([None, -1, "", [], {}, "zzz", ["p1"], True])})
            yield dict(line, surprise=1)

    def test_example_is_right(self):
        for line in self.lines:
            self.assertEqual(schema.errors(line, self.schema), [])

    def test_faults_are_found(self):
        ref = next(x for x in self.lines if x["type"] == "ref")
        self.assertTrue(schema.errors(dict(ref, page=0), self.schema))
        self.assertTrue(schema.errors(dict(ref, page=True), self.schema), "true is not a page number")
        self.assertTrue(schema.errors(dict(ref, extra=1), self.schema))
        self.assertTrue(schema.errors(dict(ref, status="checked"), self.schema))
        self.assertTrue(schema.errors({k: v for k, v in ref.items() if k != "text"}, self.schema))

    def test_same_verdict_as_the_jsonschema_package(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed; it is only used to check our own small checker")
        for name in ("answers", "output", "votes", "library"):
            s = json.loads((ROOT / "schema" / f"{name}.schema.json").read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator.check_schema(s)
        other = jsonschema.Draft202012Validator(self.schema)
        n = 0
        for line in self.spoiled():
            n += 1
            self.assertEqual(not schema.errors(line, self.schema), other.is_valid(line), line)
        self.assertGreater(n, 500)


def vote(who, value="same", rev=1, saw="draft", program="none"):
    return {"item": "p001-ref-0001", "rev": rev, "vote": value, "who": who, "program": program, "saw": saw, "at": "2027-01-01"}


class Status(unittest.TestCase):
    item = {"type": "ref", "id": "p001-ref-0001", "rev": 1, "verdict": "required"}

    def check(self, expected, votes, **change):
        self.assertEqual(status.derive(dict(self.item, **change), votes), expected)

    def test_plain_road(self):
        self.check("draft", [])
        self.check("confirmed", [vote("c0001")])
        self.check("validated", [vote("c0001"), vote("c0002")])

    def test_one_person_twice_is_one(self):
        self.check("confirmed", [vote("c0001"), vote("c0001")])

    def test_two_people_of_one_program_are_one(self):
        self.check("confirmed", [vote("c0001", program="X"), vote("c0002", program="X")])
        self.check("validated", [vote("c0001", program="X"), vote("c0002", program="Y")])

    def test_dispute_and_its_end(self):
        votes = [vote("c0001"), vote("c0002", "wrong")]
        self.check("disputed", votes)
        self.check("validated", votes + [vote("c0003", saw="votes")])
        self.check("disputed", votes + [vote("c0003", "wrong")])

    def test_a_vote_after_seeing_the_others_does_not_validate(self):
        self.check("confirmed", [vote("c0001"), vote("c0002", saw="votes")])

    def test_cannot_tell_is_a_vote_for_optional(self):
        votes = [vote("c0001", "cannot tell"), vote("c0002", "cannot tell")]
        self.check("validated", votes, verdict="optional")
        self.check("disputed", votes)

    def test_correction_needs_new_votes(self):
        old = [vote("c0001"), vote("c0002")]
        self.check("disputed", old + [vote("c0003", rev=2)], rev=2)
        self.check("validated", old + [vote("c0003", rev=2), vote("c0001", rev=2, saw="votes"), vote("c0002", rev=2, saw="votes")], rev=2)

    def test_last_vote_of_a_person_counts(self):
        self.check("confirmed", [vote("c0001", "wrong"), vote("c0001")])

    def test_lookalike_needs_somebody_of_no_program(self):
        match = dict(type="match", group="lookalike")
        self.check("confirmed", [vote("c0001", program="X"), vote("c0002", program="Y")], **match)
        self.check("validated", [vote("c0001", program="X"), vote("c0002")], **match)


if __name__ == "__main__":
    unittest.main()
