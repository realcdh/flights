"""External check: the City of Pittsburgh's own stair inventory (WPRDC 「City of Pittsburgh Steps」, CC BY,
number_of_steps counted by the city) against OSM stairways. Two questions:
 (a) on OSM stairways that HAVE step_count: how far apart are two independent counts (city vs mapper)?  -> noise floor
 (b) on OSM stairways WITHOUT step_count (the case Flights fills): Flights vs B1 vs B2 against the city's count.
Match = city stairway midpoint within 25 m of an OSM stairway midpoint, nearest one, one-to-one.
Usage: python3 -I tools/pittsburgh_check.py <proto dir>"""
import json, math, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "tools"))
import experiment as E

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
MATCH_M = 25.0

def main():
    split = E.SPLIT
    data = {c: E.load(c) for c in split["train"] + split["held_out"]}
    for rows in data.values():
        E.neighbour_rate(rows, json.loads((ROOT / "results/experiment.json").read_text())["settings"]["R_NB"])
    tr = [r for c in split["train"] for r in data[c] if r["y"] and r["L"] >= 1.0]
    g_rate = float(np.median([r["y"] / r["L"] for r in tr])); b2 = float(np.median([r["y"] for r in tr]))
    pgh = [r for r in data["pittsburgh"] if r["L"] >= 1.0]
    city = json.loads((ROOT / "data/external/pittsburgh/city_steps.geojson").read_text())["features"]
    pts = []
    for f in city:
        n = f["properties"].get("number_of_steps"); g = f["geometry"]
        if not n or n <= 0 or not g: continue
        cs = g["coordinates"] if g["type"] == "LineString" else [p for part in g["coordinates"] for p in part]
        m = cs[len(cs) // 2]; pts.append((m[1], m[0], int(n), f["properties"].get("name", "")))
    used, pairs = set(), []
    for lat, lon, n, name in pts:
        best, bd = None, MATCH_M
        for r in pgh:
            if r["id"] in used: continue
            d = E.hav({"lat": lat, "lon": lon}, {"lat": r["lat"], "lon": r["lon"]})
            if d < bd: best, bd = r, d
        if best is not None:
            used.add(best["id"]); pairs.append((best, n, name, bd))
    tagged = [(r, n) for r, n, _, _ in pairs if r["y"]]
    untagged = [(r, n) for r, n, _, _ in pairs if not r["y"]]
    out = {"city_records_with_count": len(pts), "matched": len(pairs), "matched_osm_tagged": len(tagged),
           "matched_osm_untagged": len(untagged), "match_radius_m": MATCH_M}
    if tagged:
        out["noise_floor_mapper_vs_city"] = E.metrics([n for _, n in tagged], [r["y"] for r, _ in tagged])
    if untagged:
        rows = [r for r, _ in untagged]; y = [n for _, n in untagged]
        p = E.fit_predict(tr, rows, g_rate)
        out["untagged"] = {"B1": E.metrics(y, [r["L"] / E.TREAD for r in rows]), "B2": E.metrics(y, [b2] * len(rows)), "B3": E.metrics(y, [r["L"] * g_rate for r in rows]),
                           "ours": E.metrics(y, p)}
    (ROOT / "results/pittsburgh_check.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
