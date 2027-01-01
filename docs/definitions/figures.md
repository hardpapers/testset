# Figures: the pictures

**Edition 1:** the place of a figure and its number are scored, on every paper where such answers are validated. Until a group of papers has one, the card says "no validated items yet". The [caption](captions.md) of a figure is scored by itself.

An item is one figure of the paper, as a reader would count it: a picture, diagram, scheme, plate, map or photograph with its own caption or number.

| Part | Rule |
|---|---|
| regions | the **frame** around the picture |
| page | page of the PDF file where the picture begins |
| kind | `figure`, `scheme`, `plate`, `box`, `algorithm`, `video`, `other`, as the paper calls it |
| label | the printed number, as in the [caption](captions.md): `3`, `S2`, `Extended Data 1` |
| caption | the caption it belongs to |

## The frame

- It holds **the whole picture**: axes, their titles and numbers, legend, scale bar, and the letters a, b, c of its panels.
- It does **not** hold the caption.
- **All panels on one page stand in one frame.** A panel is no item of its own.
- A picture over two columns has one frame. A picture that goes on on the next page has one frame on each page.
- Notes printed inside the picture stay in the frame. They are [notes](notes.md) with `where: figure`.
- **No figures:** the logo of the journal or the licence, a photograph of an author, an ornament, a formula, a table printed as a picture (that is a [table](tables.md)).
- A few points more or less do not matter.

## What is right

- **Found:** on the right page, the frame of the program and the frame of the answer share **at least half**: the area common to both, divided by the area that both cover together. For a figure on two pages either page is enough, and the frame on the other page costs nothing.
- **Close:** they share at least three quarters. Shown on a line of its own.
- **Number right**, for the figures found: the number the program gives, or the number of the caption it names. Kind is not compared: many programs call everything a figure.

| Error | Costs |
|---|---|
| Figure not given | 1 missed |
| Right number, but the frame shares less than half | 1 missed, nothing more |
| Every panel given as a figure | 1 missed, and 1 wrong for each panel, unless one panel is at least half of the figure |
| A logo or a formula given as a figure | 1 wrong |
| Wrong number | the figure is found; 1 on the line "number right" |

**The picture itself is not compared.** Programs save pictures in different sizes and colours; whether the file is good to look at is not measured.

**Cannot tell:** whether a drawing without number and caption is a figure.
