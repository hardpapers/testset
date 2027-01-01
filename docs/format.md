# Files

All files are text in UTF-8 with **one JSON object a line** (JSON Lines). One line, one thing: a correction changes one line, and two people's corrections rarely collide.

| File | Written by | Schema |
|---|---|---|
| `answers.jsonl` | the test set | [answers](../schema/answers.schema.json) |
| `votes.jsonl` | the test set, from contributions | [votes](../schema/votes.schema.json) |
| `library-a.jsonl`, `library-b.jsonl` | the test set | [library](../schema/library.schema.json) |
| `contributors.jsonl` | the test set: people who want to be named | [contributors](../schema/contributors.schema.json) |
| `cases.jsonl` | people who give cases; it becomes answers and `case` lines after somebody has looked | [cases](../schema/cases.schema.json), [how](../AGENTS.md) |
| `<program>-A.jsonl`, `-B`, `-C` | the author of a program | [output](../schema/output.schema.json) |

Check any of them with `python3 testset.py check ...`. It names the line and the fault.

A full invented example is in [examples/invented](../examples/invented).

## Groups of papers

One database can hold several **groups**. The header of `answers.jsonl` names them, and each paper says which group it belongs to.

```
"groups":[{"id":"drawn","kind":"drawn","shared":true},
          {"id":"dev-example","kind":"development","program":"Example Reader","shared":true}]
```

| `kind` | Papers | On the card |
|---|---|---|
| `drawn` | drawn by fixed rules, without looking at any program | levels, intervals |
| `contributed` | chosen by us or given by people because something in them is hard, often because their own program reads it well | counts and shares, no interval, and the [Challenge figure](scoring.md#challenge-cases-that-people-gave) |
| `development` | the papers on which one named `program` was built | the same, with the program's name |

- `prepared_by` in a paper says that this test set chose it and prepared its answers.
- **Each group has its own table. There is never a common total**: a program does better on the papers it was built on, and proposed papers are no sample.
- Anybody may add a `development` group for their own program.
- **A group can live outside this repository**, in its own `answers.jsonl` in the same format with its own header, for papers that may not be shared. It has `"shared":false`; only there may a paper have the licence `not-shared`. All commands work on such a file.
- Paper identifiers are one to eight small letters and three to five digits (`p012`, `dev001`), unique within a file. Choose other letters for your own group, so that the files can stand side by side.

**Answers nobody has checked.** In a `development` group an answer may have the status `as-read`: it says what a program gave on one day, and `source` must say which program, version and date. It **never counts in a score**, not even in a trial. It is only used by [compare](scoring.md#comparing-two-outputs-of-one-program). As soon as people vote on it, it goes the normal way.

| Status | Score | Trial score (`--count-drafts`) | `compare` |
|---|---|---|---|
| `validated` | yes | yes | yes |
| `draft`, `confirmed` | set aside | yes | yes |
| `disputed` | set aside | yes | set aside |
| `as-read` | set aside | set aside | yes |

## Answers

First a header, then one line for each paper, then the items. Items of one type stand in **reading order**.

```
{"type":"ref","id":"p001-ref-0005","paper":"p001","rev":1,"verdict":"required","status":"validated",
 "source":"publisher file","page":3,"label":"5",
 "text":"Voss T, Aldenham R, Prior S. Inv Rev Lett. 2012;108:204501. doi:10.99999/...",
 "dois":["10.99999/invrevlett.108.204501"]}
```

**Identifier**: paper, type, serial number. It never changes and is never used again, so corrections and votes can refer to it for ever. The type codes are `ref mat cit hea cap lnk pag equ not met fig tab fie aut aff`, and `com` for "the list is complete". It says nothing about the order.

**Nothing is deleted.** An item that turns out to be no reference gets the verdict `none`; it then serves as a look-alike ([the rules](definitions/00-common.md#verdict-is-it-one-or-not)). Then `page`, and the `level` of a heading, may be left out. An author may always lack a page, and a reference or an affiliation while it is a `draft` or `as-read`, or outside the drawn papers.

**Figures and tables.** A `figure` has `regions` (its frame; one on each page), `kind`, `label` and `caption`. A `table` has `regions`, `caption` and `rows`; where it stands may have votes of its own, and then `place` holds their revision and status; without it the place is a draft, whatever the status of the cells. Such votes say `"about":"place"`.

**`to_optional`** of a citation or a link: targets that the page does not settle. A program may give them or not. **`unsure`** of `metadata`, `fields` or an affiliation: names of what nobody has asked or the page does not settle ("title", "volume", "city"); it is never judged. A `match` may leave out `A` or `B`: then nobody has asked for that library.

**Licence.** `licence_line` holds the words read in the paper itself. If they stand only in the official record of the article, the paper has `"licence_from":"record"`, `"licence_record":{"url","words","read_at"}` and its address in `url`: **its PDF is never passed on**.

**`rev`** goes up by one with each change of the content. Votes name the revision they are about.

**`source`** says where the draft came from: publisher file, LaTeX, a language model with its version, a person. Never a program that could be tested.

**`regions`** (optional): `[page, x1, y1, x2, y2]`, page from 1, in the PDF's own units before rotation, origin usually bottom left. They serve to cut the picture shown in a validation task, and to place marks. Either all references of a paper have them, or none.

**`match`** joins a reference (or one `part` of it) to the libraries:

```
{"type":"match","id":"p001-mat-0003","paper":"p001","rev":1,"verdict":"required","status":"validated",
 "ref":"p001-ref-0003","group":"lookalike","trap":"chapter-book",
 "A":{"same":[],"version":[],"book":["HAND2001"]},"B":{"same":["ORLO2001"],"version":[],"book":["HAND2001"]}}
```

`group`: `ordinary`, `lookalike`, `damaged`, or `other` (an absent work that was not selected but confirmed as absent).

**`fields`** holds the fields of one reference (or of one `part`), as an item of its own with its own votes:

```
{"type":"fields","id":"p001-fie-0002","paper":"p001","rev":1,"verdict":"required","status":"validated","ref":"p001-ref-0002",
 "fields":{"authors":[{"family":"Dane","given":"P"}],"title":"Films and threads","year":"1994","publisher":"Invented Press"}}
```

`fields` inside a reference are allowed too, but only as an unchecked help to place marks. They are never scored.

**`case`** says who gave what. It stands beside the answers of its paper and has no status of its own:

```
{"type":"case","id":"con001-cas-0001","paper":"con001","by":"c0101","program":"Alder","at":"2027-01-01",
 "hard":["split-entry"],"why":"The entry goes on at the top of the next column.","items":["con001-ref-0002"]}
```

- Only for papers of a `contributed` group. An answer belongs to one case at most.
- `program` is the listed tool on which the giver works; left out if nothing is known. Nobody is asked: see [the rule](definitions/00-common.md#status-how-far-has-it-been-checked). `ai` names the AI that prepared the case, if one did.
- Each answer of a case must be definite: `required`, or a reference with the verdict `none`.
- A case is **confirmed** when all its answers are validated. **The votes of the giver, and of everybody who works on the giver's program, do not count for them**: two other people must agree. Until then it is waiting for confirmation.

## Votes and status

Votes are only added, never changed. The status of an item is **worked out** from its votes by the rules in [the common page](definitions/00-common.md); `check` refuses a file whose status does not follow. Nobody sets a status by hand.

A vote holds a contributor number and no name. The name or pseudonym is in the contributors' list, if the person wants to be there.

## Output of a program

One file for each run. First the header, then **one line for each paper**. A paper without a line counts as failed.

| Run | PDFs | Library | Measures |
|---|---|---|---|
| A | published | A | references, matching, structure |
| B | published | B | matching |
| C1 | without bookmarks, inner links and page labels | none | references, structure |
| C2 | also without the structure tree (tags) | none | references, structure |

```
{"format":"testset-output/1","edition":"2027.1","run":"A","mode":"offline","program":"...","version":"...",
 "features":{"references":"run","matching":"run","citations":"run","outline":"exists, not run",
             "captions":"no such feature","links":"no such feature","page_labels":"run"}}
{"paper":"p012","status":"ok",
 "refs":[{"id":"r1","text":"Smith J. ..."}],
 "marks":[{"ref":"r1","items":["ABCD2345"],"said":"work"},
          {"number":"14","items":["EFGH6789"]},
          {"page":9,"box":[70,410,290,440],"items":["JKLM2345"]}],
 "outline":[{"title":"2 Methods","level":1,"page":3}],
 "captions":[{"id":"c1","kind":"figure","label":"3","page":5,"text":"Fig. 3. ..."}],
 "links":[{"page":2,"text":"[2-5]","to":["r2","r3","r4","r5"]},
          {"page":2,"text":"Eq. (4)","to":[{"kind":"equation","label":"4"}]}],
 "page_labels":["i","ii",null,"1"],
 "equations":[{"page":4,"label":"4","box":[80,400,520,430]}],
 "figures":[{"page":5,"label":"3","box":[80,470,520,720]}],
 "notes":[{"mark":"†","page":4,"called":4,"text":"..."}],
 "tables":[{"page":5,"label":"1","box":[80,90,520,210],"rows":[["Test","Speed"],["1",{"text":"3.5"}]]}],
 "metadata":{"title":"...","authors":["Mira Vale",{"family":"Voss","given":"T","affiliations":["a1"],"corresponding":true}],"doi":"10...."},
 "affiliations":[{"id":"a1","mark":"a","page":1,"text":"Invented University, Northtown","parts":{"institutions":["Invented University"],"city":"Northtown"}}]}
```

- `features` separates three things: `run`, `exists, not run`, `no such feature`. Only the first gives figures; the card prints the words of the others, never a zero.
- `status: failed` with a `message` for a crash or a time-out.
- Ids are free, but one id is used once in a paper.
- Give `page` for each entry if you know it: it tells equal entries in two lists apart.
- A paper with status `ok` and nothing in it counts as failed. If it has neither `refs` nor `marks`, its matching counts as not run.
- `kind` of a caption: `figure`, `table`, `scheme`, `plate`, `box`, `algorithm`, `video`, `other`.
- `label` of an entry is its printed number ("17"). It may also stay in front of the text.
- `doi` and `url` of an entry are the **printed** ones. If the program does not read them apart, leave them out and the scorer looks in the text. Several are given as a list. An identifier found elsewhere does not belong here.
- `said`: what the user is told about the record: `work`, another `version`, the `book`.
- A mark is placed in one of three ways: by the program's own entry; by the printed number, with the page if the paper has several lists; by a place on the page. The last two are for programs that never hand out the text. Marks by place can only be judged in papers whose answers have `regions`; the matching of other papers is then left out.
- Citations and links to figures share the list `links`; the target says which is which. A target named by kind is a `figure`, `table`, `scheme`, `plate`, `box`, `algorithm`, `video`, `other`, `equation` or `section`, as the paper calls it: `{"kind":"scheme","label":"1"}` is not figure 1. A target named by kind and number may have a `page`, where it stands: needed if the same number or title occurs twice.
- **Ten more features**, which may be left out of `features` (the card then says "not stated"): `part_links` (links to equations and sections), `equations`, `notes`, `metadata`, `affiliations`, `fields`, `figures`, `tables`, `table_cells` (as `tables` if left out: say `no such feature` if the program finds tables but does not read their cells), `reference_numbers` (the printed numbers of the entries; if left out, the output shows whether it gives any).
- Answers: an author or an affiliation may have `also`, the same thing in its other printed forms (a second language, a fuller address); see [affiliations](definitions/affiliations.md). A program gives the forms it reads as plain authors and affiliations. `link: "unknown"` and `corresponding: "unknown"` say that the page does not settle it, `to_optional` lists addresses an author may be joined to or not: none of these three is ever counted right or wrong.
- **Metadata**: one answer for each `field`, with `value` and its place, or `"printed":false`. `date` is the day as YYYY-MM-DD, `as` is `link` or `sign` where nothing is printed in letters, `author` is the author beside whom an ORCID or an e-mail stands. For an e-mail the value is only "printed". A program gives `metadata` with any of `title`, `title_other`, `journal`, `journal_short`, `year`, `volume`, `issue`, `pages`, `doi`, `article_kind`, `publisher`, `open_access` (true), `licence`, `received`, `revised`, `accepted`, `published`, `keywords` (a list), `abstract`; `title_other` and `abstract` may be lists. `orcid` and `email` (true, **never the address**) stand with the author. `"from":{"year":"Crossref"}` names the fields that were not read on the page. The header may list `metadata_fields`, the fields that the program reads; if left out, a field that it gives in no paper is "no such feature".
- An author's `affiliations` are ids of the output's own `affiliations`. One that is a present address says `"kind":"present address"`. `parts` are optional. Please leave e-mail addresses and telephone numbers out.
- `fields` of an entry: the same names as in the answers. A person is a text ("Vale, M.") or `family` and `given`.
- `box` of an equation, a figure or a table: x1, y1, x2, y2 in the PDF's own units, as `regions` (y grows upwards). A figure needs one; the others may leave it out.
- A figure gives its number as `label`, or names one of the output's own captions in `caption`.
- `called` of a note: the page where its mark stands in the text.
- A cell of a table is a text, or an object with `colspan` and `rowspan`.

## What changed from the design of 29 December

| Design | Here | Why |
|---|---|---|
| `pages` | `page_labels` | "pages" was also the number of pages |
| no word on completeness | item `complete` | an extra entry can be called invented only if somebody has checked that nothing is missing |
| status written by hand | worked out from the votes | one source of truth |
| "optional" as a flag | verdict `required`, `optional`, `none` | known look-alike text gets its own place |
| draft items | set aside | so an edition can come out with a part validated |
| one set of papers | groups, each with its own table | papers a program was built on must not be mixed with drawn ones |
| a second mark on an entry: neither right nor wrong | all marks on an entry are judged together | otherwise a program could add wrong marks for nothing |
