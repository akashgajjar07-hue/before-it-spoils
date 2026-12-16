import { load, esc, pct, num, pendingPanel, svg, el, text } from "./util.js";

export async function renderStockout(view) {
  const ob = await load("observatory.json");
  view.innerHTML = `<p class="eyebrow">Workspace 02 · Real data</p><h2 id="h-stockout">Stockout Hours</h2>
  <p class="lede">FreshRetailNet-50K (Dingdong, China, online grocery) records hourly stock status for 50,000 store–product series. Sales are normalised — never physical units — and this is not UAE supermarket data. Only training-split days are analysed; evaluation-period outcomes never influence selection or profiles.</p>`;
  if (ob.status !== "OK") { view.insertAdjacentHTML("beforeend", pendingPanel("Real observations pending", ob.reason)); return; }
  const H = ob.stockout_heatmap_weekday_by_hour;
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const s = svg(760, 260, "Heatmap of the share of store-product-days out of stock, by weekday and hour of day");
  H.value.forEach((row, d) => {
    text(s, 4, 44 + d * 28, days[d], { "font-size": 12 });
    row.forEach((v, h) => {
      const val = v ?? 0;
      const r = el("rect", { x: 44 + h * 29, y: 28 + d * 28, width: 27, height: 26, rx: 4, fill: `rgba(163,39,31,${Math.min(1, 0.08 + val * 2.2)})` }, s);
      const t = el("title", {}, r); t.textContent = `${days[d]} ${h}:00 — ${pct(val)} out of stock (${num(H.numerator[d][h])} of ${num(H.denominator[d][h])} store-days)`;
    });
  });
  for (let h = 0; h < 24; h += 3) text(s, 50 + h * 29, 18, `${String(h).padStart(2, "0")}:00`, { "font-size": 10 });
  const c = ob.censoring || {};
  const row = (k) => c[k]?.n_days ? `<tr><th scope="row">${esc(k.replace("_", "-"))}</th>${["M0", "M1", "M2"].map(m => `<td>${pct(c[k][m].relative_bias.value)}</td><td>${pct(c[k][m].wape.value)}</td>`).join("")}<td>${num(c[k].n_days)}</td></tr>` : "";
  view.insertAdjacentHTML("beforeend", `
  <div class="panel"><h3>When do shelves empty? <span class="prov">REAL · DERIVED</span></h3>${s.outerHTML}
  <div class="legend"><span class="ramp" aria-hidden="true"></span><span>lighter = rarely out of stock (0%)</span><span>darker = often (40% or more)</span></div>
  <p><small>Darker cells = larger share of store-product-days flagged out of stock in that hour. ${num(ob.n_series)} selected series (train split).</small></p></div>
  <div class="grid2">
    <div class="panel"><h3>Data quirks we report, not hide</h3><dl class="kv">
      <dt>Zero sales while fully available</dt><dd>${pct(ob.zero_sales_while_fully_available.value)} (${num(ob.zero_sales_while_fully_available.numerator)} / ${num(ob.zero_sales_while_fully_available.denominator)})</dd>
      <dt>Positive sales in flagged hours</dt><dd>${pct(ob.positive_sales_in_flagged_hours.value, 2)} (${num(ob.positive_sales_in_flagged_hours.numerator)} / ${num(ob.positive_sales_in_flagged_hours.denominator)})</dd>
      <dt>Revision</dt><dd><code>${esc(ob.revision)}</code></dd><dt>Licence</dt><dd>${esc(ob.licence)}</dd></dl></div>
    <div class="panel"><h3>Can we reconstruct hidden demand?</h3>
    <p><small>Artificial censoring of previously fully-available train days (truth known). Relative bias and WAPE are dimensionless. M0 = recorded sales, M1 = in-stock weekday mean, M2 = M2-v2 availability-weighted rescaling (W<sub>min</sub> 0.35).</small></p>
    <div class="table-wrap"><table><caption class="sr">Reconstruction error by censoring design and method</caption><thead><tr><th>Design</th><th>M0 bias</th><th>M0 WAPE</th><th>M1 bias</th><th>M1 WAPE</th><th>M2 bias</th><th>M2 WAPE</th><th>Days</th></tr></thead>
    <tbody>${row("random")}${row("demand_dependent")}</tbody></table></div>
    <p><small>Estimates are never below recorded sales. A profile-bootstrap range is a sensitivity range, not a calibrated interval.</small></p></div>
  </div>`);
}
