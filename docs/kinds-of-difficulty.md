# Kinds of difficulty, and how they are looked for

Draft 1, 30 December 2026. Written, with the detectors, **before any reading program ran on a candidate**. A paper is chosen because its page shows a kind, never because a program fails on it.

A script, not part of this preview, looks for these kinds with poppler's `pdftotext`, `pdfinfo`, `pdfimages` and `pdftohtml`. It only says "this page *seems* to show it" and gives the words it saw. **A person confirms each kind before a paper is chosen for it.** It makes no reference list and is no program to be tested.

## The list of references

| Kind | The page shows |
|---|---|
| `split-entry` | an entry that goes on in the next column or page |
| `list-starts-low` | a list that begins in the lower part of a page, below article text, and goes on in the next column or page |
| `heading-not-english`, `heading-unusual`, `list-without-heading` | Referências, 参考文献; "Notes and references"; no heading at all |
| `several-lists`, `numbers-start-again` | more than one list, for example one a chapter; the numbers begin again at 1 |
| `list-in-two-languages` | one list printed twice, for example "Список литературы" and then "References" |
| `unnumbered-list` | no numbers: only the indent or a gap separates entries |
| `same-author-year` | 2004a, 2004b |
| `dash-for-author` | a dash for "the same author" |
| `several-works-in-one-entry` | (a) ...; (b) ... under one number |
| `no-title` | in at least a quarter of the entries, and in 3 or more, only journal, volume, page |
| `stop-inside-title` | a question mark or "I. Theory" inside a title |
| `year-after-authors-bare`, `year-after-journal` | "Vale, M. 2004 Slow drops"; "J Inv Fluids 2009, 3:5" |
| `broken-doi` | a DOI or an address cut by a line end |
| `own-doi-in-footer` | the paper's own DOI at the edge of a page of the list |
| `report-thesis-web`, `institution-as-author`, `long-author-list` | as named |
| `two-scripts-in-entry` | Latin and another script in one entry |
| `refs-in-notes`, `refs-in-notes-and-list`, `several-works-in-one-note`, `ibid` | references at the foot of the pages |
| `how-to-cite-box` | text that looks like an entry and is none |

## The rest of the paper

| Kind | The page shows |
|---|---|
| `headings-without-numbers`, `heading-of-two-lines`, `run-in-heading` | as named; a run-in heading stands at the start of a paragraph |
| `range-mention` | "[2–5]", "Figs. 2 and 3" |
| `figure-of-another-paper` | "Fig. 3 of Vale (1998)" |
| `numbered-equations` | at least 4 lines that end with (1), (2), (3) ..., one after the other |
| `footnotes` | small print at the foot of at least 3 pages, with marks that go up |
| `scan` | most pages are one picture, or their letters are all of a typeface made for invisible text |
| `script-russian`, `-ukrainian`, `-chinese`, `-japanese`, `-korean`, `-arabic` | the main script of the text |
| `long-document`, `very-short` | 100 entries or more, or 80 pages with several lists; at most 2 pages |

## Authors and affiliations

| Kind | The page shows |
|---|---|
| `aff-marks-numbers`, `-letters`, `-signs` | how the addresses are marked |
| `aff-no-marks` | addresses without marks: one for all, or one under each author |
| `aff-several-marks` | an author with two marks: "Vale 1,2" |
| `aff-in-footnote`, `aff-at-end`, `aff-on-later-page` | where they stand; the last one often means a cover page |
| `aff-joint-unit` | two institutions in one address |
| `aff-collaboration` | 15 marks or more |

Not found by the detector and to be looked for by eye: `aff-marks-not-raised`, `aff-under-each-author` (apart from one address for all), `aff-broken-lines`, a wrong DOI, a heading that only its letter size shows.

## Known faults of the detectors

- They miss more than they invent: a scan without a text layer shows no kind but `scan`.
- `stop-inside-title` also fires at the stop after a title in some styles.
- `aff-no-marks` also takes an address of a hospital in the running text, in old papers without a clear front part.
- The number of entries is a rough count.
- `several-lists` counts headings. It also fires when notes stand beside a list, or when a column of a table is headed "Reference". Of the first 6 open papers it named, 2 were right. Since then repeated page heads are left out, and a list printed in two alphabets has its own kind.
- `heading-of-two-lines` and `run-in-heading` take words of tables, figures and keyword lines for headings: of 53 papers looked at, 34 showed a difficult heading, 18 did not and 1 is unsure.
- `figure-of-another-paper` once joined the end of one column to a caption in the next.
- `several-works-in-one-entry` misses forms such as "[1] a) ...; b) ..." when the letters stand apart.
