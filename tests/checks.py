"""Reference comparisons shared by the reference tests and the fault-injection tests."""
import random
from src import mod_a, mod_b, mod_c, mod_d, mod_e, mod_g, validation
from src.common import ValidationError
import ref_impl as ref


def check_knapsack(dp, W_shift=0):
    for k in range(40):
        r = random.Random(k)
        cr = [(i, 0, r.randint(1, 9), r.randint(0, 30), 0, 0) for i in range(1, r.randint(3, 9))]
        W = r.randint(1, 25)
        assert dp(cr, W)[0]["value"] == ref.knapsack_value(cr, W)


def check_touching(greedy):
    ws = [(1, 0, 10, 1), (2, 10, 20, 1), (3, 20, 30, 1)]
    assert greedy(ws)[0]["count"] == 3


def check_tie(heap):
    al = [(1, 0, 5), (2, 0, 5), (3, 0, 5)]
    assert heap(al)[0]["order"] == [1, 2, 3]


def check_route(dijkstra):
    pen = {0: 0, 1: 5, 2: 0}
    roads = [(0, 0, 1, 1, 0), (1, 1, 2, 1, 0), (2, 0, 2, 20, 0)]
    adj = mod_b.build(pen, roads)
    assert dijkstra(adj, 0, 2)[0]["cost"] == ref.floyd(pen, roads)[0][2] == 7


def check_validation(validate):
    cv = {"crates": [(1, 0, -3, 5, 0, 0)], "W": 10}
    try:
        validate(cv, "A")
    except ValidationError:
        return
    raise AssertionError("malformed crate accepted")


def check_search(search):
    assert search("AAAAA", "AA")[0]["hits"] == [0, 1, 2, 3]
