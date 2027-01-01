# Scoring

```
python3 testset.py score --answers answers.jsonl --info info.json --to card/ my-A.jsonl my-B.jsonl my-C.jsonl
```

It needs Python 3.9 or later and nothing else, opens no connection, and gives the same bytes every time. It writes:

- `card.html`, the card to publish: one page that needs nothing else, for your own website; it names the data, the rules, the scorer and the date of the run (`run_date` in `info.json`), so that results can be compared later;
- `card.md`, the same as text; always the same rows;
- `card.json`, the same for machines, with all counts;
- `faults.tsv`, every single fault with the answer's identifier, to look at or to contest;
- `faults.json`, the same to show: for each fault the part, the paper, its language, the page, the answer and its frame, what is printed there and what the program gave. It also names each place that got no right link. `group` says whether something was `missed`, is `wrong`, or was found but is `not exact`. `near`: the program's link fits no answer, this one is beside it.

With a run missing, the card says PARTIAL. Each [group of papers](format.md#groups-of-papers) has its own table, and no figure adds up two groups.

## Publish your results

1. **Score**: run the command above. In `info.json` at least `{"run_date": "2027-01-31", "link": "https://..."}`: the day, and where your version can be had.
2. **Send the output file and `info.json`**: a link to both, in the GitHub issue of your tool (the form [Add your tool](../add-tool.html) opens it). We take results only from somebody who works on the tool. Look first that nothing private is in the files: they are published.
3. **We score it again** and put the output, `info.json` and `card.json` into `data/cards/`, where anybody can repeat it. The page [Tools](../tools.html) shows a few figures of the card and links to the whole card.

Or keep `card.html` on your own website and give us only its address: then we link to it and show no figure.

**Every tool the same way.** All outputs that stand on the page are scored with the same data, the same rules and the same scorer. When one of these changes, all of them are scored again, older versions of a tool too, and the page says so. There is no overall mark, and the order of the tools is the alphabet.

**Provisional.** As long as an answer counts that no person has confirmed, a card says so: "Provisional: scored on draft answers written by an AI; 0 of N confirmed by people." N is the number of answers, and the line goes away by itself when all are confirmed.

**Who ran it.** "Run by its author, not repeated yet": nobody else has run the program and got the same. To score the same output again is no repeat of the run.

The list is [data/tools.json](../data/tools.json); `python3 testset.py check --tools data/tools.json` checks it.

## How things are paired

Each kind is paired **one to one**: as many pairs as possible, and among those the best total likeness. So the order of a program's list does not matter, and two near twins cannot both take the same answer. A thing can only be paired with the answer it is most like, so a repeated entry does not stand for a missing twin.

| Kind | May be a pair if | Preferred |
|---|---|---|
| References | similarity 0.80 or more (0.70 and 0.90 for the side figures); an entry with several works: all its parts, else the whole | the more similar, then same page, then same number |
| Headings | title similarity 0.80 or more | same or near page |
| Captions | same kind and number on the same page, or text similarity 0.80 or more | same number, then same page |
| Citations and links | same page and same target | same printed words first |
| Equations | same number, or same place | number and page, then place |
| Notes | text similarity 0.80 or more | the more similar, then page, mark, place of the mark |
| Authors | same family name, initials among the printed ones | same place among the names around |
| Affiliations | text similarity 0.50 or more | the more similar, then same mark, then same page |
| Figures | same page, and frames that share half, or same number | the frame that shares more, then same number |
| Tables | same page, and same number, frames that share half, or common cells | same number and frame, then more common cells |

Similarity and cleaning are defined in [the common page](definitions/00-common.md). The distance is counted with whole numbers, so no computer rounds differently.

**Why 0.80.** GROBID's evaluation uses the same distance, relative to the longer of the two texts, with 0.80 ([`minLevenshteinDistance` in its code](https://github.com/kermitt2/grobid/blob/master/grobid-trainer/src/main/java/org/grobid/trainer/evaluation/EndToEndEvaluation.java), read 29 December 2026). With 0.70 and 0.90 beside it, everybody sees how much hangs on the choice.

Items with the verdict `none` are paired last, with what the real ones leave ([the rules](definitions/00-common.md#verdict-is-it-one-or-not)). A printed number or a place that fits both means the real one, unless the mark names the very page of the other.

All marks on one badly read entry are taken together: once a mark has shown which entry it is, the others count there too.

## What becomes of each thing a program gives

- **right**: paired with a required, validated item;
- **wrong**: paired with text known to be no such thing, or with nothing while the list is validated as complete;
- **set aside**: paired with an optional item or one that is not validated yet, or with nothing while completeness is not validated. Set-aside things are taken out of "shown".

## The rows

| Row | Top | Bottom |
|---|---|---|
| References read correctly | entries paired at 0.80, or given in all their parts | required entries |
| Shown but not a correct reference | wrong entries: pieces, glued entries, repeated ones, invented ones | shown minus set aside |
| Printed numbers of the entries right; given but not the printed one | the same number. A wrong number sends citations to the wrong entry | entries read that have a printed number; those of them with a number given |
| Printed DOIs (addresses) right | the same DOI | DOIs printed in the entries that were read |
| DOIs (addresses) given that are not the printed ones | broken or added ones | all given in the entries that were read |
| Works found when present | right marks | works present in that library |
| Wrong record when present | marks on another record | the same |
| False marks when absent | marks | the same works, in the other library, where they are absent and their entry was read |
| The same three rows for look-alikes and for damaged records | | |
| False marks on other absent works | marks | works confirmed as absent from both libraries |
| Marks on text that is no reference | marks | all marks |
| Headings found; page, level, parent right | | required headings; those found |
| Captions right | number, page and text all right | required captions |
| Citation targets right / wrong | | targets whose entry was read / targets shown |
| Citation targets (links) left out | targets whose entry (caption) was not read | all targets |
| Page labels right | | pages with a printed label |
| Links to equations and sections right / wrong | | such targets / targets shown |
| Numbered equations found; place right | same number and page | numbered equations; those found where both sides give a place |
| Notes found; mark, page, place of the mark right | | foot- and endnotes; those found |
| Title, authors, DOI of the paper itself right; given but not the printed one | | those printed; those given |
| Other metadata: fields right, of those that the program reads; given but not the printed one | printed fields given right, title and DOI apart | printed fields of the kinds that the program gives in any paper, or names in `metadata_fields`; those given |
| ... one row for each field | | printed in these papers; for keywords, each word |
| Corresponding authors right; given but not the printed one | those the page leaves unknown, and authors not read | those printed; those given |
| Affiliations found; text (0.80), mark, page right | | printed affiliations; those found |
| Authors joined to their affiliations; to a wrong one | pairs | pairs whose author and affiliation were read; all pairs given between them |
| Affiliation parts right; given but not printed | | parts printed in the affiliations found; parts given there |
| Reference fields right, one row for each field; given but not the printed ones | | fields printed in entries that were read; all given there |
| Figures found | frames that share at least half | printed figures |
| ... frame at least three quarters the same; number right | | figures found; those of them that have a number |
| Tables found; place right | | printed tables; those found where both sides give a frame |
| Neighbouring cells right / wrong | pairs of neighbours | pairs in the tables found / pairs given |

A cell of the card holds a figure, or one of: "none" (nothing of this kind printed in these papers), "no validated items yet", "exists, not run", "no such feature", "nothing in the output", "not stated". "Exists, not run" and "no such feature" are the words of the tool's developer; "nothing in the output" is what the scorer found where nobody was asked. None of them counts as a fault.

Matching adds runs A and B. "Exact work" and "any version, or the book" are always both printed.

**No overall score, no penalty weight.** What a wrong mark costs a user is a matter of taste, so found and false stand side by side.

**Level 1 and level 2** have one column each, with a 95 % interval from 10 papers up: papers are drawn again 2,000 times with a fixed seed. **Level 3** has one column for each main kind (the first kind in the paper's list), only counts and shares, no interval.

**All languages.** A tool listed here is meant for papers in every language. It is scored on all papers, and no language can be left out. A paper that the tool cannot read because of its language, or that its output leaves out, counts as missed, also if a whole group is left out. "No such feature" is for kinds of things, such as tables or equations, never for a language. The card shows the figures over all languages first, and below them the same figures by language, so that its author sees where to improve.

A crash is not a right silence: in a failed paper, present works count as missed, and absent works are left out of the false-mark rows. So are absent works whose entry the program did not read. The number of failed papers is on the card.

## Challenge: cases that people gave

People give [cases](format.md#answers) that are hard, often because their own program reads them well. The card has one figure for them, apart from all tables:

1. **Only confirmed cases count**: two people who do not work on the giver's program have confirmed the answer. The giver's own cases count for the giver too, once confirmed.
2. **A case is solved** if everything that is judged on its answers is right: for a reference its text, its printed DOI and its address; for a heading also page, level and parent. A case "this is no reference" is solved if the program does not give it, whole or in pieces. In a failed paper nothing is solved.
3. **Every giver weighs the same**, however many cases they gave: first the share of solved cases for each giver, then the mean of these shares. Ten more cases of one giver do not give that giver more weight. People who work on one program are one giver.
4. **Two figures, always together**: "all confirmed cases" and "only cases given by others", without those of the program that is scored. What this test set prepared itself is a giver of its own; for a tool whose people also work on this test set (`test_set` in the list of tools) these cases are its own, never "given by others".
5. Left out, and their number printed: cases that wait or are disputed, and cases about something the program does not do ("no such feature"). "Exists, not run" is not left out: it is not solved.

Example: Alder gave 2 cases and solves both, Birch gave 2 and Alder solves 1 of them. All cases: (100 % + 50 %) / 2 = 75 %. Given by others: 50 %.

**Weak points of this rule**

- With few givers the figure jumps. With two givers, half of it is one's own cases.
- One person could give under several names, or name the program differently. People who take contributions in have to look; nothing in the files proves it.
- Two people who confirm could be friends of the giver.
- Easy cases lift everybody. Nothing measures yet how hard a case is.
- A giver can choose cases that one rival fails. That is allowed: the rival sees the case and can learn it.
- The cases are public. A program can be tuned to them, and that is their purpose; the figure says nothing about new papers.
- At 0.80 a reference with a small fault still counts as right. A case about a small fault needs more than its text, such as a printed DOI.
- "No such feature" is the author's word.

`python3 testset.py credits --answers answers.jsonl --contributors contributors.jsonl` lists the people who gave cases, with the number of confirmed cases and what was hard in them. It is a list of gifts and holds no result of any program.

## Comparing two outputs of one program

```
python3 testset.py compare --answers answers.jsonl --before old-A.jsonl --after new-A.jsonl [--to result.json]
```

For authors who want to be told when a change breaks something that worked. It names every answer that was right before and is wrong now, and every new thing that is wrong and belongs to no answer (an invented entry, a wrong link).

| Exit code | |
|---|---|
| 0 | nothing lost |
| 1 | something lost, or a new fault |
| 2 | nothing was judged: the files cannot be compared (another program, run, mode or edition), or anything went wrong |

The code stays the same if nobody reads the printed lines to the end (`| head`).

- It uses all answers that are not disputed, also drafts and those with status `as-read`. So it gives **no rate and no card**: it does not measure how good a program is.
- What only hangs on a loss is counted but not named: if an entry is lost, its DOI and the citations to it are not listed again.
- A wrong text that was there before is not new because it is now cut, joined or called in another way. One more copy of it is new.
- A citation whose own link is gone is lost, even if another citation of the same entry still stands on the page.
- If two entries are glued together, both are lost, and the glued text is a new fault as well: one event, three lines.
- A paper without output is named once.
- A paper that a program could not read before is a gain, whatever is in it.

## Baselines

`python3 testset.py baseline ...` makes three outputs **from the answers**, not from the PDFs:

| Name | Does | Shows |
|---|---|---|
| `perfect` | gives the answers | the ceiling: everything right |
| `nothing` | reads every entry, marks none | no false mark, no work found |
| `nearest-title` | reads every entry, always marks the record with the nearest title | many works found, every absent one marked |

A useful program finds nearly as many works as the last with nearly as few false marks as the second.

## `info.json`

What the author states; anything left out is printed as "not stated":
`link`, `released`, `run_date`, `host`, `settings`, `services`, `tuned`, `full_runs`, `draft_model`, `raw_output`, `route`, `limits`.

`ai` says whether the program uses AI to read the paper: `{"uses": "no", "pdf_leaves": "no"}`. `uses` is `no` (fixed rules only), `trained` (a trained model that gives the same answer each time) or `generative` (a language or vision model, whose answer can change); for the last two, `model` gives its name and version. `pdf_leaves` says whether the PDF leaves the user's computer: `yes`, `no` or `choice`. It stands on the card as a fact; no figure depends on it.

## Open question: one citation linked in two pieces

Some PDFs link “Zhang et al.” and “2017” apart, and both lead to the right reference. Today the second link counts as **wrong**: it is one too many. The list of faults says apart that it leads to the right reference.

The other reading: such a second link counts neither right nor wrong, because who clicks on it sees no error.

On the first result we have, today's rule gives 13 wrong of 118 given, the other reading 4 wrong of 109 (118 − 9 = 109); what is right stays the same. The tool of that result would gain by the change, and its author also works on this test set. So it is **not decided by us alone**: if you make a tool that reads citations, please tell us what you think, in an issue of this repository. If the rule changes, the scorer gets a new number and the results of all tools are worked out again. This holds for every change that would favour a tool of somebody who works on this test set.

## Known limits of the scorer

- An entry with up to a fifth of foreign text still counts as read (0.80). The 0.90 row shows it.
- For citations whose printed words differ from the answer's, only page and entry are compared: two wrong targets that change places on one page would cancel out.
- A web address that a program changes only by "www." or a final "/" counts as right.
- An equation is right by its number, page and place; the formula is not compared.
- A figure is right by its frame and number; the picture a program saves is not compared. At half, a frame that takes the caption along still counts; the line "three quarters" shows it.
- Neighbouring cells do not show a table whose rows were all given in another order as badly as it deserves.
- Anybody can write an output by hand. A card is what its author states.
