# Captions of figures and tables

**Edition 1:** figures and tables are scored on the structure papers. Schemes, boxes, algorithms and others have a place in the format.

A **caption** is the text printed with a figure or table that names it.

## Parts

| Part | Rule |
|---|---|
| kind | `figure`, `table`, or `scheme`, `plate`, `box`, `algorithm`, `video`, `other`. "Photo 2", "Map 1", "Chart 4" are `figure` if the paper counts them with its figures, otherwise `other`. |
| label | the printed number alone: `3`, `S2`, `IV`, `2.14`. `Fig. 3.` → `3`. The name of a series belongs to it: `Extended Data Fig. 1` → `Extended Data 1`. No number: absent, and absent is then the right answer. |
| page | page of the PDF file where the caption starts |
| text | from the label to the end of the caption, credit line included ("Photo: M. Vale, CC BY.") |

> `FIG. 3. (Color online) Drops on warm glass. (a) At rest. (b) Moving. Reprinted from Ref. 12.`
>
> One item: figure, *3*, whole text. The panels (a) and (b) are not items of their own.

## Decisions

- **Figure and caption on two pages:** the page of the caption counts.
- **"Figure 3 (continued)":** optional.
- **Caption in two languages:** one item; either language or both is accepted.
- **Notes under a table** ("* p < 0.05") are not part of the caption. The title of a table is its caption wherever it stands, above or below; so is a sentence that follows the title directly.
- **A raised note mark** in a caption is kept in its text, as printed and not raised: "Table 1 Reaction optimization" with a raised a is written `Table 1 Reaction optimizationa`. A program that leaves it out loses nothing: one letter does not bring the likeness under 0.80.
- **Text inside the figure** is not part of the caption.
- **Several figures with one common caption** ("Figs. 3 and 4"): one item for each number, each with the whole text.
- **Graphical abstract without a caption:** no item.
- **List of figures** in a book: not captions.

## What is counted

A caption is *found* if kind and label agree on the same page, or if the text is similar enough (0.80). Then three things are looked at one by one: **kind and label**, **page**, **text**. The main figure is captions with **all three right**.

| Error | Cost |
|---|---|
| Caption not given | 1 missed |
| Text cut after the first sentence | found, text wrong, so not all right |
| A sentence "Figure 3 shows that ..." given as a caption | 1 wrong |

## Cannot tell

Whether a credit line or a neighbouring paragraph belongs to the caption.
