"""Round-3 check (2026-12-13): does the 8-week plan still give the right dose where nobody counted?
For every counted stairway position in a held-out city, hide all counts, let the plan pick the biggest stairway within
600 m by a method's estimate (>= 10 steps, nearest on ties), set the number of climbs for a daily target, then compare
the steps really climbed (climbs x counted steps) with the target. Targets: week 1 = 199 steps (one trial ascent),
weeks 7-8 = 995 (five), Boreham et al. 2005. Same climbs rule as docs/core.js planClimbs().
Usage: python3 -I tools/round3.py <proto dir>  -> results/round3.json"""
import json, math, sys, pathlib
import numpy as np
ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, str(ROOT / "tools"))
import experiment as E

R = json.loads((ROOT / "results/experiment.json").read_text())["settings"]["R_NB"]
data = {c: E.load(c) for c in E.SPLIT["train"] + E.SPLIT["held_out"]}
for rows in data.values():
    E.neighbour_rate(rows, R)
ok = lambda r: r["y"] and r["L"] >= 1.0
tr = [r for c in E.SPLIT["train"] for r in data[c] if ok(r)]
g = float(np.median([r["y"] / r["L"] for r in tr]))
climbs = lambda target, steps: max(1, math.floor(target / steps + 0.5))  # = JS Math.round
out = {"targets": {"week1": 199, "week7_8": 995}, "cities": {}}
pooled = {m: {t: [] for t in out["targets"]} for m in ("ours", "B3", "counted")}
for c in E.SPLIT["held_out"]:
    te = [r for r in data[c] if ok(r)]
    est = {"ours": np.maximum(np.round(E.fit_predict(tr, te, g)), 1), "B3": np.maximum(np.round([r["L"] * g for r in te]), 1),
           "counted": np.array([r["y"] for r in te], float)}
    y = np.array([r["y"] for r in te], float)
    lat = np.array([r["lat"] for r in te]); lon = np.array([r["lon"] for r in te])
    for i in range(len(te)):
        dy = (lat - lat[i]) * 111320.0; dx = (lon - lon[i]) * 111320.0 * math.cos(math.radians(lat[i]))
        d2 = dx * dx + dy * dy; near = np.where(d2 <= 600.0 ** 2)[0]
        for m, e in est.items():
            cand = near[e[near] >= 10]
            if not len(cand):
                continue
            j = cand[np.lexsort((d2[cand], -e[cand]))[0]]
            for t, target in out["targets"].items():
                pooled[m][t].append(climbs(target, e[j]) * y[j] / target)
    out["cities"][c] = len(te)
def summ(v):
    v = np.array(v); return {"n": int(len(v)), "within20_pct": float((np.abs(v - 1) <= 0.2).mean() * 100),
                             "under80_pct": float((v < 0.8).mean() * 100), "over120_pct": float((v > 1.2).mean() * 100),
                             "median_ratio": float(np.median(v))}
out["dose"] = {m: {t: summ(v) for t, v in d.items()} for m, d in pooled.items()}
(ROOT / "results/round3.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out["dose"], indent=1))
