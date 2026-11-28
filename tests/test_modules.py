import random
import pytest
from src import mod_a, mod_b, mod_c, mod_d, mod_e, mod_f, mod_g, mod_h, mod_i, validation
from src.common import MinHeap, ValidationError
import ref_impl as ref


def crates(n, seed=1):
    r = random.Random(seed)
    return [(i, r.randint(0, 4), r.randint(1, 9), r.randint(1, 40), 0, 0) for i in range(1, n + 1)]


def test_heap_sorts():
    h = MinHeap()
    xs = random.Random(3).sample(range(100), 40)
    for x in xs:
        h.push(x)
    assert [h.pop() for _ in xs] == sorted(xs)
    with pytest.raises(IndexError):
        h.pop()


@pytest.mark.parametrize("seed", range(5))
def test_knapsack_matches_exhaustive(seed):
    cr, W = crates(10, seed), 20
    a, b, g = mod_a.dp(cr, W)[0], mod_a.exhaustive(cr, W)[0], mod_a.greedy(cr, W)[0]
    assert a["value"] == b["value"] == ref.knapsack_value(cr, W)
    assert a["weight"] <= W and g["value"] <= a["value"]


def test_knapsack_boundaries():
    assert mod_a.dp([], 5)[0]["value"] == 0
    assert mod_a.dp([(1, 0, 6, 9, 0, 0)], 5)[0]["ids"] == []
    assert mod_a.dp([(1, 0, 5, 9, 0, 0)], 5)[0]["ids"] == [1]
    assert mod_a.greedy([(1, 0, 2, 4, 0, 0), (2, 0, 2, 4, 0, 0)], 2)[0]["ids"] == [1]


def test_route_directed_penalty_and_unreachable():
    pen = {0: 0, 1: 3, 2: 0, 3: 0}
    roads = [(0, 0, 1, 1, 5), (1, 1, 2, 1, 5)]
    adj = mod_b.build(pen, roads)
    r = mod_b.dijkstra(adj, 0, 2)[0]
    assert r["cost"] == 5 and r["route"] == [0, 1, 2]
    assert mod_b.dijkstra(adj, 2, 0)[0]["cost"] == 5
    assert mod_b.dijkstra(adj, 0, 3)[0]["route"] is None
    assert 3 not in mod_b.bfs(adj, 0, 3)[0]["reach"]


def test_route_blocked_and_bfs_ascending():
    pen = {i: 0 for i in range(4)}
    roads = [(0, 0, 1, 1, 1), (1, 0, 2, 1, 1), (2, 1, 3, 1, 1), (3, 2, 3, 1, 1)]
    assert mod_b.bfs(mod_b.build(pen, roads), 0, 3)[0]["route"] == [0, 1, 3]
    assert mod_b.bfs(mod_b.build(pen, roads, {2}), 0, 3)[0]["route"] == [0, 2, 3]


def test_route_random_vs_floyd():
    r = random.Random(7)
    for _ in range(10):
        n = 8
        pen = {i: r.choice([0, 1, 2, 4]) for i in range(n)}
        roads = [(k, r.randrange(n), 0, r.randint(1, 9), 1) for k in range(14)]
        roads = [(k, u, (u + 1 + r.randrange(n - 1)) % n, m, c) for k, u, _, m, c in roads]
        d = ref.floyd(pen, roads)
        res = mod_b.dijkstra(mod_b.build(pen, roads), 0)[0]["dist"]
        for v in range(n):
            assert res.get(v, float("inf")) == d[0][v]


def test_windows():
    ws = [(1, 0, 10, 5), (2, 10, 20, 5), (3, 5, 15, 20), (4, 15, 30, 3)]
    assert mod_c.greedy_count(ws)[0]["count"] == ref.max_windows(ws) == mod_c.exhaustive(ws)[0]["count"]
    assert mod_c.dp_value(ws)[0]["value"] == mod_c.exhaustive(ws)[0]["value"]
    assert mod_c.greedy_count([])[0]["count"] == 0


def test_alarm_order_and_empty():
    al = [(1, 0, 3), (2, 0, 9), (3, 1, 9), (4, 5, 1)]
    r = mod_d.heap_release(al)[0]
    assert r["order"] == [2, 3, 1, 4] == ref.urgency_order(al)
    assert r["ticks"] == [0, 1, 2, 5]
    assert mod_d.insertion_release(al)[0] == r
    assert mod_d.heap_release([])[0]["order"] == []


def test_search_overlaps_and_contract():
    for f in (mod_e.naive_search, mod_e.kmp_search):
        assert f("AAAA", "AA")[0]["hits"] == [0, 1, 2]
        assert f("ABC", "D")[0]["hits"] == []
    with pytest.raises(ValueError):
        mod_e.kmp_search("ABC", "")


def test_edit_distance_script_replays():
    r = random.Random(2)
    for _ in range(20):
        a = "".join(r.choice("ABC") for _ in range(r.randint(0, 8)))
        b = "".join(r.choice("ABC") for _ in range(r.randint(0, 8)))
        res = mod_e.edit_distance(a, b)[0]
        assert res["distance"] == ref.lev(a, b) == len(res["script"])
        assert mod_e.apply_script(a, res["script"]) == b


def test_huffman_prefix_free_and_optimal_length():
    txt = "AAAABBBCCD"
    res = mod_e.huffman(txt)[0]
    codes = list(res["code"].values())
    assert not any(a != b and b.startswith(a) for a in codes for b in codes)
    assert res["bits"] == sum(len(res["code"][c]) for c in txt) == 19
    assert mod_e.huffman("AAA")[0]["bits"] == 3
    with pytest.raises(ValueError):
        mod_e.huffman("")


def test_mst_agrees():
    r = random.Random(5)
    n = 9
    roads = [(k, k + 1, k, 1, r.randint(1, 50)) for k in range(n - 1)] + [(n + k, r.randrange(n), r.randrange(n), 1, r.randint(1, 50)) for k in range(12)]
    roads = [x for x in roads if x[1] != x[2]]
    nodes = set(range(n))
    k, p = mod_f.kruskal(nodes, roads)[0], mod_f.prim(nodes, roads)[0]
    assert k["cost"] == p["cost"] == ref.mst_cost(nodes, roads) and len(k["roads"]) == n - 1
    assert mod_f.kruskal({0}, [])[0]["cost"] == 0


def test_chain_and_drum():
    assert mod_g.mcm_dp([10, 30, 5, 60])[0]["cost"] == 4500
    assert mod_g.mcm_dp([10, 30, 5, 60])[0]["bracket"] == "((A0A1)A2)"
    d = [5, 3, 8, 2, 7, 4, 9]
    assert mod_g.mcm_dp(d)[0]["cost"] == mod_g.mcm_exhaustive(d)[0]["cost"]
    p = {1: 1, 2: 5, 3: 8, 4: 9}
    assert mod_g.rod_dp(p, 4)[0]["price"] == mod_g.rod_exhaustive(p, 4)[0]["price"] == 10
    with pytest.raises(ValueError):
        mod_g.mcm_dp([5])


def test_hard_modules():
    rules = [(1, 2, 3), (-1, 2, -3), (1, -2, 3), (-1, -2, 3)]
    a = mod_h.sat_backtrack(rules, 3)[0]
    assert a and mod_h.sat_check(rules, a)
    assert mod_h.sat_backtrack([(1, 1, 1), (-1, -1, -1)], 1)[0] is None
    assert mod_h.sat_exhaustive([(1, 1, 1), (-1, -1, -1)], 1)[0] is None
    items = [(0, 5), (1, 9), (2, 4), (3, 7)]
    sel = mod_h.subset_backtrack(items, 16)[0]
    assert sum(dict(items)[i] for i in sel) == 16
    assert mod_h.subset_backtrack(items, 100)[0] is None and mod_h.subset_exhaustive(items, 100)[0] is None
    pts = [(0, 0), (0, 4), (4, 4), (4, 0), (2, 2)]
    assert mod_h.tour_bb(pts)[0]["length"] == mod_h.tour_exhaustive(pts)[0]["length"]
    edges = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2)]
    c = mod_h.vc_min(edges, 3)[0]
    assert len(c) == 2 and len(mod_h.vc_exhaustive(edges, range(4), 2)[0]) == 2
    assert mod_h.vc_search(edges, 1)[0] is None


def test_closest_and_multiplication():
    r = random.Random(9)
    for _ in range(10):
        pts = [(r.randint(0, 60), r.randint(0, 60)) for _ in range(r.randint(2, 40))]
        assert mod_i.closest_dc(pts)[0]["d2"] == mod_i.closest_brute(pts)[0]["d2"] == ref.closest(pts)
    for n in (1, 5, 40, 130):
        x, y = str(r.randint(10 ** (n - 1), 10 ** n)), str(r.randint(1, 10 ** n))
        want = str(int(x) * int(y))
        assert mod_i.mult_karatsuba(x, y)[0]["product"] == mod_i.mult_school(x, y)[0]["product"] == want
    with pytest.raises(ValueError):
        mod_i.closest_dc([(1, 1)])


def test_validation_layer():
    with pytest.raises(ValidationError):
        validation.require_valid({"crates": [(1, 9, 2, 3, 0, 0)], "W": 10}, "A")
    with pytest.raises(ValidationError):
        validation.require_valid({"crates": [], "W": 0}, "A")
    assert validation.validate_case({"windows": [(1, 5, 5, 1)]}, "C")
    assert validation.validate_case({"alarms": [(1, 0, 11)]}, "D")
    assert validation.validate_case({"pen": {0: 0}, "roads": [(0, 0, 7, 1, 1)], "targets": [0, 0, 0], "waves": {}}, "B")
