"""Plots and comparison tables from results/results.csv."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MK = ["o", "s", "^", "D", "v"]
LS = ["-", "--", ":", "-."]
PANELS = {
    "A": [("A1_small", "Module A, small crates (exact methods)", "Number of crates n"), ("A2_scale", "Module A, large crates", "Number of crates n")],
    "B": [("B1_scale", "Module B, route planning", "Locations V")],
    "C": [("C1_small", "Module C, small windows", "Number of windows n"), ("C2_scale", "Module C, large windows", "Number of windows n")],
    "D": [("D1_stream", "Module D, pooled stream", "Alarms n"), ("D2_burst", "Module D, burst at tick 0", "Alarms n")],
    "E": [("E1_nearmiss", "Module E, near-miss search", "Log length (symbols)"), ("E3_edit", "Module E, edit distance", "Report length (symbols)")],
    "F": [("F1_scale", "Module F, cable layout", "Locations V")],
    "G": [("G1_chain", "Module G, matrix chain", "Matrices n"), ("G2_drum", "Module G, drum cutting", "Drum length L")],
    "H": [("H1_sat_small", "Module H, safety rules", "Switches n"), ("H3_tour", "Module H, closed tour", "Sites n")],
    "I": [("I1_closest", "Module I, closest pair", "Sites n"), ("I2_mult", "Module I, long multiplication", "Digits per operand")],
}


def make(res):
    rows = list(csv.DictReader(open(os.path.join(res, "results.csv"))))
    os.makedirs(os.path.join(res, "plots"), exist_ok=True)
    for mod, panels in PANELS.items():
        fig, axs = plt.subplots(1, len(panels), figsize=(6.4 * len(panels) / (1 if len(panels) > 1 else 1.3), 3.6), squeeze=False)
        for ax, (exp, title, xl) in zip(axs[0], panels):
            algs = sorted({r["algorithm"] for r in rows if r["experiment"] == exp})
            for i, a in enumerate(algs):
                pts = [(float(r["size"]), float(r["time_s"])) for r in rows if r["experiment"] == exp and r["algorithm"] == a and r["status"] == "OK"]
                if pts:
                    ax.plot(*zip(*pts), marker=MK[i % 5], linestyle=LS[i % 4], color="black", markerfacecolor="white" if i % 2 else "black", label=a)
                dn = [float(r["size"]) for r in rows if r["experiment"] == exp and r["algorithm"] == a and r["status"] == "DNF"]
                if dn and pts:
                    ax.plot(dn, [pts[-1][1]] * len(dn), marker="x", linestyle="", color="gray", label=a + " (DNF)")
            ax.set_xscale("log"); ax.set_yscale("log")
            ax.set_xlabel(xl); ax.set_ylabel("Median time (s)"); ax.set_title(title, fontsize=10)
            ax.grid(True, which="both", alpha=.25); ax.legend(fontsize=8)
        fig.tight_layout(); fig.savefig(os.path.join(res, "plots", f"module_{mod}.png"), dpi=170); plt.close(fig)
    # comparison table: primary vs baseline at the largest common size
    pairs = [("A", "A2_scale", "knapsack_dp", "greedy_ratio"), ("C", "C2_scale", "eft_greedy", "earliest_start"), ("D", "D2_burst", "heap_queue", "insertion_list"),
             ("B", "B1_scale", "dijkstra", "bfs"), ("F", "F1_scale", "kruskal", "prim_heap"), ("E", "E1_nearmiss", "kmp", "naive_search"),
             ("I", "I1_closest", "closest_dc", "brute_force"), ("I", "I2_mult", "karatsuba", "grade_school"), ("A", "A1_small", "knapsack_dp", "exhaustive"),
             ("G", "G1_small", "mcm_dp", "mcm_exhaustive"), ("G", "G2_small", "rod_dp", "rod_exhaustive"), ("H", "H1_sat_small", "sat_backtracking", "sat_exhaustive"),
             ("H", "H2_subset_small", "subset_backtracking", "subset_exhaustive"), ("H", "H3_tour", "tour_branch_bound", "tour_exhaustive"), ("H", "H4_cover_small", "vc_search", "vc_exhaustive"),
             ("C", "C1_small", "eft_greedy", "exhaustive")]
    out = []
    for m, e, p, b in pairs:
        P = {r["size"]: r for r in rows if r["experiment"] == e and r["algorithm"] == p and r["status"] == "OK"}
        B = {r["size"]: r for r in rows if r["experiment"] == e and r["algorithm"] == b and r["status"] == "OK"}
        common = [s for s in P if s in B]
        if not common:
            continue
        s = max(common, key=float)
        tp, tb, op, ob = float(P[s]["time_s"]), float(B[s]["time_s"]), float(P[s]["ops"]), float(B[s]["ops"])
        out.append({"module": m, "experiment": e, "primary": p, "baseline": b, "size": s, "primary_time_s": f"{tp:.5f}", "baseline_time_s": f"{tb:.5f}",
                    "time_ratio_baseline_over_primary": f"{tb / tp:.2f}", "primary_ops": int(op), "baseline_ops": int(ob), "ops_ratio_baseline_over_primary": f"{ob / op:.2f}"})
    with open(os.path.join(res, "comparison_tables.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
