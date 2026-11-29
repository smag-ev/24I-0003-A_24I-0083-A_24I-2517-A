"""Module C: rescue scheduling. Window = (id, start, finish, value); touching windows are compatible."""


def greedy_count(ws):
    """Primary (count): earliest finish first, ties by id."""
    order = sorted(ws, key=lambda w: (w[2], w[0]))
    last, pick = None, []
    for w in order:
        if last is None or w[1] >= last:
            pick.append(w[0]); last = w[2]
    return {"ids": pick, "count": len(pick)}, {"ops": len(order) + len(ws), "examined": len(order)}


def first_start(ws):
    """Naive baseline for large inputs: earliest start first."""
    last, pick = None, []
    for w in sorted(ws, key=lambda w: (w[1], w[0])):
        if last is None or w[1] >= last:
            pick.append(w[0]); last = w[2]
    return {"ids": pick, "count": len(pick)}, {"ops": len(ws)}


def dp_value(ws):
    """Primary (value): weighted interval scheduling, binary search for the predecessor."""
    o = sorted(ws, key=lambda w: (w[2], w[0]))
    n, fin, best, cells, steps = len(o), [w[2] for w in o], [0] * (len(o) + 1), 0, 0
    p = []
    for w in o:
        lo, hi = 0, n
        while lo < hi:
            m = (lo + hi) // 2; steps += 1
            if fin[m] <= w[1]:
                lo = m + 1
            else:
                hi = m
        p.append(lo)
    for i, w in enumerate(o, 1):
        best[i] = max(best[i - 1], best[p[i - 1]] + w[3]); cells += 1
    i, ids = n, []
    while i > 0:
        if best[i] == best[i - 1]:
            i -= 1
        else:
            ids.append(o[i - 1][0]); i = p[i - 1]
    return {"ids": ids[::-1], "value": best[n]}, {"ops": cells + steps, "cells": cells, "steps": steps}


def exhaustive(ws):
    """Baseline: every subset, checked for pairwise compatibility (max count and max value)."""
    n, cnt = len(ws), [0]
    bc, bv = [0, []], [0, []]

    def rec(i, chosen):
        if i == n:
            cnt[0] += 1
            return
        rec(i + 1, chosen)
        w = ws[i]
        if all(w[1] >= c[2] or c[1] >= w[2] for c in chosen):
            chosen.append(w)
            if len(chosen) > bc[0]:
                bc[0], bc[1] = len(chosen), [c[0] for c in chosen]
            s = sum(c[3] for c in chosen)
            if s > bv[0]:
                bv[0], bv[1] = s, [c[0] for c in chosen]
            rec(i + 1, chosen)
            chosen.pop()

    rec(0, [])
    return {"count": bc[0], "value": bv[0]}, {"ops": cnt[0], "leaves": cnt[0]}
