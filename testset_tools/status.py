"""The status of an item, worked out from its votes. Rules: docs/definitions/00-common.md."""


THE_TEST_SET = "this test set"  # the giver of what the makers of this set prepared, and of everybody who works on a tool with `test_set` in the list of tools


def of_place(table):
    """Where a table stands is a question of its own: a draft until somebody votes on it, whatever is known about the cells."""
    return table.get("place", {}).get("status", "draft")


def program(x):
    """The listed tool this person works on, in small letters; None if nothing is known: then they are like anybody."""
    name = " ".join(x.get("program", "none").lower().split())
    return None if name in ("none", "not stated", "") else name


def derive(item, votes, case=None):
    """draft, confirmed, validated or disputed. Votes stand in the order in which they were given.

    case: the case it was given in. Then the giver, and everybody who works on the giver's program, has no vote."""
    if case:
        votes = [v for v in votes if v["who"] != case["by"] and (program(case) is None or program(v) != program(case))]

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
        voter = "program " + program(v) if program(v) else v["who"]
        if agrees(v):
            for_it.add(voter)
            free = free or program(v) is None
            if v["saw"] != "votes":
                before_seeing.add(voter)
        else:
            against.add(voter)
    needs_free = item["type"] == "match" and item.get("group") in ("lookalike", "damaged")
    enough = len(for_it) >= 2 and (len(before_seeing) >= 2 or contested)
    if enough and len(for_it) > len(against) and (free or not (needs_free or contested)):
        return "validated"
    if against or enough and contested and not free:  # people of listed tools alone settle no dispute
        return "disputed"
    return "confirmed" if for_it else "draft"
