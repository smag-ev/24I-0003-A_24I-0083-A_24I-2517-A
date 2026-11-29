"""Validation layer: structural checks that run before any module."""
from .common import ValidationError

PARTS = {
    "A": ["crates"], "B": ["network"], "C": ["windows"], "D": ["alarms"], "F": ["network"],
    "E": ["radio"], "G": ["pipeline"], "H": ["hard"], "I": ["sites"],
}


def _dups(ids):
    return len(ids) != len(set(ids))


def check_crates(crates, W):
    e = []
    if not isinstance(W, int) or W <= 0:
        e.append("capacity must be a positive integer")
    if _dups([c[0] for c in crates]):
        e.append("duplicate crate_id")
    for c in crates:
        if not (0 <= c[1] <= 4) or c[2] <= 0 or c[3] < 0:
            e.append(f"crate {c[0]}: bad category, weight or value")
            break
    return e


def check_network(pen, roads, targets, waves):
    e = []
    if sorted(pen) != list(range(len(pen))):
        e.append("location ids must be 0..V-1")
    if any(p < 0 for p in pen.values()):
        e.append("negative penalty")
    ids = {r[0] for r in roads}
    if len(ids) != len(roads):
        e.append("duplicate road_no")
    for r in roads:
        if r[1] not in pen or r[2] not in pen or r[1] == r[2] or r[3] < 1 or r[4] < 0:
            e.append(f"road {r[0]}: bad endpoint, minutes or cable")
            break
    if any(t not in pen for t in targets):
        e.append("target outside locations")
    if any(x not in ids for ws in waves.values() for x in ws):
        e.append("wave references unknown road")
    return e


def check_windows(ws):
    e = []
    if _dups([w[0] for w in ws]):
        e.append("duplicate window_id")
    if any(w[1] >= w[2] or w[3] < 0 for w in ws):
        e.append("window needs start < finish and value >= 0")
    return e


def check_alarms(al):
    e = []
    if _dups([a[0] for a in al]):
        e.append("duplicate alarm_id")
    if any(not (1 <= a[2] <= 10) or a[1] < 0 for a in al):
        e.append("alarm priority must be 1..10 and tick >= 0")
    return e


def validate_case(cv, parts="ACDBF"):
    """Return the list of problems for the parts used by the caller."""
    e = []
    if "A" in parts:
        e += check_crates(cv["crates"], cv["W"])
    if "B" in parts or "F" in parts:
        e += check_network(cv["pen"], cv["roads"], cv["targets"], cv["waves"])
    if "C" in parts:
        e += check_windows(cv["windows"])
    if "D" in parts:
        e += check_alarms(cv["alarms"])
    return e


def require_valid(cv, parts="ACDBF"):
    e = validate_case(cv, parts)
    if e:
        raise ValidationError("; ".join(e))
