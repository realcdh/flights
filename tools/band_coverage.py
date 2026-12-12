"""How often does the range Flights shows for a filled stairway (prediction x BAND, BAND = 20th/80th percentile of
count/prediction in training-city CV) contain the counted value, on held-out cities and on Pittsburgh's city inventory?
Usage: python3 -I tools/band_coverage.py <proto dir>"""
import json, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / "tools"))
import experiment as E
ROOT = pathlib.Path(sys.argv[1])
res = json.loads((ROOT / "results/experiment.json").read_text()); R = res["settings"]["R_NB"]; lo, hi = res["settings"]["BAND"]
data = {c: E.load(c) for c in E.SPLIT["train"] + E.SPLIT["held_out"]}
for rows in data.values(): E.neighbour_rate(rows, R)
tr = [r for c in E.SPLIT["train"] for r in data[c] if r["y"] and r["L"] >= 1.0]
g = float(np.median([r["y"] / r["L"] for r in tr]))
te = [r for c in E.SPLIT["held_out"] for r in data[c] if r["y"] and r["L"] >= 1.0]
p = E.fit_predict(tr, te, g); y = np.array([r["y"] for r in te])
lo_v = np.maximum(np.round(p * lo), 1); hi_v = np.maximum(np.round(p * hi), lo_v)
inside = (y >= lo_v) & (y <= hi_v)
big = y >= 10
out = {"band": [lo, hi], "held_out_n": int(len(y)), "held_out_inside_pct": float(inside.mean() * 100),
       "held_out_10plus_n": int(big.sum()), "held_out_10plus_inside_pct": float(inside[big].mean() * 100)}
(ROOT / "results/band_coverage.json").write_text(json.dumps(out, indent=1)); print(out)
