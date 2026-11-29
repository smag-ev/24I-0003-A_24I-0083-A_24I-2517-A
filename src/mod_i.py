"""Module I: closest pair of sites and long-number multiplication."""


def closest_brute(pts):
    n, best, ops = len(pts), None, 0
    for i in range(n):
        for j in range(i + 1, n):
            ops += 1
            d = (pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2
            if best is None or d < best:
                best = d
    return {"d2": best}, {"ops": ops, "pairs": ops}


def closest_dc(pts):
    """Primary: divide and conquer on x with a y-sorted strip merge."""
    if len(pts) < 2:
        raise ValueError("need at least two sites")
    P = sorted(pts)
    ops = [0]

    def d2(a, b):
        ops[0] += 1
        return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2

    def rec(lo, hi):  # returns (best, points sorted by y)
        if hi - lo <= 3:
            best = min(d2(P[i], P[j]) for i in range(lo, hi) for j in range(i + 1, hi))
            return best, sorted(P[lo:hi], key=lambda p: p[1])
        mid = (lo + hi) // 2
        mx = P[mid][0]
        bl, yl = rec(lo, mid)
        br, yr = rec(mid, hi)
        best = min(bl, br)
        ys, i, j = [], 0, 0
        while i < len(yl) and j < len(yr):
            ops[0] += 1
            if yl[i][1] <= yr[j][1]:
                ys.append(yl[i]); i += 1
            else:
                ys.append(yr[j]); j += 1
        ys += yl[i:] + yr[j:]
        strip = [p for p in ys if (p[0] - mx) ** 2 < best]
        for a in range(len(strip)):
            for b in range(a + 1, len(strip)):
                if (strip[b][1] - strip[a][1]) ** 2 >= best:
                    break
                best = min(best, d2(strip[a], strip[b]))
        return best, ys

    return {"d2": rec(0, len(P))[0]}, {"ops": ops[0]}


# ---- long multiplication on little-endian decimal digit lists ----------------------------
def _trim(a):
    while len(a) > 1 and a[-1] == 0:
        a.pop()
    return a


def _add(a, b):
    r, c = [], 0
    for i in range(max(len(a), len(b))):
        s = (a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) + c
        r.append(s % 10); c = s // 10
    if c:
        r.append(c)
    return r


def _sub(a, b):
    r, br = [], 0
    for i in range(len(a)):
        s = a[i] - (b[i] if i < len(b) else 0) - br
        br = 1 if s < 0 else 0
        r.append(s + 10 * br)
    return _trim(r)


def school(a, b):
    r, cnt = [0] * (len(a) + len(b)), 0
    for i, x in enumerate(a):
        c = 0
        for j, y in enumerate(b):
            cnt += 1
            t = r[i + j] + x * y + c
            r[i + j] = t % 10; c = t // 10
        r[i + len(b)] += c
    return _trim(r), cnt


def karatsuba(a, b, cut=16):
    cnt = [0]

    def rec(a, b):
        n = max(len(a), len(b))
        if n <= cut:
            r, c = school(a, b); cnt[0] += c
            return r
        h = n // 2
        a0, a1, b0, b1 = _trim(a[:h] or [0]), a[h:] or [0], _trim(b[:h] or [0]), b[h:] or [0]
        z0, z2 = rec(a0, b0), rec(a1, b1)
        z1 = _sub(_sub(rec(_add(a0, a1), _add(b0, b1)), z0), z2)
        res = _add(_add(z0, [0] * h + z1), [0] * (2 * h) + z2)
        return _trim(res)

    return rec(list(a), list(b)), cnt[0]


def to_digits(s):
    return [int(c) for c in reversed(s)]


def from_digits(d):
    return "".join(map(str, reversed(_trim(list(d)))))


def serial_operands(crates, digits):
    """X and Y: serials of the first / second half of the crates in id order, cut to 'digits' digits."""
    s = [str(c[5]) for c in sorted(crates)]
    h = len(s) // 2
    x, y = "".join(s[:h])[:digits], "".join(s[h:])[:digits]
    return x.lstrip("0") or "0", y.lstrip("0") or "0"


def mult_karatsuba(x, y):
    r, c = karatsuba(to_digits(x), to_digits(y))
    return {"product": from_digits(r)}, {"ops": c, "digit_mults": c}


def mult_school(x, y):
    r, c = school(to_digits(x), to_digits(y))
    return {"product": from_digits(r)}, {"ops": c, "digit_mults": c}
