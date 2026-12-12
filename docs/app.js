/* Flights — public stairs as a free gym. Data © OpenStreetMap contributors (ODbL). */
(function () {
  "use strict";
  const PACE = 90;             // steps per minute while climbing (Boreham et al., Br J Sports Med 2005)
  const RISER = [0.10, 0.18];  // m, ADA 2010 Standards 504.2 riser range (4–7 in)
  const R_SHOW = 1000, R_FETCH = 1400, R_NB = FlightsModel.R_NB;
  const OVERPASS = "https://overpass-api.de/api/interpreter";
  const CITY = { boston: [42.3550, -71.0656], new_york: [40.8045, -73.9585], seattle: [47.6385, -122.3260] };
  const map = L.map("map").setView([42.355, -71.0656], 16);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>' }).addTo(map);
  let layer = L.layerGroup().addTo(map), you = null, current = [], planLine = null;
  const $ = (id) => document.getElementById(id);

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
      const chord = hav(g[0], g[g.length - 1]), wd = parseFloat(t.width);
      out.push({ id: w.id, g, L, n: g.length, y, mid: g[Math.floor(g.length / 2)], name: t.name || "",
        incline: +("incline" in t), handrail: +(t.handrail === "yes"),
        paved: +["concrete", "paving_stones", "asphalt", "stone", "sett", "metal", "wood"].includes(t.surface),
        ramp: +(t.ramp === "yes"), lit: +(t.lit === "yes"), straight: L > 0 ? chord / L : 1,
        width: /^[0-9.]+$/.test((t.width || "").trim()) && wd > 0 && wd < 50 ? wd : 0 });
    }
    return out;
  }
  function fill(stairs) {
    const tagged = stairs.filter((s) => s.y && s.L >= 1);
    for (const s of stairs) {
      const nb = tagged.filter((o) => o.id !== s.id && hav(o.mid, s.mid) <= R_NB).map((o) => o.y / o.L).sort((a, b) => a - b);
      s.nb_n = nb.length; s.nb_rate = nb.length ? nb[Math.floor((nb.length - 1) / 2)] * 0.5 + nb[Math.ceil((nb.length - 1) / 2)] * 0.5 : NaN;
      if (s.y) { s.steps = s.y; s.lo = s.hi = s.y; s.filled = false; }
      else { const p = FlightsModel.predict(s); s.steps = Math.max(1, Math.round(p));
        s.lo = Math.max(1, Math.round(p * FlightsModel.BAND[0])); s.hi = Math.max(s.lo, Math.round(p * FlightsModel.BAND[1])); s.filled = true; }
    }
    return stairs;
  }
  function stepsText(s) { return s.filled ? `about ${s.lo}–${s.hi} steps` : `${s.steps} steps`; }
  function draw(center, stairs) {
    layer.clearLayers(); you = center;
    L.circleMarker(center, { radius: 7, color: "#0a58ca", fillOpacity: 0.9 }).addTo(layer).bindTooltip("You");
    L.circle(center, { radius: R_SHOW, color: "#0a58ca", weight: 1, fill: false, dashArray: "4 6" }).addTo(layer);
    current = stairs.filter((s) => hav(center, s.mid) <= R_SHOW && s.L >= 1).map((s) => Object.assign(s, { d: hav(center, s.mid) }));
    for (const s of current) {
      L.polyline(s.g, s.filled ? { color: "#8a8a8a", weight: 5, dashArray: "6 6" } : { color: "#111", weight: 6 })
        .addTo(layer).bindPopup(`<b>${s.name || "Stairway"}</b><br>${stepsText(s)}${s.filled ? " (filled)" : " (counted)"}<br>` +
          `${Math.round(s.d)} m from you · <a target="_blank" rel="noopener" href="https://www.openstreetmap.org/way/${s.id}">OSM way ${s.id}</a>`);
    }
    render();
  }
  function render() {
    const mins = +$("mins").value; $("minsv").textContent = mins;
    const total = current.reduce((a, s) => a + s.steps, 0), counted = current.filter((s) => !s.filled).length;
    $("status").textContent = current.length
      ? `${current.length} public stairways within 1 km · ${counted} counted on site, ${current.length - counted} filled · ${total.toLocaleString()} steps in all`
      : "No public stairways mapped within 1 km here. Try another spot.";
    // the plan prefers a stairway a mapper counted; a filled one only when none is counted within 600 m
    const near = current.filter((s) => s.d <= 600 && s.steps >= 10)
      .sort((a, b) => (a.filled - b.filled) || (b.steps - a.steps) || (a.d - b.d));
    if (planLine) { layer.removeLayer(planLine); planLine = null; }
    if (!near.length) { $("plan").hidden = true; } else {
      const s = near[0], budget = mins * PACE, laps = Math.max(1, Math.floor(budget / s.steps));
      const up = laps * s.steps, vlo = Math.round(up * RISER[0]), vhi = Math.round(up * RISER[1]);
      $("plan").hidden = false;
      $("plancard").innerHTML = `<div class="card"><div class="big">${laps} × ${s.name || "the blue stairway"}</div>` +
        `<div>${stepsText(s)} per ascent, ${Math.round(s.d)} m from you</div>` +
        `<div>${up.toLocaleString()} steps up in about ${mins} min of climbing at ${PACE} steps/min (walking down not counted)</div>` +
        `<div>roughly ${vlo}–${vhi} m of height gained</div></div>`;
      planLine = L.polyline(s.g, { color: "#0a58ca", weight: 9, opacity: 0.85 }).addTo(layer);
      $("plancard").onclick = () => map.fitBounds(L.polyline(s.g).getBounds(), { maxZoom: 18 });
    }
    $("list").innerHTML = "<h2>Stairs nearby</h2>" + current.sort((a, b) => a.d - b.d).slice(0, 40).map((s) =>
      `<div class="row ${s.filled ? "filled" : "counted"}" data-id="${s.id}"><span>${s.name || "Stairway"} · ${Math.round(s.d)} m</span><span>${stepsText(s)}</span></div>`).join("");
    for (const el of document.querySelectorAll(".row")) el.onclick = () => {
      const s = current.find((x) => x.id === +el.dataset.id); map.fitBounds(L.polyline(s.g).getBounds(), { maxZoom: 18 }); };
  }
  async function loadAt(lat, lon) {
    $("status").textContent = "Asking OpenStreetMap for stairs…";
    const q = `[out:json][timeout:25];way["highway"="steps"](around:${R_FETCH},${lat},${lon});out tags geom;`;
    try {
      const r = await fetch(OVERPASS, { method: "POST", body: new URLSearchParams({ data: q }) });
      if (!r.ok) throw new Error("Overpass " + r.status);
      const d = await r.json(); map.setView([lat, lon], 16); draw([lat, lon], fill(toStairs(d.elements)));
    } catch (e) { $("status").textContent = "OpenStreetMap is busy (" + e.message + "). Try again in a minute, or use Boston, New York or Seattle."; }
  }
  async function loadCity(key) {
    const d = await (await fetch(`cache/${key}.json`)).json(); const c = CITY[key];
    map.setView(c, 16); draw(c, fill(toStairs(d.elements)));
  }
  $("search").onsubmit = async (e) => {
    e.preventDefault(); const q = $("q").value.trim(); if (!q) return;
    const key = q.toLowerCase().replace(/\s+/g, "_"); if (CITY[key]) return loadCity(key);
    $("status").textContent = "Finding the place…";
    const r = await fetch("https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + encodeURIComponent(q));
    const j = await r.json(); if (!j.length) { $("status").textContent = "Place not found."; return; }
    loadAt(+j[0].lat, +j[0].lon);
  };
  $("here").onclick = () => navigator.geolocation.getCurrentPosition((p) => loadAt(p.coords.latitude, p.coords.longitude),
    () => { $("status").textContent = "Location not shared — search a place instead."; });
  map.on("click", (e) => loadAt(e.latlng.lat, e.latlng.lng));
  $("mins").oninput = render;
  for (const a of document.querySelectorAll("#quick a")) a.onclick = (e) => { e.preventDefault(); loadCity(a.dataset.city); };
  const start = new URLSearchParams(location.search).get("city"); loadCity(CITY[start] ? start : "boston");
})();
