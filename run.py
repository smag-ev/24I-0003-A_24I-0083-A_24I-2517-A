"""Single entry point.  python run.py all   (data check, static run, campaign, experiments, plots, tests)"""
import argparse, csv, os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from src import loader, static_run, campaign  # noqa: E402

DATA = os.path.join(ROOT, "data", "cases.xlsx")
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
    p.add_argument("--data", default=DATA)
    p.add_argument("--cases", nargs="*", default=["24-00", "24-07", "24-24", "24-43", "24-47", "24-48"])
    p.add_argument("--rounds", nargs="*", type=int, default=[1, 2, 3, 4])
    a = p.parse_args()
    os.makedirs(RES, exist_ok=True)
    if a.command == "all":
        sys.stdout = Tee(os.path.join(RES, "run_output.txt"))
    run = lambda c: a.command in (c, "all")
    master = views = None
    if a.command not in ("tests",):
        expected = open(a.data + ".sha256").read().split()[0] if os.path.exists(a.data + ".sha256") else None
        master = loader.load_master(a.data, expected)
        views = {k: loader.case_view(c) for k, c in master.items()}
        print(f"dataset {loader.VERSION}, {len(master)} cases, sha256 {'verified' if expected else 'not checked'}")
    if run("static"):
        rows = static_run.run_all(master, os.path.join(RES, "static_run.csv"))
        bad = [r for r in rows if r["status"] != "OK" or "MISMATCH" in r["claim_check"]]
        print(f"static run: {len(rows)} module runs over {len(master)} cases, {len(bad)} problems")
    if run("campaign"):
        out = []
        for cid in a.cases:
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
        r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-v", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True)
        keep = [l for l in r.stdout.split("\n") if "passed" in l or "failed" in l or "mutant" in l]
        open(os.path.join(RES, "test_report.txt"), "w").write("\n".join(keep[-1:] + keep[:-1]) + "\n")
        print("tests:", keep[-1].strip("= "))


if __name__ == "__main__":
    main()
