#!/usr/bin/env python3
"""Make the three invented practice papers, their proposals (some wrong on purpose) and the plan of the practice page."""
import hashlib
import json
import pathlib
import sys

import fitz

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "community"))
from place import Pages  # noqa: E402

LONG = ("Drops that fall on warm glass spread, stop and run back. We filmed two hundred of them. The film of air below "
        "each drop drains slowly, and what is left of it decides how far the drop goes. ").split()


def fill(page, x, y, width, words, size=9.5, gap=12.5, font="tiro"):
    """Set words in lines; gives back the next y."""
    line = ""
    for w in words + [None]:
        more = (line + " " + w).strip() if w else None
        if w and fitz.get_text_length(more, font, size) <= width:
            line = more
            continue
        page.insert_text((x, y), line, fontname=font, fontsize=size)
        y, line = y + gap, w or ""
    return y


def lines(page, x, y, rows, size=9, gap=11.5, font="tiro"):
    for r in rows:
        page.insert_text((x + (0 if r[0] == "[" else 16), y), r, fontname=font, fontsize=size)
        y += gap
    return y


def head(page, left, right, foot):
    page.insert_text((50, 36), left, fontname="tiit", fontsize=8)
    page.insert_text((400, 36), right, fontname="tiit", fontsize=8)
    page.insert_text((290, 812), foot, fontname="tiro", fontsize=9)


def paper_one(path):
    pdf = fitz.open()
    p = pdf.new_page(width=595, height=842)
    head(p, "M. Vale", "J. Invented Fluids 14 (2020) 11-12", "11")
    p.insert_text((50, 80), "Slow drops on warm glass", fontname="tibo", fontsize=17)
    p.insert_text((50, 100), "Mira Vale, Invented University, Northtown", fontname="tiro", fontsize=10)
    p.insert_text((50, 130), "1  Introduction", fontname="tibo", fontsize=11)
    y = fill(p, 50, 148, 235, LONG * 5 + "as others have seen before [1, 2].".split())
    p.insert_text((50, y + 10), "2  Methods", fontname="tibo", fontsize=11)
    fill(p, 50, y + 28, 235, LONG * 6)
    fill(p, 312, 130, 235, LONG * 7)
    p.insert_text((312, 500), "References", fontname="tibo", fontsize=11)
    lines(p, 312, 520, ["[1] Aldenham R, Voss T. Slow drops on cold", "glass. J Invented Fluids. 2009;3:5-9.",
                        "[2] Dane P. Films and threads. 2nd ed.", "Invented Press; 1994.",
                        "[3] Orlo K. Why do threads break? In: Dane P,", "editor. A handbook of invented flows.", "Invented Press; 2001. p. 77-101.",
                        "[4] Voss T, Aldenham R, Prior S. On what be-", "comes of a drop when the glass is cooled"])
    p = pdf.new_page(width=595, height=842)
    head(p, "J. Invented Fluids 14 (2020) 11-12", "Slow drops on warm glass", "12")
    lines(p, 50, 70, ["  from below. J Invented Fluids. 2012;6:40-52.", "  doi:10.99999/jif.2012.0040",
                      "[5] Prior S. A note on coffee rings. Inv Rev", "Lett. 2014;110:204501.",
                      "[6] Invented Bureau of Weights. Table of", "densities [accessed 2020 May 3]."])
    p.draw_rect(fitz.Rect(50, 170, 290, 215), color=(.4, .4, .4))
    lines(p, 40, 186, ["How to cite: Vale M. Slow drops on warm glass.", "J Invented Fluids. 2020;14:11-12."])
    pdf.set_metadata({})
    pdf.save(path, garbage=4, deflate=True, no_new_id=True)


def paper_two(path):
    pdf = fitz.open()
    p = pdf.new_page(width=595, height=842)
    head(p, "K. Orlo and L. Rousset", "Invented Letters 2 (2021) 7", "7")
    p.insert_text((50, 80), "Threads that do not break", fontname="tibo", fontsize=17)
    p.insert_text((50, 100), "Kai Orlo and Lena Rousset", fontname="tiro", fontsize=10)
    y = fill(p, 50, 130, 235, LONG * 3 + "The threads break later than was thought (Dane 1994; Vale 2004a). This is seen in Fig. 1.".split() + LONG * 2)
    p.draw_rect(fitz.Rect(70, y + 5, 265, y + 105), color=(.3, .3, .3), fill=(.93, .95, .97))
    p.draw_line((90, y + 90), (245, y + 25), color=(.2, .3, .6), width=1.5)
    fill(p, 50, y + 122, 235, "Fig. 1. Length of the thread against time. (a) In air. (b) In oil. Photo: L. Rousset, CC BY.".split(), size=8.5, gap=11)
    fill(p, 312, 130, 235, LONG * 4)
    p.insert_text((312, 420), "Literature", fontname="tibo", fontsize=11)
    y = 440
    for rows in (["Dane, P. (1994) Films and threads. Invented", "Press, Southport."],
                 ["Vale, M. (2004a) Who owns the rain? Invented", "Law Review 7, 101-115."],
                 ["Vale, M. (2004b) Rivers and their owners. Inv-", "ented University Press. https://www.example.", "org/rivers"]):
        for i, r in enumerate(rows):
            p.insert_text((312 + (14 if i else 0), y), r, fontname="tiro", fontsize=9)
            y += 11.5
    pdf.set_metadata({})
    pdf.save(path, garbage=4, deflate=True, no_new_id=True)


TWELVE = [["[1] Aldenham R. Small waves on a round dish.", "J Invented Fluids. 2011;5:1-8."],
          ["[2] Brandt O, Lisle K. How honey folds. Inv Rev", "Lett. 2013;109:114502."],
          ["[3] Corey M. Foam in a glass of beer. Invented", "Kitchen Phys. 2005;2:33-41."],
          ["[4] Dane P. Films and threads. 2nd ed.", "Invented Press; 1994."],
          ["[5] Ekholm S, Voss T. Wind over a puddle. J", "Invented Fluids. 2016;10:77-90."],
          ["[6] Farrow J. The sound of a falling drop.", "Invented Acoust. 1999;31:210-9."],
          ["[7] Garnier L, Orlo K. Ink in still water. J", "Invented Fluids. 2018;12:5-17."],
          ["[8] Hale B. Bubbles that climb a wall. Inv Rev", "Lett. 2010;104:054501."],
          ["[9] Imre Z. On tea leaves in a stirred cup.", "Invented Kitchen Phys. 2007;4:12-6."],
          ["[10] Jansen W, Prior S. Frost on a warm pane.", "J Invented Fluids. 2014;8:140-55."],
          ["[11] Keld A. Oil on a wet road. Invented Opt.", "2003;17:88-93."],
          ["[12] Lisle K. Rain on a tin roof. Invented", "Acoust. 2020;52:301-15."]]


def paper_three(path):
    pdf = fitz.open()
    p = pdf.new_page(width=595, height=842)
    head(p, "O. Brandt", "J. Invented Fluids 15 (2021) 30", "30")
    p.insert_text((50, 80), "Why honey folds", fontname="tibo", fontsize=17)
    p.insert_text((50, 100), "Odile Brandt", fontname="tiro", fontsize=10)
    fill(p, 50, 130, 235, LONG * 9)
    fill(p, 312, 130, 235, LONG * 2)
    p.insert_text((312, 290), "References", fontname="tibo", fontsize=11)
    lines(p, 312, 310, [r for rows in TWELVE for r in rows])
    pdf.set_metadata({})
    pdf.save(path, garbage=4, deflate=True, no_new_id=True)


def main():
    paper_one(HERE / "practice-1.pdf")
    paper_two(HERE / "practice-2.pdf")
    paper_three(HERE / "practice-3.pdf")
    note = "invented, wrong on purpose in places"
    out = [{"type": "header", "format": "testset-answers/1", "edition": "practice", "date": "2027-01-01",
            "groups": [{"id": "practice", "kind": "contributed", "shared": True}], "note": "Everything here is invented; some proposals are wrong on purpose."}]
    lessons = {}

    def add(paper, code, n, type_, right=None, **more):
        item = {"type": type_, "id": f"{paper}-{code}-{n:04}", "paper": paper, "rev": 1, "verdict": "required", "status": "draft", **({} if type_ == "complete" else {"source": note}), **more}
        text = item.get("text") or item.get("title")
        if text and type_ != "complete":
            span = pages[paper].find((item.get("label", "") + " " if type_ == "ref" else "") + text, item.get("page"))
            if not span:
                raise SystemExit("not on the page: " + text)
            item["regions"] = pages[paper].regions(span)
        out.append(item)
        if right:
            lessons[item["id"]] = {"answer": right[0], "why": right[1], **({"expect": right[2]} if len(right) > 2 else {})}

    pages = {}
    for n, title, count in ((1, "Slow drops on warm glass", 2), (2, "Threads that do not break", 1), (3, "Why honey folds", 1)):
        path = HERE / f"practice-{n}.pdf"
        pages[f"pra00{n}"] = Pages(path)
        out.append({"type": "paper", "id": f"pra00{n}", "title": title, "group": "practice", "structure": True, "pages": count, "licence": "invented", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    one, two, three = "pra001", "pra002", "pra003"
    add(one, "com", 1, "complete", ("no", "One was missing on this page.", {"page": 2, "label": "5", "text": "Prior S. A note on coffee rings. Inv Rev Lett. 2014;110:204501."}), of="ref")
    add(one, "ref", 1, "ref", ("yes", "Authors, title, journal, year and pages are there, and nothing else."), page=1, label="1", text="Aldenham R, Voss T. Slow drops on cold glass. J Invented Fluids. 2009;3:5-9.")
    add(one, "ref", 2, "ref", ("no", "Two references were joined. Keep only the one with this number; the other has its own line.", {"label": "2", "text": "Dane P. Films and threads. 2nd ed. Invented Press; 1994."}), page=1, label="2", text="Dane P. Films and threads. 2nd ed. Invented Press; 1994. [3] Orlo K. Why do threads break? In: Dane P, editor. A handbook of invented flows. Invented Press; 2001. p. 77-101.")
    add(one, "ref", 3, "ref", ("yes", "It holds the book it stands in, too: that is printed about this work."), page=1, label="3", text="Orlo K. Why do threads break? In: Dane P, editor. A handbook of invented flows. Invented Press; 2001. p. 77-101.")
    add(one, "ref", 4, "ref", ("no", "It goes on at the top of the next page: mark that piece too. The header of that page does not belong to it.", {"label": "4", "text": "Voss T, Aldenham R, Prior S. On what becomes of a drop when the glass is cooled from below. J Invented Fluids. 2012;6:40-52. doi:10.99999/jif.2012.0040"}), page=1, label="4", text="Voss T, Aldenham R, Prior S. On what becomes of a drop when the glass is cooled")
    add(one, "ref", 6, "ref", ("yes", "An institution is an author, and “accessed” belongs to the entry."), page=2, label="6", text="Invented Bureau of Weights. Table of densities [accessed 2020 May 3].")
    add(one, "ref", 7, "ref", ("no", "“How to cite” describes this paper itself. It is no reference: “Not a reference” in its card."), page=2, text="Vale M. Slow drops on warm glass. J Invented Fluids. 2020;14:11-12.")
    add(two, "com", 1, "complete", of="ref")
    add(two, "com", 2, "complete", of="caption")
    add(three, "com", 1, "complete", of="ref")
    for n, rows in enumerate(TWELVE, 1):
        text = " ".join(rows).split("] ", 1)[1]
        cut = n == 9
        add(three, "ref", n, "ref", ("no", "Its second line was left out.", {"label": "9", "text": text}) if cut else ("yes", "As printed."), page=1, label=str(n), text=rows[0].split("] ", 1)[1] if cut else text)
    rows = [{"type": "ref", "way": "blind", "right": [{"text": x} for x in ("Dane, P. (1994) Films and threads. Invented Press, Southport.", "Vale, M. (2004a) Who owns the rain? Invented Law Review 7, 101-115.", "Vale, M. (2004b) Rivers and their owners. Invented University Press. https://www.example.org/rivers")]},
            {"type": "caption", "way": "blind", "right": [{"label": "1", "text": "Fig. 1. Length of the thread against time. (a) In air. (b) In oil. Photo: L. Rousset, CC BY."}]}]
    with open(HERE / "answers.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(i, ensure_ascii=False) + "\n" for i in out)
    plan = {"id": "practice", "reader": "c0000", "title": "Reading page: practice", "lessons": lessons, "papers": [
        {"id": one, "pdf": "practice-1.pdf", "practice": True, "kinds": [{"type": "ref", "way": "draft"}]},
        {"id": two, "pdf": "practice-2.pdf", "practice": True, "kinds": rows},
        {"id": three, "pdf": "practice-3.pdf", "practice": True, "kinds": [{"type": "ref", "way": "draft"}]}]}
    (HERE / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
