"""Taking in the files saved by the reading page: votes, corrected answers, and a list of what two readers see differently.

A reader who saw the proposal votes on it. An answer given without a proposal is compared with the one on file: alike is
a vote "same", anything else a vote "wrong", and the difference goes to the third reader. Rules: docs/reading-page.md."""
import copy

from . import clean, status
from .files import CODES
from .more import overlap
from .pairing import best_pairs

FORMAT = "testset-reading/1"
MAIN = {"ref": "text", "citation": "text", "heading": "title", "caption": "text", "link": "text", "note": "text", "affiliation": "text",
        "equation": "label", "pagelabel": "label", "metadata": "title"}
PARTS = ("institutions", "departments", "city", "country")
VOTE = ("item", "about", "rev", "vote", "who", "program", "saw", "at", "seconds")
FRAME = 0.75  # two readers mean the same frame if they share so much of it
LIKE = 0.5  # as for affiliations: less alike than this, and it is another thing


class Refused(Exception):
    pass


def to_item(kind, content, item=None, about=None):
    """The reader's fields in the shape of the answers. What the page does not ask for stays as it was."""
    new = copy.deepcopy(item) if item else {}
    asked = dict(content)
    if kind == "affiliation":
        parts = {k: asked.pop(k) for k in PARTS if k in asked}
        new.pop("parts", None)
        if parts:
            new["parts"] = parts
    if kind == "table" and not about:
        to = asked.pop("to", [])
        new.pop("caption", None)
        if to:
            new["caption"] = to[0]
    if kind == "fields":
        old = new.get("fields", {})
        new["fields"] = {**asked, **({"kind": old["kind"]} if "kind" in old else {})}
        return new
    if kind == "metadata" and ("field" in new or "field" in asked):
        fields = ("field", "value", "printed", "author", "language", "page")
    elif kind == "metadata":
        fields = ("title", "subtitle", "doi", "year", "container", "volume", "issue", "pages")
    elif kind == "ref":
        fields = ("label", "text", "parts", "dois", "urls", "page", "texts")
    elif about:
        fields = ("label", "caption", "page")
        if "caption" in asked:
            asked.pop("label", None)  # the number stands in the caption
    else:
        fields = {"citation": ("text", "to", "page"), "heading": ("label", "title", "level", "page", "titles"), "caption": ("kind", "label", "text", "page", "texts"),
                  "link": ("text", "to", "page"), "pagelabel": ("label", "labels", "page"), "equation": ("label", "page"),
                  "note": ("mark", "text", "where", "page", "called", "texts"), "author": ("name", "marks", "to", "corresponding", "page"),
                  "affiliation": ("mark", "text", "page", "texts"), "table": ("rows", "page"), "figure": ("kind", "label", "caption", "page")}[kind]
    for f in fields:
        new.pop(f, None)
        if f in asked:
            new[f] = asked[f]
    if kind == "pagelabel":
        new.setdefault("labels", [])
    return new


def compared(kind, item, about=None):
    """What must be alike for two readings to be one: letters and digits, not spaces, hyphens or line ends."""
    def flat(v):
        return clean.letters(v) if isinstance(v, str) else v

    def signs(v):
        return "".join(v.split()).replace("\u2212", "-").replace("\u2013", "-").replace("\u2010", "-").casefold()

    def person(p):
        return clean.letters(p.get("family", "") or p.get("name", "")), clean.letters(p.get("given", ""))

    out = {}
    if kind in MAIN and kind not in ("equation", "pagelabel"):
        out[MAIN[kind]] = flat(item.get(MAIN[kind], ""))
    if about or kind == "figure":
        return {"label": clean.number(item.get("label", "")) if kind == "figure" else None, "kind": item.get("kind"), "caption": item.get("caption"), "page": item.get("page")}
    if kind in ("ref", "heading", "caption", "equation", "pagelabel"):
        out["label"] = clean.number(item.get("label", ""))
    if kind in ("note", "affiliation"):
        out["mark"] = signs(item.get("mark", ""))
    if kind == "ref":
        out["dois"] = sorted(d.lower() for d in item.get("dois", []))
        out["urls"] = sorted(clean.url(u) or u for u in item.get("urls", []))
        out["parts"] = [flat(p["text"]) for p in item.get("parts", [])]
    if kind in ("citation", "link", "author"):
        out["to"] = sorted(item.get("to", []))
    if kind == "caption":
        out["kind"] = item.get("kind")
    if kind == "heading":
        out["level"] = item.get("level")
    if kind == "note":
        out["where"], out["called"] = item.get("where"), item.get("called")
    if kind == "author":
        out["name"], out["marks"] = person(item.get("name", {})), signs(item.get("marks", ""))
        out["corresponding"] = item.get("corresponding", False)
    if kind == "affiliation":
        for p in PARTS:
            v = item.get("parts", {}).get(p, [])
            out[p] = sorted(map(flat, v if isinstance(v, list) else [v]))
    if kind == "table":
        out["rows"] = [[(signs(c["text"]), c.get("colspan", 1), c.get("rowspan", 1)) for c in r] for r in item.get("rows", [])]
        out["caption"] = item.get("caption")
    if kind == "metadata" and "field" in item:
        v = item.get("value", "")
        return {"field": item["field"], "value": [flat(x) for x in v] if isinstance(v, list) else v.lower() if item["field"] == "doi" else flat(v), "author": item.get("author")}
    if kind == "metadata":
        for f in ("subtitle", "container", "volume", "issue", "pages", "year"):
            out[f] = flat(item.get(f, ""))
        out["doi"] = item.get("doi", "").lower()
    if kind == "fields":
        f = item.get("fields", {})
        out = {k: flat(f.get(k, "")) for k in ("title", "container", "year", "volume", "issue", "first_page", "last_page", "publisher")}
        out["authors"], out["more_authors"] = [person(p) for p in f.get("authors", [])], bool(f.get("more_authors"))
    if kind not in ("metadata", "fields"):
        out["page"] = item.get("page")
    return out


def _alike(a, b):
    return clean.similarity(a, b) / 1e6


def _shared(a, b):
    """The least that two readings of one frame share, over their pages; None if one of them has no frame."""
    if not a.get("regions") or not b.get("regions"):
        return None
    return min(overlap(b, {"page": r[0], "box": r[1:]}) for r in a["regions"]) if {r[0] for r in a["regions"]} == {r[0] for r in b["regions"]} else 0.0


def likeness(kind, a, b, about=None):
    """0 to 1: may these two be the same printed thing?"""
    if kind == "fields":
        return 1.0 if a["ref"] == b["ref"] and a.get("part") == b.get("part") else 0.0
    if kind == "metadata":
        return 1.0 if all(a.get(k) == b.get(k) for k in ("field", "language", "author")) else 0.0
    if kind == "pagelabel":
        return 1.0 if a["page"] == b["page"] else 0.0
    same_page = a.get("page") == b.get("page")
    if about or kind == "figure":
        number = clean.number(a.get("label", ""))
        return max(_shared(a, b) or 0, 0.6 if same_page and (number and number == clean.number(b.get("label", "")) or a.get("caption") and a.get("caption") == b.get("caption")) else 0)
    if kind == "equation":
        return (1.0 if same_page else 0.6) if clean.number(a.get("label", "")) == clean.number(b.get("label", "")) else 0.0
    if kind in ("citation", "link"):
        return _alike(clean.letters(a["text"]), clean.letters(b["text"])) if same_page else 0.0
    if kind == "author":
        x, y = (clean.letters(" ".join(filter(None, (p["name"].get("family") or p["name"].get("name"), p["name"].get("given"))))) for p in (a, b))
    elif kind == "table":
        return (0.6 if same_page else 0.0) + (0.4 if a.get("caption") and a.get("caption") == b.get("caption") else 0.0)
    else:
        x, y = clean.letters(a.get(MAIN[kind], "")), clean.letters(b.get(MAIN[kind], ""))
    s = _alike(x, y)
    return s if same_page or s < LIKE else max(LIKE, s - 0.05)


def pair(kind, given, filed, about=None):
    """Pairs (index given, index filed). Things alike on one page, as three citations "[1]", are taken in their order."""
    edges = {}
    for i, a in enumerate(given):
        for j, b in enumerate(filed):
            s = likeness(kind, a, b, about)
            if s >= (0.7 if kind == "heading" else LIKE):  # short titles are alike by chance
                edges[i, j] = max(0, s - 1e-3 * (i / len(given) - j / len(filed)) ** 2)  # squared, so that equals never cross
    return best_pairs(edges)


def _plain(line):
    return {k: line[k] for k in (*VOTE, "together") if k in line}


def _state(item, about):
    """Revision and status stand in the answer; those of the place of a table stand apart."""
    if not about:
        return item
    if "place" not in item:
        item["place"] = {"rev": item["rev"], "status": "draft"}
    return item["place"]


class Taking:
    def __init__(self, answers, votes, planted=()):
        self.key = {(k["who"], k["item"]): k["what"] for k in planted}
        self.planted = []
        self.lines = copy.deepcopy(answers)
        self.votes = list(votes)
        self.items = {i["id"]: i for i in self.lines if i["type"] not in ("header", "paper", "case")}
        self.unplaced = {i["paper"] for i in self.lines if i["type"] == "ref" and i["verdict"] != "none" and "regions" not in i}
        self.differences, self.remarks, self.times, self.changed = [], [], [], {}

    def of(self, paper, kind):
        return [i for i in self.lines if i.get("paper") == paper and i["type"] == kind]

    def vote(self, item, vote, line, reader, saw, about=None):
        self.votes.append({"item": item["id"], **({"about": about} if about else {}), "rev": _state(item, about)["rev"], "vote": vote, "who": reader["who"], **({"program": reader["program"]} if "program" in reader else {}), "saw": saw,
                           "at": line["at"], **({"seconds": line["seconds"]} if "seconds" in line else {})})

    def add(self, paper, kind, item, after):
        number = max([int(i["id"][-4:]) for i in self.of(paper, kind)], default=0) + 1
        new = {"type": kind, "id": f"{paper}-{CODES[kind]}-{number:04}", "paper": paper, "rev": 1, **item}
        same = [i for i, l in enumerate(self.lines) if l.get("paper") == paper and l["type"] == kind]
        at = self.lines.index(after) + 1 if after is not None else same[0] if same else max(i for i, l in enumerate(self.lines) if l.get("paper", l.get("id")) == paper) + 1
        self.lines.insert(at, new)
        self.items[new["id"]] = new
        return new

    def differ(self, item, reader, why, **more):
        self.differences.append({"item": item["id"], "who": reader["who"], "what": why, **more})

    def take(self, lines, program=None):
        """program: the listed tool on which this reader works, as the list of tools says; else what the file says, if it says anything."""
        if not lines or lines[0].get("format") != FORMAT:
            raise Refused(f"not a file of the reading page ({FORMAT})")
        said = program or lines[0].get("program")
        reader = {k: v for k, v in lines[0].items() if k != "program"} | ({"program": said} if said and said != "not stated" else {})
        lines = [{k: v for k, v in l.items() if k != "program"} | ({"program": reader["program"]} if l["type"] == "vote" and "program" in reader else {}) for l in lines[1:] if not l.get("practice")]
        votes = [l for l in lines if l["type"] == "vote"]
        papers = {l["id"] for l in self.lines if l["type"] == "paper"}
        for l in lines:
            if l["type"] in ("vote", "correction") and l["item"] not in self.items or l["type"] in ("answer", "list") and l["paper"] not in papers:
                raise Refused(f"{l.get('item') or l['paper']} is not among the answers")
        odd = [l for l in lines if l.get("about") not in (None, "place") or l.get("about") and (l.get("of") or self.items[l["item"]]["type"]) != "table"]
        if odd:
            raise Refused(f"`about` is only for the place of a table: {odd[0].get('item') or odd[0]['paper']}")
        earlier = {(v["item"], v.get("about")): (v["rev"], v["vote"]) for v in self.votes if v["who"] == reader["who"]}
        known = [l for l in votes if l["rev"] <= earlier.get((l["item"], l.get("about")), (0,))[0]]  # a newer revision is a new question
        if known and (len(known) == len(votes) or any((l["rev"], l["vote"]) != earlier[l["item"], l.get("about")] for l in known)):
            raise Refused(f"{reader['who']} has voted on {known[0]['item']} already: was this file taken in before?")
        votes = [l for l in votes if l not in known]
        for l in lines:
            if l.get("remark"):
                self.remarks.append({"who": reader["who"], "about": l.get("item") or f"{l['paper']} {l['of']} {l.get('n', '')}".strip(), "remark": l["remark"]})
            if l["type"] == "sitting":
                self.times.append({"who": reader["who"], **{k: l[k] for k in ("start", "end", "guessed") if k in l}})
        fixes = {(l["item"], l.get("about")): l for l in lines if l["type"] == "correction"}
        # what is pointed to comes before what points to it
        own = {}
        for l in [l for l in lines if l["type"] == "answer" and l.get("again")]:  # sent before; only its number is meant, for a new link that leads to it
            own.setdefault(l["paper"], {})[f"own:{l['of']}{' place' if l.get('about') else ''}:{l['n']}"] = self._sent_before(l)
        lines = [l for l in lines if not (l["type"] == "answer" and l.get("again"))]
        order = ["ref", "note", "caption", "heading", "equation", "figure", "table place", "table", "affiliation", "author", "citation", "link", "pagelabel", "metadata", "fields"]
        for kind in order:
            kind, about = ("table", "place") if kind == "table place" else (kind, None)
            for paper in sorted(papers):
                self.own = own.setdefault(paper, {})
                blind = [l for l in lines if l["type"] == "answer" and l["paper"] == paper and l["of"] == kind and l.get("about") == about and l["saw"] == "nothing"]
                added = [l for l in lines if l["type"] == "answer" and l["paper"] == paper and l["of"] == kind and l.get("about") == about and l["saw"] != "nothing"]
                whole = next((l for l in lines if l["type"] == "list" and l["paper"] == paper and l["of"] == kind and l.get("about") == about), None)
                self._votes([l for l in votes if self.items[l["item"]]["paper"] == paper and self.items[l["item"]]["type"] == kind and l.get("about") == about], fixes, reader, about)
                news = self._blind(paper, kind, blind, whole, reader, about) if blind or whole and whole["saw"] == "nothing" else 0
                for l in added:
                    last = self.of(paper, kind)
                    before = [i for i in last if (i.get("page") or 0) <= (l["content"].get("page") or 0)]
                    self._new(paper, kind, l, reader, before[-1] if before else None, about=about)
                if whole:
                    self._whole(paper, kind, whole, news + len(added), reader)

    def _sent_before(self, l):
        if l.get("item") in self.items:
            return l["item"]
        s, key = to_item(l["of"], l["content"], None, l.get("about")), MAIN.get(l["of"], "label")
        found = [i["id"] for i in self.of(l["paper"], l["of"]) if i.get("page") == s.get("page") and clean.letters(i.get(key, "")) == clean.letters(s.get(key, ""))]
        if len(found) != 1:
            raise Refused(f"{l['paper']}, {l['of']} {l['n']}: sent before, but {'not' if not found else 'more than once'} on file; take the earlier file in first")
        return found[0]

    def _targets(self, content):
        content = {**content, "caption": self.own.get(content["caption"], content["caption"])} if "caption" in content else content
        return {**content, "to": [self.own.get(t, t) for t in content["to"]]} if "to" in content else content

    def _votes(self, votes, fixes, reader, about=None):
        for l in votes:
            item = self.items[l["item"]]
            state = _state(item, about)
            if l["rev"] != state["rev"]:
                self.differ(item, reader, "was corrected by somebody else meanwhile", vote=l["vote"])
            fix = fixes.get((l["item"], about))
            what = self.key.get((reader["who"], l["item"]))
            if what:
                l, fix = self._planted(item, what, l, fix, reader)
                if l is None:
                    continue
            self.votes.append(_plain(l))
            if not fix:
                continue
            if l["rev"] != state["rev"]:
                self.differ(item, reader, "another correction", read=fix.get("content") or fix["verdict"])
                continue
            if fix.get("verdict"):
                item["verdict"] = fix["verdict"]
                item["rev"] += bool(about)  # no table at all: then its cells are none either
            else:
                new = to_item(item["type"], self._targets(fix["content"]), item, about)
                item.clear()
                item.update(new)
                if fix.get("regions"):
                    item["regions"] = fix["regions"]
                    if item["type"] in ("figure", "table"):
                        item["page"] = min(r[0] for r in fix["regions"])
            _state(item, about)["rev"] += 1
            self.changed[item["id"]] = {"reason": "corrected by a reader" + (": " + l["remark"] if l.get("remark") else ""), "who": reader["who"]}
            self.vote(item, "same", {"at": l["at"]}, reader, l["saw"], about)

    def _planted(self, item, what, l, fix, reader):
        """The reader voted on a line that was wrong on purpose. Only a reading that is right again, or another one, is a vote on the true line."""
        found = l["vote"] != "same"
        self.planted.append({"who": reader["who"], "item": item["id"], "what": what, "found": found, "together": l.get("together", 1)})
        if not found or not fix:  # passed over, or "cannot tell" about words that are not printed so
            return None, None
        if fix.get("verdict"):
            return l, fix
        a, b = (compared(item["type"], x) for x in (to_item(item["type"], self._targets(fix["content"]), item), item))
        return ({**l, "vote": "same"}, None) if a == b else (l, fix)

    def _new(self, paper, kind, l, reader, after, saw=None, about=None):
        item = {"verdict": l["verdict"], "status": "draft", "source": "a person" + (" who saw no proposal" if l["saw"] == "nothing" else ""), **to_item(kind, self._targets(l["content"]), None, about)}
        if kind == "fields":
            item["ref"] = self.own.get(l["ref"], l["ref"])
        if l.get("regions") and kind not in ("metadata", "fields", "pagelabel"):
            item["regions"] = l["regions"]
        if l["verdict"] == "optional" and kind not in ("metadata", "fields", "pagelabel") and MAIN.get(kind) not in item and not (kind in ("figure", "table") and "regions" in item):
            raise Refused(f"{paper}, {kind} {l['n']}: nothing is written down")
        new = self.add(paper, kind, item, after)
        self.changed[new["id"]] = {"reason": "added by a reader", "who": reader["who"]}
        self.own[f"own:{kind}{' place' if about else ''}:{l['n']}"] = new["id"]
        self.vote(new, "cannot tell" if l["verdict"] == "optional" else "same", l, reader, saw or l["saw"], about)
        return new

    def _blind(self, paper, kind, given, whole, reader, about=None):
        """Compares answers given without a proposal with those on file. Returns how many are new."""
        filed = [i for i in self.of(paper, kind) if i["verdict"] != "none"]
        shaped = []
        for l in given:
            s = to_item(kind, self._targets(l["content"]), None, about)
            if (about or kind == "figure") and l.get("regions"):
                s["regions"] = l["regions"]
            if kind == "fields":
                s["ref"] = self.own.get(l["ref"], l["ref"])
            shaped.append(s)
        pairs = dict(pair(kind, shaped, filed, about))
        met, news, after = set(pairs.values()), 0, None
        for n, l in enumerate(given):
            if n not in pairs:
                after = self._new(paper, kind, l, reader, after, about=about)
                self.differ(after, reader, "is not on file", read=l["content"])
                news += 1
                continue
            item = after = filed[pairs[n]]
            self.own[f"own:{kind}{' place' if about else ''}:{l['n']}"] = item["id"]
            if l["verdict"] == "optional":
                self.vote(item, "cannot tell", l, reader, "nothing", about)
                if item["verdict"] != "optional":
                    self.differ(item, reader, "the reader cannot decide")
                continue
            a, b = compared(kind, shaped[n], about), compared(kind, item, about)
            unlike = [f for f in a if a[f] != b[f]]
            if (about or kind == "figure") and (_shared(shaped[n], item) or 0) < FRAME:
                unlike.append("frame")
            self.vote(item, "wrong" if unlike else "same", l, reader, "nothing", about)
            if unlike:
                self.differ(item, reader, "reads otherwise: " + ", ".join(unlike), read=l["content"])
        early = whole and whole.get("early")
        last = len(filed) if early or not given else max(met, default=-1) + 1
        for j, item in enumerate(filed[:last]):
            if j not in met and item["verdict"] == "required":
                self.vote(item, "wrong", {"at": (given or [whole])[-1]["at"]}, reader, "nothing", about)
                self.differ(item, reader, "the reader did not give it")
        return news

    def _whole(self, paper, kind, l, news, reader):
        item = next((i for i in self.of(paper, "complete") if i["of"] == kind), None)
        if item is None:
            return
        saw = l["saw"]
        if l["vote"] == "cannot tell":
            self.vote(item, "cannot tell", l, reader, saw)
        elif news:
            self.vote(item, "wrong", l, reader, saw)
            item["rev"] += 1
            self.vote(item, "same", {"at": l["at"]}, reader, saw)
        else:
            self.vote(item, "same", l, reader, saw)

    def finish(self):
        for paper in self.unplaced:  # all references of a paper have places, or none
            for item in self.of(paper, "ref"):
                item.pop("regions", None)
        of, givers = {}, {i: c for c in self.lines if c["type"] == "case" for i in c["items"]}
        for v in self.votes:
            of.setdefault((v["item"], v.get("about")), []).append(v)
        for item in self.items.values():
            if (item["id"], None) in of:
                item["status"] = status.derive(item, of[item["id"], None], givers.get(item["id"]))
            if (item["id"], "place") in of:
                item["place"]["status"] = status.derive({**item, **item["place"]}, of[item["id"], "place"], givers.get(item["id"]))
        return self.lines


def minutes(votes, items):
    """For each kind: how many questions, median and 90 % value of the seconds, minutes in all."""
    of = {}
    for v in votes:
        if v.get("seconds") is not None:
            of.setdefault((items[v["item"]]["type"] + (" " + v["about"] if "about" in v else ""), v["saw"]), []).append(v["seconds"])
    out = []
    for (kind, saw), s in sorted(of.items()):
        s.sort()
        n = len(s)
        middle = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
        out.append({"kind": kind, "saw": saw, "questions": n, "median": middle, "ninety": s[max(0, -(-9 * n // 10) - 1)], "minutes": round(sum(s) / 60, 1)})
    return out
