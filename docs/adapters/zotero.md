# From Zotero's document structure to the output format

A description, not yet a program. It was written from Zotero's source only; **nothing was run**. It is to be tested on the public example papers and, if the Zotero team agrees, looked at by them. No score of Zotero is made or kept here.

## Versions read (29 December 2026)

| | |
|---|---|
| Schema of the structure | 1.2.0, [zotero/structured-document-text](https://github.com/zotero/structured-document-text) at `7963c11` |
| Program that writes it | [zotero/document-worker](https://github.com/zotero/document-worker) at `a8bab24` (12 October 2026), PDF processor 15 |
| Zotero 10.0.11 | schema 1.2.0, PDF processor **14** |
| Zotero 11.0 and 11.0-beta.14 | schema 1.2.0, PDF processor **15** |

The versions inside each Zotero were read in its own `document-worker/metadata.json`. Both repositories have had later changes (up to 19 December 2026) that are not in this page. The result of a conversion must name the processor version: 10 and 11 differ.

The schema repository shows no licence, so nothing was copied from it.

## Shape

```
{ schemaVersion, metadata: { processor: {type, version}, source: {hash, properties} },
  catalog: { outline: [...], pages: [...] },
  content: [ blocks ] }
```

- A **block** has a `type`: paragraph, heading, math, image, blockquote, list, table, caption, note, preformatted. Lists hold `listitem`s.
- A **path** such as `[212, 3]` means: block 212, its child 3.
- **Text** stands in text nodes `{text, refs?, target?}`; join them for the text of a block.
- The **page** of a block is `anchor.pageRects[0][0] + 1` (Zotero counts from 0). A `pageRect` is `[page, x1, y1, x2, y2]` in PDF user space, as in our `regions`, except for the page number.
- `previousPart` and `nextPart` join the pieces of one paragraph, list or entry that was cut by a column or page.
- `flowClass: "excluded"` marks page headers and footers.

## Kind by kind

| Output | From | Rule |
|---|---|---|
| `refs` | every node with `reference: true` | One entry for each node that has no `previousPart`; add the text of its `nextPart` chain, joined by a space. A container and its child can both carry the mark: take the innermost nodes that hold text. |
| `refs[].label` | - | not given apart; the number stays in the text, which the scorer allows |
| `refs[].doi`, `url` | - | leave out; the scorer reads them in the text |
| `marks` | - | the structure knows no library: `matching` is `no such feature` for the structure alone |
| `outline` | `catalog.outline` | Walk the tree. Level = depth from 1. Page = `target.position.pageIndex + 1`, else the page of the block at `ref`, else `null`. Leave out entries with only a web address. |
| `captions` | blocks `caption` that are not `excluded` | The structure gives neither kind nor number. Read both from the first words ("Fig. 3", "Table II"); if that fails, kind `other`. **This rule is ours, not Zotero's:** it must be the same for every program that gives plain captions. |
| `links` | text nodes with `refs` | One link for each run of neighbouring nodes with the same `refs`. Page: that of the node, else of the block. Targets: node with `reference` → the entry's id (from a piece, go back along `previousPart`); caption → the caption's id; image or table → the nearest caption on the page, if there is one; math → `{"kind":"equation"}` with the number at the end of the block; heading → section; note → note. Leave out links inside entries of the reference list. |
| `page_labels` | `catalog.pages[].label` | `"-"` means "not found": write `null`. |
| `equations` | blocks `math` | Page of the block. `label`: the number in brackets at the end of the block's text; if there is none, leave the label out, and the scorer sets the block aside. **This rule is ours.** No LaTeX. |
| `notes` | blocks `note` without `reference` | Page of the block, whole text; mark and text are not separated, which the scorer allows for the text, but the mark then counts as not right unless the converter takes it from the first sign. `called`: the page of the text node whose `refs` point to the note. |
| `tables` | blocks `table` | Text only for a PDF; rows and cells exist in the schema but the PDF processor does not fill them. So `tables` is `no such feature` for a PDF. |
| `metadata`, `affiliations` | - | `metadata.source.properties` holds the PDF's own properties, not what is printed: both are `no such feature` for the structure |

## Things that change a result

1. **Bookmarks.** If one bookmark has a title and a valid page, Zotero keeps the PDF's own outline and detects nothing (`outline.js`, `isUsableNativeOutline`). Entries then carry `source: "native"`. This is why there is a run with a stripped PDF.
2. **Links in the PDF.** Zotero reads the PDF's own link boxes before it looks for citations itself (`structure.js`, `getAnnotLinkRefs`, then `getCitationRefs`).
3. **Page labels.** The PDF's own labels are used when there are as many as pages (`page-label.js`, `addPageLabels`). If none are found, **every** page gets its number in the file (1, 2, 3 ...). A converter cannot tell this from labels that were read, so for such a paper the answer looks given though nothing was found.
4. **References in notes.** `reference: true` can stand on paragraphs, list items and notes.
5. **A degraded page** has `extractionDegraded: true`. The paper still counts as `ok`.

## Open

- How a user or a script gets the structure out of Zotero without touching a real library.
- Whether the text of an entry cut by a page needs a space or not where the pieces meet; the scorer ignores spaces, so this has no effect.
- What Zotero's separate "Retrieve metadata" gives was not read.
