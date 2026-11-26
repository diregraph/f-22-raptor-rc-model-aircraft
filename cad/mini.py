"""Concept CAD of the 60% aircraft (owner's choice, 2026-11-26: mid size, deeper belly, keep 4S).

Outer shape: today's body, nose, canopy, wings, tailplanes and fins from build.py, with the belly under the battery bay
dropped so a 4S 850 mAh pack fits, then scaled to S. Inside: the generated skeleton (analysis/skeleton.py) scaled to S,
and the bought parts at their real size (not scaled), so the picture shows what really fits.
Concept only: no bays, wells or sockets are cut yet. Run: python3 cad/mini.py  (writes site/cad/mini/*.stl and mini.json)
"""
import json, os, sys, math
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import cadquery as cq
import build as B
S = 0.60
DROP = 15.0                 # full-size mm the belly drops at the battery bay: 9 mm at 60% (scale_fit.py: bay 21 mm deep, pack 30 mm)
out = os.path.join(here, "..", "site", "cad", "mini"); os.makedirs(out, exist_ok=True)
B.MID = [(x, w, tw, bw, yt, yb - (DROP if x in (130.0, 30.0) else DROP / 2 if x == -170.0 else 0.0), yc, n) for (x, w, tw, bw, yt, yb, yc, n) in B.MID]
B._cache.clear()
def scaled(wp): return cq.Workplane("XY").newObject([wp.val().scale(S)])
def to_aircraft(shape):     # build.py models in CadQuery axes (x, -z, y); the site uses aircraft axes (x, y, z)
    return shape.rotate((0, 0, 0), (1, 0, 0), -90)
parts = {"body": B.body_master(), "nose": B.nose_loft(), "canopy": B.canopy_solid()}
GHOST = ("body", "nose")      # drawn as a ghost only; the printed skin is skin_*
for sd, nm in ((1, "R"), (-1, "L")):
    parts["wingIn" + nm] = B.wing_panel(B.WING["root_z"] - B.WING["bury"], B.WING["mid_z"], sd)
    parts["wingOut" + nm] = B.wing_panel(B.WING["mid_z"], B.WING["tip_z"], sd)
    parts["stab" + nm] = B.stab(sd); parts["fin" + nm] = B.fin(sd)
info = {}
for k, p in parts.items():
    sp = to_aircraft(scaled(p)); bb = sp.val().BoundingBox()
    cq.exporters.export(sp, os.path.join(out, k + ".stl"), tolerance=0.05, angularTolerance=0.3)
    info[k] = dict(area_cm2=round(sp.val().Area() / 100, 1), bbox=[round(v, 1) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)])
    print(k, info[k])
# ---- skin: hollow the body and nose to a 0.9 mm wall (at 60%), cut the lift-fan hole and lift off the battery hatch
T = 0.9 / S
inner = B.loft([B.secwire(x, w - T, tw - T, bw - T, yt - T, yb + T, yc, n) for (x, w, tw, bw, yt, yb, yc, n) in B.MID], ruled=False)
hump = [(298.0, 80.0, 50.0, 45.0), (250.0, 89.0, 60.0, 48.0), (170.0, 89.0, 60.0, 49.0), (110.0, 72.0, 48.0, 50.0), (-10.0, 60.0, 42.0, 50.0), (-139.0, 54.0, 38.0, 48.0)]
inner = inner.union(B.loft([B.secwire(x, w - T, tw - T, w - T, top - T, 10.0, 20.0, 2.3) for x, w, tw, top in hump], ruled=False))
inner = inner.union(B.cyl("x", B.NAC_R - T, B.X_NOTCH + 1, B.PLENUM[0], B.Y_AX, 0))
skin = parts["body"].cut(inner).cut(B.cyl("y", B.LIFT_HOLE_R, -80, 80, B.FAN_X, 0))
hatch_box = B.box(B.HATCH["x0"], B.HATCH["x1"], 10.0, 90.0, -B.HATCH["z"], B.HATCH["z"])
hatch = skin.intersect(hatch_box); skin = skin.cut(hatch_box)
nose_in = B.loft([B.secwire(x, w - T, tw - T, bw - T, yt - T, yb + T, yc, n) for (x, w, tw, bw, yt, yb, yc, n) in B.NOSE[:-2]])
nose_skin = parts["nose"].cut(nose_in)
skins = {"skin_body": skin, "skin_hatch": hatch, "skin_nose": nose_skin}
for k, p in skins.items():
    sp = to_aircraft(scaled(p)); cq.exporters.export(sp, os.path.join(out, k + ".stl"), tolerance=0.05, angularTolerance=0.3)
    a = sp.val().Area() / 2; info[k] = dict(area_cm2=round(a / 100, 1), mass_g=round(a * 0.55 * 0.62e-3, 1), solids=sp.solids().size()); print(k, info[k])
# real-size bought parts at their scaled positions (centre x, y, z; size l, h, w), mm
P = json.load(open(os.path.join(here, "..", "analysis", "parts.json")))
pos = {p["id"]: [c * S for c in p["cg"]] for p in P["parts"]}
bought = {"4S 850 mAh battery": (pos["battery"][0], pos["battery"][1] - 4, 0, 60, 30, 31),
          "30 x 30 flight controller + 4-in-1 speed controller stack": (pos["esp32"][0] - 8, 0, 0, 36, 16, 36),
          "ELRS receiver": (pos["rx"][0] - 20, 8, 0, 14, 4, 11),
          "FPV camera": (455 * S, 22 * S, 0, 14, 14, 14), "Video transmitter": (330 * S, 4, 0, 20, 5, 20),
          "Nozzle board (RP2040-Zero)": (pos["esp32"][0] - 34, 0, 0, 24, 6, 18)}
motors = {"Lift fan 2004 motor": (210 * S, 0, 0, 20, 14), "Main fan 1404 motor": (-218 * S, 2 * S, 0, 18, 15),
          "Roll 1404 motor L": (-139 * S, -8, -193 * S, 18, 15), "Roll 1404 motor R": (-139 * S, -8, 193 * S, 18, 15)}
sk = json.load(open(os.path.join(here, "..", "site", "analysis", "skeleton.json")))["skeleton"]
tubes = [dict(p=[c * S for c in t["p"]], q=[c * S for c in t["q"]], d=6.0 if t["tube"].startswith(("6", "8")) else 8.0) for t in sk["tubes"]]
fans = dict(lift=dict(c=[210 * S, 10 * S, 0], r=43.0), main=dict(c=[-218 * S, 2 * S, 0], r=25.0), roll=[dict(c=[-139 * S, 2, z * 193 * S], r=39.0) for z in (-1, 1)])
# clearance: does each bought box sit inside the scaled body?
body = to_aircraft(scaled(parts["body"])).union(to_aircraft(scaled(parts["nose"])))
fit = {}
for n, (x, y, z, l, h, w) in bought.items():
    bx = cq.Workplane("XY").box(l, h, w).translate((x, y, z))
    inside = bx.intersect(body).val().Volume() / (l * h * w)
    fit[n] = round(inside, 3); print(f"{n:58s} {inside * 100:5.1f}% inside the skin")
json.dump(dict(scale=S, drop_mm=DROP * S, parts=info, bought={k: list(v) for k, v in bought.items()}, motors={k: list(v) for k, v in motors.items()},
               tubes=tubes, fans=fans, fit=fit), open(os.path.join(out, "mini.json"), "w"), indent=1)
