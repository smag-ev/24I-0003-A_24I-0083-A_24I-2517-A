"""Each mutant is a deliberately broken implementation; the reference check must catch it."""
import pytest
from src import mod_a, mod_b, mod_c, mod_d, mod_e, validation
import checks


def mut_boundary_windows(ws):
    last, pick = None, []
    for w in sorted(ws, key=lambda w: (w[2], w[0])):
        if last is None or w[1] > last:      # fault: touching windows treated as clashing
            pick.append(w[0]); last = w[2]
    return {"count": len(pick)}, {}


def mut_tie_rule(al):
    s = sorted(al, key=lambda a: (-a[2], a[1], -a[0]))   # fault: ties broken by id descending
    return {"order": [a[0] for a in s]}, {}


def mut_capacity(cr, W):
    return mod_a.dp(cr, W - 1)                       # fault: off-by-one capacity


def mut_penalty_source(adj, s, t):
    r = mod_b.dijkstra(adj, s, t)
    return {"cost": r[0]["cost"] - 5}, {}            # fault: destination penalty dropped


def mut_no_validation(cv, parts):
    return None                                      # fault: validation check missing


def mut_search_nonoverlap(text, pat):
    hits, i = [], 0
    while True:
        i = text.find(pat, i)
        if i < 0:
            return {"hits": hits}, {}
        hits.append(i); i += len(pat)                # fault: overlaps skipped


def caught(check, mutant):
    try:
        check(mutant)
    except AssertionError:
        return True
    return False


def test_baseline_implementations_pass_checks():
    checks.check_touching(mod_c.greedy_count); checks.check_tie(mod_d.heap_release)
    checks.check_knapsack(mod_a.dp); checks.check_route(mod_b.dijkstra)
    checks.check_validation(validation.require_valid); checks.check_search(mod_e.kmp_search)


@pytest.mark.parametrize("check,mutant", [
    (checks.check_touching, mut_boundary_windows),
    (checks.check_tie, mut_tie_rule),
    (checks.check_knapsack, mut_capacity),
    (checks.check_route, mut_penalty_source),
    (checks.check_validation, mut_no_validation),
    (checks.check_search, mut_search_nonoverlap),
])
def test_mutant_is_detected(check, mutant):
    assert caught(check, mutant), f"{mutant.__name__} survived"
