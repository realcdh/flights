// node tools/check_js.js <proto dir> — end-to-end parity: the browser code (docs/core.js + docs/model.js) reads the
// cached Overpass file for Boston, builds stairways, neighbour rates and features itself, and its prediction for every
// stairway is compared with scikit-learn's from the Python pipeline (results/js_parity_ref.json).
const fs = require("fs"), path = require("path"), dir = process.argv[2] || ".";
for (const f of ["docs/model.js", "docs/core.js"]) eval(fs.readFileSync(path.join(dir, f), "utf8").replace("window.FlightsModel", "globalThis.FlightsModel"));
const ref = new Map(JSON.parse(fs.readFileSync(path.join(dir, "results/js_parity_ref.json"), "utf8")).map((r) => [r.id, r.py]));
const elements = JSON.parse(fs.readFileSync(path.join(dir, "docs/cache/boston.json"), "utf8")).elements;
const stairs = FlightsCore.fill(FlightsCore.toStairs(elements));
let worst = 0, missing = 0, same = 0;
for (const s of stairs) {
  const py = ref.get(s.id); if (py === undefined) { missing++; continue; }
  const js = FlightsModel.predict(s); worst = Math.max(worst, Math.abs(js - py) / py);
  same += Math.max(1, Math.round(js)) === Math.max(1, Math.round(py));
}
const out = { stairways_js: stairs.length, stairways_py: ref.size, missing, worst_rel_diff: worst, same_rounded_count: same,
  pass: missing === 0 && stairs.length === ref.size && worst < 1e-6 };
fs.writeFileSync(path.join(dir, "results/js_parity.json"), JSON.stringify(out, null, 1)); console.log(out);
