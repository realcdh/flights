/* Flights core: stairways from Overpass JSON, neighbour rate, filled counts. Shared by the app and tools/check_js.js. */
(function (root) {
  "use strict";
  const FlightsModel = root.FlightsModel, R_NB = FlightsModel.R_NB;
  function near(a, b, r) {  // same flat-earth distance as tools/experiment.py (exact enough within a few hundred metres)
    const dy = (a[0] - b[0]) * 111320.0, dx = (a[1] - b[1]) * 111320.0 * Math.cos(b[0] * Math.PI / 180);
    return dx * dx + dy * dy <= r * r;
  }
  function hav(a, b) {
    const r = Math.PI / 180, la1 = a[0] * r, la2 = b[0] * r, dla = la2 - la1, dlo = (b[1] - a[1]) * r;
    const h = Math.sin(dla / 2) ** 2 + Math.cos(la1) * Math.cos(la2) * Math.sin(dlo / 2) ** 2;
    return 2 * 6371008.8 * Math.asin(Math.sqrt(h));
  }
  function excluded(t) {
    return ["yes", "room", "corridor"].includes(t.indoor) || ["yes", "building_passage"].includes(t.tunnel) ||
      ["underground", "indoor"].includes(t.location) || "level" in t || ["private", "no"].includes(t.access) ||
      ["private", "no"].includes(t.foot) || (t.conveying && t.conveying !== "no");
  }
  function toStairs(elements) {
    const out = [];
    for (const w of elements) {
      const t = w.tags || {}, g = (w.geometry || []).map((p) => [p.lat, p.lon]);
      if (g.length < 2 || excluded(t)) continue;
      let L = 0; for (let i = 0; i + 1 < g.length; i++) L += hav(g[i], g[i + 1]);
      const sc = t.step_count || "", y = /^\d+$/.test(sc) && +sc > 0 && +sc <= 2000 ? +sc : null;
      const chord = hav(g[0], g[g.length - 1]), wd = Number((t.width || "").trim());
      out.push({ id: w.id, g, L, n: g.length, y, mid: g[Math.floor(g.length / 2)], name: t.name || "",
        incline: +("incline" in t), handrail: +(t.handrail === "yes"),
        paved: +["concrete", "paving_stones", "asphalt", "stone", "sett", "metal", "wood"].includes(t.surface),
        ramp: +(t.ramp === "yes"), lit: +(t.lit === "yes"), straight: L > 0 ? chord / L : 1,
        width: (t.width || "").trim() !== "" && wd > 0 && wd < 50 ? wd : 0 });
    }
    return out;
  }
  function fill(stairs) {
    const tagged = stairs.filter((s) => s.y && s.L >= 1);
    for (const s of stairs) {
      const nb = tagged.filter((o) => o.id !== s.id && near(o.mid, s.mid, R_NB)).map((o) => o.y / o.L).sort((a, b) => a - b);
      s.nb_n = nb.length; s.nb_rate = nb.length ? nb[Math.floor((nb.length - 1) / 2)] * 0.5 + nb[Math.ceil((nb.length - 1) / 2)] * 0.5 : NaN;
      if (s.y) { s.steps = s.y; s.lo = s.hi = s.y; s.filled = false; }
      else { const p = FlightsModel.predict(s); s.steps = Math.max(1, Math.round(p));
        s.lo = Math.max(1, Math.round(p * FlightsModel.BAND[0])); s.hi = Math.max(s.lo, Math.round(p * FlightsModel.BAND[1])); s.filled = true; }
    }
    return stairs;
  }
  // 8-week plan, Boreham et al. 2005: one 199-step ascent a day in week 1, five in weeks 7 and 8, five days a week.
  // The abstract does not give weeks 2-6; here they step up evenly.
  const TRIAL_ASCENTS = [1, 2, 2, 3, 3, 4, 5, 5], TRIAL_STEPS = 199;
  const planTarget = (week) => TRIAL_ASCENTS[week - 1] * TRIAL_STEPS;
  const planClimbs = (target, steps) => Math.max(1, Math.round(target / steps));
  root.FlightsCore = { hav, excluded, toStairs, fill, planTarget, planClimbs, TRIAL_ASCENTS };
})(typeof window !== "undefined" ? window : globalThis);
