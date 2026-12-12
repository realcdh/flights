# Flights — results

All numbers are produced by `tools/experiment.py`, `tools/pittsburgh_check.py`, `tools/band_coverage.py` and
`tools/check_js.js` from OpenStreetMap data fetched on 2026-12-13 (© OpenStreetMap contributors, ODbL) and the City of
Pittsburgh Steps inventory (WPRDC, CC BY). Ground truth is `step_count` that a mapper counted on site.

## Set-up
- 20 city boxes, every public outdoor `highway=steps` way (38,282 after removing indoor, underground, private and
  escalator ways); 10,877 of them (28.4 %) carry a counted `step_count`.
- Split by city, fixed before any fitting (`data/split.json`): 14 training cities; 6 held-out cities (Boston, New York,
  Seattle, Lisbon, Seoul, Wellington) never used for fitting or for choosing a setting.
- Flights: gradient-boosted trees on log(step count) from way length, the median steps-per-metre of counted stairways
  within 200 m, number of such neighbours, node density, straightness, width and five tags. The radius was chosen
  by leave-one-city-out cross-validation on training cities only.
- Baselines: B1 = length ÷ 0.28 m (minimum tread depth in the 2010 ADA Standards, 504.2) — a textbook length rule;
  B2 = the median count of training stairways; B3 = length × the training median of 1.83 steps per metre.

## Held-out cities (2,802 counted stairways)
| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 2802 | 173.5 | 98.0 | 9 | 14.5 | +117.6 |
| Median count of training cities (B2) | 2802 | 99.0 | 62.1 | 6 | 12.4 | -35.1 |
| Length × training median steps per metre (B3) | 2802 | 69.2 | 35.1 | 4 | 27.9 | +11.4 |
| Flights | 2802 | 53.9 | 33.3 | 3 | 32.3 | -15.5 |

### Per held-out city
| City (held out) | Counted stairways | B1 mean % | B3 mean % | Flights mean % | B3 median % | Flights median % |
|---|---|---|---|---|---|---|
| Boston | 473 | 188.1 | 71.8 | 56.9 | 33.3 | 33.3 |
| New York | 721 | 222.9 | 95.2 | 66.5 | 42.9 | 33.3 |
| Seattle | 757 | 124.0 | 47.4 | 46.5 | 33.3 | 33.3 |
| Lisbon | 546 | 176.7 | 68.4 | 50.2 | 36.9 | 36.4 |
| Seoul | 89 | 127.9 | 45.0 | 36.1 | 30.8 | 25.6 |
| Wellington | 216 | 161.5 | 64.8 | 47.5 | 37.5 | 31.9 |

### By size of stairway (held out)
| Counted size | Stairways | B1 mean % | B3 mean % | Flights mean % | B3 median % | Flights median % |
|---|---|---|---|---|---|---|
| 1-5 steps | 775 | 297.6 | 121.2 | 98.1 | 50.0 | 50.0 |
| 6-15 steps | 1157 | 137.7 | 55.2 | 37.3 | 33.3 | 26.7 |
| 16-40 steps | 632 | 111.9 | 44.0 | 35.1 | 31.5 | 32.0 |
| 41-2000 steps | 238 | 107.2 | 35.0 | 40.4 | 28.6 | 41.2 |

## External check: the City of Pittsburgh's own count
The city inventory has 1,002 stairways with a step count. 350 matched an OSM
stairway within 25 m. Where both a mapper and the city counted (61 stairways),
the two counts were within ±20 % for 77 % of them (median gap 3.8 %). Where OSM had no count
(289 stairways — the case Flights fills), against the city's count:

| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 289 | 336.6 | 153.2 | 75 | 4.2 | +180.0 |
| Median count of training cities (B2) | 289 | 68.5 | 73.2 | 24 | 7.3 | -77.3 |
| Length × training median steps per metre (B3) | 289 | 141.0 | 50.0 | 21 | 24.6 | +43.3 |
| Flights | 289 | 81.2 | 45.2 | 17 | 20.4 | -18.5 |

Pittsburgh is a training city, but none of these 289 stairways had a count, so none was used in fitting.

### Same check with Pittsburgh left out of training (13 training cities)
| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 289 | 336.6 | 153.2 | 75 | 4.2 | +180.0 |
| Median count of training cities (B2) | 289 | 68.5 | 73.2 | 24 | 7.3 | -77.3 |
| Length × training median steps per metre (B3) | 289 | 141.1 | 50.0 | 21 | 24.6 | +43.4 |
| Flights | 289 | 89.6 | 47.6 | 19 | 16.3 | -11.9 |

## What the app actually fills
In the test, 35.7 % of counted stairways had fewer than 3 counted neighbours within 200 m,
so the model fell back to the training-wide rate. Among the 9,690 uncounted stairways in the held-out
cities (the ones the app fills) that share is 82.7 %. Results by group:

Fewer than 3 counted neighbours:
| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 1001 | 192.4 | 107.8 | 12 | 10.1 | +128.2 |
| Median count of training cities (B2) | 1001 | 97.3 | 64.5 | 7 | 12.3 | -47.6 |
| Length × training median steps per metre (B3) | 1001 | 73.6 | 33.3 | 4 | 28.8 | +16.7 |
| Flights | 1001 | 55.2 | 36.4 | 4 | 28.8 | -21.6 |

3 or more counted neighbours:
| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 1801 | 163.1 | 83.3 | 8 | 16.9 | +109.2 |
| Median count of training cities (B2) | 1801 | 99.9 | 60.7 | 6 | 12.4 | -25.2 |
| Length × training median steps per metre (B3) | 1801 | 66.7 | 35.7 | 3 | 27.4 | +7.2 |
| Flights | 1801 | 53.2 | 33.3 | 3 | 34.3 | -10.8 |

Stairways of 10 or more counted steps (the size the plan card uses):
| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 1360 | 112.6 | 73.3 | 16 | 15.8 | +103.4 |
| Median count of training cities (B2) | 1360 | 43.1 | 42.1 | 8 | 25.5 | -62.4 |
| Length × training median steps per metre (B3) | 1360 | 43.0 | 31.2 | 6 | 31.9 | +4.1 |
| Flights | 1360 | 34.8 | 31.2 | 6 | 32.8 | -26.3 |

Flights mainly cuts the large errors (mean error); its median error is about the same as B3's.

## How often the plan can use a counted stairway
From every public stairway in a held-out city (a stand-in for where a user stands), the share with a counted stairway
of 10+ steps within 600 m — the plan card then uses a counted value, not a filled one:
| City (held out) | Positions | Counted 10+ step stairway within 600 m (%) |
|---|---|---|
| Boston | 1061 | 79.4 |
| New York | 2171 | 78.9 |
| Seattle | 2339 | 85.6 |
| Lisbon | 3131 | 74.1 |
| Seoul | 3074 | 22.2 |
| Wellington | 716 | 91.2 |

## Where nobody counted, a plan still exists
Same positions, a 10+ step stairway within 600 m counted only vs counted or filled by Flights:
| City (held out) | Counted only (%) | Counted or filled (%) |
|---|---|---|
| Boston | 79.4 | 97.8 |
| New York | 78.9 | 95.4 |
| Seattle | 85.6 | 98.6 |
| Lisbon | 74.1 | 100.0 |
| Seoul | 22.2 | 99.8 |
| Wellington | 91.2 | 99.0 |

When a method says a held-out stairway has 10 or more steps, how often it really does (1,360 of
2,802 have 10+):
| Method | Said 10+ | Right (%) | Real 10+ found (%) |
|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 2195 | 60.9 | 98.3 |
| Length × training median steps per metre (B3) | 1452 | 76.7 | 81.8 |
| Flights | 1441 | 79.1 | 83.8 |

## The plan's dose where nobody counted
The plan card sets climbs a day from Boreham et al. 2005 (one 199-step ascent a day in week 1, five in weeks 7–8). Here every count
in the held-out cities is hidden, the plan picks the biggest stairway within 600 m by each estimate, and the steps really climbed
(climbs × counted steps) are compared with the target:
| Plan picks by | Week | Places | Dose within ±20 % (%) | Under 80 % (%) | Over 120 % (%) | Median share of dose |
|---|---|---|---|---|---|---|
| Counted steps | 1 (199 steps) | 2644 | 92.6 | 4.7 | 2.7 | 1.01 |
| Counted steps | 7–8 (995 steps) | 2644 | 100.0 | 0.0 | 0.0 | 1.00 |
| Flights (counts hidden) | 1 (199 steps) | 2657 | 23.5 | 39.0 | 37.4 | 0.94 |
| Flights (counts hidden) | 7–8 (995 steps) | 2657 | 25.3 | 38.5 | 36.2 | 0.91 |
| Length × training rate (counts hidden) | 1 (199 steps) | 2686 | 30.7 | 55.4 | 13.8 | 0.70 |
| Length × training rate (counts hidden) | 7–8 (995 steps) | 2686 | 28.0 | 59.6 | 12.4 | 0.68 |

## The range shown in the app
A filled stairway is shown as a range: prediction × 0.65 to × 1.56 (20th–80th percentile of
count ÷ prediction in training-city cross-validation). On held-out cities the counted value fell inside that range for
64.8 % of stairways (61.9 % of those with 10 or more steps).

## Training-city cross-validation (leave one city out)
| Method | Stairways | Mean abs. % error | Median abs. % error | Median abs. error (steps) | Within ±20 % (%) | Sum of steps vs counted (%) |
|---|---|---|---|---|---|---|
| Length ÷ 0.28 m tread (B1) | 7835 | 174.7 | 100.0 | 11 | 13.1 | +128.1 |
| Median count of training cities (B2) | 7835 | 88.4 | 57.1 | 6 | 14.4 | -39.1 |
| Length × training median steps per metre (B3) | 7835 | 68.8 | 36.0 | 4 | 28.1 | +16.4 |
| Flights | 7835 | 53.5 | 33.3 | 4 | 31.6 | -12.3 |

Radius tried (training cities only):
| Neighbour radius | Mean abs. % error | Median abs. % error |
|---|---|---|
| 200 m | 53.5 | 33.3 |
| 400 m | 54.5 | 33.3 |
| 800 m | 54.4 | 33.3 |

## Where it fails (largest held-out errors)
| City | OSM way | Length (m) | Counted | Flights | B3 | B1 |
|---|---|---|---|---|---|---|
| Lisbon | 1436239233 | 18.8 | 1 | 26 | 34 | 67 |
| Boston | 857624939 | 104.3 | 5 | 82 | 191 | 372 |
| New York | 702073685 | 29.5 | 3 | 42 | 54 | 106 |
| New York | 496962780 | 18.8 | 2 | 25 | 34 | 67 |
| Seattle | 436176147 | 13.2 | 3 | 32 | 24 | 47 |
| New York | 179679735 | 29.8 | 3 | 31 | 54 | 106 |
| Boston | 205284534 | 37.7 | 4 | 37 | 69 | 135 |
| New York | 660656402 | 10.2 | 2 | 15 | 19 | 37 |
| Lisbon | 1564172755 | 10.5 | 2 | 15 | 19 | 38 |
| Wellington | 687713442 | 21.5 | 3 | 22 | 39 | 77 |

Most are short counted values (1–5 steps) on long ways: a few steps at the end of a ramp or path that was mapped as one
long `highway=steps` way. Long stairways with landings are the other failure: above 40 steps Flights' median error
(41.2 %) is worse than B3's (28.6 %).

## Coverage of counted stairways by city
| City | Public stairways | Counted | Counted % |
|---|---|---|---|
| San Francisco | 2342 | 765 | 32.7 |
| Pittsburgh | 1571 | 383 | 24.4 |
| Cincinnati | 938 | 54 | 5.8 |
| Los Angeles | 629 | 39 | 6.2 |
| Portland | 765 | 216 | 28.2 |
| Porto | 1529 | 338 | 22.1 |
| Genoa | 2309 | 373 | 16.2 |
| Naples | 1083 | 156 | 14.4 |
| Barcelona | 3933 | 896 | 22.8 |
| Edinburgh | 1884 | 907 | 48.1 |
| Prague | 3637 | 2152 | 59.2 |
| Vienna | 2446 | 1514 | 61.9 |
| Busan | 263 | 14 | 5.3 |
| Hong Kong | 2234 | 186 | 8.3 |
| Boston | 1076 | 480 | 44.6 |
| New York | 2270 | 745 | 32.8 |
| Seattle | 2389 | 791 | 33.1 |
| Lisbon | 3168 | 554 | 17.5 |
| Seoul | 3085 | 93 | 3.0 |
| Wellington | 731 | 221 | 30.2 |

## Browser model check
`tools/check_js.js` runs the browser code itself (`docs/core.js` + `docs/model.js`) on the cached Boston file: it builds
the stairways, neighbour rates and features and predicts all 1,076 of them. Against the Python pipeline
the largest relative difference was 2.2e-16 and 1,076 of 1,076 rounded counts were identical.

## Dropped
- Height from a 90 m elevation model (dropped at design time, not run): one cell is larger than a 20-step stairway, so
  Flights claims step counts only and shows height as a range (risers 0.10–0.18 m, ADA 504.2).
- Switching to B3 when Flights predicts a long stairway (thresholds 20–100 steps): training-city cross-validation mean
  error rose at every threshold (20: 61.7 %, 30: 58.7 %, 40: 57.4 %, 60: 56.2 %, 100: 55.2 %, inf: 53.5 %), so it was
  never applied to the held-out cities.
- Neighbour radii of 400 m and 800 m: no better than 200 m in training-city cross-validation (table above).
