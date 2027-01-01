"""From the files of the second draft (repository public-testset-pc, December 2026) to those of this one.

Both call their files testset-answers/1 and testset-output/1; the names inside differ. What has no place here is counted and
named, never dropped in silence. The rules are in docs/convert.md.
"""
import re
from collections import Counter

from . import clean

KIND = {"references": "ref", "citations": "citation", "links": "link", "outline": "heading", "captions": "caption", "equations": "equation",
        "notes": "note", "tables": "table", "authors": "author", "affiliations": "affiliation"}
CODE = {"complete": "com", "ref": "ref", "match": "mat", "citation": "cit", "heading": "hea", "caption": "cap", "link": "lnk", "page": "pag",
        "equation": "equ", "note": "not", "title": "met", "doi": "met", "table": "tab", "fields": "fie", "author": "aut", "affiliation": "aff"}
CASE = {"normal": "ordinary", "look-alike": "lookalike", "damaged": "damaged", "other-absent": "other"}
TRAPS = ("same-author-year", "near-title", "preprint-published", "chapter-book", "no-title-neighbour", "yearly-report", "about-the-work",
         "other-edition", "other-language-or-short-title")
SAME_TRAP = {"same-first-author-and-year": "same-author-year"}
STATUS = {"confirmed once": "confirmed"}
RANK = ("disputed", "as-read", "draft", "confirmed", "validated")
LICENCES = {"ccby40": "CC-BY-4.0", "ccby30": "CC-BY-3.0", "ccby25": "CC-BY-2.5", "ccby20": "CC-BY-2.0", "ccby30igo": "CC-BY-3.0-IGO",
            "cc0": "CC0-1.0", "cc010": "CC0-1.0", "pdm10": "PDM-1.0", "publicdomain": "PDM-1.0", "invented": "invented", "notshared": "not-shared"}
CAPTIONS = ("figure", "table", "scheme", "plate", "box", "algorithm", "video", "other")
STRUCTURE = ("citation", "link", "heading", "caption", "page")
FIELDS = ("title", "container", "year", "volume", "issue", "publisher")
WORDS = {"figure": "figures? figs? figura abbildung abb 图 圖 図 рисунок рис", "table": "tables? tab tabelle tableau tabla tabela 表 таблица табл",
         "scheme": "schemes? schéma schema", "plate": "plates?", "box": "box", "map": "maps?", "listing": "listings?"}  # as the second draft reads them
_KINDS = {k: re.compile("|".join(v.split())) for k, v in WORDS.items()}
_FRONT = re.compile(r"^\s*(?:%s)(?![^\W\d_])\.?\s*" % "|".join(x for v in WORDS.values() for x in v.split()), re.I)
_BEHIND = re.compile(r"(?:Jr|Sr|II|III|IV)\.?")
_DEGREE = re.compile(r"(?:Ph\.?\s?D|M\.?D|Dr|M\.?Sc|B\.?Sc|M\.?A)\.?", re.I)
_PAPER = re.compile(r"[a-z]{1,8}[0-9]{3,5}")
_DOI = re.compile(r"10\..*", re.S)


def answers(lines, date):
    """The lines of the new answers, {paper: new name}, {item: new name}, and what has no place here."""
    lost, header = Counter(), lines[0]
    papers = [x for x in lines[1:] if x["type"] == "paper"]
    names = _paper_names([x["paper"] for x in papers])
    said = {g.get("id") or g["kind"]: g for g in header["groups"]}  # a group without a name goes by its kind
    groups = {g: _slug(g) for g in said}
    if len(set(groups.values())) < len(groups):
        groups = {g: f"g{n}" for n, g in enumerate(groups, 1)}
    lost["readers and what they work on"] += len(header.get("readers", {}))
    top = {"type": "header", "format": "testset-answers/1", "edition": header["edition"], "date": date,
           "groups": [{"id": groups[name], **{k: g[k] for k in ("kind", "program", "shared") if k in g}} for name, g in said.items()]}
    if header.get("remark"):
        top["note"] = str(header["remark"])
    items = {x["paper"]: [] for x in papers}
    for x in lines[1:]:
        if x["type"] != "paper":
            items[x["paper"]].append(x)
    ids, out = {}, [top]
    for p in papers:
        for x in items[p["paper"]]:
            ids[x["id"]] = None  # known, and without a place here until it gets one
        out += _paper(p, items[p["paper"]], names, groups, p.get("group") or next(iter(said)), said, header, ids, lost)
    return out, names, {k: v for k, v in ids.items() if v}, lost


def _paper(p, items, names, groups, group_name, said, header, ids, lost):
    name, count, group = names[p["paper"]], Counter(), said[group_name]
    for k in ("chosen", "remark"):
        lost[f"{k} of a paper"] += k in p
    title = next((x["text"] for x in items if x["type"] == "title" and x.get("verdict") != "none"), None)
    info = {"type": "paper", "id": name, "group": groups[group_name], "title": p.get("title") or title or p["paper"],
            "structure": any(x["type"] in STRUCTURE or x["type"] == "complete" and x["kind"] in ("citations", "links", "outline", "captions") for x in items),
            "pages": p.get("pages") or max([1, *(x["page"] for x in items if "page" in x)]),
            "licence": LICENCES.get(re.sub(r"[^a-z0-9]", "", p["licence"].lower()), "not-shared" if not group["shared"] else p["licence"]), "sha256": p.get("sha256", "0" * 64)}
    info.update({new: p[old] for old, new in (("doi", "doi"), ("source_url", "url"), ("language", "language"), ("level", "level"), ("kinds", "kinds"), ("licence_line", "licence_line")) if old in p})
    if p.get("stratum"):  # here the first kind is the column of level 3
        info["kinds"] = [p["stratum"], *(k for k in p.get("kinds", []) if k != p["stratum"])]
    if p.get("licence_from") == "record":
        info["licence_from"] = "record"
    for k in ("pages", "sha256"):
        lost[f"paper without {k}: put in"] += k not in p
    items = sorted(items, key=lambda x: x.get("order", 10 ** 9) if x["type"] == "author" else 0)  # stable: the rest stays in its order
    about = [x for x in items if x["type"] in ("title", "doi")]
    for x in items:
        code = CODE.get(x["type"])
        if code and x["type"] not in ("title", "doi"):
            count[code] += 1
            ids[x["id"]] = f"{name}-{code}-{count[code]:04d}"
    labels = {(x["kind"], clean.number(x.get("label", ""))): x["id"] for x in items if x["type"] == "caption" and x.get("label")}
    refs = {x["id"]: x for x in items if x["type"] == "ref"}
    out = [info]
    for x in items:
        if x["type"] in ("title", "doi"):
            continue
        if x["type"] not in CODE:
            lost[f"{x['type']}: not scored here"] += 1
            continue
        lost["checks by readers: not carried over"] += len(x.get("checks", []))
        for k in ("in_note", "remark", "note", "seen"):
            lost[f"{k} of an item"] += k in x
        base = _base(x, ids[x["id"]], name, group, header)
        body = _BODY[x["type"]](x, ids, lost, labels, refs)
        if body is None:
            ids[x["id"]] = None
            continue
        out.append({"type": {"page": "pagelabel"}.get(x["type"], x["type"]), **base, **body})
    if about:
        out.append(_metadata(about, f"{name}-met-0001", name, group, header, lost))
        for x in about:
            ids[x["id"]] = f"{name}-met-0001"
    return out


def _base(x, new, paper, group, header):
    verdict = x.get("verdict") or ("optional" if x.get("optional") else "required")
    out = {"id": new, "paper": paper, "rev": 1, "verdict": verdict, "status": STATUS.get(x["status"], x["status"])}
    source = x.get("source") or group.get("source") or header.get("source")
    if source and x["type"] != "complete":
        out["source"] = source if isinstance(source, str) else "; ".join(f"{k} {source[k]}" for k in ("program", "version", "date", "model", "by", "file", "what") if source.get(k))
    if x["type"] not in ("complete", "match", "fields") and "page" in x:
        out["page"] = x["page"]
    if x["type"] in ("ref", "heading", "caption", "equation", "note", "table", "citation", "link", "author", "affiliation") and x.get("regions"):
        out["regions"] = x["regions"]
    return out


def _to(x, key, ids, lost):
    kept = [ids[t] for t in x.get(key, []) if ids.get(t)]
    lost["target that is not in the file"] += len(x.get(key, [])) - len(kept)
    return kept


def _ref(x, ids, lost, labels, refs):
    out = {k: x[k] for k in ("text", "texts", "label", "list") if x.get(k)}
    out.update({new: [_bare(x[old]) if old == "doi" else x[old]] for old, new in (("doi", "dois"), ("url", "urls")) if x.get(old)})
    if x.get("parts"):
        out["parts"] = [{"part": new, "text": p["text"]} for new, p in zip(_parts(x).values(), x["parts"])]
        lost["other texts of a part"] += sum("texts" in p for p in x["parts"])
    return out


def _bare(doi):
    found = _DOI.search(doi)
    return found.group(0).strip() if found else doi


def _parts(ref):
    """Names of the parts: one or two small letters."""
    names = [p["id"] for p in ref.get("parts", [])]
    fine = all(re.fullmatch("[a-z]{1,2}", n) for n in names)
    return {n: n if fine else chr(97 + k // 26 - 1) * (k > 25) + chr(97 + k % 26) for k, n in enumerate(names)}


def _part(x, refs):
    return {"part": _parts(refs.get(x["ref"], {})).get(x["part"], x["part"])} if x.get("part") else {}


def _match(x, ids, lost, labels, refs):
    to = _to({"to": [x["ref"]]}, "to", ids, lost)
    if not to:
        return None
    if refs[x["ref"]].get("parts") and not x.get("part"):
        lost["match of an entry with several works that does not say which work: left out"] += 1
        return None
    trap = re.sub(r"[^a-z]+", "-", x.get("trap", "").lower()).strip("-")
    trap, group = SAME_TRAP.get(trap, trap), CASE[x.get("case", "normal")]
    if group == "lookalike" and trap not in TRAPS:
        lost[f"kind of look-alike not known here: {x.get('trap')!r}"] += 1
        group, trap = "ordinary" if any(s.get("work") or s.get("versions") for s in x["library"].values()) else "other", ""
    side = {s: {"same": x["library"][s].get("work", []), "version": x["library"][s].get("versions", []), "book": []} for s in "AB" if s in x["library"]}
    if not side:
        lost["match for neither library"] += 1
        return None
    return {"ref": to[0], **_part(x, refs), "group": group, **({"trap": trap} if trap in TRAPS else {}), **side}


def _fields(x, ids, lost, labels, refs):
    to = _to({"to": [x["ref"]]}, "to", ids, lost)
    if not to:
        return None
    unsure = x.get("unsure", [])
    known = {k: v for k, v in x.items() if k not in unsure}
    names = [n for k in unsure for n in (("first_page", "last_page") if k == "pages" else (k,)) if n in (*FIELDS, "authors", "first_page", "last_page")]
    return {"ref": to[0], **_part(x, refs), "fields": _bibliography(known, person), **({"unsure": names} if names else {})}


def _bibliography(x, name):
    out = {k: x[k] for k in FIELDS if x.get(k)}
    if x.get("authors"):
        out["authors"] = [name(a) for a in x["authors"]]
    if x.get("pages"):
        first, *last = re.split(r"\s*(?:--|[-\u2010-\u2015\u2212])\s*", x["pages"].strip(), maxsplit=1)
        first = re.sub(r"^pp?\.?\s*(?=\d)", "", first, flags=re.I)
        out["first_page"] = first
        if last and last[0]:
            out["last_page"] = last[0]
    return out


def _without_degree(name):
    """"Ada Moss, PhD" is Ada Moss, in the answers and in the output."""
    front, comma, last = name.strip().rpartition(",")
    return front.strip() if comma and _DEGREE.fullmatch(last.strip()) else name.strip()


def person(text):
    """"Ada Moss", "Moss, Ada", "Moss A" and "Moss" as family and given names; one word in signs, or a group, stays a name."""
    text = " ".join(text.split())
    text = _without_degree(text)
    if "," in text:
        family, given = (x.strip() for x in text.split(",", 1))
        return {"family": family, **({"given": given} if given else {})}
    words = text.split()
    if len(words) == 1:
        return {"family": text}
    if len(words) > 2 and _BEHIND.fullmatch(words[-1]) and not words[-1].isupper() or len(words) > 2 and words[-1] in ("II", "III", "IV"):
        name = person(" ".join(words[:-1]))
        return {**name, "family": f"{name['family']} {words[-1]}"}
    if re.fullmatch(r"(?:[^\W\d_a-z]\.?-?){1,4}", words[-1]):  # initials behind
        return {"family": " ".join(words[:-1]), "given": words[-1]}
    at = len(words) - 1
    while at > 1 and words[at - 1][:1].islower():  # van der Berg
        at -= 1
    return {"family": " ".join(words[at:]), "given": " ".join(words[:at])}


def _citation(x, ids, lost, labels, refs):
    more = _to(x, "to_optional", ids, lost)
    return {"text": x["text"], "to": [] if x.get("verdict") == "none" else _to(x, "to", ids, lost), **({"to_optional": more} if more else {})}


def _heading(x, ids, lost, labels, refs):
    return {k: x[k] for k in ("title", "titles", "label", "level") if x.get(k)}


def _caption(x, ids, lost, labels, refs):
    return {**_caption_name(x, lost), **{k: x[k] for k in ("text", "texts") if x.get(k)}}


def _caption_name(x, lost):
    """Kind and number: "Fig." is a figure, "Fig. 1" is number 1. A caption without a kind has the one of its first word."""
    said = str(x.get("kind") or "").lower().strip(" .")
    if not said:
        words = re.match(r"\s*([^\W\d_]+)", x.get("text", ""))
        said = words.group(1).lower() if words else ""
    kind = next((k for k, form in _KINDS.items() if form.fullmatch(said)), said)
    lost[f"caption of the kind {kind or 'not said'}: other here, and not scored"] += kind not in CAPTIONS
    label = _FRONT.sub("", x.get("label") or "", count=1).strip(" .:") or (x.get("label") or "").strip()
    return {"kind": kind if kind in CAPTIONS else "other", **({"label": label} if label else {})}


def _equation(x, ids, lost, labels, refs):
    return {k: x[k] for k in ("label", "latex") if x.get(k)}


def _note(x, ids, lost, labels, refs):
    marks = [m["page"] for m in [*([x["mark"]] if "mark" in x else []), *x.get("marks", [])]]
    lost["other texts of a note"] += "texts" in x
    return {"where": x.get("place", "foot"), "text": x["text"], **({"mark": x["label"]} if x.get("label") else {}), **({"called": min(marks)} if marks else {})}


def _pagelabel(x, ids, lost, labels, refs):
    return {k: x[k] for k in ("label", "labels") if x.get(k)} if x.get("label") else None


def _author(x, ids, lost, labels, refs):
    more = _to(x, "to_optional", ids, lost)
    also = [{"language": y.get("lang", ""), "page": x.get("page", 1), "name": person(y["text"])} for y in x.get("also", [])]
    lost["other forms of an author's name"] += len(x.get("names", []))
    return {"name": person(x["name"]), "to": [] if x.get("verdict") == "none" else _to(x, "to", ids, lost), **({"to_optional": more} if more else {}),
            "corresponding": x.get("corresponding", "unknown"), **({"also": also} if also else {})}


def _affiliation(x, ids, lost, labels, refs):
    out = {k: x[k] for k in ("text", "texts") if x.get(k)}
    if x.get("label"):
        out["mark"] = x["label"]
    if x.get("parts"):
        out["parts"] = _address(x["parts"])
        out["unsure"] = [k for k in ("institutions", "departments", "city", "country") if k not in out["parts"]]  # a part that is not named was not asked
    also = [{"language": y.get("lang", ""), "page": x.get("page", 1), "text": y["text"], **({"texts": y["texts"]} if y.get("texts") else {})} for y in x.get("also", [])]
    return {**out, **({"also": also} if also else {})}


def _address(parts):
    return {new: [parts[old]] if new.endswith("s") else parts[old] for old, new in (("institution", "institutions"), ("department", "departments"), ("city", "city"), ("country", "country")) if parts.get(old)}


def _table(x, ids, lost, labels, refs):
    lost["other texts of a cell"] += sum("texts" in c for c in x["cells"])
    caption = x.get("caption") or labels.get(("table", clean.number(x.get("label", ""))))
    if x.get("label") and not caption:
        lost["number of a table without a caption"] += 1
    to = _to({"to": [caption]}, "to", ids, lost) if caption else []
    return {**({"caption": to[0]} if to else {}), "rows": rows(x["cells"], lost)}


def rows(cells, lost=None):
    """Cells with row and column as rows of cells; a place without a cell becomes an empty one."""
    taken, out = set(), []
    height, width = max((c["row"] for c in cells), default=0), max((c["col"] + c.get("colspan", 1) - 1 for c in cells), default=0)
    at = {(c["row"], c["col"]): c for c in cells}
    for r in range(1, height + 1):
        row = []
        for k in range(1, width + 1):
            if (r, k) in taken:
                continue
            c = at.get((r, k), {"text": ""})
            down, along = min(c.get("rowspan", 1), height - r + 1), c.get("colspan", 1)
            asked = down, along
            while along > 1 and any((r, k + b) in at or (r, k + b) in taken for b in range(1, along)):
                along -= 1
            while down > 1 and any((r + a, k + b) in at or (r + a, k + b) in taken for a in range(1, down) for b in range(along)):
                down -= 1
            if lost is not None:
                lost["span of a cell cut, because another cell stands under it"] += (down, along) != asked
            taken |= {(r + a, k + b) for a in range(down) for b in range(along)}
            spans = {name: n for name, n in (("rowspan", down), ("colspan", along)) if n > 1}
            row.append({"text": c["text"], **({"header": True} if c.get("header") else {}), **spans})
        out.append(row)
    return out


def _metadata(about, new, paper, group, header, lost):
    use = [x for x in about if not x.get("verdict") and not x.get("optional")]
    lost["title or DOI that must not be shown"] += sum(x.get("verdict") == "none" for x in about)
    out = {"type": "metadata", **_base({"type": "title", "status": min((x["status"] for x in use or about), key=lambda s: RANK.index(STATUS.get(s, s))),
                                       **({} if use else {"optional": True}), "source": about[0].get("source")}, new, paper, group, header)}
    for x in use:
        if x["type"] == "doi":
            out["doi"] = _bare(x["value"])
        else:
            out["title"] = x["text"]
            others = [*x.get("texts", []), *(t for y in x.get("also", []) for t in [y["text"], *y.get("texts", [])])]
            if others:
                out["other_titles"] = others
    unsure = [k for k in ("title", "doi") if k not in out]
    return {**out, **({"unsure": unsure} if unsure else {})}


_BODY = {"complete": lambda x, *_: {"of": KIND[x["kind"]]}, "ref": _ref, "match": _match, "fields": _fields, "citation": _citation, "link": _citation, "heading": _heading,
         "caption": _caption, "equation": _equation, "note": _note, "page": _pagelabel, "author": _author, "affiliation": _affiliation, "table": _table}


def _slug(text):
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:30]
    return text if text[:1].isalpha() else f"g-{text}"[:30]


def _paper_names(old):
    """Names that fit are kept; the others become x001, x002 ... in their order."""
    names = {p: p for p in old if _PAPER.fullmatch(p)}
    n = 0
    for p in old:
        while p not in names:
            n += 1
            if f"x{n:03d}" not in names.values():
                names[p] = f"x{n:03d}"
    return names


# output of a program ------------------------------------------------------------------------------------------
def output(lines, names, pages, edition):
    """The lines of the new output, and what has no place here. pages: {new name of a paper: its number of pages}."""
    lost, header = Counter(), lines[0]
    given = header["features"]
    features = {f: given.get(f, "no such feature") for f in ("references", "matching", "citations", "outline", "captions", "links", "page_labels", "equations", "notes", "metadata", "affiliations", "fields", "tables")}
    features["part_links"] = features["links"]
    out = [{"format": "testset-output/1", "edition": edition, **{k: header[k] for k in ("run", "mode", "program", "version")}, "features": features}]
    if header.get("settings") not in (None, "default"):
        out[0]["note"] = f"settings: {header['settings']}"
    for p in lines[1:]:
        if p["paper"] not in names:
            lost["paper that the answers do not have"] += 1
            continue
        out.append(_given(p, names[p["paper"]], pages, lost))
    return out, lost


def _some(x, *names):
    return {k: x[k] for k in names if x.get(k) is not None}


def _given(p, name, pages, lost):
    out = {"paper": name, **_some(p, "status", "message")}
    if p["status"] != "ok":
        return out
    # ids of entries and captions must differ from each other here
    ids, other = {}, {}
    for kind in ("refs", "captions"):
        for n, x in enumerate(p.get(kind, [])):
            new = x["id"]
            while new in ids.values():
                new += "'"
            ids[kind, n] = new
            other.setdefault(x["id"], new)
    called = [_caption_name(c, lost) for c in p.get("captions", [])]
    captions = {clean.number(c["label"]): ids["captions", n] for n, c in enumerate(called) if c["kind"] == "table" and "label" in c}
    lost["place (box) of a thing other than an equation, a table or a mark"] += sum("box" in x for kind in ("refs", "links", "captions", "notes") for x in p.get(kind, []))
    for x in p.get("tables", []):
        if x.get("id") and x.get("label"):
            other.setdefault(x["id"], captions.get(clean.number(x["label"])) or {"kind": "table", "label": x["label"]})
    for kind, word, key in (("equations", "equation", "label"), ("outline", "section", "title")):
        for x in p.get(kind, []):
            if x.get("id") and x.get(key):
                other.setdefault(x["id"], {"kind": word, "label": x[key], **_some(x, "page")})
    out["refs"] = [{"id": ids["refs", n], **_some(r, "text", "label", "page", "doi", "url"), **({"fields": _bibliography(r["fields"], str)} if r.get("fields") else {})} for n, r in enumerate(p.get("refs", []))]
    out["marks"] = []
    for m in p.get("marks", []):
        lost["key of a record that is not 8 capitals and digits"] += sum(not re.fullmatch("[A-Z0-9]{8}", k) for k in m["items"])
        place = {"ref": other.get(m["ref"], m["ref"])} if "ref" in m else _some(m, "number", "page") if "number" in m else _some(m, "page", "box")
        out["marks"].append({**place, "items": m["items"], **({"said": {"other version": "version"}.get(m["said"], m["said"])} if "said" in m else {})})
    out["links"] = []
    for x in p.get("links", []):
        to = [other[t] for t in x["to"] if t in other]
        lost["target of a link that is no entry, caption, table, equation or heading"] += len(x["to"]) - len(to)
        if to:
            out["links"].append({"page": x["page"], "text": x.get("text", ""), "to": to})
    out["outline"] = [{**_some(h, "title", "level"), "page": h.get("page")} for h in p.get("outline", [])]
    out["captions"] = []
    for n, c in enumerate(p.get("captions", [])):
        lost["caption without a page: set on page 1"] += "page" not in c
        out["captions"].append({"id": ids["captions", n], **called[n], "page": c.get("page", 1), "text": c.get("text", "")})
    out["equations"] = [_some(e, "page", "label", "box", "latex") for e in p.get("equations", [])]
    out["notes"] = []
    for x in p.get("notes", []):
        lost["note without a page: set on page 1"] += "page" not in x
        out["notes"].append({"page": x.get("page", 1), "text": x["text"], **({"mark": x["label"]} if x.get("label") else {}), **({"called": x["mark"]["page"]} if x.get("mark") else {})})
    out["tables"] = []
    for t in p.get("tables", []):
        lost["table without a page: set on page 1"] += "page" not in t
        out["tables"].append({"page": t.get("page", 1), **_some(t, "label", "box"), "rows": rows(t["cells"], lost)})
    if p.get("pages"):
        lost["more page labels than pages"] += len(p["pages"]) > pages[name]
        out["page_labels"] = [x or None for x in (p["pages"] + [None] * pages[name])[:pages[name]]]
    meta = p.get("meta") or {}
    for a in meta.get("authors", []):
        lost["degree behind the name of an author: left out"] += _without_degree(a["name"]) != a["name"].strip()
    people = [{"name": _without_degree(a["name"]), "affiliations": a.get("to", []), **_some(a, "corresponding")} for a in meta.get("authors", [])]
    out["metadata"] = {**{k: meta[k] for k in ("title", "doi") if meta.get(k)}, **({"authors": people} if people else {})}
    lost["note about an author"] += sum(len(a.get("notes", [])) for a in meta.get("authors", []))
    out["affiliations"] = [{**_some(a, "id", "text", "page"), **({"mark": a["label"]} if a.get("label") else {}), **({"parts": _address(a["parts"])} if a.get("parts") else {})} for a in meta.get("affiliations", [])]
    return out
