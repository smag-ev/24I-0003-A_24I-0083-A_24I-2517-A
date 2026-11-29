"""Campaign coordinator: seven days on one case, calendar changes, primary and baseline runs."""
from . import mod_a, mod_b, mod_c, mod_d, mod_f, invariants as inv
from .validation import validate_case

DAYS = {
    1: ("Normal", None, 0, 0), 2: ("Storm", 0, 0, 1), 3: ("Food shortage", 1, 0, 2),
    4: ("Dangerous area", 2, 0, 0), 5: ("Medical emergency", 3, 0, 1), 6: ("Flood", "all", 0, 2),
    7: ("Evacuation", "all", 0, 0),
}  # day: (name, wave, -, target index)


def world(cv, day):
    """Apply the calendar change of one day; returns the day's data."""
    name, wave, _, ti = DAYS[day]
    nw = len(cv["waves"])
    blocked = set()
    if wave == "all":
        blocked = {r for ws in cv["waves"].values() for r in ws}
    elif wave is not None and nw:
        blocked = set(cv["waves"][wave % nw])
    pen = dict(cv["pen"])
    if day == 4:
        pen = {k: (2 * p if p >= 2 else p) for k, p in pen.items()}
    mscale = (lambda m: (3 * m + 1) // 2) if day == 2 else (lambda m: m)
    mult = {2: {3: 2}, 3: {0: 2}, 5: {2: 3}}.get(day, {})
    crates = [(i, c, w, v * mult.get(c, 1), e, s) for i, c, w, v, e, s in cv["crates"]]
    alarms = list(cv["alarms"])
    nid = max((a[0] for a in alarms), default=0) + 1
    if day == 2:
        alarms.append((nid, 0, 9))
    if day == 5:
        alarms.append((nid, 0, 10))
    wins = [w for w in cv["windows"] if (w[0] + day) % 5 != 0]
    return {"name": name, "blocked": blocked, "pen": pen, "mscale": mscale, "crates": crates,
            "alarms": alarms, "windows": wins, "dest": cv["targets"][ti]}


def _wait_stats(res, alarms):
    arr = {a[0]: (a[1], a[2]) for a in alarms}
    w = [(t - arr[i][0], arr[i][1]) for i, t in zip(res["order"], res["ticks"])]
    if not w:
        return 0.0, 0, 0.0
    hi = [x for x, p in w if p >= 8]
    return round(sum(x for x, _ in w) / len(w), 2), max(x for x, _ in w), round(sum(hi) / len(hi), 2) if hi else 0.0


def run_day(cv, day, baseline=False):
    wd = world(cv, day)
    out = {"day": day, "event": wd["name"], "blocked_roads": len(wd["blocked"]), "dest": wd["dest"], "checks": [], "status": "OK"}
    adj = mod_b.build(wd["pen"], cv["roads"], wd["blocked"], wd["mscale"])
    reach, _ = mod_b.bfs(adj, 0, wd["dest"])
    out["reachable"] = len(reach["reach"])
    trip = wd["dest"] in reach["reach"]
    out["trip"] = trip
    if trip:
        if baseline:
            out["route"] = reach["route"]
            out["route_cost"] = mod_b.route_cost(adj, reach["route"])
        else:
            r, _ = mod_b.dijkstra(adj, 0, wd["dest"])
            out["route"], out["route_cost"] = r["route"], r["cost"]
        out["checks"].append("route_valid=" + str(inv.route_ok(adj, out["route"], 0, wd["dest"])))
        if day <= 6:
            ld, _ = (mod_a.greedy if baseline else mod_a.dp)(wd["crates"], cv["W"])
            out["load_value"], out["load_weight"], out["load_n"] = ld["value"], ld["weight"], len(ld["ids"])
            out["checks"].append("load_within_capacity=" + str(inv.load_ok(ld, wd["crates"], cv["W"])))
    else:
        out["status"] = "TRIP_SKIPPED"
    nodes = reach["reach"]
    cab, _ = mod_f.prim(nodes, cv["roads"], wd["blocked"]) if baseline else mod_f.kruskal(nodes, cv["roads"], wd["blocked"])
    out["cable_cost"] = cab["cost"]
    out["checks"].append("cable_connects_reachable=" + str(inv.cable_ok(nodes, cv["roads"], cab["roads"], wd["blocked"])))
    ws, _ = (mod_c.first_start(wd["windows"]) if baseline else mod_c.greedy_count(wd["windows"]))
    wv, _ = mod_c.dp_value(wd["windows"])
    out["windows_n"], out["windows_value_opt"] = ws["count"], wv["value"]
    out["checks"].append("windows_compatible=" + str(inv.windows_ok(ws["ids"], wd["windows"])))
    al, _ = (mod_d.fifo_release if baseline else mod_d.heap_release)(wd["alarms"])
    out["alarms_n"] = len(al["order"])
    out["wait_mean"], out["wait_max"], out["wait_p8plus"] = _wait_stats(al, wd["alarms"])
    out["checks"].append("each_alarm_released_once=" + str(inv.order_ok(al["order"], wd["alarms"])))
    return out


def run_campaign(cv, baseline=False):
    errs = validate_case(cv, "ABCDF")
    if errs:
        return [{"day": 0, "status": "FAIL", "note": "; ".join(errs)}]
    return [run_day(cv, d, baseline) for d in range(1, 8)]


def format_day(r, b=None):
    if r.get("status") == "FAIL":
        return "FAIL: " + r["note"]
    s = f"Day {r['day']} {r['event']:<18} blocked={r['blocked_roads']:<4} dest={r['dest']:<5} reachable={r['reachable']}\n"
    if r["trip"]:
        s += f"  route cost {r['route_cost']} ({len(r['route'])-1} roads)"
        if "load_value" in r:
            s += f" | load value {r['load_value']} weight {r['load_weight']} ({r['load_n']} crates)"
        s += "\n"
    else:
        s += "  destination unreachable: trip and loading skipped\n"
    s += f"  cable cost {r['cable_cost']} | windows {r['windows_n']} (best value {r['windows_value_opt']}) | alarms {r['alarms_n']}, mean wait {r['wait_mean']}, priority>=8 wait {r['wait_p8plus']}\n"
    s += "  checks: " + ", ".join(r["checks"]) + "\n"
    if b and b.get("trip"):
        d = []
        if "route_cost" in b:
            d.append(f"route +{b['route_cost'] - r['route_cost']}")
        if "load_value" in b and "load_value" in r:
            d.append(f"load -{r['load_value'] - b['load_value']}")
        d.append(f"windows -{r['windows_n'] - b['windows_n']}")
        d.append(f"p8+ wait +{round(b['wait_p8plus'] - r['wait_p8plus'], 2)}")
        s += "  baseline gap: " + ", ".join(d) + "\n"
    return s
