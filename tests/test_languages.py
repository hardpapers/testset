"""Every tool is scored on papers in every language: leaving one out costs what missing it costs."""
import copy
import unittest
from pathlib import Path

from testset_tools import baselines, card, files, score

ROOT = Path(__file__).resolve().parent.parent
LINES = files.read_lines(ROOT / "examples/invented/answers.jsonl")


def two_languages(own_group=False, shared=True):
    """The drawn papers of the invented set; the last one is said to be in Chinese, if asked in a group of its own."""
    lines = [x for x in copy.deepcopy(LINES)]
    drawn = [x for x in lines if x["type"] == "paper" and x["group"] == "drawn"]
    for x in drawn:
        x["language"] = "en"
    drawn[-1]["language"] = "zh-CN"
    if own_group:
        lines[0]["groups"].append({"id": "chinese", "kind": "drawn", "shared": shared})
        drawn[-1]["group"] = "chinese"
    keep = {x["id"] for x in drawn}
    lines = [x for x in lines if x["type"] == "header" or x.get("id") in keep or x.get("paper") in keep]
    return files.make_answers(lines), drawn[-1]["id"]


def made(answers, *without):
    out = copy.deepcopy(baselines.perfect(answers, "A"))
    for pid in without:
        del out.papers[pid]
    return card.make(answers, {"A": score.score(answers, out)}, {"A": out}, {}, {}, ("validated",))


def group(c, name):
    return next(g for g in c["groups"] if g["id"] == name)


def row(g, start):
    return next(r for r in g["rows"] if r["row"].startswith(start))


class Languages(unittest.TestCase):
    def test_a_language_left_out_counts_as_missed(self):
        answers, last = two_languages()
        whole, less = group(made(answers), "drawn"), group(made(answers, last), "drawn")
        a, b = row(whole, "References read correctly"), row(less, "References read correctly")
        self.assertEqual([sum(c["of"] for c in x["cells"].values()) for x in (a, b)][0], sum(c["of"] for c in b["cells"].values()))  # as many are asked for
        self.assertGreater(a["languages"]["Chinese"]["of"], 0)
        self.assertEqual((b["languages"]["Chinese"]["n"], b["languages"]["Chinese"]["of"]), (0, a["languages"]["Chinese"]["of"]))
        self.assertEqual(b["languages"]["English"], a["languages"]["English"])

    def test_a_whole_group_cannot_be_left_out(self):
        answers, last = two_languages(own_group=True)
        g = group(made(answers, last), "chinese")
        self.assertNotIn("state", g)
        self.assertEqual({c["n"] for c in row(g, "References read correctly")["cells"].values()}, {0})
        answers, last = two_languages(own_group=True, shared=False)  # papers of one tool only
        self.assertEqual(group(made(answers, last), "chinese")["state"], "not run")

    def test_the_languages_add_up_to_the_whole(self):
        g = group(made(two_languages()[0]), "drawn")
        for r in g["rows"]:
            if any("of" in c for c in r["cells"].values()):
                for k in ("n", "of"):
                    self.assertEqual(sum(c[k] for c in r["cells"].values()), sum(c[k] for c in r["languages"].values()), r["row"])

    def test_the_whole_stands_first_and_one_language_never_alone(self):
        text = card.markdown(made(two_languages()[0]))
        self.assertLess(text.index("| References read correctly"), text.index("by language"))
        self.assertIn("Chinese (papers: 1)", text)
        self.assertNotIn("by language", card.markdown(made(two_languages(own_group=True)[0])).split("## Group: chinese")[1].split("## ")[0])


if __name__ == "__main__":
    unittest.main()
