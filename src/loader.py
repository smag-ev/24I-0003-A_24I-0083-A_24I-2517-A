"""Data loader: reads the master workbook into per-case structures."""
import hashlib
from collections import defaultdict
import openpyxl

VERSION = "iter1-seed24-v1"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_master(path, verify=None):
    """Return {case_id: {'meta': row, sheet: [row dicts]}} ordered by case number."""
    if verify and sha256(path) != verify:
        raise ValueError("checksum mismatch for " + str(path))
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    cases = {}
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True)
        head = next(it)
        for row in it:
            d = dict(zip(head, row))
            cid = d["case_id"]
            if ws.title == "cases":
                cases[cid] = {"meta": d}
            else:
                cases.setdefault(cid, {"meta": None}).setdefault(ws.title, []).append(d)
    return dict(sorted(cases.items(), key=lambda kv: kv[1]["meta"]["case_no"]))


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
