# Changes

Which answers changed from one version of the data to the next: `data/changes.jsonl`, explained in [versions](docs/versions.md).

## 0.1.13, 2 January 2027: the website only, data 0.5 as before

- Checking a paper, and the practice, are now in six languages. What you save is the same in every language.
- Check writes the authors as the page of the paper does: "Yang Liu". In grey after it stands which part is the family name, as that is part of the answer.

## 0.1.12, 2 January 2027: data 0.5, rules 0.6, scorer 0.6

- The page of each paper is now in six languages.
- "Report a problem" on the page of each paper: one click takes the answer and its place along. A report changes no answer and does not count as a check.
- Where a table stands counts only once people have confirmed the place itself, not when they have confirmed its cells.
- The note of the Chinese paper says exactly what we cover on page 8: of the birth dates only year and month are printed.
- The results on the page Tools were scored again with this scorer, from the same outputs.

## 0.1.11, 2 January 2027: the website only, data 0.4 as before

- The site in six languages: English, French, German, Spanish, Italian and Chinese. It follows the language of the browser; the menu with the globe changes it. Looking at a paper and checking it are still in English. Translated by a language model, not yet checked by speakers.

## 0.1.10, 1 January 2027: the website only, data 0.4 as before

- Papers: every paper in one row, with its hard place, its difficulties and their pages, and the number of answers in each part. Filters stand in the heads of the columns.
- Ten examples instead of five, with the text that a tool should give under each picture.
- "Add a hard paper" asks why it is hard, in your own words. They are kept word for word.
- Look and Check: a menu shows the list of one page only, or of the page you are on.
- Check: an opened answer is one piece and comes whole into view. Buttons say in words what they do, and none covers what you write. Several works under one number stand once, each on its line.

## 0.1.9, 1 January 2027: the website only, data 0.4 as before

- Start page: it begins with the goal of the test set and how it is made together. The three ways to contribute come first. The five examples stand lower, as one block with tabs; each says why it is hard and which papers we look for, and shows under both pictures the text that one gets.
- One colour for each kind of thing, the same on the page, in the list and on the tabs. What you choose is shown whole.
- The card of a figure, a table or an equation shows everything at once: its picture, the whole caption and every place that mentions it.
- Look and Check keep your place when you change from one to the other. A pencil on each item leads from Look to its correction.
- "Checked" means the same on every page: two people have said that an answer is right, of a table both its place and its cells. What one person has checked so far is said beside it.
- The part of a Chinese paper that we cover in our pictures now says that the cover is ours, and what is under it.

## 0.1.8, 1 January 2027: data 0.4, rules 0.5, scorer 0.5

- The title page field by field (title, journal, dates, licence, abstract and more) and the keywords: new answers and rows of their own. A field that is not printed is named as such and not counted.
- Mentions: four places in the text that name a figure or equation without a number, as answers that a program may give or not. A mention of something outside the paper says what kind of thing it names.
- The page for checking a paper and the page for looking at it show the same cards, one for each thing: a figure with its caption and the places that mention it, a reference with its citations, the title page as one table. One button says that a whole card is right; any single answer in it can be said wrong. "Undo" takes the last step back, and "Send" says what will be sent.
- The page Papers says in words how many answers are checked, without rings.
- The results on the page Tools were scored again with these answers, from the same outputs. For this the scorer has the option `--output-edition`: an output made with earlier data is accepted if the PDF of every paper is the same file, and the card says so. Where an output holds nothing of a kind and its developer was not asked, the card says "nothing in the output".

## 0.1.7, 1 January 2027: data 0.3, rules 0.4, scorer 0.4

- Results of tools: an author sends the output of the tool, we score it again with the same command, and a few figures stand on the page Tools, with the card and the output behind them. The card is a picture: one bar for each part, the languages beside it, and behind each bar every fault with a piece of the page and a link to its place. The same for every tool, no ranking, no overall mark. With several versions a ring on the bar shows each earlier one.
- "Provisional": as long as an answer counts that no person has confirmed, every result says so, with how many are confirmed. It ends by itself.
- The card begins with a few lines: references, citations, headings, links, figures, tables, equations, over all papers and by language. Rows without a figure are folded at the end of the table; none is taken out.
- The scorer: a link may name a scheme (also a plate, box, algorithm or video) by kind and number: "scheme 1" is not "figure 1".
- The scorer: the printed number of a reference is scored in a row of its own, with a row for wrong ones. It never changes whether the reference is right. A wrong number sends citations to the wrong entry.
- Every fault of a scored output stands in `faults.json`, with its place on the page, the printed words and what the program gave.
- The start page says who made this.
- The page for checking a paper fills the window, and its address follows the part and the page you look at.
- One order of the parts of a paper everywhere: about the paper, structure, figures, tables, equations, references.
- A link can lead to one answer: `papers/exa001.html#exa001-cit-0002` opens the paper there.
- The pages Papers and Tools can be narrowed by labels: a click shows only these, Alt and a click hides them.
- The page Contributors: the name of a person and the tool they develop stand apart; the tool leads to its place on the page Tools.
- E-mail addresses printed in the papers are no longer in the text of our checking pages: "[e-mail]" stands there. The PDFs are unchanged.
- The start page says in one line what this is, and shows five hard places before and after: what programs often read, and what is printed.
- The page "Add a tool" says what happens next, what is not listed, and how an entry is changed or removed.

## 0.1.6, 1 January 2027: data 0.3, rules 0.3, scorer 0.3

- A new page for checking a paper: one tab for each part, the same top bar as every other page, and a switch between looking and checking.
- Answers you gave on the pages of 0.1.3 or 0.1.4 are still there. Where one of ours changed since, yours is set aside and marked "Changed since you answered: look again".
- A second look at all answers, by the same AI that drafted them, so it confirms nothing: 108 answers corrected, 98 of them only in a frame; the titles of the five papers added as headings that a program may give or not.
- Every tool says whether it uses AI to read the paper, and whether the PDF leaves the user's computer: in the form, in the list, as a filter, and on the card (`ai` in `info.json`). It is a fact, no rank. A tool that was listed before says "not stated yet".
- A sixth paper, in Chinese: 106 draft answers.
- A page in Simplified Chinese says what the site is and how to take part.
- A browser can keep a page for some minutes after a new release. The page now notices and shows "New version: reload". It asks only this website, and your answers stay.
- The page Papers is redrawn; Tools is a list, and "Add a tool" has a page of its own; a movable line stands between a paper and its answers; icons say what they do when you point at them.
- **One kind of paper.** An answer counts once two people have confirmed it, in every paper, also in those that 0.1.4 called examples: what makes an answer trustworthy is the two people, not the group of its paper. What we prepared ourselves is marked, and for a tool whose author also works on this test set it is never "given by others".
- **All languages.** A tool listed here is meant for papers in every language, is scored on all papers, and can leave out none. The card shows the figures over all languages first, then by language. A group of papers that an output leaves out is no longer "not run" but missed.
- The list of faults (`faults.tsv`) names no fault in a part that the program does not do.
- Scorer 0.3: it accepts either entry where the number of a citation and the names before it lead to two different entries.
- A work printed in two languages is one reference: the whole entry or either language alone is right.
- Rules written down: a data set in the list is a reference; a citation inside an entry or a note must be given, one inside a drawing may; a star that nothing explains means "unknown".

## 0.1.5, 1 January 2027: the website only, data 0.2 as before

- Three ways to take part, named by what they are for: add a hard paper, check answers, bring your tool. An AI is only a tool for the first.
- The page "Add a paper": one form, for a DOI alone, for answers by hand, or for answers that your AI prepared.
- The overview's outline says what stands behind each line, the tabs stay in view, and there is a switch for light and dark.
- The pages for checking a paper are the same as in 0.1.4, so that nobody's answers kept in the browser disappear. They follow the browser's light or dark, not the switch.
- Every page says which site and which data you are looking at ("Site 0.1.5 · Data 0.2"), except the pages for checking a paper; those get it with 0.1.6.
- The first tool stands in the list, at its author's request, as any other would. A tool without results says "none yet".
- Repaired: the smallest sample file on the page "Score" named data 0.1.1, so the check refused it with the answers of 0.1.4.

## 0.1.4, 1 January 2027: data 0.2, rules 0.2, scorer 0.2

- Checking a paper starts at once, without a start screen and without questions about you.
- The page Papers: filters in the left column.
- Figures: the pictures themselves, with their frame and number. Tables: where they stand, apart from what their cells say. 18 figures in the five papers, as drafts.
- Data, rules and scorer have their own numbers, and a script lists every answer that changed. The frame of one table was corrected.
- Nobody is asked on which program they work.
- After a dispute an answer counts only if somebody who works on no listed tool agrees with it.
- All five papers are now examples: none of them ever counts in a result.
- `data/votes.jsonl` is published from now on. It is empty: nobody has voted yet.
- The form for a tool can be filled from its address.

## 0.1.3, 1 January 2027

- The page Tools: tools whose authors say what they read and link to their own results. No figure, no ranking. A form to list yours.
- The page Contributors: people and tools are thanked there, only if they ticked the box "Thank me publicly". The same box is on every form and in the instructions for an AI.
- The scorer writes the card also as one web page, `card.html`, for your own website.
- Tabs at the top and an outline at the left of every page.
- Draft answers for the whole structure of the five papers: also citations, links, equations, notes, page numbers, title, authors and affiliations. One wrong letter in a given answer was corrected (Cossío).
- One list of the parts of a paper in six groups, `data/parts.json`, and one list of names for the difficulties, `data/difficulties.json`.

## 0.1.2, 1 January 2027

- A new start page and a new look for all pages.
- The page Papers: all papers with a picture of the hardest place, search and filters, and what is still missing.
- Correcting a paper: a paper that came with a case says that only the given cases are shown; the saved file has a name that a GitHub issue accepts.

## 0.1.1, 1 January 2027

- An example of a case on the start page.
- The first given cases: five places in one more paper, prepared by an AI in a test of our instructions. They wait for two people to confirm them.
- The real papers can be corrected on the website; you send your corrections as a GitHub issue.
- The instructions for an AI, repaired where the test agent had to guess. A reference may have several DOIs.
- The practice page: simpler, and it says plainly what was wrong.
- `data/papers.json`: the papers with journal, year, licence, difficulties, counts and a picture of the hardest place, made from the answers.
- The scorer knows cases and who gave them: the "Challenge" figure, with its rule and its weak points in docs/scoring.md. A list of contributors.

## 0.1.0, 1 January 2027: first preview

- Four real papers with draft answers (references, headings, captions). No person has checked them.
- Two ways to add a case: a form for which a DOI is enough, and instructions for an AI, with a check of the file.
- The correction page, to practise on invented papers.
- The scorer, the formats, the definitions, and a small invented edition with two libraries.

Not there yet: correcting the real papers on the website, a figure on the card for contributed cases, the list of contributors, validated answers.
