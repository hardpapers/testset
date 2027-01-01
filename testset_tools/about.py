"""What a paper prints about itself, field by field: is a given value the printed one? Rules: docs/definitions/metadata.md."""
import re
from datetime import date

from . import clean

SAME = 800000  # similarity 0.80
# title and DOI have rows of their own, and the corresponding author is scored with the authors
ABOUT = (("title_other", "title in a second language"), ("journal", "journal"), ("journal_short", "short name of the journal"), ("year", "year"), ("volume", "volume"), ("issue", "issue"),
         ("pages", "pages or article number"), ("article_kind", "kind of article"), ("publisher", "publisher"), ("open_access", "open access"), ("licence", "licence"), ("received", "date received"),
         ("revised", "date revised"), ("accepted", "date accepted"), ("published", "date published"), ("keywords", "keywords"), ("abstract", "abstract"), ("orcid", "ORCID of an author"), ("email", "e-mail of an author"))
FIELDS = tuple(f for f, _ in ABOUT)
OTHERS = (("title", "title"), ("doi", "DOI"), ("corresponding", "corresponding author"))  # they have names as well, but no row of their own among the fields of a card
OF_AUTHOR = ("orcid", "email")
DATES = ("received", "revised", "accepted", "published")
NUMBERS = ("year", "volume", "issue")
_MONTHS = {m: n for n, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_DASH = re.compile(r"\s*[-\u2010-\u2015\u2212~\uff5e]+\s*")
_DEED = re.compile(r"creativecommons\.org/licen[cs]es/([a-z-]+)(?:/(\d\.\d))?", re.I)
_LIMITS = (("nc", r"non-?\s?commercial|\bnc\b"), ("nd", r"no-?\s?deriv|\bnd\b"), ("sa", r"share-?\s?alike|\bsa\b"))


def labels():
    """{field: its name with a capital}: the one list of names, for the pages that show a paper and that check it."""
    return {f: name[:1].upper() + name[1:] for f, name in (*OTHERS, *ABOUT)}


def values(t):
    """The value as first printed, and its other printed forms."""
    return [t["value"], *(x["value"] for x in t.get("also", []))]


def day(text):
    """A date as (year, month, day), or None. Only numbers that begin with the year can be read without knowing the country."""
    text = text.strip()
    m = re.fullmatch(r"(\d{4})\s*[-/.\u5e74]\s*(\d{1,2})\s*[-/.\u6708]\s*(\d{1,2})\s*\u65e5?(?:T.*)?", text)
    if m:
        found = [int(x) for x in m.groups()]
    else:
        m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\.?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text)
        n = re.fullmatch(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", text)
        if not (m or n):
            return None
        d, month, y = m.groups() if m else (n[2], n[1], n[3])
        if month[:3].lower() not in _MONTHS:
            return None
        found = [int(y), _MONTHS[month[:3].lower()], int(d)]
    try:
        date(*found)
    except ValueError:
        return None
    return tuple(found)


def licence(text):
    """(kind, version or "") of a Creative Commons licence named by words, short name or address; None for anything else."""
    m = _DEED.search(text)
    if m:
        return "-".join(sorted(m[1].lower().strip("-").split("-"))), m[2] or ""
    version = re.search(r"(?<![\d.])([1-4]\.0)(?![\d.]*\d)", text)
    if re.search(r"\bcc[ -]?0\b|publicdomain/zero", text, re.I):
        return "0", ""
    if not re.search(r"\bcc[ -]?by\b|creative\s+commons.{0,40}attribution|attribution.{0,40}creative\s+commons|attribution\s+[1-4]\.0", text, re.I | re.S):
        return None
    return "-".join(sorted(["by", *(k for k, words in _LIMITS if re.search(words, text, re.I))])), version[1] if version else ""


def _pages(text):
    """First and last page, or an article number; 3014-15 is 3014-3015."""
    ends = [clean.number(x).lstrip("0") for x in _DASH.split(text.strip(), maxsplit=1)]
    if len(ends) == 2 and all(x.isdigit() for x in ends) and len(ends[1]) < len(ends[0]):
        ends[1] = ends[0][:-len(ends[1])] + ends[1]
    return tuple(ends[:1] if len(ends) == 2 and ends[0] == ends[1] else ends)


def orcid(text):
    m = re.search(r"(\d{4})-?(\d{4})-?(\d{4})-?(\d{3}[\dX])(?![\dX])", text, re.I)
    return "".join(m.groups()).upper() if m else ""


def same(field, t, given):
    """Is the given value the one that the answer t holds?"""
    if field == "open_access":
        return bool(given)
    given = str(given)
    if field in NUMBERS:
        return any(clean.number(given) == clean.number(x) for x in values(t))
    if field == "pages":
        return any(_pages(given) == _pages(x) for x in values(t))
    if field in DATES:
        return any(clean.letters(given) == clean.letters(x["value"]) or "date" in x and day(given) == day(x["date"]) for x in [t, *t.get("also", [])])
    if field == "licence":
        mine, other = licence(t["licence"]) if "licence" in t else None, licence(given)
        if mine and other:
            return mine[0] == other[0] and other[1] in ("", mine[1])  # a version may be left out, and never be added
    return any(clean.similarity(clean.letters(given), clean.letters(x)) >= SAME for x in values(t))
