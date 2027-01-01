"""The list of tools, the list of people, and the card as one page."""
import json
import tempfile
import unittest
from pathlib import Path

from testset_tools import card, files

GOOD = {"name": "Alder", "link": "https://alder.example/", "parts": {"reference_list": {"reads": "yes"}, "outline": {"reads": "in part", "what": "numbered ones", "since": "2.0"}}}


def check(*tools):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "tools.json"
        p.write_text(json.dumps({"format": "testset-tools/1", "tools": list(tools)}), encoding="utf-8")
        return files.check_tools(p)


class Tools(unittest.TestCase):
    def test_a_tool_without_results_is_welcome(self):
        self.assertEqual(check(GOOD, {**GOOD, "name": "Birch", "results": "https://birch.example/card.html?x=1#a"}), ([], 2))

    def test_what_is_refused(self):
        for wrong in ({"link": "http://alder.example/"}, {"link": "javascript:alert(1)"}, {"link": 'https://a.example/"onclick=x'}, {"results": "https://a b.example/"},
                      {"parts": {}}, {"parts": {"minds": {"reads": "yes"}}}, {"parts": {"outline": {"reads": "perfectly"}}}, {"parts": {"outline": {}}}, {"rank": 1}, {"name": ""}):
            self.assertTrue(check({**GOOD, **wrong})[0], wrong)
        self.assertTrue(check({k: v for k, v in GOOD.items() if k != "parts"})[0])
        self.assertTrue(check(GOOD, GOOD)[0])

    def test_every_feature_has_its_part(self):
        root = Path(__file__).resolve().parent.parent
        parts = [p for g in json.loads((root / "data" / "parts.json").read_text(encoding="utf-8"))["groups"] for p in g["parts"]]
        self.assertEqual([p["id"] for p in parts], [*files.load_schema("tools")["properties"]["tools"]["items"]["properties"]["parts"]["properties"]])
        features = json.dumps(files.load_schema("output"))
        for p in parts:
            self.assertTrue(p["feature"] is None or f'"{p["feature"]}"' in features, p)


class People(unittest.TestCase):
    def test_somebody_must_be_named(self):
        self.assertEqual(files.problems_in_contributors([{"id": "c0001", "github": "a-reader"}, {"id": "c0002", "program": "Alder"}]), [])
        self.assertEqual(len(files.problems_in_contributors([{"id": "c0001"}, {"id": "c0002", "name": "x"}, {"id": "c0002", "name": "y"}])), 2)


class Page(unittest.TestCase):
    def test_the_card_page_needs_nothing_and_runs_nothing(self):
        made = {"program": "<script>x</script>", "version": "1", "partial": [], "statuses_counted": ["draft"], "edition": "9", "scorer": "0.1", "mode": "offline",
                "answers": {"confirmed": 2, "of": 9}, "stated": {"run_date": "2027-01-31"}, "groups": [], "fingerprints": {"answers": "00"}}
        text = card.web_page(made)
        self.assertNotIn("<script", text)
        for part in ("&lt;script&gt;", "Data 9", "scorer 0.1", "2027-01-31", "PROVISIONAL", "2 of 9 confirmed by people", "default-src 'none'"):
            self.assertIn(part, text)
