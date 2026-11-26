"""Balance and hover check of the 60% aircraft. Every part of the skeleton version moves to 60% of its position; its mass
follows the scale-study rule for its group (analysis/scale_study.py), except the fixed parts (flight controller,
receiver, FPV), which keep their real mass. The neutral point scales with the shape. Fan capacity scales with the
weight (same disc loading, so the same 60% hover load is the design point); the check is whether the balance point
still lets the three fans share the load. Run: python3 analysis/mini_score.py  (writes site/analysis/mini_score.json)"""
import json, os, math, numpy as np
from scipy.optimize import linprog
import scale_study as SS
here = os.path.dirname(os.path.abspath(__file__)); site = os.path.join(here, "..", "site", "analysis")
S = 0.60; P = SS.P; D = P["D"]
row = next(r for r in json.load(open(os.path.join(site, "scale.json")))["rows"] if abs(r["scale"] - S) < 1e-9)
full = SS.mass(1.0, SS.M0); small = row["groups"]
MOVE = {"fpvVtx": -120.0}         # full-size x: the video transmitter moves behind the battery to trim the nose-heavy small aircraft
parts = []
for p in [q for q in SS.parts if q["id"] != "fpvPanTilt"]:        # owner 2026-11-27: fixed camera, no pan/tilt
    g = SS.classify(p); k = small[g] / full[g] if full[g] else 1
    m = SS.FIXED[p["id"]] if g == "fixed" else p["mass"] * k
    if g == "servos": m = max(p["mass"] * S ** 2.5, 3 if p["id"].startswith("nz") else 2)
    parts.append(dict(id=p["id"], mass=m, x=MOVE.get(p["id"], p["cg"][0]) * S))
m = sum(p["mass"] for p in parts)
base = json.load(open(os.path.join(here, "baseline_aero.json"))); npx = -base["neutral_point_mm_behind_datum"] * S; mac = 240.0 * S
T = {t["id"]: t for t in P["thrusters"]}; k = m / SS.M0
cap = np.array([T["F"]["maxG"], T["M"]["maxG"] * 0.85, T["L"]["maxG"] + T["R"]["maxG"]]) * k
bat = next(p for p in parts if p["id"] == "battery")
def at(bx):
    cg = (sum(p["mass"] * p["x"] for p in parts if p is not bat) + bat["mass"] * bx) / m
    arms = np.array([D["fanX"] * S - cg, -403.5 * S - cg, D["rollX"] * S - cg])
    r = linprog([0, 0, 0, 1], A_ub=[[1, 0, 0, -1], [0, 1, 0, -1], [0, 0, 1, -1]], b_ub=[0, 0, 0], A_eq=[list(cap) + [0], list(cap * arms) + [0]], b_eq=[m, 0], bounds=[(0.05, 1)] * 3 + [(0, 1)])
    return cg, (float(r.x[3]) if r.success else 9.0), r
xs = np.linspace(D["battery"]["xMin"] * S, D["battery"]["xMax"] * S, 80)
ok = [bx for bx in xs if 5 <= (at(bx)[0] - npx) / mac * 100 <= 12]
best = min(ok or xs, key=lambda bx: at(bx)[1]); cg, worst, r = at(best)
out = dict(scale=S, mass=round(m), battery_x=round(float(best), 1), cg=round(cg, 1), margin=round((cg - npx) / mac * 100, 1), hover_worst=round(worst, 3),
           hover=dict(lift=round(float(r.x[0]), 3), nozzle=round(float(r.x[1]), 3), roll=round(float(r.x[2]), 3)), stall=row["stall"], hover_min=round(3.4 * (row["battery_g"] / 300) / (m / 1992), 1),
           fans=dict(lift_g=round(cap[0]), nozzle_g=round(cap[1]), roll_pair_g=round(cap[2])))
print(out); json.dump(out, open(os.path.join(site, "mini_score.json"), "w"), indent=1)
