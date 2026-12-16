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
  const svg = ["svg", "g", "path", "line", "circle", "rect", "text", "polygon", "title", "desc", "pattern", "defs", "tspan"].includes(tag);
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
  marker(svg, shape, 13, 7, style.r || 4.5, { fill: style.fill, stroke: style.stroke, "stroke-width": 2 });
  s.append(label);
}
const C = { forest: "#204B3D", clay: "#B85D45", clayText: "#9C4A34", amber: "#D99A45", charcoal: "#25312B", muted: "#5B655F", grid: "#E7E4DB", line: "#D9D6CC" };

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

chrome();
photos();
hero();
summary();
journey();
lifeRows();
const game = orderGame();
const sweet = sweetSpot();
breadSection();
findings();
let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { hero(); sweet.draw(); breadSection(); }, 120); });

// ---------- page chrome ----------
function chrome() {
  const head = $(".site-head"), nav = $("#nav"), tog = $(".nav-toggle");
  addEventListener("scroll", () => head.classList.toggle("scrolled", scrollY > 8), { passive: true });
  tog.addEventListener("click", () => { const open = nav.classList.toggle("open"); tog.setAttribute("aria-expanded", open); });
  $$("#nav a").forEach((a) => a.addEventListener("click", () => { nav.classList.remove("open"); tog.setAttribute("aria-expanded", "false"); }));
  addEventListener("keydown", (e) => { if (e.key === "Escape" && nav.classList.contains("open")) { nav.classList.remove("open"); tog.setAttribute("aria-expanded", "false"); tog.focus(); } });
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: .15 });
  $$(".fade, .reveal").forEach((n) => (reduced ? n.classList.add("in") : io.observe(n)));
  const links = $$("#nav a[href^='#']"), secs = links.map((a) => $(a.getAttribute("href")));
  const so = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) links.forEach((a) => a.setAttribute("aria-current", a.getAttribute("href") === `#${e.target.id}` ? "true" : "false"));
  }), { rootMargin: "-45% 0px -50% 0px" });
  secs.forEach((s) => s && so.observe(s));
}

function photos() {
  // Licensed photographs are listed in img/photos.json once added; until then the designed placeholder stays.
  for (const p of PHOTOS) {
    const slot = $(`.photo-slot[data-photo="${p.slot}"]`); if (!slot) continue;
    clear(slot); el("img", { src: `img/${p.file}`, alt: p.alt, loading: "lazy" }, slot);
  }
}

// ---------- A. hero ----------
function heroDay() {
  const days = T.S1.days.filter((r) => r.day >= 43);
  const mean = days.reduce((a, r) => a + r.wasted, 0) / days.reduce((a, r) => a + r.received, 0);
  return days.filter((r) => r.wasted > 0 && r.lost === 0).sort((a, b) => Math.abs(a.wasted / a.received - mean) - Math.abs(b.wasted / b.received - mean))[0];
}
function hero() {
  const r = heroDay();
  $("#hero-received").textContent = r.received;
  $("#hero-left").textContent = r.wasted;
  $("#hero-unmet-key").hidden = !(r.lost > 0);
  $("#hero-day-total").textContent = `${r.demand} customers wanted bread · ${r.sold} sold`;
  const svg = $("#hero-hours"); [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
  const W = Math.round(Math.max(260, svg.parentElement.clientWidth || 480)), H = 90, m = { l: 4, r: 4, t: 6, b: 18 }, bw = (W - m.l - m.r) / 24;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const max = Math.max(...r.hourly_demand, 1), y = scale(0, max, H - m.b, m.t);
  el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: C.line }, svg);
  r.hourly_demand.forEach((d, h) => {
    const s = r.hourly_sold[h], x = m.l + h * bw + 1, w = bw - 2;
    if (s > 0) el("rect", { x, y: y(s), width: w, height: H - m.b - y(s), rx: 2, fill: C.forest }, svg);
    if (d > s) el("rect", { x, y: y(d), width: w, height: y(s) - y(d), rx: 2, fill: "url(#hatch-clay)", stroke: C.clay, "stroke-width": 1 }, svg);
  });
  const defs = el("defs", {}, svg);
  const pat = el("pattern", { id: "hatch-clay", width: 4, height: 4, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
  el("rect", { width: 4, height: 4, fill: "#fff" }, pat); el("line", { x1: 0, y1: 0, x2: 0, y2: 4, stroke: C.clay, "stroke-width": 2 }, pat);
  [0, 6, 12, 18, 23].forEach((h) => el("text", { x: m.l + h * bw + bw / 2, y: H - 3, "text-anchor": "middle", text: `${String(h).padStart(2, "0")}:00` }, svg));
  $("#hero-hours-desc").textContent = `Bars show customers wanting bread in each hour of the day; ${r.sold} of ${r.demand} were served and ${r.wasted} loaves were left at closing.`;
  const unmetKey = $(".hour-strip .outcome-line .key:nth-child(2)"); unmetKey.hidden = r.lost === 0;
}

// ---------- 60-second summary ----------
function bestPoint(curve) { return curve.reduce((b, p) => (p.profit > b.profit ? p : b)); }
function summary() {
  const h = D.holdout.daily_bread.P0["0.95"];
  $("#sum-bread-waste").textContent = pct(h.waste, 0);
  const others = ORDER.filter((s) => s !== "daily_bread").map((s) => D.holdout[s].P0["0.95"].waste);
  $("#sum-other-waste").textContent = `${pct(Math.max(...others), 1)} or less`;
}

// ---------- B. life of fresh food ----------
function journey() {
  const items = $$("#journey li"), btn = $("#journey-play"), lbl = $("#journey-step");
  let i = 0, timer = null;
  const show = (k) => { items.forEach((li, j) => { li.classList.toggle("on", j <= k); li.classList.toggle("done", j < k); }); lbl.textContent = `Step ${k + 1} of 4: ${items[k].querySelector("h3").textContent.replace(/^\d · /, "")}`; };
  const play = () => { timer = setInterval(() => { i = (i + 1) % items.length; show(i); }, 2600); btn.textContent = "Pause"; btn.setAttribute("aria-pressed", "true"); };
  const stop = () => { clearInterval(timer); timer = null; btn.textContent = "Play"; btn.setAttribute("aria-pressed", "false"); };
  btn.addEventListener("click", () => (timer ? stop() : play()));
  items.forEach((li, j) => { li.tabIndex = 0; li.addEventListener("click", () => { stop(); i = j; show(j); }); li.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); stop(); i = j; show(j); } }); });
  if (reduced) { show(3); stop(); btn.hidden = true; lbl.textContent = ""; items.forEach((li) => { li.classList.add("on"); }); return; }
  show(0);
  const io = new IntersectionObserver(([e]) => { if (e.isIntersecting && !timer && btn.getAttribute("aria-pressed") === "true") play(); else if (!e.isIntersecting && timer) { clearInterval(timer); timer = null; } }, { threshold: .3 });
  io.observe($("#journey"));
}
function lifeRows() {
  const host = $("#life-rows"); clear(host);
  const rows = [...ORDER].sort((a, b) => lifeRange(D.skus[a].rsl_at_receipt_days)[0] - lifeRange(D.skus[b].rsl_at_receipt_days)[0]);
  rows.forEach((s, idx) => {
    const [lo, hi] = lifeRange(D.skus[s].rsl_at_receipt_days), w = D.holdout[s].P0["0.95"].waste;
    const row = el("div", { class: "life-row" }, host);
    const nm = el("div", { class: "life-name" }, row); nm.append(NAMES[s]);
    el("small", { text: lo === hi ? `${lo} day of life` : `${lo}–${hi} days of life` }, nm);
    const days = el("div", { class: "life-days", role: "img", "aria-label": `${NAMES[s]}: ${lo === hi ? lo : `${lo} to ${hi}`} days of selling life on arrival` }, row);
    for (let d = 1; d <= hi; d++) { const i = el("i", { class: d > lo ? "maybe" : "" }, days); i.style.transitionDelay = `${idx * 60 + d * 18}ms`; }
    const ws = el("div", { class: `life-waste${w > .05 ? " hi" : ""}` }, row);
    el("b", { text: w < .0005 ? "0%" : pct(w, 1) }, ws); el("small", { text: "thrown away" }, ws);
  });
}

// ---------- C. tomorrow's order ----------
function orderGame() {
  const P = D.skus.daily_bread, price = P.price_aed, cost = P.cost_aed, disp = D.disposal_aed, pack = P.case_pack;
  const st = { store: "S1", start: 0, i: 0, q: 0, log: [], opened: false };
  const measured = (s) => T[s].days.filter((r) => r.day >= 43);
  const profit = (sold, q, left) => sold * price - q * cost - left * disp;
  function newWeek(keepStart = false) {
    const days = measured(st.store);
    if (!keepStart) st.start = Math.floor(Math.random() * (days.length - 7));
    st.week = days.slice(st.start, st.start + 7); st.i = 0; st.log = []; st.opened = false; render(true);
  }
  function today() { return st.week[st.i]; }
  function render(resetQ) {
    const r = today();
    if (resetQ) st.q = Math.max(pack, Math.round(r.forecast / pack) * pack);
    $("#game-day-label").textContent = `Evening ${st.i + 1} of 7 · model day ${r.day}`;
    const days = $("#game-days"); clear(days);
    for (let k = 0; k < 7; k++) el("span", { class: k < st.log.length ? "done" : k === st.i ? "now" : "" }, days);
    $("#game-forecast").innerHTML = `The 4-week forecast for tomorrow is <b>${Math.round(r.forecast)} loaves</b>, give or take about ${Math.round(r.sigma)}.`;
    $("#q-out").textContent = st.q;
    const ev = $("#game-evening");
    if (!st.opened) {
      ev.classList.add("pending"); $("#ev-big").textContent = "?"; $("#ev-what").textContent = "Place your order to open the store."; $("#ev-lines").hidden = true;
      $("#game-go").hidden = false; $("#game-go").disabled = false; $("#game-next").hidden = true; $("#game-vs").hidden = true;
      $("#q-minus").disabled = st.q <= pack; $("#q-plus").disabled = false;
    }
    tally();
  }
  function open() {
    const r = today(), q = st.q, sold = Math.min(q, r.demand), left = q - sold, lost = r.demand - sold;
    st.log.push({ day: r.day, q, demand: r.demand, sold, left, lost, p: profit(sold, q, left), m: r, mp: profit(r.sold, r.received, r.wasted) });
    st.opened = true;
    const ev = $("#game-evening"); ev.classList.remove("pending");
    $("#ev-big").textContent = left > 0 ? `${left} left` : lost > 0 ? `${lost} missed` : "Sold out, none missed";
    $("#ev-what").textContent = left > 0 ? `${r.demand} customers came. Every loaf you did not sell is thrown away tonight.` : lost > 0 ? `${r.demand} customers came. The shelf ran empty and ${lost} left without bread.` : `${r.demand} customers came: a perfect match.`;
    const ul = $("#ev-lines"); clear(ul); ul.hidden = false;
    [["Customers who wanted bread", r.demand], ["You sold", sold], ["Left over, thrown away", left], ["Customers you missed", lost], ["Your profit today", aed(profit(sold, q, left))]]
      .forEach(([k, v]) => { const li = el("li", {}, ul); el("span", { text: k }, li); el("b", { text: v }, li); });
    const vs = $("#game-vs"); vs.hidden = false;
    vs.innerHTML = `<strong>The store's rule ordered ${r.received}</strong>: it sold ${r.sold}, threw away ${r.wasted}${r.lost ? ` and missed ${r.lost} customers` : ""}. Its profit today: ${aed(profit(r.sold, r.received, r.wasted))}.`;
    $("#game-go").hidden = true; $("#q-minus").disabled = true; $("#q-plus").disabled = true;
    const done = st.log.length === 7;
    $("#game-next").hidden = done;
    if (done) vs.innerHTML += `<br><br><strong>Week complete.</strong> ${weekVerdict()}`;
    tally();
    (done ? $("#game-new") : $("#game-next")).focus({ preventScroll: true });
  }
  function weekVerdict() {
    const L = st.log, you = agg(L.map((x) => ({ d: x.demand, s: x.sold, r: x.q, w: x.left, p: x.p }))), mo = agg(L.map((x) => ({ d: x.m.demand, s: x.m.sold, r: x.m.received, w: x.m.wasted, p: x.mp })));
    const diff = you.p - mo.p;
    return `You served ${pct(you.fill, 0)} of customers and threw away ${pct(you.waste, 0)} of your bread; the store's rule served ${pct(mo.fill, 0)} and threw away ${pct(mo.waste, 0)}. ${diff >= 0 ? `You made ${aed(diff)} more profit` : `The store's rule made ${aed(-diff)} more profit`}. <a href="#sweet">See the full trade-off across 30 runs →</a>`;
  }
  function agg(rows) {
    const s = (k) => rows.reduce((a, x) => a + x[k], 0);
    return { fill: s("d") ? s("s") / s("d") : 0, waste: s("r") ? s("w") / s("r") : 0, p: s("p") };
  }
  function tally() {
    const L = st.log;
    const body = $("#week-body"); clear(body); $("#week-empty").hidden = L.length > 0;
    if (!L.length) { ["#t-fill", "#t-waste", "#t-profit", "#m-fill", "#m-waste", "#m-profit"].forEach((id) => { $(id).firstChild.textContent = "–"; }); return; }
    const you = agg(L.map((x) => ({ d: x.demand, s: x.sold, r: x.q, w: x.left, p: x.p }))), mo = agg(L.map((x) => ({ d: x.m.demand, s: x.m.sold, r: x.m.received, w: x.m.wasted, p: x.mp })));
    $("#t-fill").firstChild.textContent = pct(you.fill, 0); $("#t-waste").firstChild.textContent = pct(you.waste, 0); $("#t-profit").firstChild.textContent = aed(you.p);
    $("#m-fill").firstChild.textContent = pct(mo.fill, 0); $("#m-waste").firstChild.textContent = pct(mo.waste, 0); $("#m-profit").firstChild.textContent = aed(mo.p);
    L.forEach((x, k) => {
      const tr = el("tr", {}, body);
      [`${k + 1}`, x.q, x.demand, x.sold, x.left, `${x.m.received} ordered · ${x.m.wasted} left`].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr));
    });
  }
  $("#q-minus").addEventListener("click", () => { st.q = Math.max(pack, st.q - pack); $("#q-out").textContent = st.q; $("#q-minus").disabled = st.q <= pack; });
  $("#q-plus").addEventListener("click", () => { st.q += pack; $("#q-out").textContent = st.q; $("#q-minus").disabled = false; });
  $("#game-go").addEventListener("click", open);
  $("#game-next").addEventListener("click", () => { st.i++; st.opened = false; render(true); $("#q-plus").focus({ preventScroll: true }); });
  $("#game-new").addEventListener("click", () => newWeek());
  $$("#store-seg button").forEach((b) => b.addEventListener("click", () => {
    $$("#store-seg button").forEach((x) => x.setAttribute("aria-pressed", x === b)); st.store = b.dataset.store; newWeek(true);
  }));
  st.start = 0; newWeek(true);
  return st;
}

// ---------- D. sweet spot ----------
function sweetSpot() {
  const st = { sku: "daily_bread", pol: "P0", idx: null };
  const chips = $("#sku-chips");
  ORDER.forEach((s) => {
    const [lo, hi] = lifeRange(D.skus[s].rsl_at_receipt_days);
    const b = el("button", { type: "button", class: "chip", "aria-pressed": s === st.sku, "data-sku": s }, chips);
    b.append(NAMES[s]); el("small", { text: lo === hi ? `${lo} day` : `${lo}–${hi} days` }, b);
    b.addEventListener("click", () => { st.sku = s; st.idx = null; $$(".chip", chips).forEach((c) => c.setAttribute("aria-pressed", c === b)); draw(); });
  });
  $("#policy-select").addEventListener("change", (e) => { st.pol = e.target.value; st.idx = null; draw(); });
  const slider = $("#sweet-slider");
  slider.addEventListener("input", () => { st.idx = +slider.value; draw(false); });
  const lg = $("#sweet-legend");
  legendItem(lg, "circle", "Tested setting · 30 runs", { fill: "#fff", stroke: C.forest, line: true });
  legendItem(lg, "star", "Highest tested profit", { fill: C.amber, stroke: C.charcoal, r: 6 });
  legendItem(lg, "square", "Held-out test at a target · 100 runs", { fill: "#fff", stroke: C.charcoal });
  legendItem(lg, "circle", "Your selection", { fill: C.amber, stroke: C.forest, r: 5.5 });

  function curve() { return [...D.curves[st.sku][st.pol]].sort((a, b) => a.fill - b.fill); }
  function holds() { return Object.values(D.holdout[st.sku][st.pol]).sort((a, b) => a.target - b.target); }
  function ref() { return D.holdout[st.sku].P0["0.95"]; }

  function chart(svgSel, tipSel, key, opts) {
    const svg = $(svgSel), host = svg.parentElement, W = Math.max(300, host.clientWidth), small = W < 520;
    const H = opts.height(small), m = { l: small ? 52 : 64, r: 16, t: 18, b: 34 };
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
    [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
    const pts = curve(), hs = holds(), all = [...pts, ...hs];
    const xlo = Math.min(...all.map((p) => p.fill)), xhi = Math.max(...all.map((p) => p.fill));
    const xpad = (xhi - xlo) * .06 || .01, x = scale(xlo - xpad, Math.min(1, xhi + xpad), m.l, W - m.r);
    let ylo = Math.min(...all.map((p) => p[key])), yhi = Math.max(...all.map((p) => p[key]));
    if (key === "waste") { ylo = 0; yhi = Math.max(yhi, .02) * 1.12; } else { const pad = (yhi - ylo) * .12 || Math.abs(yhi) * .05 || 1; ylo -= pad; yhi += pad; }
    const y = scale(ylo, yhi, H - m.b, m.t);
    const xt = niceTicks(xlo - xpad, Math.min(1, xhi + xpad), small ? 4 : 6).filter((t) => t >= xlo - xpad && t <= Math.min(1, xhi + xpad));
    const yt = niceTicks(ylo, yhi, 6);
    axes(svg, x, y, W, H, m, opts.yFmt, (t) => pct(t, 0), xt, yt);
    if (ylo < 0 && yhi > 0) el("line", { x1: m.l, x2: W - m.r, y1: y(0), y2: y(0), stroke: C.muted, "stroke-dasharray": "3 3" }, svg);
    el("text", { x: W - m.r, y: H - 2, "text-anchor": "end", text: "Customers served →", class: "" }, svg);
    const sel = pts[st.idx];
    if (sel) el("line", { x1: x(sel.fill), x2: x(sel.fill), y1: m.t - 6, y2: H - m.b, stroke: C.amber, "stroke-width": 2, "stroke-dasharray": "4 4" }, svg);
    el("path", { d: pts.map((p, i) => `${i ? "L" : "M"}${x(p.fill)},${y(p[key])}`).join(""), fill: "none", stroke: opts.stroke, "stroke-width": 2, "stroke-linejoin": "round" }, svg);
    const g = el("g", {}, svg);
    pts.forEach((p) => marker(g, opts.shape, x(p.fill), y(p[key]), 4, { fill: "#fff", stroke: opts.stroke, "stroke-width": 2 }));
    if (key === "profit") {
      const b = bestPoint(pts), bx = x(b.fill), by = y(b.profit);
      marker(g, "star", bx, by, 9, { fill: C.amber, stroke: C.charcoal, "stroke-width": 1.5 });
      const right = bx < W * .6;
      el("text", { x: bx + (right ? 14 : -14), y: by - 10, "text-anchor": right ? "start" : "end", class: "lbl halo", text: "Highest tested profit" }, svg);
    }
    hs.forEach((h) => marker(g, "square", x(h.fill), y(h[key]), 5, { fill: "#fff", stroke: C.charcoal, "stroke-width": 2 }));
    const h95 = hs.find((h) => h.target === .95);
    if (h95 && opts.labelHoldout) {
      const same = hs.every((h) => Math.abs(h.fill - h95.fill) < 1e-6);
      const hx = x(h95.fill), hy = y(h95[key]), left = hx > W * .55;
      const ly = H - m.b - 8;
      if (ly - hy > 26) el("line", { x1: hx, x2: hx, y1: hy + 8, y2: ly - 13, stroke: C.charcoal, "stroke-width": 1, "stroke-dasharray": "1 3" }, svg);
      el("text", { x: hx + (left ? -6 : 6), y: ly, "text-anchor": left ? "end" : "start", class: "lbl halo", text: same ? "All three targets land here" : "Aiming for 95%" }, svg);
    }
    if (sel) marker(g, opts.shape, x(sel.fill), y(sel[key]), 7, { fill: C.amber, stroke: C.forest, "stroke-width": 2.5 });
    // hover layer
    const tip = $(tipSel);
    const hit = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" }, svg);
    const near = (ev) => { const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * (W / r.width); let k = 0; pts.forEach((p, i) => { if (Math.abs(x(p.fill) - px) < Math.abs(x(pts[k].fill) - px)) k = i; }); return k; };
    hit.addEventListener("pointermove", (ev) => {
      const k = near(ev), p = pts[k], r = svg.getBoundingClientRect();
      tip.innerHTML = `${pct(p.fill)} served<br>${pct(p.waste)} thrown away<br>${aed(p.profit)} profit`;
      tip.style.left = `${(x(p.fill) / W) * r.width}px`; tip.style.top = `${(y(p[key]) / H) * r.height}px`; tip.classList.add("on");
    });
    hit.addEventListener("pointerleave", () => tip.classList.remove("on"));
    hit.addEventListener("click", (ev) => { st.idx = near(ev); draw(false); });
    $(`${svgSel}-desc`).textContent = opts.desc(pts, hs);
  }

  function draw(rebuildTable = true) {
    const pts = curve(), hs = holds(), r = ref();
    if (st.idx == null || st.idx >= pts.length) { let k = 0; pts.forEach((p, i) => { if (Math.abs(p.fill - .95) < Math.abs(pts[k].fill - .95)) k = i; }); st.idx = k; }
    slider.max = pts.length - 1; slider.value = st.idx;
    const p = pts[st.idx], b = bestPoint(pts), nm = NAMES[st.sku];
    slider.setAttribute("aria-valuetext", `${pct(p.fill)} of customers served, ${pct(p.waste)} thrown away, ${aed(p.profit)} profit`);
    $("#slider-value").textContent = `${pct(p.fill)} served`;
    chart("#chart-profit", "#tip-profit", "profit", {
      height: (s) => (s ? 230 : 270), stroke: C.forest, shape: "circle", labelHoldout: true, yFmt: (t) => (Math.abs(t) >= 1000 ? `${(t / 1000).toFixed(t % 1000 ? 1 : 0)}k` : `${t}`),
      desc: (pts) => `${nm}, ${POLICY[st.pol]}: profit at ${pts.length} tested settings, from ${pct(pts[0].fill)} to ${pct(pts.at(-1).fill)} of customers served. Highest tested profit ${aed(b.profit)} at ${pct(b.fill)} served.`,
    });
    chart("#chart-waste", "#tip-waste", "waste", {
      height: (s) => (s ? 160 : 180), stroke: C.clay, shape: "triangle", labelHoldout: false, yFmt: (t) => pct(t, t < .1 && t > 0 ? 1 : 0),
      desc: (pts) => `${nm}: share of stock thrown away rises from ${pct(pts[0].waste)} to ${pct(pts.at(-1).waste)} as more customers are served.`,
    });
    $("#ro-title").textContent = `${nm} · ${POLICY[st.pol]}`;
    $("#ro-sub").textContent = `Tested setting ${st.idx + 1} of ${pts.length}`;
    $("#ro-fill").innerHTML = `${pct(p.fill)}<small>of customers who wanted it</small>`;
    $("#ro-waste").innerHTML = `${pct(p.waste)}<small>${int(p.wasted_units)} units in 91 days</small>`;
    $("#ro-lost").innerHTML = `${int(p.lost_units)}<small>units customers could not buy</small>`;
    $("#ro-profit").innerHTML = `${aed(p.profit)}<small>3 stores, 91 days</small>`;
    const dp = (p.profit / r.profit - 1) * 100;
    $("#ro-delta").innerHTML = `Against the baseline aiming for 95% (${pct(r.fill)} served in the held-out test): profit <b>${signed(dp)}</b>, waste <b>${signed((p.waste - r.waste) * 100, 1, " pts")}</b>, served <b>${signed((p.fill - r.fill) * 100, 1, " pts")}</b>.`;
    $("#ro-verdict").innerHTML = verdict(pts, hs, b);
    if (rebuildTable) table(pts);
    $$("#sweet-table tbody tr").forEach((tr, i) => tr.classList.toggle("sel", i === st.idx));
  }
  function verdict(pts, hs, b) {
    const nm = NAMES[st.sku];
    const un = D.unattainable.filter((u) => u.sku === st.sku && u.policy === st.pol);
    if (un.length) return `<b>This rule cannot reach the targets on ${nm.toLowerCase()}.</b> Even at its most generous setting it served about ${pct(hs[0].fill, 0)} of customers, which is why the planned comparison was inconclusive.`;
    if (st.pol === "P0" && st.sku === "daily_bread") return `<b>For bread, the highest tested profit sits at ${pct(b.fill, 0)} served</b>, well below a 95% target. Profit was still rising at the lowest setting tested reliably, so this is the best tested point, not a proven optimum.`;
    if (b.fill >= .97) return `<b>For ${nm.toLowerCase()}, profit keeps rising as more customers are served.</b> With several days of life, little is thrown away, so a high target pays.`;
    return `<b>For ${nm.toLowerCase()}, profit is close to flat around a 95% target.</b> The highest tested profit is at ${pct(b.fill, 0)} served, within a few percent of the 95% result.`;
  }
  function table(pts) {
    const t = $("#sweet-table"); clear(t);
    const hd = el("tr", {}, el("thead", {}, t));
    ["Customers served", "Thrown away", "Units thrown away", "Sales missed (units)", "Profit (AED)", "Safety setting"].forEach((h) => el("th", { scope: "col", text: h }, hd));
    const tb = el("tbody", {}, t);
    pts.forEach((p) => { const tr = el("tr", {}, tb); [pct(p.fill), pct(p.waste), int(p.wasted_units), int(p.lost_units), int(p.profit), p.alpha.toFixed(3)].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr)); });
    const cap = el("caption", { class: "sr", text: `${NAMES[st.sku]}, ${POLICY[st.pol]}: every tested setting, version 1 model, 3 stores, calibration runs 1–30` }, t); t.prepend(cap);
  }
  draw();
  return { draw };
}

// ---------- E. bread ----------
function breadSection() {
  const h = D.holdout.daily_bread.P0["0.95"], pts = D.curves.daily_bread.P0, b = bestPoint(pts);
  $("#bf-waste").textContent = pct(h.waste, 0);
  const others = ORDER.filter((s) => s !== "daily_bread").map((s) => D.holdout[s].P0["0.95"].waste);
  $("#bf-waste-p").textContent = `Held-out test, 100 runs, ${pct(h.fill)} of customers served. The other five products threw away between ${pct(Math.min(...others), 0)} and ${pct(Math.max(...others), 1)} at the same target.`;
  const gain = (b.profit / h.profit - 1) * 100;
  $("#bf-gain").textContent = `+${gain.toFixed(0)}%`;
  $("#bf-gain-p").textContent = `${aed(b.profit)} at ${pct(b.fill, 0)} served, against ${aed(h.profit)} when aiming for 95%. Waste falls to ${pct(b.waste, 0)}; about ${int(b.lost_units - h.lost_units)} more loaves of demand go unserved over 91 days.`;
  const cr = (P => (P.price_aed - P.cost_aed) / (P.price_aed - P.cost_aed + P.cost_aed + D.disposal_aed))(D.skus.daily_bread);
  $("#bf-cr").textContent = cr.toFixed(2);
  // versions chart
  const v1 = D.bread_versions.v1.filter((r) => r.alpha > .5 + 1e-9), v2 = D.bread_versions.v2;
  const svg = $("#chart-versions"), host = svg.parentElement, W = Math.max(300, host.clientWidth), small = W < 520, H = small ? 250 : 290;
  const m = { l: small ? 50 : 60, r: small ? 16 : 88, t: 16, b: 34 };
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
  [...svg.children].forEach((c) => c.tagName !== "desc" && c.remove());
  const all = [...v1, ...v2], f = (r) => r.fill, pr = (r) => r.contribution_per_seed_3_stores;
  const x = scale(Math.min(...all.map(f)) - .01, Math.max(...all.map(f)) + .01, m.l, W - m.r);
  const y = scale(Math.min(...all.map(pr)) * .85, Math.max(...all.map(pr)) * 1.08, H - m.b, m.t);
  axes(svg, x, y, W, H, m, (t) => `${(t / 1000).toFixed(0)}k`, (t) => pct(t, 0), niceTicks(Math.min(...all.map(f)) - .01, Math.max(...all.map(f)) + .01, small ? 4 : 6), niceTicks(Math.min(...all.map(pr)) * .85, Math.max(...all.map(pr)) * 1.08, 4));
  const series = [{ rows: v1, name: "Version 1 · published", stroke: C.forest, shape: "circle", dash: "" }, { rows: v2, name: "Version 2 check", stroke: C.charcoal, shape: "square", dash: "6 4" }];
  const lg = $("#ver-legend"); clear(lg);
  series.forEach((s) => {
    legendItem(lg, s.shape, s.name, { fill: "#fff", stroke: s.stroke, line: true, dash: s.dash });
    el("path", { d: s.rows.map((r, i) => `${i ? "L" : "M"}${x(f(r))},${y(pr(r))}`).join(""), fill: "none", stroke: s.stroke, "stroke-width": 2, "stroke-dasharray": s.dash }, svg);
    s.rows.forEach((r) => marker(svg, s.shape, x(f(r)), y(pr(r)), 4, { fill: "#fff", stroke: s.stroke, "stroke-width": 2 }));
    if (!small) { const e = s.rows.at(-1); el("text", { x: x(f(e)) + 8, y: y(pr(e)) + (s === series[0] ? -6 : 14), class: "lbl halo", text: s === series[0] ? "Version 1" : "Version 2" }, svg); }
  });
  el("text", { x: W - m.r, y: H - 2, "text-anchor": "end", text: "Customers served →" }, svg);
  const tip = $("#tip-versions");
  const hit = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" }, svg);
  hit.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * (W / r.width);
    let best = null; series.forEach((s) => s.rows.forEach((row) => { const d = Math.abs(x(f(row)) - px); if (!best || d < best.d) best = { d, row, s }; }));
    tip.innerHTML = `${best.s.name}<br>${pct(f(best.row))} served · ${pct(best.row.waste_rate)} thrown away<br>${aed(pr(best.row))} profit`;
    tip.style.left = `${(x(f(best.row)) / W) * r.width}px`; tip.style.top = `${(y(pr(best.row)) / H) * r.height}px`; tip.classList.add("on");
  });
  hit.addEventListener("pointerleave", () => tip.classList.remove("on"));
  const b1 = v1.reduce((a, r) => (pr(r) > pr(a) ? r : a)), b2 = v2.reduce((a, r) => (pr(r) > pr(a) ? r : a));
  $("#chart-versions-desc").textContent = `Bread profit against customers served for two model versions. Version 1 peaks at ${pct(f(b1), 0)} served (${aed(pr(b1))}); version 2 peaks at ${pct(f(b2), 0)} served (${aed(pr(b2))}), at the edge of the tested range.`;
  const t = $("#ver-table"); clear(t);
  const hd = el("tr", {}, el("thead", {}, t)); ["Safety setting", "V1 served", "V1 thrown away", "V1 profit", "V2 served", "V2 thrown away", "V2 profit"].forEach((h) => el("th", { scope: "col", text: h }, hd));
  const tb = el("tbody", {}, t);
  v2.forEach((r2) => { const r1 = D.bread_versions.v1.find((r) => Math.abs(r.alpha - r2.alpha) < 1e-9); const tr = el("tr", {}, tb);
    [r2.alpha.toFixed(2), r1.alpha > .5 + 1e-9 ? pct(r1.fill) : "left out*", r1.alpha > .5 + 1e-9 ? pct(r1.waste_rate) : "–", r1.alpha > .5 + 1e-9 ? int(pr(r1)) : "–", pct(r2.fill), pct(r2.waste_rate), int(pr(r2))].forEach((v, j) => el(j ? "td" : "th", j ? { text: v } : { text: v, scope: "row" }, tr)); });
  const cap = el("caption", { class: "small muted", style: "caption-side:bottom;text-align:left;padding-top:6px", text: "Calibration runs 1–30, P0 baseline, 3 stores, AED per 91 days. *Version 1 at α 0.50 is distorted by its empty-store start and left out." }, t);
}

// ---------- F. findings ----------
function findings() {
  const H = D.hypotheses, host = $("#finding-cards"); clear(host);
  const ci = (h, k = 100) => `${(h.ci95_unadjusted[0] * k).toFixed(2)} to ${(h.ci95_unadjusted[1] * k).toFixed(2)}`.replace(/-/g, "\u2212");
  const cards = [
    { id: "H2", cls: "inconclusive", status: "Inconclusive", q: "Does a freshness cap cut waste?",
      p: `Across all six products the freshness cap threw away ${Math.abs(H.H2.estimate * 100).toFixed(1)} points less stock than the baseline. But it served only ${pct(H.H2.achieved_fill.P2b)} of customers against ${pct(H.H2.achieved_fill.P0)}. Ordering less always wastes less, so the test cannot credit the rule.`,
      fine: `Planned test H2 · 100 runs · waste difference ${ci(H.H2)} pts (95% interval) · service gap ${Math.abs(H.H2.achieved_fill.difference_pp).toFixed(1)} pts, limit 0.5` },
    { id: "H4", cls: "small-effect", status: "Real but tiny", q: "Does correcting for empty-shelf hours help?",
      p: `This one was a fair test: both rules served ${pct(H.H4.achieved_fill.P0)} of customers. Correcting the forecast for hours when the shelf was empty changed waste by just ${(H.H4.estimate * 100).toFixed(2)} points, far below the 1-point bar for a meaningful effect.`,
      fine: `Planned test H4 · 100 runs · difference ${ci(H.H4)} pts (95% interval) · adjusted p = ${H.H4.p_holm.toFixed(3)}` },
    { id: "H6", cls: "inconclusive", status: "Inconclusive", q: "Does combining both ideas raise profit?",
      p: `The combined rule earned ${(H.H6.estimate * 100).toFixed(1)}% more than the freshness cap alone, but it also served more customers: ${pct(H.H6.achieved_fill.P3)} against ${pct(H.H6.achieved_fill.P2b)}. The extra profit could simply come from selling more.`,
      fine: `Planned test H6 · 100 runs · profit difference ${ci(H.H6)}% (95% interval) · service gap ${Math.abs(H.H6.achieved_fill.difference_pp).toFixed(1)} pts, limit 0.5` },
  ];
  cards.forEach((c) => {
    const a = el("article", { class: "finding fade in" }, host);
    const s = el("span", { class: `status ${c.cls}` }, a);
    s.innerHTML = (c.cls === "inconclusive" ? `<svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h.01" fill="none" stroke="currentColor" stroke-width="2"/></svg>` : `<svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l4 4 10-10" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>`) + c.status;
    el("h3", { text: c.q }, a); el("p", { text: c.p }, a); el("p", { class: "fine", text: c.fine }, a);
  });
  const bars = $("#unmatched-bars"); clear(bars);
  ["P0", "P1", "P3", "P2b"].forEach((p) => {
    const h = D.holdout.daily_bread[p]["0.95"], row = el("div", { class: "cbar" }, bars);
    el("span", { text: POLICY[p] === "Demand-adjusted plus freshness cap" ? "Combined" : POLICY[p] }, row);
    const tr = el("div", { class: "track", role: "img", "aria-label": `${POLICY[p]}: ${pct(h.fill)} of bread customers served against a 95% target` }, row);
    const bar = el("div", { class: `bar${h.fill < .945 ? " short" : ""}` }, tr); bar.style.width = `${h.fill * 100}%`;
    const tg = el("div", { class: "target" }, tr); tg.style.left = "95%";
    el("b", { text: pct(h.fill, 1) }, row);
  });
}
