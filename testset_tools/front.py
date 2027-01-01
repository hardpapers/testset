"""The first lines of a card: the few figures that a visitor understands, over all papers and by language. Every figure comes from the card's table.

Citations and links whose target was not read are left out in the table. Here they count as not right, and it is said how many they are: so two versions of a program have the same total."""

import html

# In the order of the parts that the whole site has: structure, figures, tables, equations, references.
# words, the row of the card, the row of what is wrong (the first one below it that begins so), the row that says what was left out there
LINES = (("Headings", "Headings found, as users see it", "Shown but no heading", None),
         ("Figures", "Figures found, as users see it", "Shown but no figure", None),
         ("Tables", "Tables found, as users see it", "Shown but no table", None),
         ("Links to figures, schemes and tables", "Links to figures, schemes and tables right, as users see it", "Links to figures, schemes and tables wrong", "Links left out, caption not read, as users see it"),
         ("Equations", "Numbered equations found, as users see it", "Shown but not among the numbered equations", None),
         ("Links to equations and sections", "Links to equations and sections right, as users see it", "Links to equations and sections wrong", None),
         ("References read", "References read correctly, PDF as published", "Shown but not a correct reference", None),
         ("Printed number of the reference", "Printed numbers of the entries right, on entries read, PDF as published", "... given but not the printed one", None),
         ("Citations that lead to the right reference", "Citation targets right, as users see it", "Citation targets wrong", "Citation targets left out, entry not read, as users see it"))
PART_OF = dict(zip((x[0] for x in LINES), ("outline", "figures", "tables", "links", "equations", "part_links", "references", "reference_numbers", "citations")))  # the name of the part in faults.json
NOT_DONE = {"no such feature": "does not do this", "nothing in the output": "nothing in the output", "exists, not run": "not tried", "not stated": "not stated", "no validated items yet": "no answers yet"}


def _all(cells):
    """One cell over all columns of a group: levels and kinds of one group are parts of the same papers."""
    with_figures = [c for c in cells.values() if "of" in c]
    if not with_figures:
        return next(iter(cells.values()), {"state": "no answers yet"})
    return {"n": sum(c["n"] for c in with_figures), "of": sum(c["of"] for c in with_figures)}


def table(group):
    """[(words, {"All": cell, language: cell ...})] of one group of a card. A cell: {"n", "of", "left", "wrong", "given"} or {"state"}."""
    every, out = group.get("rows", []), []
    names = [r["row"] for r in every]
    over = lambda row: {"All": _all(row["cells"]), **row.get("languages", {})}
    for words, name, wrong, left in LINES:
        if name not in names:
            continue
        at = names.index(name)
        bad = over(next(r for r in every[at:] if r["row"].startswith(wrong)))
        gone = over(every[names.index(left)]) if left else {}
        cells = {}
        for k, c in over(every[at]).items():
            if "of" not in c:
                cells[k] = {"state": NOT_DONE.get(c["state"], c["state"])}
                continue
            aside = gone.get(k, {}).get("n", 0)
            cells[k] = {"n": c["n"], "of": c["of"] + aside, "left": aside, "wrong": bad[k].get("n", 0), "given": bad[k].get("of", 0)}
        out.append((words, cells))
    return out


def notes(cell):
    """[(kind, words)] under a figure: what is wrong, and what could not be right."""
    return ([("bad", f"{cell['wrong']} wrong of {cell['given']} given")] if cell["wrong"] else []) + ([("soft", f"for {cell['left']} the target was not read")] if cell["left"] else [])


def words(cell):
    """One cell as text."""
    if "state" in cell:
        return cell["state"]
    if not cell["of"]:
        return "none in these papers"
    return ", ".join([f"{cell['n']} of {cell['of']}", *(w for _, w in notes(cell))])


# The same figures to look at: the number, a bar (right, of all), the wrong ones in words. Everything the colours say stands in words too.
STYLE = """.short{width:auto;min-width:min(100%,560px);border-collapse:collapse}.short th,.short td{padding:10px 28px 10px 0;text-align:left;vertical-align:top;border:0;border-bottom:1px solid var(--line);font-weight:400}.short thead th{padding-bottom:5px;font-size:13px;color:var(--soft)}.short tbody th{max-width:260px}.short tr:last-child>*{border-bottom:0}
.short .n{white-space:nowrap}.short .n b{font-size:22px;line-height:1.2;font-weight:650}.short .all .n b{font-size:26px}.short .bar{display:block;height:5px;width:120px;max-width:100%;margin:4px 0;border-radius:3px;background:var(--line);overflow:hidden}.short .bar i{display:block;height:100%;background:var(--go)}.short small{display:block;font-size:13px;line-height:1.35}.short .bad{color:var(--bad)}.short .soft{color:var(--soft)}
@media(max-width:600px){.short,.short tbody{display:block;min-width:0}.short thead{display:none}.short tr{display:grid;grid-template-columns:1fr 1fr;gap:10px 16px;padding:12px 0;border-bottom:1px solid var(--line)}.short tr:last-child{border-bottom:0}.short tbody th{grid-column:1/-1;max-width:none;font-weight:600}.short th,.short td{padding:0;border:0}.short td[colspan]{grid-column:1/-1}.short td::before{content:attr(data-h);display:block;font-size:13px;color:var(--soft)}}"""


def cell_html(cell):
    if not cell.get("of"):
        return f'<span class="soft">{html.escape(words(cell))}</span>'
    return (f'<span class="n"><b>{cell["n"]}</b> of {cell["of"]}</span><span class="bar" aria-hidden="true"><i style="width:{100 * cell["n"] / cell["of"]:.1f}%"></i></span>'
            + "".join(f'<small class="{kind}">{html.escape(w[0].upper() + w[1:])}</small>' for kind, w in notes(cell)))


def heads(group, cells):
    return [h if h == "All" else f"{h}, {group['languages'][h]} {'paper' if group['languages'][h] == 1 else 'papers'}" for h in cells]


def short_html(group):
    """The table "In short" of one group."""
    lines = table(group)
    top = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in heads(group, lines[0][1]))
    rows = ""
    for said, cells in lines:
        whole = f'<td colspan="{len(cells)}">{cell_html(cells["All"])}</td>' if "state" in cells["All"] else "".join(f'<td{" class=all" if h == "All" else ""} data-h="{html.escape(said_h)}">{cell_html(c)}</td>' for said_h, (h, c) in zip(heads(group, cells), cells.items()))
        rows += f'<tr><th scope="row">{html.escape(said)}</th>{whole}</tr>'
    return f'<div class="scroll"><table class="short"><thead><tr><td></td>{top}</tr></thead><tbody>{rows}</tbody></table></div>'


def state(card):
    """"provisional" as long as an answer counted that nobody has confirmed; it ends by itself."""
    return "provisional" if card["answers"]["confirmed"] < card["answers"]["of"] and card["statuses_counted"] != ["validated"] else "result"


ASK = "Please do not quote these figures as a result yet."


def notice(card):
    a = card["answers"]
    return f"Provisional: scored on draft answers written by an AI; {a['confirmed']} of {a['of']} confirmed by people." if state(card) == "provisional" else ""
