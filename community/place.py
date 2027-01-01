"""Where a text stands on the pages: boxes in the PDF's own units. Needs PyMuPDF (tried with 1.27.1).

It looks only for words that are already known; it finds no references by itself."""
import re
import unicodedata
from pathlib import Path

import fitz


LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})


def letters(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text).lower() if c.isalnum())


# Places that our pictures and word lists do not show: paper, page, box of the picture (origin top left), lines in its place.
# The first line says that it is ours, the others what is covered: only what really stands there.
# The change is made in memory; the PDF that we pass on stays as published. The note of the paper says so.
COVERED = [("exa005", 8, (304, 401, 546, 592), ("Covered by Hard Papers, not in the original.", "Under it: portraits, year and month of birth,", "e-mail addresses of two authors. They are in the PDF."))]


def cover(pdf, name):
    for paper, n, box, lines in COVERED:
        if paper == name:
            pdf[n - 1].add_redact_annot(fitz.Rect(box), fill=(1, 1, 1))
            pdf[n - 1].apply_redactions(images=fitz.PDF_REDACT_IMAGE_REMOVE)
            pdf[n - 1].draw_rect(fitz.Rect(box) + (1, 1, -1, -1), color=(.35, .42, .5), fill=(.96, .97, .98), width=.8, dashes="[4 3] 0")
            pdf[n - 1].show_pdf_page(fitz.Rect(box), label(box[2] - box[0], box[3] - box[1], lines), 0)


def label(width, height, lines):
    """Our own words, in a plain type that is not the paper's. Drawn as outlines: nobody can take them for words of the paper."""
    sheet = fitz.open()
    page = sheet.new_page(width=width, height=height)
    size, step = 9.5, 15
    for k, line in enumerate(lines):
        font = "hebo" if k == 0 else "helv"
        page.insert_text(((width - fitz.get_text_length(line, font, size)) / 2, height / 2 + size / 3 + (k - (len(lines) - 1) / 2) * step), line, fontname=font, fontsize=size, color=(.16, .2, .25))
    return fitz.open("pdf", fitz.open("svg", page.get_svg_image(text_as_path=True).encode("utf-8")).convert_to_pdf())


AT = re.compile(r"""[^\s"'<>()\[\],;:⋆*†‡]*[@\uff20][^\s"'<>()\[\],;:⋆*†‡]*""")


def mask(words):
    """E-mail addresses printed on the page: the word keeps its place, not its letters. One cut at the end of a line goes on in the next word."""
    cut = False
    for w in words:
        if cut:
            w[4], cut = "[e-mail]", False
        elif AT.search(w[4]):
            cut = w[4].rstrip()[-1] in ".-@\uff20"
            w[4] = AT.sub("[e-mail]", w[4])


class Pages:
    def __init__(self, path, pages=None):
        self.pdf = fitz.open(path)
        cover(self.pdf, Path(path).stem)
        self.numbers = list(pages or range(1, len(self.pdf) + 1))
        self.words, self.text, self.owner, self.starts = {}, "", [], {}
        for n in self.numbers:
            self.starts[n] = len(self.text)
            self.words[n] = []
            for w in self.pdf[n - 1].get_text("words", sort=False):
                box = fitz.Rect(w[:4]) * self.pdf[n - 1].rotation_matrix
                key = letters(w[4])
                self.owner += [(n, len(self.words[n]))] * len(key)
                self.text += key
                self.words[n].append([round(v, 1) for v in box] + [w[4].translate(LIGATURES).replace("\u200b", "")])
            mask(self.words[n])

    def to_pdf(self, page, box):
        """A box of the picture (origin top left) in PDF user space."""
        p = self.pdf[page - 1]
        r = fitz.Rect(box) * p.derotation_matrix * ~p.transformation_matrix
        r.normalize()
        return [page] + [round(v, 1) for v in r]

    def matrix(self, page):
        """From the picture to PDF user space."""
        p = self.pdf[page - 1]
        return [round(v, 6) for v in p.derotation_matrix * ~p.transformation_matrix]

    def to_picture(self, region):
        p = self.pdf[int(region[0]) - 1]
        r = fitz.Rect(region[1:]) * p.transformation_matrix * p.rotation_matrix
        r.normalize()
        return [int(region[0])] + [round(v, 1) for v in r]

    def picture(self, page, dpi=130, quality=72):
        return self.pdf[page - 1].get_pixmap(dpi=dpi, alpha=False).tobytes("jpeg", jpg_quality=quality)

    def size(self, page):
        r = self.pdf[page - 1].rect
        return round(r.width, 1), round(r.height, 1)

    def find(self, text, page=None, after=0):
        """(start, end) in self.text, or None. A text cut by a header is found by its beginning and its end."""
        key = letters(text)
        if not key:
            return None
        start = self.starts.get(page, 0) if page else 0
        start = max(start, after)
        at = self.text.find(key, start)
        if at >= 0:
            return at, at + len(key)
        for n in (30, 20, 12):
            if len(key) < 2 * n:
                continue
            at = self.text.find(key[:n], start)
            if at < 0:
                continue
            end = self.text.find(key[-n:], at + n, at + 2 * len(key) + 600)
            if end >= 0:
                return at, end + n
        return None

    def boxes(self, span):
        """One box a line, top left origin: [page, x0, y0, x1, y1]."""
        out, seen = [], set()
        for owner in self.owner[span[0]:span[1]]:
            if owner in seen:
                continue
            seen.add(owner)
            n, i = owner
            x0, y0, x1, y1 = self.words[n][i][:4]
            last = out[-1] if out else None
            if last and last[0] == n and min(last[4], y1) - max(last[2], y0) > .5 * (y1 - y0) and -2 <= x0 - last[3] < 30:
                last[2], last[3], last[4] = min(last[2], y0), max(last[3], x1), max(last[4], y1)
            else:
                out.append([n, x0, y0, x1, y1])
        return out

    def regions(self, span):
        return [self.to_pdf(b[0], b[1:]) for b in self.boxes(span)]
