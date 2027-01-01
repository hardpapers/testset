# Links from the text to figures, tables and other parts

**Edition 1:** links to figures, schemes, plates, boxes and tables are scored on the structure papers. Links to equations and sections too, on rows of their own, once such answers are validated. The mark of a note is judged with the [note](notes.md).

A **link** is a place in the text that names a numbered part **of the same document**.

| On the page | Points to |
|---|---|
| `Fig. 3`, `figure 3`, `(fig 3)` | figure 3 |
| `Fig. 3a`, `Fig. 3(a,b)` | figure 3, once |
| `Figs. 2 and 3` | 2 and 3 |
| `Tables 1–3` | 1, 2 and 3 |
| `Scheme 1` | scheme 1, which is not figure 1. The same for a plate, a box, an algorithm |
| `Fig. 3 of Vale (1998)`, `their Fig. 3` | **nothing**: a figure of another work |
| `Fig. S2`, when the supplement is not in the file | nothing |
| `the figure above`, `this figure`, `the velocity plot`, `in this section`, `path 2` of a scheme: named without its number | that figure, section or scheme, optional |
| `entry 4`, `entries 2–3`: a row of a table, named without the number of the table | that table, optional. `Table 1, entries 2–7` is a link to table 1 like any other |
| `Eq. (4)`, `(4)` after "from" | equation 4 |
| `Section 2.1`, `see Methods` | that heading; "see Methods" is optional |
| a note mark | the note; if the note holds a full reference, it is a [citation](citations.md) instead |

- The words "Figure 3" at the start of the caption itself are not a link.
- "The equations are as follows" in front of an equation is not a link: it names nothing.
- An entry in a list of figures or in the contents is not a link.
- A link belongs to the page where it starts.
- A program may name the target by kind and number ("figure 3", "scheme 1") even if it does not read captions. The kind is what the paper calls it: where the text says "Scheme 1", a link to figure 1 is wrong, and a link to a figure 1 that the paper does not have leaves the link missing. If the number exists in several chapters, the nearest one is meant.
- An equation or a section is named by its number: `{"kind":"section","label":"2.1"}`; a section without a number by its title.
- It is counted like a [citation](citations.md): each pair (place, target). Borders do not matter.

`nothing` is written down as an item without a target, with the `kind` of thing that the words name (an equation, a figure), so that a program which links "Fig. 3 of Vale (1998)" to the paper's own figure 3 is counted wrong.

**Web addresses** outside the reference list are not items in edition 1.

## Cannot tell

"Fig. 3" where it is not clear whether this paper or the cited one is meant: optional.
