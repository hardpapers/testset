"""Every page of the website shows the numbers that stand in the files: of the site and of the data."""
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def wrong(out):
    """The pages that show other numbers than data/versions.json and data/answers.jsonl, or none."""
    last = json.loads((out / "data/versions.json").read_text(encoding="utf-8"))["versions"][-1]
    with open(out / "data/answers.jsonl", encoding="utf-8") as f:
        edition = json.loads(f.readline())["edition"]
    found = [] if edition == last["data"] else [f"data/answers.jsonl says {edition}, data/versions.json {last['data']}"]
    for p in sorted(out.rglob("*.html")):
        name = p.relative_to(out).as_posix()
        if name == "community/page/reader.html":  # the empty form of the correction pages
            continue
        shown = set(re.findall(r'<span class="numbers"><a [^>]*>Site ([^<]*)</a> · <a [^>]*>Data ([^<]*)</a></span>', p.read_text(encoding="utf-8")))
        if not shown and name.startswith("correct/") and last["release"] == "0.1.5":  # 0.1.5 keeps the correction pages of 0.1.4, so that answers kept in a browser stay visible
            continue
        if shown != {(last["release"], last["data"])}:
            found.append(f"{name} shows {sorted(shown) or 'no numbers'}")
    return found


def check(out):
    if found := wrong(Path(out)):
        raise SystemExit("the numbers of site and data:\n  " + "\n  ".join(found))


class Numbers(unittest.TestCase):
    def small(self, page, edition="0.3"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        out = Path(folder.name)
        (out / "data").mkdir()
        (out / "data/versions.json").write_text('{"versions": [{"release": "0.1.4", "data": "0.2"}, {"release": "0.1.5", "data": "0.3"}]}', encoding="utf-8")
        (out / "data/answers.jsonl").write_text(json.dumps({"edition": edition}) + "\n", encoding="utf-8")
        (out / "a.html").write_text(page, encoding="utf-8")
        return wrong(out)

    def line(self, site, data):
        return f'<span class="numbers"><a href="x">Site {site}</a> · <a href="x">Data {data}</a></span>'

    def test_right(self):
        self.assertEqual(self.small(self.line("0.1.5", "0.3")), [])

    def test_old_or_missing_numbers_are_found(self):
        for page in (self.line("0.1.4", "0.3"), self.line("0.1.5", "0.2"), self.line("0.1.5", "0.3") + self.line("0.1.4", "0.2"), "<p>nothing</p>"):
            self.assertEqual(len(self.small(page)), 1, page)

    def test_answers_of_another_edition_are_found(self):
        self.assertEqual(len(self.small(self.line("0.1.5", "0.3"), edition="0.2")), 1)

    @unittest.skipUnless((ROOT / "index.html").exists(), "no built website here; site/build.py makes the same check")
    def test_this_website(self):
        self.assertEqual(wrong(ROOT), [])


if __name__ == "__main__":
    unittest.main()
