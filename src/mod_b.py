"""Module B: route planning on the directed cost graph (minutes + penalty of destination)."""
from .common import MinHeap


def build(pen, roads, blocked=(), mscale=lambda m: m):
    """adj[u] = sorted list of (v, cost, road_no); roads = (no, u, v, minutes, cable)."""
    adj = {i: [] for i in pen}
    for no, u, v, m, _ in roads:
        if no in blocked:
            continue
        m = mscale(m)
        adj[u].append((v, m + pen[v], no))
        adj[v].append((u, m + pen[u], no))
    for l in adj.values():
        l.sort()
    return adj


def _path(par, t):
    p = []
    while t is not None:
        p.append(t); t = par[t]
    return p[::-1]


def dijkstra(adj, s, t=None):
    """Primary: cheapest costs from s (binary heap, lazy deletion)."""
    dist, par, h = {s: 0}, {s: None}, MinHeap()
    h.push((0, s))
    vis = rel = ed = qop = 0
    done = set()
    qop += 1
    while len(h):
        d, u = h.pop(); qop += 1
        if u in done:
            continue
        done.add(u); vis += 1
        if u == t:
            break
        for v, c, _ in adj[u]:
            ed += 1
            rel += 1
            if v not in dist or d + c < dist[v]:
                dist[v] = d + c; par[v] = u
                h.push((d + c, v)); qop += 1
    res = {"dist": dist, "route": _path(par, t) if t in dist else None, "cost": dist.get(t) if t is not None else None}
    return res, {"ops": ed + qop, "visited": vis, "edges": ed, "relax": rel, "queue": qop, "heap_cmp": h.cmp}


def bfs(adj, s, t=None):
    """Baseline: level-order exploration, neighbours ascending; fewest-roads route and reachable set."""
    par, lvl, q, i, ed = {s: None}, {s: 0}, [s], 0, 0
    while i < len(q):
        u = q[i]; i += 1
        for v, _, _ in adj[u]:
            ed += 1
            if v not in par:
                par[v] = u; lvl[v] = lvl[u] + 1; q.append(v)
    route = _path(par, t) if t in par else None
    return {"reach": set(par), "route": route, "hops": lvl.get(t)}, {"ops": ed + len(q), "visited": len(q), "edges": ed, "queue": 2 * len(q)}


def route_cost(adj, route):
    """Cost of a node route, taking the cheapest parallel road per step."""
    tot = 0
    for u, v in zip(route, route[1:]):
        tot += min(c for w, c, _ in adj[u] if w == v)
    return tot
