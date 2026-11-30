"""Experiments: timing, operation counts, memory, growth fits and plots."""
import csv, random, signal, statistics, time, tracemalloc, math
from scipy import stats
import numpy as np
from . import mod_a, mod_b, mod_c, mod_d, mod_e, mod_f, mod_g, mod_h, mod_i, pool
from .loader import get

DNF_S = 10  # per-run limit (statement: 300 s; reduced to bound the total run, see README)
COLS = ["module", "experiment", "algorithm", "instance", "size", "size2", "time_s", "time_iqr_s", "ops", "mem_bytes", "status", "note"]
SEED = 24
HAS_ALARM = hasattr(signal, "SIGALRM")  # not available on Windows: no time limit there


class _T(Exception):
    pass


def _h(*_):
    raise _T()


def measure(fn, args):
    if HAS_ALARM:
        signal.signal(signal.SIGALRM, _h)
        signal.setitimer(signal.ITIMER_REAL, DNF_S)
    try:
        t = time.perf_counter(); fn(*args); w = time.perf_counter() - t   # discarded warm-up
    except _T:
        return None
    finally:
        if HAS_ALARM:
            signal.setitimer(signal.ITIMER_REAL, 0)
    ts = []
    for _ in range(5):
        t = time.perf_counter(); res = fn(*args); ts.append(time.perf_counter() - t)
    tracemalloc.start()
    fn(*args)
    mem = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    q = np.percentile(ts, [25, 75])
    return statistics.median(ts), float(q[1] - q[0]), res[1].get("ops", 0), mem, res[0]


class Runner:
    def __init__(self, views):
        self.v = list(views.values())
        self.tier = {t: [x for x in self.v if x['tier'] == t] for t in 'SMLX'}
        self.trap49 = None
        self.rows = []

    def series(self, module, exp, alg, sizes, build, fn, instance, note="", q=None):
        if callable(note):
            note, q = "", note
        for n in sizes:
            args = build(n)
            m = measure(fn, args)
            if m is None:
                self.rows.append(dict(module=module, experiment=exp, algorithm=alg, instance=instance, size=n, size2="", time_s="", time_iqr_s="", ops="", mem_bytes="", status="DNF", note=f"exceeded {DNF_S}s"))
            else:
                self.rows.append(dict(module=module, experiment=exp, algorithm=alg, instance=instance, size=n, size2="", time_s=f"{m[0]:.6f}", time_iqr_s=f"{m[1]:.6f}", ops=m[2], mem_bytes=m[3], status="OK", note=(note + " " + q(m[4])).strip() if q else note))
            print(module, exp, alg, n, self.rows[-1]["time_s"], self.rows[-1]["ops"], flush=True)


def planted_sat(n, seed):
    r = random.Random(seed)
    asg = {v: r.random() < .5 for v in range(1, n + 1)}
    rules = []
    while len(rules) < 3 * n:
        vs = r.sample(range(1, n + 1), 3)
        cl = tuple(v if r.random() < .5 else -v for v in vs)
        if any(asg[abs(l)] == (l > 0) for l in cl):
            rules.append(cl)
    return rules, n


def run_round(R, rnd, master):
    v = R.v
    rr = random.Random(SEED)
    if rnd == 1:
        cr = lambda n: pool.pool_crates(R.tier['M'], n)
        small = lambda n: (cr(n), sum(c[2] for c in cr(n)) // 3)
        big = lambda n: (cr(n), sum(c[2] for c in cr(n)) // 4)
        R.series("A", "A1_small", "exhaustive", [10, 12, 14, 16, 18, 20, 22], small, mod_a.exhaustive, "pooled crates")
        R.series("A", "A1_small", "knapsack_dp", [10, 12, 14, 16, 18, 20, 22], small, mod_a.dp, "pooled crates")
        R.series("A", "A1_small", "greedy_ratio", [10, 12, 14, 16, 18, 20, 22], small, mod_a.greedy, "pooled crates")
        for alg, f in (("knapsack_dp", mod_a.dp), ("greedy_ratio", mod_a.greedy)):
            R.series("A", "A2_scale", alg, [100, 200, 400, 800, 1600], big, f, "pooled crates, W=sum/4", lambda r: f"value={r['value']}")
        w = lambda n: (pool.pool_windows(R.tier['M'], n),)
        R.series("C", "C1_small", "exhaustive", [8, 10, 12, 14, 16, 18], w, lambda ws: mod_c.exhaustive(ws), "pooled windows")
        R.series("C", "C1_small", "eft_greedy", [8, 10, 12, 14, 16, 18], w, mod_c.greedy_count, "pooled windows")
        for alg, f in (("eft_greedy", mod_c.greedy_count), ("earliest_start", mod_c.first_start), ("weighted_dp", mod_c.dp_value)):
            R.series("C", "C2_scale", alg, [250, 500, 1000, 2000, 4000], w, f, "pooled windows", lambda r: f"count={r.get('count', '')} value={r.get('value', '')}")
        al = lambda n: (pool.pool_alarms(R.tier['M'], n),)
        burst = lambda n: ([(a[0], 0, a[2]) for a in pool.pool_alarms(R.tier['M'], n)],)
        for alg, f in (("heap_queue", mod_d.heap_release), ("insertion_list", mod_d.insertion_release)):
            R.series("D", "D1_stream", alg, [250, 500, 1000, 2000, 4000], al, f, "pooled alarm stream", lambda r: f"last_release_tick={max(r['ticks'])}")
            R.series("D", "D2_burst", alg, [250, 500, 1000, 2000, 4000], burst, f, "all alarms at tick 0")
    if rnd == 2:
        g = lambda n: (mod_b.build(*pool.synthetic_graph(n, SEED)), 0, n - 1)
        for alg, f in (("dijkstra", mod_b.dijkstra), ("bfs", mod_b.bfs)):
            R.series("B", "B1_scale", alg, [250, 500, 1000, 2000, 4000], g, f, "synthetic connected graph E=3V")
        for alg, f in (("dijkstra", mod_b.dijkstra), ("bfs", mod_b.bfs)):
            R.series("B", "B2_full", alg, [250, 500, 1000, 2000, 4000], lambda n: (mod_b.build(*pool.synthetic_graph(n, SEED)), 0), f, "full exploration, no target, E=3V")
        mg = lambda n: (lambda pr: (set(pr[0]), pr[1]))(pool.synthetic_graph(n, SEED))
        for alg, f in (("kruskal", mod_f.kruskal), ("prim_heap", mod_f.prim)):
            R.series("F", "F1_scale", alg, [250, 500, 1000, 2000, 4000], mg, f, "synthetic connected graph E=3V")
    if rnd == 3:
        txt = lambda k: "".join(x["text"] for x in sorted(get(master[k], "radio_log"), key=lambda x: x["part"]))
        nm = txt(R.trap49)
        pat = "A" * 39 + "B"
        s = lambda n: (nm[:n], pat)
        for alg, f in (("kmp", mod_e.kmp_search), ("naive_search", mod_e.naive_search)):
            R.series("E", "E1_nearmiss", alg, [3000, 6000, 12000, 24000, 48000], s, f, "case 24-49 log, 40-symbol near-miss pattern")
        joined = "_".join(txt(k) for k in master if master[k]["meta"]["tier"] in "LX")
        assert len(joined) >= 80000, "need more L/X cases for the log experiments (--pool)"
        p2 = joined[3000:3012]
        s2 = lambda n: (joined[:n], p2)
        for alg, f in (("kmp", mod_e.kmp_search), ("naive_search", mod_e.naive_search)):
            R.series("E", "E2_typical", alg, [5000, 10000, 20000, 40000, 80000], s2, f, "pooled logs 40-48, 12-symbol pattern")
        sym = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        ed = lambda n: ("".join(rr.choice(sym) for _ in range(n)), "".join(rr.choice(sym) for _ in range(n)))
        R.series("E", "E3_edit", "edit_dp", [50, 100, 200, 400, 800], ed, mod_e.edit_distance, "random 38-symbol strings, m=n")
        hf = lambda n: (joined[:n],)
        R.series("E", "E4_huffman", "huffman", [5000, 10000, 20000, 40000, 80000], hf, mod_e.huffman, "pooled logs 40-48", lambda r: f"bits={r['bits']}")
        pts = lambda n: (pool.pool_sites([[(s["x"], s["y"]) for s in get(master[k], "sites")] for k in master], n),)
        for alg, f in (("closest_dc", mod_i.closest_dc), ("brute_force", mod_i.closest_brute)):
            R.series("I", "I1_closest", alg, [125, 250, 500, 1000, 2000], pts, f, "pooled sites")
        ops = lambda n: ("".join(str(rr.randint(1, 9)) for _ in range(n)), "".join(str(rr.randint(1, 9)) for _ in range(n)))
        for alg, f in (("karatsuba", mod_i.mult_karatsuba), ("grade_school", mod_i.mult_school)):
            R.series("I", "I2_mult", alg, [64, 128, 256, 512, 1024, 2048], ops, f, "random decimal operands, digits")
    if rnd == 4:
        dims = lambda n: ([rr.randint(5, 60) for _ in range(n + 1)],)
        R.series("G", "G1_chain", "mcm_dp", [16, 32, 64, 128, 256], dims, mod_g.mcm_dp, "random dims, n matrices")
        R.series("G", "G1_small", "mcm_dp", [6, 7, 8, 9, 10, 11], dims, mod_g.mcm_dp, "random dims, n matrices")
        R.series("G", "G1_small", "mcm_exhaustive", [6, 7, 8, 9, 10, 11], dims, mod_g.mcm_exhaustive, "random dims, n matrices")
        pr = lambda L: ({l: 3 * l + rr.randint(0, 9) for l in range(1, L + 1)}, L)
        R.series("G", "G2_drum", "rod_dp", [50, 100, 200, 400, 800], pr, mod_g.rod_dp, "synthetic prices")
        R.series("G", "G2_small", "rod_dp", [8, 10, 12, 14, 16, 18], pr, mod_g.rod_dp, "synthetic prices")
        R.series("G", "G2_small", "rod_exhaustive", [8, 10, 12, 14, 16, 18], pr, mod_g.rod_exhaustive, "synthetic prices")
        sat = lambda n: planted_sat(n, SEED + n)
        R.series("H", "H1_sat_small", "sat_backtracking", [10, 12, 14, 16, 18, 20], sat, mod_h.sat_backtrack, "planted 3-SAT, 3n clauses")
        R.series("H", "H1_sat_small", "sat_exhaustive", [10, 12, 14, 16, 18, 20], sat, mod_h.sat_exhaustive, "planted 3-SAT, 3n clauses")
        R.series("H", "H1_sat_scale", "sat_backtracking", [20, 40, 80, 160, 320], sat, mod_h.sat_backtrack, "planted 3-SAT, 3n clauses")
        ss = lambda n: ([(i, rr.randint(1, 1000)) for i in range(n)], None)
        def ssb(n):
            it, _ = ss(n); return it, sum(x[1] for x in it[::2])
        R.series("H", "H2_subset_small", "subset_backtracking", [8, 10, 12, 14, 16, 18, 20], ssb, mod_h.subset_backtrack, "random values, planted half")
        R.series("H", "H2_subset_small", "subset_exhaustive", [8, 10, 12, 14, 16, 18, 20], ssb, mod_h.subset_exhaustive, "random values, planted half")
        R.series("H", "H2_subset_scale", "subset_backtracking", [25, 50, 100, 200, 400], ssb, mod_h.subset_backtrack, "random values, planted half")
        ps = lambda n: (pool.pool_sites([[(s["x"], s["y"]) for s in get(master[k], "sites")] for k in master], n),)
        R.series("H", "H3_tour", "tour_branch_bound", [5, 6, 7, 8, 9, 10], ps, mod_h.tour_bb, "pooled sites")
        R.series("H", "H3_tour", "tour_exhaustive", [5, 6, 7, 8, 9, 10], ps, mod_h.tour_exhaustive, "pooled sites")
        def tree(n):
            e = [(rr.randrange(i), i) for i in range(1, n)]
            return e, len(e)
        R.series("H", "H4_cover_scale", "vc_search", [50, 100, 200, 400, 800], tree, mod_h.vc_search, "random tree, k=n-1")
        def tk(n):
            e = tree(n)[0]; return e, len(mod_h.vc_min(e, n)[0])
        R.series("H", "H4_cover_small", "vc_search", [8, 10, 12, 14, 16], lambda n: tk(n), mod_h.vc_search, "random tree, k=optimum")
        R.series("H", "H4_cover_small", "vc_exhaustive", [8, 10, 12, 14, 16], lambda n: (lambda t: (t[0], set(range(n)), t[1]))(tk(n)), mod_h.vc_exhaustive, "random tree, k=optimum")


def fit(rows):
    """Least-squares growth fits on (size, metric) for series with >= 5 OK sizes."""
    out, groups = [], {}
    for r in rows:
        if r["status"] == "OK":
            groups.setdefault((r["module"], r["experiment"], r["algorithm"]), []).append(r)
    for (m, e, a), rs in groups.items():
        if len(rs) < 5:
            continue
        n = np.array([float(r["size"]) for r in rs])
        for metric in ("time_s", "ops"):
            y = np.array([float(r[metric]) for r in rs])
            if (y <= 0).any():
                continue
            expo = a in ("exhaustive", "subset_exhaustive", "sat_exhaustive", "rod_exhaustive", "mcm_exhaustive", "tour_exhaustive", "vc_exhaustive")
            x = n if expo else np.log2(n)
            res = stats.linregress(x, np.log2(y))
            t = stats.t.ppf(.975, len(n) - 2)
            ci = t * res.stderr
            out.append(dict(module=m, experiment=e, algorithm=a, metric=metric, model="exponential (semi-log)" if expo else "power law (log-log)",
                            points=len(n), slope=round(res.slope, 3), ci95=round(ci, 3), r2=round(res.rvalue ** 2, 4),
                            base=round(2 ** res.slope, 3) if expo else ""))
    return out


def write(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)