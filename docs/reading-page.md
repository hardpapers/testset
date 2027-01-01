# The reading page

One HTML file for each reader. It holds the pictures of the pages, the questions and the proposals that this reader may see. It needs a browser and nothing else: no server, no account, no connection (a rule inside the page forbids every connection).

## For the reader

1. Open the practice page first (a file of its own, three invented papers). It is not counted and saves no file. Then open your reading page in a browser.
2. At the top, one tab for each group of parts, with how much of it is done. At the left every page small: a click goes there. In the middle the page of the paper, on the right the list of what was taken from it, one line each. Every line has its frame on the page, in one colour for each kind of thing: references and citations blue, figures rose, tables green, equations violet, structure amber, what is about the paper grey. **A tick and a paler frame: done. A pencil: corrected. What has no frame was not taken.**
3. **All right?** One button (or the key A) for the lines of one page, never for a whole paper. One line alone: click it, then “Right”. A line of the title page that the PDF does not give: “Not in the PDF”.
4. **Something wrong?** Click the line, or its frame on the page. Then click the first and the last word it should have; what is taken changes as you click. A piece that stands elsewhere, as on the next page, is added when you mark it. Or: split in two, join with the next, not a reference at all, edit the text, I cannot tell.
5. **Something missing?** Click its first and its last word on the page. Start at the number if it has one: it goes into its own box.
6. Pages on which nothing was taken come last, in one step: is that right?
7. In some parts **no list is shown**, on purpose: mark everything yourself, in the same way.
8. **Stop for today** says what the file holds and offers it. The browser also keeps the answers by itself, down to a half-written correction. Come back with the same browser on the same computer, or open the saved file elsewhere.
9. When everything is done, give the last saved file to the maintainer.

Keys: A all right, arrows up and down, Enter open a line or keep the change, Escape close it without a change.

After a paper the page may say that a few mistakes had been put into its lists on purpose. It does not say which.

Keep the page in one window. A browser that forgets everything when it is closed (a private window) keeps no answers: the page says so, and the saved file is then the only copy.

## The page "Check" of the site

It asks the same and keeps the same answers, but shows each part of the paper as **one list for the whole paper, one card for each thing**:

- A figure with its picture, its caption (in both languages, if two are printed) and every mention of it, in its own words; a table the same, with its cells; an equation; a reference with its citations. The structure is a tree, the title page one table, field by field.
- A mention that points to nothing known stands last, under "Not joined to a figure". One that names a figure of another paper says so.
- **A button confirms only what is in view.** It counts it: "All 3 right". Of many mentions the first three are shown; "4 more to see" shows the others, and only then they count. The cells of a table are opened and confirmed apart.
- **"None missing"** is asked once for each tab, at its end, and only after every page with something of that kind has been on the screen.
- List and page go together: the one under the hand leads. A small funnel on a page at the left keeps only the things of that page.
- Filters: a click shows only these, with Ctrl these as well, with Alt it hides them. "Show all" takes everything back.
- Something missing: mark it on the page (two words, or a frame), then say what it is.
- What is checked stays in its place, paler. The number beside a tab counts cards, the line below it answers.

Code: `community/page/cards.js` (the cards, used by the page "Look" as well), `desk.js` (the list on this page), `tabs.js`.

## For the maintainer

Making a page (needs [PyMuPDF](https://pymupdf.readthedocs.io), tried with 1.27.1; the page itself does not):

```
python3 community/build_page.py plan.json --answers answers.jsonl --pdfs FOLDER --out reading-R1.html
```

The **plan** names the reader's number, the papers, and for each paper the kinds of question:

```
{"id":"trial-R1","reader":"c0001","title":"Reading page","papers":[
  {"id":"vale01","pdf":"vale.pdf","place":"T1","kinds":[{"type":"ref","way":"draft"}]},
  {"id":"tri006","pdf":"PMC6.pdf","place":"T6","kinds":[{"type":"ref","way":"blind","blind_first":20}]}]}
```

| Part of the plan | Meaning |
|---|---|
| `way` | `draft`: the proposal is shown. `blind`: it is not |
| `blind_first` | the first so many without a proposal, the rest with it |
| `count` | for the fields of references: how many |
| `type` | the type of the answers. `figure` asks for the frame, number and caption of a picture; `table-place` asks the same of the answers of type `table`, and its lines in the saved file carry `"about":"place"` |
| `beside` | one more sentence for the reader, such as "only the first 60 entries" |
| `pages` | which pages are shown, if not all |
| `outside` | what to say when the paper is not in the page |
| `practice` | the answers are left out of everything |
| `planted` | so many lines of this paper are made wrong on purpose (needs `--key`) |
| `back` | for the whole page: `{"href": "../index.html", "text": "All papers"}`, a link back to another page |
| `look` | for the whole page: `"../papers/exa001.html"`, the page that shows the same paper without questions. The two stand as a switch "Look / Check" beside the title; then `back` is not needed |
| `work` | for the whole page: `"../mywork.html"`, the page that lists one's own answers for all papers |
| `changes` | for a paper: `[{"answer": "exa004-ref-0002", "version": "0.1.5", "rev": [1, 2]}]`, what changed in the answers of this paper, by release. Needed to know which revision an answer kept before 0.1.5 speaks of |
| `public` | for the whole page: `{"issue": "https://github.com/.../issues/new?title=..."}`. Anybody may correct: the page opens on the answers and asks nothing. `program` is missing in the saved file unless a tool was named in the thanks line: who works on which tool is then known only from the GitHub account of the issue and the list of tools, and whoever takes the answers in has to look there. At the end one button copies the answers and opens that address. The person pastes and sends them; the page sends nothing. A saved file is called `answers-<paper>.txt`, because GitHub takes no `.jsonl` in an issue |
| `only_given` | for the whole page, `true`: the paper holds only the cases that were given. The page says so, and nothing can be added |

- **A proposal that the reader must not see first is not in the file at all**, so nobody can find it by looking at the source of the page. The builder stops if a visible proposal points to a hidden one.
- **A paper whose licence stands only in a record** has no picture in the page, because its PDF is never passed on. The reader opens it at its own address.
- The checksum of each PDF must be the one in the answers.

**Planted mistakes.** People confirm what they are shown too easily, and a whole page at once makes that worse. So a few lines of each list are made wrong: a reference cut or joined with the next, a heading on another level, a citation or link with another target. The page holds the wrong line and no sign of it; which ones they are stands only in the key:

```
python3 community/build_page.py plan-R1.json --answers answers.jsonl --pdfs FOLDER --out reading-R1.html --key planted-R1.jsonl
```

Keep the key away from readers, and out of the repository while anybody reads. `take-in --planted planted-R1.jsonl` then counts how many were found. A planted line that was confirmed gives no vote; one that was put right gives a vote for the true line.

Taking the files in:

```
python3 testset.py take-in --answers answers.jsonl --votes votes.jsonl --to new/ reading-R1.jsonl reading-R2.jsonl
```

It writes four files into `new/` and changes nothing else:

| File | Holds |
|---|---|
| `answers.jsonl` | with the corrections (one revision more), what readers added, and each status worked out again |
| `votes.jsonl` | the old votes and the new ones |
| `differences.jsonl` | what the third reader has to settle |
| `remarks.jsonl` | what the readers wrote about unclear rules |
| `planted.jsonl` | with `--planted`: each planted mistake, found or not |

and prints minutes for each kind, with and without a proposal.

**How an answer without a proposal becomes a vote.** It is joined to the answer on file that is most like it (citations: same page, same words, in their order). Alike in every part that is scored: `same`. Letters and digits are compared, not spaces, hyphens or line ends. Anything else: `wrong`, and a line in `differences.jsonl`. An answer on file that the reader did not give gets `wrong` too, one that is not on file is added with one vote. All of them are votes with `saw: nothing`.

**The clock** runs from the moment a page's list is shown to the click; the time of lines confirmed together is shared among them, and each vote says how many they were (`together`). It stands still after 5 minutes without a movement. Changing an answer adds its time.

**Not made yet:** the page for the third reader, who sees both answers. It can only be tried when there are differences.

## Where the work is kept on the public pages

In the browser only, under `hardpapers-work/1/<paper>`: one record for each paper, whatever the version of the site. Every answer knows the revision it speaks of, and whether it was sent. When a new version has changed an answer, it is asked again with the words "changed since you answered: look again", and what was said before is kept. Records of the releases up to 0.1.4, which were kept apart for each version, are taken over at the first visit. Only what was not sent yet goes into the next issue. An answer line with `"again": true` was sent before and is repeated only because something new points to it. The code is in `community/page/work.js`, used by the correction page and by "My work".

## The saved file (`testset-reading/1`)

One JSON object a line: a header with the reader's number and the program they work on, the sittings, then the lines below. The public pages write no sittings and no `seconds`: how long somebody reads is not asked there. On a public page the header also says whether the person wants to be thanked by name: `"thanks": false`, or `"thanks": {"name": ..., "github": ..., "tool": ...}` with a name or a GitHub user name, or both.

| `type` | Holds |
|---|---|
| `vote` | a line of [votes](../schema/votes.schema.json) |
| `correction` | the corrected content of the item before it, or the verdict `none`; `regions` in the PDF's own units |
| `answer` | what the reader gave without a proposal, or added; `own:ref:3` in a target means the reader's own reference 3 |
| `list` | "nothing is missing" |

No name and no e-mail address: the page refuses an answer that holds an e-mail address.
