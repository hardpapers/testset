"""Two outputs of the same program: what was right before and is wrong now.

All answers that are not in dispute are used, also drafts and those only marked "as read today, unchecked".
So this is no measure of quality and gives no rate: it guards what one program already did.
"""
from collections import Counter

from .clean import part_of, similarity
from .score import COMPARED, MAIN, score


# faults that carry the identifier of an answer, and yet are something given too much
ALSO_LOOSE = ("text that is no reference", "author joined to a wrong one", "cells side by side that are not so on the page")
# faults that are nothing but a text: the same text is no new fault because it is cut or called in another way
TEXTS = {"outline": "no heading", "captions": "no caption", "notes": "no note", "affiliations": "no affiliation of an author"}


def compare(answers, old, new):
    before, after = score(answers, old, COMPARED), score(answers, new, COMPARED)
    status = {x["id"]: x["status"] for p in answers.papers.values() for items in p.items.values() for x in items}
    lost, gained, unread = [], [], 0
    for f in sorted({*old.header["features"], *new.header["features"]}):
        a, b = (x.header["features"].get(f) == "run" for x in (old, new))
        if a != b:
            (lost if a else gained).append({"paper": "", "item": f, "row": "feature", "status": ""})
    crashed = {pid for pid in answers.papers if after.items[pid, "paper", pid] == "wrong"}
    revived = {pid for pid in answers.papers if before.items[pid, "paper", pid] == "wrong"}
    for key in sorted(set(before.items) & set(after.items)):
        pid, row, item = key
        a, b = before.items[key], after.items[key]
        if a == b == "right" and _gone(key, before, after):
            b = "wrong"
        if a == b or row != "paper" and pid in crashed | revived:
            continue  # a paper without output is named once, not with everything in it
        found = {"paper": pid, "item": item, "row": row, "status": status.get(item, "")}
        if a == "right" and b == "wrong":
            lost.append(found)
        elif b == "right" and a != "right":
            gained.append(found)
        elif a == "right":
            unread += 1
    # things that are wrong now and belong to no answer: an invented entry, a wrong link
    new_faults = [{"paper": pid, "row": row, "fault": kind, "given": given}
                  for pid, row, kind, given in sorted(_more(before, after)) if pid not in revived]  # a paper read for the first time is a gain, whatever is in it
    return {"lost": lost, "new_faults": new_faults, "gained": gained, "hanging_on_a_loss": unread}


def _gone(key, before, after):
    """The link with the very words of the answer is gone, and one that stood elsewhere on the page before is taken for it."""
    (was, exact), (now, still) = (x.by_link.get(key, (None, None)) for x in (before, after))
    return bool(exact and now and not still and before.links[key[0]][now] >= after.links[key[0]][now])


def _loose(result):
    return [((pid, row, kind, given), text) for (pid, row, kind, item, given), text in zip(result.faults, result.texts)
            if not item or kind in ALSO_LOOSE]


def _more(before, after):
    """The faults of `after` that `before` did not have."""
    old, new, out = {}, {}, []
    for result, groups in ((before, old), (after, new)):
        for fault, text in _loose(result):
            pid, row, kind, _ = fault
            if text and (row == "references" or TEXTS.get(row) == kind):
                groups.setdefault((pid, row), []).append((text, fault))
            else:
                groups.setdefault(fault, []).append(("", fault))
    for key, faults in new.items():
        out += [fault for _, fault in _not_there(old.get(key, []), faults)]
    return out


def _not_there(old, new):
    """One old text answers for one new text: an equal one, else one that is alike; then pieces joined, then one cut in pieces."""
    old, new = [text for text, _ in old], sorted(new)
    for enough in (1000000, MAIN * 10000):
        rest = []
        for x in new:
            best = max(old, key=lambda o: (o == x[0], similarity(o, x[0])), default=None)
            if best is not None and (best == x[0] or similarity(best, x[0]) >= enough):
                old.remove(best)
            else:
                rest.append(x)
        new = rest
    rest = []
    for x in new:
        pieces = [o for o in old if part_of(o, x[0])]
        if pieces and 100 * sum(map(len, pieces)) >= MAIN * len(x[0]):
            for o in pieces:
                old.remove(o)
        else:
            rest.append(x)
    new, room = rest, [[o, len(o)] for o in old]
    rest = []
    for x in new:
        home = next((r for r in room if part_of(x[0], r[0]) and len(x[0]) <= r[1]), None)
        if home:
            home[1] -= len(x[0])
        else:
            rest.append(x)
    return rest


def text(result, old, new):
    out = [f"{old['program']}: {old['version']} -> {new['version']}, run {new['run']}"]
    for x in result["lost"]:
        out.append(f"LOST   {x['item']}  {x['row']}" + (f"  [{x['status']}]" if x["status"] else ""))
    for x in result["new_faults"]:
        out.append(f"NEW    {x['paper']}  {x['row']}: {x['fault']}: {x['given']}")
    for x in result["gained"]:
        out.append(f"gained {x['item']}  {x['row']}")
    out.append(f"{len(result['lost'])} lost, {len(result['new_faults'])} new faults, {len(result['gained'])} gained"
               + (f"; {result['hanging_on_a_loss']} more hang on a loss and are not named" if result["hanging_on_a_loss"] else ""))
    return "\n".join(out) + "\n"
