"""Module D: emergency queue. Alarm = (id, tick, priority); release one alarm per tick, most urgent first."""
from .common import MinHeap


def _stream(alarms):
    return sorted(alarms, key=lambda a: (a[1], a[0]))


def heap_release(alarms):
    """Primary: binary heap keyed (-priority, tick, id)."""
    s, h, t, i, out = _stream(alarms), MinHeap(), 0, 0, []
    if not s:
        return {"order": [], "ticks": []}, {"ops": 0}
    t = s[0][1]
    while i < len(s) or len(h):
        if not len(h) and s[i][1] > t:
            t = s[i][1]
        while i < len(s) and s[i][1] <= t:
            a = s[i]; h.push((-a[2], a[1], a[0])); i += 1
        _, _, aid = h.pop()
        out.append((aid, t)); t += 1
    return {"order": [o[0] for o in out], "ticks": [o[1] for o in out]}, {"ops": h.cmp + h.mov, "cmp": h.cmp, "moves": h.mov}


def insertion_release(alarms):
    """Baseline: a sorted list maintained by insertion; the most urgent sits at the end."""
    s, q, t, i, out, cmp, sh = _stream(alarms), [], 0, 0, [], 0, 0
    if not s:
        return {"order": [], "ticks": []}, {"ops": 0}
    t = s[0][1]
    while i < len(s) or q:
        if not q and s[i][1] > t:
            t = s[i][1]
        while i < len(s) and s[i][1] <= t:
            a = s[i]; k = (-a[2], a[1], a[0]); i += 1
            q.append(k); j = len(q) - 1
            while j > 0:
                cmp += 1
                if q[j - 1] < k:
                    q[j] = q[j - 1]; sh += 1; j -= 1
                else:
                    break
            q[j] = k
        out.append((q.pop()[2], t)); t += 1
    return {"order": [o[0] for o in out], "ticks": [o[1] for o in out]}, {"ops": cmp + sh, "cmp": cmp, "moves": sh}


def fifo_release(alarms):
    """Naive policy used only for the campaign comparison: arrival order."""
    s = _stream(alarms)
    out, t = [], (s[0][1] if s else 0)
    for a in s:
        t = max(t, a[1]); out.append((a[0], t)); t += 1
    return {"order": [o[0] for o in out], "ticks": [o[1] for o in out]}, {"ops": len(s)}
