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

  const { hav, toStairs, fill } = FlightsCore;
  function stepsText(s) { return s.filled ? `about ${s.lo}–${s.hi} steps` : `${s.steps} steps`; }
  function draw(center, stairs) {
    layer.clearLayers(); you = center;
    L.circleMarker(center, { radius: 7, color: "#0a58ca", fillOpacity: 0.9 }).addTo(layer).bindTooltip("You");
    L.circle(center, { radius: R_SHOW, color: "#0a58ca", weight: 1, fill: false, dashArray: "4 6" }).addTo(layer);
    current = stairs.filter((s) => hav(center, s.mid) <= R_SHOW && s.L >= 1).map((s) => Object.assign(s, { d: hav(center, s.mid) }));
    for (const s of current) {
      L.polyline(s.g, s.filled ? { color: "#8a8a8a", weight: 5, dashArray: "6 6" } : { color: "#111", weight: 6 })
        .addTo(layer).bindPopup(`<b>${s.name || "Stairway"}</b><br>${stepsText(s)}${s.filled ? " (filled)" : " (counted)"}<br>` +
          `${Math.round(s.d)} m from you · <a target="_blank" rel="noopener" href="https://www.openstreetmap.org/way/${s.id}">OSM way ${s.id}</a>` +
          (s.filled ? `<br><a target="_blank" rel="noopener" href="https://www.openstreetmap.org/edit?way=${s.id}">Counted it? Add step_count on OpenStreetMap</a>` : ""));
    }
    render();
  }
  function render() {
    const week = +$("week").value; $("weekv").textContent = week; $("planweek").textContent = week;
    const total = current.reduce((a, s) => a + s.steps, 0), counted = current.filter((s) => !s.filled).length;
    $("status").textContent = current.length
      ? `${current.length} public stairways within 1 km · ${counted} counted on site, ${current.length - counted} filled · ${total.toLocaleString()} steps in all`
      : "No public stairways mapped within 1 km here. Try another spot.";
    // the plan prefers a stairway a mapper counted; a filled one only when none is counted within 600 m
    const near = current.filter((s) => s.d <= 600 && s.steps >= 10)
      .sort((a, b) => (a.filled - b.filled) || (b.steps - a.steps) || (a.d - b.d));
    if (planLine) { layer.removeLayer(planLine); planLine = null; }
    if (!near.length) { $("plan").hidden = true; } else {
      const s = near[0], target = FlightsCore.planTarget(week), laps = FlightsCore.planClimbs(target, s.steps);
      const up = laps * s.steps, vlo = Math.round(up * RISER[0]), vhi = Math.round(up * RISER[1]);
      const n = FlightsCore.TRIAL_ASCENTS[week - 1];
      $("plan").hidden = false;
      $("plancard").innerHTML = `<div class="card"><div class="big">${laps} × ${s.name || "the blue stairway"} a day</div>` +
        `<div>${stepsText(s)} per ascent (${s.filled ? "filled by Flights" : "counted on site"}), ${Math.round(s.d)} m from you</div>` +
        `<div>Week ${week} target: ${n} × 199 = ${target.toLocaleString()} steps up a day, 5 days a week, at ${PACE} steps/min (walking down not counted)</div>` +
        `<div>${up.toLocaleString()} steps, about ${Math.max(1, Math.round(up / PACE))} min of climbing · roughly ${vlo}–${vhi} m of height</div>` +
        (s.filled ? `<div class="small">Filled count: the real dose may differ. Counting the steps once fixes it.</div>` : "") + `</div>`;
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
  $("week").oninput = render;
  for (const a of document.querySelectorAll("#quick a")) a.onclick = (e) => { e.preventDefault(); loadCity(a.dataset.city); };
  const start = new URLSearchParams(location.search).get("city"); loadCity(CITY[start] ? start : "boston");
})();
