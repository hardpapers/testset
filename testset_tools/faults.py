"""What went wrong, one line for each fault, for people who want to look: where it is, what is printed there, what the program gave.

No figure is made here. Every line comes from what the scorer noted while it counted, so the lines of one part add up to its figures on the card."""
from . import RULES, VERSION, clean, front
from .score import stated

LONG = 300  # letters of a text that are shown
PART = {"page labels": "page_labels", "reference numbers": "reference_numbers"}  # the scorer's words for a part -> the name of the feature
MISSED = {"missed", "not linked to it", "target not read", "no number", "author missed or misread"}
SECOND = "second link for the same citation, leads to the right reference"  # counted as wrong by the rules: one link too many
WORDS = {"wrong target": "leads to the wrong place"}  # the scorer's words -> plain ones
DETAILS = {"heading page": "page not right", "heading level": "level not right", "heading parent": "under another heading"}


def _short(text):
    text = clean.EMAIL.sub("[e-mail]", " ".join(str(text or "").split()))
    return text if len(text) <= LONG else text[:LONG - 1] + "…"


def _numbered(label, text):
    return f"[{label}] {text}" if label and not text.startswith(("[" + label, label + ".", label + ")")) else text


def _printed(x, by_id, targets=None):
    """An answer in words."""
    kind = x["type"]
    if kind in ("citation", "link"):
        to = [by_id[t] for t in (targets or x.get("to", [])) if t in by_id]
        return _short(x["text"]) + " → " + ("; ".join(_short(_printed(t, by_id))[:120] for t in to) or "nothing in this paper")
    if kind == "ref":
        return _short(_numbered(x.get("label"), x["text"]))
    if kind == "author":
        n = x["name"]
        return n if isinstance(n, str) else " ".join(v for v in (n.get("given"), n.get("family")) if v)
    return _short(x.get("text") or x.get("title") or x.get("label") or "")


def _gave(thing, refs, said):
    if not isinstance(thing, dict):
        return _short(said)
    if "to" in thing:
        words = []
        for t in thing["to"]:
            r = refs.get(t) if isinstance(t, str) else None
            words.append(_numbered(r.get("label"), r["text"])[:120] if r and "text" in r else f"{t['kind']} {t['label']}" if isinstance(t, dict) else str(t))
        return _short(thing["text"] + " → " + "; ".join(words))
    return _short(thing.get("text") or thing.get("title") or thing.get("label") or said)


def _near(thing, part, items, by_id, refs):
    """(the answer beside the program's link, whether the link leads where that answer does): on the same page, its words in those of the answer or round them.
    Of several the one with the same target; (None, False) if it stays open which one is meant."""
    words, given = clean.letters(thing["text"]), [clean.letters(refs[t]["text"]) for t in thing["to"] if isinstance(t, str) and t in refs]
    at = [(x, clean.letters(x["text"])) for x in items["citation" if part == "citations" else "link"] if x["page"] == thing["page"]]
    beside = [x for x, w in at if words and w == words] or [x for x, w in at if len(words) > 1 and (words in w or w in words)]
    leads = lambda x: bool(given) and all(any(clean.similarity(a, clean.letters(by_id[t].get("text", ""))) >= 800000 for t in x.get("to", []) if t in by_id) for a in given)
    same = [x for x in beside if leads(x)]
    if len(same) == 1:
        return same[0]["id"], True
    return (beside[0]["id"], False) if len(beside) == 1 else (None, False)


def of_run(run, answers, result, output):
    out, can = [], stated(output.header["features"])

    def add(pid, part, kind, answer="", thing=None, said="", targets=None):
        paper, given = answers.papers[pid], output.papers.get(pid, {})
        by_id = {x["id"]: x for t in paper.items.values() for x in t if "id" in x}
        refs = {x["id"]: x for k in ("refs", "captions") for x in given.get(k, [])}
        x, line = by_id.get(answer), {"run": run, "part": part, "paper": pid, "language": paper.info.get("language", ""), "kind": WORDS.get(kind, kind)}
        line["group"] = "missed" if kind in MISSED else "wrong" if not answer or part == "references" or kind == "wrong number" else "not exact"
        if x is None and isinstance(thing, dict) and "to" in thing:
            near, same = _near(thing, part, paper.items, by_id, refs)
            if near:
                line["near"], x = near, by_id[near]
            if same:
                line["kind"] = SECOND
        elif x is not None:
            line["answer"] = answer
        if x is not None:
            line.update(page=x.get("page") or by_id.get(x.get("ref"), {}).get("page"), printed=_printed(x, by_id, targets), **({"frame": x["regions"]} if x.get("regions") else {}))
        gave = "" if kind == "missed" else _gave(thing, refs, said)
        if gave:
            line["gave"] = gave
        if isinstance(thing, dict):
            line.update({"gave_" + b: thing[a] for a, b in (("page", "page"), ("box", "frame")) if thing.get(a)})
        line.setdefault("page", line.get("gave_page"))
        out.append(line)

    for (pid, row, kind, answer, said), thing in zip(result.faults, result.things):
        add(pid, PART.get(row, row), kind, answer, thing, said)
    for (pid, row, answer), state in result.items.items():  # places that got no right link, and details of headings that were found
        if state == "right":
            continue
        name, _, target = row.partition(" to ")
        if name in ("citation", "link"):
            part = "citations" if name == "citation" else "links" if "-cap-" in target else "part_links"
            if can.get(part) == "run":
                add(pid, part, "target not read" if state == "unread" else "not linked to it", answer, targets=[target])
        elif name in DETAILS and state == "wrong" and can.get("outline") == "run":
            add(pid, "outline", DETAILS[name], answer)
    order = list(answers.papers)
    return sorted(out, key=lambda x: (x["part"], order.index(x["paper"]), x["page"] or 0))


def make(answers, results, outputs, prints):
    first = outputs[sorted(outputs)[0]].header
    return {"format": "testset-faults/1", "program": first["program"], "version": first["version"], "edition": answers.header["edition"], "rules": RULES, "scorer": VERSION, "fingerprints": prints,
            "parts": {part: words for words, part in front.PART_OF.items()}, "faults": [x for run, r in sorted(results.items()) for x in of_run(run, answers, r, outputs[run])]}
