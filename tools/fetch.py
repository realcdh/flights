"""Fetch every highway=steps way (with geometry and tags) for a fixed list of city boxes from the
OpenStreetMap Overpass API. Data (c) OpenStreetMap contributors, ODbL 1.0."""
import json, sys, time, pathlib, urllib.request, urllib.parse

CITIES = {  # name: (south, west, north, east) — central boxes, fixed before any result was seen
    "boston":       (42.30, -71.15, 42.40, -71.00),
    "new_york":     (40.68, -74.03, 40.82, -73.90),
    "seattle":      (47.55, -122.42, 47.70, -122.25),
    "san_francisco":(37.70, -122.52, 37.82, -122.36),
    "pittsburgh":   (40.38, -80.05, 40.50, -79.90),
    "cincinnati":   (39.08, -84.58, 39.18, -84.44),
    "los_angeles":  (34.00, -118.35, 34.12, -118.20),
    "portland":     (45.47, -122.75, 45.58, -122.60),
    "lisbon":       (38.69, -9.23, 38.79, -9.09),
    "porto":        (41.13, -8.68, 41.19, -8.55),
    "genoa":        (44.38, 8.88, 44.45, 9.00),
    "naples":       (40.81, 14.15, 40.88, 14.30),
    "barcelona":    (41.35, 2.10, 41.45, 2.23),
    "edinburgh":    (55.91, -3.25, 55.98, -3.12),
    "prague":       (50.03, 14.35, 50.12, 14.50),
    "vienna":       (48.17, 16.30, 48.25, 16.42),
    "seoul":        (37.50, 126.90, 37.62, 127.08),
    "busan":        (35.07, 128.98, 35.20, 129.12),
    "hong_kong":    (22.26, 114.12, 22.32, 114.23),
    "wellington":   (-41.34, 174.74, -41.26, 174.82),
}
URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw")

def fetch(name, box):
    path = OUT / f"{name}.json"
    if path.exists() and path.stat().st_size > 1000:
        return json.loads(path.read_text())
    s, w, n, e = box
    q = f'[out:json][timeout:180];way["highway"="steps"]({s},{w},{n},{e});out tags geom;'
    for attempt in range(12):
        req = urllib.request.Request(URLS[attempt % len(URLS)], data=urllib.parse.urlencode({"data": q}).encode(),
                                     headers={"User-Agent": "flights-stairs-research/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                raw = r.read()
            d = json.loads(raw)
            tmp = path.with_suffix(".tmp"); tmp.write_bytes(raw); tmp.rename(path)  # D46: write only a complete reply
            return d
        except Exception as ex:
            print(name, "retry", attempt, ex, flush=True); time.sleep(20)
    raise SystemExit(f"failed {name}")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, box in CITIES.items():
        d = fetch(name, box)
        ways = d["elements"]
        tagged = sum(1 for x in ways if "step_count" in x.get("tags", {}))
        print(f"{name}: {len(ways)} ways, {tagged} with step_count", flush=True)
        time.sleep(5)
