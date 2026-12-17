// Before It Spoils · Fresh Market Editorial. Plain ES module, no dependencies.
// Every figure on the page is read from data/fresh.json and data/bread_trace.json (built by tools/build_fresh_data.py).
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const NS = "http://www.w3.org/2000/svg";
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

const NAMES = {
  daily_bread: "Bread", strawberries_250g: "Strawberries", bagged_salad_150g: "Bagged salad",
  milk_1l: "Milk", tomatoes_kg: "Tomatoes", yoghurt_500g: "Yoghurt",
};
const ORDER = ["daily_bread", "strawberries_250g", "bagged_salad_150g", "tomatoes_kg", "milk_1l", "yoghurt_500g"];
const POLICY = {
  P0: "Baseline", P1: "Demand-adjusted forecast", P2a: "Outdating-adjusted", P2b: "Freshness cap", P3: "Demand-adjusted plus freshness cap",
};
const pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const aed = (x) => `AED ${Math.round(x).toLocaleString("en-US")}`;
const int = (x) => Math.round(x).toLocaleString("en-US");
const signed = (x, d = 0, unit = "%") => `${x > 0 ? "+" : x < 0 ? "−" : "±"}${Math.abs(x).toFixed(d)}${unit}`;

function el(tag, attrs = {}, parent) {
  const svg = ["svg", "g", "path", "line", "circle", "rect", "text", "polygon", "title", "desc", "pattern", "defs", "tspan", "symbol", "use", "linearGradient", "radialGradient", "stop", "clipPath", "ellipse"].includes(tag);
  const e = svg ? document.createElementNS(NS, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v);
  }
  if (parent) parent.appendChild(e);
  return e;
}
const clear = (n) => { while (n.firstChild) n.removeChild(n.firstChild); };
function lifeRange(rsl) { const d = Object.keys(rsl).map(Number); return [Math.min(...d), Math.max(...d)]; }

// ---------- shared chart helpers ----------
function scale(d0, d1, r0, r1) { const k = (r1 - r0) / (d1 - d0 || 1); const f = (v) => r0 + (v - d0) * k; f.inv = (p) => d0 + (p - r0) / k; return f; }
function niceTicks(lo, hi, n = 5) {
  const span = hi - lo, step0 = span / n, mag = 10 ** Math.floor(Math.log10(step0));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n) || mag * 10;
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}
function marker(g, shape, x, y, r, cls) {
  if (shape === "circle") return el("circle", { cx: x, cy: y, r, ...cls }, g);
  if (shape === "square") return el("rect", { x: x - r, y: y - r, width: 2 * r, height: 2 * r, rx: 1.5, ...cls }, g);
  if (shape === "diamond") return el("polygon", { points: `${x},${y - r * 1.3} ${x + r * 1.3},${y} ${x},${y + r * 1.3} ${x - r * 1.3},${y}`, ...cls }, g);
  if (shape === "triangle") return el("polygon", { points: `${x},${y - r * 1.2} ${x + r * 1.1},${y + r * .8} ${x - r * 1.1},${y + r * .8}`, ...cls }, g);
  if (shape === "star") {
    const pts = []; for (let i = 0; i < 10; i++) { const a = Math.PI / 5 * i - Math.PI / 2, rr = i % 2 ? r * .45 : r; pts.push(`${x + rr * Math.cos(a)},${y + rr * Math.sin(a)}`); }
    return el("polygon", { points: pts.join(" "), ...cls }, g);
  }
}
function legendItem(parent, shape, label, style) {
  const s = el("span", {}, parent);
  const svg = el("svg", { width: 26, height: 14, viewBox: "0 0 26 14", "aria-hidden": "true" }, s);
  if (style.line) el("line", { x1: 1, y1: 7, x2: 25, y2: 7, stroke: style.stroke, "stroke-width": 2, "stroke-dasharray": style.dash || "" }, svg);
  if (shape) marker(svg, shape, 13, 7, style.r || 4.5, { fill: style.fill, stroke: style.stroke, "stroke-width": 2 });
  s.append(label);
}
const C = { forest: "#204B3D", clay: "#B85D45", clayText: "#9C4A34", amber: "#D99A45", amberText: "#8C5A12", charcoal: "#25312B", muted: "#5B655F", grid: "#E7E4DB", line: "#D9D6CC" };
const C_ = C;

function axes(svg, x, y, W, H, m, yFmt, xFmt, xTicks, yTicks) {
  const g = el("g", { class: "axis" }, svg);
  for (const t of yTicks) {
    el("line", { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), class: "gridline" }, g);
    el("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end", text: yFmt(t) }, g);
  }
  el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: C.line }, g);
  for (const t of xTicks) {
    el("line", { x1: x(t), x2: x(t), y1: H - m.b, y2: H - m.b + 5, stroke: C.line }, g);
    el("text", { x: x(t), y: H - m.b + 19, "text-anchor": "middle", text: xFmt(t) }, g);
  }
  return g;
}


// ---------- boot ----------
const [D, T, PHOTOS] = await Promise.all([
  fetch("data/fresh.json").then((r) => r.json()),
  fetch("data/bread_trace.json").then((r) => r.json()),
  fetch("img/photos.json").then((r) => (r.ok ? r.json() : [])).catch(() => []),
]);

const UNITS = {
  daily_bread: ["loaf", "loaves"], strawberries_250g: ["250 g punnet", "250 g punnets"], bagged_salad_150g: ["150 g bag", "150 g bags"],
  tomatoes_kg: ["kg", "kg"], milk_1l: ["1-litre bottle", "1-litre bottles"], yoghurt_500g: ["500 g pot", "500 g pots"],
};
const IMG = { daily_bread: "bread", strawberries_250g: "strawberries", bagged_salad_150g: "salad", tomatoes_kg: "tomatoes", milk_1l: "milk", yoghurt_500g: "yoghurt" };
const unit = (s, n) => (Math.round(n) === 1 ? UNITS[s][0] : UNITS[s][1]);
const aed2 = (x) => `${x < 0 ? "−" : ""}AED ${Math.abs(x).toFixed(2)}`;
const pad2 = (h) => String(h).padStart(2, "0");
function lifeText(s) { const [lo, hi] = lifeRange(D.skus[s].rsl_at_receipt_days); return lo === hi ? `${lo} day${lo > 1 ? "s" : ""}` : `${lo}–${hi} days`; }
function leadText(s) {
  const lt = D.skus[s].lead_time_days, ks = Object.keys(lt).map(Number).sort();
  if (ks.length === 1) return ks[0] === 1 ? "Next day" : `${ks[0]} days after ordering`;
  return `Next day, ${Math.round(lt[2] * 100)}% of deliveries take 2 days`;
}

// ---------- page chrome ----------
function chrome() {
  const head = $(".site-head"), nav = $("#nav"), tog = $(".nav-toggle");
  addEventListener("scroll", () => head.classList.toggle("scrolled", scrollY > 8), { passive: true });
  tog.addEventListener("click", () => { const open = nav.classList.toggle("open"); tog.setAttribute("aria-expanded", open); });
  $$("#nav a").forEach((a) => a.addEventListener("click", () => { nav.classList.remove("open"); tog.setAttribute("aria-expanded", "false"); }));
  addEventListener("keydown", (e) => { if (e.key === "Escape" && nav.classList.contains("open")) { nav.classList.remove("open"); tog.setAttribute("aria-expanded", "false"); tog.focus(); } });
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: .15 });
  addEventListener("beforeprint", () => { document.documentElement.classList.add("printing"); $$(".fade, .reveal, #filmstrip li, .product-grid").forEach((n) => n.classList.add("in")); });
  addEventListener("afterprint", () => document.documentElement.classList.remove("printing"));
  $$(".fade, .reveal").forEach((n) => (reduced ? n.classList.add("in") : io.observe(n)));
  const links = $$("#nav a[href^='#']"), secs = links.map((a) => $(a.getAttribute("href")));
  const so = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) links.forEach((a) => a.setAttribute("aria-current", a.getAttribute("href") === `#${e.target.id}` ? "true" : "false"));
  }), { rootMargin: "-45% 0px -50% 0px" });
  secs.forEach((s) => s && so.observe(s));
}

function photos() {
  // Licensed photographs can be listed in img/photos.json ({slot, file, alt, credit}); none are bundled yet.
  for (const p of PHOTOS) {
    const slot = $(`[data-photo="${p.slot}"]`); if (!slot) continue;
    slot.src = `img/${p.file}`; slot.alt = p.alt || "";
  }
}

// ---------- shared shelf art ----------
function shelfDefs(svg, id) {
  const defs = el("defs", {}, svg);
  const g = el("radialGradient", { id: `${id}-crust`, cx: ".38", cy: ".3", r: ".85" }, defs);
  [["0", "#EBBE84"], [".4", "#D39552"], ["1", "#8E5527"]].forEach(([o, c]) => el("stop", { offset: o, "stop-color": c }, g));
  const sym = el("symbol", { id: `${id}-loaf`, viewBox: "0 0 60 34", overflow: "visible" }, defs);
  el("path", { d: "M2 22C3 9 16 2 30 2s27 6 28 19c0 9-11 12-28 12S1 30 2 22z", fill: `url(#${id}-crust)` }, sym);
  el("path", { d: "M16 17c4-6 9-9 15-10M27 20c4-6 9-9 15-10", stroke: "#F1D7A8", "stroke-width": 3, fill: "none", "stroke-linecap": "round" }, sym);
  const pat = el("pattern", { id: `${id}-hatch`, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
  el("rect", { width: 6, height: 6, fill: "#F3DDD5", "fill-opacity": ".8" }, pat);
  el("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: C.clayText, "stroke-width": 2.6 }, pat);
  return defs;
}
function loaf(parent, id, x, y, w, h) {
  const g = el("g", { class: "loaf", transform: `translate(${x} ${y})` }, parent);
  el("use", { href: `#${id}-loaf`, width: w, height: h }, g);
  el("path", { class: "wx", d: `M${w * .03} ${h * .65}C${w * .05} ${h * .26} ${w * .27} ${h * .06} ${w * .5} ${h * .06}s${w * .45} ${h * .18} ${w * .47} ${h * .56}c0 ${h * .26} ${-w * .18} ${h * .35} ${-w * .47} ${h * .35}S${w * .02} ${h * .88} ${w * .03} ${h * .65}z`, fill: `url(#${id}-hatch)`, stroke: C.clayText, "stroke-width": 1.4 }, g);
  return g;
}
// light through the day: night → dawn → day → dusk → night
const SKY = [[0, "#2B3E4A"], [5, "#4A5A68"], [7, "#E9B77E"], [10, "#CFE0E6"], [16, "#D6E4E3"], [19, "#E7A25A"], [21, "#55525F"], [24, "#2B3E4A"]];
function mix(a, b, t) { const p = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)); const A = p(a), B = p(b); return `#${A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, "0")).join("")}`; }
function skyAt(h) { for (let i = 1; i < SKY.length; i++) if (h <= SKY[i][0]) { const [h0, c0] = SKY[i - 1], [h1, c1] = SKY[i]; return mix(c0, c1, (h - h0) / (h1 - h0)); } return SKY[0][1]; }

// ---------- A. hero: one simulated day, delivery to closing ----------
function hero() {
  const days = T.S1.days;
  const r = days.find((d) => d.day === 47) || days[0];
  const cum = [0]; r.hourly_sold.forEach((s, h) => cum.push(cum[h] + s));
  const N = r.received, svg = $("#hero-shelf"), id = "hs";
  [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
  shelfDefs(svg, id);
  const sky = el("rect", { x: 0, y: 0, width: 520, height: 40, class: "sky" }, svg);
  const sun = el("circle", { r: 9, cx: 30, cy: 30, class: "sun" }, svg);
  el("rect", { x: 0, y: 40, width: 520, height: 260, fill: "#E9DFCC" }, svg);
  const dim = el("rect", { x: 0, y: 0, width: 520, height: 300, fill: "#1B2A33", opacity: 0, class: "dim" }, svg);
  el("rect", { x: 26, y: 50, width: 468, height: 246, rx: 6, fill: "#CDBB9C" }, svg);
  const rows = Math.ceil(N / 10), boardY = (k) => 52 + (k + 1) * (240 / rows);
  for (let k = 0; k < rows; k++) el("rect", { x: 26, y: boardY(k) - 4, width: 468, height: 7, fill: "#A88C64" }, svg);
  const lw = 42, lh = Math.min(28, 240 / rows - 12), order = [];
  const loaves = [];
  for (let i = 0; i < N; i++) {
    const k = Math.floor(i / 10), c = i % 10;
    loaves.push(loaf(svg, id, 40 + c * 44.5, boardY(k) - 4 - lh, lw, lh));
  }
  for (let k = 0; k < rows; k++) for (let c = 9; c >= 0; c--) { const i = k * 10 + c; if (i < N) order.push(i); }
  const tag = el("g", { class: "close-tag", opacity: 0 }, svg);
  el("rect", { x: 150, y: 56, width: 220, height: 30, rx: 15, fill: "#FAFCF9", stroke: C.clayText, "stroke-width": 1.5 }, tag);
  const tagT = el("text", { x: 260, y: 76, "text-anchor": "middle", class: "close-text" }, tag);
  const slider = $("#hero-hour"), btn = $("#hero-play");
  let step = reduced ? 25 : 0, timer = null;
  function set(s) {
    step = s; slider.value = s;
    const sold = s === 0 ? 0 : cum[Math.min(s, 24)], left = N - sold, closing = s === 25, h = s === 0 ? 5.5 : Math.min(s, 24);
    order.forEach((i, k) => { loaves[i].classList.toggle("gone", k < sold); loaves[i].classList.toggle("waste", closing && k >= sold); });
    sky.setAttribute("fill", skyAt(h)); dim.setAttribute("opacity", closing ? .18 : Math.max(0, (Math.abs(h - 13) - 7) / 30));
    sun.setAttribute("cx", 20 + (h / 24) * 480); sun.setAttribute("cy", 34 - Math.sin(Math.PI * Math.max(0, Math.min(1, (h - 5) / 15))) * 24);
    sun.setAttribute("fill", h > 6 && h < 20 ? "#F2C27C" : "#F6E3C4");
    tag.setAttribute("opacity", closing ? 1 : 0); tagT.textContent = `${left} left · written off tonight`;
    const clock = s === 0 ? "Delivery · start of day" : closing ? "Closing count" : `${pad2(s)}:00`;
    $("#hero-clock").textContent = clock;
    slider.setAttribute("aria-valuetext", `${clock}: ${sold} of ${N} loaves sold, ${left} ${closing ? "left to throw away" : "on the shelf"}`);
    $("#hero-sold").textContent = sold;
    $("#hero-left").textContent = left;
    $("#hero-left-what").textContent = closing ? "loaves, thrown away tonight" : "loaves still on the shelf";
    $$("#hero-hours .hb").forEach((b, k) => b.classList.toggle("future", k >= Math.min(s, 24) && !closing && s !== 24));
    const ph = $("#hero-hours .playhead"); if (ph) { const W = +ph.dataset.w, m = 4, bw = (W - 8) / 24; ph.setAttribute("transform", `translate(${m + Math.min(s, 24) * bw} 0)`); ph.setAttribute("opacity", s === 0 || closing ? 0 : 1); }
  }
  function stop() { clearInterval(timer); timer = null; btn.classList.remove("on"); btn.setAttribute("aria-label", "Play the day"); }
  function play() {
    if (step >= 25) set(0);
    btn.classList.add("on"); btn.setAttribute("aria-label", "Pause");
    timer = setInterval(() => { if (step >= 25) return stop(); set(step + 1); }, 360);
  }
  btn.addEventListener("click", () => (timer ? stop() : play()));
  slider.addEventListener("input", () => { stop(); set(+slider.value); });
  function chart() {
    const sv = $("#hero-hours"); [...sv.children].forEach((c) => c.tagName !== "desc" && c.remove());
    const W = Math.round(Math.max(260, sv.parentElement.clientWidth || 480)), H = 90, m = { l: 4, r: 4, t: 6, b: 18 }, bw = (W - m.l - m.r) / 24;
    sv.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const max = Math.max(...r.hourly_demand, 1), y = scale(0, max, H - m.b, m.t);
    el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: C.line }, sv);
    r.hourly_demand.forEach((d, h) => {
      const s = r.hourly_sold[h], x = m.l + h * bw + 1, w = bw - 2;
      if (s > 0) el("rect", { x, y: y(s), width: w, height: H - m.b - y(s), rx: 2, fill: C.forest, class: "hb" }, sv);
      else el("rect", { x, y: H - m.b - 1, width: w, height: 1, fill: "none", class: "hb" }, sv);
    });
    [0, 6, 12, 18, 23].forEach((h) => el("text", { x: m.l + h * bw + bw / 2, y: H - 3, "text-anchor": "middle", text: `${pad2(h)}:00` }, sv));
    const ph = el("line", { class: "playhead", x1: 0, x2: 0, y1: m.t - 4, y2: H - m.b, stroke: C.amber, "stroke-width": 2.5, "data-w": W }, sv);
    $("#hero-hours-desc").textContent = `Bars show loaves sold in each hour of the model day; ${r.sold} of ${N} loaves sold and ${r.wasted} were left at closing. Demand was ${r.demand}, so none went unserved.`;
    set(step);
  }
  $("#hero-received").textContent = N;
  $("#hero-day-total").textContent = `${r.demand} wanted · ${r.sold} sold · ${r.lost} unserved`;
  $("#hero-shelf-desc").textContent = `A shelf of ${N} loaves, delivered at the start of the day. Move the time control to see loaves sell hour by hour; at closing ${r.wasted} are left and written off.`;
  chart();
  if (!reduced) {
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting && step === 0 && !timer) { setTimeout(play, 700); io.disconnect(); } }, { threshold: .5 });
    io.observe($("#hero-stage"));
  }
  return { chart };
}

// ---------- 60-second summary ----------
function summary() {
  const h = D.holdout.daily_bread.P0["0.95"], hl = D.recon.headline;
  $("#sum-bread-waste").textContent = pct(h.waste, 1);
  const others = ORDER.filter((s) => s !== "daily_bread").map((s) => D.holdout[s].P0["0.95"].waste);
  $("#sum-other-waste").textContent = `${pct(Math.max(...others), 1)} or less`;
  $("#sum-best-fill").textContent = pct(hl.best.fill, 0);
  $("#sum-gain").textContent = `${hl.gain_pct.toFixed(0)}%`;
  $("#sum-h90").textContent = `${hl.holdout90_vs_95_pct.toFixed(1)}%`;
  $("#sum-h90-fills").textContent = `${pct(hl.h90.fill)} and ${pct(hl.h95.fill)}`;
  const strip = $("#scale-strip");
  [["6", "fresh products"], ["3", "fictional Abu Dhabi stores"], ["5", "ordering rules"], ["91", "measured days per run, after a 42-day warm-up"], ["30", "runs per setting in the sweep"], ["100", "fresh runs in the held-out test"]]
    .forEach(([n, t]) => { const d = el("div", {}, strip); el("dt", { text: n }, d); el("dd", { text: t }, d); });
}

// ---------- B. life of fresh food ----------
function filmstrip() {
  const lead = ORDER.map((s) => [s, Object.keys(D.skus[s].lead_time_days).map(Number)]);
  const next = lead.filter(([, k]) => k.length === 1 && k[0] === 1).map(([s]) => NAMES[s].toLowerCase());
  const mixed = lead.filter(([, k]) => k.length > 1).map(([s]) => NAMES[s].toLowerCase());
  $("#film-delivery").textContent = `${next.join(" and ")[0].toUpperCase()}${next.join(" and ").slice(1)} arrive the next morning. ${((t) => t[0].toUpperCase() + t.slice(1))(mixed.join(", ").replace(/, ([^,]*)$/, " and $1"))} usually do too, but some deliveries take two days. Yoghurt is planned two days ahead.`;
  const items = $$("#filmstrip li");
  if (reduced) { items.forEach((li) => li.classList.add("in")); return; }
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { items.forEach((li, i) => setTimeout(() => li.classList.add("in"), i * 260)); io.disconnect(); } }), { threshold: .25 });
  io.observe($("#filmstrip"));
}
function recover() {
  const b = $("#ch-bread"), y = $("#ch-yog");
  const cell = (host, label, cls = "") => { const c = el("i", { class: cls }, host); if (label) c.dataset.l = label; return c; };
  cell(b, "Day 1", "sell"); const bin = el("span", { class: "bin" }, b); bin.innerHTML = `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" fill="none" stroke="currentColor" stroke-width="2"/></svg>Unsold loaves thrown away`;
  for (let d = 1; d <= 21; d++) cell(y, d === 1 ? "Day 1" : d === 14 ? "14" : d === 21 ? "21" : "", d > 14 ? "sell maybe" : "sell");
  $$(".chances i").forEach((c, k) => (c.style.transitionDelay = `${(k % 22) * 40}ms`));
}
function lifeRows() {
  const host = $("#life-rows"); clear(host);
  const rows = [...ORDER].sort((a, b) => lifeRange(D.skus[a].rsl_at_receipt_days)[0] - lifeRange(D.skus[b].rsl_at_receipt_days)[0]);
  rows.forEach((s, idx) => {
    const [lo, hi] = lifeRange(D.skus[s].rsl_at_receipt_days);
    const row = el("div", { class: "life-row" }, host);
    const nm = el("div", { class: "life-name" }, row);
    el("img", { src: `img/${IMG[s]}.svg`, alt: "", width: 48, height: 36 }, nm);
    const t = el("div", {}, nm); t.append(NAMES[s]); el("small", { text: `${lifeText(s)} on arrival` }, t);
    const days = el("div", { class: "life-days", role: "img", "aria-label": `${NAMES[s]}: ${lo === hi ? lo : `${lo} to ${hi}`} days of selling life on arrival` }, row);
    for (let d = 1; d <= hi; d++) { const i = el("i", { class: d > lo ? "maybe" : "" }, days); i.style.transitionDelay = `${idx * 60 + d * 18}ms`; }
    el("div", { class: "life-lead", text: leadText(s) }, row);
  });
}

// ---------- C. tomorrow's order ----------
function orderGame() {
  const P = D.skus.daily_bread, price = P.price_aed, cost = P.cost_aed, disp = D.disposal_aed, pack = P.case_pack, QMAX = 200;
  const st = { store: "S1", block: 0, i: 0, q: 0, log: [], phase: 0, timer: null };
  const measured = (s) => T[s].days.filter((r) => r.day >= 43);
  const BLOCKS = Math.floor(measured("S1").length / 7);
  const receiptOf = (q, demand, hourly) => {
    let stock = q; const soldH = hourly.map((d) => { const s = Math.min(stock, d); stock -= s; return s; });
    const sold = soldH.reduce((a, b) => a + b, 0), left = q - sold, lost = demand - sold;
    const rev = sold * price, buy = q * cost, dis = left * disp;
    return { q, demand, sold, left, lost, rev, buy, dis, p: rev - buy - dis, soldH };
  };
  const key = (s) => `bis-played-${s}`;
  const played = (s) => { try { return JSON.parse(sessionStorage.getItem(key(s)) || "[]"); } catch { return []; } };
  const markPlayed = () => { try { const p = played(st.store); if (!p.includes(st.block)) { p.push(st.block); sessionStorage.setItem(key(st.store), JSON.stringify(p)); } } catch { /* storage off */ } };
  let note = "";
  function newWeek() {
    clearInterval(st.timer);
    const seen = played(st.store);
    let pool = [...Array(BLOCKS).keys()].filter((b) => !seen.includes(b));
    note = "";
    if (!pool.length) { try { sessionStorage.removeItem(key(st.store)); } catch { /* */ } pool = [...Array(BLOCKS).keys()]; note = `You have played all ${BLOCKS} weeks this store has, so weeks may now repeat.`; }
    st.block = pool[Math.floor(Math.random() * pool.length)];
    st.week = measured(st.store).slice(st.block * 7, st.block * 7 + 7); st.i = 0; st.log = []; evening(true);
  }
  function replayWeek() { clearInterval(st.timer); clearTimeout(st.timer); note = "Same week again: the same shoppers arrive in the same order."; st.i = 0; st.log = []; evening(true); }
  const today = () => st.week[st.i];
  function phase(p) { st.phase = p; $$("#phases li").forEach((li) => { const k = +li.dataset.p; li.classList.toggle("now", k === p); li.classList.toggle("done", k < p); li.setAttribute("aria-current", k === p ? "step" : "false"); }); $("#game-stage").dataset.phase = p; }
  function setQ(q) {
    st.q = Math.max(0, Math.min(QMAX, q)); $("#q-out").textContent = st.q;
    $("#q-minus").disabled = st.q <= 0; $("#q-plus").disabled = st.q >= QMAX;
    const f = today().forecast;
    $("#q-hint").textContent = st.q === 0 ? "With nothing ordered, the shelf stays empty all day." : st.q >= 2.5 * f ? `That is about ${(st.q / f).toFixed(1)} times the forecast.` : "";
    drawShelf(st.q, 0, false);
  }
  function evening(resetQ) {
    const r = today(); phase(0);
    $("#game-day-label").textContent = `Evening ${st.i + 1} of 7`;
    const days = $("#game-days"); clear(days);
    for (let k = 0; k < 7; k++) el("span", { class: k < st.log.length ? "done" : k === st.i ? "now" : "" }, days);
    $("#game-forecast").innerHTML = `Forecast for tomorrow: <b>${Math.round(r.forecast)} loaves</b>, give or take about ${Math.round(r.sigma)}.${note ? `<br><span class="small muted">${note}</span>` : ""}`;
    $("#decide").hidden = false; $("#receipt").hidden = true; $("#game-vs").hidden = true;
    $("#game-go").hidden = false; $("#game-next").hidden = true; $("#game-skip").hidden = true; $("#game-replay").hidden = st.log.length < 7;
    [$("#q-minus"), $("#q-plus"), $("#q-forecast"), $("#q-zero")].forEach((b) => (b.disabled = false));
    if (resetQ) setQ(Math.round(r.forecast / pack) * pack); else setQ(st.q);
    $("#live-clock").textContent = "Tonight: choose the order"; $("#live-counts").textContent = "";
    tally();
  }
  // shelf drawing for the game
  let loaves = [], removeOrder = [];
  function drawShelf(n, soldSoFar, closing, arriving = false) {
    const svg = $("#game-shelf"), id = "gs";
    [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
    shelfDefs(svg, id);
    el("rect", { x: 0, y: 0, width: 420, height: 250, fill: "#E9DFCC" }, svg);
    el("rect", { x: 12, y: 12, width: 396, height: 226, rx: 6, fill: "#CDBB9C" }, svg);
    loaves = []; removeOrder = [];
    if (n === 0) {
      el("rect", { x: 12, y: 224, width: 396, height: 7, fill: "#A88C64" }, svg);
      el("text", { x: 210, y: 128, "text-anchor": "middle", class: "empty-t", text: "Empty shelf" }, svg);
    } else {
      const rows = Math.ceil(n / 10), rh = 220 / Math.max(rows, 3), lh = Math.min(30, rh - 6), lw = Math.min(36, lh * 1.75);
      for (let k = 0; k < rows; k++) el("rect", { x: 12, y: 16 + (k + 1) * rh - 3, width: 396, height: 5, fill: "#A88C64" }, svg);
      for (let i = 0; i < n; i++) {
        const k = Math.floor(i / 10), c = i % 10;
        const g = loaf(svg, id, 22 + c * 38.5 + (36 - lw) / 2, 16 + (k + 1) * rh - 3 - lh, lw, lh);
        if (arriving) { g.classList.add("arrive"); g.style.animationDelay = `${(rows - 1 - k) * 90 + c * 18}ms`; }
        loaves.push(g);
      }
      for (let k = 0; k < rows; k++) for (let c = 9; c >= 0; c--) { const i = k * 10 + c; if (i < n) removeOrder.push(i); }
    }
    const t = el("g", { class: "close-tag", opacity: 0 }, svg);
    el("rect", { x: 110, y: 18, width: 200, height: 28, rx: 14, fill: "#FAFCF9", stroke: C.clayText, "stroke-width": 1.5 }, t);
    el("text", { x: 210, y: 37, "text-anchor": "middle", class: "close-text" }, t);
    updateShelf(soldSoFar, closing);
  }
  function updateShelf(sold, closing) {
    removeOrder.forEach((i, k) => { loaves[i].classList.toggle("gone", k < sold); loaves[i].classList.toggle("waste", closing && k >= sold); });
    const t = $("#game-shelf .close-tag"); if (!t) return;
    const left = loaves.length - sold;
    t.setAttribute("opacity", closing ? 1 : 0);
    t.querySelector("text").textContent = left > 0 ? `${left} left · written off` : "Shelf empty at closing";
  }
  function play() {
    const r = today(), res = receiptOf(st.q, r.demand, r.hourly_demand), rule = receiptOf(r.received, r.demand, r.hourly_demand);
    markPlayed();
    $("#decide").hidden = true; $("#game-go").hidden = true; $("#game-skip").hidden = reduced;
    [$("#q-minus"), $("#q-plus"), $("#q-forecast"), $("#q-zero")].forEach((b) => (b.disabled = true));
    const finish = () => closeDay(r, res, rule);
    if (reduced) return finish();
    phase(1); drawShelf(st.q, 0, false, true);
    $("#live-clock").textContent = "Morning: the delivery arrives"; $("#live-counts").textContent = `${st.q} loaves on the shelf`;
    let h = -1, sold = 0, lost = 0;
    clearInterval(st.timer);
    st.timer = setTimeout(() => {
      phase(2);
      st.timer = setInterval(() => {
        h++; if (h >= 24) { clearInterval(st.timer); return finish(); }
        sold += res.soldH[h]; lost += r.hourly_demand[h] - res.soldH[h];
        updateShelf(sold, false);
        $("#live-clock").textContent = `During the day · ${pad2(h + 1)}:00`;
        $("#live-counts").innerHTML = `<span>${sold} sold</span><span>${st.q - sold} on the shelf</span><span class="${lost ? "unserved" : ""}">${lost} unserved</span>`;
      }, 230);
    }, 1300);
    $("#game-skip").onclick = () => { clearInterval(st.timer); clearTimeout(st.timer); finish(); };
  }
  function closeDay(r, res, rule) {
    phase(3); $("#game-skip").hidden = true;
    if (!$("#game-shelf .loaf") || loaves.length !== st.q) drawShelf(st.q, res.sold, true); else updateShelf(res.sold, true);
    $("#live-clock").textContent = "Closing: the count";
    $("#live-counts").innerHTML = `<span>${res.sold} sold</span><span class="${res.left ? "wasted" : ""}">${res.left} thrown away</span><span class="${res.lost ? "unserved" : ""}">${res.lost} unserved</span>`;
    st.log.push({ day: st.i + 1, you: res, rule });
    receipt(res, rule);
    const done = st.log.length === 7;
    $("#game-next").hidden = done; $("#game-replay").hidden = !done;
    if (done) weekEnd();
    tally();
    (done ? $("#game-new") : $("#game-next")).focus({ preventScroll: true });
  }
  function receipt(a, b) {
    const R = $("#receipt"); R.hidden = false;
    const row = (k, x, y, cls = "") => `<tr class="${cls}"><th scope="row">${k}</th><td>${x}</td><td>${y}</td></tr>`;
    R.innerHTML = `<div class="rc-head"><span>Day ${st.log.length} receipt</span><span>Bread · ${$(`#store-seg [aria-pressed="true"]`).textContent}</span></div>
      <table><thead><tr><th></th><th scope="col">You</th><th scope="col">Store rule</th></tr></thead><tbody>
      ${row("Ordered", a.q, b.q)}${row("Wanted by shoppers", a.demand, b.demand)}${row("Sold", a.sold, b.sold)}
      ${row("Unserved demand", a.lost, b.lost)}${row("Left over, thrown away", a.left, b.left)}
      ${row("Sales", aed2(a.rev), aed2(b.rev), "money")}${row("Bread bought", aed2(-a.buy), aed2(-b.buy), "money")}${row("Disposal", aed2(-a.dis), aed2(-b.dis), "money")}
      ${row("Profit", aed2(a.p), aed2(b.p), "total")}</tbody></table>`;
  }
  function weekEnd() {
    const sum = (k, w) => st.log.reduce((s, x) => s + x[w][k], 0);
    const Y = { q: sum("q", "you"), sold: sum("sold", "you"), left: sum("left", "you"), lost: sum("lost", "you"), p: sum("p", "you"), d: sum("demand", "you") };
    const M = { q: sum("q", "rule"), sold: sum("sold", "rule"), left: sum("left", "rule"), lost: sum("lost", "rule"), p: sum("p", "rule") };
    const ds = Y.sold - M.sold, dl = Y.left - M.left, diff = Y.p - M.p;
    const vs = $("#game-vs"); vs.hidden = false;
    vs.innerHTML = `<h4>Week complete</h4>
      <p>${diff >= 0 ? `You made <b>${aed2(diff)}</b> more profit than the store's rule.` : `The store's rule made <b>${aed2(-diff)}</b> more profit than you.`} You ordered ${Y.q} loaves in total; the rule ordered ${M.q}.</p>
      <ul class="why-list">
        <li><b>${ds === 0 ? "Same sales" : `${Math.abs(ds)} ${ds > 0 ? "more" : "fewer"} loaves sold`}</b> · each sale earns AED ${(price - cost).toFixed(2)} above its cost: ${aed2((price - cost) * ds)}</li>
        <li><b>${dl === 0 ? "Same leftovers" : `${Math.abs(dl)} ${dl > 0 ? "more" : "fewer"} loaves thrown away`}</b> · each costs AED ${(cost + disp).toFixed(2)} with disposal: ${aed2(-(cost + disp) * dl)}</li>
      </ul>
      <p class="small">You met ${pct(Y.d ? Y.sold / Y.d : 0, 0)} of demand and threw away ${pct(Y.q ? Y.left / Y.q : 0, 0)} of your bread; the rule met ${pct(Y.d ? M.sold / Y.d : 0, 0)} and threw away ${pct(M.q ? M.left / M.q : 0, 0)}. The rule carries extra loaves to reach its 95% target, and on bread those extra loaves often end in the bin. One week is a small sample: <a href="#sweet">see the trade-off across 30 runs</a>.</p>`;
  }
  function tally() {
    const L = st.log, body = $("#week-body"); clear(body); $("#week-empty").hidden = L.length > 0;
    const ids = ["#t-fill", "#t-waste", "#t-profit", "#m-fill", "#m-waste", "#m-profit"];
    if (!L.length) { ids.forEach((id) => ($(id).textContent = "–")); return; }
    const agg = (w) => { const s = (k) => L.reduce((a, x) => a + x[w][k], 0); return { fill: s("demand") ? s("sold") / s("demand") : 0, waste: s("q") ? s("left") / s("q") : 0, p: s("p") }; };
    const y = agg("you"), m = agg("rule");
    $("#t-fill").textContent = pct(y.fill, 0); $("#t-waste").textContent = pct(y.waste, 0); $("#t-profit").textContent = aed(y.p);
    $("#m-fill").textContent = pct(m.fill, 0); $("#m-waste").textContent = pct(m.waste, 0); $("#m-profit").textContent = aed(m.p);
    L.forEach((x) => { const tr = el("tr", {}, body); [x.day, x.you.q, x.you.demand, x.you.sold, x.you.lost, x.you.left, aed(x.you.p)].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr)); });
  }
  $("#q-minus").addEventListener("click", () => setQ(st.q - pack));
  $("#q-plus").addEventListener("click", () => setQ(st.q + pack));
  $("#q-forecast").addEventListener("click", () => setQ(Math.round(today().forecast / pack) * pack));
  $("#q-zero").addEventListener("click", () => setQ(0));
  $("#game-go").addEventListener("click", play);
  $("#game-next").addEventListener("click", () => { st.i++; note = ""; evening(true); $("#q-plus").focus({ preventScroll: true }); });
  $("#game-new").addEventListener("click", () => newWeek());
  $("#game-replay").addEventListener("click", () => { replayWeek(); $("#q-plus").focus({ preventScroll: true }); });
  $$("#store-seg button").forEach((b) => b.addEventListener("click", () => {
    $$("#store-seg button").forEach((x) => x.setAttribute("aria-pressed", x === b)); st.store = b.dataset.store; newWeek();
  }));
  newWeek();
  return { st, receiptOf };
}

// ---------- C2. six products at 95% ----------
function products() {
  const host = $("#product-grid"); clear(host);
  const maxW = .3;
  ORDER.forEach((s) => {
    const h = D.holdout[s].P0["0.95"], card = el("article", { class: `product${s === "daily_bread" ? " lead" : ""}` }, host);
    const fig = el("div", { class: "p-img" }, card);
    el("img", { src: `img/${IMG[s]}.svg`, alt: "", width: 480, height: 360, loading: "lazy" }, fig);
    el("span", { class: "p-badge", text: "Illustration" }, fig);
    if (s === "daily_bread") el("span", { class: "p-flag", text: "Principal finding" }, fig);
    const body = el("div", { class: "p-body" }, card);
    el("h3", { text: NAMES[s] }, body);
    el("p", { class: "p-unit", text: `Sold in ${UNITS[s][1]}` }, body);
    const facts = el("dl", { class: "p-facts" }, body);
    [["Life on arrival", lifeText(s)], ["Delivery", leadText(s)], ["Demand met", pct(h.fill, 1)]].forEach(([k, v]) => { const d = el("div", {}, facts); el("dt", { text: k }, d); el("dd", { text: v }, d); });
    const w = el("div", { class: "p-waste" }, body);
    const lab = el("div", { class: "pw-lab" }, w); el("span", { text: "Thrown away" }, lab); el("b", { text: h.waste === 0 ? "0%" : h.waste < .0005 ? "≈0%" : pct(h.waste, 1) }, lab);
    const tr = el("div", { class: "pw-track", role: "img", "aria-label": `${NAMES[s]}: ${pct(h.waste, 1)} of stock received was thrown away, on a scale from 0 to 30 percent` }, w);
    const bar = el("span", { class: `pw-bar${h.waste > .05 ? " hi" : ""}` }, tr); bar.style.setProperty("--w", `${Math.max(h.waste / maxW * 100, h.waste > 0 ? 1.2 : 0)}%`);
    el("small", { class: "pw-den", text: `${h.waste > 0 && h.wasted_units < 1 ? "Under 1" : int(h.wasted_units)} of ${int(h.supplied_units)} ${UNITS[s][1]} received, average run` }, w);
    const b = el("button", { type: "button", class: "chip-btn", text: "Explore on the curve" }, body);
    b.addEventListener("click", () => { sweet.select(s); $("#sweet").scrollIntoView({ behavior: reduced ? "auto" : "smooth" }); });
  });
  const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { host.classList.add("in"); io.disconnect(); } }, { threshold: .2 });
  reduced ? host.classList.add("in") : io.observe(host);
}

// ---------- D. sweet spot ----------
function sweetSpot() {
  const st = { sku: "daily_bread", pol: "P0", idx: null };
  const chips = $("#sku-chips");
  ORDER.forEach((s) => {
    const b = el("button", { type: "button", class: "chip", "aria-pressed": s === st.sku, "data-sku": s }, chips);
    b.append(NAMES[s]); el("small", { text: lifeText(s) }, b);
    b.addEventListener("click", () => select(s));
  });
  function select(s) { st.sku = s; st.idx = null; $$(".chip", chips).forEach((c) => c.setAttribute("aria-pressed", c.dataset.sku === s)); draw(); }
  $("#policy-select").addEventListener("change", (e) => { st.pol = e.target.value; st.idx = null; draw(); });
  const slider = $("#sweet-slider");
  slider.addEventListener("input", () => { st.idx = +slider.value; draw(false); });
  const lg = $("#sweet-legend");
  legendItem(lg, "circle", "Setting shown · 30-run sweep", { fill: "#fff", stroke: C.forest, line: true });
  legendItem(lg, "star", "Highest profit shown", { fill: C.amber, stroke: C.charcoal, r: 6 });
  legendItem(lg, "square", "Held-out test · separate 100 runs", { fill: "#fff", stroke: C.charcoal });
  legendItem(lg, "circle", "Your selection", { fill: C.amber, stroke: C.forest, r: 5.5 });

  const curve = () => [...D.curves[st.sku][st.pol]].sort((a, b) => a.fill - b.fill);
  const holds = () => Object.values(D.holdout[st.sku][st.pol]).sort((a, b) => a.target - b.target);

  function chart(svgSel, tipSel, key, opts) {
    const svg = $(svgSel), host = svg.parentElement, W = Math.max(280, host.clientWidth), small = W < 520;
    const H = opts.height(small), m = { l: small ? 50 : 64, r: 16, t: 18, b: 34 };
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
    [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
    const pts = curve(), hs = holds(), all = [...pts, ...hs];
    const xlo = Math.min(...all.map((p) => p.fill)), xhi = Math.max(...all.map((p) => p.fill));
    const xpad = (xhi - xlo) * .06 || .01, x = scale(xlo - xpad, Math.min(1, xhi + xpad), m.l, W - m.r);
    let ylo = Math.min(...all.map((p) => p[key])), yhi = Math.max(...all.map((p) => p[key]));
    if (key === "waste") { ylo = 0; yhi = Math.max(yhi, .02) * 1.12; } else { const pad = (yhi - ylo) * .12 || Math.abs(yhi) * .05 || 1; ylo -= pad; yhi += pad; }
    const y = scale(ylo, yhi, H - m.b, m.t);
    const xt = niceTicks(xlo - xpad, Math.min(1, xhi + xpad), small ? 4 : 6).filter((t) => t >= xlo - xpad && t <= Math.min(1, xhi + xpad));
    axes(svg, x, y, W, H, m, opts.yFmt, (t) => pct(t, 0), xt, niceTicks(ylo, yhi, 6));
    if (ylo < 0 && yhi > 0) el("line", { x1: m.l, x2: W - m.r, y1: y(0), y2: y(0), stroke: C.muted, "stroke-dasharray": "3 3" }, svg);
    el("text", { x: W - m.r, y: H - 2, "text-anchor": "end", text: "Share of demand met →" }, svg);
    const sel = pts[st.idx];
    if (sel) el("line", { x1: x(sel.fill), x2: x(sel.fill), y1: m.t - 6, y2: H - m.b, stroke: C.amber, "stroke-width": 2, "stroke-dasharray": "4 4" }, svg);
    const path = el("path", { d: pts.map((p, i) => `${i ? "L" : "M"}${x(p.fill)},${y(p[key])}`).join(""), fill: "none", stroke: opts.stroke, "stroke-width": 2, "stroke-linejoin": "round", class: "draw" }, svg);
    const g = el("g", {}, svg);
    pts.forEach((p) => marker(g, opts.shape, x(p.fill), y(p[key]), 4, { fill: "#fff", stroke: opts.stroke, "stroke-width": 2 }));
    if (key === "profit") {
      const b = bestPoint(pts), bx = x(b.fill), by = y(b.profit);
      marker(g, "star", bx, by, 9, { fill: C.amber, stroke: C.charcoal, "stroke-width": 1.5 });
      const right = bx < W * .6;
      el("text", { x: bx + (right ? 14 : -14), y: by - 10, "text-anchor": right ? "start" : "end", class: "lbl halo", text: b === pts[0] ? "Highest profit shown · lowest setting" : "Highest profit shown" }, svg);
    }
    hs.forEach((h) => marker(g, "square", x(h.fill), y(h[key]), 5, { fill: "#fff", stroke: C.charcoal, "stroke-width": 2 }));
    const h95 = hs.find((h) => h.target === .95);
    if (h95 && opts.labelHoldout) {
      const same = hs.every((h) => Math.abs(h.fill - h95.fill) < 1e-6);
      const hx = x(h95.fill), hy = y(h95[key]), left = hx > W * .55, ly = H - m.b - 8;
      if (ly - hy > 26) el("line", { x1: hx, x2: hx, y1: hy + 8, y2: ly - 13, stroke: C.charcoal, "stroke-width": 1, "stroke-dasharray": "1 3" }, svg);
      el("text", { x: hx + (left ? -6 : 6), y: ly, "text-anchor": left ? "end" : "start", class: "lbl halo", text: same ? "Held-out: all three targets land here" : "Held-out, aiming for 95%" }, svg);
    }
    if (sel) marker(g, opts.shape, x(sel.fill), y(sel[key]), 7, { fill: C.amber, stroke: C.forest, "stroke-width": 2.5 });
    const tip = $(tipSel), u = UNITS[st.sku][1];
    const hit = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" }, svg);
    const near = (ev) => { const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * (W / r.width); let k = 0; pts.forEach((p, i) => { if (Math.abs(x(p.fill) - px) < Math.abs(x(pts[k].fill) - px)) k = i; }); return k; };
    hit.addEventListener("pointermove", (ev) => {
      const k = near(ev), p = pts[k], r = svg.getBoundingClientRect();
      tip.innerHTML = `${pct(p.fill)} of demand met<br>${pct(p.waste)} thrown away · ${int(p.lost_units)} ${u} unserved<br>${aed(p.profit)} profit`;
      tip.style.left = `${(x(p.fill) / W) * r.width}px`; tip.style.top = `${(y(p[key]) / H) * r.height}px`; tip.classList.add("on");
    });
    hit.addEventListener("pointerleave", () => tip.classList.remove("on"));
    hit.addEventListener("click", (ev) => { st.idx = near(ev); draw(false); });
    $(`${svgSel}-desc`).textContent = opts.desc(pts, hs);
  }

  function tiles(p) {
    const host = $("#tiles"); clear(host);
    const u = UNITS[st.sku][1];
    [["Demand met", pct(p.fill), `${int(p.sold_units)} of ${int(p.demand_units)} ${u} wanted`, "met"],
     ["Thrown away", pct(p.waste), `${int(p.wasted_units)} ${u} of ${int(p.supplied_units)} received`, "waste"],
     ["Unserved demand", int(p.lost_units), `${u} people wanted but could not buy`, "lost"],
     ["Profit", aed(p.profit), "3 stores, 91 days, mean per run", "profit"]]
      .forEach(([k, v, s, c]) => { const t = el("div", { class: `tile ${c}` }, host); el("span", { class: "t-k", text: k }, t); el("b", { text: v }, t); el("small", { text: s }, t); });
  }
  const kAed = (v) => `${v < 0 ? "−" : ""}${(Math.abs(v) / 1000).toFixed(1)}k`;
  function compare(p, pts) {
    const t = $("#cmp-table"); clear(t);
    const ref = D.cal_ref95[st.sku][st.pol], best = bestPoint(pts), top = pts.reduce((a, b) => (b.alpha > a.alpha ? b : a));
    const un = D.unattainable.some((u) => u.sku === st.sku && u.policy === st.pol);
    const hd = el("tr", {}, el("thead", {}, t));
    ["", "Met", "Waste", "Unserved", "Profit", "vs 95%"].forEach((h) => el("th", { scope: "col", text: h }, hd));
    const tb = el("tbody", {}, t);
    const rows = [["Your pick", p, "sel"], [un ? `Stores' 95% (reaches only ${pct(ref.fill, 0)})` : "Stores' 95%", ref, "ref"], ["Top profit", best, ""], ["Top setting", top, ""]];
    rows.forEach(([lab, r, cls]) => {
      const tr = el("tr", { class: cls }, tb);
      el("th", { scope: "row", text: lab }, tr);
      [pct(r.fill), pct(r.waste), int(r.lost_units), kAed(r.profit), r === ref ? "ref." : signed((r.profit / ref.profit - 1) * 100)].forEach((v) => el("td", { text: v }, tr));
    });
    ($("#cmp-note").textContent = `Same 30 runs for every row (calibration runs 1–30), ${POLICY[st.pol]}, version 1. Met = share of demand met; waste = share of stock delivered thrown away; unserved in ${UNITS[st.sku][1]}; profit in thousands of AED per 91 days, 3 stores. "Stores' 95%" is each store's own setting tuned to meet 95%; "top profit" and "top setting" are the highest-profit and the most generous points tested.`);
  }

  function draw(rebuildTable = true) {
    const pts = curve(), hs = holds();
    if (st.idx == null || st.idx >= pts.length) { let k = 0; pts.forEach((p, i) => { if (Math.abs(p.fill - .95) < Math.abs(pts[k].fill - .95)) k = i; }); st.idx = k; }
    slider.max = pts.length - 1; slider.value = st.idx;
    const p = pts[st.idx], b = bestPoint(pts), nm = NAMES[st.sku];
    slider.setAttribute("aria-valuetext", `${pct(p.fill)} of demand met, ${pct(p.waste)} thrown away, ${aed(p.profit)} profit`);
    $("#slider-value").textContent = `${pct(p.fill)} of demand met`;
    chart("#chart-profit", "#tip-profit", "profit", {
      height: (s) => (s ? 230 : 270), stroke: C.forest, shape: "circle", labelHoldout: true, yFmt: (t) => (Math.abs(t) >= 1000 ? `${(t / 1000).toFixed(t % 1000 ? 1 : 0)}k` : `${t}`),
      desc: (pts) => `${nm}, ${POLICY[st.pol]}: profit at the ${pts.length} settings shown, from ${pct(pts[0].fill)} to ${pct(pts.at(-1).fill)} of demand met. Highest profit shown ${aed(b.profit)} at ${pct(b.fill)} met.`,
    });
    chart("#chart-waste", "#tip-waste", "waste", {
      height: (s) => (s ? 160 : 180), stroke: C.clay, shape: "triangle", labelHoldout: false, yFmt: (t) => pct(t, t < .1 && t > 0 ? 1 : 0),
      desc: (pts) => `${nm}: share of stock thrown away goes from ${pct(pts[0].waste)} to ${pct(pts.at(-1).waste)} as more demand is met.`,
    });
    $("#ro-title").textContent = `${nm} · ${POLICY[st.pol]}`;
    $("#ro-sub").textContent = `Setting ${st.idx + 1} of ${pts.length} shown · safety setting ${p.alpha.toFixed(3)}`;
    tiles(p); compare(p, pts);
    $("#ro-verdict").innerHTML = verdict(pts, hs, b);
    if (rebuildTable) table(pts);
    $$("#sweet-table tbody tr").forEach((tr, i) => tr.classList.toggle("sel", i === st.idx));
  }
  function verdict(pts, hs, b) {
    const nm = NAMES[st.sku];
    if (D.unattainable.some((u) => u.sku === st.sku && u.policy === st.pol)) return `<b>This rule cannot reach the targets on ${nm.toLowerCase()}.</b> At its most generous tested setting it met about ${pct(pts.at(-1).fill, 0)} of demand, which is why the planned comparison was inconclusive.`;
    if (b === pts[0]) return `<b>For ${nm.toLowerCase()}, profit was highest at the lowest setting tested (${pct(b.fill, 0)} of demand met).</b> That is the edge of the test, not a proven best target, and it ignores what unserved demand costs a store.${st.sku === "daily_bread" && st.pol === "P0" ? " A December check of lower settings found profit roughly flat below this point, with no clear peak." : ""}`;
    if (b.fill >= .97) return `<b>For ${nm.toLowerCase()}, profit keeps rising as more demand is met.</b> With several days of life, little is thrown away, so a high target pays inside this model.`;
    return `<b>For ${nm.toLowerCase()}, profit is close to flat around a 95% target.</b> The highest profit shown is at ${pct(b.fill, 0)} of demand met.`;
  }
  function table(pts) {
    const t = $("#sweet-table"); clear(t);
    const hd = el("tr", {}, el("thead", {}, t));
    ["Demand met", "Thrown away", `Thrown away (${UNITS[st.sku][1]})`, `Unserved (${UNITS[st.sku][1]})`, "Profit (AED)", "Safety setting"].forEach((h) => el("th", { scope: "col", text: h }, hd));
    const tb = el("tbody", {}, t);
    pts.forEach((p) => { const tr = el("tr", {}, tb); [pct(p.fill), pct(p.waste), int(p.wasted_units), int(p.lost_units), int(p.profit), p.alpha.toFixed(3)].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr)); });
    t.prepend(el("caption", { class: "sr", text: `${NAMES[st.sku]}, ${POLICY[st.pol]}: every setting shown, version 1 model, 3 stores, calibration runs 1–30` }));
  }
  draw();
  return { draw, select };
}
function bestPoint(curve) { return curve.reduce((b, p) => (p.profit > b.profit ? p : b)); }

// ---------- C3. six products: where profit was highest among tested settings ----------
function sixProducts() {
  const P = D.products, svg = $("#chart-six"), host = svg.parentElement, W = Math.max(300, host.clientWidth), small = W < 560;
  const rowH = 46, m = { l: small ? 104 : 150, r: small ? 16 : 40, t: 34, b: 46 }, H = m.t + m.b + rowH * ORDER.length;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
  [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
  const x0 = .75, x1 = 1, x = scale(x0, x1, m.l, W - m.r);
  axes(svg, x, () => 0, W, H, m, () => "", (t) => pct(t, 0), [.75, .8, .85, .9, .95, 1], []);
  el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle", class: "ax-title", text: small ? "Demand met at the best setting shown" : "Share of demand met at the highest-profit setting shown" }, svg);
  el("line", { x1: x(.95), x2: x(.95), y1: m.t - 14, y2: H - m.b, stroke: C.charcoal, "stroke-dasharray": "5 4", "stroke-width": 1.5 }, svg);
  el("text", { x: x(.95), y: m.t - 18, "text-anchor": "middle", class: "lbl halo", text: "95% target" }, svg);
  const lg = $("#six-legend"); clear(lg);
  legendItem(lg, "circle", "Best point inside the tested range", { fill: C.forest, stroke: C.forest });
  legendItem(lg, "diamond", "Best point at the edge of the tested range", { fill: "#fff", stroke: C.clay });
  ORDER.forEach((s, i) => {
    const p = P[s], cy = m.t + rowH * i + rowH / 2, edge = p.best_position !== "inside tested range", px = x(p.best.fill);
    el("line", { x1: m.l, x2: W - m.r, y1: cy, y2: cy, class: "gridline" }, svg);
    el("text", { x: m.l - 10, y: cy + 4, "text-anchor": "end", class: "lbl", text: small ? NAMES[s].split(",")[0] : `${NAMES[s].split(",")[0]} · ${lifeText(s)}` }, svg);
    el("line", { x1: x(.95), x2: px, y1: cy, y2: cy, stroke: edge ? C.clay : C.forest, "stroke-width": 2 }, svg);
    marker(svg, edge ? "diamond" : "circle", px, cy, 6, edge ? { fill: "#fff", stroke: C.clay, "stroke-width": 2.2 } : { fill: C.forest, stroke: "#fff", "stroke-width": 2 });
    const left = p.best.fill < .95, lab = `${pct(p.best.fill)}${edge ? (p.best.fill < .9 ? " · lowest setting tested" : " · highest setting tested") : ""}`;
    if (small) el("text", { x: Math.min(px, W - m.r - 2), y: cy - 11, "text-anchor": px > W - m.r - 30 ? "end" : "middle", class: "lbl halo", text: pct(p.best.fill) }, svg);
    else el("text", { x: left ? px - 12 : px + 12, y: cy - 10, "text-anchor": left ? "end" : (px > W - m.r - 120 ? "end" : "start"), class: "lbl halo", text: lab }, svg);
  });
  $("#chart-six-desc").textContent = `For each product, the share of demand met at its highest-profit setting shown: ${ORDER.map((s) => `${NAMES[s].split(",")[0]} ${pct(P[s].best.fill)} (${P[s].best_position})`).join("; ")}. Dashed line at the 95% target.`;
  const t = $("#six-table"); clear(t);
  const hd = el("tr", {}, el("thead", {}, t));
  ["Product", "Margin (AED)", "Life on arrival", "Average lead time", "Demand swing (CV)", "Demand met at 95% target (held-out)", "Thrown away at 95%", "Best shared setting: demand met", "Thrown away there", "Unserved there (per run)", "Profit there (AED per run)", "Position", "Profit vs each store's 95% setting, same 30 runs"].forEach((h) => el("th", { scope: "col", text: h }, hd));
  const tb = el("tbody", {}, t);
  ORDER.forEach((s) => {
    const p = P[s], g = p.gain_vs_ref95_aed_paired, tr = el("tr", {}, tb);
    [NAMES[s], p.margin.toFixed(2), lifeText(s), `${p.lead_time_days.toFixed(1)} days`, p.cv.toFixed(2), pct(p.holdout95.fill), pct(p.holdout95.waste), pct(p.best.fill), pct(p.best.waste), `${int(p.best.lost_units)} ${UNIT[s][1]}`, int(p.best.profit), p.best_position,
      `${signed(p.gain_vs_ref95_pct, 1)} (AED ${int(g.mean)}, 95% interval ${int(g.lo95)} to ${int(g.hi95)})${p.gain_is_clear ? "" : ", not distinguishable: the 95% settings earn about the same"}`]
      .forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr));
  });
  { const capText = "Simulated, version 1. Best shared setting: highest average profit among the 22 settings shown when one setting is used in all 3 stores, calibration runs 1–30. Demand swing is the coefficient of variation of daily demand in the model. Low modelled waste is not real-world waste: the model has no damage, early spoilage or markdowns. Compared with each store's own 95% setting on the same runs (paired). Products are not added together: prices, units and volumes differ."; el("caption", { class: "sr", text: capText }, t); let note = $("#six-note"); if (!note) { note = el("p", { id: "six-note", class: "small muted", style: "margin:8px 0 0" }); t.closest(".table-scroll").after(note); } note.textContent = capText; }
}

// ---------- E2. lost-customer cost: interactive, hypothetical (signature feature) ----------
const C0 = (P) => P.candidates.find((c) => c.id === "ref95");
// Candidates are the tested settings on the calibration curve plus the stores' own 95% reference (same 30 runs).
// Adjusted profit = profit - extra cost x unserved units: straight lines in the extra cost, so moving the slider
// re-scores tested results only. Nothing between tested settings is estimated.
const UNIT = { daily_bread: ["loaf", "loaves"], strawberries_250g: ["punnet", "punnets"], bagged_salad_150g: ["bag", "bags"], tomatoes_kg: ["kg", "kg"], milk_1l: ["bottle", "bottles"], yoghurt_500g: ["pot", "pots"] };
const LCC = { sku: "daily_bread", pen: 0, raf: 0, shown: null };
const lccAdj = (c, p) => c.profit_exact - p * c.lost_exact;
function lccBest(cands, p) {
  return cands.reduce((b, c) => { const d = lccAdj(c, p) - lccAdj(b, p); return d > 1e-9 || (Math.abs(d) <= 1e-9 && (c.kind === "reference" || (b.kind !== "reference" && c.fill > b.fill))) ? c : b; });
}
const candName = (c) => (c.kind === "reference" ? "The stores' own 95% settings" : `Shared setting ${c.alpha.toFixed(3)}`);
function lostCustomerCost() {
  const L = D.lost_customer_cost; if (!L) return;
  const pg = $("#lcc-products"); clear(pg);
  ORDER.forEach((s) => {
    const b = el("button", { type: "button", class: "chip", "aria-pressed": String(s === LCC.sku), text: NAMES[s] }, pg);
    b.addEventListener("click", () => { LCC.sku = s; LCC.pen = 0; $$("button", pg).forEach((x) => x.setAttribute("aria-pressed", String(x === b))); lccSetup(); });
  });
  const r = $("#lcc-range");
  if (!LCC.init) { r.addEventListener("input", () => { LCC.pen = +r.value; lccRender(); }); LCC.init = true; }
  lccSetup();
}
function lccSetup() {
  const P = D.lost_customer_cost.products[LCC.sku], r = $("#lcc-range"), u = UNIT[LCC.sku];
  r.max = P.max_extra_cost; r.step = (P.margin / 40).toFixed(3); r.value = LCC.pen;
  $("#lcc-unit").textContent = u[0];
  const marks = [];
  if (P.pairwise_breakeven_best0_vs_ref) {
    const b0 = lccBest(P.candidates, 0);
    marks.push(`At AED ${P.pairwise_breakeven_best0_vs_ref.toFixed(2)} the ${pct(b0.fill)} setting and the stores' own 95% settings earn the same (a two-way comparison only).`);
  }
  if (P.reference_first_best_at !== null && P.reference_first_best_at > 0) {
    const seg = P.envelope.find((e) => e.winner === "ref95"), upto = seg && seg.to < P.max_extra_cost - 1e-6 ? ` up to AED ${seg.to.toFixed(2)}; above that, a higher shared setting earns more` : "";
    marks.push(`Among the ${P.candidates.length - 1} settings shown, from AED ${P.reference_first_best_at.toFixed(2)} the stores' own 95% settings are the highest-profit candidate${upto}.`);
  }
  else if (P.reference_first_best_at === 0) marks.push(`Among the ${P.candidates.length - 1} settings shown, with no extra cost the stores' own 95% settings already earn most, by a margin inside the run-to-run uncertainty.`);
  const A = P.all_usable;
  if (A && A.reference_first_best_at !== P.reference_first_best_at) {
    if (A.reference_first_best_at > 0) marks.push(`Compared with all ${A.settings} usable settings tested, the range is AED ${A.reference_first_best_at.toFixed(2)} to AED ${A.reference_best_upto.toFixed(2)}.`);
    else if (A.reference_first_best_at === null) marks.push(`Compared with all ${A.settings} usable settings tested, setting ${A.best_alpha_no_extra_cost.toFixed(3)} earns AED ${Math.round(A.best_profit_no_extra_cost - C0(P).profit_exact)} more than the 95% settings with no extra cost, so they are never the single highest.`);
  }
  $("#lcc-marks").textContent = marks.join(" ") + ` Margin per ${u[0]}: AED ${P.margin.toFixed(2)}.`;
  // winner table
  const t = $("#lcc-table"); clear(t);
  const hd = el("tr", {}, el("thead", {}, t));
  ["Extra cost per unserved unit (AED)", "Highest adjusted profit", "Demand met", "Thrown away", "Unserved units per run"].forEach((h) => el("th", { scope: "col", text: h }, hd));
  const tb = el("tbody", {}, t), C = Object.fromEntries(P.candidates.map((c) => [c.id, c]));
  P.envelope.forEach((g) => {
    const c = C[g.winner], tr = el("tr", {}, tb);
    [`${g.from.toFixed(2)} to ${g.to.toFixed(2)}`, candName(c), pct(c.fill), pct(c.waste), int(c.lost_units)].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr));
  });
  el("caption", { class: "small muted", style: "caption-side:bottom;text-align:left;padding-top:6px", text: `${NAMES[LCC.sku]}: ${P.candidates.length - 1} shared settings shown plus the stores' own 95% settings, calibration runs 1–30. Each row holds until the next tested setting overtakes it; the boundaries are where two tested results earn the same.` }, t);
  LCC.shown = null; lccRender(true);
}
function lccRender(instant) {
  const P = D.lost_customer_cost.products[LCC.sku], C = P.candidates, p = LCC.pen, u = UNIT[LCC.sku];
  $("#lcc-out").textContent = `AED ${p.toFixed(2)}`;
  $("#lcc-mult").textContent = p ? `(${(p / P.margin).toFixed(1)}× the margin)` : "(the published model)";
  const ref = C.find((c) => c.kind === "reference"), w = lccBest(C, p);
  const st = $("#lcc-stats"); clear(st);
  const row = (k, v) => { el("dt", { text: k }, st); el("dd", { text: v }, st); };
  const vs = (txt) => (w === ref ? "" : ` (reference ${txt})`);
  $("#lcc-winner").textContent = candName(w);
  row("Demand met", `${pct(w.fill)}${vs(pct(ref.fill))}`);
  row("Thrown away", `${pct(w.waste)} of stock${vs(pct(ref.waste))}`);
  row(`Unserved ${u[1]} per run`, `${int(w.lost_units)}${vs(int(ref.lost_units))}`);
  row(p ? "Adjusted profit per run" : "Modelled profit per run", `${aed(lccAdj(w, p))}${vs(aed(lccAdj(ref, p)))}`);
  const diff = lccAdj(w, p) - lccAdj(ref, p), rp = lccAdj(ref, p);
  row("Against the reference", w === ref ? "This is the reference" : `${diff >= 0 ? "+" : "−"}AED ${int(Math.abs(diff))}${rp > 0 ? ` (${signed(diff / rp * 100, 1)})` : ""}`);
  let say;
  const lead = p ? "At this extra cost" : "With no extra cost";
  if (w === ref) say = `${lead} no shared setting shown beats the stores' own 95% settings for ${NAMES[LCC.sku].toLowerCase()}.`;
  else if (w.fill < ref.fill - .002) say = `${p ? "Even with this extra cost" : "With no extra cost"}, serving fewer customers than the 95% settings earns more in the model: the ${u[1]} saved from the bin outweigh the shoppers turned away.`;
  else say = `${lead} it pays to serve more customers than the 95% settings: the shoppers kept are worth more than the extra ${u[1]} thrown away.`;
  if (w.kind === "shared" && (Math.abs(w.alpha - 0.505) < 1e-9 || Math.abs(w.alpha - 0.995) < 1e-9)) say += " This is the edge of the tested range, so a setting beyond it might do better.";
  $("#lcc-say").textContent = say;
  lccChart(P, p, w, ref, instant);
}
function lccChart(P, p, w, ref, instant) {
  const svg = $("#chart-lcc"), host = svg.parentElement, W = Math.max(260, host.clientWidth), small = W < 520, H = small ? 270 : 320;
  const m = { l: small ? 58 : 70, r: 24, t: 40, b: 54 }, C = P.candidates;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
  const xs = C.map((c) => c.fill), lo = Math.floor(Math.min(...xs) * 50) / 50, hi = 1;
  const ys0 = C.flatMap((c) => [lccAdj(c, 0), lccAdj(c, P.max_extra_cost)]);
  const ylo = Math.min(...ys0), yhi = Math.max(...ys0), pad = (yhi - ylo) * .06;
  const x = scale(lo, hi, m.l, W - m.r), y = scale(ylo - pad, yhi + pad, H - m.b, m.t);
  const sig = `${LCC.sku}|${W}`;
  if (LCC.shown !== sig) {
    [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
    axes(svg, x, y, W, H, m, (v) => (Math.abs(v) >= 1000 ? `${(v / 1000).toFixed(0)}k` : v.toFixed(0)), (t) => pct(t, 0), niceTicks(lo, hi, small ? 4 : 6), niceTicks(ylo - pad, yhi + pad, 5));
    el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle", class: "ax-title", text: small ? "Share of demand met" : "Share of demand met (settings shown)" }, svg);
    el("text", { x: 12, y: 16, class: "ax-title", text: "Adjusted profit, AED per run" }, svg);
    el("line", { x1: x(.95), x2: x(.95), y1: m.t, y2: H - m.b, stroke: C_.charcoal, "stroke-dasharray": "5 4", "stroke-width": 1.2 }, svg);
    el("path", { id: "lcc-path", fill: "none", stroke: C_.forest, "stroke-width": 1.6, "stroke-opacity": .45 }, svg);
    const g = el("g", { id: "lcc-pts" }, svg);
    C.forEach((c) => {
      const n = c.kind === "reference" ? marker(g, "square", 0, 0, 6, { fill: C_.amber, stroke: C_.charcoal, "stroke-width": 1.6 }) : marker(g, "circle", 0, 0, 4.2, { fill: "#fff", stroke: C_.forest, "stroke-width": 1.8 });
      n.dataset.id = c.id; el("title", { text: `${candName(c)}: ${pct(c.fill)} met` }, n);
    });
    el("circle", { id: "lcc-ring", r: 11, fill: "none", stroke: C_.clay, "stroke-width": 2.6 }, svg);
    el("text", { id: "lcc-wlab", class: "lbl halo", "font-weight": 700 }, svg);
    el("text", { id: "lcc-rlab", class: "lbl halo" }, svg);
    const lg = $("#lcc-legend"); clear(lg);
    legendItem(lg, "circle", "Shared setting shown", { fill: "#fff", stroke: C_.forest });
    legendItem(lg, "square", "Stores' own 95% settings (reference)", { fill: C_.amber, stroke: C_.charcoal, r: 5 });
    legendItem(lg, "circle", "Highest adjusted profit", { fill: "none", stroke: C_.clay, r: 6 });
    legendItem(lg, null, "95% of demand met", { line: true, stroke: C_.charcoal, dash: "5 4" });
    LCC.shown = sig; LCC.from = null;
  }
  const target = Object.fromEntries(C.map((c) => [c.id, lccAdj(c, p)]));
  const from = LCC.from || target, t0 = performance.now(), dur = instant || reduced ? 0 : 260;
  cancelAnimationFrame(LCC.raf);
  const draw = (k) => {
    const cur = Object.fromEntries(C.map((c) => [c.id, from[c.id] + (target[c.id] - from[c.id]) * k]));
    $$("#lcc-pts > *").forEach((n) => {
      const c = C.find((q) => q.id === n.dataset.id), cx = x(c.fill), cy = y(cur[c.id]);
      if (n.tagName === "circle") { n.setAttribute("cx", cx); n.setAttribute("cy", cy); } else { n.setAttribute("x", cx - 6); n.setAttribute("y", cy - 6); }
    });
    const sh = C.filter((c) => c.kind === "shared").sort((a, b) => a.fill - b.fill);
    $("#lcc-path").setAttribute("d", sh.map((c, i) => `${i ? "L" : "M"}${x(c.fill).toFixed(1)},${y(cur[c.id]).toFixed(1)}`).join(""));
    const wx = x(w.fill), wy = y(cur[w.id]);
    const ring = $("#lcc-ring"); ring.setAttribute("cx", wx); ring.setAttribute("cy", wy);
    // Label placement: try a few spots around each marked point and keep the first one that stays inside the plot
    // and clears every point, the other label and the axis title.
    const pts = C.map((c) => ({ id: c.id, x: x(c.fill), y: y(cur[c.id]) }));
    const hit = (a, b) => !(a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y);
    // The ring marks the highest adjusted profit; a text label sits beside it only where it fits cleanly inside
    // the plot without touching a point or the axis text. Otherwise the legend and the panel on the right name it.
    const fits = (node) => {
      const b = node.getBBox(), bb = { x: b.x - 2, y: b.y - 1, width: b.width + 4, height: b.height + 2 };
      const inside = bb.x >= m.l + 4 && bb.x + bb.width <= W - 4 && bb.y >= m.t - 6 && bb.y + bb.height <= H - m.b - 4;
      return inside && pts.every((q) => q.id === w.id || !hit(bb, { x: q.x - 7, y: q.y - 7, width: 14, height: 14 }));
    };
    const wl = $("#lcc-wlab"), right = wx < (m.l + W - m.r) / 2;
    wl.textContent = `Highest: ${pct(w.fill)} met`;
    const side = right ? [15, -15] : [-15, 15];
    const spot = [-16, 28].flatMap((dy) => side.map((dx) => [dx, dy])).find(([dx, dy]) => {
      wl.setAttribute("x", wx + dx); wl.setAttribute("y", wy + dy); wl.setAttribute("text-anchor", dx > 0 ? "start" : "end");
      return fits(wl);
    });
    wl.setAttribute("visibility", spot ? "visible" : "hidden");
    // The stores' 95% reference is named by its square marker in the legend, so the dense right edge stays readable.
    $("#lcc-rlab").textContent = "";
    if (k < 1) LCC.raf = requestAnimationFrame((ts) => draw(Math.min(1, (ts - t0) / dur)));
  };
  dur ? (LCC.raf = requestAnimationFrame(() => draw(0))) : draw(1);
  LCC.from = target;
  $("#chart-lcc-desc").textContent = `${NAMES[LCC.sku]}: adjusted profit of every setting shown against the share of demand met, with an extra cost of AED ${p.toFixed(2)} per unserved unit. Highest: ${candName(w)}, ${pct(w.fill)} of demand met, ${aed(lccAdj(w, p))} per run. Reference: ${pct(ref.fill)} met, ${aed(lccAdj(ref, p))}.`;
}

// ---------- E. bread ----------
function normPdf(z) { return Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI); }
function normCdf(z) { const t = 1 / (1 + .2316419 * Math.abs(z)), d = normPdf(z), p = d * t * (.319381530 + t * (-.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); return z > 0 ? 1 - p : p; }
function normInv(p) { let lo = -8, hi = 8; for (let i = 0; i < 80; i++) { const mid = (lo + hi) / 2; (normCdf(mid) < p ? (lo = mid) : (hi = mid)); } return (lo + hi) / 2; }
function breadSection() {
  const h = D.holdout.daily_bread.P0["0.95"], hl = D.recon.headline, P = D.skus.daily_bread;
  $("#bf-waste").textContent = pct(h.waste, 1);
  if ($("#br-bread-waste")) {
    $("#br-bread-waste").textContent = pct(h.waste, 1);
    $("#br-other-waste").textContent = pct(Math.max(...ORDER.filter((s) => s !== "daily_bread").map((s) => D.products[s].holdout95.waste)), 1);
    $("#br-ref-first").textContent = `AED ${D.lost_customer_cost.products.daily_bread.reference_first_best_at.toFixed(2)}`;
    $("#br-ref-first-all").textContent = `AED ${D.lost_customer_cost.products.daily_bread.all_usable.reference_first_best_at.toFixed(2)}`;
  }
  const others = ORDER.filter((s) => s !== "daily_bread").map((s) => D.holdout[s].P0["0.95"].waste);
  $("#bf-waste-p").textContent = `${int(h.wasted_units)} of ${int(h.supplied_units)} loaves received in an average run of the 100-run held-out test (3 stores, 91 days), with ${pct(h.fill)} of demand met. The other five products threw away between ${pct(Math.min(...others), 0)} and ${pct(Math.max(...others), 1)} at the same target.`;
  $("#bf-gain").textContent = `+${hl.holdout90_vs_95_pct.toFixed(1)}%`;
  $("#bf-gain-p").textContent = `100 runs the model had never seen: aiming for 90% met ${pct(hl.h90.fill)} of demand and earned ${aed(hl.h90.profit)}; aiming for 95% met ${pct(hl.h95.fill)} and earned ${aed(hl.h95.profit)}. The held-out test did not try targets below 90%. A separate result on the 30 tuning runs, not the held-out test: the lowest reliable setting met ${pct(hl.best.fill)} and earned ${hl.gain_pct.toFixed(0)}% more than each store's 95% setting.`;
  const cu = P.price_aed - P.cost_aed, co = P.cost_aed + D.disposal_aed, cr = cu / (cu + co);
  const z = normInv(cr), mu = P.mean_daily_units, sd = mu * P.cv, Q = mu + z * sd, short = sd * (normPdf(z) - z * (1 - normCdf(z))), fillTxt = 1 - short / mu;
  $("#bf-cr").textContent = cr.toFixed(2);
  $("#bf-cr-p").textContent = `AED ${cu.toFixed(2)} gained per loaf sold, AED ${co.toFixed(2)} lost per loaf left: ${cu.toFixed(0)} ÷ ${(cu + co).toFixed(2)} = ${cr.toFixed(2)}. In the one-day textbook model this is the chance of covering all of a day's demand, not the share of demand met. With average bread demand of ${mu} loaves and typical swings, covering every loaf on ${pct(cr, 0)} of days still meets roughly ${pct(fillTxt, 0)} of demand (a simplified textbook calculation, not a simulation result). It is not advice to meet 38% of demand.`;
  $("#why-can").textContent = `Inside this model, meeting less bread demand than 95% earned clearly more. In the held-out test, aiming for 90% earned ${hl.holdout90_vs_95_pct.toFixed(1)}% more than aiming for 95%. On the tuning runs, meeting a little over 80% earned ${hl.gain_pct.toFixed(0)}% more in version 1 and ${hl.v2_gain_pct.toFixed(0)}% more in the version 2 check, each against 95% on the same runs. Every version 1 setting shown that met 81–87% of demand earned at least ${Math.floor(hl.band_min_gain_v1)}% more.`;
  lostCustomerCost();
  // marginal loaf bar fill
  const mf = $(".mg-fill"); if (mf) mf.style.setProperty("--to", "62%");
  // versions chart: v1 fine grid (published sweep) vs v2 check (coarse grid)
  const v1 = [...D.curves.daily_bread.P0].sort((a, b) => a.fill - b.fill).map((r) => ({ alpha: r.alpha, fill: r.fill, waste_rate: r.waste, p: r.profit }));
  const v2 = D.bread_versions.v2.map((r) => ({ alpha: r.alpha, fill: r.fill, waste_rate: r.waste_rate, p: r.contribution_per_seed_3_stores }));
  const svg = $("#chart-versions"), host = svg.parentElement, W = Math.max(280, host.clientWidth), small = W < 520, H = small ? 280 : 320;
  const m = { l: small ? 54 : 70, r: small ? 14 : 24, t: 30, b: 50 };
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
  [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
  const all = [...v1, ...v2], f = (r) => r.fill, pr = (r) => r.p;
  const x0 = Math.min(...all.map(f)) - .015, x1 = Math.min(1, Math.max(...all.map(f)) + .01), lo = Math.min(...all.map(pr)), y1 = Math.max(...all.map(pr)) * 1.1, y0 = lo - (y1 - lo) * .06; // room below the lowest point (a loss at setting 0.995) so it is not drawn on the axis labels
  const x = scale(x0, x1, m.l, W - m.r), y = scale(y0, y1, H - m.b, m.t);
  axes(svg, x, y, W, H, m, (t) => (t ? `${(t / 1000).toFixed(0)}k` : "0"), (t) => pct(t, 0), niceTicks(x0, x1, small ? 4 : 6).filter((t) => t >= x0 && t <= x1), niceTicks(y0, y1, 5));
  el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle", class: "ax-title", text: "Share of bread demand met" }, svg);
  el("text", { x: 14, y: (m.t + H - m.b) / 2, "text-anchor": "middle", class: "ax-title", transform: `rotate(-90 14 ${(m.t + H - m.b) / 2})`, text: "Profit, AED per 91 days" }, svg);
  const series = [{ rows: v1, name: "Version 1 · published (empty first day)", stroke: C.forest, shape: "circle", dash: "" }, { rows: v2, name: "Version 2 check (one day of opening stock)", stroke: C.charcoal, shape: "square", dash: "6 4" }];
  const lg = $("#ver-legend"); clear(lg);
  series.forEach((s) => {
    legendItem(lg, s.shape, s.name, { fill: "#fff", stroke: s.stroke, line: true, dash: s.dash });
    el("path", { d: s.rows.map((r, i) => `${i ? "L" : "M"}${x(f(r))},${y(pr(r))}`).join(""), fill: "none", stroke: s.stroke, "stroke-width": 2, "stroke-dasharray": s.dash }, svg);
    s.rows.forEach((r) => marker(svg, s.shape, x(f(r)), y(pr(r)), 4, { fill: "#fff", stroke: s.stroke, "stroke-width": 2 }));
  });
  // 95% reference line and edge-of-test annotations
  el("line", { x1: x(.95), x2: x(.95), y1: m.t - 10, y2: H - m.b, stroke: C.muted, "stroke-dasharray": "2 4" }, svg);
  el("text", { x: x(.95) + 4, y: H - m.b - 8, class: "lbl halo", text: "95% of demand met" }, svg); // low on the right of the line, clear of the chart note across the top and of the curve
  const e1 = v1[0], e2 = v2.reduce((a, b) => (b.fill < a.fill ? b : a));
  [[e1, "V1 lowest tested · safety 0.505", 30], [e2, "V2 lowest tested · safety 0.50", 52]].forEach(([r, t, dy]) => {
    const px = x(f(r)), py = y(pr(r));
    el("circle", { cx: px, cy: py, r: 8, fill: "none", stroke: C.amber, "stroke-width": 2 }, svg);
    if (!small) {
      el("path", { d: `M${px},${py + 8}V${py + dy - 12}`, stroke: C.amberText, "stroke-width": 1.2, fill: "none" }, svg);
      el("text", { x: px - 6, y: py + dy, class: "lbl halo", text: t }, svg);
    }
  });
  el("text", { x: m.l + 4, y: m.t - 14, class: "lbl", text: small ? "Lower settings: flat, no clear peak" : "Settings below these were checked in December: profit stays roughly flat" }, svg);
  const tip = $("#tip-versions");
  const hit = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" }, svg);
  hit.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * (W / r.width), py = (ev.clientY - r.top) * (H / r.height);
    let best = null; series.forEach((s) => s.rows.forEach((row) => { const d = Math.hypot(x(f(row)) - px, (y(pr(row)) - py) * .5); if (!best || d < best.d) best = { d, row, s }; }));
    tip.innerHTML = `${best.s.name.split(" (")[0]} · setting ${best.row.alpha.toFixed(3)}<br>${pct(f(best.row))} met · ${pct(best.row.waste_rate)} thrown away<br>${aed(pr(best.row))} profit`;
    tip.style.left = `${(x(f(best.row)) / W) * r.width}px`; tip.style.top = `${(y(pr(best.row)) / H) * r.height}px`; tip.classList.add("on");
  });
  hit.addEventListener("pointerleave", () => tip.classList.remove("on"));
  const b1 = v1.reduce((a, r) => (pr(r) > pr(a) ? r : a)), b2 = v2.reduce((a, r) => (pr(r) > pr(a) ? r : a));
  $("#chart-versions-desc").textContent = `Bread profit against share of demand met for two model versions. Version 1 earns most at ${pct(f(b1), 0)} met (${aed(pr(b1))}), version 2 at ${pct(f(b2), 0)} met (${aed(pr(b2))}). A December check of lower settings found profit roughly flat below these points, with no clear peak.`;
  const t = $("#ver-table"); clear(t);
  const hd = el("tr", {}, el("thead", {}, t)); ["Safety setting", "V1 met", "V1 thrown away", "V1 profit", "V2 met", "V2 thrown away", "V2 profit"].forEach((h) => el("th", { scope: "col", text: h }, hd));
  const tb = el("tbody", {}, t);
  const alphas = [...new Set([...v1, ...v2].map((r) => r.alpha.toFixed(3)))].sort();
  alphas.forEach((a) => {
    const r1 = v1.find((r) => r.alpha.toFixed(3) === a), r2 = v2.find((r) => r.alpha.toFixed(3) === a), tr = el("tr", {}, tb);
    [a, r1 ? pct(r1.fill) : (a === "0.500" ? "left out*" : "–"), r1 ? pct(r1.waste_rate) : "–", r1 ? int(pr(r1)) : "–", r2 ? pct(r2.fill) : "–", r2 ? pct(r2.waste_rate) : "–", r2 ? int(pr(r2)) : "–"].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr));
  });
  el("caption", { class: "small muted", style: "caption-side:bottom;text-align:left;padding-top:6px", text: "Calibration runs 1–30, baseline rule, 3 stores, AED per 91 days. Version 1 was swept on a fine grid, the version 2 check on a coarse grid; settings not tested show a dash. *Version 1 at 0.50 is left out: its empty first day makes the forecast for one weekday zero, and at this setting a zero forecast orders nothing, so that weekday stays empty all run (68.1% met)." }, t);
}

// ---------- F. findings ----------
const CATS = {
  supported: { label: "Supported in the model", icon: `<path d="M5 12l4 4 10-10" fill="none" stroke="currentColor" stroke-width="2.5"/>`, text: "A fair test with a clear, sizeable result inside the simulation." },
  small: { label: "Real but small", icon: `<path d="M4 13c3-4 5 2 8-2s5 2 8-2" fill="none" stroke="currentColor" stroke-width="2.2"/>`, text: "Statistically detectable, too small to matter commercially." },
  inconclusive: { label: "Inconclusive", icon: `<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h.01" fill="none" stroke="currentColor" stroke-width="2"/>`, text: "The test could not be run fairly, so no verdict." },
  diagnostic: { label: "Diagnostic", icon: `<circle cx="10.5" cy="10.5" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15 15l5 5" stroke="currentColor" stroke-width="2.4"/>`, text: "Explains how the model behaves; not a business result." },
  assumption: { label: "Assumption", icon: `<circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="3 3"/>`, text: "A value chosen for the model, such as a price or shelf life, not something measured." },
};
const catIcon = (c) => `<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">${CATS[c].icon}</svg>`;
function findings() {
  const H = D.hypotheses, host = $("#finding-cards"); clear(host);
  const BP = Object.fromEntries(D.december.by_product.map((r) => [r.sku, r]));
  const lg = $("#cat-legend"); clear(lg);
  Object.entries(CATS).forEach(([k, c]) => { const li = el("li", { class: `cat ${k}` }, lg); li.innerHTML = `${catIcon(k)}<b>${c.label}</b><span>${c.text}</span>`; });
  const ci = (h, k = 100) => `${(h.ci95_unadjusted[0] * k).toFixed(2)} to ${(h.ci95_unadjusted[1] * k).toFixed(2)}`.replace(/-/g, "−");
  const bw = D.holdout.daily_bread.P0["0.95"], hl = D.recon.headline;
  const otherW = ORDER.filter((s) => s !== "daily_bread").map((s) => D.holdout[s].P0["0.95"].waste);
  const fills = ORDER.map((s) => D.holdout[s].P0["0.95"].fill);
  const cards = [
    { cat: "supported", q: "Does one service target suit every product?", rows: [
      ["Tested", "The baseline rule tuned to meet 95% of demand for all six products, on 100 held-out runs."],
      ["Found", `Bread threw away ${pct(bw.waste, 1)} of the stock received; the other five ${pct(Math.min(...otherW), 0)} to ${pct(Math.max(...otherW), 1)}.`],
      ["Fair?", `Yes: every product met between ${pct(Math.min(...fills), 1)} and ${pct(Math.max(...fills), 1)} of demand.`],
      ["Did it matter?", `Yes for bread: on the same 30 sweep runs, the lowest reliable setting earned ${hl.gain_pct.toFixed(0)}% more than each store's 95% setting.`],
      ["Uncertain", "Prices and shelf lives are assumed, and the products differ in more than shelf life."]] },
    { cat: "inconclusive", q: "Does a freshness cap cut waste?", rows: [
      ["Tested", "Planned test H2: waste under the freshness cap against the baseline, all six products, 100 runs."],
      ["Found", `${Math.abs(H.H2.estimate * 100).toFixed(1)} points less waste (95% interval ${ci(H.H2)} points).`],
      ["Fair?", `No: the cap met ${pct(H.H2.achieved_fill.P2b)} of demand against ${pct(H.H2.achieved_fill.P0)}, beyond the 0.5-point limit.`],
      ["Did it matter?", "Cannot tell. A rule that meets less demand will usually also leave less to throw away."],
      ["Where it came from", `Bread alone: the cap cut bread waste from ${pct(BP.daily_bread.waste_P0)} to ${pct(BP.daily_bread.waste_P2b)} by meeting only ${pct(BP.daily_bread.fill_P2b)} of bread demand. For the other five products the cap never bound and waste was identical.`],
      ["Uncertain", "Whether the cap helps at equal availability; on bread it cannot reach 95% at all."]] },
    { cat: "small", q: "Does correcting for empty-shelf hours help?", rows: [
      ["Tested", "Planned test H4: the forecast corrected for hidden demand against the plain forecast, 100 runs."],
      ["Found", `Waste rose by ${(H.H4.estimate * 100).toFixed(2)} points (95% interval ${ci(H.H4)}; adjusted p = ${H.H4.p_holm.toFixed(3)}). The correction made waste slightly worse, not better.`],
      ["Fair?", `Yes: both rules met ${pct(H.H4.achieved_fill.P0)} of demand.`],
      ["Did it matter?", "No: far below the 1-point bar set in advance for a meaningful effect."],
      ["Uncertain", "Little. The effect is real in the model and very small. A separate check with demand shifted two hours later (outside the planned tests) showed a larger rise, but service was not matched there."]] },
    { cat: "inconclusive", q: "Does combining both ideas raise profit?", rows: [
      ["Tested", "Planned test H6: the combined rule against the freshness cap alone, 100 runs."],
      ["Found", `${(H.H6.estimate * 100).toFixed(1)}% more profit (95% interval ${ci(H.H6)}%).`],
      ["Fair?", `No: the combined rule met ${pct(H.H6.achieved_fill.P3)} of demand against ${pct(H.H6.achieved_fill.P2b)}.`],
      ["Did it matter?", "Cannot tell. The extra profit may simply come from selling more."],
      ["Where it came from", `Bread alone: the combined rule met ${pct(BP.daily_bread.fill_P3)} of bread demand against the cap's ${pct(BP.daily_bread.fill_P2b)}. Across the other five products the profit difference was close to zero.`],
      ["Uncertain", "Whether either idea adds value once availability is matched."]] },
    { cat: "diagnostic", q: "Why does one rule match the baseline exactly?", rows: [
      ["Tested", "Whether the outdating-adjusted rule ever orders differently from the baseline."],
      ["Found", "Identical orders on every product, as explained below."],
      ["Fair?", "Not a comparison: this is a check on how the rule works."],
      ["Did it matter?", "It means this rule gives no evidence either way in this study."],
      ["Uncertain", "An alternative counting method moved waste by less than 0.1 points."]] },
  ];
  cards.forEach((c) => {
    const a = el("article", { class: `finding ${c.cat}` }, host);
    const s = el("span", { class: `status ${c.cat}` }, a); s.innerHTML = `${catIcon(c.cat)}${CATS[c.cat].label}`;
    el("h3", { text: c.q }, a);
    const dl = el("dl", { class: "f-rows" }, a);
    c.rows.forEach(([k, v]) => { const d = el("div", {}, dl); el("dt", { text: k }, d); el("dd", { text: v }, d); });
  });
  const bars = $("#unmatched-bars"); clear(bars);
  ["P0", "P1", "P3", "P2b"].forEach((p) => {
    const h = D.holdout.daily_bread[p]["0.95"], row = el("div", { class: "cbar" }, bars);
    el("span", { text: POLICY[p] === "Demand-adjusted plus freshness cap" ? "Combined" : POLICY[p] }, row);
    const tr = el("div", { class: "track", role: "img", "aria-label": `${POLICY[p]}: ${pct(h.fill)} of bread demand met against a 95% target` }, row);
    const bar = el("div", { class: `bar${h.fill < .945 ? " short" : ""}` }, tr); bar.style.width = `${h.fill * 100}%`;
    el("div", { class: "target" }, tr).style.left = "95%";
    el("b", { text: pct(h.fill, 1) }, row);
  });
}

// ---------- run ----------
chrome();
photos();
var heroCtl = hero();
summary();
filmstrip();
recover();
lifeRows();
const game = orderGame();
const sweet = sweetSpot();
window.__bis = { game, sweet }; // read-only handle for automated browser tests
products();
sixProducts();
breadSection();
findings();
let rt, lastW = innerWidth;
addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (Math.abs(innerWidth - lastW) < 2) return; lastW = innerWidth; heroCtl.chart(); sweet.draw(); sixProducts(); breadSection(); }, 140); });
// A direct link (index.html#sweet) is followed before the charts and tables above it are built, so the page lands too high.
// Once everything is drawn, go to the linked section again.
if (location.hash.length > 1) { const t = document.getElementById(decodeURIComponent(location.hash.slice(1))); if (t) requestAnimationFrame(() => t.scrollIntoView({ behavior: "auto", block: "start" })); }

// Wide tables scroll sideways on small screens. Make each scroll box reachable with the keyboard (Tab, then the arrow keys)
// and name it for screen readers after its table or the nearest heading.
for (const box of document.querySelectorAll(".table-scroll")) {
  const t = box.querySelector("table");
  let name = t && t.getAttribute("aria-label");
  if (!name) { let n = box; while (n && !name) { let p = n.previousElementSibling; while (p && !name) { const h = /^H[2-4]$/.test(p.tagName) ? p : p.querySelector && [...p.querySelectorAll("h2,h3,h4")].pop(); if (h) name = h.textContent.trim(); p = p.previousElementSibling; } n = n.parentElement; } }
  if (!name && t && t.caption) name = t.caption.textContent.trim().split(/[.:]/)[0];
  box.setAttribute("tabindex", "0"); box.setAttribute("role", "region"); box.setAttribute("aria-label", `${(name || "Table").replace(/\s+/g, " ").slice(0, 90)} (table, scrolls sideways)`);
}
