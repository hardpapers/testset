# Rules for every kind

Draft 1. Every example in these pages is invented: no such paper, author or DOI exists.

## The page wins

The right answer is what a careful reader sees **printed on the page**. If the publisher's file, the bookmarks of the PDF or a database say something else, the page wins. A misprint stays a misprint: write what is printed.

**Exception, scans.** Where the page is a picture with a text layer behind it, both the printed words and the text of that layer are accepted.

## An item

Each reference, heading, caption and so on is one **item**. An item has:

| Part | Meaning |
|---|---|
| identifier | `p012-ref-0017`: paper 12, reference, serial number 17. Given once, never reused, never renumbered. A reference found later gets the next free number, even if it is printed in the middle. |
| revision | 1, then one more each time the content is corrected |
| page | the page **of the PDF file**, counting from 1; not the printed number |
| verdict | `required`, `optional` or `none` (below) |
| status | `draft`, `confirmed`, `validated` or `disputed` (below) |

## Verdict: is it one or not?

- **required**: a program should give it.
- **optional**: careful readers cannot settle it. A program that gives it is neither right nor wrong; a program that leaves it out has missed nothing. This is how **"cannot tell"** is recorded.
- **none**: it looks like one, but it is not. Example: the box "How to cite this article" is not an entry of the reference list. A program that gives it is wrong.
  - With a page it speaks of that page only; without one (allowed for this verdict alone) of the whole paper: "the name of the journal is no heading, wherever it stands".
  - What is really there comes first: real items are judged as if the look-alike did not exist, and it gets what is left. It takes a thing from a real item only if the thing is more like it (without a page: and does not stand on the real item's page), or is as like and stands on its very page while the real item is elsewhere.
  - Nothing can point to it. On a citation or a link it says: there must be no link here.

"Cannot tell" is a good answer. Use it when the page itself does not decide, not when you are tired or have not looked.

## Status: how far has it been checked?

| Status | When |
|---|---|
| `draft` | nobody has checked it yet |
| `confirmed` | one person agrees |
| `validated` | at least two people agree, more than disagree, and they answered without seeing each other's answer |
| `disputed` | somebody disagrees and it is not settled |
| `as-read` | nobody has checked it: it only says what a program gave on one day. Only for development cases (see [groups](../format.md#groups-of-papers)); never in a score |

- **People who work on the same listed tool count as one person.** Nobody is asked: it follows from the GitHub account that sent the answers and the people named with a tool in `data/tools.json`. Anybody else counts as working on no tool.
- An answer that was given as a [case](../format.md#answers) needs two people who do not work on the giver's program; the giver's own vote does not count.
- A look-alike case of the library (see [matching](matching.md)) needs at least one person who works on no tested program.
- A dispute is settled by a further person, who may see the earlier answers. **After a dispute an answer counts only if somebody who works on no listed tool agrees with it.**
- "Cannot tell" is a vote for `optional`.
- When the content is corrected, the person who corrected it has voted for the new content. Votes for the old content count against it until those people look again.

**Only validated items count in a score.** What a program gives for an item that is not validated yet is set aside: neither right nor wrong.

## Nothing left out?

"Is this reference right?" cannot reveal a reference that nobody listed. So each paper has, for each kind, one more item: **"the list is complete"**, checked like the others. Until it is validated, extra things given by a program are set aside, because they may be real.

## Comparing texts

Before two texts are compared, both are cleaned in the same way:

1. compatibility forms are unified (Unicode NFKD, so "ﬁ" becomes "fi"), accents on Latin and Greek letters are dropped, capitals become small letters. In other scripts such signs make another letter (и and й, か and が, the vowel signs of Hindi or Thai), so they stay; only ё counts as е, and stress marks and the vowel points of Arabic and Hebrew are dropped;
2. DOIs and web addresses are taken out, unless fewer than 10 letters and digits would remain;
3. only letters and digits are kept: spaces, line ends, hyphens and punctuation do not matter.

**Similarity** = 1 − (number of letters to insert, delete or change) ÷ (length of the longer text). The main figure uses 0.80; 0.70 and 0.90 are printed beside it.

A number printed before an entry or a heading ("[17]", "2.1") may be given or left out.

When two *numbers or labels* are compared, a sign between two digits stays: figure 1.12 is not figure 11.2.

**A thing given by a program can only stand for the answer it is most like.** So an entry given twice does not take the place of a similar entry that was missed. Two equal texts are told apart by the page, then by the printed number: a program should give the page.

## One error is counted once

If a program did not read reference 17, links to reference 17 are not counted as missed too. They are shown on their own line, "target not read".

## Which kinds are scored

| Kind | Edition 1 |
|---|---|
| [References](references.md): find, cut, printed DOI and address | scored, all papers |
| [Matching](matching.md) to the library | scored, all papers |
| [Citations in the text](citations.md) | scored, structure papers |
| [Outline](outline.md) | scored, structure papers |
| [Figure and table captions](captions.md) | scored, structure papers |
| [Links to figures and tables](links.md) | scored, structure papers |
| [Page labels](page-labels.md) | scored, structure papers |
| Fields of a reference ([references](references.md)) | scored where validated |
| [Links to equations and sections](links.md) | scored where validated, structure papers |
| [Numbered equations](equations.md): number, page, place | scored where validated |
| [Notes](notes.md) and their marks | scored where validated |
| [Title, authors, DOI](metadata.md) of the paper itself | scored where validated |
| [Affiliations](affiliations.md): found, text, joined to the authors, parts | scored where validated |
| [Figures](figures.md): place and number | scored where validated |
| [Tables](tables.md): place, cells | scored where validated |

"Structure papers" are the 30 papers (10 of each level) for which the structure is checked. "Scored where validated" means: the rules and the scoring are ready, and the readers' time goes to references first. As long as no answer of a kind is validated in a group of papers, its rows on the card say **"no validated items yet"**. They are never left out and never a zero.

What is written down but not scored: formulas themselves, unnumbered equations, notes of tables, notes about authors, other metadata, captions of schemes and boxes.
