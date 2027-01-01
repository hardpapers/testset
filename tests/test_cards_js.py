"""The one list of a paper (community/page/cards.js): every answer stands in exactly one thing."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "community"))
from build_page import content  # noqa: E402

KINDS = ("metadata", "author", "affiliation", "heading", "note", "pagelabel", "figure", "caption", "link", "table-place", "table", "equation", "ref", "citation")
SCRIPT = """
const CARDS = require(process.argv[1]); let text = ""; process.stdin.on("data", d => text += d).on("end", () => {
  console.log(JSON.stringify(JSON.parse(text).map(kinds => { const all = CARDS.things(kinds); return all.map(t => ({ count: CARDS.count(all.filter(x => x.part === t.part)), part: t.part, page: t.page, name: t.name, lost: !!t.lost, ids: t.ids, roles: t.parts.map(p => p.role), mentions: t.mentions.length })); }))); });
"""


def things(papers):
    done = subprocess.run(["node", "-e", SCRIPT, str(ROOT / "community/page/cards.js")], input=json.dumps(papers), capture_output=True, text=True, encoding="utf-8", timeout=60)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def item(i, **c):
    return {"id": i, "content": c, "marks": [[c.get("page", 1), 0, 0, 1, 1]]}


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Cards(unittest.TestCase):
    def test_every_answer_of_every_paper_once(self):
        lines = [json.loads(x) for x in (ROOT / "data/answers.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        papers, wanted = [], []
        for paper in [i["id"] for i in lines if i["type"] == "paper"]:
            kinds = []
            for k in KINDS:
                mine = [i for i in lines if i.get("paper") == paper and i["type"] == ("table" if k == "table-place" else k) and i["verdict"] != "none"]
                kinds.append({"type": k, "items": [{"id": i["id"] + ("@place" if k == "table-place" else ""), "content": content(i, k), "names": i.get("kind") if k == "link" else None, "marks": i.get("regions", [])} for i in mine]})
            papers.append(kinds)
            wanted.append(sorted(x["id"] for k in kinds for x in k["items"]))
        self.assertTrue(papers)
        for want, got in zip(wanted, things(papers)):
            self.assertEqual(want, sorted(i for t in got for i in t["ids"]))

    def test_a_figure_holds_its_caption_and_its_mentions(self):
        got = things([[{"type": "figure", "items": [item("f1", kind="figure", label="1", caption="c1", page=2), item("f2", kind="figure", label="2", page=3)]},
                       {"type": "caption", "items": [item("c1", kind="figure", label="1", text="Fig. 1", page=2), item("c9", kind="table", label="9", text="Table 9", page=4)]},
                       {"type": "link", "items": [item("l1", text="Figs 1 and 2", to=["c1", "f2"], page=1), {**item("l2", text="Fig. S1", to=[], page=1), "names": "figure"}, item("l3", text="Table 7", to=[], page=1), {**item("l4", text="(3)", to=[], page=1), "names": "equation"}]}]])[0]
        by = {t["name"]: t for t in got}
        self.assertEqual(["f1", "c1", "l1"], by["Figure 1"]["ids"])
        self.assertEqual((["f2"], 1), (by["Figure 2"]["ids"], by["Figure 2"]["mentions"]))  # shown there too, answered at the first
        self.assertEqual("tables", by["Table 9"]["part"])
        self.assertEqual({"figures": ["l2"], "tables": ["l3"], "equations": ["l4"]}, {t["part"]: t["ids"] for t in got if t["lost"]})

    def test_the_place_of_a_table_and_its_cells(self):
        got = things([[{"type": "table-place", "items": [item("t1@place", label="1", caption="c1", page=5)]}, {"type": "table", "items": [item("t1", rows=[], to=["c1"], page=5), item("t2", rows=[], page=6)]},
                       {"type": "caption", "items": [item("c1", kind="table", label="1", text="Table 1", page=5)]}, {"type": "link", "items": [item("l1", text="Table 1", to=["t1"], page=1)]}]])[0]
        self.assertEqual([["t1@place", "c1", "t1", "l1"], ["t2"]], [t["ids"] for t in got])

    def test_a_citation_without_a_reference(self):
        got = things([[{"type": "ref", "items": [item("r1", label="1", text="A", page=7)]}, {"type": "citation", "items": [item("q1", text="[1]", to=["r1"], page=1), item("q2", text="[16]", to=[], page=1)]}]])[0]
        self.assertEqual([["r1", "q1"], ["q2"]], [t["ids"] for t in got])
        self.assertTrue(got[1]["lost"])

    def test_what_is_counted_is_what_one_sees(self):
        got = things([[{"type": "metadata", "items": [item("m1", field="title", value="A"), item("m2", field="year", printed=False)]}, {"type": "author", "items": [item("a1", name={"name": "B"})]},
                       {"type": "ref", "items": [item("r1", label="1", text="A", page=7)]}, {"type": "citation", "items": [item("q1", text="[1]", to=["r1"]), item("q2", text="[16]", to=[])]}]])[0]
        self.assertEqual({"paper": 3, "references": 1}, {t["part"]: t["count"] for t in got})


if __name__ == "__main__":
    unittest.main()
