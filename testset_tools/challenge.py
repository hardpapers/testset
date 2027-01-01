"""The Challenge figure: how a program does on the cases that people gave. Rule and weak points: docs/scoring.md.

A case is solved if everything that is judged on its answers is right. Each giver weighs the same, however many cases
they gave; people who work on one program are one giver."""
from . import clean
from .score import stated
from .status import THE_TEST_SET, program as status_program

NEEDS = {"ref": ("references",), "match": ("matching",), "citation": ("citations",), "heading": ("outline",), "caption": ("captions",),
         "pagelabel": ("page_labels",), "equation": ("equations",), "note": ("notes",), "metadata": ("metadata",), "author": ("metadata",),
         "affiliation": ("affiliations",), "fields": ("fields",), "figure": ("figures",), "table": ("tables",)}


def giver(case):
    """People of one program are one giver; somebody of no program stands alone."""
    return ("program", status_program(case)) if status_program(case) else ("person", case["by"])


def _needs(item):
    if item["type"] == "table" and item.get("rows"):
        return "tables", "table_cells"
    if item["type"] != "link":
        return NEEDS[item["type"]]
    return ("links",) if any("-cap-" in t for t in item["to"]) or not item["to"] else ("part_links",)


def status(case, items):
    """Worked out from the answers of the case: confirmed, disputed or waiting."""
    states = {items[i]["status"] for i in case["items"]}
    return "disputed" if "disputed" in states else "confirmed" if states == {"validated"} else "waiting"


def _solved(item, results):
    """results: those of the runs that judge this item."""
    pid = item["paper"]
    for r in results:
        if r.papers[pid]["papers.failed"]:
            return False
        if item["verdict"] == "none":  # a look-alike: right is not to give it, whole or cut in another way
            own = clean.letters(item["text"])
            for fault, text in zip(r.faults, r.texts):
                if fault[0] == pid and fault[1] == "references" and fault[2] == "text that is no reference" and \
                        (fault[3] == item["id"] or not fault[3] and text and (clean.part_of(text, own) or clean.part_of(own, text))):
                    return False
            continue
        ticks = {row: x for (p, row, i), x in r.items.items() if p == pid and i == item["id"] and row != "reference number" and not (row in ("heading parent", "equation place") and x == "unread")}
        if "right" not in ticks.values() or set(ticks.values()) != {"right"}:
            return False
    return True


def outcome(case, items, results, features):
    """solved, not solved, or why the case is left out."""
    runs, features = [], stated(features)
    for i in case["items"]:
        states = [features.get(f, "no such feature") for f in _needs(items[i])]
        if "no such feature" in states:
            return "no such feature"
        need = ("A", "B") if items[i]["type"] == "match" else ("A",)
        if "exists, not run" in states:
            runs.append(None)
        elif any(r not in results for r in need):
            return "run not given"
        else:
            runs.append([results[r] for r in need if items[i]["type"] != "match" or r in items[i]])
    return "solved" if all(r is not None and _solved(items[i], r) for i, r in zip(case["items"], runs)) else "not solved"


def _figure(judged):
    """Mean over the givers of the share each one's cases are solved."""
    by = {}
    for who, good in judged:
        by.setdefault(who, []).append(good)
    shares = [sum(x) / len(x) for x in by.values()]
    return {"percent": round(100 * sum(shares) / len(shares), 1) if shares else None, "givers": len(by),
            "solved": sum(g for _, g in judged), "of": len(judged)}


def make(answers, results, header, accept, makers=()):
    """None if nobody has given a case. makers: the tools whose people also work on this test set; its cases are theirs."""
    cases, items = [], {}
    for p in answers.papers.values():
        cases += p.cases
        items.update({x["id"]: x for t in p.items.values() for x in t})
    if not cases:
        return None
    name = " ".join(header["program"].lower().split())
    own, rows, judged = {("program", name)}, [], []
    if name in {" ".join(m.lower().split()) for m in makers}:
        own.add(("program", THE_TEST_SET))
    for c in cases:
        state = status(c, items)
        if all(items[i]["status"] in accept for i in c["items"]):
            what = outcome(c, items, results, header["features"])
            if what in ("solved", "not solved"):
                judged.append((giver(c), what == "solved"))
        else:
            what = state if state == "disputed" else "waiting for confirmation"
        rows.append({"case": c["id"], "given_by_this_program": giver(c) in own, "status": state, "outcome": what})
    left = {}
    for r in rows:
        if r["outcome"] not in ("solved", "not solved"):
            left[r["outcome"]] = left.get(r["outcome"], 0) + 1
    return {"all": _figure(judged), "given_by_others": _figure([j for j in judged if j[0] not in own]), "left_out": dict(sorted(left.items())), "cases": rows}


def markdown(x):
    def line(name, f):
        value = "no such case counted" if f["percent"] is None else f"**{f['percent']} %** ({f['solved']} of {f['of']} cases solved, from {f['givers']} giver{'s' if f['givers'] != 1 else ''})"
        return f"| {name} | {value} |"
    left = "; ".join(f"{k}: {n}" for k, n in x["left_out"].items()) or "none"
    return ["", "## Challenge: cases that people gave", "",
            "Each giver weighs the same, however many cases they gave; people of one program are one giver. Never added to the tables above.", "",
            "| | |", "|---|---|", line("All confirmed cases", x["all"]), line("Only cases given by others", x["given_by_others"]), f"| Cases left out | {left} |"]


def credits(answers, people):
    """What each person gave. A list of gifts: nothing in it says how any program does."""
    names, out = {p["id"]: p for p in people}, {}
    for p in answers.papers.values():
        items = {x["id"]: x for t in p.items.values() for x in t}
        for c in p.cases:
            who = c["by"] if c["by"] in names else None
            x = out.setdefault(who, {"name": names[who].get("name") or "@" + names[who]["github"] if who and {"name", "github"} & set(names[who]) else "Somebody" if who else "People who want no name", **({"program": names[who]["program"]} if who and names[who].get("program") else {}),
                                     "confirmed": 0, "waiting": 0, "kinds": set()})
            good = status(c, items) == "confirmed"
            x["confirmed" if good else "waiting"] += 1
            if good:
                x["kinds"].update(c.get("hard", []))
    return [{**x, "kinds": sorted(x["kinds"])} for x in sorted(out.values(), key=lambda x: (x["name"] == "People who want no name", x["name"].lower()))]
