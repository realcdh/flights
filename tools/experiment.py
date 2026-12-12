"""Core-claim experiment: can the missing step count of an OpenStreetMap stairway be filled from the map
better than (B1) length / 0.28 m tread and (B2) the training cities' median count?
Ground truth = step_count that mappers counted on site. Split by city, fixed in data/split.json.
Usage: python3 -I tools/experiment.py <proto dir>"""
import json, math, sys, pathlib, statistics as st
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
RAW, RES = ROOT / "data/raw", ROOT / "results"
SPLIT = json.loads((ROOT / "data/split.json").read_text())
R_NB = 400.0          # neighbour radius (m) — chosen from RADII by leave-one-city-out CV on training cities only
RADII = (200.0, 400.0, 800.0)
TREAD = 0.28          # B1: ADA 504.2 minimum tread depth, 11 in

def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))

def excluded(t):  # the same filter the app applies: indoor, underground, private, escalators
    return (t.get("indoor") in ("yes", "room", "corridor") or t.get("tunnel") in ("yes", "building_passage")
            or t.get("location") in ("underground", "indoor") or "level" in t
            or t.get("access") in ("private", "no") or t.get("foot") in ("private", "no")
            or t.get("conveying") not in (None, "no"))

def load(city):
    rows = []
    for w in json.loads((RAW / f"{city}.json").read_text())["elements"]:
        t, g = w.get("tags", {}), w.get("geometry") or []
        if len(g) < 2 or excluded(t):
            continue
        L = sum(hav(g[i], g[i + 1]) for i in range(len(g) - 1))
        sc = t.get("step_count", "")
        y = int(sc) if sc.isdigit() and 0 < int(sc) <= 2000 else None
        c = g[len(g) // 2]
        chord = hav(g[0], g[-1])
        try: width = float(t.get("width", "nan"))
        except ValueError: width = float("nan")
        rows.append(dict(id=w["id"], city=city, L=L, n=len(g), y=y, lat=c["lat"], lon=c["lon"],
                         incline=int("incline" in t), handrail=int(t.get("handrail") == "yes"),
                         paved=int(t.get("surface") in ("concrete", "paving_stones", "asphalt", "stone", "sett", "metal", "wood")),
                         ramp=int(t.get("ramp") == "yes"), lit=int(t.get("lit") == "yes"), raw_sc=sc,
                         straight=chord / L if L > 0 else 1.0, width=width if width == width and 0 < width < 50 else 0.0))
    return rows

def neighbour_rate(rows, radius):
    """median steps-per-metre of tagged stairways within radius, excluding the stairway itself"""
    tagged = [r for r in rows if r["y"] and r["L"] >= 1.0]
    lat = np.array([r["lat"] for r in tagged]); lon = np.array([r["lon"] for r in tagged])
    rate = np.array([r["y"] / r["L"] for r in tagged]); ids = np.array([r["id"] for r in tagged])
    for r in rows:
        if not len(tagged):
            r["nb_rate"], r["nb_n"] = float("nan"), 0; continue
        dy = (lat - r["lat"]) * 111320.0; dx = (lon - r["lon"]) * 111320.0 * math.cos(math.radians(r["lat"]))
        m = (dx * dx + dy * dy <= radius * radius) & (ids != r["id"])
        r["nb_n"] = int(m.sum())
        r["nb_rate"] = float(np.median(rate[m])) if m.any() else float("nan")

def feats(r, g_rate):
    nb = r["nb_rate"] if r["nb_n"] >= 3 and not math.isnan(r["nb_rate"]) else g_rate
    return [math.log(max(r["L"], 0.5)), math.log(nb), min(r["nb_n"], 50), r["n"] / max(r["L"], 0.5),
            r["incline"], r["handrail"], r["paved"], r["ramp"], r["lit"], r["straight"], r["width"]]

def metrics(y, p):
    y = np.asarray(y, float); p = np.maximum(np.round(np.asarray(p, float)), 1)
    ape = np.abs(p - y) / y
    return dict(n=int(len(y)), MAPE=float(np.mean(ape) * 100), MdAPE=float(np.median(ape) * 100),
                MedAE=float(np.median(np.abs(p - y))), within20=float(np.mean(ape <= 0.2) * 100),
                total_err=float((p.sum() - y.sum()) / y.sum() * 100))

def fit_predict(train_rows, test_rows, g_rate):
    X = np.array([feats(r, g_rate) for r in train_rows]); y = np.log([r["y"] for r in train_rows])
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, min_samples_leaf=40, random_state=0)
    m.fit(X, y)
    return np.exp(m.predict(np.array([feats(r, g_rate) for r in test_rows])))

def loco_cv(tr, g_rate):
    cv = {"B1": [], "B2": [], "B3": [], "ours": [], "y": []}
    for hold in SPLIT["train"]:
        a = [r for r in tr if r["city"] != hold]; b = [r for r in tr if r["city"] == hold]
        if not b: continue
        cv["y"] += [r["y"] for r in b]; cv["B1"] += [r["L"] / TREAD for r in b]
        cv["B2"] += [float(np.median([r["y"] for r in a]))] * len(b)
        ra = float(np.median([r["y"] / r["L"] for r in a])); cv["B3"] += [r["L"] * ra for r in b]
        cv["ours"] += list(fit_predict(a, b, g_rate))
    return cv

def main():
    global R_NB
    data = {c: load(c) for c in SPLIT["train"] + SPLIT["held_out"]}
    tr = [r for c in SPLIT["train"] for r in data[c] if r["y"] and r["L"] >= 1.0]
    g_rate = float(np.median([r["y"] / r["L"] for r in tr]))
    b2_const = float(np.median([r["y"] for r in tr]))
    radius_cv = {}
    for R in RADII:  # settings chosen on training cities only
        for c in SPLIT["train"]:
            neighbour_rate(data[c], R)
        cv = loco_cv(tr, g_rate)
        radius_cv[R] = metrics(cv["y"], cv["ours"])
    R_NB = min(RADII, key=lambda R: radius_cv[R]["MAPE"])
    for c, rows in data.items():
        neighbour_rate(rows, R_NB)
    cv = loco_cv(tr, g_rate)
    out = {"radius_cv": {str(k): v for k, v in radius_cv.items()}, "settings": dict(R_NB=R_NB, TREAD=TREAD, g_rate_train=g_rate, b2_const=b2_const),
           "train_cv": {k: metrics(cv["y"], cv[k]) for k in ("B1", "B2", "B3", "ours")}, "held_out": {}, "per_city": {}}
    ratio = np.array(cv["y"]) / np.maximum(np.array(cv["ours"]), 1e-9)
    out["settings"]["BAND"] = [float(np.percentile(ratio, 20)), float(np.percentile(ratio, 80))]
    te = [r for c in SPLIT["held_out"] for r in data[c] if r["y"] and r["L"] >= 1.0]
    p_ours = fit_predict(tr, te, g_rate)
    y = [r["y"] for r in te]
    out["held_out"] = {"B1": metrics(y, [r["L"] / TREAD for r in te]), "B2": metrics(y, [b2_const] * len(te)),
                       "B3": metrics(y, [r["L"] * g_rate for r in te]), "ours": metrics(y, p_ours)}
    for c in SPLIT["held_out"]:
        idx = [i for i, r in enumerate(te) if r["city"] == c]
        yc = [y[i] for i in idx]
        out["per_city"][c] = {"B1": metrics(yc, [te[i]["L"] / TREAD for i in idx]),
                              "ours": metrics(yc, [p_ours[i] for i in idx]), "B2": metrics(yc, [b2_const] * len(idx)),
                              "B3": metrics(yc, [te[i]["L"] * g_rate for i in idx])}
    # size buckets and coverage
    buckets = [(1, 5), (6, 15), (16, 40), (41, 2000)]
    out["by_size"] = {f"{a}-{b}": {k: metrics([y[i] for i in range(len(te)) if a <= y[i] <= b], v)
                                  for k, v in (("B1", [te[i]["L"] / TREAD for i in range(len(te)) if a <= y[i] <= b]),
                                               ("B3", [te[i]["L"] * g_rate for i in range(len(te)) if a <= y[i] <= b]),
                                               ("ours", [p_ours[i] for i in range(len(te)) if a <= y[i] <= b]))}
                      for a, b in buckets}
    cov = {}
    for c, rows in data.items():
        cov[c] = dict(stairways=len(rows), with_count=sum(1 for r in rows if r["y"]),
                      bad_tag=sum(1 for r in rows if r["raw_sc"] and not r["y"]))
    out["coverage"] = cov
    # worst failures for the failure table
    err = sorted(range(len(te)), key=lambda i: -abs(max(round(p_ours[i]), 1) - y[i]) / y[i])[:15]
    out["worst"] = [dict(city=te[i]["city"], osm_way=te[i]["id"], length_m=round(te[i]["L"], 1), counted=y[i],
                         ours=int(max(round(p_ours[i]), 1)), B1=int(max(round(te[i]["L"] / TREAD), 1)), B3=int(max(round(te[i]["L"] * g_rate), 1))) for i in err]
    RES.mkdir(exist_ok=True)
    (RES / "experiment.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("settings", "train_cv", "held_out")}, indent=1))

if __name__ == "__main__":
    main()
