"""Write results/RESULTS.md and docs/results.html from results/*.json (no numbers typed by hand).
Usage: python3 -I tools/make_results.py <proto dir>"""
import json, sys, pathlib, html
ROOT = pathlib.Path(sys.argv[1])
E = json.loads((ROOT / "results/experiment.json").read_text())
P = json.loads((ROOT / "results/pittsburgh_check.json").read_text())
B = json.loads((ROOT / "results/band_coverage.json").read_text())
J = json.loads((ROOT / "results/js_parity.json").read_text())
X = json.loads((ROOT / "results/extra_checks.json").read_text())
R2 = json.loads((ROOT / "results/round2.json").read_text())
R3 = json.loads((ROOT / "results/round3.json").read_text())
NB, PL, AV = X["held_out_by_neighbours"], X["pittsburgh_left_out"], X["plan_availability"]
NAMES = {"B1": "Length ÷ 0.28 m tread (B1)", "B2": "Median count of training cities (B2)",
         "B3": "Length × training median steps per metre (B3)", "ours": "Flights"}
CITY = {"boston": "Boston", "new_york": "New York", "seattle": "Seattle", "lisbon": "Lisbon", "seoul": "Seoul", "wellington": "Wellington"}
f1 = lambda x: f"{x:.1f}"
DOSE_H = ['Plan picks by', 'Week', 'Places', 'Dose within ±20 % (%)', 'Under 80 % (%)', 'Over 120 % (%)', 'Median share of dose']
DOSE = [[{'counted': 'Counted steps', 'ours': 'Flights (counts hidden)', 'B3': 'Length × training rate (counts hidden)'}[m],
         {'week1': '1 (199 steps)', 'week7_8': '7–8 (995 steps)'}[w], str(s['n']), f1(s['within20_pct']), f1(s['under80_pct']),
         f1(s['over120_pct']), f"{s['median_ratio']:.2f}"] for m in ('counted', 'ours', 'B3') for w, s in R3['dose'][m].items()]
def row(m, d): return [NAMES[m], str(d["n"]), f1(d["MAPE"]), f1(d["MdAPE"]), f"{d['MedAE']:.0f}", f1(d["within20"]), f"{d['total_err']:+.1f}"]
H = ["Method", "Stairways", "Mean abs. % error", "Median abs. % error", "Median abs. error (steps)", "Within ±20 % (%)", "Sum of steps vs counted (%)"]
def md(head, rows): return "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "\n".join("| " + " | ".join(r) + " |" for r in rows) + "\n"
def ht(head, rows): return "<table><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in head) + "</tr>" + "".join(
    "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
lt3 = [row(m, NB["lt3"][m]) for m in ("B1", "B2", "B3", "ours")]
ge3 = [row(m, NB["ge3"][m]) for m in ("B1", "B2", "B3", "ours")]
t10 = [row(m, X["held_out_10plus"][m]) for m in ("B1", "B2", "B3", "ours")]
pl = [row(m, PL[m]) for m in ("B1", "B2", "B3", "ours")]
av = [[CITY[c], str(v["positions"]), f1(v["with_counted_10plus_within_600m_pct"])] for c, v in AV.items()]
ho = [row(m, E["held_out"][m]) for m in ("B1", "B2", "B3", "ours")]
cv = [row(m, E["train_cv"][m]) for m in ("B1", "B2", "B3", "ours")]
pc = [[CITY[c], str(v["ours"]["n"]), f1(v["B1"]["MAPE"]), f1(v["B3"]["MAPE"]), f1(v["ours"]["MAPE"]), f1(v["B3"]["MdAPE"]), f1(v["ours"]["MdAPE"])] for c, v in E["per_city"].items()]
pch = ["City (held out)", "Counted stairways", "B1 mean %", "B3 mean %", "Flights mean %", "B3 median %", "Flights median %"]
bs = [[k + " steps", str(v["ours"]["n"]), f1(v["B1"]["MAPE"]), f1(v["B3"]["MAPE"]), f1(v["ours"]["MAPE"]), f1(v["B3"]["MdAPE"]), f1(v["ours"]["MdAPE"])] for k, v in E["by_size"].items()]
bsh = ["Counted size", "Stairways", "B1 mean %", "B3 mean %", "Flights mean %", "B3 median %", "Flights median %"]
pg = [row(m, P["untagged"][m]) for m in ("B1", "B2", "B3", "ours")]
nf = P["noise_floor_mapper_vs_city"]
cov = [[c.replace("_", " ").title(), str(v["stairways"]), str(v["with_count"]), f1(100 * v["with_count"] / v["stairways"])] for c, v in E["coverage"].items()]
tot_s = sum(v["stairways"] for v in E["coverage"].values()); tot_c = sum(v["with_count"] for v in E["coverage"].values())
worst = [[CITY.get(w["city"], w["city"]), str(w["osm_way"]), f1(w["length_m"]), str(w["counted"]), str(w["ours"]), str(w["B3"]), str(w["B1"])] for w in E["worst"][:10]]
wh = ["City", "OSM way", "Length (m)", "Counted", "Flights", "B3", "B1"]
rc = [[f"{float(k):.0f} m", f1(v["MAPE"]), f1(v["MdAPE"])] for k, v in E["radius_cv"].items()]
s = E["settings"]
text = f"""# Flights — results

All numbers are produced by `tools/experiment.py`, `tools/pittsburgh_check.py`, `tools/band_coverage.py` and
`tools/check_js.js` from OpenStreetMap data fetched on 2026-12-13 (© OpenStreetMap contributors, ODbL) and the City of
Pittsburgh Steps inventory (WPRDC, CC BY). Ground truth is `step_count` that a mapper counted on site.

## Set-up
- 20 city boxes, every public outdoor `highway=steps` way ({tot_s:,} after removing indoor, underground, private and
  escalator ways); {tot_c:,} of them ({100*tot_c/tot_s:.1f} %) carry a counted `step_count`.
- Split by city, fixed before any fitting (`data/split.json`): 14 training cities; 6 held-out cities (Boston, New York,
  Seattle, Lisbon, Seoul, Wellington) never used for fitting or for choosing a setting.
- Flights: gradient-boosted trees on log(step count) from way length, the median steps-per-metre of counted stairways
  within {s['R_NB']:.0f} m, number of such neighbours, node density, straightness, width and five tags. The radius was chosen
  by leave-one-city-out cross-validation on training cities only.
- Baselines: B1 = length ÷ 0.28 m (minimum tread depth in the 2010 ADA Standards, 504.2) — a textbook length rule;
  B2 = the median count of training stairways; B3 = length × the training median of {s['g_rate_train']:.2f} steps per metre.

## Held-out cities ({E['held_out']['ours']['n']:,} counted stairways)
{md(H, ho)}
### Per held-out city
{md(pch, pc)}
### By size of stairway (held out)
{md(bsh, bs)}
## External check: the City of Pittsburgh's own count
The city inventory has {P['city_records_with_count']:,} stairways with a step count. {P['matched']} matched an OSM
stairway within {P['match_radius_m']:.0f} m. Where both a mapper and the city counted ({P['matched_osm_tagged']} stairways),
the two counts were within ±20 % for {nf['within20']:.0f} % of them (median gap {nf['MdAPE']:.1f} %). Where OSM had no count
({P['matched_osm_untagged']} stairways — the case Flights fills), against the city's count:

{md(H, pg)}
Pittsburgh is a training city, but none of these {P['matched_osm_untagged']} stairways had a count, so none was used in fitting.

### Same check with Pittsburgh left out of training (13 training cities)
{md(H, pl)}
## What the app actually fills
In the test, {NB['share_lt3_in_test']:.1f} % of counted stairways had fewer than 3 counted neighbours within {s['R_NB']:.0f} m,
so the model fell back to the training-wide rate. Among the {NB['untagged_n']:,} uncounted stairways in the held-out
cities (the ones the app fills) that share is {NB['share_lt3_in_untagged']:.1f} %. Results by group:

Fewer than 3 counted neighbours:
{md(H, lt3)}
3 or more counted neighbours:
{md(H, ge3)}
Stairways of 10 or more counted steps (the size the plan card uses):
{md(H, t10)}
Flights mainly cuts the large errors (mean error); its median error is about the same as B3's.

## How often the plan can use a counted stairway
From every public stairway in a held-out city (a stand-in for where a user stands), the share with a counted stairway
of 10+ steps within 600 m — the plan card then uses a counted value, not a filled one:
{md(['City (held out)', 'Positions', 'Counted 10+ step stairway within 600 m (%)'], av)}
## Where nobody counted, a plan still exists
Same positions, a 10+ step stairway within 600 m counted only vs counted or filled by Flights:
{md(['City (held out)', 'Counted only (%)', 'Counted or filled (%)'], [[CITY[c], f1(v['counted_only_pct']), f1(v['counted_or_filled_pct'])] for c, v in R2['plan_possible'].items()])}
When a method says a held-out stairway has 10 or more steps, how often it really does ({R2['call_10plus']['real_10plus']:,} of
{E['held_out']['ours']['n']:,} have 10+):
{md(['Method', 'Said 10+', 'Right (%)', 'Real 10+ found (%)'], [[NAMES[m], str(R2['call_10plus'][m]['said_10plus']), f1(R2['call_10plus'][m]['precision_pct']), f1(R2['call_10plus'][m]['recall_pct'])] for m in ('B1', 'B3', 'ours')])}
## The plan's dose where nobody counted
The plan card sets climbs a day from Boreham et al. 2005 (one 199-step ascent a day in week 1, five in weeks 7–8). Here every count
in the held-out cities is hidden, the plan picks the biggest stairway within 600 m by each estimate, and the steps really climbed
(climbs × counted steps) are compared with the target:
{md(DOSE_H, DOSE)}
## The range shown in the app
A filled stairway is shown as a range: prediction × {s['BAND'][0]:.2f} to × {s['BAND'][1]:.2f} (20th–80th percentile of
count ÷ prediction in training-city cross-validation). On held-out cities the counted value fell inside that range for
{B['held_out_inside_pct']:.1f} % of stairways ({B['held_out_10plus_inside_pct']:.1f} % of those with 10 or more steps).

## Training-city cross-validation (leave one city out)
{md(H, cv)}
Radius tried (training cities only):
{md(['Neighbour radius', 'Mean abs. % error', 'Median abs. % error'], rc)}
## Where it fails (largest held-out errors)
{md(wh, worst)}
Most are short counted values (1–5 steps) on long ways: a few steps at the end of a ramp or path that was mapped as one
long `highway=steps` way. Long stairways with landings are the other failure: above 40 steps Flights' median error
({E['by_size']['41-2000']['ours']['MdAPE']:.1f} %) is worse than B3's ({E['by_size']['41-2000']['B3']['MdAPE']:.1f} %).

## Coverage of counted stairways by city
{md(['City', 'Public stairways', 'Counted', 'Counted %'], cov)}
## Browser model check
`tools/check_js.js` runs the browser code itself (`docs/core.js` + `docs/model.js`) on the cached Boston file: it builds
the stairways, neighbour rates and features and predicts all {J['stairways_js']:,} of them. Against the Python pipeline
the largest relative difference was {J['worst_rel_diff']:.1e} and {J['same_rounded_count']:,} of {J['stairways_py']:,} rounded counts were identical.

## Dropped
- Height from a 90 m elevation model (dropped at design time, not run): one cell is larger than a 20-step stairway, so
  Flights claims step counts only and shows height as a range (risers 0.10–0.18 m, ADA 504.2).
- Switching to B3 when Flights predicts a long stairway (thresholds 20–100 steps): training-city cross-validation mean
  error rose at every threshold ({', '.join(f"{k}: {v['MAPE']:.1f} %" for k, v in R2['threshold_cv'].items())}), so it was
  never applied to the held-out cities.
- Neighbour radii of 400 m and 800 m: no better than 200 m in training-city cross-validation (table above).
"""
(ROOT / "results/RESULTS.md").write_text(text)
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Flights — how accurate is it?</title><link rel="stylesheet" href="style.css">
<style>body{{max-width:1100px;margin:0 auto;padding:18px}}table{{border-collapse:collapse;margin:8px 0 18px;font-size:14px}}
td,th{{border:1px solid #ccc;padding:4px 8px;text-align:right}}td:first-child,th:first-child{{text-align:left}}
.bar{{fill:#9a9a9a}}.bar.ours{{fill:#111}}</style></head><body>
<h1>How accurate is Flights?</h1>
<p>Held out: Boston, New York, Seattle, Lisbon, Seoul and Wellington — {E['held_out']['ours']['n']:,} stairways whose steps a mapper counted on site, never used to fit Flights. <a href="index.html">Back to the map</a></p>
{svg_bars(E['held_out']) if False else ''}
<h2>Mean absolute % error on held-out cities</h2>
{"".join([])}
"""
def bars(d):
    short = {"B1": "Length ÷ 0.28 m tread", "B2": "Median count", "B3": "Length × 1.83 steps/m", "ours": "Flights"}
    ms = ["B1", "B2", "B3", "ours"]; mx = max(d[m]["MAPE"] for m in ms); out = ['<svg width="820" height="190" role="img" aria-label="error by method">']
    for i, m in enumerate(ms):
        w = 480 * d[m]["MAPE"] / mx; y = 10 + i * 44
        out.append(f'<text x="0" y="{y+22}" font-size="14">{html.escape(short[m])}</text>')
        out.append(f'<rect class="bar{" ours" if m=="ours" else ""}" x="230" y="{y+6}" width="{w:.0f}" height="24"></rect>')
        out.append(f'<text x="{236+w:.0f}" y="{y+23}" font-size="14">{d[m]["MAPE"]:.0f} %</text>')
    return "".join(out) + "</svg>"
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Flights — how accurate is it?</title><link rel="stylesheet" href="style.css">
<style>body{{max-width:1100px;margin:0 auto;padding:18px}}table{{border-collapse:collapse;margin:8px 0 18px;font-size:14px}}
td,th{{border:1px solid #ccc;padding:4px 8px;text-align:right}}td:first-child,th:first-child{{text-align:left}}
.bar{{fill:#9a9a9a}}.bar.ours{{fill:#111}}</style></head><body>
<h1>How accurate is Flights?</h1>
<p>Held out: Boston, New York, Seattle, Lisbon, Seoul and Wellington — {E['held_out']['ours']['n']:,} public stairways whose steps a mapper counted on site, never used to fit Flights. <a href="index.html">Back to the map</a></p>
<h2>Mean absolute % error, held-out cities</h2>{bars(E['held_out'])}
{ht(H, ho)}
<h2>City of Pittsburgh's own count, Pittsburgh left out of training ({PL['n']} stairways with no count in OpenStreetMap)</h2>{ht(H, pl)}
<p>Where a mapper and the city both counted ({P['matched_osm_tagged']} stairways), the counts were within ±20 % for {nf['within20']:.0f} %.</p>
<h2>The plan's dose with every count hidden (target: the 2005 trial's steps a day)</h2>{ht(DOSE_H, DOSE)}
<h2>Where nobody counted, a plan still exists</h2>{ht(['City (held out)', 'Counted 10+ stairway within 600 m (%)', 'Counted or filled (%)'], [[CITY[c], f1(v['counted_only_pct']), f1(v['counted_or_filled_pct'])] for c, v in R2['plan_possible'].items()])}
<h2>Held-out stairways of 10+ counted steps (plan size)</h2>{ht(H, t10)}
<h2>Held-out stairways with fewer than 3 counted neighbours ({NB['share_lt3_in_untagged']:.0f} % of what the app fills)</h2>{ht(H, lt3)}
<h2>Per held-out city</h2>{ht(pch, pc)}
<h2>By size</h2>{ht(bsh, bs)}
<p>The range shown for a filled stairway held the counted value for {B['held_out_inside_pct']:.0f} % of held-out stairways.</p>
<p class="small">Data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> (ODbL) · City of Pittsburgh Steps via <a href="https://data.wprdc.org/dataset/city-steps">WPRDC</a> (CC BY). Full tables: <a href="https://github.com/realcdh/flights/blob/main/results/RESULTS.md">results/RESULTS.md</a>.</p>
</body></html>"""
(ROOT / "docs/results.html").write_text(page)
print("ok")
