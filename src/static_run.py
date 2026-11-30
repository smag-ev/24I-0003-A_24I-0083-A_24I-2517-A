"""Run modules A-I on every case; check against tier-S claims and exact contracts."""
import csv, signal, time
from . import mod_a, mod_b, mod_c, mod_d, mod_e, mod_f, mod_g, mod_h, mod_i
from .loader import case_view, get
from .validation import validate_case

LIMIT = 60
HAS_ALARM = hasattr(signal, "SIGALRM")  # not available on Windows: no time limit there


class DNF(Exception):
    pass


def _alarm(*_):
    raise DNF()


def timed(f, *a):
    if HAS_ALARM:
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(LIMIT)
    t = time.perf_counter()
    try:
        r = f(*a)
        return r, time.perf_counter() - t, "OK"
    except DNF:
        return None, time.perf_counter() - t, "DNF"
    finally:
        if HAS_ALARM:
            signal.alarm(0)


def run_case(case):
    cv, m = case_view(case), case["meta"]
    cid, tier, claim = cv["id"], cv["tier"], (get(case, "claims") or [None])[0]
    rows = []

    def add(mod, alg, t, st, ops, detail, check=""):
        rows.append({"case_id": cid, "tier": tier, "module": mod, "algorithm": alg, "time_s": round(t, 5),
                     "status": st, "ops": ops, "result": detail, "claim_check": check})

    bad = validate_case(cv)
    if bad:
        add("validation", "validate_case", 0, "FAIL", 0, "; ".join(bad)); return rows
    # A
    (r, o), t, st = timed(mod_a.dp, cv["crates"], cv["W"])
    (g, _), _, _ = timed(mod_a.greedy, cv["crates"], cv["W"])
    chk = ("claim_ok" if r["value"] == claim["cargo_opt"] else "CLAIM_MISMATCH") if claim else ""
    add("A", "knapsack_dp", t, st, o["ops"], f"value={r['value']} weight={r['weight']} greedy={g['value']}", chk)
    # B / F
    pen = cv["pen"]
    adj = mod_b.build(pen, cv["roads"])
    (r, o), t, st = timed(mod_b.dijkstra, adj, 0, cv["targets"][0])
    (b, _), _, _ = timed(mod_b.bfs, adj, 0, cv["targets"][0])
    bc = mod_b.route_cost(adj, b["route"]) if b["route"] else None
    add("B", "dijkstra", t, st, o["ops"], f"cost={r['cost']} bfs_route_cost={bc} reach={len(b['reach'])}")
    (r, o), t, st = timed(mod_f.kruskal, set(b["reach"]), cv["roads"])
    (p, _), _, _ = timed(mod_f.prim, set(b["reach"]), cv["roads"])
    add("F", "kruskal", t, st, o["ops"], f"cost={r['cost']} prim={p['cost']}", "agree" if r["cost"] == p["cost"] else "MISMATCH")
    # C
    (r, o), t, st = timed(mod_c.greedy_count, cv["windows"])
    (v, o2), t2, _ = timed(mod_c.dp_value, cv["windows"])
    chk = ""
    if claim:
        chk = "claim_ok" if (r["count"], v["value"]) == (claim["window_count_opt"], claim["window_value_opt"]) else "CLAIM_MISMATCH"
    add("C", "eft_greedy+value_dp", t + t2, st, o["ops"] + o2["ops"], f"count={r['count']} value={v['value']}", chk)
    # D
    (r, o), t, st = timed(mod_d.heap_release, cv["alarms"])
    add("D", "heap_queue", t, st, o["ops"], f"released={len(r['order'])}")
    # E
    log = "".join(x["text"] for x in sorted(get(case, "radio_log"), key=lambda x: x["part"]))
    pats = get(case, "radio_patterns")
    t0, ok, ops = time.perf_counter(), True, 0
    for p in pats:
        h, o = mod_e.kmp_search(log, p["pattern"]); ops += o["ops"]; ok &= len(h["hits"]) == p["count"]
    ra = get(case, "radio_reports")[0]
    (ed, oe), _, _ = timed(mod_e.edit_distance, ra["report_a"], ra["report_b"])
    (hf, oh), _, _ = timed(mod_e.huffman, log)
    add("E", "kmp+edit+huffman", time.perf_counter() - t0, "OK", ops + oe["ops"] + oh["ops"],
        f"patterns_match={ok} edit={ed['distance']} huffman_bits={hf['bits']}", "counts_ok" if ok else "COUNT_MISMATCH")
    # G
    dims = [d["dim"] for d in sorted(get(case, "pipeline_dims"), key=lambda d: d["idx"])]
    prices = {d["length"]: d["price"] for d in get(case, "drum_prices")}
    L = max(prices)
    (mc, o1), t1, _ = timed(mod_g.mcm_dp, dims)
    (rd, o2), t2, st = timed(mod_g.rod_dp, prices, L)
    add("G", "mcm_dp+rod_dp", t1 + t2, st, o1["ops"] + o2["ops"], f"mcm={mc['cost']} drum={rd['price']}",
        ("claim_ok" if rd["price"] == claim["drum_opt"] else "CLAIM_MISMATCH") if claim else "")
    # H
    rules = [(x["lit_1"], x["lit_2"], x["lit_3"]) for x in sorted(get(case, "safety_rules"), key=lambda x: x["rule_no"])]
    (sat, o), t, st = timed(mod_h.sat_backtrack, rules, m["safety_vars"])
    add("H1", "sat_backtracking", t, st, o["ops"], "satisfiable" if sat else ("none" if st == "OK" else "DNF"),
        "verified" if sat and mod_h.sat_check(rules, sat) else "")
    items = [(x["item"], x["value"]) for x in get(case, "rations")]
    (ss, o), t, st = timed(mod_h.subset_backtrack, items, m["rations_target"])
    ok = ss is not None and sum(dict(items)[i] for i in ss) == m["rations_target"]
    add("H2", "subset_backtracking", t, st, o["ops"], f"selected={len(ss) if ss else 0}", "verified" if ok else "")
    S = {s["site_no"]: (s["x"], s["y"]) for s in get(case, "sites")}
    pts = [S[i] for i in range(len(S))]
    (tr, o), t, st = timed(mod_h.tour_bb, pts)
    planted = mod_h.tour_length(pts, [x["site_no"] for x in sorted(get(case, "tour"), key=lambda x: x["step"])])
    chk = ""
    if claim and tr["exact"]:
        chk = "claim_ok" if tr["length"] == claim["tour_opt"] else "CLAIM_MISMATCH"
    add("H3", "tour_branch_bound" if tr["exact"] else "tour_nn_2opt", t, st, o["ops"],
        f"length={tr['length']} planted={planted} exact={tr['exact']}", chk)
    E = [(x["u"], x["v"]) for x in get(case, "sensor_edges")]
    (vc, o), t, st = timed(mod_h.vc_min, E, m["sensor_k"])
    chk = ("claim_ok" if vc is not None and len(vc) == claim["cover_min"] else "CLAIM_MISMATCH") if claim else ""
    add("H4", "vertex_cover_search", t, st, o["ops"], f"cover={len(vc) if vc is not None else None} k={m['sensor_k']}", chk)
    # I
    (cp, o1), t1, _ = timed(mod_i.closest_dc, pts if len(pts) > 1 else pts + pts)
    x, y = mod_i.serial_operands(cv["crates"], 500)
    (pr, o2), t2, _ = timed(mod_i.mult_karatsuba, x, y)
    add("I", "closest_dc+karatsuba", t1 + t2, "OK", o1["ops"] + o2["ops"],
        f"d2={cp['d2']} product_digits={len(pr['product'])}", "product_ok" if pr["product"] == str(int(x) * int(y)) else "PRODUCT_MISMATCH")
    return rows


def run_all(master, out_csv, progress=None):
    allrows = []
    for cid, case in master.items():
        allrows += run_case(case)
        if progress:
            progress(cid)
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0]))
        w.writeheader(); w.writerows(allrows)
    return allrows