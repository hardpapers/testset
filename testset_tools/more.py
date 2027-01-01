"""Counting of equations, notes, metadata, authors, affiliations, fields of a reference, figures and tables. Rules: docs/definitions."""
import json
import re
import unicodedata
from bisect import bisect_left
from collections import Counter

from . import about, clean
from .pairing import NO_PAGE, best_pairs, nearest_only, real_first, split
from .status import of_place

SAME = 800000  # similarity 0.80
FIELDS = ("authors", "title", "year", "container", "volume", "issue", "first_page", "last_page", "publisher")
HALF = 500000  # an address of which half is there was found
STARS = str.maketrans(dict.fromkeys("\u2217\u204e\u2731\ufe61", "*"))  # signs printed for a star
_JUNIOR = re.compile(r",?\s*\b(?:Jr|Sr)\b\.?")  # not in capitals: "Vale JR" has two initials
_NO_NAME = re.compile(r"[\d*\u2020\u2021\u00a7\u00b6#]")
_GROUP = re.compile(r"\b(?:the|collaborations?|consortium|group|team|network|study|investigators|on behalf of|for)\b", re.I)
PARTS = ("institutions", "departments", "city", "country")
_HAN = re.compile("[\u3400-\u9fff\uac00-\ud7af]")
_LEAD = re.compile(r"^(?:(?:permanent\s+)?address\s*:|affiliations?\s*:|on\s+leave(?:\s+of\s+absence)?\s+from\b|from\s+the\b)\s*(?:the\b)?", re.I)  # words in front of an address
_CONTACT = re.compile(r"\[e-mail\]|\b(?:e-?mails?|tel|phone|fax)\b[.:]*(?:\s*(?:address|:))*(?:\s*\+?[\d()\s./-]{6,})?", re.I)


class MoreKinds:
    """Part of score._Paper."""

    def equations(self):
        """Only numbered equations are scored. Right: number and page. The place is looked at apart, where both sides give one."""
        truth, shown = self.items["equation"], self.given.get("equations", [])
        edges = {}
        for i, t in enumerate(truth):
            for j, s in enumerate(shown):
                number = bool(t.get("label")) and _label(t["label"]) == _label(s.get("label", ""))
                page, place = t["page"] == s["page"], _same_place(t, s)
                if number or page and place:
                    edges[i, j] = 1 + 8 * (number and page) + 4 * bool(place) + 2 * number + ("box" in s)
        pairs = real_first(*split(edges, edges, truth, shown, self.counts))
        partner = {j: i for i, j in pairs.items()}
        for i, t in enumerate(truth):
            if not (self.wanted(t) and t.get("label")):
                continue
            self.c["equations.required"] += 1
            s = shown[pairs[i]] if i in pairs else None
            good = s is not None and t["page"] == s["page"] and _label(t["label"]) == _label(s.get("label", ""))
            self.c["equations.right"] += good
            self.tick("equation", t["id"], good)
            place = _same_place(t, s) if good else None
            self.tick("equation place", t["id"], place)
            if place is not None:
                self.c["equations.placed"] += 1
                self.c["equations.place"] += place
            if not good:
                self.fault("equations", "missed" if s is None else "number or page not right", t["id"], "" if s is None else (s["page"], s.get("label", "")))
        for j, s in enumerate(shown):
            self.c["equations.shown"] += 1
            t = truth[partner[j]] if j in partner else None
            if not s.get("label") and (t is None or t["verdict"] == "none") or t is None and not self.complete("equation") or t is not None and (not self.counts(t) or not t.get("label")):
                self.c["equations.aside"] += 1
            elif t is None or t["verdict"] == "none":
                self.c["equations.wrong"] += 1
                self.fault("equations", "no numbered equation", "", (s["page"], s.get("label", "")), s)

    def notes(self):
        """Right: the text of the note. Its mark, its page and the page where the mark stands in the text are looked at apart."""
        truth, shown = self.items["note"], self.given.get("notes", [])
        addresses = [_address(f["text"]) for t in self.items["affiliation"] for f in forms(t)]  # often printed as a note: neither right nor wrong here
        edges, likeness = {}, {}
        for i, t in enumerate(truth):
            for j, s in enumerate(shown):
                alike = max(clean.similarity(_note(t["text"]), form) for form in _without_mark(s, t.get("mark")))
                if alike >= SAME:
                    likeness[i, j] = alike
                    edges[i, j] = 8 * alike + 4 * (t["page"] == s["page"]) + 2 * _same_mark(t, s) + (t.get("called") == s.get("called"))
        pairs = real_first(*split(edges, likeness, truth, shown, self.counts, SAME))
        partner = {j: i for i, j in pairs.items()}
        scored = lambda t: t["where"] in ("foot", "end")  # noqa: E731
        for i, t in enumerate(truth):
            if not (self.wanted(t) and scored(t)):
                continue
            self.c["notes.required"] += 1
            self.tick("note", t["id"], i in pairs)
            if i not in pairs:
                self.fault("notes", "missed", t["id"], t["text"])
                continue
            s = shown[pairs[i]]
            self.c["notes.right"] += 1
            for name, good in (("mark", _same_mark(t, s)), ("page", t["page"] == s["page"]), ("called", t.get("called") == s.get("called") if "called" in t else None)):
                self.tick("note " + name, t["id"], good)
                if good is not None:
                    self.c["notes." + name] += good
                    self.c[f"notes.{name}.of"] += 1
        for j, s in enumerate(shown):
            self.c["notes.shown"] += 1
            t = truth[partner[j]] if j in partner else None
            if t is None and (not self.complete("note") or _only_addresses(s, addresses)) \
                    or t is not None and (not self.counts(t) or not scored(t)):
                self.c["notes.aside"] += 1
            elif t is None or t["verdict"] == "none":
                self.c["notes.wrong"] += 1
                self.fault("notes", "no note", "", s["text"], s)

    def metadata(self):
        """Title, authors and DOI printed in the paper about itself."""
        self.authors()
        given = self.given.get("metadata") or {}
        self.about(given)
        for t in self.items["metadata"]:
            if not self.wanted(t) or "field" in t:
                continue
            titles = [x for x in (t.get("title"), " ".join(x for x in (t.get("title"), t.get("subtitle")) if x), *t.get("other_titles", [])) if x]
            unsure = t.get("unsure", [])  # nobody has asked, or the page does not settle it
            if "title" not in unsure:
                self.one_value("metadata.title", t["id"], bool(titles), given.get("title"),
                               lambda x: any(clean.similarity(clean.letters(x), clean.letters(y)) >= SAME for y in titles))
            if "doi" not in unsure:
                self.one_value("metadata.doi", t["id"], bool(t.get("doi")), given.get("doi"), lambda x: clean.doi(x) == clean.doi(t.get("doi", "")))

    def about(self, given):
        """One answer for each field that the paper prints about itself."""
        items = {}
        for t in self.items["metadata"]:
            if "field" in t:
                items.setdefault(t["field"], []).append(t)
        read = lambda f: [t for t in items.get(f, []) if "value" in t]  # noqa: E731
        for t in items.get("title", []):
            if self.wanted(t):
                names = [x for y in read("title") + read("title_other") for x in about.values(y)]
                self.one_value("metadata.title", t["id"], "value" in t, given.get("title"), lambda x: any(clean.similarity(clean.letters(x), clean.letters(y)) >= SAME for y in names))
        for t in items.get("doi", []):
            if self.wanted(t):
                self.one_value("metadata.doi", t["id"], "value" in t, given.get("doi"), lambda x: clean.doi(x) in [clean.doi(y) for y in about.values(t)])
        elsewhere = given.get("from", {})
        for f in about.FIELDS:
            if f not in items or f not in self.result.about:
                continue  # a field that the program never gives costs nothing
            if f in about.OF_AUTHOR:
                self.about_authors(f, items[f], f in elsewhere)
                continue
            shown = [] if f in elsewhere else [x for x in (given.get(f) if isinstance(given.get(f), list) else [given.get(f)]) if x]
            if f == "keywords":
                self.keywords(items[f], shown)
                continue
            truth = read(f)
            pairs = dict(best_pairs({(i, j): 1 + self.wanted(t) for i, t in enumerate(truth) for j, s in enumerate(shown) if about.same(f, t, s)}))
            # the one name of a journal that is printed, full or short, is never a wrong one
            other = read({"journal": "journal_short", "journal_short": "journal"}.get(f, ""))
            free = {j for j, s in enumerate(shown) if j not in pairs.values() and any(about.same(f, t, s) for t in truth + other)}
            self.about_field(f, items[f], {truth[i]["id"] for i in pairs}, [s for j, s in enumerate(shown) if j not in pairs.values() and j not in free])

    def about_field(self, f, items, right, wrong):
        """items: all answers of this field; right: ids of those that were given; wrong: values that stand for none of them."""
        name = "metadata." + f
        if any(not self.counts(t) for t in items):  # the page does not settle it
            wrong = []
        printed = [t for t in items if self.wanted(t) and "value" in t]
        self.c[name + ".required"] += len(printed)
        self.c[name + ".right"] += sum(t["id"] in right for t in printed)
        self.c[name + ".wrong"] += len(wrong)
        for t in items:
            if self.wanted(t):
                good = t["id"] in right if "value" in t else not wrong
                self.tick("metadata " + f, t["id"], good)
                if not good and "value" in t and not wrong:
                    self.fault("metadata", f + " missed", t["id"], "")
        for s in wrong:
            self.fault("metadata", f + (" not right" if printed else " not printed"), items[0]["id"], s)

    def keywords(self, items, shown):
        """One by one, in any order. The list is right as a field if all are there and no other."""
        words = [(t, w) for t in items if "value" in t for w in t["value"]]
        pairs = dict(best_pairs({(i, j): clean.similarity(clean.letters(w), clean.letters(s)) for i, (_, w) in enumerate(words) for j, s in enumerate(shown)
                            if clean.similarity(clean.letters(w), clean.letters(s)) >= SAME}))
        wrong = [s for j, s in enumerate(shown) if j not in pairs.values()] if all(self.counts(t) for t in items) else []
        for i, (t, _) in enumerate(words):
            if self.wanted(t):
                self.c["metadata.words.required"] += 1
                self.c["metadata.words.right"] += i in pairs
        self.c["metadata.words.wrong"] += len(wrong)
        whole = {t["id"] for t in items if "value" in t and not wrong and all(i in pairs for i, (x, _) in enumerate(words) if x is t)}
        self.about_field("keywords", items, whole, [", ".join(wrong)] if wrong else [])

    def about_authors(self, f, items, elsewhere):
        """ORCID and e-mail stand beside an author: right only beside the right one."""
        truth, shown, pairs, _, copies = self.people()
        at = {t["id"]: i for i, t in enumerate(truth)}
        said = {} if elsewhere else {j: s[f] for j, s in enumerate(shown) if isinstance(s, dict) and s.get(f)}
        right, used = set(), set()
        for t in items:
            i = at.get(t.get("author"))
            for j in [pairs[i], *copies.get(i, [])] if i in pairs and "value" in t else []:
                if j in said and (f == "email" or about.orcid(str(said[j])) == about.orcid(t["value"])):
                    right.add(t["id"])
                    used.add(j)
        self.about_field(f, items, right, [s if f == "orcid" else "beside another author" for j, s in said.items() if j not in used])

    def authors(self):
        truth, shown, pairs, form, copies = self.people()
        partner = {j: i for i, j in pairs.items()}
        again = {j for js in copies.values() for j in js}
        in_order = {i for n in set(form.values()) for i in _longest_row([(i, j) for i, j in pairs.items() if form[i] == n and self.wanted(truth[i])])}  # each language has its own row
        for i, t in enumerate(truth):
            if self.wanted(t):
                self.c["authors.required"] += 1
                self.c["authors.right"] += i in pairs
                self.tick("author", t["id"], i in pairs)
                self.tick("author order", t["id"], i in in_order if i in pairs else None)
                self.c["authors.order"] += i in in_order
                if i not in pairs:
                    self.fault("metadata", "author missed or misread", t["id"], " ".join(t["name"].values()))
        for j, s in enumerate(shown):
            t = truth[partner[j]] if j in partner else None
            if t is None and j not in again and self.complete("author") or t is not None and self.counts(t) and t["verdict"] == "none":
                self.c["authors.wrong"] += 1
                self.fault("metadata", "author not printed or misread", "", _said(s))

    def people(self):
        """Answers, given authors, pairs, the language each pair was read in, and for each answer the given authors that repeat it in another form."""
        if not hasattr(self, "_people"):
            truth, shown = self.items["author"], (self.given.get("metadata") or {}).get("authors", [])
            nobody = [i for i, t in enumerate(truth) if t["verdict"] == "none"]  # an editor, a reviewer: they get the names that are left
            slots = [(i, _language(f, n), f["name"]) for i, t in enumerate(truth) for n, f in enumerate(forms(t)) if i not in nobody]
            languages = list(dict.fromkeys(["", *(x for _, x, _ in slots)]))
            has = {(i, x) for i, x, _ in slots}
            # a name without a second form, in a paper with two bylines, may stand in both with the same letters
            slots += [(i, x, t["name"]) for i, t in enumerate(truth) for x in languages if (i, x) not in has and "also" not in t and i not in nobody]
            slots.sort(key=lambda x: (languages.index(x[1]), x[0]))
            found = {}
            for k, j in pair_people([x[2] for x in slots], shown, [x[1] for x in slots]):
                found.setdefault(slots[k][1], {})[slots[k][0]] = j
            pairs, form, copies = {}, {}, {}
            for x in sorted(found, key=lambda x: (-len(found[x]), languages.index(x))):  # the language read best goes first
                for i, j in found[x].items():
                    if i in pairs:
                        copies.setdefault(i, []).append(j)
                    else:
                        pairs[i], form[i] = j, x
            taken = {*pairs.values(), *(j for js in copies.values() for j in js)}
            left = [j for j in range(len(shown)) if j not in taken]
            for k, j in pair_people([truth[i]["name"] for i in nobody], [shown[j] for j in left]):
                pairs[nobody[k]], form[nobody[k]] = left[j], ""
            for i, t in enumerate(truth):
                if self.wanted(t) and any("language" in f for f in t.get("also", [])):
                    for n, f in enumerate(forms(t)):
                        self.tick(f"author, form {n + 1}", t["id"], i in found.get(_language(f, n), {}) if i in pairs else None)
            self._people = truth, shown, dict(sorted(pairs.items())), form, copies
        return self._people

    def affiliations(self):
        """Addresses found; their text, mark, page and parts; joined to the right authors."""
        truth, shown = self.items["affiliation"], self.given.get("affiliations", [])
        texts = [[[_address(x) for x in [f["text"], *f.get("texts", [])]] for f in forms(t)] for t in truth]
        edges, likeness, best = {}, {}, {}
        for j, s in enumerate(shown):
            if s.get("kind", "affiliation") != "affiliation":
                continue
            for i, t in enumerate(truth):
                said = {_address(s["text"]), _address(s["text"], s.get("mark"))}
                alike, _, n = max((max(clean.similarity(a, b) for a in texts[i][n] for b in said), f["page"] == s.get("page"), -n) for n, f in enumerate(forms(t)))
                if alike >= HALF:
                    f = best[i, j] = forms(t)[-n]
                    likeness[i, j] = alike
                    edges[i, j] = 16 * alike + 4 * _same_mark(f, s) + 2 * (f["page"] == s.get("page")) + bool(s.get("parts"))
        # two addresses that lost their department look the same: then the mark tells them apart
        by_mark = {(i, j): w for (i, j), w in edges.items() if shown[j].get("mark") and _same_mark(best[i, j], shown[j])}
        real, rest = split(edges, likeness, truth, shown, self.counts, SAME, copies=True)
        for e, w in by_mark.items():
            if truth[e[0]]["verdict"] != "none" and not any(j == e[1] for _, j in rest):
                real[e] = w
        edges = {**rest, **real}
        pairs = real_first(real, rest)
        partner = {j: i for i, j in pairs.items()}
        means = {}  # id of a given address -> number of the answer it stands for, also if it is a second copy
        for (i, j), w in sorted(edges.items(), key=lambda e: (e[1], -e[0][0])):
            if j in partner or likeness[i, j] >= SAME:
                means[shown[j]["id"]] = partner.get(j, i)
        for (i, j), w in sorted(edges.items(), key=lambda e: (-likeness[e[0]], -e[1], e[0])):  # another printed form, misread: the first of each form is set aside too
            if i in pairs and shown[j]["id"] not in means and best[i, j] not in [best[i, k] for k, s in enumerate(shown) if means.get(s["id"]) == i and (i, k) in best]:
                means[shown[j]["id"]] = i
        copies = {i: [j for j, s in enumerate(shown) if means.get(s["id"]) == i and (i, j) in best] for i in pairs}
        # one copy for each author and one more (a cover page) is usual; beyond that it is guessing
        most = 2 + len((self.given.get("metadata") or {}).get("authors", []))
        too_many = set()
        for i, js in copies.items():
            for f in forms(truth[i]):  # each printed form may be given that often
                same = [j for j in js if best[i, j] is f]
                too_many.update([j for j in same if j != pairs[i]][most - (pairs[i] in same):])
        # two addresses whose short form (or translation) has the same letters: one reading stands for both
        twins = {i: {i} for i in pairs}
        for j, i in partner.items():
            for k, t in enumerate(truth):
                if k != i and (t["verdict"] == "none") == (truth[i]["verdict"] == "none") and _address(best[i, j]["text"]) in [_address(f["text"]) for f in forms(t)]:
                    twins[i].add(k)
                    if k not in pairs:
                        pairs[k], likeness[k, j] = j, likeness[i, j]
                        best[k, j] = next(f for f in forms(t) if _address(f["text"]) == _address(best[i, j]["text"]))
        for i, t in enumerate(truth):
            if not self.wanted(t):
                continue
            self.c["affiliations.required"] += 1
            self.c["affiliations.right"] += i in pairs
            self.tick("affiliation", t["id"], i in pairs)
            if i not in pairs:
                self.fault("affiliations", "missed", t["id"], t["text"])
            s, f = (shown[pairs[i]], best[i, pairs[i]]) if i in pairs else ({"text": ""}, t)
            if any("language" in x for x in t.get("also", [])):
                well = i in pairs and likeness[i, pairs[i]] >= SAME  # else the loss has its name already
                for n in range(len(forms(t))):
                    self.tick(f"affiliation, form {n + 1}", t["id"], any(clean.similarity(x, _address(shown[j]["text"], shown[j].get("mark"))) >= SAME for x in texts[i][n] for a, j in likeness if a == i) if well else None)
            for name, good in (("text", likeness.get((i, pairs.get(i)), 0) >= SAME), ("mark", _same_mark(f, s) and not any(shown[j].get("mark") and not _same_mark(best[i, j], shown[j]) for j in copies.get(i, []) if best[i, j] is f)), ("page", f["page"] == s.get("page"))):
                good = good if i in pairs and not (name == "page" and f["page"] == NO_PAGE) else None
                self.c["affiliations." + name] += bool(good)
                self.tick("affiliation " + name, t["id"], good)
                if good is False:
                    self.fault("affiliations", name + " not right", t["id"], s["text"])
            if i in pairs and "parts" in f:
                self.address_parts(t["id"], f["parts"], s.get("parts", {}), t.get("unsure", []))
        for j, s in enumerate(shown):
            self.c["affiliations.shown"] += 1
            t = truth[partner[j]] if j in partner else None
            if t is None and s["id"] in means and truth[means[s["id"]]]["verdict"] == "none":
                t = truth[means[s["id"]]]  # one more copy of what must not be there
            if s.get("kind", "affiliation") != "affiliation" or t is None and (s["id"] in means and j not in too_many or not self.complete("affiliation")) or t is not None and not self.counts(t):
                self.c["affiliations.aside"] += 1
            elif t is None or t["verdict"] == "none":
                self.c["affiliations.wrong"] += 1
                self.fault("affiliations", "no affiliation of an author", "", s["text"], s)
        self.joined({s: {truth[k]["id"] for k in twins.get(i, {i})} for s, i in means.items()}, {truth[i]["id"] for i in pairs})

    def address_parts(self, item, printed, given, unsure):
        for name in PARTS:
            if name in unsure:
                continue
            real, got = (x.get(name, []) if name.endswith("s") else [x[name]] if x.get(name) else [] for x in (printed, given))
            least = SAME if name.endswith("s") else 1000000
            edges = {(i, j): v for i, a in enumerate(real) for j, b in enumerate(got) if (v := clean.similarity(clean.letters(a), clean.letters(b))) >= least}
            right = len(best_pairs(edges))
            self.c[f"parts.{name}.required"] += len(real)
            self.c[f"parts.{name}.right"] += right
            self.c[f"parts.{name}.wrong"] += len(got) - right
            self.tick("affiliation " + name, item, right == len(real) == len(got))
            if len(got) > right:
                self.fault("affiliations", name + " not printed or misread", item, "; ".join(got))

    def joined(self, means, found):
        """Pairs (author, affiliation), and who is the corresponding author."""
        truth, shown, pairs, _, copies = self.people()
        known = {t["id"]: t for t in self.items["affiliation"]}
        for i, t in enumerate(truth):
            if not self.wanted(t):
                continue
            # an author given in two languages: a pair counts from either; wrong ones count from both, each once
            read = [s for s in (shown[j] for j in [pairs[i], *copies.get(i, [])]) if isinstance(s, dict)] if i in pairs else []
            given = {frozenset(means[x]) for s in read for x in s.get("affiliations", []) if x in means}
            for x in t["to"]:
                if not self.wanted(known[x]):
                    continue
                both, good = i in pairs and x in found, any(x in g for g in given)
                self.c["joined.required"] += 1
                self.c["joined.unread"] += not both
                self.c["joined.right"] += both and good
                self.tick("joined to " + x, t["id"], good if both else None)
                if both and not good:
                    self.fault("affiliations", "author not joined to it", t["id"], known[x]["text"])
            if i in pairs:
                for x in sorted(min(g) for g in given if not g & {*t["to"], *t.get("to_optional", [])}):
                    if self.wanted(known[x]) and "link" not in t:
                        self.c["joined.wrong"] += 1
                        self.fault("affiliations", "author joined to a wrong one", t["id"], known[x]["text"])
                if t.get("corresponding") == "unknown":
                    continue
                yes, said = bool(t.get("corresponding")), any(s.get("corresponding") for s in read)
                self.c["corresponding.wrong"] += said and not yes
                self.c["corresponding.right"] += said and yes
                self.tick("corresponding", t["id"], said == yes)
            else:
                self.tick("corresponding", t["id"], None)
            self.c["corresponding.required"] += i in pairs and t.get("corresponding") is True

    def one_value(self, name, item, printed, shown, same):
        """A single value: right, wrong (another one, or one that is not printed), or not given."""
        good = bool(shown) and printed and same(shown)
        self.c[name + ".required"] += printed
        self.c[name + ".right"] += good
        self.c[name + ".wrong"] += bool(shown) and not good
        self.tick(name.replace(".", " "), item, good if printed else not shown)
        if shown and not good:
            self.fault(name.split(".")[0], name.split(".")[1] + (" not right" if printed else " not printed"), item, shown)

    def names(self, name, item, truth, shown):
        edges = {(i, j): 1 + (i == j) for i, t in enumerate(truth) for j, s in enumerate(shown) if same_name(t, s)}
        pairs = best_pairs(edges)
        self.c[name + ".required"] += len(truth)
        self.c[name + ".right"] += len(pairs)
        self.c[name + ".wrong"] += len(shown) - len(pairs)
        self.tick(name.replace(".", " "), item, len(pairs) == len(truth) == len(shown))
        for j in sorted(set(range(len(shown))) - {j for _, j in pairs}):
            self.fault(name.split(".")[0], "author not printed or misread", item, shown[j])

    def fields(self):
        """Fields of the entries that were read."""
        given = {}
        for r in self.given.get("refs", []):
            if r["id"] in self.true_ref:
                item, part = self.true_ref[r["id"]]
                given.setdefault((item["id"], part), []).append(r)
        for key, copies in given.items():  # an entry given twice: the one that was paired; of equal ones always the same, whatever the order
            first = next((r for r in copies if r["id"] not in self.twins), copies[0])
            given[key] = max((r for r in copies if clean.letters(r["text"]) == clean.letters(first["text"])), key=lambda r: json.dumps(r.get("fields", {}), sort_keys=True))
        for t in self.items["fields"]:
            if not self.wanted(t):
                continue
            entry = given.get((t["ref"], t.get("part")))
            if entry is None:
                self.c["fields.unread"] += 1
                for f in FIELDS:
                    self.tick("fields " + f, t["id"], None)
                continue
            truth, shown = t["fields"], entry.get("fields", {})
            unsure = t.get("unsure", [])
            if "authors" not in unsure:
                self.names("fields.authors", t["id"], truth.get("authors", []), shown.get("authors", []))
            for f in [f for f in FIELDS[1:] if f not in unsure]:
                self.one_value("fields." + f, t["id"], bool(truth.get(f)), shown.get(f), lambda x, f=f: same_field(f, truth[f], x, truth))

    def figures(self):
        """Right: a frame that shares at least half with the one of the answer. Its number is looked at apart."""
        truth, shown = self.items["figure"], self.given.get("figures", [])
        called = {c["id"]: c.get("label", "") for c in self.given.get("captions", [])}
        named = [s.get("label") or called.get(s.get("caption"), "") for s in shown]
        edges, common = {}, {}
        for i, t in enumerate(truth):
            for j, s in enumerate(shown):
                common[i, j] = overlap(t, s) or 0
                number = bool(t.get("label")) and clean.number(t["label"]) == clean.number(named[j]) and s["page"] in {r[0] for r in t.get("regions", [])}
                if common[i, j] >= 0.5 or number:
                    edges[i, j] = 1 + round(2000 * common[i, j]) + 500 * number
        pairs = real_first(*split(edges, edges, truth, shown, self.counts))
        partner = {j: i for i, j in pairs.items()}
        for i, t in enumerate(truth):
            if not self.wanted(t):
                continue
            self.c["figures.required"] += 1
            j = pairs.get(i)
            good = j is not None and common[i, j] >= 0.5
            self.c["figures.right"] += good
            self.tick("figure", t["id"], good)
            if not good:
                self.fault("figures", "missed" if j is None else "frame not right", t["id"], "" if j is None else _where(shown[j], named[j]), None if j is None else shown[j])
                continue
            self.c["figures.close"] += common[i, j] >= 0.75
            if t.get("label"):
                number = clean.number(t["label"]) == clean.number(named[j])
                self.c["figures.numbered"] += 1
                self.c["figures.number"] += number
                self.tick("figure number", t["id"], number)
                if not number:
                    self.fault("figures", "number not right", t["id"], _where(shown[j], named[j]), shown[j])
        for j, s in enumerate(shown):
            self.c["figures.shown"] += 1
            t = truth[partner[j]] if j in partner else None
            if t is None and (not self.complete("figure") or self.goes_on(truth, pairs, s)) or t is not None and not self.counts(t):
                self.c["figures.aside"] += 1
            elif t is None or t["verdict"] == "none":
                self.c["figures.wrong"] += 1
                self.fault("figures", "no figure", "", _where(s, named[j]), s)

    def goes_on(self, truth, pairs, s):
        """The second page of a thing that was found on its first."""
        return any(i in pairs and len(t.get("regions", [])) > 1 and (overlap(t, s) or 0) >= 0.5 and s["page"] != t["page"] for i, t in enumerate(truth))

    def tables(self):
        """Tables found, their place, and in those found the pairs of neighbouring cells."""
        labels = {t["id"]: t.get("label") for t in self.items["caption"]}
        truth, shown = self.items["table"], self.given.get("tables", [])
        real, got = [Counter(neighbours(t.get("rows", []))) for t in truth], [Counter(neighbours(s.get("rows", []))) for s in shown]

        def framed(t):  # the frame may be settled before the cells are
            return of_place(t) in self.accept

        def counts(t):
            return t["verdict"] != "optional" and (t["status"] in self.accept or framed(t))

        edges = {}
        for i, t in enumerate(truth):
            for j, s in enumerate(shown):
                label = labels.get(t.get("caption")) or t.get("label")
                named = bool(label) and clean.number(label) == clean.number(s.get("label", ""))
                shared = sum((real[i] & got[j]).values())
                named = named and (t["verdict"] != "none" or not t.get("rows") or not s.get("rows"))  # a number alone is no look-alike
                place = (overlap(t, s) or 0) >= 0.5
                if t["page"] == s["page"] and (named or shared or place or _same_words(t, s) or not label and not t.get("rows") and "box" not in s) or t["page"] == NO_PAGE and _same_words(t, s):
                    edges[i, j] = 10000 * (1 + shared) - min(9999, sum(got[j].values())) + 10 ** 9 * (named + place)
        pairs = real_first(*split(edges, edges, truth, shown, counts, 0))
        partner = {j: i for i, j in pairs.items()}
        for i, t in enumerate(truth):
            if t["verdict"] != "required" or not counts(t):
                continue
            self.c["tables.required"] += 1
            self.c["tables.right"] += i in pairs
            self.tick("table", t["id"], i in pairs)
            place = overlap(t, shown[pairs[i]]) if i in pairs and framed(t) else None
            if place is not None:
                self.c["tables.placed"] += 1
                self.c["tables.place"] += place >= 0.5
                self.tick("table place", t["id"], place >= 0.5)
                if place < 0.5:
                    self.fault("tables", "place not right", t["id"], _where(shown[pairs[i]]), shown[pairs[i]])
            if i not in pairs:
                self.fault("tables", "missed", t["id"])
            if "table_cells" not in self.features or t["status"] not in self.accept:
                continue
            if i not in pairs:
                self.tick("table cells", t["id"], None)
            elif real[i]:
                same = real[i] & got[pairs[i]]
                self.c["cells.required"] += sum(real[i].values())
                self.c["cells.right"] += sum(same.values())
                self.c["cells.wrong"] += sum((got[pairs[i]] - same).values())
                self.tick("table cells", t["id"], real[i] == got[pairs[i]])
                for a, b, where in sorted((got[pairs[i]] - same).elements()):
                    self.fault("tables", "cells side by side that are not so on the page", t["id"], f"{b!r} {where} {a!r}")
        for j, s in enumerate(shown):
            self.c["tables.shown"] += 1
            t = truth[partner[j]] if j in partner else None
            if t is None and (not self.complete("table") or not s.get("rows") and self.goes_on(truth, pairs, s)) or t is not None and not counts(t):
                self.c["tables.aside"] += 1
            elif t is None or t["verdict"] == "none":
                self.c["tables.wrong"] += 1
                self.fault("tables", "no table", "", (s["page"], s.get("label", "")), s)


def overlap(t, s):
    """How much two frames share: the area common to both, divided by the area covered by both together. None if one gives no frame."""
    regions = [r for r in t.get("regions", []) if r[0] == s.get("page")]
    if not t.get("regions") or "box" not in s:
        return None
    if not regions:
        return 0.0
    x1, y1, x2, y2 = min(r[1] for r in regions), min(r[2] for r in regions), max(r[3] for r in regions), max(r[4] for r in regions)
    a1, b1, a2, b2 = s["box"]
    both = max(0, min(x2, a2) - max(x1, a1)) * max(0, min(y2, b2) - max(y1, b1))
    return both / ((x2 - x1) * (y2 - y1) + (a2 - a1) * (b2 - b1) - both)


def _where(s, label=""):
    return " ".join(str(x) for x in (s["page"], label or s.get("label", ""), s.get("box", "")) if x != "")


def forms(t):
    """An author or an address as printed first, then its other printed forms (second language, fuller text)."""
    return [t, *t.get("also", [])]


def _language(form, n):
    """Which byline a form belongs to: the first, one with a language, or the n-th form."""
    return "" if n == 0 else form.get("language") or f"form {n + 1}"


def _same_place(t, s):
    """Is the program's box at the place of the answer? None if one of them gives no place.

    Judged by the lines covered, because the number at the end of the line may be in the box or not.
    """
    regions = [r for r in t.get("regions", []) if r[0] == s["page"]] if s else []
    if not regions or "box" not in s:
        return None
    x1, y1, x2, y2 = min(r[1] for r in regions), min(r[2] for r in regions), max(r[3] for r in regions), max(r[4] for r in regions)
    a1, b1, a2, b2 = s["box"]
    lines = min(y2, b2) - max(y1, b1)
    width = min(x2, a2) - max(x1, a1)
    return lines > 0 and width > 0 and 2 * lines >= max(y2, b2) - min(y1, b1) and 2 * width >= a2 - a1


def _label(text):
    """Number of an equation: 4 and 4' are two; (*) has signs only. Nothing is like nothing."""
    text = unicodedata.normalize("NFKC", text).translate(STARS)
    text = re.sub(r"^\s*(?:eqs?|eqn|equation)\b\.?", "", text, flags=re.I)
    number = clean.number(text)
    return number + "'" * sum(c in "\u2032\u02b9'\u2019" for c in text) if number else "".join(c for c in text if not c.isspace() and c not in ".)(][") or None


def _mark(text):
    text = unicodedata.normalize("NFKC", text).translate(STARS)
    return clean.letters(text) or "".join(c for c in text if not c.isspace() and c not in ".)(][")


def _same_mark(t, s):
    return _mark(t.get("mark", "")) == _mark(s.get("mark", ""))


def _note(text):
    return clean.letters(clean.EMAIL.sub("[e-mail]", text))


def _without_mark(s, printed=None):
    """A note as given, and without the mark in front: "12 Ibid.", "[12] Ibid."."""
    text = s["text"].strip()
    marks = {x for x in (s.get("mark"), printed) if x}
    return {_note(text), *(_note(re.sub(r"^[\[(]?\s*" + re.escape(m) + r"(?!\w)\s*[\])]?[.:]?", "", text, count=1)) for m in marks),
            *(_note(text[len(m):]) for m in marks if not m[-1].isdigit() and text.startswith(m))}


def _only_addresses(s, addresses):
    """Is this note nothing but one or more addresses of authors?"""
    text = _address(s["text"], s.get("mark"))
    inside = sum(len(a) for a in set(addresses) if clean.part_of(a, text))
    return bool(text) and (5 * inside >= 4 * len(text) or any(clean.similarity(a, text) >= SAME for a in addresses))


def _longest_row(pairs):
    """Of pairs (i, j) in the order of i: the i of the longest row in which j goes up. One name moved costs one."""
    ends, at, before = [], [], {}
    for i, j in sorted(pairs):
        n = bisect_left(ends, j)
        ends[n:n + 1], at[n:n + 1] = [j], [i]
        before[i] = at[n - 1] if n else None
    row, i = set(), at[-1] if at else None
    while i is not None:
        row.add(i)
        i = before[i]
    return row


def _same_words(t, s):
    """Tables of which no two cells side by side are the same, but half of the text is."""
    a, b = (clean.letters(" ".join(_cell(c)["text"] for row in x.get("rows", []) for c in row)) for x in (t, s))
    return bool(a and b) and clean.similarity(a, b) >= HALF


def _address(text, mark=None):
    """Letters of an address without its mark, e-mail and telephone."""
    text = _CONTACT.sub(" ", clean.EMAIL.sub("[e-mail]", text)).strip()
    if mark and text.startswith(mark):
        text = text[len(mark):]
    return clean.letters(_LEAD.sub("", text.strip()))


def _said(person):
    return person if isinstance(person, str) else person.get("name") or " ".join(x for x in (person.get("given"), person.get("family")) if x)


def pair_people(truth, shown, language=None):
    """Two authors with the same name are told apart by their place in the row; each language is a row of its own."""
    language = language or [""] * len(truth)
    first = {x: language.index(x) for x in language}
    by_word, whole = {}, {}  # so that a list of thousands is not compared name by name
    for j, s in enumerate(shown):
        text = _said(s)
        whole.setdefault(clean.letters(text), []).append(j)
        words = _words(text)
        for word in {*words, *(a + b for a, b in zip(words, words[1:]))}:
            by_word.setdefault(word, []).append(j)
    edges = {}
    for i, t in enumerate(truth):
        words = _words(t.get("family", ""))
        near = range(len(shown)) if not words else {*by_word.get(words[-1], []), *by_word.get("".join(words), []), *(j for x in (_said(t), t["family"] + t.get("given", "")) for j in whole.get(clean.letters(x), []))}
        edges.update({(i, j): 0 for j in sorted(near) if same_name(t, shown[j])})
    # Wei Wang and Wen Wang: a name given in full belongs to the author who has that name
    full = [{clean.letters(t["given"] + t["family"]), clean.letters(t["family"] + t["given"])} if t.get("given") and t.get("family") else () for t in truth]
    said = [clean.letters(_said(s)) for s in shown]
    exact = {j for i, j in edges if said[j] in full[i]}
    edges = {(i, j): 0 for i, j in edges if j not in exact or said[j] in full[i]}
    left, right = Counter(i for i, _ in edges), Counter(j for _, j in edges)
    sure = [(i, j) for i, j in edges if left[i] == right[j] == 1]
    shift = {}  # where each row begins in what the program gives
    for x, start in first.items():
        apart = sorted(b - (a - start) for a, b in sure if language[a] == x)
        shift[x] = start - (apart[len(apart) // 2] if apart else start if len(shown) > language.count(x) else 0)
    for i, j in edges:
        if left[i] > 1 or right[j] > 1:
            # the place counts from the names around, so that one missed author does not shift the others
            around = sum((a < i) == (b < j) for a, b in sure if language[a] == language[i])
            edges[i, j] = 10 ** 12 * around + 10 ** 11 - (i - shift[language[i]] - j) ** 2
    return best_pairs(edges)


def _initials(text, names=()):
    """First letters of given names; "JL" and "J.-L." are two, but "ANN" is one if that name is printed."""
    out = []
    for word in re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", text)):
        out += [clean.letters(c) for c in word] if word.isupper() and len(word) <= 3 and clean.letters(word) not in names else [clean.letters(word)[:1]]
    return [x for x in out if x]


def _fits_given(truth, shown):
    """Shown initials must be among the printed ones, in order, beginning with the first."""
    if not truth or not shown or clean.letters(truth) == clean.letters(shown):
        return True
    if _HAN.search(truth) and _HAN.search(shown):
        return False  # one sign is a whole name there, no initial
    a, b = _words(truth), _words(shown)
    real, got = _initials(truth), _initials(shown, a)
    if a and b and min(len(a[0]), len(b[0])) >= 3 and len(got) <= len(b) and len(real) <= len(a):  # both spelled out
        one, two = "".join(a), "".join(b)
        if not (one.startswith(b[0]) or two.startswith(a[0]) or clean.similarity(a[0], b[0]) >= SAME):
            return False
    rest = iter(real)
    return bool(real and got) and real[0] == got[0] and all(x in rest for x in got)


def _words(text):
    return [w for w in (clean.letters(x) for x in re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", text))) if w]


def same_name(truth, shown):
    """One author: the family name, and the given names as far as both sides have them. Order, commas and hyphens do not matter."""
    signs = set(_NO_NAME.findall(unicodedata.normalize("NFKC", _said(shown)).translate(STARS)))
    if signs - set(unicodedata.normalize("NFKC", _said(truth))):
        return False  # a mark was left in the name
    if "name" in truth:
        a, b = (clean.letters(x) for x in (truth["name"], _said(shown)))
        short, shorter = (clean.letters(_GROUP.sub(" ", x)) for x in (truth["name"], _said(shown)))
        return clean.similarity(a, b) >= SAME and (clean.similarity(short, shorter) >= SAME if short and shorter else a == b)
    truth = {k: _JUNIOR.sub("", v) for k, v in truth.items()}
    shown = _JUNIOR.sub("", shown) if isinstance(shown, str) else {k: _JUNIOR.sub("", v) if isinstance(v, str) else v for k, v in shown.items()}
    family = _words(truth.get("family", ""))
    joined = "".join(family)
    if isinstance(shown, dict) and shown.get("family"):
        mine, rest = _words(shown["family"]), shown.get("given", "")
        if mine != family and "".join(mine) != joined:
            if not (mine and family[-len(mine):] == mine):
                return False
            for word in truth["family"].split()[:-len(mine)]:  # "Berg, J. van der" for "van der Berg"
                rest = re.sub(rf"\b{re.escape(word)}\b", " ", rest)
    else:
        text = shown if isinstance(shown, str) else shown.get("name", "")
        raw = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", text))
        words = [clean.letters(x) for x in raw]
        at, end = next(((i, k) for i in range(len(words)) for k in range(i + 1, len(words) + 1) if "".join(words[i:k]) == joined), (None, None))
        if not family or at is None:
            return bool(family) and "".join(words) in {clean.letters(a + b) for a, b in ((truth["family"], truth.get("given", "")), (truth.get("given", ""), truth["family"]))}
        rest = " ".join(raw[:at] + raw[end:])
    return _fits_given(truth.get("given", ""), rest)


def same_field(field, truth, shown, others):
    if field in ("title", "container", "publisher"):
        return clean.similarity(clean.letters(truth), clean.letters(shown)) >= SAME
    a, b = clean.number(truth), clean.number(shown)
    if field == "year":  # the letter in "2004a" may be left out
        a, b = (re.sub(r"(?<=\d)[a-z]$", "", x) for x in (a, b)) if not (a[-1:].isalpha() and b[-1:].isalpha()) else (a, b)
    if field == "last_page":  # 501-9 and 501-509 are the same
        first = clean.number(others.get("first_page", ""))
        a, b = (first[:len(first) - len(x)] + x if len(x) < len(first) else x for x in (a, b))
    return a == b


def _cell(cell):
    return {"text": cell} if isinstance(cell, str) else cell


def grid(rows):
    """{(row, column): number of the cell}, texts of the cells, width of each row."""
    at, texts, widths = {}, [], []
    for r, row in enumerate(rows):
        c = 0
        for cell in map(_cell, row):
            while (r, c) in at:
                c += 1
            for down in range(cell.get("rowspan", 1)):
                for along in range(cell.get("colspan", 1)):
                    at.setdefault((r + down, c + along), len(texts))
            texts.append(cell["text"])
            c += cell.get("colspan", 1)
        widths.append(1 + max((x for y, x in at if y == r), default=-1))
    return at, texts, widths


def _cell_key(text):
    """In a table signs count: only spaces, capitals and the kinds of dash and star are made alike."""
    text = "".join(unicodedata.normalize("NFKC", text).translate(STARS).casefold().split())
    return re.sub("[\u2010-\u2015\u2212]", "-", text)


def neighbours(rows):
    """Pairs (cell, next cell, "right" or "below"); empty cells are passed over."""
    at, texts, _ = grid(rows)
    keys = [_cell_key(x) for x in texts]
    bottom, side = 1 + max((r for r, _ in at), default=-1), 1 + max((c for _, c in at), default=-1)
    found = set()
    for (r, c), n in at.items():
        if not keys[n]:
            continue
        for dr, dc, where in ((0, 1, "right"), (1, 0, "below")):
            y, x = r + dr, c + dc
            while y < bottom and x < side:
                m = at.get((y, x))
                if m is not None and m != n and keys[m]:
                    found.add((n, m, where))
                    break
                y, x = y + dr, x + dc
    return sorted((keys[n], keys[m], where) for n, m, where in found)
