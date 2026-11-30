"""Single entry point.  python run.py all   (checksum, static run, campaign, experiments, plots, tests)"""
import argparse, csv, os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from src import loader, static_run, campaign  # noqa: E402

DATA = os.path.join(ROOT, "data", "master_release_v1")
RES = os.path.join(ROOT, "results")


class Tee:
    def __init__(self, path):
        self.f, self.o = open(path, "w"), sys.stdout

    def write(self, s):
        self.o.write(s); self.f.write(s)

    def flush(self):
        self.o.flush(); self.f.flush()


def main():
    p = argparse.ArgumentParser(description="LIFELINE relief-command engine")
    p.add_argument("command", choices=["static", "campaign", "experiments", "plots", "tests", "all"])
    p.add_argument("--data", default=DATA, help="folder with the master release CSV files")
    p.add_argument("--seed", type=int, default=24, help="group seed (sample positions seed mod 7)")
    p.add_argument("--n", type=int, default=12, help="cases per tier in the sample (tier L uses at most 6)")
    p.add_argument("--cases", nargs="*", help="campaign case ids (default: from the sample)")
    p.add_argument("--rounds", nargs="*", type=int, default=[1, 2, 3, 4])
    p.add_argument("--no-verify", action="store_true", help="skip the SHA-256 check of the CSV files")
    a = p.parse_args()
    os.makedirs(RES, exist_ok=True)
    if a.command == "all":
        sys.stdout = Tee(os.path.join(RES, "run_output.txt"))
    run = lambda c: a.command in (c, "all")
    if a.command == "tests":
        r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-v", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, "LIFELINE_DATA": a.data, "LIFELINE_SEED": str(a.seed), "LIFELINE_N": str(a.n)})
        keep = [l for l in r.stdout.split("\n") if "passed" in l or "failed" in l or "mutant" in l]
        open(os.path.join(RES, "test_report.txt"), "w").write("\n".join(keep[-1:] + keep[:-1]) + "\n")
        print("tests:", keep[-1].strip("= ") if keep else r.stdout[-500:])
        return
    chk = "not checked" if a.no_verify else f"{loader.verify(a.data)} files verified"
    pl = loader.plan(a.data, a.seed, a.n)
    master = loader.load_cases(a.data, pl["ids"])
    views = {k: loader.case_view(c) for k, c in master.items()}
    sample = [i for t in "SMLX" for i in pl["sample"][t]]
    print(f"dataset {loader.VERSION}: {pl['total_cases']} cases, checksums {chk}; loaded {len(master)} cases, sample {len(sample)} (seed {a.seed})")
    if run("static"):
        rows = static_run.run_all({i: master[i] for i in sample}, os.path.join(RES, "static_run.csv"))
        bad = [r for r in rows if r["status"] != "OK" or "MISMATCH" in r["claim_check"]]
        print(f"static run: {len(rows)} module runs over {len(sample)} cases, {len(bad)} problems")
    if run("campaign"):
        s = pl["sample"]
        cases = a.cases or s["S"][:2] + s["M"][:1] + s["L"][:1] + [pl["traps"][k] for k in (47, 48) if k in pl["traps"]]
        out = []
        for cid in cases:
            cv = views[cid]
            print(f"\n=== Campaign on case {cid} (tier {cv['tier']}, {len(cv['crates'])} crates, {len(cv['pen'])} locations) ===")
            pr, bs = campaign.run_campaign(cv), campaign.run_campaign(cv, True)
            for x, y in zip(pr, bs):
                print(campaign.format_day(x, y), end="")
                out.append({"case_id": cid, "run": "primary", **{k: v for k, v in x.items() if k not in ("route", "checks")}})
                out.append({"case_id": cid, "run": "baseline", **{k: v for k, v in y.items() if k not in ("route", "checks")}})
        keys = sorted({k for r in out for k in r}, key=lambda k: (k not in ("case_id", "run", "day"), k))
        with open(os.path.join(RES, "campaign_results.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(out)
    if run("experiments"):
        from src import experiments as ex
        R = ex.Runner(views)
        R.trap49 = pl["traps"][49]
        for r in a.rounds:
            ex.run_round(R, r, master)
        ex.write(R.rows, os.path.join(RES, "results.csv"))
        fits = ex.fit(R.rows)
        with open(os.path.join(RES, "growth_fits.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(fits[0])); w.writeheader(); w.writerows(fits)
    if run("plots"):
        from src import plots
        plots.make(RES)
    if run("tests"):
        sys.stdout.flush()
        subprocess.run([sys.executable, __file__, "tests", "--data", a.data, "--seed", str(a.seed), "--n", str(a.n)], check=False)


if __name__ == "__main__":
    main()
