// node tools/check_js.js <proto dir> — compares docs/model.js predictions with sklearn's (results/js_parity_ref.json)
const fs = require("fs"), path = require("path"), dir = process.argv[2] || ".";
global.window = {}; eval(fs.readFileSync(path.join(dir, "docs/model.js"), "utf8"));
const ref = JSON.parse(fs.readFileSync(path.join(dir, "results/js_parity_ref.json"), "utf8"));
let worst = 0;
for (const r of ref) { const s = Object.assign({}, r, { nb_rate: r.nb_rate === null ? NaN : r.nb_rate });
  const p = window.FlightsModel.predict(s); worst = Math.max(worst, Math.abs(p - r.py) / r.py); }
const out = { n: ref.length, worst_rel_diff: worst, pass: worst < 1e-6 };
fs.writeFileSync(path.join(dir, "results/js_parity.json"), JSON.stringify(out, null, 1)); console.log(out);
