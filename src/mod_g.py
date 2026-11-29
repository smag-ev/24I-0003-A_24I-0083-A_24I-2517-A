"""Module G: matrix-chain bracketing and drum cutting."""


def mcm_dp(dims):
    n = len(dims) - 1
    if n < 1:
        raise ValueError("need at least one matrix")
    cost = [[0] * n for _ in range(n)]
    cut = [[0] * n for _ in range(n)]
    cells = 0
    for L in range(2, n + 1):
        for i in range(n - L + 1):
            j = i + L - 1
            best, bk = None, i
            di = dims[i]; dj = dims[j + 1]
            for k in range(i, j):
                c = cost[i][k] + cost[k + 1][j] + di * dims[k + 1] * dj
                if best is None or c < best:
                    best, bk = c, k
            cost[i][j], cut[i][j] = best, bk
            cells += 1

    def br(i, j):
        return f"A{i}" if i == j else "(" + br(i, cut[i][j]) + br(cut[i][j] + 1, j) + ")"

    return {"cost": cost[0][n - 1], "bracket": br(0, n - 1)}, {"ops": cells, "cells": cells}


def mcm_exhaustive(dims):
    n, calls = len(dims) - 1, [0]

    def rec(i, j):
        calls[0] += 1
        if i == j:
            return 0
        return min(rec(i, k) + rec(k + 1, j) + dims[i] * dims[k + 1] * dims[j + 1] for k in range(i, j))

    return {"cost": rec(0, n - 1)}, {"ops": calls[0], "calls": calls[0]}


def rod_dp(prices, L):
    """prices[l] for l = 1..L; best[l] = max over first cut."""
    best, first, cells = [0] * (L + 1), [0] * (L + 1), 0
    for l in range(1, L + 1):
        b, f = -1, 0
        for k in range(1, l + 1):
            cells += 1
            p = prices.get(k)
            if p is not None and p + best[l - k] > b:
                b, f = p + best[l - k], k
        best[l], first[l] = b, f
    cuts, l = [], L
    while l > 0:
        cuts.append(first[l]); l -= first[l]
    return {"price": best[L], "cuts": cuts}, {"ops": cells, "cells": cells}


def rod_exhaustive(prices, L):
    calls = [0]

    def rec(l):
        calls[0] += 1
        return 0 if l == 0 else max(prices[k] + rec(l - k) for k in range(1, l + 1) if k in prices)

    return {"price": rec(L)}, {"ops": calls[0], "calls": calls[0]}
