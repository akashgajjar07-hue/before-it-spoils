// Evidence room tables, filled from data/fresh.json so the page and the charts can never disagree.
const $ = (s) => document.querySelector(s);
const D = await fetch("data/fresh.json").then((r) => r.json());
const NAMES = { daily_bread: "Bread", strawberries_250g: "Strawberries, 250 g", bagged_salad_150g: "Bagged salad, 150 g", tomatoes_kg: "Tomatoes, per kg", milk_1l: "Milk, 1 litre", yoghurt_500g: "Yoghurt, 500 g" };
const ORDER = Object.keys(NAMES);
const POL = { P0: "Baseline", P1: "Demand-adjusted", P2b: "Freshness cap", P3: "Combined" };
const pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const int = (x) => Math.round(x).toLocaleString("en-US");
function table(el, head, rows, caption) {
  const t = $(el); t.innerHTML = "";
  if (caption) { const c = t.createCaption(); c.className = "sr"; c.textContent = caption; }
  const tr = t.createTHead().insertRow(); head.forEach((h, i) => { const th = document.createElement("th"); th.scope = "col"; th.textContent = h; if (i) th.className = "r"; tr.appendChild(th); });
  const tb = t.createTBody();
  rows.forEach((r) => { const row = tb.insertRow(); r.forEach((v, i) => { const c = i ? row.insertCell() : document.createElement("th"); if (!i) { c.scope = "row"; row.appendChild(c); } else c.className = "r"; c.textContent = v; }); });
}
const life = (rsl) => { const d = Object.keys(rsl).map(Number); const lo = Math.min(...d), hi = Math.max(...d); return lo === hi ? `${lo} day` : `${lo}–${hi} days`; };
table("#assume-table", ["Product", "Demand per day, Store 1", "Day-to-day variation", "Life on arrival", "Price (AED)", "Cost (AED)", "Case size", "Date type"],
  ORDER.map((s) => { const k = D.skus[s]; return [NAMES[s], k.mean_daily_units, `${Math.round(k.cv * 100)}%`, life(k.rsl_at_receipt_days), k.price_aed.toFixed(2), k.cost_aed.toFixed(2), k.case_pack, k.date_type]; }),
  "Assumed product parameters");
const un = (s, p) => D.unattainable.some((u) => u.sku === s && u.policy === p);
const rows = [];
ORDER.forEach((s) => Object.keys(POL).forEach((p) => {
  const h = D.holdout[s][p]["0.95"];
  rows.push([`${NAMES[s].split(",")[0]} · ${POL[p]}`, `${pct(h.fill)}${un(s, p) ? " (cannot reach target)" : ""}`, pct(h.waste), int(h.wasted_units), int(h.lost_units), int(h.profit)]);
}));
table("#results-table", ["Product and rule", "Demand met", "Thrown away", "Units thrown away", "Unserved demand (units)", "Profit (AED)"], rows, "Held-out results at the 95% target");
const H = D.hypotheses;
const ci = (h, k) => `${(h.ci95_unadjusted[0] * k).toFixed(2)} to ${(h.ci95_unadjusted[1] * k).toFixed(2)}`;
table("#tests-table", ["Test", "Comparison", "Demand met", "Estimate (95% interval)", "Verdict"], [
  ["H2", "Freshness cap vs baseline: waste", `${pct(H.H2.achieved_fill.P2b)} vs ${pct(H.H2.achieved_fill.P0)}`, `${(H.H2.estimate * 100).toFixed(2)} pts (${ci(H.H2, 100)})`, "Inconclusive: service not matched; the whole difference is bread"],
  ["H4", "Demand-adjusted vs baseline: waste", `${pct(H.H4.achieved_fill.P1)} vs ${pct(H.H4.achieved_fill.P0)}`, `+${(H.H4.estimate * 100).toFixed(2)} pts (${ci(H.H4, 100)})`, "Waste rose slightly: detectable, below the 1-point practical threshold"],
  ["H6", "Combined vs freshness cap: profit", `${pct(H.H6.achieved_fill.P3)} vs ${pct(H.H6.achieved_fill.P2b)}`, `+${(H.H6.estimate * 100).toFixed(2)}% (${ci(H.H6, 100)})`, "Inconclusive: service not matched; the whole difference is bread"],
], "Planned confirmatory tests, 100 held-out runs, all six products");
document.querySelectorAll(".nav-toggle").forEach((b) => b.addEventListener("click", () => { const n = $("#nav"); b.setAttribute("aria-expanded", n.classList.toggle("open")); }));
addEventListener("scroll", () => $(".site-head").classList.toggle("scrolled", scrollY > 8), { passive: true });
// Reconciliation of every bread figure ever quoted, from the same data file as the charts.
{
  const R = D.recon, H = R.headline, aed = (x) => `AED ${int(x)}`;
  const STATUS = { authoritative: "Authoritative", diagnostic: "Diagnostic", retired: "Retired" };
  const t = $("#recon-table");
  t.innerHTML = "";
  const c = t.createCaption(); c.className = "sr"; c.textContent = "Every bread figure quoted in drafts and previews, with its source and status";
  const hr = t.createTHead().insertRow();
  ["Figure", "Status", "Model version", "Experiment", "What it measured", "Basis"].forEach((h) => { const th = document.createElement("th"); th.scope = "col"; th.textContent = h; hr.appendChild(th); });
  const tb = t.createTBody();
  R.rows.forEach((r) => {
    const tr = tb.insertRow(); tr.className = `st-${r.status}`;
    const th = document.createElement("th"); th.scope = "row"; th.textContent = r.figure; tr.appendChild(th);
    const st = tr.insertCell(); const tag = document.createElement("span");
    tag.className = `tag ${r.status === "authoritative" ? "sim" : r.status === "diagnostic" ? "v2" : "demo"}`;
    tag.textContent = `${r.status === "authoritative" ? "✓ " : r.status === "retired" ? "✕ " : "◇ "}${STATUS[r.status]}`; st.appendChild(tag);
    [r.version, r.experiment, r.what, r.basis].forEach((v) => (tr.insertCell().textContent = v));
  });
  $("#rc-main").textContent = `In version 1, the lowest reliable bread setting (safety setting ${H.best.alpha}) met ${pct(H.best.fill)} of demand and earned ${aed(H.best.profit)}, against ${pct(H.ref.fill)} and ${aed(H.ref.profit)} for each store's own 95% setting on the same ${H.ref.seeds} runs: ${H.gain_pct.toFixed(0)}% more. Every setting shown that met ${pct(H.band_fills_v1[0], 0)} to ${pct(H.band_fills_v1[1], 0)} of demand earned at least ${Math.floor(H.band_min_gain_v1)}% more. In the separate 100-run held-out test, aiming for 90% instead of 95% earned ${H.holdout90_vs_95_pct.toFixed(0)}% more (${aed(H.h90.profit)} against ${aed(H.h95.profit)}). The version 2 check gives ${H.v2_gain_pct.toFixed(0)}% at ${pct(H.v2_best.fill)} met. The 30-run sweep and the 100-run test are never mixed in one comparison.`;
}

// ---------- December checks and claim ledger ----------
{
  const Z = D.december, NS = "http://www.w3.org/2000/svg";
  const sv = (tag, a, parent) => { const n = document.createElementNS(NS, tag); Object.entries(a).forEach(([k, v]) => (k === "text" ? (n.textContent = v) : n.setAttribute(k, v))); parent && parent.appendChild(n); return n; };
  const z = Z.alpha050;
  table("#a050-table", ["Safety setting", "Bread demand met", "Zero-order days per run", "Runs with a zero forecast on day 8"],
    [["0.500", pct(z["0.5"].demand_met), z["0.5"].zero_order_days.toFixed(0), `${z["0.5"].runs_with_zero_forecast} of ${z["0.5"].runs}`],
     ["0.505", pct(z["0.505"].demand_met), z["0.505"].zero_order_days.toFixed(0), `${z["0.505"].runs_with_zero_forecast} of ${z["0.505"].runs}`]],
    "Setting 0.50 against 0.505, version 1, 30 tuning runs, 3 stores");
  // path-dependence chart: day-1 weekday demand met by week, v1 vs v2 at setting 0.505, with other weekdays for reference
  {
    const svg = $("#chart-path"), W = Math.max(300, svg.parentElement.clientWidth), H = 280, m = { l: 52, r: 16, t: 18, b: 44 };
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
    const S = [{ k: "v1@0.505", f: "day1", name: "Version 1, day-1 weekday", stroke: "#B85D45", dash: "", shape: "diamond" },
               { k: "v2@0.505", f: "day1", name: "Version 2, day-1 weekday", stroke: "#204B3D", dash: "6 4", shape: "circle" },
               { k: "v1@0.505", f: "other", name: "Other weekdays (both versions)", stroke: "#5B655F", dash: "2 3", shape: "none" }];
    const weeks = Z.path["v1@0.505"].map((w) => w.week), x = (w) => m.l + (w - 1) / (weeks.length - 1) * (W - m.l - m.r), y = (v) => H - m.b - v * (H - m.t - m.b);
    [0, .25, .5, .75, 1].forEach((t) => { sv("line", { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), stroke: "#E7E4DB" }, svg); sv("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end", class: "ax", "font-size": 11, fill: "#5B655F", text: `${t * 100}%` }, svg); });
    sv("rect", { x: m.l, y: m.t, width: x(6.5) - m.l, height: H - m.t - m.b, fill: "#F4EFE5" }, svg);
    sv("text", { x: m.l + 8, y: H - m.b - 8, "font-size": 11, fill: "#5B655F", text: "Warm-up (not measured)" }, svg);
    [1, 4, 7, 10, 13, 16, 19].forEach((w) => sv("text", { x: x(w), y: H - m.b + 18, "text-anchor": "middle", "font-size": 11, fill: "#5B655F", text: `Wk ${w}` }, svg));
    sv("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle", "font-size": 12, fill: "#25312B", text: "Week of the run, setting 0.505, 30 tuning runs × 3 stores" }, svg);
    const lg = $("#path-legend");
    S.forEach((s) => {
      const rows = Z.path[s.k];
      sv("path", { d: rows.map((r, i) => `${i ? "L" : "M"}${x(r.week)},${y(r[s.f])}`).join(""), fill: "none", stroke: s.stroke, "stroke-width": 2, "stroke-dasharray": s.dash }, svg);
      rows.forEach((r) => {
        if (s.shape === "circle") sv("circle", { cx: x(r.week), cy: y(r[s.f]), r: 3.5, fill: "#fff", stroke: s.stroke, "stroke-width": 2 }, svg);
        if (s.shape === "diamond") { const X = x(r.week), Y = y(r[s.f]), q = 4.5; sv("polygon", { points: `${X},${Y - q} ${X + q},${Y} ${X},${Y + q} ${X - q},${Y}`, fill: s.stroke, stroke: "#fff", "stroke-width": 1 }, svg); }
      });
      const span = document.createElement("span"); lg.appendChild(span);
      const ic = sv("svg", { width: 26, height: 14, viewBox: "0 0 26 14", "aria-hidden": "true" }, span);
      sv("line", { x1: 1, y1: 7, x2: 25, y2: 7, stroke: s.stroke, "stroke-width": 2, "stroke-dasharray": s.dash }, ic);
      if (s.shape === "circle") sv("circle", { cx: 13, cy: 7, r: 3.5, fill: "#fff", stroke: s.stroke, "stroke-width": 2 }, ic);
      if (s.shape === "diamond") sv("polygon", { points: "13,2.5 17.5,7 13,11.5 8.5,7", fill: s.stroke }, ic);
      span.append(s.name);
    });
    const last = (k, f) => Z.path[k][Z.path[k].length - 1][f];
    $("#chart-path-desc").textContent = `Share of demand met on day 1's weekday, week by week. Version 1 starts at 0% and is still ${pct(last("v1@0.505", "day1"))} in week 19, against ${pct(last("v1@0.505", "other"))} on the other weekdays. Version 2 starts at 100% and is ${pct(last("v2@0.505", "day1"))} in week 19.`;
    const ks = ["v1@0.505", "v2@0.505", "v1@0.55", "v2@0.55", "v1@0.7", "v2@0.7", "v1@0.875", "v2@0.875"];
    table("#path-table", ["Week", ...ks.map((k) => `${k.replace("@", " at ")} day-1 weekday`)],
      Z.path["v1@0.505"].map((r, i) => [`${r.week}${r.measured ? "" : " (warm-up)"}`, ...ks.map((k) => pct(Z.path[k][i].day1))]), "Day-1 weekday demand met by week");
  }
  $("#d020-cpu").textContent = Z.dec020_cpu_seconds.toFixed(0);
  const ARM = { A_v1: "Published", B_v1_guard: "Safeguard", C_v2: "v2 stock", E_P1_v1: "Rule P1" };
  const al = Z.dec020.A_v1.rows.map((r) => r.alpha);
  table("#d020-table", ["Safety setting", ...Object.values(ARM)],
    al.map((a, i) => [a.toFixed(3), ...Object.keys(ARM).map((k) => { const r = Z.dec020[k].rows[i]; return `${pct(r.fill)} met, AED ${int(r.profit)}`; })]),
    "DEC-020 bounded bread test: bread demand met and profit (AED per 91 days), 30 tuning runs, 3 stores. Safeguard = zero weekday forecast replaced by the 4-week average; v2 stock = version 2 opening stock");
  table("#byprod-table", ["Product", "Waste: baseline", "Waste: freshness cap", "Demand met: freshness cap", "Demand met: combined", "Profit: combined minus cap (AED, 100 runs)"],
    ORDER.map((s) => { const r = Z.by_product.find((x) => x.sku === s); return [NAMES[s], pct(r.waste_P0, 2), pct(r.waste_P2b, 2), pct(r.fill_P2b), pct(r.fill_P3), int(r.profit_diff_P3_minus_P2b_aed_total)]; }),
    "Planned-test differences by product, held-out runs, 95% target");
  const SC = D.stockout_cost;
  table("#cost-all-table", ["Product", ...SC.multiples.map((m) => (m ? `${m}× margin` : "None (published)"))],
    ORDER.map((s) => [NAMES[s], ...SC.products[s].map((r) => r.best_is_reference ? `${pct(r.best_fill)} (stores' own 95% settings)` : `${pct(r.best_fill)} (shared ${r.best_alpha.toFixed(3)}${r.at_edge ? ", edge" : ""})`)]),
    "Demand met by the highest adjusted-profit candidate at each invented extra cost per unserved unit. Candidates: the 22 shared settings shown plus the stores' own 95% settings, calibration runs 1–30, version 1. Hypothetical.");
  // claim ledger
  {
    const t = $("#ledger-table"); t.innerHTML = "";
    const tr = t.createTHead().insertRow();
    ["ID", "Claim", "Shown as", "Unrounded value", "Unit", "Compared with", "Version", "Runs", "Scenario", "Horizon", "Source", "Method", "Status", "Main limit"].forEach((h) => { const th = document.createElement("th"); th.scope = "col"; th.textContent = h; tr.appendChild(th); });
    const tb = t.createTBody();
    const raw = (v) => (v == null ? "-" : Array.isArray(v) ? v.map(raw).join(" and ") : typeof v === "number" ? String(+v.toPrecision(8)) : String(v));
    D.ledger.forEach((r) => {
      const row = tb.insertRow(); row.id = r.id; row.insertCell().textContent = r.id;
      const th = document.createElement("th"); th.scope = "row"; th.textContent = r.claim; row.appendChild(th);
      [r.displayed, raw(r.value), r.unit, r.denominator, r.version, r.runs, r.scenario, r.horizon, r.source, r.method].forEach((v) => (row.insertCell().textContent = v));
      const st = row.insertCell(), pill = document.createElement("span"); pill.className = `status-pill ${r.status.split(" ")[0]}`; pill.textContent = r.status; st.appendChild(pill);
      row.insertCell().textContent = r.limitation;
    });
  }
}

// Wide tables scroll sideways on small screens. Make each scroll box reachable with the keyboard (Tab, then the arrow keys)
// and name it for screen readers after its table or the nearest heading.
for (const box of document.querySelectorAll(".table-scroll")) {
  const t = box.querySelector("table");
  let name = t && t.getAttribute("aria-label");
  if (!name) { let n = box; while (n && !name) { let p = n.previousElementSibling; while (p && !name) { const h = /^H[2-4]$/.test(p.tagName) ? p : p.querySelector && [...p.querySelectorAll("h2,h3,h4")].pop(); if (h) name = h.textContent.trim(); p = p.previousElementSibling; } n = n.parentElement; } }
  if (!name && t && t.caption) name = t.caption.textContent.trim().split(/[.:]/)[0];
  box.setAttribute("tabindex", "0"); box.setAttribute("role", "region"); box.setAttribute("aria-label", `${(name || "Table").replace(/\s+/g, " ").slice(0, 90)} (table, scrolls sideways)`);
}
