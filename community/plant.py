"""Planted mistakes: a few wrong lines in the lists a reader confirms, to measure how many are passed over.

The page holds the wrong line and no sign of it. Which lines were planted stands only in the key file, which the reader
never gets. The reader is told after each paper that there were some. Rules: docs/reading-page.md."""
import copy
import random

KINDS = ("ref", "heading", "caption", "citation", "link")


def _cut(item, rng, pages):
    words = item["text"].split()
    if len(words) < 9:
        return None
    return {"text": " ".join(words[:rng.randint(len(words) // 2, len(words) - 3)])}


def _level(item, rng, pages):
    return {"level": item["level"] + 1 if item["level"] == 1 else item["level"] - 1}


def _joined(item, rng, pages, after):
    if not after or after["type"] != item["type"] or len(item["text"]) + len(after["text"]) > 900:
        return None
    return {"text": " ".join(filter(None, (item["text"], after.get("label") and f"[{after['label']}]", after["text"])))}


def _target(item, rng, pages, others):
    to = list(item.get("to") or [])
    if len(to) > 1:
        to.pop(rng.randrange(len(to)))
        return {"to": to}
    known = sorted({t for o in others for t in o.get("to") or []} - set(to))
    return {"to": [rng.choice(known)]} if to and known else None


def plant(paper, items, shown, count, rng, pages):
    """Damages `count` of the shown items. Returns {id: damaged copy} and the lines of the key."""
    wanted = [i for i in items if i["id"] in shown and i["type"] in KINDS and i["verdict"] == "required"]
    rng.shuffle(wanted)
    changed, key, used = {}, [], {}
    order = {i["id"]: n for n, i in enumerate(items)}
    while wanted and len(changed) < count:
        wanted.sort(key=lambda i: used.get(i["type"], 0))  # spread over the kinds
        item = wanted.pop(0)
        n = order[item["id"]]
        after = items[n + 1] if n + 1 < len(items) else None
        kind = item["type"]
        if kind == "heading":
            what, new = "level", _level(item, rng, pages)
        elif kind in ("citation", "link"):
            what, new = "target", _target(item, rng, pages, [i for i in items if i["type"] == kind and i["id"] in shown])
        elif kind == "ref" and not item.get("parts") and rng.random() < .5:
            what, new = "joined", _joined(item, rng, pages, after)
        else:
            what, new = "cut", None if item.get("parts") else _cut(item, rng, pages)
        if not new or after is not None and what == "joined" and after["id"] in changed:
            continue
        bad = {**copy.deepcopy(item), **new}
        if "text" in new:
            if pages is not None and item.get("regions"):
                label = f"{item['label']} " if kind == "ref" and item.get("label") else ""
                span = pages.find(label + new["text"], item.get("page")) or pages.find(new["text"], item.get("page"))
                if not span:
                    continue
                bad["regions"] = pages.regions(span)
            for k in ("dois", "urls"):  # only what is still in the words
                if k in bad:
                    bad[k] = [v for v in bad[k] if v.replace(" ", "") in new["text"].replace(" ", "")]
                    if not bad[k]:
                        del bad[k]
        changed[item["id"]] = bad
        used[kind] = used.get(kind, 0) + 1
        key.append({"paper": paper, "item": item["id"], "rev": item["rev"], "what": what})
    return changed, key


def source(seed):
    return random.Random(seed) if seed else random.SystemRandom()
