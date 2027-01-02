# Versions: what has which number, and what changed

Three things have a number of their own. Every card names all three.

| | Number | Changes when |
|---|---|---|
| **Data** | `edition` in the first line of `data/answers.jsonl` | an answer or a paper is added, corrected or removed |
| **Rules** | on this page; the texts in `docs/definitions` | something else counts as right |
| **Scorer** | `testset.py` | the counting changes |

The website and the files are published together as a **release** (this one: 0.1.13). A release that only changes the website leaves the other three alone.

## Editions

- **0.x are previews.** Answers come and change at any time.
- Later a **frozen edition**, such as 2027.1: its answers never change again. Corrections go into the next one.
- **Results are compared only within one edition of the data and the same rules.**
- An output that a tool gave with an earlier edition can be scored with newer answers: `score --output-edition 0.3`. An output depends on the PDFs, not on our answers, so this is allowed only if the PDF of every paper is the same file in both editions (`data/editions.json` holds the checksums); otherwise the scorer refuses and names the paper. The card says so. It is the same for every tool. The outputs on the page Tools are scored again in this way with every new edition.
- When a paper is added or its PDF changes, an earlier output cannot be scored with the new edition: the tool has to run again. Until then its published card stays as it is, with the number of its data and of its papers. It is never computed again without the new paper, and the page Tools says "older data" beside it, so that nobody compares it with a newer one.

## One answer

- It keeps its identifier for ever. An identifier is never used twice, also not after an answer was removed.
- It has a **revision**, `rev`, which grows by one when its content changes. More votes do not change it. The place of a table has its own revision.
- So "confirmed" always means: confirmed in this revision.

## What changed

`data/changes.jsonl` has one line for each answer that is not what it was in the version before. It is made from the two files by a script; only the reason is written by a person.

| Field | |
|---|---|
| `version`, `before_version`, `date` | of the data |
| `answer`, `paper`, `part` | `part` as in `data/parts.json`; for what is said about a paper, `answer` is the paper |
| `what` | `added`, `corrected`, `confirmed` (the votes say more than before), `doubted` (they say less), `removed` |
| `rev` | revision before and after |
| `fields` | for each field that changed: what it was, what it is |
| `was` | a removed answer, whole |
| `reason`, `issue`, `by` | why; number of the issue that led to it; the contributor, only if they agreed |

An answer that changed without a new revision, or a correction without a reason, stops the making of a release. Everybody can compare two versions:

```
python3 testset.py changes --before old/data/answers.jsonl --after data/answers.jsonl
```

## All releases

| Release | Data | Rules | Scorer | |
|---|---|---|---|---|
| 0.1.13 | 0.5 | 0.6 | 0.6 | website only: the page Check and the practice in six languages |
| 0.1.12 | 0.5 | 0.6 | 0.6 | The page of a paper in six languages; where a table stands is a draft until somebody votes on it |
| 0.1.11 | 0.4 | 0.5 | 0.5 | website only: the site in six languages |
| 0.1.10 | 0.4 | 0.5 | 0.5 | website only: a new list of papers, ten examples, why a paper is hard, a menu of the pages |
| 0.1.9 | 0.4 | 0.5 | 0.5 | website only: one colour for each kind, one number for a paper |
| 0.1.8 | 0.4 | 0.5 | 0.5 | Title page field by field, keywords, mentions without a number |
| 0.1.7 | 0.3 | 0.4 | 0.4 | Results of tools, provisional; the card begins with a few lines; a link may name a scheme; the printed number of a reference has a row of its own |
| 0.1.6 | 0.3 | 0.3 | 0.3 | a new checking page that keeps your answers; a paper in Chinese; one kind of paper; choices written into the rules; answers looked at a second time |
| 0.1.5 | 0.2 | 0.2 | 0.2 | website only: three ways to take part, one form, light and dark |
| 0.1.4 | 0.2 | 0.2 | 0.2 | figures and the place of tables |
| 0.1.3 | 0.1.3 | 0.1 | 0.1 | whole structure of five papers |
| 0.1.2 | 0.1.1 | 0.1 | 0.1 | website only |
| 0.1.1 | 0.1.1 | 0.1 | 0.1 | first given cases |
| 0.1.0 | 0.1 | 0.1 | 0.1 | first preview: references, headings, captions of four papers |

Up to 0.1.3 release and data shared one number, and 0.1.3 was published with the number of the data before it (0.1.1) in its file. In the list of changes its data are called 0.1.3.
