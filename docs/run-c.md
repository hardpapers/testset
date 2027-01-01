# The stripped copies (runs C1 and C2): definition

**Definition only. No copy is made yet and no tool is installed.** Decided 30 December 2026: two forms, each with its own name and its own results. They are **never** put into one number.

In both forms a program gets a copy of the PDF from which help has been taken out, so that it must read the page. The pages look the same.

| Taken out | C1 | C2 |
|---|---|---|
| bookmarks (`/Outlines`) | yes | yes |
| page labels (`/PageLabels`) | yes | yes |
| links that point inside the file, and the named places they point to (`/Annots` of type `/Link` with an inner target, `/Dests`, the name tree `/Names` → `/Dests`) | yes | yes |
| a page or place to open at first (`/OpenAction` with an inner target) | yes | yes |
| structure tree: the tags that name headings, notes, tables (`/StructTreeRoot`, and `/MarkInfo` with it) | **no** | yes |
| links to web pages | no: the page prints them | no |
| the text, fonts, pictures, title and author in the file's properties | no | no |

**What each one says**
- **As published, compared with C1**: how much a program leans on bookmarks, links and labels.
- **C1 compared with C2**: how much it leans on the tags. For a PDF without tags C1 and C2 are the same; it is counted in C1 only (`"tagged": false` in the answers), and the row "papers" of the card shows how many were left.

**On the card** the rows are "as published", "C1: without bookmarks, links and labels" and "C2: also without tags". A result that does not say which form was read is not accepted. No average is made.

## How a copy is made and checked, when the time comes

1. Take out what the table says; write the file anew. Marks in the page text that pointed to the tags may stay: without the tree they mean nothing.
2. The file is correct for the tool's own check, and the listed parts are gone.
3. The pictures of all pages are equal to those of the original (`pdftoppm`), and so is the text (`pdftotext`).
4. Both checksums are written down. The file is named as changed (`-C1`, `-C2`) with the licence line of the original; CC BY asks that a change is said. A paper whose PDF may not be given out gets no stripped copy: only the recipe and the checksum it must lead to.

**Tool:** one is needed that rewrites PDF objects. Candidate: qpdf 12.3.2-1, from Ubuntu 26.04's own packages (`apt-cache policy qpdf`, read 29 December 2026). Not installed; the maintainer decides when run C is needed.
