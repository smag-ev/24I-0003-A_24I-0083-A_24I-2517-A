import pytest
from src import campaign, mod_a, mod_b, mod_e, mod_f, static_run
from conftest import S_IDS, M_IDS, L_IDS, TRAP

CASES = S_IDS[:2] + M_IDS[:1] + L_IDS[:1] + [TRAP[47], TRAP[48]]


@pytest.mark.parametrize("cid", CASES)
def test_campaign_invariants(views, cid):
    days = campaign.run_campaign(views[cid])
    assert [d["day"] for d in days] == list(range(1, 8))
    for d in days:
        assert all(c.endswith("True") for c in d["checks"]), d
        assert d["trip"] or d["status"] == "TRIP_SKIPPED"
        if d["day"] == 7:
            assert "load_value" not in d


def test_primary_never_worse_than_baseline(views):
    for cid in CASES:
        p, b = campaign.run_campaign(views[cid]), campaign.run_campaign(views[cid], True)
        for x, y in zip(p, b):
            if x["trip"]:
                assert x["route_cost"] <= y["route_cost"]
                assert x.get("load_value", 0) >= y.get("load_value", 0)
            assert x["windows_n"] >= y["windows_n"]
            assert x["wait_p8plus"] <= y["wait_p8plus"]


def test_trap_best_looking_crate(views):
    cv = views[TRAP[47]]
    g, d = mod_a.greedy(cv["crates"], cv["W"])[0], mod_a.dp(cv["crates"], cv["W"])[0]
    assert g["value"] < d["value"]


def test_trap_shortest_looks_cheapest(views):
    cv = views[TRAP[48]]
    adj = mod_b.build(cv["pen"], cv["roads"])
    t = cv["targets"][2]
    a = mod_b.dijkstra(adj, 0, t)[0]
    b = mod_b.bfs(adj, 0, t)[0]
    assert mod_b.route_cost(adj, b["route"]) > a["cost"] and len(b["route"]) <= len(a["route"])


def test_trap_near_miss_cost(master):
    from src.loader import get
    c = master[TRAP[49]]
    log = "".join(x["text"] for x in sorted(get(c, "radio_log"), key=lambda x: x["part"]))[:20000]
    pat = "A" * 39 + "B"
    k, n = mod_e.kmp_search(log, pat)[1], mod_e.naive_search(log, pat)[1]
    assert mod_e.kmp_search(log, pat)[0]["hits"] == mod_e.naive_search(log, pat)[0]["hits"] and n["ops"] > 3 * k["ops"]


def test_unreachable_day_skips_trip(views):
    cv = dict(views[S_IDS[0]]); cv["waves"] = {0: [r[0] for r in cv["roads"]]}
    d = campaign.run_campaign(cv)[5]
    assert d["status"] == "TRIP_SKIPPED" and not d["trip"] and "load_value" not in d


def test_malformed_case_reports_fail(views):
    bad = dict(views[S_IDS[0]]); bad["W"] = 0
    out = campaign.run_campaign(bad)
    assert out[0]["status"] == "FAIL"


def test_calendar_changes(views):
    cv = views[S_IDS[0]]
    w2, w1 = campaign.world(cv, 2), campaign.world(cv, 1)
    assert w2["mscale"](3) == 5 and len(w2["alarms"]) == len(w1["alarms"]) + 1
    assert max(w2["alarms"], key=lambda a: a[0])[2:] == (9,)
    w4 = campaign.world(cv, 4)
    assert all(w4["pen"][k] == (2 * v if v >= 2 else v) for k, v in cv["pen"].items())
    w5 = campaign.world(cv, 5)
    base = {c[0]: c for c in cv["crates"]}
    assert all(c[3] == base[c[0]][3] * (3 if c[1] == 2 else 1) for c in w5["crates"])
    assert all((w[0] + 3) % 5 for w in campaign.world(cv, 3)["windows"])


def test_static_run_single_case(master):
    rows = static_run.run_case(master[S_IDS[min(5, len(S_IDS) - 1)]])
    assert all(r["status"] == "OK" and "MISMATCH" not in r["claim_check"] for r in rows)
