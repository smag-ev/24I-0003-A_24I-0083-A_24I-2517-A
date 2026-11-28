import pytest
from src import mod_a, mod_b, mod_c, mod_e, mod_f, mod_g, mod_h
from src.loader import get
import ref_impl as ref

S = [f"24-{i:02d}" for i in range(20)]


@pytest.mark.parametrize("cid", S)
def test_tier_s_claims(master, views, cid):
    c, cv = master[cid], views[cid]
    cl = get(c, "claims")[0]
    assert mod_a.dp(cv["crates"], cv["W"])[0]["value"] == cl["cargo_opt"] == ref.knapsack_value(cv["crates"], cv["W"])
    assert mod_c.greedy_count(cv["windows"])[0]["count"] == cl["window_count_opt"]
    assert mod_c.dp_value(cv["windows"])[0]["value"] == cl["window_value_opt"]
    prices = {d["length"]: d["price"] for d in get(c, "drum_prices")}
    assert mod_g.rod_dp(prices, max(prices))[0]["price"] == cl["drum_opt"]
    S_ = {s["site_no"]: (s["x"], s["y"]) for s in get(c, "sites")}
    pts = [S_[i] for i in range(len(S_))]
    assert mod_h.tour_bb(pts)[0]["length"] == cl["tour_opt"]
    E = [(e["u"], e["v"]) for e in get(c, "sensor_edges")]
    assert len(mod_h.vc_min(E, c["meta"]["sensor_k"])[0]) == cl["cover_min"]


@pytest.mark.parametrize("cid", S[:6])
def test_tier_s_routes_and_cable_vs_reference(views, cid):
    cv = views[cid]
    d = ref.floyd(cv["pen"], cv["roads"])
    adj = mod_b.build(cv["pen"], cv["roads"])
    res = mod_b.dijkstra(adj, 0)[0]["dist"]
    assert all(res.get(v, float("inf")) == d[0][v] for v in cv["pen"])
    nodes = set(mod_b.bfs(adj, 0)[0]["reach"])
    assert mod_f.kruskal(nodes, cv["roads"])[0]["cost"] == ref.mst_cost(nodes, cv["roads"])


@pytest.mark.parametrize("cid", S[:4])
def test_search_against_naive_reference(master, cid):
    c = master[cid]
    log = "".join(x["text"] for x in sorted(get(c, "radio_log"), key=lambda x: x["part"]))
    for p in get(c, "radio_patterns"):
        assert mod_e.kmp_search(log, p["pattern"])[0]["hits"] == ref.occurrences(log, p["pattern"])
        assert len(ref.occurrences(log, p["pattern"])) == p["count"]


def test_reports_within_edit_bound(master):
    for c in master.values():
        r = get(c, "radio_reports")[0]
        assert mod_e.edit_distance(r["report_a"], r["report_b"])[0]["distance"] == ref.lev(r["report_a"], r["report_b"])
