"""Output invariants checked on every campaign decision."""
from . import mod_b


def load_ok(load, crates, W):
    by = {c[0]: c for c in crates}
    return len(set(load["ids"])) == len(load["ids"]) and all(i in by for i in load["ids"]) and sum(by[i][2] for i in load["ids"]) <= W


def route_ok(adj, route, src, dst):
    if not route or route[0] != src or route[-1] != dst:
        return False
    return all(any(w == v for w, _, _ in adj[u]) for u, v in zip(route, route[1:]))


def windows_ok(ids, ws):
    by = {w[0]: w for w in ws}
    s = sorted((by[i] for i in ids), key=lambda w: (w[1], w[2]))
    return all(a[2] <= b[1] for a, b in zip(s, s[1:]))


def cable_ok(nodes, roads, pick, blocked):
    avail = {r[0]: r for r in roads if r[0] not in blocked and r[1] in nodes and r[2] in nodes}
    if len(pick) != len(nodes) - 1 or any(p not in avail for p in pick):
        return False
    par = {x: x for x in nodes}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x

    for p in pick:
        a, b = f(avail[p][1]), f(avail[p][2])
        if a == b:
            return False
        par[a] = b
    return True


def order_ok(order, alarms):
    return sorted(order) == sorted(a[0] for a in alarms)
