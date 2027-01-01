# Title and other metadata of the paper

**Edition 1:** every field below is scored apart, on every paper where such answers are validated. Title and DOI have rows of their own. The others stand together as "fields right, of those that the program reads", and one by one below it. A field that a program never gives has "nothing in the output" (or "no such feature", if its developer listed the fields that it reads) and costs nothing on the others.

What is **printed in this file** about the paper itself. Not what a database or the publisher's page says.

One field is one answer, with its place on the page. A field that is not printed is an answer too: "not printed".

| Field | What it is | Right if |
|---|---|---|
| title | main title, joined if it runs over several lines, without footnote marks; `title: subtitle` is accepted | similarity 0.80 or more with the title, alone or with its subtitle, or with the title in another language |
| title_other | the title in a second language | 0.80 |
| journal | full name of the journal, book or conference, in letters or in its sign | 0.80, with any of its printed languages |
| journal_short | short name, if printed for this paper itself (head, foot, "cite as"). In the list of references it does not count | 0.80 |
| year | of the issue; if only the copyright line has one, that one | the same number |
| volume, issue | as printed | the same number |
| pages | first and last page, or the article number | the same; 3014–15 is 3014–3015, and 060 is 60 |
| doi | the paper's own DOI, if printed anywhere in the file | letter for letter, as in [references](references.md) |
| article_kind | the words printed above the title or in the head ("Mitogenome announcement", "Updates") | 0.80 |
| publisher | the full name, or the name in the sign | 0.80, with either |
| open_access | are the words printed, in any language, or the sign of the open lock? | yes is given where it is so |
| licence | the licence named on the page, by words, short name, address or sign | the same licence. A version may be left out, and must not be added if none is printed |
| received, revised, accepted, published | the day, with the word beside it. A copyright year is no date of publication. Several revisions: the last one, and the others are accepted | the same day, as YYYY-MM-DD or as printed |
| keywords | as printed; each language is an answer of its own | one by one, each 0.80, in any order; one that is not printed is wrong. The field is right if all are there and no other |
| abstract | from its first to its last word, without the heading and the keywords, also if it has no heading; each language is an answer of its own | 0.80 |
| orcid | the 16 signs, beside their author. Only a green sign with a link behind it: "printed as a link" | the same 16 signs, beside the right author |
| email | that an address is printed for this author. **The address itself is never copied**, and no output should hold it | yes, beside the right author |
| corresponding | who is named as such, with the place | not counted here but with the [authors](affiliations.md), so that nothing is counted twice |

Authors are not here: one item for each author, see [authors and affiliations](affiliations.md).

- **Given and not the printed value:** missed and wrong. **Given though it is not printed:** wrong.
- **A value from elsewhere** (Crossref, the publisher's page, the PDF's own properties) is never wrong if the output says where it is from (`from`). It was not read on the page, so a printed field is then still missed.
- **Only one name of the journal is printed**, full or short, and a program gives it in the other field: neither right nor wrong there.
- A badge such as "Check for updates" is nothing.
- Funding is printed too. It is not asked for yet, since it needs rules of its own.
- A preprint of a published article: the metadata of the preprint.
- A PDF with several papers, or a page of another article at its start: the metadata of the paper that the file is about; say so in a note.
- "Dedicated to ..." and the running title are not titles.

**Cannot tell:** optional, and then neither right nor wrong: which of two printed names is the title (a series and a volume, for example); the sign of a society that is not called the publisher.

An older form of these answers, without `field`, holds title and DOI together; files that use it stay valid.
