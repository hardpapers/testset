"""Counting. Every rule is written in docs/definitions; docs/scoring.md says which count is which.

The result is, for each paper, a list of plain counts ("refs.right": 41). Rates are made from the sums, in card.py.
"""
import json
import re
from collections import Counter

from . import clean
from .about import FIELDS, OF_AUTHOR
from .more import MoreKinds
from .pairing import best_pairs, may_be, pages, real_first, split

LEVELS = (70, 80, 90)  # similarity in per cent; 80 is the main figure
MAIN = 80
GROUPS = ("ordinary", "lookalike", "damaged", "other")
DRAFTS = ("draft", "confirmed", "validated", "disputed")  # for trials
COMPARED = ("draft", "confirmed", "validated", "as-read")  # for two outputs of one program; never for a score
WITH_CAPTION = ("figure", "table", "scheme", "plate", "box", "algorithm", "video", "other")  # what a link may name by kind and number
WAYS = {"exact": ("same",), "wide": ("same", "version", "book")}


class Result:
    def __init__(self):
        self.papers = {}   # paper -> Counter
        self.cases = {}    # (way of counting, match item) -> outcome
        self.items = {}    # (paper, row, answer id) -> right, wrong, or unread (hangs on something that was not read)
        self.faults = []   # (paper, row, kind, answer id or "", what the program gave)
        self.texts = []    # for each fault the letters of the whole text, for compare
        self.things = []   # for each fault the thing in the program's output, if it is one
        self.numbered = set()  # papers in which the program gives a number with some entry
        self.about = set()  # fields of the paper itself that the program reads
        self.links = {}    # paper -> how often it gives each link: Counter of (page, words, target)
        self.by_link = {}  # (paper, row, answer id) -> (that link, True if its words are those of the answer)

    def total(self, papers=None):
        total = Counter()
        for pid in self.papers if papers is None else papers:
            total.update(self.papers[pid])
        return total


def stated(features):
    """Who says nothing about the cells says the same of them as of the tables."""
    return {**({"table_cells": features["tables"]} if "tables" in features else {}), **features}


def about_read(output):
    """The fields of the paper itself that a program reads: those it names, and those it gives in any paper."""
    found = set(output.header.get("metadata_fields", []))
    for paper in output.papers.values():
        given = paper.get("metadata") or {}
        found |= {f for f in FIELDS if given.get(f)}
        found |= {f for f in OF_AUTHOR for a in given.get("authors", []) if isinstance(a, dict) and a.get(f)}
    return found


def score(answers, output, accept=("validated",)):
    """Score one run. accept: the statuses that count; the public figure uses validated only."""
    result = Result()
    features = stated(output.header["features"])
    runs = {f for f, state in features.items() if state == "run"}
    result.about = about_read(output) if "metadata" in runs else set()
    for pid, paper in answers.papers.items():
        if output.header["run"] == "C2" and paper.info.get("tagged") is False:
            result.papers[pid] = Counter()  # without tags C2 is the same file as C1: counted there only
            continue
        given = output.papers.get(pid)
        one = _Paper(paper, given, output.header["run"], runs, accept, result)
        result.papers[pid] = one.count()
    return result


class _Paper(MoreKinds):
    def __init__(self, paper, given, run, features, accept, result):
        self.info, self.items = paper.info, paper.items
        self.failed = given is None or given["status"] != "ok" or _is_empty(given)
        self.given = {} if self.failed else given
        self.run, self.features, self.accept, self.result = run, features, accept, result
        self.c = Counter()
        self.twins = set()      # ids of shown entries that give an entry a second time
        self.true_ref = {}      # id of a shown entry -> (item, part or None)
        self.bad_ref = {}       # id of a shown entry that was not read well -> "wrong", "invented" or "aside"
        self.true_caption = {}
        self.bad_caption = set()
        self.quiet = False
        self.seen = set()       # (entry, part or None) that the program read

    # helpers
    def counts(self, item):
        return item["status"] in self.accept and item["verdict"] != "optional"

    def wanted(self, item):
        return item["status"] in self.accept and item["verdict"] == "required"

    def complete(self, kind):
        return any(x["of"] == kind and self.wanted(x) for x in self.items["complete"])

    def fault(self, row, kind, item="", shown="", thing=None):
        if self.quiet:  # other parts need this one; the program itself says that it does not do it
            return
        self.result.faults.append((self.info["id"], row, kind, item, clean.EMAIL.sub("[e-mail]", " ".join(str(shown).split()))[:200]))
        self.result.texts.append(clean.letters(str(shown)))
        self.result.things.append(thing)

    def tick(self, row, item, good):
        """Note what became of one answer. good: True, False, or None if it hangs on something that was not read."""
        self.result.items[self.info["id"], row, item] = {True: "right", False: "wrong", None: "unread"}[good]

    def count(self):
        self.c["papers.all"] = 1
        self.tick("paper", self.info["id"], not self.failed)
        if self.failed:
            self.c["papers.failed"] = 1
        self.quiet = "references" not in self.features
        self.references()
        self.quiet = False
        if "matching" in self.features and self.run in ("A", "B"):
            self.matching()
        if self.info["structure"]:
            self.quiet = "captions" not in self.features
            self.captions()
            self.quiet = False
            if "outline" in self.features:
                self.outline()
            if "citations" in self.features:
                self.links("citations", "citation")
            for row in ("links", "part_links"):
                if row in self.features:
                    self.links(row, "link")
            if "page_labels" in self.features:
                self.page_labels()
        for name in ("equations", "notes", "metadata", "affiliations", "fields", "figures", "tables"):  # wherever such an answer is validated
            if name in self.features:
                getattr(self, name)()
        return self.c

    # references -----------------------------------------------------------------------------------------------
    def references(self):
        truth, shown = self.items["ref"], self.given.get("refs", [])
        known = [x for t in truth for x in t.get("dois", []) + t.get("urls", [])]
        whole = [[clean.true_form(x, known) for x in [t["text"], *t.get("texts", [])]] for t in truth]
        parts = [[(p["part"], clean.true_form(p["text"], known)) for p in t.get("parts", [])] for t in truth]
        forms = [clean.shown_forms(s["text"], known, s.get("label")) for s in shown]
        near = _near(whole, forms)
        flat = [(i, name, text) for i, ps in enumerate(parts) for name, text in ps]
        near_parts = _near([[text] for _, _, text in flat], forms)
        # a program's entry can only stand for the answer it is most like: a repeated entry is no missing twin
        value = dict(near)
        for (n, j), v in near_parts.items():
            value[flat[n][0], j] = max(v, value.get((flat[n][0], j), 0))
        value = _joined(*split(value, value, truth, shown, self.counts, MAIN * 10000))
        best = {}
        for (_, j), v in value.items():
            best[j] = max(v, best.get(j, 0))

        def weight(i, j, v):  # equal texts, as in two lists, are told apart by the page, then by the number
            return 4 * v + 2 * (shown[j].get("page") in pages(truth[i])) + _same_number(truth[i], shown[j])

        near = {(i, j): (v, weight(i, j, v)) for (i, j), v in near.items() if value.get((i, j)) == best.get(j, -1)}
        near_parts = {(n, j): (v, weight(flat[n][0], j, v)) for (n, j), v in near_parts.items()
                      if value.get((flat[n][0], j)) == best.get(j, -1) == v}
        self.forms = forms
        for level in LEVELS:
            self.read_at(level, truth, shown, whole, near, flat, near_parts)

    def read_at(self, level, truth, shown, whole, near, flat, near_parts):
        main, end = level == MAIN, "" if level == MAIN else str(level)
        # an entry with several works: first all its parts, then the whole
        in_parts = {}
        for n, j in best_pairs({k: w for k, (v, w) in near_parts.items() if v >= level * 10000}):
            in_parts.setdefault(flat[n][0], {})[flat[n][1]] = j
        full = {i for i, ps in in_parts.items() if len(ps) == len(truth[i]["parts"])}
        used = {j for i in full for j in in_parts[i].values()}
        pairs = dict(best_pairs({(i, j): w for (i, j), (v, w) in near.items() if v >= level * 10000 and i not in full and j not in used}))
        used |= set(pairs.values())
        in_parts = {i: ps if i in full else {name: j for name, j in ps.items() if j not in used}
                    for i, ps in in_parts.items() if i not in pairs}
        right, aside, of_none = set(), set(), {}
        read = {}  # item number -> numbers of the shown entries that give it
        for i, t in enumerate(truth):
            if i in pairs:
                j = pairs[i]
                read[i] = [j]
                if self.wanted(t):
                    right.add(j)
                elif self.counts(t):
                    of_none[j] = t
                else:
                    aside.add(j)
            elif i in in_parts:
                js = sorted(in_parts[i].values())
                if i in full and self.wanted(t):
                    read[i] = js
                    right.update(js)
                elif t["verdict"] == "none" and self.counts(t):
                    of_none.update(dict.fromkeys(js, t))
                else:
                    aside.update(js)
        wrong = []
        for j in range(len(shown)):
            if j in right or j in aside:
                continue
            kind = "text that is no reference" if j in of_none else self.what_is_it(j, truth, whole, read, {i for i in read if near.get((i, j), (0,))[0] >= level * 10000})
            if kind is None:
                aside.add(j)
            else:
                wrong.append((j, kind))
        if "references" in self.features:
            self.c["refs.right" + end] = sum(self.wanted(truth[i]) for i in read)
            self.c["refs.wrong" + end] = len(wrong)
            if main:
                self.c["refs.required"] = sum(map(self.wanted, truth))
                self.c["refs.shown"] = len(shown)
                self.c["refs.aside"] = len(aside)
        if not main:
            return
        for i, j in pairs.items():
            self.true_ref[shown[j]["id"]] = (truth[i], None)
            self.seen.add((truth[i]["id"], None))
        for i, ps in in_parts.items():
            for name, j in ps.items():
                self.true_ref[shown[j]["id"]] = (truth[i], name)
                self.seen.add((truth[i]["id"], name))
        for j, kind in wrong:
            twins = [i for i in read if (i, j) in near] if kind == "given twice" else []
            if twins:  # marks on either copy are marks on the entry
                self.twins.add(shown[j]["id"])
                self.true_ref[shown[j]["id"]] = (truth[max(twins, key=lambda i: (near[i, j][1], -i))], None)
            if j not in of_none and shown[j]["id"] not in self.true_ref:
                self.bad_ref[shown[j]["id"]] = "invented" if kind == "invented" else "wrong"
            if twins and all(truth[i]["verdict"] == "none" for i in twins):
                kind = "text that is no reference"  # one more copy of it
            self.fault("references", kind, of_none[j]["id"] if j in of_none else "", shown[j]["text"], shown[j])
        first = {}  # an entry given twice in the same words: which of the two was paired must not matter
        for s in shown:
            if s["id"] in self.true_ref:
                first.setdefault(_same_thing(s), self.true_ref[s["id"]])
        for j in aside:
            if shown[j]["id"] not in self.true_ref and _same_thing(shown[j]) in first:
                self.true_ref[shown[j]["id"]] = first[_same_thing(shown[j])]
            self.bad_ref.setdefault(shown[j]["id"], "aside")
        for i, t in enumerate(truth):
            if self.wanted(t):
                if "references" in self.features:
                    self.tick("reference", t["id"], i in read)
                if i not in read:
                    self.fault("references", "missed", t["id"], t["text"])
        if "references" in self.features:
            self.identifiers(truth, shown, read)
            self.numbers(truth, shown, read)

    def what_is_it(self, j, truth, whole, read, twins):
        """Name the fault of a shown entry without a partner; None if it has to be set aside."""
        text, raw = max(self.forms[j], key=len, default=""), self.given["refs"][j]["text"]
        there = [(i, list(zip(ts, [truth[i]["text"], *truth[i].get("texts", [])]))) for i, ts in enumerate(whole) if truth[i]["verdict"] != "none" or may_be(truth[i], self.given["refs"][j])]
        inside = [i for i, ts in there if any(clean.part_of(text, t) and clean.same_numbers(raw, printed) for t, printed in ts)]
        holds = [i for i, ts in there if any(clean.part_of(t, text) and clean.same_numbers(printed, raw) for t, printed in ts)]
        touched = inside or holds
        if touched and not any(self.counts(truth[i]) for i in touched):
            return None
        if twins:
            return "given twice"
        if touched and all(truth[i]["verdict"] == "none" for i in touched):
            return "text that is no reference"  # cut in another way
        if len(holds) > 1:
            return "entries glued together"
        if any(i in read for i in inside) and any(i in read for i in holds):
            return "given twice"
        if inside:
            return "piece of an entry"
        if holds:
            return "entry with other text"
        return "invented" if self.complete("ref") else None

    def identifiers(self, truth, shown, read):
        for row, field, find, norm in (("doi", "dois", clean.dois, clean.doi), ("url", "urls", clean.urls, clean.url)):
            for i, t in enumerate(truth):
                if not self.wanted(t) or row == "doi" and t.get("doi_doubt"):
                    continue
                printed = {norm(x) for x in t.get(field, [])}
                if i not in read:
                    self.c[row + ".unread"] += len(printed)
                    self.tick(row, t["id"], None)
                    continue
                got = set()
                for j in read[i]:
                    if row in shown[j]:
                        got |= {norm(x) for x in _as_list(shown[j][row])} - {""}
                    else:  # in the text; the printed one counts also without "http" or "doi" in front
                        got |= set(find(shown[j]["text"])) | {x for x in printed if clean.stands_in(x, shown[j]["text"])}
                wrong = got - printed
                self.c[row + ".printed"] += len(printed)
                self.c[row + ".right"] += len(got & printed)
                self.c[row + ".wrong"] += len(wrong)
                self.c[row + ".missing"] += max(0, len(printed - got) - len(wrong))
                self.tick(row, t["id"], got == printed)
                for x in sorted(wrong):
                    self.fault(row, "broken or not printed", t["id"], x)

    def numbers(self, truth, shown, read):
        """The printed number of each entry that was read. It never changes whether the entry itself is right."""
        found, some = [], any(clean.number(s.get("label") or "") for s in shown)
        for i, t in enumerate(truth):
            if not (self.wanted(t) and clean.number(t.get("label", ""))):
                continue
            if i not in read:
                self.tick("reference number", t["id"], None)
                continue
            parts = {clean.number(p["part"]) for p in t.get("parts", [])}
            good = {clean.number(t["label"] + p) for p in ("", *parts)}
            got = {_number_given(t, shown[j]) for j in read[i]} - parts - {""}  # "(b)" alone is the name of a part
            some = some or bool(got)
            self.c["refs.number.required"] += 1
            self.c["refs.number.right"] += bool(got) and got <= good
            self.c["refs.number.wrong"] += not got <= good
            found.append((t, got, good))
        if not some:
            return  # a program that gives no numbers has no faults in them
        self.result.numbered.add(self.info["id"])
        for t, got, good in found:
            self.tick("reference number", t["id"], bool(got) and got <= good)
            if not got or not got <= good:
                self.fault("reference numbers", "wrong number" if got else "no number", t["id"], ", ".join(sorted(got)))

    # matching -------------------------------------------------------------------------------------------------
    def matching(self):
        refs = {t["id"]: t for t in self.items["ref"]}
        self.works = [m for m in self.items["match"] if self.run in m]  # a side left out: nobody has asked
        cases = {}  # reference -> its works
        for m in self.works:
            cases.setdefault(m["ref"], []).append(m)
        marks = self.given.get("marks", [])
        self.c["marks.given"] = len(marks)
        lost = 0 if any("regions" in t for t in refs.values()) else sum("box" in m for m in marks)
        if lost:  # nobody has written down where the entries of this paper stand: leave its works out
            self.c["marks.no_place"] = lost
            for m in self.works:
                for way in WAYS:
                    self.outcome(way, m, "no_place")
            return
        on, late = {}, []  # on: reference -> its marks, each with the part it is about
        for mark in marks:
            place = self.place(mark, refs)
            if place == "late":
                late.append(mark)
            elif place == "nowhere":
                self.c["marks.no_reference"] += 1
                self.fault("matching", "mark on text that is no reference", "", mark["items"])
            elif place == "aside":
                self.c["marks.aside"] += 1
            else:
                on.setdefault(place[0]["id"], []).append((mark, place[1]))
        self.late_marks(late, on, refs, cases)
        for ref, works in cases.items():
            for mark, part in on.get(ref, []):
                self.c["marks.aside"] += not any(self.wanted(m) for m in works if part is None or m.get("part") == part)
            for way in WAYS:
                self.judge(way, works, on.get(ref, []))
        self.c["marks.aside"] += sum(len(ms) for ref, ms in on.items() if ref not in cases)

    def late_marks(self, late, on, refs, cases):
        """Marks on badly read text: the record decides, once all other marks have their place."""
        good = {m["id"]: {k for rel in WAYS["wide"] for k in m[self.run][rel]} for m in self.works}
        places = [(m["ref"], m.get("part"), good[m["id"]]) for m in self.works]
        places += [(ref, None, set().union(*(good[m["id"]] for m in works))) for ref, works in cases.items() if len(works) > 1]
        def fitting(mark, enough):
            return [(ref, part) for ref, part, keys in places if enough(set(mark["items"]), keys) and self.carries(mark["ref"], refs[ref], part)]

        home = {}  # badly read text -> where the first of its marks was placed: all marks on one text are taken together
        first = [(mark, fitting(mark, set.issubset)) for mark in late]
        for mark, fits in sorted(first, key=lambda x: not x[1]):
            if not fits and mark["ref"] not in home:
                fits = fitting(mark, lambda items, keys: bool(items & keys))
            if not fits and mark["ref"] in home:
                ref, part = home[mark["ref"]]
                on[ref].append((mark, part))
                continue
            free = [(ref, part) for ref, part in fits if not any(part is None or p in (None, part) for _, p in on.get(ref, []))]
            if free:
                on.setdefault(free[0][0], []).append((mark, free[0][1]))
                home.setdefault(mark["ref"], free[0])
            elif fits:  # the right record on a second copy or a second piece of an entry
                self.c["marks.second"] += 1
            elif self.bad_ref.get(mark["ref"]) == "aside":
                self.c["marks.aside"] += 1
            else:
                self.c["marks.no_reference"] += 1
                self.fault("matching", "mark on text that fits no entry", "", mark["items"])

    def place(self, mark, refs):
        """The entry under a mark: (item, part), or late, nowhere, aside."""
        if "ref" in mark:
            if mark["ref"] in self.true_ref:
                item, part = self.true_ref[mark["ref"]]
                if item["verdict"] == "none" and self.counts(item):
                    return "nowhere"
                return item, part
            return "late" if mark["ref"] in self.bad_ref else "nowhere"
        if "number" in mark:
            real, none = ([t for t in refs.values() if (t["verdict"] == "none") == x] for x in (False, True))
            there = [t for t in with_number(mark, none) if mark.get("page") in pages(t)]  # on the very page of a look-alike
            found = with_number(mark, real)
            if there and not any(mark["page"] in pages(t) for t in found):
                found = there
            found = found or with_number(mark, none)
        else:
            areas = [(_overlap(mark["page"], mark["box"], t.get("regions", [])), t["verdict"] != "none", -n, t) for n, t in enumerate(refs.values())]
            best = max(areas, key=lambda a: a[:3], default=(0, 0, 0, None))
            found = [best[3]] if best[0] > 0 else []
        if not found:
            return "nowhere" if self.complete("ref") else "aside"
        if found[0]["verdict"] == "none" and self.counts(found[0]):
            return "nowhere"
        return found[0], None

    def carries(self, shown_id, ref, part):
        """Does the badly read text still carry something of this entry?"""
        shown = next(r for r in self.given["refs"] if r["id"] == shown_id)
        if {clean.doi(x) for x in ref.get("dois", [])} & {*map(clean.doi, _as_list(shown.get("doi", ""))), *clean.dois(shown["text"])}:
            return True
        piece = next((p for p in ref.get("parts", []) if p["part"] == part), ref)
        text, truth = clean.letters(shown["text"]), clean.body(piece["text"])
        if any(truth[i:i + 20] in text for i in range(len(truth) - 19)):
            return True
        f = next((x["fields"] for x in self.items["fields"] if x["ref"] == ref["id"] and x.get("part") == part), piece.get("fields", {}))
        title = clean.letters(f.get("title", ""))
        if len(title) >= clean.SHORTEST and title in text:
            return True
        author = (f.get("authors") or [{}])[0]
        clues = [(author.get("family") or author.get("name") or "",), (f.get("year", ""),), (f.get("container", ""),),
                 (f.get("volume", ""), f.get("first_page", ""))]
        return sum(all(x and clean.letters(x) in text for x in clue) for clue in clues) >= 2

    def judge(self, way, works, marks):
        """All works of one entry, one way of counting. All marks on the entry are taken together."""
        good = {m["id"]: {k for rel in WAYS[way] for k in m[self.run][rel]} for m in works}
        known = {m["id"]: {k for rel in WAYS["wide"] for k in m[self.run][rel]} for m in works}
        given = {m["id"]: set() for m in works}  # the records that each work has to answer for
        said, foreign = {}, []
        for mark, part in marks:
            about = [m for m in works if part is None or m.get("part") == part]
            for key in mark["items"]:
                said.setdefault(key, set()).add(mark.get("said", "work"))
                owners = [m for m in about if key in good[m["id"]]] or [m for m in about if key in known[m["id"]]]
                for m in owners:
                    given[m["id"]].add(key)
                if not owners and about:
                    foreign.append((key, about))
        found = {m["id"] for m in works if given[m["id"]] & good[m["id"]]}
        for key, about in foreign:
            # a record of no work of the entry is charged to one work: a present one that was not found, else an
            # absent one, else the first
            charged = min(about, key=lambda m: (not self.wanted(m), m["id"] in found, not good[m["id"]]))
            given[charged["id"]].add(key)
        for m in works:
            keys, present = given[m["id"]], bool(good[m["id"]])
            if keys:
                outcome = "right" if keys <= good[m["id"]] else "wrong" if present else "false"
            elif present:
                outcome = "missed"
            elif self.failed or not self.given.get("refs") and not self.given.get("marks"):
                outcome = "not_run"
            elif self.given.get("refs") and not self.seen & {(m["ref"], None), (m["ref"], m.get("part"))}:
                outcome = "unread"
            else:
                outcome = "silent"
            self.outcome(way, m, outcome, keys, said)

    def outcome(self, way, m, outcome, keys=(), said=None):
        if not self.wanted(m):
            return
        side, name, keys = m[self.run], f"match.{way}.{m['group']}.", set(keys)
        self.c[name + outcome] += 1
        # silence where nothing was read or could be judged is no merit: such works are in neither total
        if outcome in ("right", "wrong", "missed"):
            self.c[name + "present"] += 1
        elif outcome in ("false", "silent"):
            self.c[name + "absent"] += 1
        for rel in ("version", "book"):
            if keys & set(side[rel]) and keys <= set(side[rel]) | set(side["same"]):
                self.c[name + "other_version"] += 1
                self.c[name + "not_labelled"] += any(rel not in said[k] for k in keys & set(side[rel]))
                break
        if outcome in ("wrong", "false") and way == "exact":
            self.fault("matching", "wrong record" if outcome == "wrong" else "mark on an absent work", m["id"], sorted(keys))
        self.tick("record, exact work" if way == "exact" else "record, any version or the book", m["id"],
                  None if outcome in ("not_run", "unread", "no_place") else outcome in ("right", "silent"))
        self.result.cases[way, m["id"]] = outcome

    # structure ------------------------------------------------------------------------------------------------
    def captions(self):
        truth, shown = self.items["caption"], self.given.get("captions", [])
        edges, same_text = {}, set()
        for i, t in enumerate(truth):
            texts = _caption_forms([t["text"], *t.get("texts", [])], t.get("label"))
            for j, s in enumerate(shown):
                alike = max(clean.similarity(a, b) for a in texts for b in _caption_forms([s["text"]], s.get("label")))
                if alike >= MAIN * 10000:
                    same_text.add((i, j))
                if alike >= MAIN * 10000 or _same_label(t, s) and t["page"] == s["page"] and (t["verdict"] != "none" or not clean.letters(s["text"])):
                    edges[i, j] = 1 + alike + 1000000 * _same_label(t, s) + 500000 * (t["page"] == s["page"])
        pairs = real_first(*split(edges, edges, truth, shown, self.counts, 0))
        partner = {j: i for i, j in pairs.items()}
        first = {_same_thing(shown[j]): truth[i] for i, j in sorted(pairs.items(), reverse=True)}
        for j, s in enumerate(shown):
            if j not in partner and _same_thing(s) in first:  # a second copy in the same words: a link to either is a link to the caption
                self.true_caption[s["id"]] = first[_same_thing(s)]
        count = "captions" in self.features
        in_edition = ("figure", "table")
        for i, t in enumerate(truth):
            wanted = self.wanted(t) and t["kind"] in in_edition
            self.c["captions.required"] += count and wanted
            if wanted and count:
                self.tick("caption", t["id"], i in pairs)
            if i not in pairs:
                if wanted and count:
                    self.fault("captions", "missed", t["id"], t["text"])
                    for name in ("label", "page", "text"):
                        self.tick("caption " + name, t["id"], None)
                continue
            j = pairs[i]
            self.true_caption[shown[j]["id"]] = t
            if not (wanted and count):
                continue
            ticks = {"label": _same_label(t, shown[j]) or t["kind"] == shown[j]["kind"] and not t.get("label") and not shown[j].get("label"), "page": t["page"] == shown[j]["page"], "text": (i, j) in same_text}
            self.c["captions.found"] += 1
            for name, good in ticks.items():
                self.c["captions." + name] += good
                self.tick("caption " + name, t["id"], bool(good))
                if not good:
                    self.fault("captions", name + " not right", t["id"], shown[j]["text"])
            self.c["captions.right"] += all(ticks.values())
        for j, s in enumerate(shown):
            t = truth[partner[j]] if j in partner else None
            if t is None:
                self.bad_caption.add(s["id"])
            if not count:
                continue
            self.c["captions.shown"] += 1
            if t is None and (not self.complete("caption") or s["kind"] not in in_edition):
                self.c["captions.aside"] += 1
            elif t is None or t["verdict"] == "none" and self.counts(t):
                self.c["captions.wrong"] += 1
                self.fault("captions", "no caption", "", s["text"], s)
            elif not self.wanted(t) or t["kind"] not in in_edition:
                self.c["captions.aside"] += 1
        if not count:
            for name in [k for k in self.c if k.startswith("captions.")]:
                del self.c[name]

    def outline(self):
        truth, everything = self.items["heading"], self.given.get("outline", [])
        shown = _without_root(everything, self.info["title"], [t for t in truth if t["verdict"] != "none"], [t for t in truth if t["verdict"] == "none" and self.counts(t)])
        root = clean.letters(everything[0]["title"]) if len(shown) < len(everything) else ""
        if root and any(t["verdict"] == "none" and self.counts(t) and may_be(t, everything[0]) and clean.similarity(root, clean.letters(t["title"])) >= MAIN * 10000 for t in truth):
            self.c["outline.shown"] += 1  # else a top entry made of the title costs nothing
            self.c["outline.wrong"] += 1
            self.fault("outline", "no heading", "", everything[0]["title"], everything[0])
        edges, likeness = {}, {}
        for i, t in enumerate(truth):
            texts = {clean.letters(x) for x in [t["title"], *t.get("titles", [])]}
            texts |= {clean.letters(t.get("label", "") + x) for x in [t["title"], *t.get("titles", [])]}
            for j, s in enumerate(shown):
                alike = max(clean.similarity(a, b) for a in texts for b in _heading_forms(s))
                if alike >= MAIN * 10000:
                    likeness[i, j] = alike  # the page tells repeated titles apart
                    edges[i, j] = 1 + alike + max(0, 1000000 - 100000 * abs(t["page"] - (s["page"] or -9)))
        pairs = real_first(*split(edges, likeness, truth, shown, self.counts, MAIN * 10000))
        partner = {j: i for i, j in pairs.items()}
        true_parent = _parents([t["level"] for t in truth], [t["verdict"] == "required" for t in truth])
        shown_parent = _parents([s["level"] for s in shown],
                                [j in partner and truth[partner[j]]["verdict"] == "required" for j in range(len(shown))])
        for i, t in enumerate(truth):
            if not self.wanted(t):
                continue
            self.c["outline.required"] += 1
            self.tick("heading", t["id"], i in pairs)
            if i not in pairs:
                self.fault("outline", "missed", t["id"], t["title"])
                for name in ("page", "level", "parent"):
                    self.tick("heading " + name, t["id"], None)
                continue
            s, up = shown[pairs[i]], true_parent[i]
            self.c["outline.right"] += 1
            parent = None if up is not None and up not in pairs else shown_parent[pairs[i]] == (None if up is None else pairs[up])
            for name, good in (("page", s["page"] == t["page"]), ("level", s["level"] == t["level"]), ("parent", parent)):
                self.c["outline." + name] += bool(good)
                self.tick("heading " + name, t["id"], good)
            self.c["outline.parent_unread"] += parent is None
        for j, s in enumerate(shown):
            self.c["outline.shown"] += 1
            t = truth[partner[j]] if j in partner else None
            if t is None and not self.complete("heading") or t is not None and not self.counts(t):
                self.c["outline.aside"] += 1
            elif t is None or t["verdict"] == "none":
                self.c["outline.wrong"] += 1
                self.fault("outline", "no heading", "", s["title"], s)

    def links(self, row, kind):
        """Pairs (place, target), page by page. Targets are the answers' identifiers."""
        ends = {"citations": ("-ref-",), "links": ("-cap-",), "part_links": ("-equ-", "-hea-")}[row]
        items = {}
        for t in self.items[kind]:
            items.setdefault((t["page"], clean.letters(t["text"])), []).append(t)
        nowhere = {place for place, ts in items.items() if all(self.counts(t) and (t["verdict"] == "none" or not t["to"] and not t.get("to_optional")) for t in ts)}
        shown = []  # [page, words, target, the program's link]
        named = set()  # captions that the program names by kind and number: it needs no caption of its own for that
        junk = []  # links to a shown entry that is no entry at all
        for s in self.given.get("links", []):
            mapped = set()
            for x in s["to"]:
                target = self.target(x, row, s["page"])
                if target is None:
                    continue
                self.c[row + ".shown"] += 1
                if target in ("aside", "invented") and (s["page"], clean.letters(s["text"])) in nowhere:
                    self.link_result(row, None, s)  # no link may be there, whatever it points to
                    continue
                if target == "invented":
                    junk.append(s)
                    continue
                if target == "aside" or target in mapped:
                    self.c[row + ".aside"] += 1
                    continue
                mapped.add(target)
                if isinstance(x, dict):
                    named.add(target)
            shown += [(s["page"], clean.letters(s["text"]), x, s) for x in sorted(mapped)]
        self.result.links.setdefault(self.info["id"], Counter()).update(s[:3] for s in shown)
        read = {t["id"] for t, _ in self.true_ref.values()} | {t["id"] for t in self.true_caption.values()} | named
        truth = {}  # (page, words) -> [items, their targets that can be right]
        unread = set()  # places with a target that was not read
        for t in _either(self.items[kind], shown):
            if t["verdict"] == "none":  # it looks like a citation and is none: a link there is wrong
                t = dict(t, verdict="required", to=[], to_optional=[])
            to = [x for x in t["to"] if any(e in x for e in ends)]
            if t["to"] and not to:
                continue  # it belongs to another row, or to a note, whose mark is judged with the note
            # equations and sections are named by their number, so nothing has to be read before
            seen = [x for x in to if x in read or self.failed or row == "part_links" or row == "links" and "captions" not in self.features]
            if self.wanted(t):
                self.c[row + ".required"] += len(to)
                self.c[row + ".unread"] += len(to) - len(seen)
                if len(seen) < len(to) or any(x not in read and any(e in x for e in ends) for x in t.get("to_optional", [])):
                    unread.add((t["page"], clean.letters(t["text"])))
                for x in to:
                    self.tick(f"{kind} to {_printed(t, x)}", t["id"], False if x in seen else None)
            items, targets = truth.setdefault((t["page"], clean.letters(t["text"])), ([], []))
            items.append(t)
            targets += [(x, t) for x in seen] + [(x, dict(t, verdict="optional")) for x in t.get("to_optional", []) if any(e in x for e in ends)]
        # an invented entry may be what became of a target that was not read, or stand in the place of the right one: that has
        # its fault already. Beside targets that were all read it is one thing too many.
        full = {s[:2] for s in shown}
        for s in junk:
            place = (s["page"], clean.letters(s["text"]))
            extra = place in full and place in truth and place not in unread and all(self.counts(t) for t in truth[place][0])
            self.link_result(row, None, s, aside=not extra)
        # 1. the same words on the same page: how often each target is given, however the program cuts it
        groups = {}
        for s in shown:
            groups.setdefault(s[:2] if s[1] and s[:2] in truth else None, []).append(s)
        rest = [(s, None) for s in groups.pop(None, [])]  # a link, and what it is if it finds no place below
        for place, given in groups.items():
            items, targets = truth[place]
            targets.sort(key=lambda x: not self.wanted(x[1]))
            over = []
            for s in given:
                hit = next((x for x in targets if x[0] == s[2]), None)
                if hit:
                    targets.remove(hit)
                    self.link_result(row, hit[1], s[3], x=s[2], exact=True)
                else:
                    over.append(s)
            nothing = sum(self.wanted(t) and not t["to"] for t in items)  # words that point to nothing here
            for s in over[:nothing]:
                self.link_result(row, None, s[3])
            open_ = sum(self.wanted(x[1]) for x in targets)
            for n, s in enumerate(over[nothing:]):
                if not all(self.counts(t) for t in items):
                    rest.append((s, "aside"))
                else:
                    rest.append((s, "wrong" if n < open_ else None))
        # 2. other words: page and target only, so borders do not matter
        waiting = {True: {}, False: {}}
        for place, (items, targets) in truth.items():
            if place not in groups:
                for x, t in targets:
                    waiting[self.wanted(t)].setdefault((place[0], x), []).append(t)
        rest = [(s, end) for s, end in rest if not self.settle(row, s, waiting[True])]
        # 3. inside words that point to nothing here, such as "Fig. 3 of Vale (1998)"
        for (page, words), (items, _) in truth.items():
            for t in items:
                hit = next((x for x in rest if x[0][0] == page and len(x[0][1]) >= 4 and x[0][1] in words and x[0][2] not in t.get("to_optional", [])), None)
                if (page, words) not in groups and not t["to"] and self.wanted(t) and hit:
                    rest.remove(hit)
                    self.link_result(row, None, hit[0][3])
        for s, end in rest:
            if not self.settle(row, s, waiting[False]):
                self.link_result(row, None, s[3], aside=end == "aside" or end is None and not self.complete(kind))

    def settle(self, row, s, waiting):
        items = waiting.get((s[0], s[2]))
        if not items:
            return False
        self.link_result(row, items.pop(0), s[3], x=s[2])
        return True

    def link_result(self, row, t, s, aside=False, x=None, exact=False):
        if aside or t is not None and not self.wanted(t):
            self.c[row + ".aside"] += 1
        elif t is not None:
            self.c[row + ".right"] += 1
            name = f"{t['type']} to {_printed(t, x)}"
            self.tick(name, t["id"], True)
            self.result.by_link[self.info["id"], name, t["id"]] = (s["page"], clean.letters(s["text"]), x), exact
        else:
            self.c[row + ".wrong"] += 1
            self.fault(row, "wrong target", "", f"page {s['page']}: {s['text']}", s)

    def target(self, x, row, page):
        """An output's target as an answer's identifier; aside if it was badly read; None if it is of another kind."""
        if isinstance(x, dict):
            if row == "links" and x["kind"] in WITH_CAPTION:
                found = [t for t in self.items["caption"] if _same_label(t, x)]
                found = [t for t in found if t["verdict"] != "none"] or found
            elif row == "part_links" and x["kind"] in ("equation", "section"):
                name = clean.number(x["label"])
                items = [t for t in self.items["equation" if x["kind"] == "equation" else "heading"] if t["verdict"] != "none"]
                found = [t for t in items if name and name in (clean.number(t.get("label", "")), clean.number(t.get("title", "")))]
                if not found and x["kind"] == "section":  # number and title together: "2 Methods"
                    whole = clean.letters(x["label"])
                    found = [t for t in items if t.get("label") and whole == clean.letters(t["label"] + t["title"])] or \
                            [t for t in items if clean.letters(t["title"]) in _heading_forms({"title": x["label"]})]
            else:
                return None
            page = x.get("page", page)
            # figure 1 of each chapter: the nearest one
            return min(found, key=lambda t: abs(t["page"] - page))["id"] if found else "aside"
        if x in self.true_ref or x in self.bad_ref:
            if row != "citations":
                return None
            return self.true_ref[x][0]["id"] if x in self.true_ref else "invented" if self.bad_ref[x] == "invented" else "aside"
        if x in self.true_caption or x in self.bad_caption:
            if row != "links":
                return None
            return self.true_caption[x]["id"] if x in self.true_caption else "aside"
        return "aside" if row == "citations" else None

    def page_labels(self):
        given = self.given.get("page_labels") or []
        for t in self.items["pagelabel"]:
            if not self.wanted(t):
                continue
            self.c["page_labels.required"] += 1
            got = given[t["page"] - 1] if t["page"] <= len(given) else None
            good = {clean.number(x) for x in [t["label"], *t.get("labels", [])]}
            self.tick("page label", t["id"], got is not None and clean.number(got) in good)
            if got is not None and clean.number(got) in good:
                self.c["page_labels.right"] += 1
            else:
                self.fault("page labels", "not right", t["id"], got)


def _near(truth, shown):
    """{(answer, shown): similarity} for everything that could be a pair at the lowest level."""
    floor, near, short, index = LEVELS[0] * 10000, {}, [], {}
    flat = [(i, a) for i, texts in enumerate(truth) for a in set(texts)]
    for n, (_, a) in enumerate(flat):
        if len(a) <= 20:
            short.append(n)
        for piece in _threes(a):
            index.setdefault(piece, []).append(n)
    for j, forms in enumerate(shown):
        for b in set(forms):
            # one letter changed touches three pieces of three letters at most: texts that share too few cannot be alike
            shared = Counter(n for piece in _threes(b) for n in index.get(piece, ()))
            for n in {*shared, *short}:
                i, a = flat[n]
                longest = max(len(a), len(b))
                if longest and (longest - max(0, longest - 2 - shared[n]) / 3) * 1000000 >= floor * longest:
                    alike = clean.similarity(a, b)
                    if alike >= floor:
                        near[i, j] = max(alike, near.get((i, j), 0))
    return near


def _threes(text):
    """Pieces of three letters; the second "abc" is another piece than the first."""
    seen = Counter()
    for n in range(len(text) - 2):
        piece = text[n:n + 3]
        seen[piece] += 1
        yield piece, seen[piece]


def _joined(real, rest):
    """Each shown entry with the real answers it can stand for; only if there is none, with the look-alikes."""
    taken = {j for _, j in real}
    return {**{e: v for e, v in rest.items() if e[1] not in taken}, **real}


def _same_thing(x):
    return json.dumps({k: v for k, v in x.items() if k != "id"}, sort_keys=True)


def _is_empty(given):
    """A paper with nothing in it says no more than a crash."""
    return not any(any(x is not None for x in v) if isinstance(v, list) else v for k, v in given.items() if k not in ("paper", "status", "message"))


def _as_list(x):
    return x if isinstance(x, list) else [x]


def _same_number(t, s):
    return "label" in t and clean.number(t["label"]) == clean.number(s.get("label") or clean.label_of(s["text"]))


def _number_given(t, s):
    """The number that a program gives with an entry, apart or in front of the text; a text that begins like a number is none."""
    if s.get("label"):
        return clean.number(s["label"])
    first = clean.number(clean.label_of(s["text"]))
    return "" if first in {clean.number(clean.label_of(x)) for x in [t["text"], *t.get("texts", []), *(p["text"] for p in t.get("parts", []))]} else first


def with_number(mark, refs):
    """The entries that a mark by printed number can mean; more than one if a page is needed."""
    found = [t for t in refs if "label" in t and clean.number(t["label"]) == clean.number(mark["number"])]
    if len(found) < 2 or "page" not in mark:
        return found
    # on that page, else begun on the page before
    return [t for t in found if mark["page"] in pages(t)] or [t for t in found if t["page"] == mark["page"] - 1]


def _overlap(page, box, regions):
    area = 0
    for p, x1, y1, x2, y2 in regions:
        if p == page:
            area += max(0, min(box[2], x2) - max(box[0], x1)) * max(0, min(box[3], y2) - max(box[1], y1))
    return area


def _same_label(a, b):
    return a["kind"] == b["kind"] and bool(a.get("label")) and clean.number(a["label"]) == clean.number(b.get("label") or "")


def _either(items, shown):
    """Where the page contradicts itself, a target has others that may stand `instead` of it: the one that the program gives is taken."""
    exact, left = {s[:3] for s in shown}, Counter((s[0], s[2]) for s in shown)
    left.subtract((t["page"], x) for t in items if not t.get("instead") for x in t["to"])
    out = []
    for t in items:
        if t.get("instead"):
            others, to, free, name = {d["of"]: d["to"] for d in t["instead"]}, [], set(t.get("to_optional", [])), {}
            for x in t["to"]:
                may = [y for y in [x, *others.get(x, [])] if y not in to]
                y = next((y for y in may if (t["page"], clean.letters(t["text"]), y) in exact), None) or next((y for y in may if left[t["page"], y] > 0), x)
                left[t["page"], y] -= 1
                to.append(y)
                free.update(may)
                name[y] = x
            t = dict(t, to=to, to_optional=sorted(free - set(to)), printed=name)
        out.append(t)
    return out


def _printed(t, x):
    """The printed target that x stands for: one answer keeps one name, whichever of its targets is given."""
    return t.get("printed", {}).get(x, x)


def _caption_forms(texts, label):
    """With and without the words "Fig. 3." or "Extended Data Fig. 3." in front."""
    number = label.split()[-1] if label and label.split() else ""
    forms = set()
    for text in texts:
        forms.add(clean.letters(text))
        if number:
            forms.add(clean.letters(re.sub(r"^\W*(?:[^\W\d]+\W+){0,3}?[^\W\d]*\W*" + re.escape(number) + r"\W*", "", text, count=1)))
    return forms


def _heading_forms(s):
    title = s["title"]
    bare = re.sub(r"^\W*(?:[^\W\d]+\s+)?(?:\d+(?:\.\d+)*|[IVXLC]+|[A-Z])[.):]?\s+", "", title, count=1)
    return {clean.letters(x) for x in (title, bare, s.get("label", "") + title)}


def _without_root(shown, title, real=(), none=()):
    """Take away a single top entry made of the paper's title. Known look-alikes below it do not decide whether it is one."""
    def like(s, items):
        return any(clean.similarity(clean.letters(t["title"]), x) >= MAIN * 10000 for t in items if t["verdict"] != "none" or may_be(t, s) for x in _heading_forms(s))
    below = [s for s in shown[1:] if not like(s, none) or like(s, real)]
    if below and all(s["level"] > shown[0]["level"] for s in below) \
            and clean.similarity(clean.letters(shown[0]["title"]), clean.letters(title)) >= MAIN * 10000:
        up = below[0]["level"] - 1
        return [dict(s, level=max(1, s["level"] - up)) for s in shown[1:]]
    return shown


def _parents(levels, real):
    """For each heading the nearest real one above it with a higher level."""
    parents, open_ = [], []
    for n, level in enumerate(levels):
        above = [x for x in open_ if levels[x] < level]
        parents.append(above[-1] if above else None)
        if real[n]:  # a line that is no heading must not cost its neighbours their parent
            open_ = above + [n]
    return parents
