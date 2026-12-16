import { load, esc, pct, num, aed, badge, pendingPanel, svg, el, text, marker, POLICY_LABEL, POLICY_SHAPE } from "./util.js";

function hyResult(k, h) {
  if (k === "H3") { const s = h.share_of_days_P2a_orders_more || {}; return s.denominator ? `P2a ordered more on ${pct(s.value)} of ${s.denominator} days` : "Not testable in this run: expected outdating before arrival was zero on every traced day (DEC-001 option A)"; }
  if (k === "H5") return h.spearman_accuracy_vs_contribution === null || h.spearman_accuracy_vs_contribution === undefined ? "—" : `Rank correlation ${num(h.spearman_accuracy_vs_contribution, 2)}: ${h.interpretation || ""}`;
  if (k === "H7") { const r = h.P2b_minus_P2a_waste_rate_by_rsl_shift || {}; return Object.entries(r).map(([s, v]) => `life ${s === "0" ? "as planned" : s + " d"}: ${v.mean_difference === null ? "n/a" : (v.mean_difference * 100).toFixed(1) + " pp"}`).join(" · "); }
  return "";
}

export async function renderFrontier(view) {
  const f = await load("frontier.json");
  view.innerHTML = `<p class="eyebrow">Workspace 05</p><h2 id="h-frontier">Waste–Availability Frontier</h2>
  <p class="lede">Each marker is an observed simulation point — no smoothed curves, no extrapolation. Lower waste that comes with lower availability is shown as exactly that.</p>`;
  if (f.status !== "OK") { view.insertAdjacentHTML("beforeend", pendingPanel("Frontier pending", f.reason)); return; }
  const pts = f.frontier.network.filter(p => p.fill !== null && p.waste_rate !== null);
  const W = 860, H = 420, fx = [Math.min(...pts.map(p => p.fill)), 1], wy = [0, Math.max(0.01, ...pts.map(p => p.waste_rate))];
  const x = v => 60 + (v - fx[0]) / Math.max(1e-6, fx[1] - fx[0]) * (W - 90), y = v => H - 40 - (v - wy[0]) / (wy[1] - wy[0]) * (H - 70);
  const s = svg(W, H, "Calibration-grid points: unit fill rate against waste rate for each policy (network, observed)");
  el("line", { x1: 60, x2: W - 30, y1: H - 40, y2: H - 40, stroke: "#52615B" }, s); el("line", { x1: 60, x2: 60, y1: 20, y2: H - 40, stroke: "#52615B" }, s);
  text(s, W / 2, H - 8, "Unit fill rate (network, calibration seeds) →", { "text-anchor": "middle" }); text(s, 8, 16, "Waste rate ↑", {});
  for (let k = 0; k <= 4; k++) { const v = fx[0] + (fx[1] - fx[0]) * k / 4; text(s, x(v), H - 24, pct(v, 0), { "font-size": 10, "text-anchor": "middle" }); const w = wy[1] * k / 4; text(s, 54, y(w) + 4, pct(w, 0), { "font-size": 10, "text-anchor": "end" }); }
  const colors = { P0: "#52615B", P1: "#9A4A00", P2a: "#4F6B00", P2b: "#173F2B", P3: "#A3271F" };
  pts.forEach(p => { const m = marker(s, POLICY_SHAPE[p.policy], x(p.fill), y(p.waste_rate), p.non_dominated ? 6 : 4.5, { fill: p.non_dominated ? colors[p.policy] : "#fff", stroke: colors[p.policy], "stroke-width": 1.6 });
    const t = el("title", {}, m); t.textContent = `${p.policy} α=${p.alpha}: fill ${pct(p.fill)}, waste ${pct(p.waste_rate)}${p.non_dominated ? " (non-dominated)" : ""}`; });
  const hp = f.holdout_policy;
  const H2 = f.hypotheses;
  const hyRow = (k) => { const h = H2[k]; if (!h) return ""; return `<tr><th scope="row">${k}</th><td>${esc(h.type)}</td><td>${h.estimate === undefined || h.estimate === null ? "—" : num(h.estimate, 4)}</td><td>${h.ci95_unadjusted ? `[${num(h.ci95_unadjusted[0], 4)}, ${num(h.ci95_unadjusted[1], 4)}]` : "—"}</td><td>${h.p_holm === undefined || h.p_holm === null ? "—" : num(h.p_holm, 4)}</td><td>${h.matched === undefined ? "—" : h.matched === null ? "undecided" : h.matched ? "yes" : "no"}</td><td>${esc(h.verdict || hyResult(k, h))}</td></tr>`; };
  view.insertAdjacentHTML("beforeend", `<div class="panel">${s.outerHTML}
  <div class="legend">${Object.keys(colors).map(p => `<span>${badge("info", `${p} — ${POLICY_SHAPE[p]}`)}</span>`).join("")}<span>filled = non-dominated</span></div></div>
  <div class="panel"><h3>Holdout at the primary target (frozen α, all holdout seeds) <span class="prov">SIMULATED</span></h3><div class="table-wrap"><table><thead><tr><th>Policy</th><th>Unit fill rate</th><th>Waste rate</th><th>Contribution (sum over seeds)</th><th>Remaining life at sale</th></tr></thead><tbody>
  ${Object.entries(hp).map(([p, v]) => `<tr><td>${esc(POLICY_LABEL[p] || p)}</td><td>${pct(v.unit_fill_rate.value)}</td><td>${pct(v.waste_rate.value)}</td><td>${aed(v.aed.contribution)}</td><td>${num(v.remaining_life_at_sale.value, 2)} d</td></tr>`).join("")}</tbody></table></div>
  <p><small>Matching tolerance: ${f.matching_tolerance_pp === null ? "PENDING (DEC-005)" : f.matching_tolerance_pp + " pp"}. Integrity: ${f.integrity.identity_failures} cost-identity failures, ${f.integrity.effective_limit_violations} cap-limit violations.</small></p></div>
  <div class="panel"><h3>Pre-registered hypotheses</h3><div class="table-wrap"><table><thead><tr><th>ID</th><th>Type</th><th>Estimate</th><th>95% CI (unadjusted)</th><th>Holm p</th><th>Matched</th><th>Verdict / result</th></tr></thead><tbody>${["H1", "H2", "H3", "H4", "H5", "H6", "H7"].map(hyRow).join("")}</tbody></table></div></div>
  <div class="panel"><h3>Stress tests and where advanced policies fail</h3><div class="table-wrap"><table><thead><tr><th>Scenario</th><th>Policy</th><th>Fill</th><th>Waste</th><th>Contribution / seed</th><th>Overrides</th><th>Deferred</th></tr></thead><tbody>
  ${f.stress.map(r => `<tr><td>${esc(r.scenario)}</td><td>${esc(r.policy)}</td><td>${pct(r.fill.value)}</td><td>${pct(r.waste_rate.value)}</td><td>${aed(r.contribution_per_seed)}</td><td>${num(r.cap_overrides)}</td><td>${num(r.deferred)}</td></tr>`).join("")}</tbody></table></div>
  <p><small>Skipped: ${esc(Object.entries(f.stress_skipped).map(([k, v]) => `${k} (${v})`).join("; ") || "none")}. Failure cases (fill > 2 pp below P0): ${f.failures.length}.</small></p>
  <h4>Unattainable service targets</h4><p>${f.unattainable.length ? f.unattainable.map(u => `${esc(u.policy)} ${esc(u.store)} ${esc(u.sku)} @ ${u.target}`).join(" · ") : "none"}</p></div>`);
}
