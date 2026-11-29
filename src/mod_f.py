"""Module F: cable layout (minimum spanning forest of the component containing HQ)."""
from .common import MinHeap


def kruskal(nodes, roads, blocked=()):
    """Primary. roads = (no, u, v, minutes, cable). Edges sorted by (cable, road_no)."""
    par = {x: x for x in nodes}
    finds = unions = ex = 0

    def find(x):
        nonlocal finds
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]; finds += 1
        finds += 1
        return x

    es = sorted((r for r in roads if r[0] not in blocked and r[1] in par and r[2] in par), key=lambda r: (r[4], r[0]))
    pick, tot = [], 0
    for no, u, v, _, c in es:
        ex += 1
        a, b = find(u), find(v)
        if a != b:
            par[a] = b; unions += 1; pick.append(no); tot += c
    return {"roads": pick, "cost": tot}, {"ops": ex + finds + unions, "edges": ex, "finds": finds, "unions": unions}


def prim(nodes, roads, blocked=(), start=0):
    """Baseline: binary-heap Prim from start over its component."""
    adj = {x: [] for x in nodes}
    for no, u, v, _, c in roads:
        if no in blocked or u not in adj or v not in adj:
            continue
        adj[u].append((v, c, no)); adj[v].append((u, c, no))
    seen, h, pick, tot, ex = {start}, MinHeap(), [], 0, 0
    for v, c, no in adj[start]:
        h.push((c, no, v))
    while len(h):
        c, no, v = h.pop()
        if v in seen:
            continue
        seen.add(v); pick.append(no); tot += c
        for w, c2, n2 in adj[v]:
            ex += 1
            if w not in seen:
                h.push((c2, n2, w))
    return {"roads": pick, "cost": tot}, {"ops": ex + h.cmp + h.mov, "edges": ex, "queue": h.cmp + h.mov}
