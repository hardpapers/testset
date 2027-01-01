"""What changed between two states of the answers, one line for each answer. Rules: docs/versions.md.

The list is made from the two files and never by hand. Only the reason is written by a person."""
import json

from . import clean
from .status import of_place

BESIDE = ("rev", "status", "place", "source", "note", "kinds", "type", "id", "paper")  # not the answer itself
RANK = {"draft": 0, "as-read": 0, "disputed": 0, "confirmed": 1, "validated": 2}
LINE = ("version", "before_version", "date", "answer", "paper", "part", "what", "rev", "fields", "was", "reason", "issue", "by")


class Unmarked(Exception):
    """An answer is not what it was, and nothing says so."""


def _content(x):
    return {k: v for k, v in x.items() if k not in BESIDE}


def _items(lines):
    return {x["id"]: x for x in lines if x["type"] not in ("header", "paper")}


def compare(old, new, part_of=None):
    """[{answer, paper, part, what, rev: [old, new], fields: {name: [before, after]}}] in the order of the new file; removed ones last.

    what: added, corrected, confirmed (the votes say more than before), doubted (they say less), removed."""
    sheets = [{x["id"]: {k: v for k, v in x.items() if k not in ("type", "id")} for x in lines if x["type"] == "paper"} for lines in (old, new)]
    old, new, out, wrong = _items(old), _items(new), [], []
    part_of = part_of or (lambda x, items: x["type"])
    for i, x in new.items():
        y, line = old.get(i), {"answer": i, "paper": x["paper"], "part": part_of(x, new)}
        if y is None:
            out.append({**line, "what": "added", "rev": [None, x.get("rev", 1)]})
            continue
        a, b = _content(y), _content(x)
        fields = {k: [a.get(k), b.get(k)] for k in [*b, *(k for k in a if k not in b)] if a.get(k) != b.get(k)}
        rev = [_revision(y), _revision(x)]
        if rev[1] < rev[0]:
            wrong.append(f"{i}: revision {rev[1]} after {rev[0]}")
        if fields and rev[1] <= rev[0] and not (x["type"] == "case" and set(fields) == {"program"}):  # who gave a case is no answer; it still needs a reason
            wrong.append(f"{i}: {', '.join(fields)} changed, but the revision is still {x.get('rev')}")
        if fields:
            out.append({**line, "what": "corrected", "rev": [y.get("rev", 1), x.get("rev", 1)], "fields": fields})
        for name, s, t in [("status", y, x)] + ([("status of the place", {"status": of_place(y)}, x["place"])] if "place" in x else []):
            s, t = s.get("status"), t.get("status")
            if s != t and not (fields and RANK.get(t, 0) < RANK.get(s, 0)):  # a corrected answer begins again: no news
                out.append({**line, "what": "confirmed" if RANK.get(t, 0) > RANK.get(s, 0) else "doubted", "rev": [y.get("rev", 1), x.get("rev", 1)], "fields": {name: [s, t]}})
    for i, y in old.items():
        if i not in new:
            out.append({"answer": i, "paper": y["paper"], "part": part_of(y, old), "what": "removed", "rev": [y.get("rev", 1), None], "was": _content(y)})
    for i in {**sheets[1], **sheets[0]}:  # what is said about a paper has no revision of its own
        a, b = sheets[0].get(i), sheets[1].get(i)
        if a != b:
            line = {"answer": i, "paper": i, "part": "the paper itself", "what": "removed" if b is None else "added" if a is None else "corrected", "rev": [None, None]}
            out.append({**line, "fields": {k: [a.get(k), b.get(k)] for k in {**b, **a} if a.get(k) != b.get(k)}} if a and b else line)
    if wrong:
        raise Unmarked("\n".join(wrong))
    return out


def _revision(x):
    """The place of a table counts on its own; either of the two may grow."""
    return x.get("rev", 1) + x.get("place", {}).get("rev", 0) - (1 if "place" in x else 0)


def with_reasons(found, reasons, version, before, date):
    """reasons: {answer, or "added": {reason, issue, by}}. A correction or a removal without a reason is refused."""
    out, missing = [], []
    for x in found:
        why = reasons.get(x["answer"]) or (reasons.get("added") if x["what"] == "added" else reasons.get("papers") if x["answer"] == x["paper"] else None) or {}
        if x["what"] in ("corrected", "removed") and not why.get("reason"):
            missing.append(x["answer"])
        line = {"version": version, "before_version": before, "date": date, **x, **why}
        out.append({k: line[k] for k in LINE if k in line})
    if missing:
        raise Unmarked("no reason is given for: " + ", ".join(missing))
    return out


def since(lines, version, order):
    """The last change of each answer that was touched after this version. order: the versions, oldest first."""
    later = set(order[order.index(version) + 1:])
    return {x["answer"]: x for x in lines if x["version"] in later}


def text(found):
    """The list for a terminal."""
    n = {}
    for x in found:
        n[x["what"]] = n.get(x["what"], 0) + 1
    out = [", ".join(f"{v} {k}" for k, v in n.items()) or "no answer changed"]
    for x in found:
        if x["what"] == "added":
            continue
        out.append(f"{x['answer']}  {x['what']}  revision {x['rev'][0]} -> {x['rev'][1]}")
        out += [f"    {k}: {_short(a)} -> {_short(b)}" for k, (a, b) in x.get("fields", {}).items()]
    return "\n".join(out)


def _short(v):
    s = clean.EMAIL.sub("[e-mail]", v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    return s if len(s) < 160 else s[:157] + "..."
