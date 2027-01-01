"""Reading and checking the files of the test set."""
import json
from pathlib import Path

from . import about, ai, clean, more, schema, score, status
from .pairing import NO_PAGE

SCHEMAS = Path(__file__).resolve().parent.parent / "schema"
SCORED = ("ref", "match", "citation", "heading", "caption", "link", "pagelabel")
CODES = {"complete": "com", "ref": "ref", "match": "mat", "citation": "cit", "heading": "hea", "caption": "cap", "link": "lnk",
         "pagelabel": "pag", "equation": "equ", "note": "not", "metadata": "met", "figure": "fig", "table": "tab", "fields": "fie", "author": "aut", "affiliation": "aff"}


PLACED = ("ref", "heading", "caption", "equation", "note", "figure", "table", "author", "affiliation")  # these need a page, unless the verdict is none
PAGE_LATER = ("ref", "affiliation")  # a draft or an as-read answer of these, or one outside the drawn papers, may lack its page; an author always may, nothing is judged by it


class Paper:
    """One paper with its items, each type in reading order."""

    def __init__(self, info):
        self.info = info
        self.items = {t: [] for t in CODES}
        self.cases = []


class Answers:
    def __init__(self, header, papers):
        self.header = header
        self.papers = papers


class Output:
    def __init__(self, header, papers):
        self.header = header
        self.papers = papers


LARGEST_TABLE = 100000


def load_schema(name):
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


def _number(text):
    """3.0 is the whole number 3."""
    x = float(text)
    if x in (float("inf"), float("-inf")):
        raise ValueError(f"the number {text} is too large")
    return int(x) if x.is_integer() else x


def _no_number(text):
    raise ValueError(f"{text} is no number")


def read_json(text):
    return json.loads(text, parse_float=_number, parse_constant=_no_number)


def read_lines(path):
    with open(path, encoding="utf-8") as fh:
        return [read_json(x) for x in fh if x.strip()]


def make_answers(lines):
    header, papers = None, {}
    for x in lines:
        if x["type"] == "header":
            header = x
        elif x["type"] == "paper":
            papers[x["id"]] = Paper(x)
    for x in lines:
        if x["type"] == "case":
            papers[x["paper"]].cases.append(x)
        elif x["type"] not in ("header", "paper"):
            if x["type"] in PLACED:  # a "none" may speak of the whole paper, and a draft may not know its page yet
                x = {"page": NO_PAGE, **({"level": 1} if x["type"] == "heading" else {}), **x}
            papers[x["paper"]].items[x["type"]].append(x)
    return Answers(header, papers)


def only_group(answers, group):
    return Answers(answers.header, {pid: p for pid, p in answers.papers.items() if p.info["group"] == group})


def read_answers(path):
    return make_answers(read_lines(path))


def read_library(path):
    return read_lines(path)


def read_output(path):
    lines = read_lines(path)
    return Output(lines[0], {x["paper"]: x for x in lines[1:]})


def check_tools(path):
    """(problems, number of tools) of the list of tools: one JSON file."""
    try:
        value = read_json(Path(path).read_bytes().decode("utf-8"))
    except ValueError as e:
        return [f"this is not JSON in UTF-8 ({e})"], 0
    found = schema.errors(value, load_schema("tools"))
    if not found:
        names = [clean.letters(x["name"]) if hasattr(clean, "letters") else x["name"].casefold() for x in value["tools"]]
        found = [f"{x['name']}: at least one part is needed" for x in value["tools"] if not x["parts"]]
        found += [f"{x['name']}: ai: {p}" for x in value["tools"] if "ai" in x for p in ai.problems(x["ai"])]
        found += [f"{x['name']}: listed twice" for i, x in enumerate(value["tools"]) if names[i] in names[:i]]
    return found, 0 if found else len(value["tools"])


def problems_in_contributors(lines):
    seen, found = set(), []
    for x in lines:
        if not ({"name", "github", "program"} & set(x)):
            found.append(f"{x['id']}: needs a name, a GitHub user name or a tool")
        if x["id"] in seen:
            found.append(f"{x['id']}: stands twice")
        seen.add(x["id"])
    return found


def check_lines(path, name):
    """Problems of form, with the number of the line."""
    rules, found = load_schema(name), []
    with open(path, "rb") as fh:
        for n, raw in enumerate(fh, 1):
            if not raw.strip():
                continue
            try:
                value = read_json(raw.decode("utf-8"))
            except UnicodeDecodeError as e:
                found.append(f"line {n}: this is not UTF-8 ({e.reason})")
                continue
            except ValueError as e:
                found.append(f"line {n}: this is not JSON ({e})")
                continue
            try:
                json.dumps(value, ensure_ascii=False).encode("utf-8")
            except UnicodeEncodeError:
                found.append(f"line {n}: a text holds half a character (one \\ud... code without its partner)")
                continue
            found += [f"line {n}: {p}" for p in schema.errors(value, rules)]
    return found


def problems_in_output(lines, answers=None, edition=None):
    """Problems of sense in a program's output. Its form is checked before. edition: the earlier edition that the output was made with, if that is said openly."""
    found, seen = [], set()
    if not lines or "format" not in lines[0]:
        return ["the first line must be the header"]
    if any("format" in x for x in lines[1:]):
        found.append("there are two headers")
    for x in lines[1:]:
        pid = x.get("paper")
        if pid is None:
            continue
        if pid in seen:
            found.append(f"{pid}: two lines for one paper")
        seen.add(pid)
        if answers and pid not in answers.papers:
            found.append(f"{pid}: this paper is not in the edition")
        ids = [r["id"] for r in x.get("refs", [])] + [c["id"] for c in x.get("captions", [])]
        if len(ids) != len(set(ids)):
            found.append(f"{pid}: an id is used twice")
        for n, m in enumerate(x.get("marks", []), 1):
            ways = ("ref" in m) + ("number" in m) + ("box" in m)
            if ways != 1 or "box" in m and "page" not in m:
                found.append(f"{pid}: mark {n} must be placed by ref, by number, or by page and box")
            if "ref" in m and m["ref"] not in ids:
                found.append(f"{pid}: mark {n} points to {m['ref']!r}, which does not exist")
            if "number" in m and answers and pid in answers.papers:
                refs = [t for t in answers.papers[pid].items["ref"] if t["verdict"] != "none"]
                if len(score.with_number(m, refs)) > 1:
                    found.append(f"{pid}: mark {n}: the number {m['number']} is printed in several lists, so it needs a page")
        for kind in ("figures", "tables"):
            found += [f"{pid}: a box on page {t['page']} ({kind}) must be x1, y1, x2, y2 with x1 < x2 and y1 < y2" for t in x.get(kind, []) if "box" in t and not (t["box"][0] < t["box"][2] and t["box"][1] < t["box"][3])]
        found += [f"{pid}: a figure on page {t['page']} names the caption {t['caption']!r}, which does not exist" for t in x.get("figures", []) if "caption" in t and t["caption"] not in {c["id"] for c in x.get("captions", [])}]
        for t in x.get("tables", []):
            if sum(c.get("colspan", 1) * c.get("rowspan", 1) if isinstance(c, dict) else 1 for row in t.get("rows", []) for c in row) > LARGEST_TABLE:
                found.append(f"{pid}: a table on page {t['page']} has more than {LARGEST_TABLE} places")
        places = [a["id"] for a in x.get("affiliations", [])]
        if len(places) != len(set(places)):
            found.append(f"{pid}: an id of an affiliation is used twice")
        for person in (x.get("metadata") or {}).get("authors", []):
            if isinstance(person, dict):
                found += [f"{pid}: an author belongs to {a!r}, which does not exist" for a in person.get("affiliations", []) if a not in places]
        for link in x.get("links", []):
            found += [f"{pid}: link {link['text']!r} points to {t!r}, which does not exist"
                      for t in link["to"] if isinstance(t, str) and t not in ids]
        pages = answers.papers[pid].info["pages"] if answers and pid in answers.papers else None
        if pages and x.get("page_labels") is not None and len(x["page_labels"]) != pages:
            found.append(f"{pid}: {len(x['page_labels'])} page labels for {pages} pages")
    said = lines[0].get("features", {})
    if said.get("table_cells") == "run" and said.get("tables") != "run":
        found.append("`table_cells` can only be run together with `tables`")
    if answers and lines[0].get("edition") != (edition or answers.header["edition"]):
        found.append(f"the output is for edition {lines[0].get('edition')!r}, " + (f"not {edition!r}" if edition else f"the answers are {answers.header['edition']!r}"))
    return found


def other_papers(answers, edition, known):
    """Why an output of an earlier edition cannot be scored with these answers: an output depends on the PDFs, so each must be the same file in both. known: data/editions.json."""
    then = (known or {}).get("editions", {}).get(edition)
    if then is None:
        return [f"edition {edition!r} is not in editions.json beside the answers: whether its PDFs were the same is not known"]
    now = {pid: p.info.get("sha256") for pid, p in answers.papers.items()}
    return [f"{pid}: " + (f"this paper is not in edition {edition!r}" if pid not in then else "this paper is no longer there" if pid not in now else f"its PDF is another file than in edition {edition!r}") + "; run the program again"
            for pid in sorted({*then, *now}) if then.get(pid) != now.get(pid) or now.get(pid) is None]


def problems_in_answers(lines, votes=None, libraries=None):
    """Problems of sense in the answers. Their form is checked before."""
    found = []
    papers = {x["id"]: x for x in lines if x["type"] == "paper"}
    items, cases = {}, []
    if [x["type"] for x in lines].count("header") != 1:
        found.append("there must be exactly one header")
    for x in lines:
        name = x.get("id", "header")
        if clean.EMAIL.search(json.dumps(x, ensure_ascii=False)):
            found.append(f"{name}: an e-mail address is written down; write [e-mail]")
        if x["type"] in ("header", "paper"):
            continue
        if name in items or any(name == c["id"] for c in cases):
            found.append(f"{name}: identifier used twice")
        if x["type"] == "case":
            cases.append(x)
            continue
        items[name] = x
    if len(papers) != sum(x["type"] == "paper" for x in lines):
        found.append("a paper identifier is used twice")
    groups = {g["id"]: g for x in lines if x["type"] == "header" for g in x["groups"]}
    if len(groups) != sum(len(x["groups"]) for x in lines if x["type"] == "header"):
        found.append("a group identifier is used twice")
    for g in groups.values():
        if g["kind"] == "development" and "program" not in g:
            found.append(f"group {g['id']}: development cases without the name of its program")
    for pid, paper in papers.items():
        group = groups.get(paper["group"])
        if group is None:
            found.append(f"{pid}: there is no group {paper['group']}")
            continue
        if group["kind"] == "drawn" and "level" not in paper:
            found.append(f"{pid}: a drawn paper without a level")
        if group["shared"] and paper["licence"] == "not-shared":
            found.append(f"{pid}: this paper may not be shared, but its group is")
        if (paper.get("licence_from") == "record") != ("licence_record" in paper):
            found.append(f"{pid}: a licence from a record needs `licence_record` (address, words, date), and only such a one has it")
        if paper.get("licence_from") == "record" and "url" not in paper:
            found.append(f"{pid}: the PDF of a paper whose licence stands only in a record is not passed on, so its address (`url`) is needed")
    givers = {}  # answer -> the case it belongs to
    for c in cases:
        name, paper = c["id"], papers.get(c["paper"])
        if paper is None:
            found.append(f"{name}: there is no paper {c['paper']}")
            continue
        if not name.startswith(c["paper"] + "-cas-"):
            found.append(f"{name}: the identifier does not fit the paper")
        if groups.get(paper["group"], {}).get("kind") not in ("contributed",):
            found.append(f"{name}: cases are only for papers of a contributed group")
        for i in c["items"]:
            x = items.get(i)
            if x is None:
                found.append(f"{name}: {i} does not exist")
            elif x["paper"] != c["paper"]:
                found.append(f"{name}: {i} belongs to another paper")
            elif x["type"] == "complete" or x["verdict"] == "optional" or x["verdict"] == "none" and x["type"] != "ref":
                found.append(f"{name}: {i} has no definite answer that can be scored")
            if i in givers:
                found.append(f"{name}: {i} belongs to {givers[i]['id']} already")
            givers.setdefault(i, c)
    keys = {side: {r["key"] for r in records} for side, records in (libraries or {}).items()}
    by_item = {}
    for v in votes or []:
        by_item.setdefault((v["item"], v.get("about")), []).append(v)
        if v["item"] not in items:
            found.append(f"vote for {v['item']}, which does not exist")
        elif v.get("about") and "place" not in items[v["item"]]:
            found.append(f"vote for the place of {v['item']}, which has no `place`")
        elif v["rev"] > (items[v["item"]]["place"] if v.get("about") else items[v["item"]])["rev"]:
            found.append(f"vote for revision {v['rev']} of {v['item']}, which does not exist yet")

    def target(name, wanted, kinds):
        if wanted not in items:
            found.append(f"{name}: {wanted} does not exist")
        elif items[wanted]["paper"] != items[name]["paper"]:
            found.append(f"{name}: {wanted} belongs to another paper")
        elif items[wanted]["type"] not in kinds:
            found.append(f"{name}: {wanted} is a {items[wanted]['type']}")
        elif items[wanted]["verdict"] == "none" and items[name]["verdict"] != "none":
            found.append(f"{name}: {wanted} has the verdict none, so nothing can point to it")

    declared, matched, placed, single = set(), set(), {}, set()
    for name, x in items.items():
        paper = papers.get(x["paper"])
        if paper is None:
            found.append(f"{name}: there is no paper {x['paper']}")
            continue
        if not name.startswith(f"{x['paper']}-{CODES[x['type']]}-"):
            found.append(f"{name}: the identifier does not fit the paper and the type")
        if x["status"] == "as-read":
            if groups.get(paper["group"], {}).get("kind") != "development":
                found.append(f"{name}: as-read is only for development cases")
            if x["type"] != "complete" and "source" not in x:
                found.append(f"{name}: as-read, but the source (program, version, date) is not said")
        if x["type"] in PLACED and x["verdict"] != "none":
            found += [f"{name}: {k!r} is missing; only one with the verdict none may do without" for k in ("page", *["level"] * (x["type"] == "heading"))
                      if k not in x and not (x["type"] == "author" or x["type"] in PAGE_LATER and (x["status"] in ("draft", "as-read") or groups.get(paper["group"], {}).get("kind") != "drawn"))]
        if x.get("page", 1) > paper["pages"]:
            found.append(f"{name}: page {x['page']} is beyond the last page")
        for region in x.get("regions", []):
            if not 1 <= region[0] <= paper["pages"] or region[1] >= region[3] or region[2] >= region[4]:
                found.append(f"{name}: a region is not a box on a page of this paper")
        if x["type"] in ("figure", "table"):
            pages = [r[0] for r in x.get("regions", [])]
            if len(pages) != len(set(pages)):
                found.append(f"{name}: two regions on one page; one frame holds all panels of a page")
            if pages and x.get("page") != min(pages):
                found.append(f"{name}: page {x.get('page')}, but its first region is on page {min(pages)}")
            if "caption" in x:
                target(name, x["caption"], ("caption",))
                if x["caption"] in items and (items[x["caption"]].get("kind") == "table") != (x["type"] == "table"):
                    found.append(f"{name}: {x['caption']} is the caption of a {items[x['caption']].get('kind')}")
            if x["type"] == "figure" and x["verdict"] != "none" and not pages:
                found.append(f"{name}: a figure without its frame (`regions`)")
            if "place" in x and not pages:
                found.append(f"{name}: `place` without a frame (`regions`)")
        words = x.get("title") or x.get("text")
        if x["verdict"] == "none" and x["type"] in PLACED and words and not clean.letters(words):
            found.append(f"{name}: a look-alike without a letter or a digit is never recognised; leave it out")
        if x["type"] == "complete":
            if (x["paper"], x["of"]) in declared:
                found.append(f"{name}: a second 'complete' for {x['of']}")
            declared.add((x["paper"], x["of"]))
        if x["type"] == "citation":
            others = [y for d in x.get("instead", []) for y in d["to"]]
            for t in x["to"] + x.get("to_optional", []) + others:
                target(name, t, ("ref",))
            if any(d["of"] not in x["to"] or d["of"] in d["to"] for d in x.get("instead", [])) or set(others) & set(x.get("to_optional", [])):
                found.append(f"{name}: `instead` names another entry for one of its targets")
        if x["type"] == "link":
            if "kind" in x and x["to"]:
                found.append(f"{name}: `kind` is for a mention without a target; else the target says it")
            for t in x["to"] + x.get("to_optional", []):
                target(name, t, ("caption", "heading", "equation", "note"))
        if x["type"] in ("citation", "link") and set(x["to"]) & set(x.get("to_optional", [])):
            found.append(f"{name}: a target, and yet optional")
        if x["type"] in ("citation", "link") and x["verdict"] == "none" and x.get("to_optional"):
            found.append(f"{name}: there must be no link here, so none can be optional")
        given = x.get("fields", {}) if x["type"] == "fields" else x.get("parts", {}) if x["type"] == "affiliation" else x if x["type"] == "metadata" else {}
        found += [f"{name}: {k} is given, and yet unsure" for k in x.get("unsure", []) if k in given]
        if x["type"] == "table":
            at, _, widths = more.grid(x.get("rows", []))
            if len(set(widths)) > 1:
                found.append(f"{name}: rows of different length: {widths}; an empty cell is written as an empty text")
            if max((r for r, _ in at), default=0) >= max(1, len(widths)):
                found.append(f"{name}: a cell reaches below the last row")
        if x["type"] == "note" and x.get("called", 1) > paper["pages"]:
            found.append(f"{name}: called on page {x['called']}, which is beyond the last page")
        for form in x.get("also", []):
            if form["page"] > paper["pages"]:
                found.append(f"{name}: page {form['page']} is beyond the last page")
            if form["page"] < x.get("page", 1):
                found.append(f"{name}: another form stands on an earlier page; the form printed first is the item")
            if any(not 1 <= r[0] <= paper["pages"] or r[1] >= r[3] or r[2] >= r[4] for r in form.get("regions", [])):
                found.append(f"{name}: a region is not a box on a page of this paper")
        if x["type"] == "affiliation":
            said = [clean.letters(form["text"]) for form in more.forms(x)]
            if not all(said):
                found.append(f"{name}: an address without a letter")
            if len(set(said)) < len(said):
                found.append(f"{name}: the same form twice; `also` is for another form")
        if x["type"] == "author":
            for form in more.forms(x):
                person = form.get("name") or {}
                if not (person.get("family") or person.get("name")) or person.get("name") and (person.get("family") or person.get("given")):
                    found.append(f"{name}: a name has a family name, or `name` alone for a group")
            if "link" in x and x["to"]:
                found.append(f"{name}: joined to an address, and yet unknown")
            if "link" in x and not any(y["type"] == "affiliation" and y["paper"] == x["paper"] for y in items.values()):
                found.append(f"{name}: `link: unknown` in a paper without any address")
            for t in x["to"] + x.get("to_optional", []):
                target(name, t, ("affiliation",))
            if set(x["to"]) & set(x.get("to_optional", [])):
                found.append(f"{name}: joined to an address, and yet optional")
        if x["type"] == "note":
            if x["where"] == "author" and "says" not in x:
                found.append(f"{name}: a note about authors without what it says")
            for t in x.get("authors", []):
                target(name, t, ("author",))
                if x.get("says") == "corresponding" and items.get(t, {}).get("corresponding") is not True:
                    found.append(f"{name}: {t} is not marked as corresponding")
        if x["type"] in ("metadata", "fields"):
            thing = (x["type"], x.get("ref", x["paper"]), x.get("part"), *((x.get(k) for k in ("field", "language", "author")) if "field" in x else ()))
            if (x["type"], x["paper"], None if "field" in x else "fields") in single:
                found.append(f"{name}: one paper has either one answer for each field, or title and DOI together")
            if thing in single:
                found.append(f"{name}: a second {x['type']} for {thing[1]}")
            single |= {thing, *({(x["type"], x["paper"], "fields")} if "field" in x else ())}
        if x["type"] == "metadata" and "field" in x:
            f = x["field"]
            if ("value" in x) == ("printed" in x) and x["verdict"] == "required":
                found.append(f"{name}: a field has a value, or is not printed")
            if "value" in x and "page" not in x:
                found.append(f"{name}: a printed field has a page")
            if "value" in x and (f == "keywords") != isinstance(x["value"], list):
                found.append(f"{name}: only keywords are a list")
            if "value" in x and f in about.DATES and "date" not in x:
                found.append(f"{name}: a printed date also needs `date`")
            if f in about.OF_AUTHOR and "value" in x:
                target(name, x.get("author", ""), ("author",))
            if f == "email" and x.get("value", "printed") != "printed":
                found.append(f"{name}: an e-mail address is not copied")
            if f == "orcid" and "value" in x and not about.orcid(x["value"]):
                found.append(f"{name}: an ORCID has 16 signs")
        if x["type"] == "fields":
            target(name, x["ref"], ("ref",))
            parts = {p["part"] for p in items.get(x["ref"], {}).get("parts", [])}
            if x.get("part") not in (parts or {None}):
                found.append(f"{name}: the parts of {x['ref']} are {sorted(parts) or 'not given'}")
        if x["type"] == "ref":
            if x["verdict"] != "none":
                placed.setdefault(x["paper"], set()).add("regions" in x)
            if "stands_for" in x:
                target(name, x["stands_for"], ("ref",))
        if x["type"] == "pagelabel" and x["verdict"] == "required" and "label" not in x:
            found.append(f"{name}: a required page label without a label")
        if x["type"] == "match":
            target(name, x["ref"], ("ref",))
            ref = items.get(x["ref"], {})
            parts = {p["part"] for p in ref.get("parts", [])}
            if x.get("part") not in (parts or {None}):
                found.append(f"{name}: the parts of {x['ref']} are {sorted(parts) or 'not given'}")
            case = (x["ref"], x.get("part"))
            if case in matched:
                found.append(f"{name}: a second match for the same work")
            matched.add(case)
            for side in [s for s in "AB" if s in x]:
                listed = [k for rel in ("same", "version", "book") for k in x[side][rel]]
                if len(listed) != len(set(listed)):
                    found.append(f"{name}: a record of library {side} is listed twice")
                if keys:
                    found += [f"{name}: {k} is not in library {side}" for k in listed if k not in keys[side]]
            if not ("A" in x or "B" in x):
                found.append(f"{name}: a match for neither library")
            if "A" in x and "B" in x and x["A"]["same"] and x["B"]["same"]:
                found.append(f"{name}: the work is there as same in both libraries")
            if x["group"] == "lookalike" and "trap" not in x:
                found.append(f"{name}: a look-alike without the name of its kind")
        if votes is not None:
            if "place" in x:
                derived = status.derive({**x, **x["place"]}, by_item.get((name, "place"), []), givers.get(name))
                if derived != x["place"]["status"]:
                    found.append(f"{name}: the status of its place is {x['place']['status']}, but the votes say {derived}")
            derived = status.derive(x, by_item.get((name, None), []), givers.get(name))
            if derived != x["status"] and (derived, x["status"]) != ("draft", "as-read"):
                found.append(f"{name}: the status is {x['status']}, but the votes say {derived}")
    found += [f"{pid}: some references have regions and some have not" for pid, some in placed.items() if len(some) == 2]
    return found
