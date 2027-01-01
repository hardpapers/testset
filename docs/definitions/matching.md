# Matching a reference to the library

**Edition 1:** scored on all papers.

The question: **which record of this library is the cited work, or is it not there?** Saying nothing is the right answer when the work is absent.

There are two libraries, A and B. A work that is in one is not in the other, so the same reference is once "present" and once "absent". The paper is the same.

## Which record is right

Compare the *work described on the page* with the record. Small differences do not matter: initials or full names, capitals, "J. Inv. Fluids" for "Journal of Invented Fluids", a missing page, a typing error on either side.

| The record is | Relation |
|---|---|
| the same work in the same version | `same` |
| a second record of the same work | `same`; either one, or both, is right |
| the same work in another version: preprint and article, conference paper and later article, thesis and the book made from it, another edition, a translation | `version` |
| the book of a cited chapter, or a chapter of a cited book | `book` |
| an erratum, a comment, a reply or a review **about** the work | none: another work |
| the next paper of the same series ("I. Theory", "II. Tests") | none: another work |
| the same title for another year of a yearly report | none: another work |

## Which version is cited

The version printed in the entry. "arXiv:…" alone: the preprint. Journal, volume and page: the article. **Both printed**: both are `same`.

Edition: "3rd ed." printed and the record says 2nd: `version`. No edition printed but a year: the edition of that year. Neither: any edition is `same`.

A web page, law or data set that was looked at in another year is `same`, unless the entry names a version.

> Entry: `Dane P. Films and threads, 2nd ed. Invented Press, 1994.`
> Record 1: *Films and threads*, Invented Press, 1987 → `version`
> Record 2: *Films and threads*, 2nd edition, 1994 → `same`
> Record 3: Dane P., "Threads", in *Films and threads*, 1994 → `book`

## Counted twice, always

Users disagree about whether the preprint is good enough. So two figures are printed:

- **Exact work:** only `same` is right. A mark on a `version` or `book` record is a wrong mark.
- **Any version, or the book:** `same`, `version` and `book` are right. If only such a record is in the library, the work counts as present.

For both, the card says how many of the marks on another version or on a book were **not labelled as such** to the user.

## How a mark is judged

| | Program marks | Program is silent |
|---|---|---|
| **Work present** | right record: *right*; other record: *wrong record* | *missed* |
| **Work absent** | *false mark* | *rightly silent* |

- **All marks on one entry are taken together**, whatever their order: a right and a wrong record on one entry is a wrong record. The same right record twice, or two records of the same work, is right.
- Works under one number are judged one by one. If the program gives the note whole, each record goes to the work it belongs to; a record that belongs to none of them is charged to one work of the note, first to one that was not found.
- A mark on text that is no reference is wrong and has its own line.
- If a program gives an entry twice, marks on either copy are marks on that entry. The right record on a second *piece* of a cut entry is neither right nor wrong.
- Silence on an entry that the program **did not read** is no merit: an absent work whose entry is missing leaves the count. The same holds for a paper that crashed or came out empty.
- A mark given by its printed number needs the page too if the paper has several lists.

**A right mark on a badly read text.** If the program's text fits no entry, the record decides: the mark is right if the record is the right one for some entry that has no mark yet, **and** the text still carries something of that entry: its DOI, its title, 20 letters and digits in a row, or two of these: first author, year, journal, volume with first page. Otherwise it is wrong.

## Damaged records

Records of the right work with an empty or malformed DOI or with missing fields are `same`. They have their own line on the card. A record that mixes two works (title of one, DOI of the other) is not used: silence is defensible there.

## Cannot tell

If the page and the record do not decide, even after a look at both works, the case is optional and leaves the score.

## Who may answer

A look-alike case needs at least one person who works on no tested program. Look at the page and at the records offered; do not run a program that could be tested.
