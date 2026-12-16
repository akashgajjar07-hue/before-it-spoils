// Shared helpers: data loading, escaping, formatting, SVG building, status badges (icon + text, never colour alone).
export const NS = "http://www.w3.org/2000/svg";
const cache = new Map();
export async function load(name) {
  if (!cache.has(name)) cache.set(name, fetch(`data/${name}`).then(r => { if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`); return r.json(); }));
  return cache.get(name);
}
export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const pct = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v)) ? "n/a" : `${(100 * v).toFixed(d)}%`;
export const num = (v, d = 0) => (v === null || v === undefined || Number.isNaN(v)) ? "n/a" : Number(v).toLocaleString("en-GB", { maximumFractionDigits: d, minimumFractionDigits: d });
export const aed = v => (v === null || v === undefined) ? "n/a" : `AED ${num(v, 0)}`;
export const ratio = r => r ? `${pct(r.value)} <span class="sr">(</span><small class="tabnum">${num(r.numerator, 0)} / ${num(r.denominator, 0)}</small><span class="sr">)</span>` : "n/a";
export function badge(kind, text) {
  const icon = { ok: "✓", warn: "▲", bad: "✕", info: "●" }[kind] || "●";
  return `<span class="badge ${kind}"><span aria-hidden="true">${icon}</span>${esc(text)}</span>`;
}
export function pendingPanel(title, reason) {
  return `<div class="pending" role="note"><h3>${esc(title)}</h3><p>${esc(reason)}</p><p><span class="prov">PENDING</span> No values are shown until they exist.</p></div>`;
}
export function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
export function svg(w, h, label) {
  const s = el("svg", { viewBox: `0 0 ${w} ${h}`, class: "chart", role: "img", "aria-label": label });
  return s;
}
// Remaining-life colour + pattern (colour is never the only cue: the label/pattern carries meaning too).
export function lifeStyle(life) {
  if (life <= 0) return { fill: "#A3271F", label: "expires today", pattern: "url(#p-hatch)" };
  if (life === 1) return { fill: "#8A5A00", label: "1 day left", pattern: "url(#p-dots)" };
  if (life <= 3) return { fill: "#4F6B00", label: `${life} days left`, pattern: null };
  return { fill: "#2E7D46", label: `${life} days left`, pattern: null };
}
export function defs(s) {
  const d = el("defs", {}, s);
  const h = el("pattern", { id: "p-hatch", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, d);
  el("rect", { width: 6, height: 6, fill: "#A3271F" }, h); el("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "#FAFBF5", "stroke-width": 2 }, h);
  const p = el("pattern", { id: "p-dots", width: 6, height: 6, patternUnits: "userSpaceOnUse" }, d);
  el("rect", { width: 6, height: 6, fill: "#8A5A00" }, p); el("circle", { cx: 3, cy: 3, r: 1.3, fill: "#FAFBF5" }, p);
  return d;
}
export function text(s, x, y, str, attrs = {}) { const t = el("text", { x, y, "font-family": "Plus Jakarta Sans, sans-serif", "font-size": 12, fill: "#1D2B24", ...attrs }, s); t.textContent = str; return t; }
export const SKU_LABEL = { strawberries_250g: "Strawberries 250 g", milk_1l: "Milk 1 L", bagged_salad_150g: "Bagged salad 150 g", yoghurt_500g: "Yoghurt 500 g", tomatoes_kg: "Tomatoes (kg)", daily_bread: "Daily bread" };
export const SKU_ART = { strawberries_250g: "strawberry", milk_1l: "milk", bagged_salad_150g: "salad", yoghurt_500g: "yoghurt", tomatoes_kg: "tomato", daily_bread: "bread" };
export const POLICY_LABEL = { P0: "P0 Competent baseline", P1: "P1 Demand-adjusted", P2a: "P2a Outdating-adjusted", P2b: "P2b Freshness-constrained", P3: "P3 Combined" };
export const REASON_LABEL = { NO_NEED: "No order needed", PACK_ROUND_UP: "Rounded up to a full case", MOQ_ROUND_UP: "Raised to the minimum order",
  WITHIN_CAP: "Within the freshness cap", WITHIN_CAP_TOLERANCE: "Just over the cap (under half a case)", ROUNDED_DOWN_BY_CAP: "Cut back to the freshness cap",
  CAP_OVERRIDE_FOR_AVAILABILITY: "Cap overridden to avoid an empty shelf", DEFERRED_BY_CAP: "Held back by the freshness cap" };
export const reasonText = code => REASON_LABEL[code] || code;
export const POLICY_SHAPE = { P0: "circle", P1: "square", P2a: "diamond", P2b: "triangle", P3: "star" };
export const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
export function marker(s, shape, x, y, r, attrs) {
  const pts = { diamond: [[0, -r], [r, 0], [0, r], [-r, 0]], triangle: [[0, -r], [r, r * .85], [-r, r * .85]],
    star: [...Array(10)].map((_, i) => { const a = Math.PI / 5 * i - Math.PI / 2, rr = i % 2 ? r * .45 : r; return [Math.cos(a) * rr, Math.sin(a) * rr]; }) };
  if (shape === "circle") return el("circle", { cx: x, cy: y, r, ...attrs }, s);
  if (shape === "square") return el("rect", { x: x - r * .85, y: y - r * .85, width: r * 1.7, height: r * 1.7, ...attrs }, s);
  return el("polygon", { points: pts[shape].map(([a, b]) => `${x + a},${y + b}`).join(" "), ...attrs }, s);
}
