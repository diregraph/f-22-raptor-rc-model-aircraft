"""Fit check at reduced size: today's bays and openings (cad/build.py) scaled by s, against the off-the-shelf parts a
~680 g aircraft would use. Dimensions of bought parts are typical catalogue sizes (approximate; check the datasheet
before buying). Run: python3 analysis/scale_fit.py [scale]   (default 0.60; writes site/analysis/scale_fit.json)"""
import json, os, sys
s = float(sys.argv[1]) if len(sys.argv) > 1 else 0.60
here = os.path.dirname(os.path.abspath(__file__))
# space available today (mm): length, width, height, from cad/build.py
SPACE = {"battery bay": (148, 160, 35),             # CAV x -58..90, z +-80, floor -21 to top 14
         "nose bay": (70, 60, 40),                  # NB x 344..414, z +-30, floor -14 to top 26
         "nozzle board bay": (42, 12, 28),          # NZ board x -248..-206, z 56..68, y -20..8
         "main fan bore (diameter)": (86.2,),       # DUCT_R 43.1
         "lift fan hole (diameter)": (144.8,),      # LIFT_HOLE_R 72.4
         "roll fan duct (diameter)": (137,),
         "fuselage depth at the fan": (84,)}        # y_top 38 to y_bot -46
# what goes there at ~680 g (one choice each; lightest common part that does the job)
PARTS = {"battery bay": ("4S 850 mAh LiPo, ~100 g", (60, 31, 30)),
         "nose bay": ("H743 wing-type flight controller", (52, 28, 12)),
         "nozzle board bay": ("RP2040-Zero + 2 x DRV8833 stack", (24, 18, 12)),
         "main fan bore (diameter)": ("50 mm fan, 1404-size motor", (50,)),
         "lift fan hole (diameter)": ("~90 mm printed fan, 2004-size motor", (92,)),
         "roll fan duct (diameter)": ("3 in propeller, 1404 motor", (78,)),
         "fuselage depth at the fan": ("lift fan stack: motor + rotor + shroud", (42,))}
rows = []
for k, dims in SPACE.items():
    have = [round(d * s, 1) for d in dims]; name, need = PARTS[k]
    if len(dims) == 1: ok = need[0] <= have[0]
    else: ok = sorted(need) <= sorted(have) and all(a <= b for a, b in zip(sorted(need), sorted(have)))
    rows.append(dict(space=k, available=have, part=name, needs=list(need), fits=bool(ok)))
    print(f"{k:28s} {str(have):22s} {name:46s} {str(list(need)):16s} {'fits' if ok else 'DOES NOT FIT'}")
json.dump(dict(scale=s, rows=rows), open(os.path.join(here, "..", "site", "analysis", "scale_fit.json"), "w"), indent=1)
