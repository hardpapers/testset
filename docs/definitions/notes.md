# Notes

**Edition 1:** footnotes and endnotes, with their mark, are scored, on every paper where such answers are validated. Until a group of papers has one, the card says "no validated items yet". Full references inside notes are scored as [references](references.md) too: one note with several works is one item with parts.

An item is a footnote or an endnote: a text apart from the running text, joined to it by a mark.

| Part | Rule |
|---|---|
| mark | as printed: `3`, `*`, `†`, `a` |
| page | page of the PDF file where the note starts |
| called | page where its mark stands in the running text; the first one, if it stands there several times; absent if there is none |
| text | the whole note without its mark, joined if it runs on to the next page |
| where | `foot`, `end`, `table`, `figure`, `author` |

- **Contact line, present address, "deceased", "These authors contributed equally"**: an item with `where: author`, with `says` and `authors` (see [affiliations](affiliations.md)). Not scored here: a program that gives it as a note is neither right nor wrong. An e-mail address is written `[e-mail]`, a telephone or fax number `[number]`.
- **The address of an author** is an [affiliation](affiliations.md), also at the foot of the page. A program that gives it as a note is neither right nor wrong here, also with several addresses in one note.
- **Notes under a table:** `where: table`, not scored. The same letter in two tables is two items.
- **Notes under or inside a figure or scheme:** `where: figure`, not scored, also if the note stands on the line of the caption. If its mark stands in the drawing, `called` is the page of the drawing.
- **The licence or copyright line** at the foot of a page, without a mark: `where: foot`, optional. Anywhere else on the page it is no note.
- **Numbers that start again** on each page or in each chapter: two items with the same mark, told apart by the page.
- A numbered list of references at the end is not a list of notes. A list "Notes and references" holds both: an entry that describes a work is a reference, a remark is a note, an entry with a remark and a work is both.
- **"The list is complete"** means: every note at the foot of a page or at the end is written down, also those of `where: author` and the notes of tables and figures (`where: table`, `where: figure`): these are not scored, but a program that gives one must not be called wrong.

## What is right

- **Found:** the texts have a similarity of 0.80 or more. The mark may stand in front of the text or not.
- Of the notes found, three things are looked at one by one: the **mark**, the **page**, and the **page where the mark stands in the text**. The last one is the joint between text and note.

| Error | Costs |
|---|---|
| Note not given, or cut at the end of the page | 1 missed (and 1 wrong if the piece given is less than 0.80 like the whole) |
| Wrong mark, or mark joined to another place | the note is found, that line is wrong |
| A line of the text, a page header or a reference list given as notes | 1 wrong each |

**Cannot tell:** a small line at the foot of a page without a mark.
