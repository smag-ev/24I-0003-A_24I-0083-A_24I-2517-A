"""Independent reference methods (kept apart from the implementation under test)."""
from itertools import combinations


def knapsack_value(crates, W):
    best = [0] + [0] * W
    for _, _, w, v, _, _ in crates:
        for c in range(W, w - 1, -1):
            best[c] = max(best[c], best[c - w] + v)
    return best[W]


def floyd(pen, roads, blocked=()):
    INF = float("inf")
    n = len(pen)
    d = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for no, u, v, m, _ in roads:
        if no in blocked:
            continue
        d[u][v] = min(d[u][v], m + pen[v]); d[v][u] = min(d[v][u], m + pen[u])
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def max_windows(ws):
    best = 0
    for r in range(len(ws) + 1):
        for c in combinations(ws, r):
            s = sorted(c, key=lambda w: w[1])
            if all(a[2] <= b[1] for a, b in zip(s, s[1:])):
                best = max(best, r)
    return best


def mst_cost(nodes, roads):
    """Boruvka-free simple check: repeatedly add the cheapest edge leaving the tree (Prim, O(VE))."""
    nodes = list(nodes); seen = {nodes[0]}; tot = 0
    while True:
        cand = [r[4] for r in roads if (r[1] in seen) != (r[2] in seen) and r[1] in nodes and r[2] in nodes]
        if not cand:
            return tot
        c = min(cand)
        e = next(r for r in roads if r[4] == c and (r[1] in seen) != (r[2] in seen) and r[1] in nodes and r[2] in nodes)
        seen.add(e[1] if e[2] in seen else e[2]); tot += c


def urgency_order(alarms):
    pend, t, out = sorted(alarms, key=lambda a: a[1]), None, []
    t = pend[0][1] if pend else 0
    left = list(alarms)
    while left:
        avail = [a for a in left if a[1] <= t]
        if not avail:
            t = min(a[1] for a in left); continue
        a = min(avail, key=lambda a: (-a[2], a[1], a[0]))
        out.append(a[0]); left.remove(a); t += 1
    return out


def occurrences(text, pat):
    return [i for i in range(len(text) - len(pat) + 1) if text[i:i + len(pat)] == pat]


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def closest(pts):
    return min((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 for i, a in enumerate(pts) for b in pts[i + 1:])
