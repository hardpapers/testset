"""The menu of the pages (community/page/pages.js): which page is shown, which is at the left, and what the menu says."""
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
# the few things of a browser that the menu uses
SCRIPT = """
class Element { constructor(tag) { this.tag = tag; this.kids = []; this.on = {}; this.classList = { toggle: (n, x) => { this.some = x; } }; }
  setAttribute(k, v) { this[k] = v === "" ? true : v; } addEventListener(k, f) { this.on[k] = f; } append(...k) { this.kids.push(...k); } replaceChildren(...k) { this.kids = k; } focus() { this.focused = true; } get options() { return this.kids; } }
global.document = { createElement: t => new Element(t) };
const PAGES = require(process.argv[1]), box = new Element("div"), picked = [], out = {};
const menu = PAGES.menu(box, { pick: v => picked.push(v) }), [choice, back] = box.kids, count = [3, 0, 12];
const look = () => ({ words: choice.options.map(o => o.textContent), faint: choice.options.map(o => !!o.disabled), value: choice.value, back: !back.hidden });
const say = (only, here) => { menu.say({ pages: 3, of: n => count[n - 1], only, here }); return look(); };
out.all = say(null, 1); out.five = say(3, 1); out.here = say("here", 2);
for (const v of ["", "here", "3"]) { choice.value = v; choice.on.change(); } back.on.click(); out.picked = picked; out.focused = choice.focused;
out.number = [PAGES.number(null, 4), PAGES.number("here", 4), PAGES.number(2, 4)];
const rect = (top, bottom) => ({ getBoundingClientRect: () => ({ top, bottom }) });
out.at = [PAGES.at(rect(0, 100), [rect(0, 90), rect(95, 185)]), PAGES.at(rect(0, 100), [rect(-60, 30), rect(35, 125)]), PAGES.at(rect(0, 100), [rect(-300, -200), rect(-190, -90), rect(-80, 20)]), PAGES.at(rect(0, 100), [rect(0, 40), rect(45, 85)])];
console.log(JSON.stringify(out));
"""


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        done = subprocess.run(["node", "-e", SCRIPT, str(ROOT / "community/page/pages.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if done.returncode:
            raise AssertionError(done.stderr)
        cls.out = json.loads(done.stdout)

    def test_each_page_says_how_many_and_an_empty_one_is_faint(self):
        self.assertEqual(self.out["all"]["words"], ["All pages", "This page: 1 (3)", "Page 1 (3)", "Page 2", "Page 3 (12)"])
        self.assertEqual(self.out["all"]["faint"], [False, False, False, True, False])

    def test_the_way_back_stands_only_while_one_page_is_shown(self):
        self.assertEqual([(self.out[k]["value"], self.out[k]["back"]) for k in ("all", "five", "here")], [("", False), ("3", True), ("here", True)])

    def test_this_page_names_the_page_at_the_left(self):
        self.assertEqual(self.out["here"]["words"][1], "This page: 2")
        self.assertFalse(self.out["here"]["faint"][1])

    def test_what_is_told_to_the_page(self):
        self.assertEqual(self.out["picked"], [None, "here", 3, None])
        self.assertTrue(self.out["focused"], "the button goes away: the menu takes the place of the keyboard")

    def test_which_page_is_shown(self):
        self.assertEqual(self.out["number"], [None, 4, 2])

    def test_the_page_at_the_left_is_the_one_of_which_most_is_seen(self):
        self.assertEqual(self.out["at"], [1, 2, 3, 1])


if __name__ == "__main__":
    unittest.main()
