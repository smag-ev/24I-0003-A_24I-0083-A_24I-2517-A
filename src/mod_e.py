"""Module E: radio logs (phrase search, edit distance with script, Huffman code)."""
from .common import MinHeap


def naive_search(text, pat):
    n, m, c, hits = len(text), len(pat), 0, []
    for i in range(n - m + 1):
        j = 0
        while j < m:
            c += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            hits.append(i)
    return {"hits": hits}, {"ops": c, "char_cmp": c}


def kmp_search(text, pat):
    m, c = len(pat), 0
    if m == 0:
        raise ValueError("empty pattern")
    f, k = [0] * m, 0
    for i in range(1, m):
        while k and pat[i] != pat[k]:
            c += 1; k = f[k - 1]
        c += 1
        if pat[i] == pat[k]:
            k += 1
        f[i] = k
    pre, k, hits = c, 0, []
    for i, ch in enumerate(text):
        while k and ch != pat[k]:
            c += 1; k = f[k - 1]
        c += 1
        if ch == pat[k]:
            k += 1
        if k == m:
            hits.append(i - m + 1); k = f[k - 1]
    return {"hits": hits}, {"ops": c, "char_cmp": c, "prep_cmp": pre, "table": m}


def edit_distance(a, b):
    n, m = len(a), len(b)
    d = [list(range(m + 1))] + [[i] + [0] * m for i in range(1, n + 1)]
    for i in range(1, n + 1):
        ai, di, dp_ = a[i - 1], d[i], d[i - 1]
        for j in range(1, m + 1):
            di[j] = min(dp_[j - 1] + (ai != b[j - 1]), dp_[j] + 1, di[j - 1] + 1)
    i, j, script = n, m, []
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] != b[j - 1]:
                script.append(("replace", i - 1, a[i - 1], b[j - 1]))
            i -= 1; j -= 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            script.append(("delete", i - 1, a[i - 1], None)); i -= 1
        else:
            script.append(("insert", i, None, b[j - 1])); j -= 1
    return {"distance": d[n][m], "script": script[::-1]}, {"ops": n * m, "cells": n * m}


def apply_script(a, script):
    """Replay an edit script (positions refer to the original string)."""
    out, i = [], 0
    ops = {s[1]: s for s in script if s[0] != "insert"}
    ins = {}
    for s in script:
        if s[0] == "insert":
            ins.setdefault(s[1], []).append(s[3])
    for i in range(len(a) + 1):
        out += ins.get(i, [])
        if i < len(a):
            s = ops.get(i)
            if s is None:
                out.append(a[i])
            elif s[0] == "replace":
                out.append(s[3])
    return "".join(out)


def huffman(text):
    """Prefix-free code of minimum total length; ties broken by creation order."""
    if not text:
        raise ValueError("empty log")
    freq = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    h, nid = MinHeap(), 0
    for ch in sorted(freq):
        h.push((freq[ch], nid, ch)); nid += 1
    if len(h) == 1:
        return {"code": {next(iter(freq)): "0"}, "bits": len(text)}, {"ops": len(text), "symbols": 1}
    while len(h) > 1:
        a, b = h.pop(), h.pop()
        h.push((a[0] + b[0], nid, (a, b))); nid += 1
    code, stack = {}, [(h.pop(), "")]
    while stack:
        (f, _, x), p = stack.pop()
        if isinstance(x, str):
            code[x] = p
        else:
            stack.append((x[0], p + "0")); stack.append((x[1], p + "1"))
    bits = sum(freq[c] * len(code[c]) for c in freq)
    return {"code": code, "bits": bits}, {"ops": len(text) + h.cmp + h.mov, "symbols": len(freq), "heap_cmp": h.cmp}
