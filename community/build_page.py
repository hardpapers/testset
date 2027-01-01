#!/usr/bin/env python3
"""Make the reading page of one reader: one HTML file that holds the pictures of the pages and the questions.

    python3 community/build_page.py plan.json --answers answers.jsonl --pdfs FOLDER --out reading-R1.html

The plan says who reads what, and which questions are asked without a proposal. A proposal that the reader must not
see first is not written into the file at all. Needs PyMuPDF; the page itself needs only a browser."""
import argparse
import base64
import hashlib
import html
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from testset_tools.about import labels  # noqa: E402

FIELDS = labels()  # as named on the page

CONTENT = {
    "ref": ["label", "text", "parts", "dois", "urls", "page"], "citation": ["text", "to", "page"],
    "heading": ["label", "title", "level", "page"], "caption": ["kind", "label", "text", "page"], "link": ["text", "to", "page"],
    "pagelabel": ["label", "labels", "page"], "equation": ["label", "page"], "note": ["mark", "text", "where", "page", "called"],
    "metadata": ["field", "value", "printed", "author", "language", "title", "subtitle", "doi", "year", "container", "volume", "issue", "pages"],
    "author": ["name", "marks", "to", "corresponding", "page"], "affiliation": ["mark", "text", "page"], "table": ["rows", "page"],
    "figure": ["kind", "label", "caption", "page"], "table-place": ["label", "caption", "page"],
    "fields": [],
}
LISTED = ("ref", "citation", "heading", "caption", "link", "equation", "note", "table", "author", "affiliation")


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def source(question):
    """The type of the answers a question is about: the place of a table and its cells are one answer."""
    return "table" if question == "table-place" else question


def content(item, question=None):
    out = {k: item[k] for k in CONTENT[question or item["type"]] if k in item}
    if question == "table-place":
        return out
    if item["type"] == "affiliation":
        out.update(item.get("parts", {}))
    if item["type"] == "table" and item.get("caption"):
        out["to"] = [item["caption"]]
    if item["type"] == "fields":
        out.update({k: v for k, v in item["fields"].items() if k != "kind"})
    return out


def kind_of(plan, items, by_id, place, lessons):
    kind = {k: plan[k] for k in ("type", "way", "blind_first", "count", "beside", "start", "right") if k in plan}
    of = source(plan["type"])
    mine = [i for i in items if i["type"] == of and (i["verdict"] != "none" or i["id"] in lessons)]
    whole = next((i for i in items if i["type"] == "complete" and i["of"] == of), None)
    if whole:
        kind["complete"] = {"id": whole["id"], "rev": whole["rev"]}
        if whole["id"] in lessons:
            kind["complete"]["right"] = lessons[whole["id"]]
    skip = plan.get("blind_first", 0) if plan["way"] == "blind" else 0
    if plan["way"] == "blind" and not skip:
        mine = []
    kind["items"] = []
    for i in mine[skip:]:
        entry = {"id": i["id"], "rev": (i.get("place", i) if plan["type"] == "table-place" else i)["rev"], "content": content(i, plan["type"])}
        regions = i.get("regions") or []
        if not regions and i["type"] == "fields" and i["ref"] in by_id:
            regions = by_id[i["ref"]].get("regions") or []
        if place and regions:
            entry["marks"] = [place.to_picture(r) for r in regions]
        if i["type"] == "fields" and i["ref"] in by_id:
            ref = by_id[i["ref"]]
            text = next((p["text"] for p in ref.get("parts", []) if p["part"] == i.get("part")), ref["text"])
            entry["beside"] = text
        if i["type"] == "caption" and i.get("texts"):
            entry["texts"] = i["texts"]  # a caption printed in two languages; beside the content, so that answers stay comparable
        if i["verdict"] == "optional":
            entry["optional"] = True  # right with or without it
        if i["type"] == "link" and i.get("kind"):
            entry["names"] = i["kind"]  # what it names outside the paper
        if i["id"] in lessons:
            entry["right"] = lessons[i["id"]]
        kind["items"].append(entry)
    return kind


def hidden_ids(paper_plan, items):
    """Answers this reader gives without a proposal: their identifiers and texts stay out of the file."""
    out = set()
    for k in paper_plan["kinds"]:
        if k["way"] == "blind":
            mine = [i["id"] for i in items if i["type"] == source(k["type"]) and i["verdict"] != "none"]
            out.update(mine[:k["blind_first"]] if k.get("blind_first") else mine)
    return out


def build(plan, answers, pdfs, dpi=130, key=None):
    """key: a list that receives the planted mistakes, which stand nowhere in the page."""
    from place import Pages
    import plant
    lines, pictures, papers = answers, [], []
    by_id = {i["id"]: i for i in lines if "id" in i}
    for pp in plan["papers"]:
        paper = by_id[pp["id"]]
        items = [i for i in lines if i.get("paper") == pp["id"]]
        hidden = hidden_ids(pp, items)
        place, shown = None, []
        if paper.get("licence_from") != "record" and "pdf" in pp:
            path = pathlib.Path(pdfs) / pp["pdf"]
            found = hashlib.sha256(path.read_bytes()).hexdigest()
            if found != paper["sha256"]:
                raise SystemExit(f"{pp['id']}: {pp['pdf']} is not the file of the answers (another checksum)")
            place = Pages(path, pp.get("pages"))
            for n in place.numbers:
                w, h = place.size(n)
                shown.append({"page": n, "w": w, "h": h, "m": place.matrix(n), "words": place.words[n]})
                data = base64.b64encode(place.picture(n, dpi)).decode()
                pictures.append(f'<script type="text/plain" id="pic-{pp["id"]}-{n}">data:image/jpeg;base64,{data}</script>')
        if pp.get("planted"):
            if key is None:
                raise SystemExit(f"{pp['id']}: planted mistakes need --key, the file that says which they are")
            drafts = {k["type"]: k.get("blind_first", 0) for k in pp["kinds"] if k["way"] == "draft" or k.get("blind_first")}
            visible = {i["id"] for t, skip in drafts.items() for i in [i for i in items if i["type"] == t and i["verdict"] != "none"][skip:]}
            changed, lines_of_key = plant.plant(pp["id"], items, visible, pp["planted"], plant.source(plan.get("seed")), place)
            items = [changed.get(i["id"], i) for i in items]
            key += [{"who": plan["reader"], **k} for k in lines_of_key]
        kinds = [kind_of(k, items, by_id, place, plan.get("lessons", {})) for k in pp["kinds"]]
        for k in kinds:
            for e in k["items"]:
                if hidden & {*e["content"].get("to", []), e["content"].get("caption"), by_id[e["id"]].get("ref")}:
                    raise SystemExit(f"{pp['id']}: {e['id']} points to an answer that this reader gives without a proposal")
        targets = []
        if any(k["type"] in ("table", "table-place", "figure") for k in pp["kinds"]):
            asked = {k["type"] for k in pp["kinds"]}
            if "caption" not in asked:
                targets = [{"id": i["id"], "type": "caption", "num": i.get("label", ""), "name": f"{i['kind']} {i.get('label', '')}"} for i in items if i["type"] == "caption"]
        out = {"id": pp["id"], "title": paper["title"], "pages": paper["pages"], "pictures": shown, "kinds": kinds, "targets": targets}
        for k in ("place", "practice", "outside", "changes"):
            if k in pp:
                out[k] = pp[k]
        if pp.get("planted"):
            out["planted"] = True
        if not shown:
            out["url"] = paper.get("url") or ("https://doi.org/" + paper["doi"] if paper.get("doi") else None)
        papers.append(out)
    pack = {"format": "testset-pack/1", "id": plan["id"], "reader": plan["reader"], "title": plan.get("title"), "papers": papers, "fields": FIELDS, **{k: plan[k] for k in ("back", "look", "work", "public", "only_given") if k in plan}}
    text = json.dumps(pack, ensure_ascii=False).replace("<", "\\u003c")
    page = (HERE / "page" / "reader.html").read_text(encoding="utf-8")
    for part in ("say.js", "work.js", "way.js", "pages.js", "divider.js", "tabs.js", "cards.js", "desk.js", "colours.css", "tabs.css", "cards.css", "pages.css"):
        page = page.replace(f"/*{part.upper()}*/", (HERE / "page" / part).read_text(encoding="utf-8"), 1)
    page = page.replace("<title>Reading page</title>", f"<title>{html.escape(plan.get('title') or 'Reading page')}</title>", 1)
    return page.replace("<!--PACK-->", "\n".join(pictures) + f'\n<script type="application/json" id="pack">{text}</script>', 1)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("plan")
    a.add_argument("--answers", required=True)
    a.add_argument("--pdfs", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--key", help="where to write which mistakes were planted; never for the reader")
    a.add_argument("--dpi", type=int, default=130)
    o = a.parse_args()
    plan = json.loads(pathlib.Path(o.plan).read_text(encoding="utf-8"))
    key = [] if o.key else None
    page = build(plan, read_lines(o.answers), o.pdfs, o.dpi, key)
    if o.key:
        pathlib.Path(o.key).write_text("".join(json.dumps(k) + "\n" for k in key), encoding="utf-8", newline="\n")
    pathlib.Path(o.out).write_text(page, encoding="utf-8", newline="\n")
    print(f"{o.out}: {len(plan['papers'])} papers, {len(page.encode()) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
