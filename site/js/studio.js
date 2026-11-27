import { load, esc, pct, num, aed, badge, pendingPanel, SKU_LABEL, POLICY_LABEL } from "./util.js";

function card(title, x, kind) {
  if (!x) return pendingPanel(title, "No such case in the exported traces.");
  const alt = x.alternative_outcomes;
  const ages = Object.entries(x.age_distribution || {}).map(([k, v]) => `${v} units × ${k} d`).join(", ") || "none";
  const why = kind === "less"
    ? `Standard order-up-to logic proposed ${x.standard_proposal} units. Projected over the incoming lot's ${x.planned_incoming_rsl}-day life, expected demand not already covered by stock issued ahead of it is ${num(x.freshness_cap, 1)} units, so R-CP returned ${x.final_qty} (${x.reason}).`
    : `${num(x.expected_outdating, 1)} units on hand are expected to expire before the next delivery arrives, so they are not real availability. The age-adjusted proposal is ${x.age_adjusted_proposal} versus a standard ${x.standard_proposal}.`;
  return `<div class="panel"><p class="eyebrow">${esc(SKU_LABEL[x.sku] || x.sku)} · ${esc(x.store)} · day ${x.day} · ${esc(POLICY_LABEL[x.policy] || x.policy)}</p>
  <div class="case-title">${esc(title)}</div>
  <div class="grid2"><dl class="kv">
    <dt>On hand</dt><dd>${x.on_hand}</dd><dt>Age distribution</dt><dd>${esc(ages)}</dd>
    <dt>Confirmed pipeline</dt><dd>${x.pipeline.map(p => `${p.qty} on day ${p.arrival_day}`).join(", ") || "none"}</dd>
    <dt>Forecast next day</dt><dd>${num(x.forecast_mean_next_day, 1)} ± ${num(x.forecast_sigma, 1)}${x.used_prior ? " (prior)" : ""}</dd>
    <dt>Order-up-to / position</dt><dd>${x.order_up_to} / ${x.inventory_position}</dd>
    <dt>Expected outdating</dt><dd>${num(x.expected_outdating, 1)}</dd><dt>Incoming life (planned)</dt><dd>${x.planned_incoming_rsl} days</dd>
    <dt>Freshness cap</dt><dd>${x.freshness_cap === null ? "—" : num(x.freshness_cap, 1)}</dd>
    <dt>Case pack / MOQ</dt><dd>${x.case_pack} / ${x.moq}</dd>
    <dt>Standard proposal</dt><dd>${x.standard_proposal}</dd><dt>Age-adjusted proposal</dt><dd>${x.age_adjusted_proposal}</dd>
    <dt>Final quantity</dt><dd><strong>${x.final_qty}</strong> ${badge(x.requires_human_review ? "warn" : "info", x.reason)}</dd>
    <dt>Human review</dt><dd>${x.requires_human_review ? badge("warn", "required") : badge("info", "not required")}</dd></dl>
  <div><div class="explain"><strong>Why (evidence-linked template):</strong> ${esc(why)} The engine computes every quantity; this text only restates them.</div>
  ${alt ? `<h4>Policy outcomes for this store–SKU <span class="prov">SIMULATED</span></h4><div class="table-wrap"><table><thead><tr><th>Policy</th><th>Fill</th><th>Waste rate</th><th>Contribution</th></tr></thead><tbody>
  ${Object.entries(alt).filter(([k]) => k !== "source").map(([k, v]) => `<tr><td>${esc(k)}</td><td>${pct(v.fill.value)}</td><td>${pct(v.waste_rate.value)}</td><td>${aed(v.contribution)}</td></tr>`).join("")}</tbody></table></div><p><small>${esc(alt.source)}</small></p>` : "<p><small>Paired outcomes appear after analysis.</small></p>"}</div></div></div>`;
}

export async function renderStudio(view) {
  const st = await load("studio.json");
  view.innerHTML = `<p class="eyebrow">Workspace 04</p><h2 id="h-studio">Planning Studio</h2>
  <p class="lede">Age awareness can justify ordering less — or ordering more. Both cases below are real decisions from the simulation ledger, with every input shown.</p>`;
  if (st.status !== "OK") { view.insertAdjacentHTML("beforeend", pendingPanel("Decisions pending", st.reason)); return; }
  view.insertAdjacentHTML("beforeend", card("The Order That Should Not Be Placed", st.should_not_be_placed, "less") +
    card("The Order That Must Be Increased", st.must_be_increased, "more") + `<p><small>${esc(st.note)}</small></p>`);
}
