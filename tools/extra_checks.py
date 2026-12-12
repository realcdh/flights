"""Checks added after review (2026-12-13), same model and settings as experiment.py:
 (a) held-out results split by what the app actually faces: stairways with < 3 counted neighbours within R_NB
     (the model then falls back to the training-wide rate) vs >= 3, and stairways of 10+ counted steps (plan size);
 (b) Pittsburgh check with Pittsburgh left out of training (13 training cities), full table incl. B2;
 (c) plan availability: from each public stairway in a held-out city (a stand-in for where a user stands), is there a
     COUNTED stairway of 10+ steps within 600 m?
Usage: python3 -I tools/extra_checks.py <proto dir>  -> results/extra_checks.json"""
import json, math, sys, pathlib
import numpy as np
ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, str(ROOT / "tools"))
import experiment as E
import pittsburgh_check as P

R = json.loads((ROOT / "results/experiment.json").read_text())["settings"]["R_NB"]
data = {c: E.load(c) for c in E.SPLIT["train"] + E.SPLIT["held_out"]}
for rows in data.values():
    E.neighbour_rate(rows, R)
ok = lambda r: r["y"] and r["L"] >= 1.0

def table(tr, te, g, b2):
    y = [r["y"] for r in te]; p = E.fit_predict(tr, te, g)
    return {"B1": E.metrics(y, [r["L"] / E.TREAD for r in te]), "B2": E.metrics(y, [b2] * len(te)),
            "B3": E.metrics(y, [r["L"] * g for r in te]), "ours": E.metrics(y, p)}, p

out = {}
# (a)
tr = [r for c in E.SPLIT["train"] for r in data[c] if ok(r)]
g = float(np.median([r["y"] / r["L"] for r in tr])); b2 = float(np.median([r["y"] for r in tr]))
te = [r for c in E.SPLIT["held_out"] for r in data[c] if ok(r)]
_, p = table(tr, te, g, b2)
def sub(mask):
    idx = [i for i, r in enumerate(te) if mask(r)]; y = [te[i]["y"] for i in idx]
    return {"B1": E.metrics(y, [te[i]["L"] / E.TREAD for i in idx]), "B2": E.metrics(y, [b2] * len(idx)),
            "B3": E.metrics(y, [te[i]["L"] * g for i in idx]), "ours": E.metrics(y, [p[i] for i in idx])}
untagged = [r for c in E.SPLIT["held_out"] for r in data[c] if not r["y"] and r["L"] >= 1.0]
out["held_out_by_neighbours"] = {"lt3": sub(lambda r: r["nb_n"] < 3), "ge3": sub(lambda r: r["nb_n"] >= 3),
                                 "share_lt3_in_test": float(np.mean([r["nb_n"] < 3 for r in te]) * 100),
                                 "share_lt3_in_untagged": float(np.mean([r["nb_n"] < 3 for r in untagged]) * 100),
                                 "untagged_n": len(untagged)}
out["held_out_10plus"] = sub(lambda r: r["y"] >= 10)
# (b)
tr13 = [r for c in E.SPLIT["train"] if c != "pittsburgh" for r in data[c] if ok(r)]
g13 = float(np.median([r["y"] / r["L"] for r in tr13])); b213 = float(np.median([r["y"] for r in tr13]))
pgh = [r for r in data["pittsburgh"] if r["L"] >= 1.0]
city = json.loads((ROOT / "data/external/pittsburgh/city_steps.geojson").read_text())["features"]
pts = []
for f in city:
    n = f["properties"].get("number_of_steps"); geo = f["geometry"]
    if not n or n <= 0 or not geo: continue
    cs = geo["coordinates"] if geo["type"] == "LineString" else [q for part in geo["coordinates"] for q in part]
    m = cs[len(cs) // 2]; pts.append((m[1], m[0], int(n)))
used, pairs = set(), []
for lat, lon, n in pts:
    best, bd = None, P.MATCH_M
    for r in pgh:
        if r["id"] in used: continue
        d = E.hav({"lat": lat, "lon": lon}, {"lat": r["lat"], "lon": r["lon"]})
        if d < bd: best, bd = r, d
    if best is not None:
        used.add(best["id"]); pairs.append((best, n))
un = [(r, n) for r, n in pairs if not r["y"]]
rows = [r for r, _ in un]; y = [n for _, n in un]; p13 = E.fit_predict(tr13, rows, g13)
out["pittsburgh_left_out"] = {"training_cities": len(E.SPLIT["train"]) - 1, "n": len(rows), "g_rate": g13, "b2_const": b213,
                              "B1": E.metrics(y, [r["L"] / E.TREAD for r in rows]), "B2": E.metrics(y, [b213] * len(rows)),
                              "B3": E.metrics(y, [r["L"] * g13 for r in rows]), "ours": E.metrics(y, p13)}
# (c)
avail = {}
for c in E.SPLIT["held_out"]:
    rows = [r for r in data[c] if r["L"] >= 1.0]
    big = np.array([[r["lat"], r["lon"]] for r in rows if r["y"] and r["y"] >= 10])
    hit = 0
    for r in rows:
        if len(big):
            dy = (big[:, 0] - r["lat"]) * 111320.0; dx = (big[:, 1] - r["lon"]) * 111320.0 * math.cos(math.radians(r["lat"]))
            hit += bool(((dx * dx + dy * dy) <= 600.0 ** 2).any())
    avail[c] = {"positions": len(rows), "with_counted_10plus_within_600m_pct": hit / len(rows) * 100}
out["plan_availability"] = avail
(ROOT / "results/extra_checks.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
