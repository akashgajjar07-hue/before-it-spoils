import { load, esc, pct, num, aed, badge, svg, el, defs, text, lifeStyle, SKU_LABEL, POLICY_LABEL, REDUCED, pendingPanel, reasonText } from "./util.js";

export async function renderClock(view) {
  view.innerHTML = `<p class="eyebrow">Workspace 03 · Signature interaction</p><h2 id="h-clock">The Freshness Clock</h2>
  <p class="lede">Every band is a real lot from the simulation ledger. Its height is the units still sellable; its colour and pattern show remaining life. Step through days, open any hour, and watch first-expiring stock leave first. Nothing here measures real food quality.</p>
  <div id="teach" class="panel"></div><div id="clock-host"></div>`;
  await teaching(view.querySelector("#teach"));
  const idx = await load("traces/index.json");
  const host = view.querySelector("#clock-host");
  if (idx.status !== "OK" || !idx.traces.length) { host.innerHTML = pendingPanel("Simulation traces pending", "Run the authorised pipeline (or ./bis demo for a labelled SYNTHETIC demonstration), then ./bis build."); return; }
  const stores = [...new Set(idx.traces.map(t => t.store))], skus = [...new Set(idx.traces.map(t => t.sku))], pols = [...new Set(idx.traces.map(t => t.policy))];
  host.innerHTML = `<div class="panel">
  <div class="controls" role="group" aria-label="Freshness Clock controls">
    <label>Store<select id="c-store">${stores.map(s => `<option>${s}</option>`).join("")}</select></label>
    <label>SKU<select id="c-sku">${skus.map(s => `<option value="${s}">${esc(SKU_LABEL[s] || s)}</option>`).join("")}</select></label>
    <label>Policy<select id="c-pol">${pols.map(p => `<option value="${p}" ${p === "P2b" ? "selected" : ""}>${esc(POLICY_LABEL[p] || p)}</option>`).join("")}</select></label>
    <label>Compare with<select id="c-cmp"><option value="">— none —</option>${pols.map(p => `<option value="${p}">${esc(POLICY_LABEL[p] || p)}</option>`).join("")}</select></label>
  </div>
  <div class="controls" role="group" aria-label="Time controls">
    <button id="c-back" aria-label="Previous day">◀</button><button id="c-play" class="primary" aria-label="Play">Play</button><button id="c-fwd" aria-label="Next day">▶</button>
    <label style="flex:1">Day <input type="range" id="c-day" min="0" max="0" value="0" aria-describedby="c-daylabel"></label><span id="c-daylabel" class="metric" aria-live="polite"></span>
  </div>
  <div id="c-chart"></div><div class="legend" aria-hidden="true"><span>${badge("ok", "4+ days")}</span><span>${badge("ok", "2–3 days")}</span><span>${badge("warn", "1 day (dotted)")}</span><span>${badge("bad", "last day (hatched)")}</span><span>│ playhead</span></div>
  <div class="grid2"><div id="c-ledger"></div><div id="c-decision"></div></div><div id="c-hours" class="panel flat"></div><div id="c-cmpbox"></div></div>`;
  const $ = id => host.querySelector(id);
  let tr = null, cmp = null, i = 0, timer = null;
  async function pick() {
    const f = idx.traces.find(t => t.store === $("#c-store").value && t.sku === $("#c-sku").value && t.policy === $("#c-pol").value);
    tr = f ? await load(f.file) : null;
    const c = $("#c-cmp").value ? idx.traces.find(t => t.store === $("#c-store").value && t.sku === $("#c-sku").value && t.policy === $("#c-cmp").value) : null;
    cmp = c ? await load(c.file) : null;
    if (!tr) { $("#c-chart").innerHTML = pendingPanel("No trace for this selection", "Not exported."); return; }
    $("#c-day").max = tr.days.length - 1; i = Math.min(i, tr.days.length - 1); $("#c-day").value = i; draw();
  }
  function draw() {
    const days = tr.days, d = days[i], d0 = days[0].day, d1 = days[days.length - 1].day;
    $("#c-daylabel").textContent = `Day ${d.day}${d.day > 42 ? " · measurement" : " · warm-up"}`;
    const W = 900, Hh = 300, x = t => 40 + (t - d0) / Math.max(1, d1 - d0) * (W - 60);
    const s = svg(W, Hh + 40, `Lot timeline for ${SKU_LABEL[tr.key.sku]} at ${tr.key.store} under ${tr.key.policy}, day ${d.day}`);
    defs(s);
    const lotSeries = new Map();
    days.forEach(day => day.lots.forEach(l => { if (!lotSeries.has(l.lot_id)) lotSeries.set(l.lot_id, []); lotSeries.get(l.lot_id).push({ day: day.day, units: l.sellable, life: l.remaining_life }); }));
    const maxU = Math.max(1, ...days.map(day => day.lots.reduce((a, l) => a + l.sellable, 0)));
    const y = u => Hh - u / maxU * (Hh - 20);
    const order = [...lotSeries.keys()];
    days.forEach(day => {
      let acc = 0;
      [...day.lots].sort((a, b) => a.remaining_life - b.remaining_life).forEach(l => {
        if (!l.sellable) return;
        const st = lifeStyle(l.remaining_life);
        const r = el("rect", { x: x(day.day) - 3.5, y: y(acc + l.sellable), width: 7, height: Math.max(0.5, y(acc) - y(acc + l.sellable)), fill: st.pattern || st.fill, opacity: day.day <= d.day ? 1 : 0.18 }, s);
        const t = el("title", {}, r); t.textContent = `Day ${day.day} · ${l.lot_id.split("|").pop()} · ${l.sellable} sellable · ${st.label}`;
        acc += l.sellable;
      });
    });
    el("line", { x1: x(d.day), x2: x(d.day), y1: 10, y2: Hh, stroke: "#173F2B", "stroke-width": 2 }, s);
    el("line", { x1: x(42.5), x2: x(42.5), y1: 10, y2: Hh, stroke: "#52615B", "stroke-dasharray": "4 4" }, s);
    text(s, x(42.5) + 4, 22, "measurement window →", { "font-size": 11, fill: "#52615B" });
    text(s, 40, Hh + 24, `day ${d0}`, { "font-size": 11 }); text(s, W - 60, Hh + 24, `day ${d1}`, { "font-size": 11 });
    text(s, 4, 16, `${maxU} units`, { "font-size": 10, fill: "#52615B" });
    $("#c-chart").innerHTML = ""; $("#c-chart").appendChild(s);
    const lots = d.lots.filter(l => l.sellable + l.hold > 0).sort((a, b) => a.remaining_life - b.remaining_life);
    $("#c-ledger").innerHTML = `<h3>Ledger at close of day ${d.day}</h3>
      <dl class="kv"><dt>Latent demand (simulator truth, evaluation only)</dt><dd>${d.latent_demand}</dd><dt>Recorded sales</dt><dd>${d.observed_sales}</dd><dt>Lost units</dt><dd>${d.lost}</dd>
      <dt>M2-v2 estimate (planner view)</dt><dd>${num(d.m2_estimate, 1)} <small>${esc(d.m2_method)}</small></dd></dl>
      <div class="table-wrap"><table><caption class="sr">Open lots</caption><thead><tr><th>Lot</th><th>Sellable</th><th>Hold</th><th>Remaining life</th></tr></thead><tbody>
      ${lots.map(l => { const st = lifeStyle(l.remaining_life); return `<tr><td>${esc(l.lot_id.split("|").pop())}</td><td class="tabnum">${l.sellable}</td><td class="tabnum">${l.hold}</td><td>${badge(l.remaining_life <= 0 ? "bad" : l.remaining_life === 1 ? "warn" : "ok", st.label)}</td></tr>`; }).join("") || `<tr><td colspan="4">No stock on hand</td></tr>`}
      </tbody></table></div>`;
    const dec = tr.decisions.find(x => x.day === d.day);
    $("#c-decision").innerHTML = dec ? `<h3>End-of-day decision</h3><dl class="kv">
      <dt>Standard proposal</dt><dd>${dec.standard_proposal} <small>${esc(reasonText(dec.standard_reason))}</small></dd>
      <dt>Age-adjusted proposal</dt><dd>${dec.age_adjusted_proposal}</dd>
      <dt>Expected outdating before arrival</dt><dd>${num(dec.expected_outdating, 1)}</dd>
      <dt>Freshness cap</dt><dd>${dec.freshness_cap === null ? "—" : num(dec.freshness_cap, 1)}</dd>
      <dt>Final order</dt><dd><strong>${dec.final_qty}</strong> ${badge(dec.requires_human_review ? "warn" : "info", reasonText(dec.reason))}</dd>
      <dt>Arrives</dt><dd>day ${dec.planned_arrival_day} (planned)</dd></dl>` : "<p>No decision recorded for this day.</p>";
    const hrs = d.hourly_demand.map((dm, h) => `<div style="background:${d.hourly_available[h] ? "#E9F2D8" : "#F4D9D6"}" title="${String(h).padStart(2, "0")}:00 demand ${dm}, sold ${d.hourly_sold[h]}, ${d.hourly_available[h] ? "in stock" : "OUT OF STOCK"}"><span aria-hidden="true">${d.hourly_available[h] ? "" : "✕"}</span><br>${dm || ""}</div>`).join("");
    $("#c-hours").innerHTML = `<h3>Hours of day ${d.day}</h3><p><small>Cell = hour; number = demand units; ✕ = out of stock at the start of that hour.</small></p><div class="hours" role="img" aria-label="Hourly availability: out of stock in ${d.hourly_available.filter(a => !a).length} of 24 hours">${hrs}</div>`;
    if (cmp) {
      const sA = tr.summary, sB = cmp.summary;
      $("#c-cmpbox").innerHTML = `<div class="panel"><h3>Same seed, same demand: ${esc(tr.key.policy)} vs ${esc(cmp.key.policy)} (whole measurement window, one seed)</h3>
      <div class="table-wrap"><table><thead><tr><th>Metric</th><th>${esc(tr.key.policy)}</th><th>${esc(cmp.key.policy)}</th></tr></thead><tbody>
      <tr><td>Unit fill rate</td><td>${pct(sA.fill.value)}</td><td>${pct(sB.fill.value)}</td></tr>
      <tr><td>Waste rate</td><td>${pct(sA.waste_rate.value)}</td><td>${pct(sB.waste_rate.value)}</td></tr>
      <tr><td>Contribution</td><td>${aed(sA.contribution)}</td><td>${aed(sB.contribution)}</td></tr></tbody></table></div><p><small>One seed only — see the Frontier for all holdout seeds with paired intervals.</small></p></div>`;
    } else $("#c-cmpbox").innerHTML = "";
  }
  function step(k) { if (!tr) return; i = Math.max(0, Math.min(tr.days.length - 1, i + k)); $("#c-day").value = i; draw(); }
  $("#c-back").onclick = () => step(-1); $("#c-fwd").onclick = () => step(1);
  $("#c-day").oninput = e => { i = +e.target.value; draw(); };
  $("#c-play").onclick = () => {
    if (timer) { clearInterval(timer); timer = null; $("#c-play").textContent = "Play"; $("#c-play").setAttribute("aria-label", "Play"); return; }
    $("#c-play").textContent = "Pause"; $("#c-play").setAttribute("aria-label", "Pause");
    timer = setInterval(() => { if (!tr || i >= tr.days.length - 1) { clearInterval(timer); timer = null; $("#c-play").textContent = "Play"; return; } step(1); }, REDUCED ? 1400 : 450);
  };
  host.addEventListener("keydown", e => { if (e.target.tagName === "SELECT") return; if (e.key === "ArrowRight") { step(1); e.preventDefault(); } if (e.key === "ArrowLeft") { step(-1); e.preventDefault(); } });
  ["#c-store", "#c-sku", "#c-pol", "#c-cmp"].forEach(s => $(s).onchange = pick);
  await pick();
}

async function teaching(box) {
  const t = await load("teaching.json");
  const col = rule => t[rule].days.map(d => `<tr><td>${d.day}</td><td>${d.lots.map(l => `${l.lot}:${l.sellable}`).join(" · ")}</td><td>${d.sold}</td><td>${d.lost}</td><td>${d.expired}</td></tr>`).join("");
  box.innerHTML = `<h3>Teaching case: FIFO vs FEFO <span class="prov">${esc(t.provenance)}</span></h3>
  <p><small>Lot A (20 units, sellable to day 4) is opening stock; lot B (30 units) arrives day 1 already short-dated (to day 2); lot C (20) arrives day 3 (to day 6). Demand 15/day. Computed by the production engine.</small></p>
  <div class="grid2">${["FIFO", "FEFO"].map(r => `<div><h4>${r}: sold ${t[r].sold} · wasted ${t[r].wasted} · lost ${t[r].lost} · closing ${t[r].closing} · contribution AED ${t[r].contribution}</h4>
  <div class="table-wrap"><table><thead><tr><th>Day</th><th>Lots (sellable at close)</th><th>Sold</th><th>Lost</th><th>Expired</th></tr></thead><tbody>${col(r)}</tbody></table></div></div>`).join("")}</div>`;
}
