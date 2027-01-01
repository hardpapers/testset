# Authors and their affiliations

**Edition 1:** scored, on every paper where such answers are validated. Until a group of papers has one, the card says "no validated items yet".

Two kinds of item, both only from what is **printed in the paper**: nothing is completed from outside knowledge, and nothing about a person is added.

## An affiliation

| Part | Rule |
|---|---|
| text | the whole address as printed, joined if it runs over several lines; without its mark, without a lead word such as "Address:", without e-mail, telephone and web page |
| mark | as printed: `a`, `1`, `*`, `†`; absent if none is printed. Raised or not makes no difference |
| page, regions | where it is printed |
| parts | optional: `institutions`, `departments` (lists), `city`, `country`; each only if printed |

- **One item for each different address.** The same address printed under several authors, or on a cover page and again on the first page, is one item, placed where it is printed first.
- **Joint units.** "River Institute (CNRI / Invented University), Southport" with one mark is **one** affiliation with two `institutions`. Two addresses with two marks are two, even on one line.
- **Several addresses under one mark**, joined by ";" or "and": one item, because the page does not separate them by a mark. Without any mark, two addresses joined by "and" are two items if each has its own town, else one.
- **Over several lines:** joined with a space; a word cut by a hyphen at the line end is put together.
- **No marks:** an item is what the page sets apart: a line, a block under an author, a sentence ("The authors are with ...").
- **Anywhere in the paper:** under the title, in a footnote of the first page, in a box, at the end, on a cover page.
- The address of the publisher, an editor or a reviewer has the verdict `none`. A member list of a consortium at the end is not a list of authors, unless the byline says so.
- **"The list is complete"** (`of: affiliation`): no address of an author is missing.

```
{"type":"affiliation","id":"p002-aff-0001","paper":"p002","rev":1,"verdict":"required","status":"validated","page":3,"mark":"a",
 "text":"Faculty of Invented Law, Invented University, 12 Mill Street, Northtown, Inland",
 "parts":{"institutions":["Invented University"],"departments":["Faculty of Invented Law"],"city":"Northtown","country":"Inland"}}
{"type":"author","id":"p002-aut-0001","paper":"p002","rev":1,"verdict":"required","status":"validated","page":1,
 "name":{"family":"Vale","given":"Mira"},"marks":"a,b,*","to":["p002-aff-0001","p002-aff-0002"],"corresponding":true}
```

The street and the postcode belong to the text and have no part of their own.

**Parts.** `institutions` are the bodies named as such: a university, a hospital, a company, a national research body, an academy. `departments` is everything inside or between them: faculty, department, laboratory, group, a joint laboratory with a name of its own ("RIVERLAB, Invented University": `departments` RIVERLAB, `institutions` Invented University). A ministry or another authority that only says whose the institution is ("Invented Medical University **of the Ministry of Health**") stays in the text and is no part.

## The same thing printed in two forms

One author is one item and one address is one item, also if the page prints it twice **in another form**. The form printed first is the item; the others stand in `also`, each with its page, its text or name, its mark and its parts:

```
{"type":"affiliation", ..., "page":1,"mark":"1","text":"河流大学桥梁学院，北城 100000",
 "also":[{"language":"en","page":9,"mark":"1","text":"School of Bridges, River University, Northtown 100000"}]}
{"type":"author", ..., "name":{"family":"河","given":"一"},"also":[{"language":"en","page":9,"name":{"family":"He","given":"Yi"}}]}
```

- **Two languages:** the byline and the addresses once more in English. Give each second form its `language`. Who is who follows from the order and the marks, not from knowing the names: two bylines with as many names in the same order are settled, also if the second addresses are not. Only what stays unsettled becomes items of their own with the verdict `optional`; a program that reads nothing but those has then read no required name. A co-author spelled the same in both bylines needs no `also`.
- **A fuller form of one address:** "Invented University" under the name, "Department of Rivers, Invented University, 12 Mill Street" in the contact line. Only if the longer one holds everything the shorter one says, and both are printed for the same author. Two departments of one university are two addresses, also if the short form (or the translation) is the same for both; a program that gives that short form once has then read both.
- **Two addresses in one language, joined into one in the other:** the joined text stands in the `also` of each.
- A program that gives **one** form loses nothing; one that gives **both** gains nothing and loses nothing: the second is set aside, also if it is misread, as long as half of it is there; a third reading of the same form is not. Text, mark, page and parts are judged by the form that was read best. `compare` names a **language** that was right before and is lost while the other is still read; a fuller form given for a shorter one is no loss.
- **Two forms run together into one text** ("河一 (He Yi)") are misread: the name is missed and 1 wrong; the address is found and its text wrong.

## An author

One item for each author, in the printed order.

| Part | Rule |
|---|---|
| name | `family` and `given` as printed, or `name` for a group; without marks, degrees and titles |
| to | the affiliations of this author, in the order of the marks; empty if the page shows none |
| link | `unknown` if the page prints addresses but nothing says which is this author's; `to` is empty then, and what a program gives is neither right nor wrong |
| to_optional | affiliations a program may join to this author or not: "on leave from", or the unsettled ones if others in `to` are sure |
| corresponding | left out means no. `true` if the page says so, in either language: by words, an envelope, or a mark that is explained as such or leads to a contact line; `unknown` if a sign is there and nothing explains it, or if every author has an e-mail and no words say more: then neither right nor wrong. A `*` that nothing explains is `unknown`, also if exactly the authors who have it have an e-mail address: it is never guessed from an address. `unknown` also if the PDF names the person only in a place that our pictures cover: nobody can check it on our pages, and a program that gives the right name must not be counted wrong |
| page | where the name stands in the byline |

- The mark decides, not what is likely. A mark without an address, or an address no author has a mark for, stays unjoined.
- **One address and no mark:** all authors belong to it. **An address under each author:** that author belongs to it. **Two authors above one address:** both. **No marks, and several addresses that the page does not give to anyone:** `link: unknown`.
- **An address in two pieces:** a full address for all, and a footnote "† Department of Bridges" for one: two items, and that author belongs to both.
- The same author named again in a short title or a citation box is not a second item.
- **A long collaboration:** the authors printed in the byline are items; if only the group is printed there, the group is one author. For more than 100 authors, a part of the list may be validated; the rest is set aside until then.

## Kept apart: notes about authors

"Present address", "deceased", "these authors contributed equally", a contact line: these are [notes](notes.md) with `where: author`. `says` names the kind (`present-address`, `deceased`, `equal-contribution`, `corresponding`, `contact`, `other`) and `authors` the persons meant. They are no affiliations: a present address given as one is wrong where the list of affiliations is complete, else set aside.

- **The words decide, not the mark.** "Now at River Institute, Southport" is a present address also if its mark is a number like those of the addresses, and also if it is the author's only mark; `to` is then empty.
- **"On leave from River Institute, Southport":** a note (`other`) **and** an affiliation, in the author's `to_optional`, because it does say where the author belongs. The affiliation is `optional`, unless another author belongs to it. Giving it or not costs nothing.

**Marks that lead to no address** (`*` for the corresponding author, `†` for equal contribution, an envelope) stay in the author's `marks` as printed and never lead to an affiliation. If the text behind such a mark *is* an address and nothing more ("* Address: ..."), it is an affiliation. **ORCID** signs and numbers are no part of the name, the marks or the address; they have an answer of their own in the [metadata](metadata.md).

**E-mail addresses and telephone numbers are not copied into the answers.** Where one is printed, the text has `[e-mail]` or `[number]` (telephone and fax), and the item says that a contact line is there and where. The check refuses a file that holds an e-mail address, and the list of faults hides those that a program gives.

## What is right

Four things, each on rows of its own:

1. **Found.** An affiliation is found if the program gives one whose text has a similarity of 0.50 or more; each given text stands for the answer it is most like. A second copy of an address (0.80 or more) is set aside, because many programs give one for each author: at most one for each author given and one more, for each printed form; the others are wrong. If two addresses look the same because both lost their department, the mark tells them apart.
2. **Text.** Of those found: similarity 0.80 or more. Also mark and page, one row each; copies of the same form with different marks make the mark wrong, so giving all of them does not pay. E-mail, telephone words, the mark and words such as "Address:" or "On leave from" in front do not count.
3. **Joined to the right authors.** An author read in two languages counts once: a pair is right if either reading has it, and each wrong pair of either reading is wrong once. Corresponding authors likewise. Each pair (author, affiliation) is one thing. *Right* is counted of the pairs whose author and affiliation were both read; *wrong* of all pairs given between them. Pairs left out because the author or the address was not read have their own row.
4. **Parts.** Of the affiliations found: each institution and department (0.80), the city and the country (same letters). A part given but **not printed**, such as a country the program knows, is wrong.

Beside them: authors right, one by one (same family name; the initials given must be among those printed, so "Rousset b" for *Marc Rousset* is wrong; two given names both spelled out must be alike, so *Wen Wang* is not *Wei Wang*; a digit or a sign such as * or † left in the name is wrong; hyphens, spaces and "Jr." make no difference; of a group's name the part beside "Collaboration" must fit), authors in the printed order (of the required authors, the longest row that is in order, so one author moved costs one), corresponding authors (of the authors read).

| Error | Costs |
|---|---|
| Address not given | 1 missed; its pairs are not counted again |
| Two addresses run together | 1 missed at least, and the text of the other is wrong |
| Address cut at a line end | found if half of it is there, text wrong; the other piece given as an address of its own is 1 wrong |
| The mark "b" taken for a citation or an exponent | the pair is missing |
| A mark kept in the name | the author is missed and 1 wrong |
| Present address or publisher's address given as affiliation | 1 wrong |

**A program without this feature** says so in the header of its output (`"affiliations":"no such feature"`): the card prints these words and counts nothing as wrong. In `compare` a feature that both outputs lack is not looked at.

**Reading affiliations without names of authors:** the pairs need the authors in `metadata.authors`; without them all pairs are "left out", and the addresses still count.

## Hard kinds

Each has a name, so that papers can be chosen for it: `aff-marks-letters`, `aff-marks-numbers`, `aff-marks-signs`, `aff-marks-not-raised`, `aff-no-marks-shared`, `aff-under-each-author`, `aff-several-marks`, `aff-in-footnote`, `aff-at-end`, `aff-on-cover`, `aff-two-columns`, `aff-collaboration`, `aff-broken-lines`, `aff-other-script`, `aff-scan`, `aff-joint-unit`.

## Cannot tell

Which of two addresses belongs to an author when the marks are missing or printed twice; whether a line names a second institution or a department. Then `optional`.
