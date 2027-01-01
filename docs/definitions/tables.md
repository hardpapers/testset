# Tables: place, rows and cells

**Edition 1:** tables and their cells are scored, on every paper where such answers are validated. Until a group of papers has one, the card says "no validated items yet". The [caption](captions.md) of a table is scored by itself.

An item is one printed table, joined to its caption. It has a **place** on the page and holds **rows** of **cells**. These are two questions: where the table is, and what it says. Each can be confirmed alone: until somebody has voted on the place, it is a draft, also if the cells are confirmed. And a program can do the first without the second (`table_cells`: `no such feature`).

**The frame** holds all rows and columns with the head of the table, but not its caption and not the notes under it. A table that goes on on the next page has one frame on each page.

| Part of a cell | Rule |
|---|---|
| text | as printed, a raised note mark included ("9" with a raised c is `9c`); an empty cell is an empty text, not a missing cell |
| header | `true` for a cell that names a row or column |
| colspan, rowspan | how many columns or rows it covers; 1 if not said |

- A row of units ("mm", "%") is a header row.
- A line that names a group of rows and covers the whole width is one cell with `colspan`.
- Notes under the table are [notes](notes.md) with `where: table`.
- A table over two pages is one item; the repeated header is written once.
- A table printed as a picture is an item with `picture: true`; the cells may be left out.
- **Place right:** the frame of the program and the one of the answer share at least half, counted as for [figures](figures.md#what-is-right). Only where both give a frame.
- A layout grid without data (a form, a figure made of boxes) is not a table.

- **All rows have the same length.** An empty cell is written as an empty text; the check refuses a table with a gap.
- **"The list is complete"** means: no printed table is missing.

## What is right

**A table is found** if it stands on the same page and has the same number, or shares cells with the answer.

**Cells** are compared inside the tables that were found, by their **neighbours**: for each cell, the next cell to the right and the next one below, empty cells passed over. Each such pair of texts is one thing to get right. Comparing neighbours is a known way to judge tables: it goes back to M. Göbel and others (2012) and was used in the ICDAR 2013 table competition, as [a later paper](https://arxiv.org/pdf/1908.04729) describes it (search result read 30 December 2026; the 2012 paper itself was not read, so our rule for empty cells is our own). Its merits:

- one missing row costs that row, not everything below it;
- two columns run together cost those columns;
- no rule is needed about where rows are counted from.

In a cell **signs count**: −1.2 is not 1.2. Only spaces, capitals and the kinds of dash make no difference. Whether a cell is marked as a header is not compared.

| Error | Costs |
|---|---|
| Table not given | 1 table missed; its cells are not counted again |
| One wrong number in a table | the pairs of that cell: missed and wrong, two to four each |
| Drawing or form given as a table | 1 wrong |

**Cannot tell:** whether a gap is an empty cell or a merged one.
