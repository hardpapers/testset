"""One question to the author of every program: does it use AI to read the paper? The same words in the list of tools and on a card.

It is a fact about a program like its version: no warning, no rank, and no figure depends on it."""

USES = {"no": ("No AI", "fixed rules only"),
        "trained": ("Trained model", "gives the same answer each time"),
        "generative": ("Generative AI", "a language or vision model; its answer can change")}
LEAVES = {"no": "the PDF stays on the user's computer", "yes": "the PDF leaves the user's computer", "choice": "the user chooses whether the PDF leaves the computer"}
ASKED = ("uses", "model", "pdf_leaves")


def problems(said):
    """What is missing or wrong in {"uses", "model", "pdf_leaves"}."""
    found = []
    if said.get("uses") not in USES:
        found.append(f"`uses` must be one of: {', '.join(USES)}")
    if said.get("pdf_leaves") not in LEAVES:
        found.append(f"`pdf_leaves` must be one of: {', '.join(LEAVES)}")
    model = said.get("model")
    if said.get("uses") in ("trained", "generative") and not (isinstance(model, str) and model.strip()):
        found.append("`model` is missing: name and version of the model")
    if said.get("uses") == "no" and "model" in said:
        found.append("`model` is given, but `uses` says no")
    return found + [f"{k!r} is not known" for k in said if k not in ASKED]


def words(said):
    """(what it uses, the rest) in words; None: nobody was asked or nobody answered."""
    if not said:
        return "AI: not stated yet", ""
    name, about = USES[said["uses"]]
    return name, "; ".join([about, *([said["model"]] if "model" in said else []), LEAVES[said["pdf_leaves"]]])
