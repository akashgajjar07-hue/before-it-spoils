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
  ["H2", "Freshness cap vs baseline: waste", `${pct(H.H2.achieved_fill.P2b)} vs ${pct(H.H2.achieved_fill.P0)}`, `${(H.H2.estimate * 100).toFixed(2)} pts (${ci(H.H2, 100)})`, "Inconclusive: service not matched"],
  ["H4", "Demand-adjusted vs baseline: waste", `${pct(H.H4.achieved_fill.P1)} vs ${pct(H.H4.achieved_fill.P0)}`, `+${(H.H4.estimate * 100).toFixed(2)} pts (${ci(H.H4, 100)})`, "Detectable, below the 1-point practical threshold"],
  ["H6", "Combined vs freshness cap: profit", `${pct(H.H6.achieved_fill.P3)} vs ${pct(H.H6.achieved_fill.P2b)}`, `+${(H.H6.estimate * 100).toFixed(2)}% (${ci(H.H6, 100)})`, "Inconclusive: service not matched"],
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
  $("#rc-main").textContent = `In version 1, the lowest reliable bread setting (safety setting ${H.best.alpha}) met ${pct(H.best.fill)} of demand and earned ${aed(H.best.profit)}, against ${pct(H.ref.fill)} and ${aed(H.ref.profit)} for each store's own 95% setting on the same ${H.ref.seeds} runs: ${H.gain_pct.toFixed(0)}% more. Every tested setting that met ${pct(H.band_fills_v1[0], 0)} to ${pct(H.band_fills_v1[1], 0)} of demand earned at least ${H.band_min_gain_v1.toFixed(0)}% more. In the separate 100-run held-out test, aiming for 90% instead of 95% earned ${H.holdout90_vs_95_pct.toFixed(0)}% more (${aed(H.h90.profit)} against ${aed(H.h95.profit)}). The version 2 check gives ${H.v2_gain_pct.toFixed(0)}% at ${pct(H.v2_best.fill)} met. The 30-run sweep and the 100-run test are never mixed in one comparison.`;
}
