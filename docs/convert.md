# From the second draft to this format

In December 2026 this set was drafted twice, apart from each other. The first draft goes on: this repository. The second one (`public-testset-pc`) is closed. Both call their files `testset-answers/1` and `testset-output/1`, but the names inside differ. A file of this format has `"type":"header"` in its first line, one of the second draft has not.

```
python3 testset.py convert --answers second.jsonl --to new/ second-A.jsonl second-B.jsonl
```

It writes `new/answers.jsonl`, each output under its own name, and `new/ids.tsv` (old name, new name). It names and counts everything that has no place here, checks the new files, and never writes over a file that is there. Exit code 0: written, nothing found; 1: written, but the check finds something; 2: not written.

**Convert the answers and all outputs in one go**, or later with the same answer file: the new names depend on it.

| Second draft | Here |
|---|---|
| paper names of any form | kept if they are 1 to 8 small letters and 3 to 5 digits, else `x001`, `x002` ... |
| item names of any form | `x001-ref-0001` ..., in the order of the file |
| `optional`, `verdict` | `verdict`: `required`, `optional`, `none` |
| status "confirmed once" | `confirmed` |
| `source` with program, version, date; also of the group or the file | one text on each item |
| `doi`, `url` of a reference | `dois`, `urls` |
| `match`: `library.A.work`, `versions`; `case` | `A.same`, `A.version`; `group` |
| `fields` of a reference, `pages` "5-9", authors as texts | `first_page`, `last_page`, `family` and `given` |
| `page` items | `pagelabel`; one without a printed label is left out |
| `title` and `doi` items | one `metadata` item, with the lower status of the two |
| author's name as a text | `family` and `given` ("Ada Moss", "Moss, Ada", "Moss A") |
| `label` of a note or an affiliation | `mark` |
| cells with row and column | `rows`; a place without a cell becomes an empty one |
| output: `pages`, `meta`, `links` to equations, headings, tables | `page_labels`, `metadata` and `affiliations`, targets by kind and number |

| what nobody has asked (a title or DOI without an item or an optional one, `unsure` fields, parts of an address that are not named) | `unsure`: never judged; `corresponding` left out: `unknown`; a library left out stays out |
| `stratum` | the first of the `kinds`: the column of level 3 |

**No place here, and said so:** notes about authors, contact lines, a match that does not say which of the several works of an entry it means, the readers and their single checks (the status stays), `in_note`, `chosen`, remarks, boxes of links, notes and captions, other accepted texts of a cell or a note, the number of a table that has no caption, captions of maps and listings (`other`, not scored), a kind of look-alike this format does not know (the case then counts as `ordinary`, or as `other` if the work is in no library).

**Put in, and said so:** a paper without a number of pages gets the last page that an item names; one without a checksum gets zeros.

The figures of the two scorers are not the same thing: some rules differ. Compare outputs with one scorer only.

An invented example is in [examples/second-draft](../examples/second-draft); `tests/test_convert.py` and `tests/test_third.py` show that a perfect output stays perfect, that 17 kinds of fault are still seen, and that what was not judged there is not judged here.
