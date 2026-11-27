import { load, esc } from "./util.js";
import { renderExhibition } from "./exhibition.js";
import { renderStockout } from "./stockout.js";
import { renderClock } from "./clock.js";
import { renderStudio } from "./studio.js";
import { renderFrontier } from "./frontier.js";
import { renderEvidence } from "./evidence.js";

const ROUTES = { "exhibition": renderExhibition, "stockout-hours": renderStockout, "freshness-clock": renderClock,
  "planning-studio": renderStudio, "frontier": renderFrontier, "evidence": renderEvidence };
const rendered = new Set();

async function route() {
  const id = (location.hash || "#exhibition").slice(1);
  const key = ROUTES[id] ? id : "exhibition";
  document.querySelectorAll(".view").forEach(v => { v.hidden = v.dataset.view !== key; });
  document.querySelectorAll(".nav a").forEach(a => a.toggleAttribute("aria-current", a.dataset.route === key) || (a.dataset.route === key && a.setAttribute("aria-current", "page")));
  document.querySelectorAll(".nav a").forEach(a => { if (a.dataset.route === key) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  const view = document.getElementById(`view-${key}`);
  if (!rendered.has(key)) {
    rendered.add(key);
    try { await ROUTES[key](view); }
    catch (e) { view.innerHTML = `<div class="pending"><h3>Could not load this workspace</h3><p>${esc(e.message)}</p></div>`; }
  }
  if (location.hash) document.getElementById("main").focus({ preventScroll: true });
}

async function init() {
  try {
    const st = await load("status.json");
    const b = document.getElementById("mode-banner");
    if (st.banner) { b.hidden = false; b.textContent = st.banner; document.body.dataset.mode = st.mode; }
  } catch (e) {
    const b = document.getElementById("mode-banner"); b.hidden = false; b.textContent = "Data files missing — run ./bis build.";
  }
  window.addEventListener("hashchange", route);
  route();
}
init();
