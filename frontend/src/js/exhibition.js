import { load, esc, badge, svg, el, defs, lifeStyle, text } from "./util.js";

export async function renderExhibition(view) {
  const ex = await load("exhibition.json");
  const A = ex.stores.A, B = ex.stores.B;
  view.innerHTML = `
  <div class="hero">
    <div>
      <p class="eyebrow">The Intelligent Chain · 06</p>
      <h1 id="h-exhibition">Every unit has a <em>clock</em>.</h1>
      <p class="tagline">Freshness is a resource. Time is its currency.</p>
      <p class="lede">Two stores hold exactly 100 units of the same product. A count-based planner sees no difference. An age-aware planner sees two different decisions — because the stock does not have the same time left to sell.</p>
      <a class="cta" href="#freshness-clock">Explore the Freshness Clock <span aria-hidden="true">→</span></a>
    </div>
    <div class="produce-row" aria-label="The six modelled products">
      ${["strawberry", "milk", "salad", "yoghurt", "tomato", "bread"].map(n => `<figure><img src="assets/illustrations/${n}.svg" alt="" loading="lazy"><figcaption>${n === "salad" ? "bagged salad" : n === "bread" ? "daily bread" : n}</figcaption></figure>`).join("")}
    </div>
  </div>
  <p class="eyebrow">60 seconds · step 1 of 3</p>
  <h2>Same stock count. Different decision.</h2>
  <p class="lede">Each dot is one unit. Pattern and label show remaining sellable life — an assumed planning attribute, never a food-safety judgement. <span class="prov">${esc(ex.provenance)}</span></p>
  <div class="two-store" id="stores"></div>
  <p><small>${esc(ex.note)} Mean demand ${ex.params.mean_daily_demand}/day, σ ${ex.params.sigma}, lead time ${ex.params.lead_time_days} days, α ${ex.params.alpha}, case pack ${ex.params.case_pack}, incoming lot life ${ex.params.incoming_life_days} days, order-up-to ${ex.params.order_up_to}.</small></p>
  <div class="steps">
    <div class="step"><div class="k">01</div><h3>Observe</h3><p>Real FreshRetailNet-50K hours show when shelves empty — and why recorded sales understate demand.</p></div>
    <div class="step"><div class="k">02</div><h3>Understand</h3><p>A lot-level ledger ages every batch, issues first-expiring stock first and records every unit's exit.</p></div>
    <div class="step"><div class="k">03</div><h3>Decide</h3><p>Five frozen policies are compared at matched service on the same random draws — including where age-awareness fails.</p></div>
  </div>
  <figure class="panel"><img src="assets/illustrations/network.svg" alt="Fictional network: one controlled supply source serving three stores with demand scales 1.0, 0.6 and 1.4" style="width:100%;height:auto"></figure>`;
  const host = view.querySelector("#stores");
  for (const [name, s] of [["A", A], ["B", B]]) {
    const div = document.createElement("div"); div.className = "store";
    const units = []; s.lots.forEach(l => { for (let i = 0; i < l.units; i++) units.push(l.remaining_life_days); });
    const g = svg(320, 200, `Store ${name}: ${s.lots.map(l => `${l.units} units with ${l.remaining_life_days} days left`).join(", ")}`);
    defs(g);
    units.forEach((life, i) => { const st = lifeStyle(life); el("circle", { cx: 16 + (i % 10) * 30, cy: 16 + Math.floor(i / 10) * 18, r: 7, fill: st.pattern || st.fill }, g); });
    div.innerHTML = `<h3><span>Store ${name}</span><span class="tabnum">${s.units} units</span></h3>`;
    div.appendChild(g);
    const shortLife = s.lots.find(l => l.remaining_life_days === 1)?.units ?? 0;
    div.insertAdjacentHTML("beforeend", `
      <p class="legend"><span>${badge("ok", `${s.units - shortLife} units · 4 days left`)}</span><span>${badge("warn", `${shortLife} units · 1 day left`)}</span></p>
      <div class="decision"><div>Count-based order: <strong>${s.standard_order}</strong> <small>(${esc(s.standard_reason)})</small></div>
      <div>Age-aware order (P2b logic): <strong>${s.age_aware_order}</strong> <small>(${esc(s.age_aware_reason)})</small></div>
      <small>Expected outdating before arrival ${s.expected_outdating_before_arrival} units · freshness cap ${s.freshness_cap} units.</small></div>`);
    host.appendChild(div);
  }
}
