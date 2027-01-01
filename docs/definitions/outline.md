# Outline

**Edition 1:** scored on the structure papers.

The outline is the list of the **printed headings that open a part of the document**, in reading order, with their level and page.

| On the page | Item? |
|---|---|
| Numbered or unnumbered heading on its own line | required |
| Abstract, Introduction, References, Appendix, Acknowledgements, if printed as headings | required |
| Small headings inside a structured abstract ("Background", "Methods"); "Highlights" as a heading | optional |
| "Keywords", on a line of its own or in front of the words, with or without a colon, in any language | optional; the words themselves are no part of it |
| Heading in the margin | required |
| Run-in heading: `Film drainage. The film becomes ...` | optional |
| "Data availability", "Author contributions" and the like, when on their own line | required; when run in, optional |
| Title of the paper | optional; written down for every paper, so that a program which lists it is not called wrong |
| "Theorem 2", "Proof", "Example 3", "Algorithm 1" | none, unless the document's own contents list has it |
| Label above the title: "Research article", "Open access" | none |
| Page header or footer, even if it repeats a heading | none |
| Title in a contents list | none (the heading itself is the item) |
| Caption, table column title | none |
| Box or side note with its own title | optional |

## Title

As printed, joined if it runs over several lines. The number is kept apart as the *label* ("2.1", "IV", "Appendix A", "Chapter 3"). If chapter number and chapter title are on two lines, they are one heading. An author line under a chapter title is not part of it.

> `3`
> `Drops that never`
> `touch the wall`
> `M. Vale and K. Orlo`
>
> One item: label *3*, title *Drops that never touch the wall*.

## Level

Level 1 is the highest printed level: the chapters of a book, the sections of an article. The level comes from, in this order:

1. the numbering ("2.1" is one below "2");
2. the document's own contents list;
3. the print: size, weight, capitals, position.

A part that is not numbered (References, Acknowledgements) has the level of the headings printed like it.

**The paper's title is not level 1.** If a program puts everything under a single top entry made of the paper's title, that entry is taken away before levels are compared.

## Parent

The nearest heading above it with a higher level.

## Page

The page of the PDF file where the heading starts.

## What is counted

- **Found:** the title is similar enough (0.80). Repeated titles ("Summary" in each chapter) are told apart by their page.
- Of the headings found: **page** right, **level** right, **parent** right. The page must be exact.

| Error | Cost |
|---|---|
| Heading not given | 1 missed; its sub-headings are not counted as having a wrong parent |
| Sentence, header or caption given as a heading | 1 wrong |
| Heading of two lines given as two | usually 1 missed and 2 wrong; if one piece has 80 % of it, 1 wrong |
| Everything on level 1 | found, but level and parent wrong |

## Two copies of the PDF

Many PDFs carry bookmarks made by the publisher. A program may simply copy them. So there are two figures: with the PDF **as published** ("as users see it") and with a copy without bookmarks ("from the page alone").

## Cannot tell

The level when only the print could tell and it does not; a line that may be a heading or the first words of a paragraph.
