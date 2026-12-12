"""Round-2 checks (2026-12-13), settings fixed on training cities only, then applied once to held-out cities:
 (a) long-stair switch: when Flights predicts more than T steps, use B3 (length x training rate) instead.
     T is chosen from THRESH by leave-one-city-out CV mean error on training cities (inf = never switch).
 (b) the plan's "10+ steps" call: of held-out counted stairways a method says have 10+ steps, the share that really do,
     and the share of real 10+ stairways it finds.
 (c) where a plan is possible at all: from every public stairway in a held-out city, a 10+ step stairway within 600 m
     counted only, vs counted or filled (filled = Flights' prediction for uncounted ways).
 (d) held-out predictions for the scatter chart -> results/heldout_predictions.csv
Usage: python3 -I tools/round2.py <proto dir>  -> results/round2.json"""
import json, math, sys, pathlib, csv
import numpy as np
ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, str(ROOT / "tools"))
import experiment as E

THRESH = (20, 30, 40, 60, 100, math.inf)
R = json.loads((ROOT / "results/experiment.json").read_text())["settings"]["R_NB"]
data = {c: E.load(c) for c in E.SPLIT["train"] + E.SPLIT["held_out"]}
for rows in data.values():
    E.neighbour_rate(rows, R)
ok = lambda r: r["y"] and r["L"] >= 1.0
tr = [r for c in E.SPLIT["train"] for r in data[c] if ok(r)]
g = float(np.median([r["y"] / r["L"] for r in tr]))
out = {}

def switch(p, b3, T):
    return np.where(np.asarray(p) > T, np.asarray(b3), np.asarray(p))

# (a) choose T on training CV
cv = E.loco_cv(tr, g)
cv_b3 = np.array(cv["B3"]); cv_p = np.array(cv["ours"]); cv_y = cv["y"]
out["threshold_cv"] = {str(T): E.metrics(cv_y, switch(cv_p, cv_b3, T)) for T in THRESH}
T_best = min(THRESH, key=lambda T: out["threshold_cv"][str(T)]["MAPE"])
out["T"] = None if T_best == math.inf else T_best
te = [r for c in E.SPLIT["held_out"] for r in data[c] if ok(r)]
y = np.array([r["y"] for r in te]); p = E.fit_predict(tr, te, g); b3 = np.array([r["L"] * g for r in te]); b1 = np.array([r["L"] / E.TREAD for r in te])
hy = switch(p, b3, T_best)
big = y >= 41
out["held_out_switch"] = {"ours": E.metrics(y, p), "switch": E.metrics(y, hy), "B3": E.metrics(y, b3),
                          "41plus_ours": E.metrics(y[big], p[big]), "41plus_switch": E.metrics(y[big], hy[big]),
                          "41plus_B3": E.metrics(y[big], b3[big])}
# (b) the 10+ call
def call(pred):
    pr = np.maximum(np.round(pred), 1) >= 10; tru = y >= 10
    return {"said_10plus": int(pr.sum()), "precision_pct": float((pr & tru).sum() / max(pr.sum(), 1) * 100),
            "recall_pct": float((pr & tru).sum() / max(tru.sum(), 1) * 100)}
out["call_10plus"] = {"B1": call(b1), "B3": call(b3), "ours": call(p), "switch": call(hy), "real_10plus": int((y >= 10).sum())}
# (c) plan possible
untag = [r for c in E.SPLIT["held_out"] for r in data[c] if not r["y"] and r["L"] >= 1.0]
pu = E.fit_predict(tr, untag, g)
pu = switch(pu, np.array([r["L"] * g for r in untag]), T_best)
fill10 = {id(r): bool(round(v) >= 10) for r, v in zip(untag, pu)}
avail = {}
for c in E.SPLIT["held_out"]:
    rows = [r for r in data[c] if r["L"] >= 1.0]
    cnt = np.array([[r["lat"], r["lon"]] for r in rows if r["y"] and r["y"] >= 10]).reshape(-1, 2)
    anyb = np.array([[r["lat"], r["lon"]] for r in rows if (r["y"] and r["y"] >= 10) or (not r["y"] and fill10.get(id(r)))]).reshape(-1, 2)
    def share(pts):
        hit = 0
        for r in rows:
            if len(pts):
                dy = (pts[:, 0] - r["lat"]) * 111320.0; dx = (pts[:, 1] - r["lon"]) * 111320.0 * math.cos(math.radians(r["lat"]))
                hit += bool(((dx * dx + dy * dy) <= 600.0 ** 2).any())
        return hit / len(rows) * 100
    avail[c] = {"positions": len(rows), "counted_only_pct": share(cnt), "counted_or_filled_pct": share(anyb)}
out["plan_possible"] = avail
# (d)
with open(ROOT / "results/heldout_predictions.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["city", "osm_way", "length_m", "counted", "flights", "length_rule_B3"])
    for r, a, b in zip(te, p, b3):
        w.writerow([r["city"], r["id"], round(r["L"], 2), r["y"], max(round(float(a)), 1), max(round(float(b)), 1)])
(ROOT / "results/round2.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("T", "held_out_switch", "call_10plus", "plan_possible")}, indent=1))
