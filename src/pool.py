"""Pooled and synthetic instances (statement Section 4.3)."""
import random


def _need(out, n, what):
    if len(out) < n:
        raise ValueError(f"pool of {what} has {len(out)} < {n} elements: load more cases (--pool)")


def pool_crates(cases, n):
    out = []
    for cv in cases:
        out += cv["crates"]
        if len(out) >= n:
            break
    _need(out, n, "crates")
    return [(i + 1,) + c[1:] for i, c in enumerate(out[:n])]


def pool_windows(cases, n):
    out = []
    for i, cv in enumerate(cases):
        out += [(0, s + 1440 * i, f + 1440 * i, v) for _, s, f, v in cv["windows"]]
        if len(out) >= n:
            break
    _need(out, n, "windows")
    return [(i + 1,) + w[1:] for i, w in enumerate(out[:n])]


def pool_alarms(cases, n):
    out, shift = [], 0
    for cv in cases:
        out += [(0, t + shift, p) for _, t, p in cv["alarms"]]
        shift = max(a[1] for a in out) + 1
        if len(out) >= n:
            break
    _need(out, n, "alarms")
    return [(i + 1,) + a[1:] for i, a in enumerate(out[:n])]


def pool_sites(sites_by_case, n):
    out = []
    for i, s in enumerate(sites_by_case):
        out += [(x + 1000 * (i % 100), y + 1000 * (i // 100)) for x, y in s]
        if len(out) >= n:
            break
    _need(out, n, "sites")
    return out[:n]


def synthetic_graph(V, seed, extra=2):
    """Connected: random spanning tree plus extra*V roads; minutes 1..60; penalties {0,1,2,4,6}."""
    r = random.Random(seed)
    pen = {i: r.choice([0, 1, 2, 4, 6]) for i in range(V)}
    roads = []
    for v in range(1, V):
        roads.append((len(roads), r.randrange(v), v, r.randint(1, 60), r.randint(1, 100)))
    for _ in range(extra * V):
        u, v = r.sample(range(V), 2)
        roads.append((len(roads), u, v, r.randint(1, 60), r.randint(1, 100)))
    return pen, roads
