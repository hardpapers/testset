# References

**Edition 1:** find, cut, printed DOI and address are scored on all papers. Fields are scored on every paper where they are validated.

## What is a reference

A **reference** is one entry that describes a cited work so that a reader can look for it: in a list at the end, at the end of a chapter, under "Further reading", or in a footnote or endnote.

**One printed entry is one item**, even if it runs over two columns or two pages.

| On the page | Item? |
|---|---|
| An entry of the reference list | required |
| An entry of a second list (methods, supplement, further reading, a chapter) | required |
| A full description of a work inside a footnote or endnote | required; one item for each note, with *parts* if it holds several works |
| A full description of a work inside the running text, not in a note | optional |
| A web page, software, data set, law, court case, report, archival document ("Invented National Archives, box 12"), personal communication **in the list or in a note** | required |
| An entry that only says where the data of the paper are ("Invented Data Centre 1234567 contains the crystal data for this paper.") | required: it is a data set in the list |
| A comment inside the list without a work ("[9] Values at 20 °C.") | optional |
| "Ibid.", "op. cit.", "Smith, cited above, note 4" | optional (a short form, see below) |
| "(Smith, 2004)" in the running text | not a reference: a [citation](citations.md) |
| "How to cite this article", the paper's own DOI in a footer | none |
| "Reprinted from ..." under a figure | none |
| Works of a "selected publications" or author's biography box | none |

## Where an entry starts and ends

- **Starts** at its first author, institution or title. The printed number or label ("[17]", "17.", "[Smi04]") is kept apart as the *label*.
- **Ends** at the last thing printed about that work: pages, DOI, address, "accessed 3 May 2021", and a remark that belongs to it ("in Russian", "PubMed", "Reviewed by ...").
- Text that comes between the two halves of an entry (page header, footer, figure, article text) is **left out**.
- A word cut by a line end is written whole. Since spaces and hyphens are ignored when texts are compared, either form is accepted.

> Bottom of page 8: `[17] Aldenham R, Voss T. Slow drops on warm`
> Top of page 9: `J. Invented Fluids 12 (2011)  9` *(header)*, then `glass. J. Invented Fluids 2009;3:5–9.`
>
> One item: *Aldenham R, Voss T. Slow drops on warm glass. J. Invented Fluids 2009;3:5–9.* Label: 17. Pages 8 and 9.

## Several works under one number

> `[4] (a) K. Orlo, Inv. Chem. 2001, 7, 11; (b) K. Orlo, P. Dane, Inv. Chem. 2003, 9, 40.`

One item with two **parts**, (a) and (b). A program may give it **whole**, or **fully separated** into its parts: both are right. If it gives only some of the parts, the item is missed, and the parts it did give are set aside.

The same rule holds for a numbered **note** with several works: one note is one item.

> `7 See Vale, Rivers and Their Owners (Invented University Press 1998) 12; but cf Orlo, Rain and Law (Invented Press 2001) 45.`
>
> One item, label 7, with two parts. The whole note is right; so are the two works alone.

In a note,

- **words that lead to a work** ("See", "but cf", "For a fuller account,") are not part of it;
- **the place cited** ("12", "at 45", "§ 3") is part of it;
- **a remark around the works** belongs to the note, not to a work. If the note holds more than its works, the text without the other words is written as a second accepted text;
- **parallel reports of one court case** ("[1911] 2 Inv LR 55, 17 Inv Cas 3") are one work.

## One work printed in two languages

> `[5] VALE M. Slow drops on warm glass[J]. Invented Fluids, 2009, 3(1): 5-9 (瓦莱. 暖玻璃上的慢液滴[J]. 虚构流体, 2009, 3(1): 5-9)`

One number, one work, described twice: **one item**. Its text is the whole entry; each language alone is written as a further accepted text. This holds for any two languages.

| The program gives | |
|---|---|
| the whole entry | right |
| one of the two languages alone | right |
| both, as two references | one right, the other wrong ("given twice"), like any entry given twice |

## Repeated authors

> `Vale, M. (1998). First title. ...`
> `——— (2001). Second title. ...`

The second item is written as printed, with the dash. The text with the author's name in place of the dash is accepted too (write it as a second accepted text).

## Short forms

"Ibid.", "ders.", "a. a. O.", "Smith (n 4) 12" describe no work by themselves. The same holds for a shortened title ("Vale, Rivers, 45"). A description is **full** if it has the title and at least one of: year, publisher, journal or report. Without a printed title (as in physics and chemistry), journal or report with volume or page is enough. They are optional items in edition 1. The format can say which full reference they stand for (`stands_for`).

## Printed DOI and address

They are scored **apart**, so that a broken one does not hide behind a good text.

- The DOI is right if it is the printed one, letter for letter, without "doi:" or "https://doi.org/", in small or capital letters.
- A DOI printed over two lines is one DOI: join the halves. If it cannot be seen whether a hyphen at the line end belongs to it, test which form exists and note that you did; otherwise leave it out of the DOI count (`doi_doubt`).
- If the printed DOI obviously belongs to another entry, write it where it is printed and set `doi_doubt`: it is left out of the DOI count.
- Do not add a DOI that is not printed.
- A program may give the DOI apart from the text, or leave it in the text. In the text it ends at the first space or sign that is not plain ASCII (a Chinese full stop, for example).
- Several printed DOIs or addresses in one entry are counted one by one.
- An address is right if it is the printed one, apart from "http://", "https://", "www." and a final "/" or full stop.

## Printed number

The number or label in front of an entry ("17", "[Smi04]") is scored **apart**, on the entries that were read. A wrong number sends every citation of it to the wrong entry, also if the text of the entry is right.

- It is right if it is the printed one, without brackets and full stop: "[17]", "17." and "17" are the same.
- It never changes whether the reference itself is right.
- A program gives it as `label`, or leaves it in front of the text.
- An entry given in its parts: each part may have the number alone or with its letter ("4", "4b").
- A list printed without numbers is not counted, whatever the program gives.
- A program that gives no numbers at all has "nothing in the output" in this row. If it gives some, each one left out is missed.

## Fields

Authors as printed, in order; year with its letter ("2004a"); title; container (journal, book, conference); volume; issue; first and last page or article number; publisher; type of work.

- Only what is printed. No title printed: the field is absent, which is an answer.
- "I. Theory", "Part 2" and a question inside the title belong to the title.
- An institution is one author.
- "et al." is kept as `more_authors: true`.
- They stand in an item of their own (`fields`), so that they can be checked by other people and at another time than the entry.

Only entries that the program **read** are looked at; the others are missed as entries already. Each field counts by itself:

| Field | Right if |
|---|---|
| authors | one by one: same family name, and the initials given are among the printed ones, beginning with the first; order does not matter |
| title, container, publisher | similarity 0.80 or more. "J Fluid Mech" and "Journal of Fluid Mechanics" are **not** the same: write what is printed |
| year | the same; the letter of "2004a" may be left out |
| volume, issue, first page | the same number or text |
| last page | the same; 501–9 and 501–509 are the same |

A field given but not the printed one is missed and wrong. A field given but not printed is wrong. The type of work is not scored.

## Same reference, same work

**The same printed entry given twice** by a program: one is right, the second is wrong ("repeated").

**The same work printed in two lists** (two chapters): two items, told apart by the page.

Whether two texts describe the **same work** (versions, editions, a chapter and its book) matters only for the library: see [matching](matching.md).

## Cannot tell

Use it when the page does not show where one entry ends and the next begins, when you cannot say whether a remark is an entry, or when the print cannot be read.

## What each error costs

| Error | References | DOI |
|---|---|---|
| Entry not given | 1 missed | not counted again |
| Entry cut into two halves | 1 missed, 2 wrong | - |
| Two entries glued together | 2 missed, 1 wrong | - |
| One entry too many | 1 wrong | - |
| Broken DOI | nothing | 1 wrong |
| Wrong or missing number | nothing; 1 missed in the row of the numbers | - |

If one piece still has 80 % of the entry, that piece is right and only the other is wrong. The same holds for two glued entries of very unequal length.
