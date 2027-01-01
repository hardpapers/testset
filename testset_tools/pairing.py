"""One-to-one pairing: as many pairs as possible, and among those the best total."""
NO_PAGE = -10 ** 9  # of a "none" that speaks of the whole paper


def best_pairs(edges):
    """edges: {(i, j): weight >= 0}. Returns the chosen (i, j), sorted."""
    chosen = []
    for group in _groups(edges):
        left = sorted({i for i, _ in group})
        right = sorted({j for _, j in group})
        if len(group) == 1:
            chosen += group
            continue
        small = _enough(group, left, right)
        if len(small) < len(group):
            chosen += best_pairs(small)
            continue
        size = max(len(left), len(right))
        big = size * (max(group.values()) + 1) + 1
        cost = [[0] * size for _ in range(size)]
        at_left = {x: n for n, x in enumerate(left)}
        at_right = {x: n for n, x in enumerate(right)}
        for (i, j), weight in group.items():
            cost[at_left[i]][at_right[j]] = -(big + weight)
        for a, b in enumerate(_hungarian(cost)):
            if a < len(left) and b < len(right) and (left[a], right[b]) in group:
                chosen.append((left[a], right[b]))
    return sorted(chosen)


def _enough(group, left, right):
    """Of n things on one side each needs only its n best partners: 800 copies of one address are one small problem."""
    side, most = (0, len(left)) if len(right) >= len(left) else (1, len(right))
    best = {}
    for edge in sorted(group, key=lambda e: (-group[e], e)):
        mine = best.setdefault(edge[side], [])
        if len(mine) < most:
            mine.append(edge)
    return {e: group[e] for edges in best.values() for e in edges}


def nearest_only(edges, likeness):
    """Keep for each thing a program gives only the answers it is most like."""
    best = {}
    for (_, j), v in likeness.items():
        best[j] = max(v, best.get(j, 0))
    return {(i, j): w for (i, j), w in edges.items() if likeness[i, j] == best[j]}


def split(edges, likeness, truth, shown, settled, floor=None, copies=False):
    """What is really there comes first: (edges of the real answers, edges of those with the verdict "none").

    A "none" with a page speaks of that page only; one without speaks of the whole paper. A thing belongs to it from the
    start if it is more like it than like any real answer (unless the "none" has no page and the thing stands on the page
    of a real one that it is like enough: floor); or if it is as like, and on its very page while the real one is elsewhere.
    Below the floor a thing is no "none" at all. Only settled ones take anything away. Of all the rest a "none" gets what the real answers leave, see real_first().
    copies: a second copy of a real thing is usual, so it is no sign of a "none".
    """
    none = {i for i, t in enumerate(truth) if t["verdict"] == "none"}
    if not none:
        return nearest_only(edges, likeness), {}
    by_shown = {}
    for (i, j), v in likeness.items():
        if (i, j) in edges:
            by_shown.setdefault(j, []).append((i, v))
    held, open_to = set(), set()
    for j, near in by_shown.items():
        page = shown[j].get("page")
        here = {i for i, _ in near if page is not None and page in pages(truth[i])}
        most = max((v for i, v in near if i not in none), default=-1)
        for i, v in near:
            if i not in none or v < max(most, floor or 0) or page is not None and i not in here and truth[i]["page"] != NO_PAGE:
                continue
            if v > most:
                open_to.add((i, j))
                kept = floor is not None and i not in here and any(k in here and w >= floor for k, w in near if k not in none)
            else:
                kept = i not in here or any(k in here and w == most for k, w in near if k not in none)
                if i in here or not copies and (page is None or truth[i]["page"] == NO_PAGE):
                    open_to.add((i, j))
            if not kept and settled(truth[i]):
                held.add(j)
    real = {e: w for e, w in edges.items() if e[0] not in none and e[1] not in held}
    rest = {e: w for e, w in edges.items() if e in open_to}
    return (nearest_only(real, {e: likeness[e] for e in real}), nearest_only(rest, {e: likeness[e] for e in rest}))


def real_first(real, rest):
    """Pairs of the real answers, then those of the look-alikes with what is left."""
    pairs = dict(best_pairs(real))
    used = set(pairs.values())
    return {**pairs, **dict(best_pairs({e: w for e, w in rest.items() if e[1] not in used}))}


def may_be(none, s):
    """A look-alike with a page speaks of that page only; a thing given without a page may be on any."""
    return none["page"] == NO_PAGE or s.get("page") is None or s["page"] in pages(none)


def pages(t):
    """All pages on which an answer stands, in any of its forms."""
    return {t["page"], *(r[0] for r in t.get("regions", [])), *(f["page"] for f in t.get("also", []))}


def _groups(edges):
    """Pieces of the graph that do not touch each other, each as its own small problem."""
    parent = {}

    def root(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in sorted(edges):
        parent[root(("left", i))] = root(("right", j))
    groups = {}
    for i, j in sorted(edges):
        groups.setdefault(root(("left", i)), {})[i, j] = edges[i, j]
    return list(groups.values())


def _hungarian(cost):
    """Smallest total cost of a square table; returns the column of each row."""
    n = len(cost)
    far = 1 + 2 * sum(abs(x) for row in cost for x in row)
    u, v = [0] * (n + 1), [0] * (n + 1)
    row_of, way = [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        row_of[0], j0 = i, 0
        least, used = [far] * (n + 1), [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = row_of[j0], far, 0
            for j in range(1, n + 1):
                if not used[j]:
                    now = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if now < least[j]:
                        least[j], way[j] = now, j0
                    if least[j] < delta:
                        delta, j1 = least[j], j
            for j in range(n + 1):
                if used[j]:
                    u[row_of[j]] += delta
                    v[j] -= delta
                else:
                    least[j] -= delta
            j0 = j1
            if row_of[j0] == 0:
                break
        while j0:
            row_of[j0], j0 = row_of[way[j0]], way[j0]
    column = [0] * n
    for j in range(1, n + 1):
        column[row_of[j] - 1] = j - 1
    return column
