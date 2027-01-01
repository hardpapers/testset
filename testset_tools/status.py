"""The status of an item, worked out from its votes. Rules: docs/definitions/00-common.md."""


def _name(program):
    return " ".join(program.lower().split())


def derive(item, votes, case=None):
    """draft, confirmed, validated or disputed. Votes stand in the order in which they were given.

    case: the case it was given in. Then the giver, and everybody who works on the giver's program, has no vote."""
    if case:
        votes = [v for v in votes if v["who"] != case["by"] and (case["program"] == "none" or _name(v["program"]) != _name(case["program"]))]

    def agrees(v):
        if v["vote"] == "cannot tell":
            return item["verdict"] == "optional"
        return v["vote"] == "same" and v["rev"] == item["rev"]

    last = {}
    for v in votes:
        last[v["who"]] = v
    contested = not all(map(agrees, votes))  # somebody disagreed at some time, so the votes had to be compared
    for_it, before_seeing, against, free = set(), set(), set(), False
    for v in last.values():
        voter = v["who"] if v["program"] == "none" else "program " + v["program"]
        if agrees(v):
            for_it.add(voter)
            free = free or v["program"] == "none"
            if v["saw"] != "votes":
                before_seeing.add(voter)
        else:
            against.add(voter)
    needs_free = item["type"] == "match" and item.get("group") in ("lookalike", "damaged")
    enough = len(for_it) >= 2 and (len(before_seeing) >= 2 or contested)
    if enough and len(for_it) > len(against) and (free or not needs_free):
        return "validated"
    if against:
        return "disputed"
    return "confirmed" if for_it else "draft"
