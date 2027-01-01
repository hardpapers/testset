"""Cleaning of texts and their similarity. The rules are in docs/definitions/00-common.md."""
import re
import unicodedata
from functools import lru_cache

# also {a,b}@site.example, a (at) site.example, a @ site.example, and addresses cut at a line end
_AT = r"(?:\s?[@\uff20]\s?|\s?[(\[]\s?at\s?[)\]]\s?)"
_DOT = r"(?:\.|\.\s(?=[a-z])|\s?[(\[]\s?dot\s?[)\]]\s?)"
EMAIL = re.compile(r"(?:\{[^{}@\uff20]{1,300}\}|[^\s@\uff20<>()\[\],;:{}\uff1a\uff1b\uff0c\u3002\uff08\uff09\u3001]+)" + _AT + r"(?:[\w-]+(?:-\s[\w-]+)?" + _DOT + r")+[\w-]*[^\W\d_](?![\w@])")
SHORTEST = 10  # identifiers are not taken out when fewer letters would remain
# identifiers are plain ASCII, so a Chinese full stop or the next word ends them
_DOI = re.compile(r"10\.[0-9]{4,9}/[!-~]+")
_DOI_WITH_PREFIX = re.compile(r"(?:(?:https?://)?(?:www\.|dx\.)?doi\.org/|doi\s*:?\s*)?10\.[0-9]{4,9}/[!-~]+", re.I)
_URL = re.compile(r"(?:https?://|www\.)[!-~]+", re.I)
_DOI_SITE = re.compile(r"^(?:dx\.)?doi\.org/", re.I)
_LABEL = re.compile(r"^\s*(?:\[[^\]]{1,40}\]|［[^］]{1,40}］|【[^】]{1,40}】|\(?\d{1,4}[a-z]?[.)\]]|\d{1,4}(?=\s+\D)|\([a-z]{1,2}\)|[a-z]\))\s*")


@lru_cache(maxsize=None)
def letters(text):
    """Small letters and digits only; accents, spaces, hyphens and punctuation dropped."""
    kept, base = [], ""
    for c in unicodedata.normalize("NFKD", unicodedata.normalize("NFKD", text).casefold()):
        kind = unicodedata.category(c)[0]
        if kind in "LN":
            base = c
            kept.append(c)
        elif kind == "M" and _is_letter_sign(c, base):
            kept.append(c)
    return "".join(kept)


@lru_cache(maxsize=None)
def _is_letter_sign(sign, base):
    """Accents over Latin and Greek letters are dropped. Elsewhere such signs make another letter: и/й, か/が, क/की."""
    if not base:
        return False
    script = unicodedata.name(base, "").split(" ")[0]
    if script == "CYRILLIC":  # print gives ё or е, and stress accents only in dictionaries
        return not (sign in "\u0300\u0301" or sign == "\u0308" and base == "\u0435")
    if script in ("ARABIC", "HEBREW"):  # vowel points are mostly left out in print
        return sign in "\u0653\u0654\u0655"
    return script not in ("LATIN", "GREEK", "DIGIT")


def number(text):
    """A printed number or label. As letters(), but 1.12 is not 11.2."""
    return ".".join(letters(x) for x in re.split(r"(?<=[0-9])[^\w]+(?=[0-9])", text))


def label_of(text):
    """The label printed in front of an entry, if there is one."""
    found = _LABEL.match(text)
    return found.group(0) if found else ""


def stands_in(identifier, text):
    """True if a printed DOI or address, in its compared form, stands whole in the text."""
    return bool(re.search(r"(?<![A-Za-z0-9])" + re.escape(identifier) + r"(?=[/.,;:'\")\]}>]*(?:$|[^!-~]))", text, re.I))


def _trim(found):
    """Drop punctuation that belongs to the sentence, not to the identifier."""
    while found:
        last = found[-1]
        if last in ".,;:'\"’”»>。．，、；：" or (last in ")]}" and found.count("([{"[")]}".index(last)]) < found.count(last)):
            found = found[:-1]
        else:
            break
    return found


def doi(text):
    """One DOI in its compared form."""
    return _trim(re.sub(r"^\s*(?:(?:https?://)?(?:www\.|dx\.)?doi\.org/\s*|doi\s*:?\s*)+", "", text, flags=re.I).strip()).lower()


def dois(text):
    return [_trim(x).lower() for x in _DOI.findall(text)]


def url(text):
    """One address in its compared form."""
    text = re.sub(r"^\s*(?:https?://)?(?:www\.)?", "", text, flags=re.I)
    return _trim(text.strip()).rstrip("/").lower()


def urls(text):
    found = (url(x) for x in _URL.findall(text))
    return [x for x in found if not _DOI_SITE.match(x)]


@lru_cache(maxsize=None)
def body(text):
    """Letters of a text without its identifiers."""
    short = letters(_URL.sub(" ", _DOI_WITH_PREFIX.sub(" ", text)))
    return short if len(short) >= SHORTEST else letters(text)


def without(text, identifiers):
    """Letters of a text without known identifiers, even if spaces or line ends cut them. None if none is there."""
    whole = short = letters(text)
    for known in sorted({letters(x) for x in identifiers}, key=lambda x: (-len(x), x)):
        if known:
            short = re.sub("(?:https?)?(?:www|dxdoiorg|doiorg|doi)?" + re.escape(known), "", short)
    if short == whole or len(short) < SHORTEST:
        return None
    return short


def true_form(text, identifiers):
    return without(text, identifiers) or body(text)


def shown_forms(text, identifiers, label=None):
    """All fair readings of a program's text: with or without a label, identifiers taken out."""
    texts = {text, _LABEL.sub("", text, count=1)}
    if label:
        texts.add(re.sub(r"^\W*" + re.escape(label) + r"\W+", "", text, count=1))
    forms = set()
    for t in texts:
        forms.add(body(t))
        forms.add(without(t, identifiers))
    return tuple(sorted(f for f in forms if f))


def _masks(pattern):
    masks = {}
    for i, c in enumerate(pattern):
        masks[c] = masks.get(c, 0) | (1 << i)
    return masks


@lru_cache(maxsize=None)
def _bits(pattern, text, inside):
    """Edit distance with G. Myers' bit-vector method (J. ACM 46, 1999), global form after H. Hyyrö."""
    if not pattern:
        return 0 if inside else len(text)
    masks, m = _masks(pattern), len(pattern)
    full, top = (1 << m) - 1, 1 << (m - 1)
    plus, minus, score = full, 0, m
    best = score
    for c in text:
        eq = masks.get(c, 0)
        xv = eq | minus
        xh = (((eq & plus) + plus) ^ plus) | eq
        hp = (minus | ~(xh | plus)) & full
        hm = plus & xh
        if hp & top:
            score += 1
        elif hm & top:
            score -= 1
        hp = (hp << 1) | (0 if inside else 1)
        hm <<= 1
        plus = (hm | ~(xv | hp)) & full
        minus = hp & xv & full
        best = min(best, score)
    return best if inside else score


def distance(a, b):
    """Letters to insert, delete or change to make a from b."""
    return _bits(a, b, False) if len(a) <= len(b) else _bits(b, a, False)


def distance_inside(a, b):
    """The same, between a and the piece of b that fits it best."""
    return _bits(a, b, True)


def similarity(a, b):
    """0 to 1000000; whole numbers, so that every computer gives the same result."""
    longest = max(len(a), len(b))
    if not longest:
        return 0
    if min(len(a), len(b)) * 2 < longest:
        return 0  # below 0.5 whatever the letters are
    return (longest - distance(a, b)) * 1000000 // longest


def part_of(a, b, least=8):
    """True if at least 80 % of a, which has some length, stands in one piece of b."""
    return len(a) >= least and distance_inside(a, b) * 5 <= len(a)


def same_numbers(piece, whole):
    """A short text such as "J. Fluid Mech. 96, 1" is like many others: at least half of its numbers must stand in the whole."""
    numbers = re.findall(r"\d+", piece)
    there = set(re.findall(r"\d+", whole))
    return len(numbers) < 2 or len(letters(piece)) >= 60 or 2 * sum(n in there for n in numbers) >= len(numbers)
