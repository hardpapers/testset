"""Check a file of contributed cases (docs/contribute.md). It looks at this file alone: no answers, no network.

Every message says what is wrong and what to do. What a contributor writes is data: nothing in it is ever run or followed."""
import json
import re

from . import clean, schema
from .files import load_schema, read_json

MOST = 20
SHARED = ("CC-BY", "CC-BY-2.0", "CC-BY-2.5", "CC-BY-3.0", "CC-BY-3.0-IGO", "CC-BY-4.0", "CC0-1.0", "PDM-1.0")
LONGEST = {True: 4000, False: 1000}  # letters in one answer: paper that may be shared, or not
PRIVATE = re.compile(r"(?i)\bfile:/|(?<![a-z])[a-z]:[\\/](?![/])|(?:^|[\s\"'(])(?:/home/|/Users/|~/)|\bzotero://")


def check(path):
    """(problems, number of cases)"""
    found, header, seen, count = [], None, {}, 0
    rules = load_schema("cases")
    with open(path, "rb") as fh:
        lines = [(n, raw) for n, raw in enumerate(fh, 1) if raw.strip()]
    if not lines:
        return ["the file is empty. Write the header line first, then one line for each case"], 0
    for place, (n, raw) in enumerate(lines):
        try:
            x = read_json(raw.decode("utf-8-sig" if place == 0 else "utf-8"))
        except UnicodeDecodeError:
            found.append(f"line {n}: not UTF-8. Save the file as UTF-8")
            continue
        except ValueError as e:
            found.append(f"line {n}: not JSON ({e}). Each case is ONE line; a double quote inside a text is written \\\"")
            continue
        if not isinstance(x, dict):
            found.append(f"line {n}: not a JSON object. Each line begins with {{ and ends with }}")
            continue
        if place == 0:
            header = x
            if "format" not in x:
                found.append(f'line {n}: the first line must be the header. Begin it with {{"format":"testset-cases/1", ...')
                header = {}
                continue
        else:
            count += 1
            if "format" in x:
                found.append(f"line {n}: a second header. Keep only the first")
                continue
        found += [f"line {n}: {p}" for p in schema.errors(x, {**rules, "$ref": "#/$defs/" + ("header" if place == 0 else "case")})]
        whole = json.dumps(x, ensure_ascii=False)
        if clean.EMAIL.search(whole):
            found.append(f"line {n}: an e-mail address. Write [e-mail] in its place, also if it is printed on the page")
        if any(PRIVATE.search(t) for t in _texts(x)):
            found.append(f"line {n}: a path of a computer or of a private library. Take it out")
        if place:
            found += [f"line {n}: {p}" for p in _sense(x)]
            key = json.dumps([_paper(x), x.get("page"), x.get("kind"), x.get("answer")], sort_keys=True, ensure_ascii=False)
            if key in seen:
                found.append(f"line {n}: the same case as line {seen[key]}. Take one out")
            seen.setdefault(key, n)
    if count == 0 and header:
        found.append("no case in the file. Write one line for each case after the header")
    if count > MOST:
        found.append(f"{count} cases; at most {MOST} at once. Keep the hardest {MOST}")
    return found, count


def _texts(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (list, dict)):
        for y in x.values() if isinstance(x, dict) else x:
            yield from _texts(y)


def _paper(x):
    return str(x.get("doi") or x.get("url") or "").lower()


def _sense(x):
    found = []
    if not x.get("doi") and not x.get("url"):
        found.append("no paper. Give `doi`, or `url` if the paper has no DOI")
    answer, licence = x.get("answer"), x.get("licence")
    if licence in SHARED and not x.get("licence_line"):
        found.append("`licence` is open, but the words that say so are missing. Copy them from the paper itself into `licence_line`, or write \"licence\":\"unknown\"")
    if not isinstance(answer, dict):
        return found
    for need, why in (("page", "the page of the PDF file, counted from 1"), ("kind", "what the answer is: reference, citation, heading ..."),
                      ("read_from", "how the page was read; for an answer this must be \"page image\"")):
        if need not in x:
            found.append(f"an answer without `{need}` ({why}). Add it, or leave `answer` out")
    if x.get("read_from", "page image") != "page image":
        found.append("an answer must come from the printed page, looked at as an image. Look at the page and correct the answer, or leave `answer` out")
    length, most = sum(len(t) for t in _texts(answer)), LONGEST[licence in SHARED]
    if length > most:
        found.append(f"the answer has {length} letters; for this licence at most {most}. Give only the one reference, heading or caption that is hard")
    if "cannot_tell" in answer:
        if set(answer) != {"cannot_tell"}:
            found.append("`cannot_tell` stands alone in an answer. Take the rest out, or take `cannot_tell` out")
        return found
    if answer.get("nothing_here"):
        if "text" not in answer:
            found.append("`nothing_here` needs `text`: the words that look like one and are none")
        return found
    needs = {"reference": ("text",), "citation": ("text", "points_to"), "link": ("text", "points_to"), "heading": ("title", "level"),
             "caption": ("of", "text"), "figure": ("frame",), "table": ("frame",), "equation": ("label",), "note": ("text",), "page-number": ("printed",), "affiliation": ("text",),
             "author": ("name",), "other": ("text",)}.get(x.get("kind"), ())
    found += [f"an answer of the kind {x['kind']} needs `{k}`. See the example of this kind" for k in needs if k not in answer]
    frame = answer.get("frame")
    if frame is not None and not (isinstance(frame, list) and len(frame) == 4 and all(isinstance(n, (int, float)) and 0 <= n <= 1 for n in frame) and frame[0] < frame[2] and frame[1] < frame[3]):
        found.append("`frame` must be [left, top, right, bottom], each a share of the page between 0 and 1, counted from the top left corner")
    if x.get("kind") == "reference" and any(clean.letters(d) not in clean.letters(answer.get("text", "")) for d in _texts(answer.get("doi", []))):
        found.append("a `doi` of the answer does not stand in its `text`. Give only a DOI that is printed in the entry, and keep it in the text too")
    return found
