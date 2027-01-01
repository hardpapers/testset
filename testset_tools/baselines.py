"""Outputs made from the answers themselves: the ceiling and the two ends of the scale. They are no programs."""
from . import about, clean
from .files import Output

FEATURES = ("references", "matching", "citations", "outline", "captions", "links", "page_labels",
            "part_links", "equations", "notes", "metadata", "affiliations", "fields", "figures", "tables", "table_cells", "reference_numbers")


def _header(answers, run, name, features):
    return {"format": "testset-output/1", "edition": answers.header["edition"], "run": run, "mode": "offline",
            "program": f"{name} (made from the answers, not a program)", "version": "1",
            "features": {f: "run" if f in features else "no such feature" for f in FEATURES}}


def _required(paper, kind):
    return [x for x in paper.items[kind] if x["verdict"] == "required"]


def _page(x):
    return {"page": x["page"]} if x["page"] > 0 else {}  # a draft may not know its page


def _refs(paper):
    """Every printed entry, read without a fault."""
    refs, fields = [], {x["ref"]: x["fields"] for x in _required(paper, "fields") if "part" not in x}
    for x in _required(paper, "ref"):
        r = {"id": x["id"], "text": x["text"], **_page(x), "doi": x.get("dois", []), "url": x.get("urls", [])}
        if "label" in x:
            r["label"] = x["label"]
        if x["id"] in fields:
            r["fields"] = {k: v for k, v in fields[x["id"]].items() if k not in ("kind", "more_authors")}
        refs.append(r)
    return refs


def _marks(paper, side):
    marks = {}
    for m in _required(paper, "match"):
        if m.get(side, {}).get("same"):
            marks.setdefault(m["ref"], []).extend(m[side]["same"])
    return [{"ref": ref, "items": items, "said": "work"} for ref, items in marks.items()]


def _to(target, paper):
    """An equation or a section is named by its number, everything else by its identifier."""
    for kind, word in (("equation", "equation"), ("heading", "section")):
        for x in paper.items[kind]:
            if x["id"] == target:
                name = x.get("label") or x.get("title")
                return {"kind": word, "label": name, "page": x["page"]} if name else None  # an equation without a number cannot be named
    return target


def _box(x):
    """The frame on the page where the thing begins, if there is one."""
    areas = [r[1:] for r in x.get("regions", []) if r[0] == x["page"]]
    return {"box": [*(min(a[n] for a in areas) for n in (0, 1)), *(max(a[n] for a in areas) for n in (2, 3))]} if areas else {}


def _more(paper):
    """Equations, notes, metadata, authors with their affiliations, figures and tables."""
    labels = {x["id"]: x.get("label") for x in paper.items["caption"]}
    out = {"equations": [], "notes": [], "figures": [], "tables": [], "metadata": {}, "affiliations": []}
    for x in _required(paper, "equation"):
        if "label" in x:
            out["equations"].append({"page": x["page"], "label": x["label"], **_box(x)})
    for x in _required(paper, "note"):
        if x["where"] in ("foot", "end"):
            out["notes"].append({k: x[k] for k in ("mark", "page", "called", "text") if k in x})
    for x in _required(paper, "figure"):
        out["figures"].append({**{k: x[k] for k in ("page", "label", "kind") if k in x}, **_box(x)})
    for x in _required(paper, "table"):
        label = labels.get(x.get("caption")) or x.get("label")
        out["tables"].append({"page": x["page"], **({"label": label} if label else {}), **_box(x), "rows": [[dict(c) for c in row] for row in x.get("rows", [])]})
    for x in _required(paper, "metadata"):
        if "field" not in x:
            out["metadata"].update({k: x[k] for k in ("title", "doi") if k in x})
        elif "value" in x and x["field"] not in ("corresponding", *about.OF_AUTHOR):
            several = x["field"] in ("title_other", "abstract", "keywords")
            value = x["value"] if not several or isinstance(x["value"], list) else [x["value"]]
            out["metadata"][x["field"]] = out["metadata"].get(x["field"], []) + value if several else value
    known = {x["id"] for x in _required(paper, "affiliation")}
    beside = {}
    for x in _required(paper, "metadata"):
        if x.get("field") in about.OF_AUTHOR and "value" in x:
            beside.setdefault(x["author"], {})[x["field"]] = x["value"] if x["field"] == "orcid" else True
    people = [{**x["name"], "affiliations": [t for t in x["to"] if t in known], "corresponding": x.get("corresponding") is True, **beside.get(x["id"], {})} for x in _required(paper, "author")]
    if people:
        out["metadata"]["authors"] = people
    for x in _required(paper, "affiliation"):
        out["affiliations"].append({**{k: x[k] for k in ("id", "text", "mark", "parts") if k in x}, **_page(x)})
    return out


def perfect(answers, run):
    """What the answers themselves score: the ceiling."""
    papers = {}
    for pid, paper in answers.papers.items():
        labels = {x["page"]: x["label"] for x in _required(paper, "pagelabel")}
        out = {"paper": pid, "status": "ok", "refs": _refs(paper),
               "outline": [{"title": x["title"], "level": x["level"], "page": x["page"], **({"label": x["label"]} if "label" in x else {})}
                           for x in _required(paper, "heading")],
               "captions": [{"id": x["id"], "kind": x["kind"], "page": x["page"], "text": x["text"],
                             **({"label": x["label"]} if "label" in x else {})} for x in _required(paper, "caption")],
               "links": [{"page": x["page"], "text": x["text"], "to": to} for kind in ("citation", "link") for x in _required(paper, kind)
                         if (to := [y for t in x["to"] if "-not-" not in t and (y := _to(t, paper))])],
               "page_labels": [labels.get(n) for n in range(1, paper.info["pages"] + 1)], **_more(paper)}
        if run in ("A", "B"):
            out["marks"] = _marks(paper, run)
        papers[pid] = out
    return Output(_header(answers, run, "perfect", FEATURES), papers)


def nothing(answers, run):
    """Reads every entry and marks nothing: no false mark, no work found."""
    papers = {pid: {"paper": pid, "status": "ok", "refs": _refs(p), "marks": []} for pid, p in answers.papers.items()}
    return Output(_header(answers, run, "mark nothing", ("references", "matching")), papers)


def _pieces(text, size=4):
    text = clean.letters(text)
    return {text[i:i + size] for i in range(max(1, len(text) - size + 1))} if text else set()


def nearest_title(answers, run, library):
    """Reads every entry and always marks the record whose title is nearest: most works found, every absent one marked."""
    titles = [(r["key"], _pieces(r.get("title", ""))) for r in sorted(library, key=lambda r: r["key"])]
    titles = [(key, pieces) for key, pieces in titles if pieces]
    out = nothing(answers, run)
    out.header = _header(answers, run, "nearest title", ("references", "matching"))
    for paper in out.papers.values():
        for ref in paper["refs"]:
            text = _pieces(ref["text"])
            # share of the title found in the entry; then the longer title; then the first key
            best = max(titles, key=lambda t: (len(t[1] & text) * 1000000 // len(t[1]), len(t[1])), default=None)
            if best:
                paper["marks"].append({"ref": ref["id"], "items": [best[0]], "said": "work"})
    return out
