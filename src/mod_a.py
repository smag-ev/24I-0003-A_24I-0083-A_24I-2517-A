"""Module A: relief inventory (0/1 knapsack). Crate = (id, cat, weight, value, expiry, serial)."""
from functools import cmp_to_key


def greedy(crates, W):
    """Baseline: ratio order (exact fractions, id tie-break), take whatever still fits."""
    n = [0]

    def cmp(a, b):
        n[0] += 1
        l, r = a[3] * b[2], b[3] * a[2]
        return -1 if l > r else 1 if l < r else (a[0] > b[0]) - (a[0] < b[0])

    order = sorted(crates, key=cmp_to_key(cmp))
    pick, w, v = [], 0, 0
    for c in order:
        if w + c[2] <= W:
            pick.append(c[0]); w += c[2]; v += c[3]
    return {"ids": sorted(pick), "value": v, "weight": w}, {"ops": n[0] + len(order), "cmp": n[0]}


def dp(crates, W):
    """Primary: exact tabulation over capacity with a per-item decision record."""
    best, keep, cells = [0] * (W + 1), [], 0
    for _, _, wt, v, _, _ in crates:
        if wt > W:
            keep.append(None)
            continue
        hi, lo = best[wt:], best[:W + 1 - wt]
        f = [b + v > a for a, b in zip(hi, lo)]
        best = best[:wt] + [b + v if t else a for a, b, t in zip(hi, lo, f)]
        keep.append(bytes(f))
        cells += W + 1 - wt
    w, ids = W, []
    for c, k in zip(reversed(crates), reversed(keep)):
        if k is not None and w >= c[2] and k[w - c[2]]:
            ids.append(c[0]); w -= c[2]
    ids.sort()
    by = {c[0]: c for c in crates}
    return {"ids": ids, "value": best[W], "weight": sum(by[i][2] for i in ids)}, {"ops": cells + len(crates), "cells": cells}


def exhaustive(crates, W):
    """Reference baseline: evaluate every subset (2^n)."""
    n, cnt = len(crates), [0]
    best = [-1, []]

    def rec(i, w, v, chosen):
        if i == n:
            cnt[0] += 1
            if w <= W and v > best[0]:
                best[0], best[1] = v, list(chosen)
            return
        rec(i + 1, w, v, chosen)
        chosen.append(crates[i][0])
        rec(i + 1, w + crates[i][2], v + crates[i][3], chosen)
        chosen.pop()

    rec(0, 0, 0, [])
    by = {c[0]: c for c in crates}
    return {"ids": sorted(best[1]), "value": best[0], "weight": sum(by[i][2] for i in best[1])}, {"ops": cnt[0], "subsets": cnt[0]}
