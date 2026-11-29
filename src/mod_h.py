"""Module H: hard planning questions (safety rules, rations, tour, sensor cover)."""
from itertools import permutations


# ---- safety rules (3-CNF): literals are +-switch ids ---------------------------------
def sat_backtrack(rules, nvars):
    """Primary: DPLL-style search with unit propagation. Returns assignment dict or None."""
    nodes = [0]

    def prop(asg):
        ch = True
        while ch:
            ch = False
            for cl in rules:
                free, sat = [], False
                for l in cl:
                    v = asg.get(abs(l))
                    if v is None:
                        free.append(l)
                    elif v == (l > 0):
                        sat = True; break
                if sat:
                    continue
                if not free:
                    return False
                if len(free) == 1:
                    asg[abs(free[0])] = free[0] > 0; ch = True
        return True

    def rec(asg):
        nodes[0] += 1
        if not prop(asg):
            return None
        for cl in rules:
            if not any(asg.get(abs(l)) == (l > 0) for l in cl):
                v = next(abs(l) for l in cl if abs(l) not in asg)
                for val in (True, False):
                    r = rec({**asg, v: val})
                    if r is not None:
                        return r
                return None
        return asg

    res = rec({})
    if res is not None:
        res = {v: int(res.get(v, False)) for v in range(1, nvars + 1)}
    return res, {"ops": nodes[0], "nodes": nodes[0]}


def sat_exhaustive(rules, nvars):
    tried = 0
    for m in range(1 << nvars):
        tried += 1
        if all(any(((m >> (abs(l) - 1)) & 1) == (l > 0) for l in cl) for cl in rules):
            return {v: (m >> (v - 1)) & 1 for v in range(1, nvars + 1)}, {"ops": tried, "assignments": tried}
    return None, {"ops": tried, "assignments": tried}


def sat_check(rules, asg):
    return all(any(asg[abs(l)] == (l > 0) for l in cl) for cl in rules)


# ---- ration subset sum ---------------------------------------------------------------
def subset_backtrack(items, target):
    """Primary: backtracking on values descending, suffix-sum bound, failed-state memo."""
    it = sorted(items, key=lambda x: (-x[1], x[0]))
    suf = [0] * (len(it) + 1)
    for i in range(len(it) - 1, -1, -1):
        suf[i] = suf[i + 1] + it[i][1]
    dead, nodes = set(), [0]

    def rec(i, rem):
        nodes[0] += 1
        if rem == 0:
            return []
        if i == len(it) or rem < 0 or suf[i] < rem or (i, rem) in dead:
            return None
        if it[i][1] <= rem:
            r = rec(i + 1, rem - it[i][1])
            if r is not None:
                return [it[i][0]] + r
        r = rec(i + 1, rem)
        if r is None:
            dead.add((i, rem))
        return r

    r = rec(0, target)
    return (sorted(r) if r is not None else None), {"ops": nodes[0], "nodes": nodes[0], "states": len(dead)}


def subset_exhaustive(items, target):
    n, ev = len(items), 0
    for m in range(1 << n):
        ev += 1
        if sum(items[i][1] for i in range(n) if m >> i & 1) == target:
            return sorted(items[i][0] for i in range(n) if m >> i & 1), {"ops": ev, "subsets": ev}
    return None, {"ops": ev, "subsets": ev}


# ---- closed tour (Manhattan) -----------------------------------------------------------
def _d(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def tour_length(pts, order):
    return sum(_d(pts[order[i]], pts[order[(i + 1) % len(order)]]) for i in range(len(order)))


def _nn_2opt(pts):
    n, left, tour = len(pts), set(range(1, len(pts))), [0]
    while left:
        j = min(left, key=lambda k: (_d(pts[tour[-1]], pts[k]), k))
        tour.append(j); left.remove(j)
    ev, imp = 0, True
    while imp:
        imp = False
        for i in range(1, n - 1):
            for k in range(i + 1, n):
                a, b, c, d = pts[tour[i - 1]], pts[tour[i]], pts[tour[k]], pts[tour[(k + 1) % n]]
                ev += 1
                if _d(a, c) + _d(b, d) < _d(a, b) + _d(c, d):
                    tour[i:k + 1] = tour[i:k + 1][::-1]; imp = True
    return tour, ev


def tour_bb(pts, exact_limit=11):
    """Primary: branch and bound from site 0 (exact up to exact_limit sites, else NN + 2-opt, flagged)."""
    n = len(pts)
    if n <= 1:
        return {"order": list(range(n)), "length": 0, "exact": True}, {"ops": 0}
    if n > exact_limit:
        t, ev = _nn_2opt(pts)
        return {"order": t, "length": tour_length(pts, t), "exact": False}, {"ops": ev, "nodes": ev}
    best = [tour_length(pts, _nn_2opt(pts)[0]), None]
    nodes = [0]

    def rec(path, used, ln):
        nodes[0] += 1
        if ln >= best[0] and best[1] is not None:
            return
        if len(path) == n:
            tot = ln + _d(pts[path[-1]], pts[0])
            if best[1] is None or tot < best[0]:
                best[0], best[1] = tot, list(path)
            return
        for j in sorted(range(n), key=lambda k: _d(pts[path[-1]], pts[k])):
            if j not in used:
                used.add(j); path.append(j)
                rec(path, used, ln + _d(pts[path[-2]], pts[j]))
                path.pop(); used.discard(j)

    rec([0], {0}, 0)
    return {"order": best[1], "length": best[0], "exact": True}, {"ops": nodes[0], "nodes": nodes[0]}


def tour_exhaustive(pts):
    n, best, ev = len(pts), None, 0
    for p in permutations(range(1, n)):
        ev += 1
        l = tour_length(pts, (0,) + p)
        if best is None or l < best[0]:
            best = (l, (0,) + p)
    return {"order": list(best[1]), "length": best[0], "exact": True}, {"ops": ev, "perms": ev}


# ---- sensor vertex cover ----------------------------------------------------------------
def vc_search(edges, k):
    """Primary: bounded search with leaf and degree rules. Returns a cover of size <= k or None."""
    nodes = [0]

    def rec(es, k):
        nodes[0] += 1
        if not es:
            return set()
        if k <= 0:
            return None
        deg = {}
        for u, v in es:
            deg[u] = deg.get(u, 0) + 1; deg[v] = deg.get(v, 0) + 1
        leaf = next((x for x in sorted(deg) if deg[x] == 1), None)
        if leaf is not None:
            nb = next(v if u == leaf else u for u, v in es if leaf in (u, v))
            r = rec([e for e in es if nb not in e], k - 1)
            return None if r is None else r | {nb}
        x = max(deg, key=lambda z: (deg[z], -z))
        if deg[x] > k:
            r = rec([e for e in es if x not in e], k - 1)
            return None if r is None else r | {x}
        r = rec([e for e in es if x not in e], k - 1)
        if r is not None:
            return r | {x}
        nb = {v if u == x else u for u, v in es if x in (u, v)}
        r = rec([e for e in es if not (e[0] in nb or e[1] in nb)], k - len(nb))
        return None if r is None else r | nb

    r = rec([tuple(e) for e in edges], k)
    return (sorted(r) if r is not None else None), {"ops": nodes[0], "nodes": nodes[0]}


def vc_min(edges, kmax):
    """Smallest cover with at most kmax nodes, or None."""
    tot = 0
    for k in range(kmax + 1):
        r, o = vc_search(edges, k); tot += o["ops"]
        if r is not None:
            return r, {"ops": tot}
    return None, {"ops": tot}


def vc_exhaustive(edges, nodes, k):
    from itertools import combinations
    ev = 0
    for s in range(k + 1):
        for c in combinations(sorted(nodes), s):
            ev += 1
            cs = set(c)
            if all(u in cs or v in cs for u, v in edges):
                return list(c), {"ops": ev, "subsets": ev}
    return None, {"ops": ev, "subsets": ev}
