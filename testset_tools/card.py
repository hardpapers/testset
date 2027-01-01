"""The card: always the same rows, in the same order; nothing can be taken out."""
import html
import random
import re

from . import about, ai, RULES, VERSION, challenge, front
from .files import only_group
from .score import GROUPS, WAYS, stated as features_stated
from .status import of_place

FEWEST_FOR_INTERVAL = 10
DRAWS = 2000
ANSWERS = ("ref", "heading", "caption", "citation", "link", "equation", "note", "figure", "table", "metadata", "author", "affiliation", "pagelabel")  # what the site counts as answers
FIXED = ["Levels 2 and 3 were chosen to be hard; they do not show the usual rate of errors.",
         "Differences smaller than the interval mean nothing.",
         "Compare only cards of the same data, rules, scorer, mode and level."]
STATED = [("link", "Where to get this version"), ("released", "Released before the papers were published?"),
          ("run_date", "Date of the run"), ("host", "Host program and system"), ("settings", "Settings (default, or what was changed)"),
          ("services", "Services asked (online mode)"), ("tuned", "Tuned on this test set"), ("full_runs", "Full runs of this version before this one"),
          ("draft_model", "Uses the family of models that wrote drafts of the answers"), ("raw_output", "Link to the raw output"),
          ("route", "How the output was made (export, recorder, by hand)"), ("limits", "Known limits, in the author's words")]


NOTES = {"references.number": "A wrong number sends citations to the wrong entry."}  # why a row matters, said once


def _m(way, group, *names):
    return [f"match.{way}.{group}.{n}" for n in names]


def rows():
    """(name, runs to add up, feature, numerator, denominator, more-is-better or None)"""
    out = []
    for run, words in (("A", "PDF as published"), ("C1", "C1: without bookmarks, links and labels"), ("C2", "C2: also without tags")):
        out += [(f"References read correctly, {words}", run, "references", ["refs.right"], ["refs.required"]),
                (f"... at similarity 0.70", run, "references", ["refs.right70"], ["refs.required"]),
                (f"... at similarity 0.90", run, "references", ["refs.right90"], ["refs.required"]),
                (f"Shown but not a correct reference, {words}", run, "references", ["refs.wrong"], ["refs.shown", "-refs.aside"]),
                (f"Printed numbers of the entries right, on entries read, {words}", run, "reference_numbers", ["refs.number.right"], ["refs.number.required"]),
                ("... given but not the printed one", run, "reference_numbers", ["refs.number.wrong"], ["refs.number.right", "refs.number.wrong"]),
                (f"Printed DOIs right, on entries read, {words}", run, "references", ["doi.right"], ["doi.printed"]),
                (f"DOIs given that are not the printed ones, {words}", run, "references", ["doi.wrong"], ["doi.right", "doi.wrong"]),
                (f"Printed addresses right, on entries read, {words}", run, "references", ["url.right"], ["url.printed"]),
                (f"Addresses given that are not the printed ones, {words}", run, "references", ["url.wrong"], ["url.right", "url.wrong"])]
    kinds = (("ordinary", "Works found when present", "Wrong record when present", "False marks when absent"),
             ("lookalike", "Look-alikes found when present", "Wrong record for a present look-alike", "False marks on absent look-alikes"),
             ("damaged", "Damaged records found", "Wrong record where a damaged one is right", "False marks on absent works of this kind"),
             ("other", None, None, "False marks on other absent works"))
    for way, words in (("exact", "exact work"), ("wide", "any version, or the book")):
        for g, found, wrong, false in kinds:
            if found:
                out += [(f"{found}, {words}", "AB", "matching", _m(way, g, "right"), _m(way, g, "present")),
                        (f"{wrong}, {words}", "AB", "matching", _m(way, g, "wrong"), _m(way, g, "present"))]
            out.append((f"{false}, {words}", "AB", "matching", _m(way, g, "false"), _m(way, g, "absent")))
    out += [("Marks on another version or a book not labelled as such", "AB", "matching",
             [f"match.exact.{g}.not_labelled" for g in GROUPS], [f"match.exact.{g}.other_version" for g in GROUPS]),
            ("Marks on text that is no reference, of all marks", "AB", "matching", ["marks.no_reference"], ["marks.given"])]
    for run, words in (("A", "as users see it"), ("C1", "C1: without bookmarks, links and labels"), ("C2", "C2: also without tags")):
        out += [(f"Headings found, {words}", run, "outline", ["outline.right"], ["outline.required"]),
                (f"Shown but no heading, {words}", run, "outline", ["outline.wrong"], ["outline.shown", "-outline.aside"]),
                (f"... page right, of those found", run, "outline", ["outline.page"], ["outline.right"]),
                (f"... level right", run, "outline", ["outline.level"], ["outline.right"]),
                (f"... parent right", run, "outline", ["outline.parent"], ["outline.right", "-outline.parent_unread"]),
                (f"Captions with number, page and text right, {words}", run, "captions", ["captions.right"], ["captions.required"]),
                (f"Shown but no caption, {words}", run, "captions", ["captions.wrong"], ["captions.shown", "-captions.aside"]),
                (f"Citation targets right, {words}", run, "citations", ["citations.right"], ["citations.required", "-citations.unread"]),
                (f"Citation targets wrong, {words}", run, "citations", ["citations.wrong"], ["citations.shown", "-citations.aside"]),
                (f"Citation targets left out, entry not read, {words}", run, "citations", ["citations.unread"], ["citations.required"]),
                (f"Links to figures, schemes and tables right, {words}", run, "links", ["links.right"], ["links.required", "-links.unread"]),
                (f"Links to figures, schemes and tables wrong, {words}", run, "links", ["links.wrong"], ["links.shown", "-links.aside"]),
                (f"Links left out, caption not read, {words}", run, "links", ["links.unread"], ["links.required"]),
                (f"Page labels right, {words}", run, "page_labels", ["page_labels.right"], ["page_labels.required"])]
        out += _more_rows(run, words)
    return sorted(out, key=lambda r: (RUNS.index(r[1]), ORDER.index(r[2])))


RUNS = ("A", "C1", "C2", "AB")
ORDER = ("metadata", "metadata_fields", *("metadata:" + f for f in about.FIELDS), "affiliations", "outline", "notes", "page_labels", "figures", "captions", "links", "tables", "table_cells", "equations", "part_links",
         "references", "reference_numbers", "fields", "citations", "matching")  # the order of the parts on the whole site


FIELD_NAMES = (("authors", "authors"), ("title", "title"), ("year", "year"), ("container", "journal or book"), ("volume", "volume"), ("issue", "issue"),
               ("first_page", "first page"), ("last_page", "last page"), ("publisher", "publisher"))


def _more_rows(run, words):
    out = [(f"Links to equations and sections right, {words}", run, "part_links", ["part_links.right"], ["part_links.required"]),
           (f"Links to equations and sections wrong, {words}", run, "part_links", ["part_links.wrong"], ["part_links.shown", "-part_links.aside"]),
           (f"Numbered equations found, {words}", run, "equations", ["equations.right"], ["equations.required"]),
           (f"Shown but not among the numbered equations, {words}", run, "equations", ["equations.wrong"], ["equations.shown", "-equations.aside"]),
           ("... place on the page right, where given", run, "equations", ["equations.place"], ["equations.placed"]),
           (f"Notes found, {words}", run, "notes", ["notes.right"], ["notes.required"]),
           (f"Shown but no note, {words}", run, "notes", ["notes.wrong"], ["notes.shown", "-notes.aside"])]
    out += [(f"... {name}, of the notes found", run, "notes", [f"notes.{x}"], [f"notes.{x}.of"])
            for x, name in (("mark", "mark right"), ("page", "page right"), ("called", "place of the mark in the text right"))]
    for x, name in (("title", "Title"), ("doi", "DOI")):
        out += [(f"{name} of the paper itself right, {words}", run, "metadata", [f"metadata.{x}.right"], [f"metadata.{x}.required"]),
                ("... given but not the printed one", run, "metadata", [f"metadata.{x}.wrong"], [f"metadata.{x}.right", f"metadata.{x}.wrong"])]
    out += [(f"Other metadata: fields right, of those that the program reads, {words}", run, "metadata_fields", [f"metadata.{f}.right" for f in about.FIELDS], [f"metadata.{f}.required" for f in about.FIELDS]),
            ("... given but not the printed one", run, "metadata_fields", [f"metadata.{f}.wrong" for f in about.FIELDS], [f"metadata.{f}.{x}" for x in ("right", "wrong") for f in about.FIELDS])]
    for f, name in about.ABOUT:
        x = "words" if f == "keywords" else f
        out.append((f"... {name} right", run, "metadata:" + f, [f"metadata.{x}.right"], [f"metadata.{x}.required"]))
    out += [(f"Authors of the paper itself right, {words}", run, "metadata", ["authors.right"], ["authors.required"]),
            ("... given but not printed so", run, "metadata", ["authors.wrong"], ["authors.right", "authors.wrong"]),
            ("... in the printed order", run, "metadata", ["authors.order"], ["authors.right"]),
            (f"Affiliations found, {words}", run, "affiliations", ["affiliations.right"], ["affiliations.required"]),
            (f"Shown but no affiliation of an author, {words}", run, "affiliations", ["affiliations.wrong"], ["affiliations.shown", "-affiliations.aside"])]
    out += [(f"... {x} right, of the affiliations found", run, "affiliations", ["affiliations." + x], ["affiliations.right"]) for x in ("text", "mark", "page")]
    out += [(f"Authors joined to their affiliations, {words}", run, "affiliations", ["joined.right"], ["joined.required", "-joined.unread"]),
            (f"Authors joined to a wrong affiliation, {words}", run, "affiliations", ["joined.wrong"], ["joined.right", "joined.wrong"]),
            ("... left out, author or affiliation not read", run, "affiliations", ["joined.unread"], ["joined.required"]),
            (f"Corresponding authors right, {words}", run, "affiliations", ["corresponding.right"], ["corresponding.required"]),
            ("... given but not the printed one", run, "affiliations", ["corresponding.wrong"], ["corresponding.right", "corresponding.wrong"])]
    for x in ("institutions", "departments", "city", "country"):
        out += [(f"Affiliation parts, {x} right, {words}", run, "affiliations", [f"parts.{x}.right"], [f"parts.{x}.required"])]
    every = [f"parts.{x}.{y}" for y in ("wrong", "right") for x in ("institutions", "departments", "city", "country")]
    out += [(f"Affiliation parts given but not printed, {words}", run, "affiliations", every[:4], every)]
    for x, name in FIELD_NAMES:
        out.append((f"Reference fields, {name} right, on entries read, {words}", run, "fields", [f"fields.{x}.right"], [f"fields.{x}.required"]))
    every = [f"fields.{x}.wrong" for x, _ in FIELD_NAMES]
    out += [(f"Reference fields given that are not the printed ones, {words}", run, "fields", every, every + [x.replace("wrong", "right") for x in every]),
            (f"Figures found, {words}", run, "figures", ["figures.right"], ["figures.required"]),
            (f"Shown but no figure, {words}", run, "figures", ["figures.wrong"], ["figures.shown", "-figures.aside"]),
            ("... frame at least three quarters the same, of those found", run, "figures", ["figures.close"], ["figures.right"]),
            ("... number right, of those found", run, "figures", ["figures.number"], ["figures.numbered"]),
            (f"Tables found, {words}", run, "tables", ["tables.right"], ["tables.required"]),
            (f"Shown but no table, {words}", run, "tables", ["tables.wrong"], ["tables.shown", "-tables.aside"]),
            ("... place on the page right, where given", run, "tables", ["tables.place"], ["tables.placed"]),
            (f"Neighbouring cells right, in tables found, {words}", run, "table_cells", ["cells.right"], ["cells.required"]),
            (f"Neighbouring cells wrong, in tables found, {words}", run, "table_cells", ["cells.wrong"], ["cells.right", "cells.wrong"])]
    return out


def _kind(feature, top):
    """Authors are part of the feature "metadata", but items of their own; where a table stands is confirmed apart from its cells."""
    return "authors" if top[0].startswith("authors.") else "table_places" if top == ["tables.place"] else feature


def _has_items(answers, feature, accept):
    """Is there any answer of this kind that counts?"""
    if feature == "table_places":
        return any(of_place(x) in accept and x["verdict"] == "required" and "regions" in x for p in answers.papers.values() for x in p.items["table"])
    if feature.startswith("metadata"):
        fields = ("title", "doi", None) if feature == "metadata" else about.FIELDS if feature == "metadata_fields" else (feature.split(":")[1],)
        return any(x["status"] in accept and x["verdict"] == "required" and x.get("field") in fields for p in answers.papers.values() for x in p.items["metadata"])
    kind, fits = {"references": ("ref", None), "reference_numbers": ("ref", lambda x: x.get("label")), "matching": ("match", None), "citations": ("citation", None), "outline": ("heading", None),
                  "captions": ("caption", lambda x: x["kind"] in ("figure", "table")), "page_labels": ("pagelabel", None),
                  "links": ("link", lambda x: any("-cap-" in t for t in x["to"])), "part_links": ("link", lambda x: any("-equ-" in t or "-hea-" in t for t in x["to"])),
                  "equations": ("equation", lambda x: "label" in x), "notes": ("note", lambda x: x["where"] in ("foot", "end")),
                  "authors": ("author", None), "affiliations": ("affiliation", None), "fields": ("fields", None), "figures": ("figure", None),
                  "tables": ("table", None), "table_cells": ("table", lambda x: x.get("rows"))}[feature]
    return any((x["status"] in accept or feature == "tables" and of_place(x) in accept) and x["verdict"] == "required" and (fits is None or fits(x)) for p in answers.papers.values() for x in p.items[kind])


def _sum(counter, names):
    return sum(-counter[n[1:]] if n.startswith("-") else counter[n] for n in names)


def interval(pairs, seed):
    """95 % interval of a rate: papers drawn again with replacement. Same seed, same result."""
    pairs = [p for p in pairs if p[1]]
    if len(pairs) < FEWEST_FOR_INTERVAL:
        return None
    rng, rates = random.Random(seed), []
    for _ in range(DRAWS):
        top = bottom = 0
        for _ in pairs:
            a, b = pairs[int(rng.random() * len(pairs))]
            top, bottom = top + a, bottom + b
        rates.append(top / bottom)
    rates.sort()
    return [round(100 * rates[int(DRAWS * 0.025)], 1), round(100 * rates[int(DRAWS * 0.975) - 1], 1)]


ABOUT = {"drawn": "Papers drawn by fixed rules, without looking at any program.",
         "contributed": "Papers chosen or given because something in them is hard. They are not a sample of anything.",
         "development": "Development cases: papers on which {program} was built. They show whether what was solved stays solved, "
                        "not how any program does on new papers."}


def columns(answers):
    """Levels 1 and 2 have one column each; level 3 has one for each main kind (the first in the paper's list)."""
    cols = {}
    for pid, p in answers.papers.items():
        level = p.info.get("level")
        name = "All" if level is None else f"Level {level}" if level < 3 else "Level 3: " + (p.info.get("kinds") or ["not said"])[0]
        cols.setdefault(name, []).append(pid)
    return dict(sorted(cols.items()))


LANGUAGES = {"ar": "Arabic", "de": "German", "en": "English", "es": "Spanish", "fr": "French", "it": "Italian", "ja": "Japanese", "ko": "Korean", "pl": "Polish",
             "pt": "Portuguese", "ru": "Russian", "tr": "Turkish", "uk": "Ukrainian", "zh": "Chinese"}


def languages(answers):
    """{language: its papers}, by name."""
    found = {}
    for pid, p in answers.papers.items():
        code = p.info.get("language", "not said")
        found.setdefault(LANGUAGES.get(code.split("-")[0], code), []).append(pid)
    return dict(sorted(found.items()))


def _group(group, answers, results, features, given, accept):
    """The table of one group. Groups are never added up."""
    items = [x for p in answers.papers.values() for t in p.items.values() for x in t]
    out = {**group, "about": ABOUT[group["kind"]].format(**group),
           "validated": {"items": sum(x["status"] == "validated" for x in items if x["type"] in ANSWERS), "of": sum(x["type"] in ANSWERS for x in items)}}
    if not group.get("shared") and not any(pid in given for pid in answers.papers):  # a group for every tool is never left out: its papers count as missed
        out["state"] = "not run"
        return out
    cols = columns(answers)
    spoken = languages(answers)
    table, ready = [], {f for f in {_kind(r[2], r[3]) for r in rows()} if _has_items(answers, f, accept)}
    for name, runs, feature, top, bottom in rows():
        runs = ("A", "B") if runs == "AB" else (runs,)
        row = {"row": name, **({"note": NOTES["references.number"]} if top == ["refs.number.right"] and "A" in runs else {}), "cells": {}, **({"languages": {}} if len(spoken) > 1 else {})}
        for col, pids, cells in [(c, p, row["cells"]) for c, p in cols.items()] + [(x, p, row["languages"]) for x, p in spoken.items() if len(spoken) > 1]:
            if features.get(feature) != "run":
                cells[col] = {"state": features.get(feature, "not stated")}
                continue
            if _kind(feature, top) not in ready:
                cells[col] = {"state": "no validated items yet"}
                continue
            if any(r not in results for r in runs):
                cells[col] = {"state": "run " + " and ".join(r for r in runs if r not in results) + " not given"}
                continue
            pairs = []
            for pid in pids:
                c = [results[r].papers[pid] for r in runs]
                pairs.append((sum(_sum(x, top) for x in c), sum(_sum(x, bottom) for x in c)))
            a, b = sum(p[0] for p in pairs), sum(p[1] for p in pairs)
            cell = {"n": a, "of": b, "papers": sum(1 for p in pairs if p[1])}
            if b:
                cell["percent"] = round(100 * a / b, 1)
            if cells is row["cells"] and group["kind"] == "drawn" and col in ("Level 1", "Level 2"):  # the other papers are no sample
                between = interval(pairs, f"{group['id']}|{name}|{col}")
                if between:
                    cell["interval"] = between
            cells[col] = cell
        table.append(row)
    if len(spoken) > 1:
        out["languages"] = {x: len(p) for x, p in spoken.items()}
    out.update(papers={c: len(p) for c, p in cols.items()},
               failed_papers={r: x.total(answers.papers)["papers.failed"] for r, x in sorted(results.items())}, rows=table)
    if "A" in results and "B" in results and features["matching"] == "run":
        a, b = results["A"].cases, results["B"].cases
        good = ("right", "silent")
        out["lookalikes_right_in_both"] = {}
        for way in WAYS:
            traps = [(way, m["id"]) for p in answers.papers.values() for m in p.items["match"] if m["group"] == "lookalike" and (way, m["id"]) in a and (way, m["id"]) in b]
            out["lookalikes_right_in_both"][way] = {"right": sum(a[i] in good and b[i] in good for i in traps), "of": len(traps)}
        out["marks_without_place"] = sum(x.total(answers.papers)["marks.no_place"] for x in (results["A"], results["B"]))
    return out


def released(said, years):
    """{"before", "after", "of"}: how many papers are of a later and of an earlier year than this version. None: no date is stated."""
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", said or "") or not years or None in years:
        return None
    return {"before": sum(int(said[:4]) < y for y in years), "after": sum(int(said[:4]) > y for y in years), "of": len(years)}


MONTHS = "January February March April May June July August September October November December".split()


def _released(said, n):
    if not n:
        return said
    day = f"{int(said[8:])} {MONTHS[int(said[5:7]) - 1]} {said[:4]}"
    return ("Yes" if n["before"] == n["of"] else "No" if n["after"] == n["of"] else f"Before {n['before']} of {n['of']} papers, by the year") + f" (this version: {day})"


NOTHING = "nothing in the output"  # found by us; the other states are the words of the tool's developer


def _features(header, results, earlier=False):
    """What the developer states for each feature. Where nobody was asked, the output shows whether it gives any. earlier: made before the single fields of the title page were asked for."""
    out = features_stated(header["features"])
    read, said = set().union(*(r.about for r in results.values())), out.get("metadata", "not stated")
    for f in ("metadata_fields", *("metadata:" + f for f in about.FIELDS)):
        out[f] = "run" if said == "run" and (read if f == "metadata_fields" else f.split(":")[1] in read) else ("no such feature" if "metadata_fields" in header else NOTHING) if said == "run" else NOTHING if earlier else said
    if out["references"] != "run":
        return {**out, "reference_numbers": out["references"]}
    return {"reference_numbers": "run" if any(r.numbered for r in results.values()) else NOTHING, **out}


def make(answers, results, outputs, stated, prints, accept, makers=()):
    """results: {run: Result}; outputs: {run: Output}; prints: fingerprints of the files."""
    first = outputs[sorted(outputs)[0]].header
    given = {pid for o in outputs.values() for pid in o.papers}
    given_cases = challenge.make(answers, results, first, accept, makers)
    items = [x for p in answers.papers.values() for t in ANSWERS for x in p.items[t]]
    return {"card": "testset-card/1", "scorer": VERSION, "rules": RULES, "edition": answers.header["edition"], **({"output_edition": first["edition"]} if first["edition"] != answers.header["edition"] else {}), "self_reported": True,
            "partial": sorted({"A", "B", "C1", "C2"} - set(results)), "statuses_counted": list(accept),
            "answers": {"confirmed": sum(x["status"] in ("confirmed", "validated") for x in items), "of": len(items)},
            "program": first["program"], "version": first["version"], "mode": first["mode"],
            **({"ai": stated["ai"]} if "ai" in stated else {}),
            "stated": {k: stated.get(k, "not stated") for k, _ in STATED}, "released": released(stated.get("released"), [p.info.get("year") for p in answers.papers.values()]),
            "groups": [_group(g, only_group(answers, g["id"]), results, _features(first, results, first["edition"] != answers.header["edition"]), given, accept) for g in answers.header["groups"]],
            **({"challenge": given_cases} if given_cases else {}), "fingerprints": prints}


def _name(row):
    return row["row"] + (". " + row["note"] if "note" in row else "")


def data(card):
    """The edition of the answers, and the one that the output was made with if that was an earlier one."""
    return card["edition"] + (f" (the output was made with data {card['output_edition']})" if "output_edition" in card else "")


def _cell(cell):
    if "state" in cell:
        return cell["state"]
    if not cell["of"]:
        return "none"
    text = f"{cell['n']} of {cell['of']} ({cell['percent']} %)"
    if "interval" in cell:
        text += f" [{cell['interval'][0]}–{cell['interval'][1]}]"
    return text


def markdown(card, page=False):
    """page: for web_page, which draws the first table itself."""
    out = [f"# {card['program']}, version {card['version']}", "",
           "**SELF-REPORTED by the tool's author. Not checked by anyone else yet.**", ""]
    if card["partial"]:
        out += [f"PARTIAL: {', '.join(sorted({'A', 'B', 'C1', 'C2'} - set(card['partial'])))} of the four runs A, B, C1 and C2 given.", ""]
    if front.notice(card):
        out += [f"**{front.notice(card).replace('Provisional', 'PROVISIONAL', 1)}**", "", front.ASK, ""]
    out += [f"Data {data(card)}, rules {card.get('rules', 'not stated')}, scorer {card['scorer']}, {card['mode']}.{'' if card['statuses_counted'] != ['validated'] else ' Only validated answers count.'} Date of the run: {card['stated']['run_date']}.", ""]
    for g in card["groups"]:
        short = front.table(g)
        if short:
            out += ["## In short" if len(card["groups"]) == 1 else f"## In short: {g['id']}", ""]
            out += [f"@short {card['groups'].index(g)}", ""] if page else ["| | " + " | ".join(front.heads(g, short[0][1])) + " |", "|---|" + "---|" * len(short[0][1]), *(
                f"| {words} | " + " | ".join(front.words(c) if h == "All" or "of" in c else "" for h, c in cells.items()) + " |" for words, cells in short), ""]
    out += ["## What the author states", "", "| | |", "|---|---|"]
    uses, rest = ai.words(card.get("ai"))
    out.append(f"| Uses AI to read the paper | {(uses + ': ' + rest if rest else uses).replace('|', '/')} |")
    names = dict(STATED)
    out += [f"| {names[k]} | {str(x).replace('|', '/')} |" for k, x in {**card["stated"], **({"released": _released(card["stated"]["released"], card.get("released"))} if "released" in card["stated"] else {})}.items()]
    for g in card["groups"]:
        v = g["validated"]
        out += ["", f"## Group: {g['id']}", "", g["about"] + f" Answers checked by two people: {v['items']} of {v['of']}.", ""]
        if "state" in g:
            out += ["Not run."]
            continue
        out += ["Papers without output: " + ", ".join(f"run {r}: {n}" for r, n in g["failed_papers"].items()) + ".", ""]
        cols = list(g["papers"])
        out += ["| | " + " | ".join(f"{c} (papers: {g['papers'][c]})" for c in cols) + " |", "|---|" + "---|" * len(cols)]
        seen = [r for r in g["rows"] if any("of" in r["cells"][c] for c in cols)]
        out += [f"| {_name(r)} | " + " | ".join(_cell(r["cells"][c]) for c in cols) + " |" for r in seen]
        if "languages" in g:
            said = list(g["languages"])
            out += ["", "### The same figures by language", "", "To see where to improve. The result is the table above, over all languages.", "",
                    "| | " + " | ".join(f"{x} (papers: {g['languages'][x]})" for x in said) + " |", "|---|" + "---|" * len(said)]
            out += [f"| {r['row']} | " + " | ".join(_cell(r["languages"][x]) for x in said) + " |" for r in g["rows"] if any(r["languages"][x].get("of") for x in said)]
        rest = [r for r in g["rows"] if r not in seen]
        if rest:  # nothing is taken out: what has no figure stands folded below
            out += ["", f"<details><summary>{len(rest)} rows without a figure</summary>", "", "“No such feature” and “exists, not run” are the words of the tool's developer. “Nothing in the output” is what we found in it. Neither counts as a fault.", "", "| | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
            out += [f"| {_name(r)} | " + " | ".join(_cell(r["cells"][c]) for c in cols) + " |" for r in rest] + ["", "</details>"]
        if "lookalikes_right_in_both" in g:
            x = g["lookalikes_right_in_both"]
            out += ["", f"Look-alike works right in both libraries: exact work {x['exact']['right']} of {x['exact']['of']}; "
                        f"any version, or the book {x['wide']['right']} of {x['wide']['of']}."]
            if g["marks_without_place"]:
                out += ["", f"{g['marks_without_place']} marks were given by place in papers where no places are written down; those papers are left out of the matching rows."]
    if "challenge" in card:
        out += challenge.markdown(card["challenge"])
    out += ["", "In brackets: 95 % interval over papers, from 10 papers up. Level 3 has no overall figure and no interval. The groups are never added up.", ""]
    out += FIXED + ["", "Fingerprints (SHA-256):", ""] + [f"- {k}: `{x}`" for k, x in card["fingerprints"].items()]
    return "\n".join(out) + "\n"


STYLE = """:root{color-scheme:light dark;--line:#ccd3d8;--soft:#5b656d;--warn:#fff4d6;--go:#0a6e4d;--bad:#b0402c}@media(prefers-color-scheme:dark){:root{--line:#3b444b;--soft:#a5b0b8;--warn:#3a2f10;--go:#5ccb9f;--bad:#f09a86}}
body{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:0 auto;padding:16px 20px 48px}h1{font-size:26px;margin:12px 0}h2{font-size:20px;margin:32px 0 8px}
p.loud{background:var(--warn);padding:8px 12px;border-radius:6px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:5px 8px;border-bottom:1px solid var(--line)}
tr.none{color:var(--soft)}li{overflow-wrap:anywhere}
""" + front.STYLE
NO_FIGURE = re.compile(r"no such feature|nothing in the output|none|not stated|no validated items yet|run \w+ not given")


def _inline(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(text))
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)


def web_page(card):
    """The card as one page that needs nothing else: for the author's own website. Same rows as card.md."""
    out, table = [], []

    def close():
        if table:
            head, *rows = table
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows[1:]]
            top = [c.strip() for c in head.strip("|").split("|")]
            out.append('<div class="scroll"><table><tr>' + "".join(f"<th>{_inline(c)}</th>" for c in top) + "</tr>" + "".join(
                f'<tr{" class=none" if all(NO_FIGURE.fullmatch(c) for c in r[1:]) else ""}>' + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in cells) + "</table></div>")
            table.clear()
    for line in markdown(card, page=True).split("\n"):
        if line.startswith("|"):
            table.append(line)
            continue
        close()
        if re.fullmatch(r"<details><summary>[\w ,:]+</summary>|</details>", line):
            out.append(line)
        elif m := re.fullmatch(r"@short (\d+)", line):
            out.append(front.short_html(card["groups"][int(m[1])]))
        elif m := re.match(r"(#+) (.*)", line):
            out.append(f"<h{len(m[1])}>{_inline(m[2])}</h{len(m[1])}>")
        elif line.startswith("- "):
            out.append(f"<ul><li>{_inline(line[2:])}</li></ul>")
        elif line.strip():
            out.append(f'<p{" class=loud" if line.startswith("**") else ""}>{_inline(line)}</p>')
    close()
    name = html.escape(f"{card['program']} {card['version']}, data {card['edition']}")
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">\n"
            f"<title>{name}</title><style>{STYLE}</style></head>\n<body>\n" + "\n".join(out).replace("</ul>\n<ul>", "\n") + "\n</body></html>\n")
