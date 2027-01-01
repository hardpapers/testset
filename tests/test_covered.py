"""What is covered in our pictures is in none of our word lists either, and the PDF is not touched."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "community"))
try:
    from place import COVERED, Pages
except ImportError:
    COVERED = None


@unittest.skipIf(COVERED is None, "needs PyMuPDF")
class Covered(unittest.TestCase):
    def test_words_and_portraits_are_gone(self):
        papers = {x["id"]: x for x in map(json.loads, (ROOT / "data/answers.jsonl").read_text(encoding="utf-8").splitlines()) if x["type"] == "paper"}
        for name, n, box, words in COVERED:
            path = ROOT / "data/pdfs" / f"{name}.pdf"
            pages = Pages(path)
            inside = [w[4] for w in pages.words[n] if w[0] > box[0] and w[2] < box[2] and w[1] > box[1] and w[3] < box[3]]
            self.assertEqual(" ".join(inside), words)
            self.assertFalse([w for page in pages.words.values() for w in page if "@" in w[4]])
            self.assertFalse([i for i in pages.pdf[n - 1].get_image_info() if i["bbox"][1] > box[1] and i["bbox"][0] > box[0]])
            self.assertIn("covered", papers[name]["note"])
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), papers[name]["sha256"])


if __name__ == "__main__":
    unittest.main()
