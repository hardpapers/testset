# Hard Papers

**A shared test set, so that tools read scientific papers better.** Difficult PDFs are collected with the right answer for each part of a paper, open to all, so that every tool can find its mistakes and improve. It is made together: everyone can add a paper, check an answer or test a tool. Website: <https://hardpapers.github.io/testset/>

> **Version 0.1.13, first preview. Nothing here is validated yet**: 6 papers, 688 draft answers, 0 checked by people. A card made now says "Provisional".

For any program that reads scientific PDFs: reference managers and their plugins, reference and metadata extractors, PDF converters, AI models and assistants, tools of publishers and libraries, accessibility tools. The same hard papers, checked answers and one scorer for all.

## Three ways to take part

1. **Add a hard paper.** The set grows by the places that are hard to read. A DOI and a few words on what is hard are enough: [the form](https://hardpapers.github.io/testset/contribute.html), or an [issue](https://github.com/hardpapers/testset/issues). If you can, add the right answers, by hand or with your AI ([instructions for it](AGENTS.md)); you read them before you send them. A paper is welcome *because* your program reads it well. A case counts once two people who do not work on your program have confirmed the answer on the page.
2. **Check the answers.** Open a [paper](https://hardpapers.github.io/testset/papers.html) and compare. One line is already a help.
3. **Test your tool.** See below.

## Test your tool

A program is scored **only on what it does**: references alone, headings alone, anything. What it does not do is printed as "no such feature", never as a zero. Matching to a library of records is one optional task; the library is a plain file of records, tied to no reference manager.

1. Run your program on the PDFs in [data/pdfs](data/pdfs).
2. Write one line for each paper, in the [output format](docs/format.md#output-of-a-program). The smallest example, headings only: [examples/minimal](examples/minimal/headings-only.jsonl).
3. Check and score it. Python 3.9 or later, nothing to install, no connection:

```
python3 testset.py check --output my-A.jsonl --answers data/answers.jsonl
python3 testset.py score --answers data/answers.jsonl --count-drafts --to card/ my-A.jsonl
```

`--count-drafts` is for trying it out: the answers are drafts, and the card says so.

**Publish your results** in three steps: score with `--info info.json` (the date, and the link to your version); send us the output file with the form [Add your tool](https://hardpapers.github.io/testset/add-tool.html); we score it again with the same command and show the figures on the page [Tools](https://hardpapers.github.io/testset/tools.html). Or keep `card.html` on your own website and give us only its link.

**We publish no ranking. We test a tool only when its author asks.** You can also publish the card yourself; then we link to your page.

## What is here

| Folder | Holds |
|---|---|
| [data/](data) | the papers, the draft answers, the licence of each paper |
| [docs/](docs) | [what the right answer is](docs/definitions/00-common.md) for each kind, the [files](docs/format.md), the [scoring](docs/scoring.md), the [kinds of difficulty](docs/kinds-of-difficulty.md) |
| [docs/adapters/](docs/adapters/README.md) | from a program's own output to this format; yours is welcome |
| [examples/](examples) | invented papers: a small complete edition with libraries, votes and answers |
| [schema/](schema) | the form of each file |
| [testset.py](testset.py), testset_tools/, [tests/](tests) | check and score |
| [CHANGES.md](CHANGES.md) | what changed in each version |

## Who made this

It was started by the author of a program that it can test. So the rules are public, no answer may come from a program that can be scored, and an answer counts only after people have confirmed it. The draft answers were written by a language model (Claude Opus 5.6) that looked at the pages. A program that uses the same family of models may not call its card independent of these drafts.

## Licences

The licences of the code and of the answers are [being settled](LICENCE-TO-COME.md). Planned: MIT for the code, CC BY 4.0 for answers and texts. Until then you may read, run and try everything here. Each paper keeps its own licence and its authors: [data/PAPERS.md](data/PAPERS.md).
