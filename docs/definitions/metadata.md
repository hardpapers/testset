# Title and other metadata of the paper

**Edition 1:** title, authors and DOI are scored, on every paper where such answers are validated. Until a group of papers has one, the card says "no validated items yet". The other fields have a place in the format.

What is **printed in this file** about the paper itself. Not what a database says.

| Field | Rule |
|---|---|
| title | main title, joined if it runs over several lines, without footnote marks |
| subtitle | if printed as such; `title: subtitle` in one line is accepted as the title |
| other_titles | the title in another language |
| authors | not here: one item for each author, see [authors and affiliations](affiliations.md) |
| doi | the paper's own DOI, if printed anywhere in the file |
| year | year of publication printed; if there are several dates: issue, else published online, else accepted |
| container | journal, book or conference as printed |
| volume, issue, pages | as printed |
| abstract | whole text under "Abstract" or in its place, without the keywords; one for each language |
| keywords | as printed, in order |

- A field that is not printed is absent, and absent is the right answer.
- A preprint of a published article: the metadata of the preprint.
- A PDF with several papers or a page of another article at its start: the metadata of the paper that the file is about; say so in a note.
- "Dedicated to ..." and the running title are not titles.

## What is right

- **Title:** similarity 0.80 or more with the title, with title and subtitle together, or with the title in another language.
- **Authors:** one by one. Right if the family name is the same and the initials given are among the printed ones, beginning with the first; "Mira Vale", "Vale, M." and "Vale M" are the same. A title of a person, a mark or an address in the name makes it wrong. A prefix such as "van der" may be left out. Whether they stand in the printed order has a row of its own.
- **DOI:** letter for letter, as in [references](references.md). If none is printed, giving one is wrong, even if it exists: a program that looks it up elsewhere does not read it from the page.
- A field not given is missed; a field given but not the printed one is missed **and** wrong.

**Cannot tell:** which of two printed names is the title (a series and a volume, for example).
