# Citations in the text, and what they point to

**Edition 1:** scored on the structure papers.

A **citation** is a place in the text, a caption, a table or a note that sends the reader to one or more entries of the reference list.

| On the page | Points to |
|---|---|
| `[3]`, `(3)`, `text³` | entry 3 |
| `[2-5]`, `2–5` | entries 2, 3, 4 **and** 5 |
| `[2, 7-9]` | 2, 7, 8, 9 |
| `(Vale 1998; Orlo and Dane 2003)` | both entries |
| `Vale (1998, 2001a,b)` | three entries |
| `Vale et al.` without a year, clearly naming an entry | that entry, optional |
| `[4a]` where entry 4 has parts (a) and (b) | entry 4 |
| `[2, Chap. 3]` | entry 2 |
| `[12]` where the list ends at 11 | nothing |
| a note mark, if the note holds a full reference | the reference in that note |
| a note mark, if the note holds only a remark or a short form | nothing here: it is a [link](links.md) to a note |
| `(Vale 1999)` where the list has only 1998 | optional: a misprint on the page |
| `Vale and Orlo [14]` where entry 14 is by others and Vale and Orlo are entry 13 | entry 14 **or** entry 13: the page contradicts itself, and both can be defended from it. One of them is asked for; giving both costs nothing. A note says so (`instead` in the file) |
| `see also ref. [3a]` inside an entry of the list or inside a note | entry 3, required like any other |
| `ref. [7]` printed inside a drawing | entry 7, optional: many programs do not read the words of a picture |
| the number of a data set (`Invented Data Centre 1234567`) inside a drawing, where the list has an entry for it | that entry, optional |

## Where a citation starts and ends

From the first to the last sign of the group: `[2-5]` is one citation with four targets. `[2]–[5]` is also one. Two brackets with words between them are two.

**The exact borders do not matter for the score.** What counts is each pair *(citation, entry)*. If a program gives `[2-5]` as two pieces that together point to 2, 3, 4 and 5, it loses nothing.

A citation belongs to the page where it starts.

## Not a citation

- A number that means something else: `x²`, `10⁻³`, an equation number `(3)`, a year in brackets.
- The entry number printed in the list itself.
- "Ibid." and other short forms in notes: see [references](references.md).
- A link from the entry back to the text.

## Same number, several lists

If each chapter has its own list, `[3]` in chapter 2 points to entry 3 of the list of chapter 2.

## How it is counted

For each page and each entry: how many citations point to it on the page, and how many the program gives. Citations with the same printed words are compared first, together; the rest by page and entry only. One link with four targets or four links with one target are the same.

| | Cost |
|---|---|
| `[2-5]` given as 2 and 5 only | 2 right, 2 missed |
| `(Vale 2001a)` sent to 2001b | 1 missed, 1 wrong |
| `x²` sent to entry 2 | 1 wrong |
| Citation of an entry the program did not read | shown apart, "target not read" |
| `[2]` sent to entry 2 and also to an invented entry | 1 right, 1 wrong. If a target of the place was not read, or `[2]` goes to the invented entry only, the second is set aside: that has its fault already |

## Cannot tell

Two entries fit "Vale 1998" and nothing on the page decides: optional.
