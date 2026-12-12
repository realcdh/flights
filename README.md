# Flights

Step counts for the public stairs near you, as an 8-week climbing plan.

**Live:** https://realcdh.github.io/flights/ · **Accuracy:** https://realcdh.github.io/flights/results.html · full tables in [results/RESULTS.md](results/RESULTS.md)

OpenStreetMap has 2,170,300 stairways (`highway=steps`), but at most 518,597 of them carry a `step_count`
(taginfo, 2026-12-12). Flights keeps every count a mapper made on site (black lines) and fills the missing ones from the
stairway's length and the counted stairways around it, shown as a range (grey dashed lines). A plan card turns your
minutes into ascents of the biggest counted stairway nearby at 90 steps a minute, the pace used by Boreham et al.
(Br J Sports Med 2005;39:590–593).

## Use
Open `docs/index.html` through any static server (`python3 -m http.server -d docs`), search a place, use your location
or click the map. Boston, New York and Seattle load from `docs/cache/`; anywhere else is fetched live from the Overpass API.
Nothing runs on a server of mine and nothing is tracked. A filled stairway's popup links to the OpenStreetMap editor
so someone who climbed it can add the real count.

## Reproduce the numbers
```
python3 tools/fetch.py data/raw                 # 20 city boxes from the Overpass API (cached files are reused)
python3 -I tools/experiment.py .                # split by city (data/split.json), baselines, model -> results/experiment.json
python3 -I tools/pittsburgh_check.py .          # City of Pittsburgh survey check -> results/pittsburgh_check.json
python3 -I tools/band_coverage.py .             # how often the shown range holds the count -> results/band_coverage.json
python3 -I tools/extra_checks.py .              # by neighbours, 10+ steps, Pittsburgh left out, plan availability
python3 -I tools/export_model.py .              # trees -> docs/model.js, cache copies, parity reference
node tools/check_js.js .                        # browser code end to end == Python pipeline -> results/js_parity.json
python3 -I tools/make_results.py .              # results/RESULTS.md and docs/results.html
python3 -I tools/screens.py . <out dir>         # four screenshots with system Chrome (Playwright)
```
Needs Python 3 with numpy and scikit-learn 1.7, Node 18+, and Playwright for screenshots. The held-out cities (Boston,
New York, Seattle, Lisbon, Seoul, Wellington) were fixed in `data/split.json` before any fitting.

## Data and licences
- Stairways © OpenStreetMap contributors, Open Database License (ODbL). Files in `data/raw/` and `docs/cache/` are
  extracts fetched on 2026-12-13.
- City of Pittsburgh Steps, via the Western Pennsylvania Regional Data Center, Creative Commons Attribution (`data/external/pittsburgh/`).
- Map tiles © OpenStreetMap; geocoding by Nominatim; Leaflet 1.9.4 (BSD-2).
- Code: MIT (see LICENSE).

Climb at a pace that suits your body. Flights gives step counts, not medical advice.
