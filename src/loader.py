"""Data loader for the master release (one CSV per table). Streams the files and keeps only the cases asked for."""
import csv, hashlib, os, re
from collections import defaultdict

VERSION = "master_release_v1"
TABLES = ["crates", "locations", "roads", "waves", "radio_log", "radio_patterns", "radio_reports", "windows", "incidents", "sites",
          "tour", "pipeline_dims", "drum_prices", "sensor_edges", "sensor_cover", "safety_rules", "safety_planted", "rations", "claims"]
TEXT = {"case_id", "orig_case_id", "type", "text", "pattern", "report_a", "report_b", "tier"}
DROP = {"group_no", "orig_case_id"}
csv.field_size_limit(1 << 30)


def _conv(k, v):
    if k in TEXT:
        return v
    try:
        return int(v)
    except ValueError:
        return v


def verify(folder):
    """Check every file listed in CHECKSUMS.txt; returns the number of files checked."""
    path = os.path.join(folder, "CHECKSUMS.txt")
    n = 0
    for line in open(path, encoding="utf-8"):
        m = re.search(r"\b([0-9a-fA-F]{64})\b", line)
        if not m:
            continue
        name = line.replace(m.group(1), "").strip().lstrip("*").strip()
        f = os.path.join(folder, name)
        if not os.path.exists(f):
            raise FileNotFoundError(f)
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 22), b""):
                h.update(b)
        if h.hexdigest().lower() != m.group(1).lower():
            raise ValueError("checksum mismatch: " + name)
        n += 1
    return n


def read_cases(folder):
    """All rows of cases.csv in master order."""
    with open(os.path.join(folder, "cases.csv"), newline="", encoding="utf-8") as f:
        return [{k: _conv(k, v) for k, v in r.items()} for r in csv.DictReader(f)]


def plan(folder, seed=24, n=12, pool=None):
    """Choose the cases to load: the sample (positions seed mod 7, +7, ... of each tier), consecutive cases for pooling, and the trap cases."""
    pool = pool or {"S": 40, "M": 40, "L": 12, "X": 8}
    cases = read_cases(folder)
    tier = {t: [c for c in cases if c["tier"] == t] for t in "SMLX"}
    sample = {"S": tier["S"][seed % 7::7][:n], "M": tier["M"][seed % 7::7][:n], "L": tier["L"][seed % 7::7][:min(n, 6)], "X": []}
    traps = {}
    for k in (46, 47, 48, 49):
        c = [x for x in tier["X"] if x["case_no"] == k]
        mine = [x for x in c if x["group_no"] == seed]
        if c:
            traps[k] = (mine or c)[0]
    sample["X"] = list(traps.values())
    keep = {c["case_id"] for t in "SMLX" for c in sample[t] + tier[t][:pool[t]]}
    ids = [c["case_id"] for c in cases if c["case_id"] in keep]
    return {"ids": ids, "sample": {t: [c["case_id"] for c in v] for t, v in sample.items()},
            "traps": {k: v["case_id"] for k, v in traps.items()}, "total_cases": len(cases)}


def load_cases(folder, ids):
    """{case_id: {'meta': row, table: [row dicts]}} for the given ids, in the order of ids."""
    want, out = set(ids), {}
    for r in read_cases(folder):
        if r["case_id"] in want:
            out[r["case_id"]] = {"meta": r}
    for t in TABLES:
        path = os.path.join(folder, t + ".csv")
        if not os.path.exists(path):
            continue
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.reader(f)
            head = next(rd)
            ci = head.index("case_id")
            cols = [(i, h) for i, h in enumerate(head) if h not in DROP]
            for row in rd:
                if row[ci] in want:
                    out[row[ci]].setdefault(t, []).append({h: _conv(h, row[i]) for i, h in cols})
    return {i: out[i] for i in ids if i in out}


def get(case, sheet):
    return case.get(sheet, [])


def case_view(case):
    """Plain tuples for the algorithms."""
    m = case["meta"]
    waves = defaultdict(list)
    for w in get(case, "waves"):
        waves[w["wave_no"]].append(w["road_no"])
    return {
        "id": m["case_id"], "tier": m["tier"], "W": m["capacity"],
        "targets": [m["target_0"], m["target_1"], m["target_2"]],
        "crates": [(c["crate_id"], c["cat"], c["weight"], c["value"], c["expiry"], c["serial"]) for c in get(case, "crates")],
        "pen": {l["loc_id"]: l["penalty"] for l in get(case, "locations")},
        "roads": [(r["road_no"], r["u"], r["v"], r["minutes"], r["cable"]) for r in get(case, "roads")],
        "waves": {k: v for k, v in sorted(waves.items())},
        "windows": [(w["window_id"], w["start"], w["finish"], w["value"]) for w in get(case, "windows")],
        "alarms": [(a["alarm_id"], a["tick"], a["priority"]) for a in get(case, "incidents")],
    }
