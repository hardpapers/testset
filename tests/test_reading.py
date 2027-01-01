"""The files saved by the reading page: what they do to votes, answers and status; and what the page may not hold."""
import copy
import importlib.util
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "community")]

import build_page  # noqa: E402
from testset_tools import files, reading  # noqa: E402

LINES = files.read_lines(ROOT / "examples/invented/answers.jsonl")
KINDS = ["ref", "note", "caption", "heading", "equation", "figure", "table", "affiliation", "author", "citation", "link", "pagelabel", "metadata", "fields"]


def unread(paper="p001"):
    """The invented answers as drafts nobody has looked at."""
    lines = [copy.deepcopy(x) for x in LINES if x["type"] == "header" or x.get("paper", x.get("id")) == paper]
    for x in lines:
        x.pop("place", None)
        if "status" in x:
            x["status"] = "draft"
    return [x for x in lines if x["type"] != "match"]


def head(who="c0007", program="none"):
    return {"type": "header", "format": "testset-reading/1", "pack": "t", "who": who, "program": program, "saved": "2027-01-01 10:00"}


def blind(lines, paper="p001", who="c0007"):
    """What a perfect reader without proposals saves."""
    out, own = [head(who)], {}
    for kind in KINDS:
        mine = [x for x in lines if x["type"] == kind and x["verdict"] != "none"]
        for n, x in enumerate(mine, 1):
            own[x["id"]] = f"own:{kind}:{n}"
    for kind in KINDS:
        for n, x in enumerate([x for x in lines if x["type"] == kind and x["verdict"] != "none"], 1):
            c = copy.deepcopy(build_page.content(x))
            if "to" in c:
                c["to"] = [own[t] for t in c["to"]]
            a = {"type": "answer", "paper": paper, "of": kind, "n": n, "saw": "nothing", "content": c, "verdict": x["verdict"], "at": "2027-01-01", "seconds": 10}
            if kind == "fields":
                a["ref"] = own[x["ref"]]
            if kind == "figure":
                a["content"]["caption"], a["regions"] = own[x["caption"]], x["regions"]
            out.append(a)
        out.append({"type": "list", "paper": paper, "of": kind, "vote": "same", "saw": "nothing", "at": "2027-01-01", "seconds": 5, "early": True})
    return out


def taken(lines, *readings, votes=()):
    t = reading.Taking(lines, votes)
    for r in readings:
        t.take(r)
    new = t.finish()
    return t, new


class WithoutProposal(unittest.TestCase):
    def sound(self, t, new):
        self.assertEqual(files.problems_in_answers(new, t.votes), [])

    def test_a_perfect_reading_differs_nowhere(self):
        for paper in ("p001", "p002"):
            lines = unread(paper)
            t, new = taken(lines, blind(lines, paper))
            self.assertEqual([d for d in t.differences], [], paper)
            self.sound(t, new)
            kept = [x for x in new if "status" in x and x["verdict"] != "none"]
            self.assertEqual({x["status"] for x in kept}, {"confirmed"})
            self.assertEqual([{**x, "status": ""} for x in new if "status" in x], [{**x, "status": ""} for x in lines if "status" in x])

    def test_two_readers_make_it_validated(self):
        lines = unread()
        t, new = taken(lines, blind(lines), blind(lines, who="c0008"))
        self.assertEqual({x["status"] for x in new if "status" in x and x["verdict"] != "none"}, {"validated"})
        self.sound(t, new)

    def change(self, kind, n, do):
        lines = unread()
        r = blind(lines)
        do(next(x for x in r if x.get("of") == kind and x.get("n") == n)["content"])
        t, new = taken(lines, r)
        self.sound(t, new)
        return t, {x["id"]: x for x in new if "id" in x}

    def test_hyphens_and_line_ends_are_no_difference(self):
        t, _ = self.change("ref", 2, lambda c: c.update(text="Dane P. Films and thre- ads. 2nd ed. Invented Press; 1994"))
        self.assertEqual(t.differences, [])

    def test_another_text_label_or_target_is_one(self):
        for kind, n, do, word in [("ref", 1, lambda c: c.update(text=c["text"] + " 17"), "text"), ("ref", 1, lambda c: c.update(label="11"), "label"),
                                  ("ref", 1, lambda c: c.update(dois=["10.99999/other"]), "dois"), ("citation", 2, lambda c: c["to"].pop(), "to"),
                                  ("heading", 3, lambda c: c.update(level=2), "level"), ("caption", 1, lambda c: c.update(kind="table"), "kind"),
                                  ("table", 1, lambda c: c["rows"][3][2].update(text="1.2"), "rows"), ("author", 1, lambda c: c.update(to=[]), "to"),
                                  ("pagelabel", 2, lambda c: c.update(label="21"), "label"), ("fields", 1, lambda c: c.update(year="2010"), "year")]:
            t, new = self.change(kind, n, do)
            self.assertEqual(len(t.differences), 1, (kind, word, t.differences))
            self.assertIn(word, t.differences[0]["what"])
            self.assertEqual(new[t.differences[0]["item"]]["status"], "disputed")

    def test_one_left_out_and_one_too_many(self):
        lines = unread()
        r = [x for x in blind(lines) if not (x.get("of") == "heading" and x.get("n") == 2)]
        r.append({"type": "answer", "paper": "p001", "of": "heading", "n": 99, "saw": "nothing", "content": {"title": "A part nobody listed", "level": 2, "page": 2}, "verdict": "required", "at": "2027-01-01", "seconds": 3})
        t, new = taken(lines, r)
        self.sound(t, new)
        self.assertEqual(sorted(d["what"] for d in t.differences), ["is not on file", "the reader did not give it"])
        added = next(x for x in new if x.get("title") == "A part nobody listed")
        self.assertEqual((added["status"], added["rev"], added["source"]), ("confirmed", 1, "a person who saw no proposal"))
        whole = next(x for x in new if x["type"] == "complete" and x["of"] == "heading")
        self.assertEqual(whole["rev"], 2)

    def test_first_twenty_only(self):
        """Answers beyond those the reader reached are not called left out."""
        lines = unread()
        r = [head()] + [x for x in blind(lines) if x.get("of") == "ref" and x.get("n", 99) <= 3]
        t, new = taken(lines, r)
        self.assertEqual(t.differences, [])
        self.assertEqual(sum(x.get("status") == "confirmed" for x in new), 3)

    def test_cannot_decide(self):
        lines = unread()
        r = blind(lines)
        next(x for x in r if x.get("of") == "ref" and x.get("n") == 1)["verdict"] = "optional"
        t, new = taken(lines, r)
        self.sound(t, new)
        self.assertEqual([d["what"] for d in t.differences], ["the reader cannot decide"])


class WithProposal(unittest.TestCase):
    def one(self, vote, fix=None, **more):
        r = [head(), {"type": "vote", "item": "p001-ref-0002", "rev": 1, "vote": vote, "who": "c0007", "program": "none", "saw": "draft", "at": "2027-01-01", "seconds": 9, **more}]
        return r + ([{"type": "correction", "item": "p001-ref-0002", "rev": 2, **fix}] if fix else [])

    def test_yes(self):
        t, new = taken(unread(), self.one("same", remark="rule 3?"))
        self.assertEqual(len(t.votes), 1)
        self.assertNotIn("remark", t.votes[0])
        self.assertEqual(t.remarks[0]["remark"], "rule 3?")

    def test_thanks_in_the_header_change_nothing(self):
        lines = unread()
        plain, named, silent = [self.one("same") for _ in range(3)]
        named[0]["thanks"] = {"name": "A. Vale", "github": "a-vale"}
        silent[0]["thanks"] = False
        self.assertEqual(taken(lines, named)[1], taken(lines, plain)[1])
        self.assertEqual(taken(lines, silent)[1], taken(lines, plain)[1])

    def test_a_correction_is_a_new_revision_with_one_vote(self):
        for placed in (True, False):
            lines = unread()
            for i in lines:
                if i["type"] == "ref" and placed:
                    i["regions"] = [[i["page"], 9, 9, 99, 99]]
            t, new = taken(lines, self.one("wrong", {"content": {"label": "2", "text": "Dane P. Films. Invented Press; 1994.", "page": 3}, "regions": [[3, 1, 2, 3, 4]]}))
            x = next(x for x in new if x.get("id") == "p001-ref-0002")
            self.assertEqual((x["rev"], x["text"], x["status"], x.get("regions")), (2, "Dane P. Films. Invented Press; 1994.", "confirmed", [[3, 1, 2, 3, 4]] if placed else None))
            self.assertEqual([(v["rev"], v["vote"]) for v in t.votes], [(1, "wrong"), (2, "same")])
            self.assertEqual(files.problems_in_answers(new, t.votes), [])

    def test_no_reference_at_all(self):
        lines = [x for x in unread() if x["type"] != "citation" and not (x["type"] == "fields" and x["ref"] == "p001-ref-0002")]
        t, new = taken(lines, self.one("wrong", {"verdict": "none"}))
        x = next(x for x in new if x.get("id") == "p001-ref-0002")
        self.assertEqual((x["verdict"], x["rev"], x["status"]), ("none", 2, "confirmed"))

    def test_the_same_file_twice_is_refused(self):
        t, new = taken(unread(), self.one("same"))
        with self.assertRaises(reading.Refused):
            taken(new, self.one("same"), votes=t.votes)

    def test_practice_does_not_count(self):
        t, new = taken(unread(), self.one("same", practice=True))
        self.assertEqual(t.votes, [])

    def test_another_kind_of_file(self):
        with self.assertRaises(reading.Refused):
            taken(unread(), [{"type": "header", "format": "testset-answers/1"}])


class Planted(unittest.TestCase):
    """A line that was wrong on purpose: p001-ref-0002 was shown cut."""
    KEY = [{"paper": "p001", "who": "c0007", "item": "p001-ref-0002", "rev": 1, "what": "cut"}]

    def read(self, vote, fix=None, who="c0007"):
        lines = unread()
        r = [head(who), {"type": "vote", "item": "p001-ref-0002", "rev": 1, "vote": vote, "who": who, "program": "none", "saw": "draft", "at": "2027-01-01", "seconds": 2, "together": 12}]
        t = reading.Taking(lines, (), self.KEY)
        t.take(r + ([{"type": "correction", "item": "p001-ref-0002", "rev": 2, **fix}] if fix else []))
        new = t.finish()
        self.assertEqual(files.problems_in_answers(new, t.votes), [])
        return t, next(x for x in new if x.get("id") == "p001-ref-0002"), next(x for x in lines if x.get("id") == "p001-ref-0002")

    def test_passed_over_it_is_no_vote(self):
        t, new, old = self.read("same")
        self.assertEqual((t.votes, t.planted[0]["found"], t.planted[0]["together"], new["status"]), ([], False, 12, "draft"))

    def test_put_right_it_is_a_vote_for_the_true_line(self):
        true = build_page.content(unread()[[x.get("id") for x in unread()].index("p001-ref-0002")])
        t, new, old = self.read("wrong", {"content": true})
        self.assertEqual(([v["vote"] for v in t.votes], t.planted[0]["found"], new["rev"], new["text"]), (["same"], True, 1, old["text"]))

    def test_put_otherwise_it_is_a_correction(self):
        t, new, old = self.read("wrong", {"content": {"label": "2", "text": "Dane P. Films.", "page": 3}})
        self.assertEqual(([v["vote"] for v in t.votes], new["rev"]), (["wrong", "same"], 2))

    def test_cannot_tell_is_no_vote(self):
        self.assertEqual(self.read("cannot tell")[0].votes, [])

    def test_another_reader_saw_the_true_line(self):
        t, new, old = self.read("same", who="c0008")
        self.assertEqual((len(t.votes), t.votes[0]["together"], t.planted), (1, 12, []))


class Page(unittest.TestCase):
    TEMPLATE = (ROOT / "community/page/reader.html").read_text(encoding="utf-8")

    def test_it_can_send_nothing_and_loads_nothing(self):
        self.assertIn("default-src 'none'", self.TEMPLATE)
        self.assertIn("connect-src 'none'", self.TEMPLATE)
        self.assertEqual(re.findall(r"\b(?:src|href)\s*=\s*[\"']?https?:", self.TEMPLATE), [])
        for word in ("innerHTML", "insertAdjacentHTML", "document.write", "XMLHttpRequest", "sendBeacon", "eval("):
            self.assertNotIn(word, self.TEMPLATE)

    @unittest.skipUnless(importlib.util.find_spec("fitz"), "needs PyMuPDF")
    def test_a_hidden_proposal_is_not_in_the_file(self):
        folder = ROOT / "examples/practice"
        lines = files.read_lines(folder / "answers.jsonl")
        plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
        del plan["lessons"]

        def pack(way, **more):
            plan["papers"] = [{"id": "pra001", "pdf": "practice-1.pdf", "kinds": [{"type": "ref", "way": way, **more}]}]
            page = build_page.build(plan, lines, folder, dpi=20)
            return json.loads(page.split('id="pack">')[1].split("</script>")[0])["papers"][0]["kinds"][0]["items"]
        self.assertEqual(len(pack("draft")), 6)
        self.assertEqual(pack("blind"), [])
        self.assertEqual(len(pack("blind", blind_first=4)), 2)

    @unittest.skipUnless(importlib.util.find_spec("fitz"), "needs PyMuPDF")
    def test_planted_mistakes_stand_only_in_the_key(self):
        folder = ROOT / "examples/practice"
        lines = files.read_lines(folder / "answers.jsonl")
        true = {x["id"]: x for x in lines if "id" in x}
        plan = {"id": "x", "reader": "c0001", "papers": [{"id": "pra003", "pdf": "practice-3.pdf", "planted": 3, "kinds": [{"type": "ref", "way": "draft"}]}]}
        with self.assertRaises(SystemExit):
            build_page.build(plan, lines, folder, dpi=20)
        for _ in range(5):
            key = []
            pack = json.loads(build_page.build(plan, lines, folder, 20, key).split('id="pack">')[1].split("</script>")[0])["papers"][0]
            shown = pack["kinds"][0]["items"]
            self.assertEqual({i["id"] for i in shown if i["content"] != build_page.content(true[i["id"]])}, {k["item"] for k in key})
            self.assertEqual((len(key), pack["planted"], len(shown)), (3, True, 12))
            self.assertEqual({frozenset(i) for i in shown}, {frozenset(("id", "rev", "content", "marks"))})

    @unittest.skipUnless(importlib.util.find_spec("fitz"), "needs PyMuPDF")
    def test_a_proposal_may_not_show_a_hidden_one(self):
        folder = ROOT / "examples/practice"
        lines = files.read_lines(folder / "answers.jsonl")
        base = {"paper": "pra001", "rev": 1, "verdict": "required", "status": "draft", "source": "invented"}
        for kind, item in (("citation", {"type": "citation", "id": "pra001-cit-0001", **base, "page": 1, "text": "[1]", "to": ["pra001-ref-0001"]}),
                           ("fields", {"type": "fields", "id": "pra001-fie-0001", **base, "ref": "pra001-ref-0001", "fields": {"year": "2009"}})):
            plan = {"id": "x", "reader": "c0001", "papers": [{"id": "pra001", "pdf": "practice-1.pdf", "kinds": [{"type": "ref", "way": "blind", "blind_first": 2}, {"type": kind, "way": "draft"}]}]}
            with self.assertRaises(SystemExit):
                build_page.build(plan, lines + [item], folder, dpi=20)

    @unittest.skipUnless(importlib.util.find_spec("fitz"), "needs PyMuPDF")
    def test_a_paper_known_from_a_record_only_shows_no_picture(self):
        folder = ROOT / "examples/practice"
        lines = files.read_lines(folder / "answers.jsonl")
        lines[1].update(licence_from="record", url="https://example.org/paper")
        plan = {"id": "x", "reader": "c0001", "papers": [{"id": "pra001", "pdf": "practice-1.pdf", "kinds": [{"type": "ref", "way": "draft"}]}]}
        page = build_page.build(plan, lines, folder, dpi=20)
        self.assertNotIn("data:image/jpeg", page)


if __name__ == "__main__":
    unittest.main()
