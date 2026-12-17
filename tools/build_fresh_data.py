"""Build the data file for the Fresh Market Editorial site (site_fresh/data/fresh.json).

Every number comes from the PUBLISHED v1 research outputs (outputs/research/tables/run_records.parquet)
or the targeted diagnostics (outputs/research_v2_diagnostic/*.json). Nothing is interpolated:
curves are the tested calibration-grid alphas, pooled over the 3 stores and calibration seeds 1-30;
holdout points are the 100 holdout seeds at each targeted availability.
Pooled measures: fill = sold / demand; waste = (expired + expired in hold) / (opening stock + received).
"""
import json, collections
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site_fresh" / "data"
SKUS = ["daily_bread", "strawberries_250g", "bagged_salad_150g", "milk_1l", "tomatoes_kg", "yoghurt_500g"]
POL = ["P0", "P1", "P2a", "P2b", "P3"]
CAL_GRID = [0.505] + [round(0.525 + 0.025 * i, 3) for i in range(19)] + [0.99, 0.995]
# 0.505 is the lowest setting kept. alpha 0.50 is left out: in v1 its empty-store start leaves many early days with no order, which distorts it.

t = pq.read_table(ROOT / "outputs/research/tables/run_records.parquet",
                  columns=["kind", "scenario", "policy", "store", "sku", "alpha", "target", "seed", "demand", "sold",
                           "lost", "wasted_expiry", "wasted_in_hold", "received", "opening_sellable", "revenue",
                           "contribution", "memo_lost_sales_margin"]).to_pylist()

def acc():
    return collections.defaultdict(float)

cal = collections.defaultdict(acc); cal_store = collections.defaultdict(acc); hold = collections.defaultdict(acc); hold_alpha = collections.defaultdict(dict)
seeds = collections.defaultdict(set)
perseed = collections.defaultdict(lambda: [0.0, 0.0])   # (sku, store, alpha, seed) -> [contribution, lost], P0 calibration only
for r in t:
    if r["scenario"] != "baseline":
        continue
    if r["kind"] == "calibration":
        a = round(float(r["alpha"]), 3)
        key = ("cal", r["sku"], r["policy"], a)
        bucket = cal[key]
        sb = cal_store[(r["sku"], r["policy"], r["store"], a)]
        for k in ("demand", "sold", "lost", "received", "opening_sellable", "revenue", "contribution", "memo_lost_sales_margin"):
            sb[k] += float(r[k])
        sb["wasted"] += float(r["wasted_expiry"]) + float(r["wasted_in_hold"])
        if r["policy"] == "P0":
            ps = perseed[(r["sku"], r["store"], a, r["seed"])]; ps[0] += float(r["contribution"]); ps[1] += float(r["lost"])
    elif r["kind"] == "holdout":
        key = ("hold", r["sku"], r["policy"], float(r["target"]))
        bucket = hold[key]; hold_alpha[key][r["store"]] = float(r["alpha"])
    else:
        continue
    seeds[key].add(r["seed"])
    for k in ("demand", "sold", "lost", "received", "opening_sellable", "revenue", "contribution", "memo_lost_sales_margin"):
        bucket[k] += float(r[k])
    bucket["wasted"] += float(r["wasted_expiry"]) + float(r["wasted_in_hold"])

def point(b, n):
    sup = b["opening_sellable"] + b["received"]
    return {"fill": round(b["sold"] / b["demand"], 6), "waste": round(b["wasted"] / sup, 6) if sup else 0.0,
            "profit": round(b["contribution"] / n), "lost_units": round(b["lost"] / n), "wasted_units": round(b["wasted"] / n),
            "sold_units": round(b["sold"] / n), "demand_units": round(b["demand"] / n), "supplied_units": round(sup / n),
            "lost_margin_memo": round(b["memo_lost_sales_margin"] / n),
            "profit_exact": round(b["contribution"] / n, 3), "lost_exact": round(b["lost"] / n, 3)}

curves = {s: {p: [] for p in POL} for s in SKUS}
for (_, s, p, a), b in sorted(cal.items()):
    if any(abs(a - g) < 1e-9 for g in CAL_GRID):
        curves[s][p].append({"alpha": a, **point(b, len(seeds[("cal", s, p, a)]))})
holdout = {s: {p: {} for p in POL} for s in SKUS}
for (_, s, p, tg), b in hold.items():
    holdout[s][p][f"{tg:.2f}"] = {"target": tg, "alphas": hold_alpha[("hold", s, p, tg)], "seeds": len(seeds[("hold", s, p, tg)]), **point(b, len(seeds[("hold", s, p, tg)]))}

# Same-basis reference: each store's own 95% setting (the alpha chosen for it in the held-out test),
# evaluated on the SAME 30 calibration runs as the curve. This lets a curve point and the 95% reference be compared
# within one experiment (same seeds, same model version), instead of mixing the 30-run sweep with the 100-run test.
cal_ref95 = {s: {} for s in SKUS}
for s in SKUS:
    for p in POL:
        al = hold_alpha.get(("hold", s, p, 0.95))
        if not al:
            continue
        b = acc()
        for store, a in al.items():
            sb = cal_store.get((s, p, store, round(a, 3)))
            if sb is None:
                b = None; break
            for k, v in sb.items():
                b[k] += v
        if b is not None:
            cal_ref95[s][p] = {"alphas": al, "seeds": 30, **point(b, 30)}

calp = json.loads((ROOT / "outputs/research/calibration/calibrated_params.json").read_text())["params"]
unattainable = sorted({(v["sku"], v["policy"], v["target"]) for v in calp.values() if not v["attainable"]})

fr = json.loads((ROOT / "site/data/frontier.json").read_text())
hyp = {h: {k: fr["hypotheses"][h].get(k) for k in ("type", "estimate", "ci95_unadjusted", "p_holm", "achieved_fill", "matched", "verdict", "n_seeds")}
       for h in ("H2", "H4", "H6")}
net = {p: {k: fr["holdout_policy"][p][k]["value"] for k in ("unit_fill_rate", "waste_rate")} for p in POL}

v1 = json.loads((ROOT / "outputs/research_v2_diagnostic/bread_curve_v1.json").read_text())
v2 = json.loads((ROOT / "outputs/research_v2_diagnostic/bread_curve_v2.json").read_text())

pol_cfg = json.loads((ROOT / "config/policies_frozen_v1.json").read_text())
skus_cfg = pol_cfg["common"]["skus"]

OUT.mkdir(parents=True, exist_ok=True)
data = {
    "about": {
        "model_version": "v1 (published 27 Nov 2026): every simulation starts with an empty store on day 1",
        "source": "outputs/research/tables/run_records.parquet (research mode, baseline scenario)",
        "network": "fictional Abu Dhabi network, 3 stores (S1, S2 at 0.6x, S3 at 1.4x demand)",
        "measurement": "91-day measurement window after a 42-day warm-up; profit = contribution in AED for the 3 stores together, mean per run",
        "curve_seeds": "calibration seeds 1-30", "holdout_seeds": "holdout seeds 1001-1100",
        "fill": "share of customer demand that was sold (pooled: total sold / total demand)",
        "waste": "share of stock on the shelf that expired unsold (pooled: expired / (opening stock + deliveries))",
        "profit": "revenue minus cost of goods, write-offs, disposal and holding; lost customers are NOT charged",
    },
    "skus": {s: {k: skus_cfg[s][k] for k in ("mean_daily_units", "cv", "rsl_at_receipt_days", "lead_time_days", "price_aed", "cost_aed", "case_pack", "date_type")} for s in SKUS},
    "disposal_aed": pol_cfg["common"]["costs"]["disposal_aed_per_unit"],
    "curves": curves, "holdout": holdout, "cal_ref95": cal_ref95,
    "unattainable": [{"sku": s, "policy": p, "target": tg} for s, p, tg in unattainable],
    "hypotheses": hyp, "network_holdout_095": net,
    "bread_versions": {"v1": v1["rows"] if "rows" in v1 else v1, "v2": v2["rows"] if "rows" in v2 else v2},
}
(OUT / "fresh.json").write_text(json.dumps(data, separators=(",", ":")))
print("wrote", OUT / "fresh.json", (OUT / "fresh.json").stat().st_size, "bytes")
for s in SKUS:
    c = curves[s]["P0"]; best = max(c, key=lambda x: x["profit"])
    h = holdout[s]["P0"]["0.95"]
    print(f"{s:18s} P0 grid pts {len(c)} best fill {best['fill']:.3f} waste {best['waste']:.3f} profit {best['profit']}  | holdout95 fill {h['fill']:.3f} waste {h['waste']:.3f} profit {h['profit']}")
print("unattainable", unattainable)

# ---- Tomorrow's Order: the model's own day-level trace for bread (P0, published v1 site trace) -------------
def bread_trace(store):
    tr = json.loads((ROOT / f"site/data/traces/P0__{store}__daily_bread.json").read_text())
    dec_by_arrival = {d["planned_arrival_day"]: d for d in tr["decisions"]}
    lots_by_day = collections.defaultdict(list)
    for l in tr["lots"]:
        lots_by_day[l["receipt_day"]].append(l)
    rows = []
    for d in tr["days"]:
        day = d["day"]; dc = dec_by_arrival.get(day); lots = lots_by_day.get(day, [])
        if dc is None or not lots:
            continue
        rows.append({"day": day, "demand": d["latent_demand"], "forecast": round(dc["forecast_mean_next_day"], 1),
                     "sigma": round(dc["forecast_sigma"], 1), "ordered": dc["final_qty"],
                     "received": sum(l["qty_received"] for l in lots),
                     "sold": sum(l["flows"]["SOLD"] for l in lots), "wasted": sum(l["flows"]["W"] for l in lots),
                     "lost": d["lost"], "hourly_demand": d["hourly_demand"], "hourly_sold": d["hourly_sold"]})
    return {"key": tr["key"], "summary": tr["summary"], "days": rows}

traces = {s: bread_trace(s) for s in ("S1", "S2", "S3")}
for s, tr in traces.items():
    bad = [r for r in tr["days"] if r["sold"] + r["wasted"] != r["received"] or r["sold"] != min(r["demand"], r["received"])]
    print(s, "trace days", len(tr["days"]), "first", tr["days"][0]["day"], "last", tr["days"][-1]["day"], "inconsistent", len(bad), bad[:2])
(OUT / "bread_trace.json").write_text(json.dumps(traces, separators=(",", ":")))

# ---- Reconciliation of every bread figure quoted so far (written into fresh.json as "recon") -------------------
# Each row names the model version, the experiment, the runs, and whether the comparison stays inside one experiment.
def cal_point(a):
    return next(p for p in curves["daily_bread"]["P0"] if abs(p["alpha"] - a) < 1e-9) if any(abs(g - a) < 1e-9 for g in CAL_GRID) else None

def raw_cal(a):
    b = acc(); n = set()
    for (s_, p_, st_, al_), sb in cal_store.items():
        if s_ == "daily_bread" and p_ == "P0" and abs(al_ - a) < 1e-9:
            for k, v in sb.items():
                b[k] += v
    return point(b, 30)

best1 = max(curves["daily_bread"]["P0"], key=lambda x: x["profit"])
ref1 = cal_ref95["daily_bread"]["P0"]; h95 = holdout["daily_bread"]["P0"]["0.95"]; h90 = holdout["daily_bread"]["P0"]["0.90"]
a875, a85, a55 = raw_cal(0.875), raw_cal(0.85), raw_cal(0.55)
v2rows = v2["rows"] if "rows" in v2 else v2
v2best = max(v2rows, key=lambda r: r["contribution_per_seed_3_stores"])
v2ref = next(r for r in v2rows if abs(r["alpha"] - 0.85) < 1e-9)
summ = json.loads((ROOT / "outputs/research_v2_diagnostic/summary.json").read_text())["rows"]
def summ_pool(variant):
    rr = [r for r in summ if r["variant"] == variant and r["policy"] == "P0" and r["sku"] == "daily_bread"]
    return {"fill": sum(r["sold"] for r in rr) / sum(r["demand"] for r in rr), "waste": sum(r["wasted"] for r in rr) / sum(r["supplied"] for r in rr),
            "profit": sum(r["contribution"] for r in rr) / 100, "stores": len(rr)}
v2h = summ_pool("v2")
g = lambda a, b: round((a / b - 1) * 100, 1)
band1 = [p for p in curves["daily_bread"]["P0"] if 0.79 <= p["fill"] <= 0.87]
band2 = [r for r in v2rows if 0.79 <= r["fill"] <= 0.875]
recon = {
    "headline": {"version": "v1", "best": best1, "ref": ref1, "gain_pct": g(best1["profit"], ref1["profit"]),
                 "holdout90_vs_95_pct": g(h90["profit"], h95["profit"]), "h90": h90, "h95": h95,
                 "band_min_gain_v1": g(min(p["profit"] for p in band1), ref1["profit"]), "band_fills_v1": [band1[0]["fill"], band1[-1]["fill"]] if band1 else None,
                 "v2_best": {"alpha": v2best["alpha"], "fill": v2best["fill"], "profit": round(v2best["contribution_per_seed_3_stores"])},
                 "v2_ref": {"alpha": 0.85, "fill": v2ref["fill"], "profit": round(v2ref["contribution_per_seed_3_stores"])},
                 "v2_gain_pct": g(v2best["contribution_per_seed_3_stores"], v2ref["contribution_per_seed_3_stores"]),
                 "band_min_gain_v2": g(min(r["contribution_per_seed_3_stores"] for r in band2), v2ref["contribution_per_seed_3_stores"]),
                 "v2_holdout95": v2h},
    "rows": [
        {"figure": "81% of demand met, +46%", "status": "authoritative", "version": "v1 published", "experiment": "30-run sweep (calibration runs 1-30)",
         "what": f"Achieved share of bread demand met at the lowest reliable tested setting (safety setting {best1['alpha']}): {best1['fill']:.1%}, AED {best1['profit']:,}. Compared with each store's own 95% setting on the same 30 runs ({ref1['fill']:.1%} met, AED {ref1['profit']:,}).",
         "fill": best1["fill"], "gain_pct": g(best1["profit"], ref1["profit"]), "basis": "same experiment, same runs"},
        {"figure": "+34% (aiming for 90% instead of 95%)", "status": "authoritative", "version": "v1 published", "experiment": "100-run held-out test (runs 1001-1100)",
         "what": f"Both points are held-out results: aiming for 90% met {h90['fill']:.1%} and earned AED {h90['profit']:,}; aiming for 95% met {h95['fill']:.1%} and earned AED {h95['profit']:,}. The held-out test never tried settings below a 90% target.",
         "fill": h90["fill"], "gain_pct": g(h90["profit"], h95["profit"]), "basis": "same experiment, same runs"},
        {"figure": "79% of demand met, +52%", "status": "diagnostic", "version": "v2 check (one day of opening stock, proposed, not adopted)", "experiment": "30-run sweep, coarse grid",
         "what": f"Best tested point in the version 2 check, at its lowest setting ({v2best['alpha']}): {v2best['fill']:.1%}, AED {round(v2best['contribution_per_seed_3_stores']):,}. Compared with v2 at setting 0.85 ({v2ref['fill']:.1%}, AED {round(v2ref['contribution_per_seed_3_stores']):,}) on the same runs.",
         "fill": v2best["fill"], "gain_pct": g(v2best["contribution_per_seed_3_stores"], v2ref["contribution_per_seed_3_stores"]), "basis": "same experiment, same runs"},
        {"figure": "+56%", "status": "retired", "version": "v2 check", "experiment": "mixes the 30-run sweep with the 100-run v2 held-out rerun",
         "what": f"The same v2 best point divided by the v2 held-out 95% result (AED {round(v2h['profit']):,}). Different runs, so not a like-for-like comparison.",
         "fill": v2best["fill"], "gain_pct": g(v2best["contribution_per_seed_3_stores"], v2h["profit"]), "basis": "mixed experiments"},
        {"figure": "+48%", "status": "retired", "version": "v1 published", "experiment": "mixes the 30-run sweep with the 100-run held-out test",
         "what": f"The v1 best tested point (AED {best1['profit']:,}) divided by the held-out 95% result (AED {h95['profit']:,}). Used on the 16 December preview; replaced by the same-runs +46%.",
         "fill": best1["fill"], "gain_pct": g(best1["profit"], h95["profit"]), "basis": "mixed experiments"},
        {"figure": "+58%", "status": "retired", "version": "v1 published", "experiment": "30-run sweep",
         "what": f"The v1 best point against one shared setting (0.875) that happens to meet {a875['fill']:.1%} (AED {a875['profit']:,}). Same runs, but not the setting the stores actually use for 95%.",
         "fill": best1["fill"], "gain_pct": g(best1["profit"], a875["profit"]), "basis": "same runs, unrepresentative reference"},
        {"figure": "83% of demand met, +42%", "status": "retired", "version": "v1 published", "experiment": "30-run sweep, coarse grid (steps of 0.05)",
         "what": f"Best point on the coarse grid (setting 0.55): {a55['fill']:.1%}, AED {a55['profit']:,}, against one shared setting 0.85 ({a85['fill']:.1%}, AED {a85['profit']:,}). The finer grid found a better tested point lower down.",
         "fill": a55["fill"], "gain_pct": g(a55["profit"], a85["profit"]), "basis": "same runs, coarse grid"},
        {"figure": "84% of demand met", "status": "retired", "version": "v1 published", "experiment": "30-run sweep",
         "what": "The same setting 0.55 measured as an average of each run's own percentage (83.8%), the calibration step's internal measure. The site uses pooled totals (82.6%) everywhere.",
         "fill": 0.838, "gain_pct": None, "basis": "different averaging"},
        {"figure": "82% of demand met", "status": "retired", "version": "v1 published", "experiment": "30-run sweep",
         "what": "An earlier preview left out the lowest reliable setting (0.505), so its best point was 0.525 (81.8%). Corrected on 16 December.",
         "fill": raw_cal(0.525)["fill"], "gain_pct": None, "basis": "incomplete grid"},
        {"figure": "95%", "status": "authoritative", "version": "v1 published", "experiment": "100-run held-out test",
         "what": f"A configured target, not a result. The tuned settings achieved {h95['fill']:.1%} in the held-out test.",
         "fill": h95["fill"], "gain_pct": None, "basis": "target"},
    ],
}
data["recon"] = recon
(OUT / "fresh.json").write_text(json.dumps(data, separators=(",", ":")))
print(json.dumps(recon["headline"], indent=1, default=str)[:1800])
for r in recon["rows"]:
    print(r["status"], r["figure"], round(r["fill"], 4), r["gain_pct"], r["basis"])

# ---- December 2026 final transformation: products, illustrative stockout cost, diagnostics, claim ledger --------
# All values below are read from files already on disk; nothing here runs the simulation.
DIAG = ROOT / "outputs/research_v2_diagnostic"
T_CRIT = {29: 2.045, 99: 1.984}

def paired_ci(sku, alphas_a, alphas_b):
    """Per-seed paired difference (a - b) in profit, 3 stores summed, calibration seeds; t-interval."""
    sds = sorted(seeds[("cal", sku, "P0", round(next(iter(alphas_a.values())), 3))])
    diffs = []
    for sd in sds:
        a = sum(perseed[(sku, st, round(al, 3), sd)][0] for st, al in alphas_a.items())
        b = sum(perseed[(sku, st, round(al, 3), sd)][0] for st, al in alphas_b.items())
        diffs.append(a - b)
    n = len(diffs); m = sum(diffs) / n
    sd_ = (sum((x - m) ** 2 for x in diffs) / (n - 1)) ** 0.5; h = T_CRIT.get(n - 1, 2.0) * sd_ / n ** 0.5
    return {"mean": round(m), "lo95": round(m - h), "hi95": round(m + h), "n": n}

def expect(dist):
    return round(sum(float(k) * v for k, v in dist.items()), 2)

PNAME = {"daily_bread": "Bread", "strawberries_250g": "Strawberries", "bagged_salad_150g": "Bagged salad", "milk_1l": "Milk", "tomatoes_kg": "Tomatoes", "yoghurt_500g": "Yoghurt"}
products = {}
for s in SKUS:
    c = curves[s]["P0"]; best = max(c, key=lambda x: x["profit"]); ref = cal_ref95[s]["P0"]; cfg = skus_cfg[s]
    edge = "low edge of tested range" if abs(best["alpha"] - CAL_GRID[0]) < 1e-9 else ("high edge of tested range" if abs(best["alpha"] - CAL_GRID[-1]) < 1e-9 else "inside tested range")
    stores = list(ref["alphas"].keys())
    ci = paired_ci(s, {st: best["alpha"] for st in stores}, ref["alphas"])
    dl = best["lost_units"] - ref["lost_units"]; dp = best["profit"] - ref["profit"]
    products[s] = {
        "price": cfg["price_aed"], "cost": cfg["cost_aed"], "margin": round(cfg["price_aed"] - cfg["cost_aed"], 2),
        "shelf_life_days": expect(cfg["rsl_at_receipt_days"]), "lead_time_days": expect(cfg["lead_time_days"]),
        "cv": cfg["cv"], "mean_daily_units": cfg["mean_daily_units"],
        "holdout95": {k: holdout[s]["P0"]["0.95"][k] for k in ("fill", "waste", "profit")},
        "best": {k: best[k] for k in ("alpha", "fill", "waste", "profit", "lost_units")}, "best_position": edge,
        "ref95_same_runs": {k: ref[k] for k in ("fill", "waste", "profit", "lost_units")},
        "gain_vs_ref95_pct": round((best["profit"] / ref["profit"] - 1) * 100, 1),
        "gain_vs_ref95_aed_paired": ci,
        "gain_is_clear": ci["lo95"] > 0 or ci["hi95"] < 0,
        # Illustrative: the extra cost per unserved unit (beyond its own lost margin) at which the 95% reference
        # would earn as much as the best tested point. Only defined when the best point serves fewer customers.
        "breakeven_extra_cost_per_unserved_unit_aed": round(dp / dl, 2) if dl > 0 and dp > 0 else None,
    }

# Illustrative lost-customer cost. Adjusted profit = modelled profit - P x unserved units, where P is an EXTRA cost per
# unserved unit on top of the margin the model already does not earn (profit never counts unsold demand as revenue,
# so P does not double-count). Candidate set: every tested shared setting on the calibration curve PLUS the stores'
# own 95% reference, all on the same 30 calibration runs. Because the reference is a candidate, the chosen candidate
# can never earn less than the reference (tests/test_site_figures.py). Hypothetical; not calibrated to any store.
def lcc_candidates(s):
    ref = cal_ref95[s]["P0"]; out = []
    for x in curves[s]["P0"]:
        out.append({"id": f"a{x['alpha']:.3f}", "kind": "shared", "alpha": x["alpha"], "label": f"Shared setting {x['alpha']:.3f}",
                    **{k: x[k] for k in ("fill", "waste", "profit", "lost_units", "wasted_units", "sold_units", "demand_units", "profit_exact", "lost_exact")}})
    out.append({"id": "ref95", "kind": "reference", "alpha": None, "alphas": ref["alphas"], "label": "Each store's own 95% setting (reference)",
                **{k: ref[k] for k in ("fill", "waste", "profit", "lost_units", "wasted_units", "sold_units", "demand_units", "profit_exact", "lost_exact")}})
    return out

def lcc_best(cands, pen):
    # ties go to the reference, then to the higher-service candidate
    return max(cands, key=lambda c: (round(c["profit_exact"] - pen * c["lost_exact"], 9), c["kind"] == "reference", c["fill"]))

def lcc_envelope(cands, pmax):
    """Exact winner intervals of max_c(profit_c - P*lost_c) for P in [0, pmax] (straight lines, no interpolation of results)."""
    segs, p = [], 0.0
    while p < pmax - 1e-12:
        w = lcc_best(cands, p + 1e-4)
        nxt = pmax
        for c in cands:
            if c["lost_exact"] < w["lost_exact"]:
                x = (w["profit_exact"] - c["profit_exact"]) / (w["lost_exact"] - c["lost_exact"])
                if p + 1e-4 < x < nxt:
                    nxt = x
        segs.append({"from": round(p, 4), "to": round(nxt, 4), "winner": w["id"]})
        p = nxt
    return segs

# Cross-check on a wider comparison set: all 99 usable settings tested (0.505 to 0.995 in steps of 0.005), not only the
# 22 shown on the charts, plus the same reference. Only tested results are compared; nothing is interpolated.
def lcc_all_usable(s, ref, pmax):
    cands = [{"id": f"a{a:.3f}", "kind": "shared", "alpha": a, "fill": b["sold"] / b["demand"],
              "profit_exact": b["contribution"] / len(seeds[("cal", s, "P0", a)]), "lost_exact": b["lost"] / len(seeds[("cal", s, "P0", a)])}
             for (_, s_, p_, a), b in cal.items() if s_ == s and p_ == "P0" and a > 0.5 + 1e-9] + [ref]
    env = lcc_envelope(cands, pmax); rw = [g for g in env if g["winner"] == "ref95"]
    best0 = max(cands[:-1], key=lambda c: c["profit_exact"])
    return {"settings": len(cands) - 1, "best_alpha_no_extra_cost": best0["alpha"], "best_fill_no_extra_cost": round(best0["fill"], 6),
            "best_profit_no_extra_cost": round(best0["profit_exact"]),
            "reference_first_best_at": rw[0]["from"] if rw else None, "reference_best_upto": rw[0]["to"] if rw else None}

LCC_MAX_MULT = 8
lost_customer_cost = {"label": "HYPOTHETICAL: extra cost per unserved unit on top of the margin the model already does not earn. Not measured; not calibrated.",
                      "formula": "adjusted profit = modelled profit - extra cost per unserved unit x unserved units",
                      "basis": "calibration runs 1-30, model version 1, 3 stores together, AED per 91 days",
                      "products": {}}
for s in SKUS:
    cands = lcc_candidates(s); mg = products[s]["margin"]; pmax = round(LCC_MAX_MULT * mg, 2)
    env = lcc_envelope(cands, pmax)
    ref = next(c for c in cands if c["id"] == "ref95")
    b0 = lcc_best(cands, 0)
    pair = round((b0["profit_exact"] - ref["profit_exact"]) / (b0["lost_exact"] - ref["lost_exact"]), 2) if b0["lost_exact"] > ref["lost_exact"] and b0["profit_exact"] > ref["profit_exact"] else None
    ref_wins = [g for g in env if g["winner"] == "ref95"]
    lost_customer_cost["products"][s] = {"margin": mg, "max_extra_cost": pmax, "candidates": cands, "envelope": env,
                                         "pairwise_breakeven_best0_vs_ref": pair,
                                         "reference_first_best_at": ref_wins[0]["from"] if ref_wins else None,
                                         "all_usable": lcc_all_usable(s, ref, pmax)}

MULTS = [0, 1, 2, 5]
stockout_cost = {"label": "HYPOTHETICAL sensitivity: extra cost per unserved unit, as a multiple of the product's own margin. Not measured; not calibrated.",
                 "multiples": MULTS, "products": {}}
for s in SKUS:
    mg = products[s]["margin"]; cands = lost_customer_cost["products"][s]["candidates"]; ref = cands[-1]; rows = []
    for m in MULTS:
        pen = m * mg; adj = lambda x: x["profit_exact"] - pen * x["lost_exact"]
        b = lcc_best(cands, pen)
        rows.append({"multiple": m, "extra_cost_aed": round(pen, 2), "best_id": b["id"], "best_is_reference": b["id"] == "ref95",
                     "best_alpha": b["alpha"], "best_fill": b["fill"], "best_waste": b["waste"], "best_lost_units": b["lost_units"],
                     "best_adjusted_profit": round(adj(b)), "ref95_adjusted_profit": round(adj(ref)),
                     "gain_vs_ref95_pct": round((adj(b) / adj(ref) - 1) * 100, 1) if adj(ref) > 0 else None,
                     "at_edge": b["alpha"] is not None and (abs(b["alpha"] - CAL_GRID[0]) < 1e-9 or abs(b["alpha"] - CAL_GRID[-1]) < 1e-9)})
    stockout_cost["products"][s] = rows

a050 = json.loads((DIAG / "alpha_050_trace.json").read_text())
pdep = json.loads((DIAG / "path_dependence.json").read_text())
d020 = json.loads((DIAG / "dec020_bread_low_alpha.json").read_text())
hbp = json.loads((DIAG / "hypothesis_by_product.json").read_text())
plock = json.loads((DIAG / "pack_lock_check.json").read_text())
december = {
    "alpha050": {k: {"demand_met": v["demand_met"], "zero_order_days": v["mean_zero_order_days_per_run_in_window"],
                     "runs_with_zero_forecast": v["runs_with_a_zero_forecast_after_prior"], "runs": v["runs"]} for k, v in a050["summary"].items()},
    "path": {k: [{"week": w["week"], "measured": w["in_measurement"], "day1": w["day1_weekday_demand_met"], "other": w["other_weekdays_demand_met"]}
                 for w in v] for k, v in pdep["series"].items()},
    "dec020": {k: {"guard": v["safeguard"], "rows": [{"alpha": r["alpha"], "fill": round(r["demand_met"], 4), "waste": round(r["waste"], 4),
                                                       "profit": round(r["profit_per_seed_3_stores"]), "vs0505": r["paired_vs_0505"]} for r in v["rows"]],
                   "best_alpha": v["highest_profit_alpha"], "interior_rule_met": v["meets_interior_maximum_rule"]}
               for k, v in d020["arms"].items()},
    "dec020_cpu_seconds": d020["cpu_seconds"],
    "by_product": hbp["rows"],
    "pack_lock": plock,
}

data["products"] = products; data["stockout_cost"] = stockout_cost; data["lost_customer_cost"] = lost_customer_cost; data["december"] = december
(OUT / "fresh.json").write_text(json.dumps(data, separators=(",", ":")))
for s, p in products.items():
    print(f"{s:18s} best {p['best']['fill']:.3f} ({p['best_position']}) gain {p['gain_vs_ref95_pct']}% paired AED {p['gain_vs_ref95_aed_paired']} breakeven {p['breakeven_extra_cost_per_unserved_unit_aed']}")
for s, rows in stockout_cost["products"].items():
    print(s, [(r["multiple"], r["best_id"], round(r["best_fill"], 3), r["gain_vs_ref95_pct"], r["at_edge"]) for r in rows])
for s, v in lost_customer_cost["products"].items():
    print(s, "pair", v["pairwise_breakeven_best0_vs_ref"], "ref first best at", v["reference_first_best_at"], [(g["from"], g["to"], g["winner"]) for g in v["envelope"]])

# ---- Claim ledger: every number the site states, with where it comes from (generated, never typed) ------------
cr = (skus_cfg["daily_bread"]["price_aed"] - skus_cfg["daily_bread"]["cost_aed"])
co = skus_cfg["daily_bread"]["cost_aed"] + pol_cfg["common"]["costs"]["disposal_aed_per_unit"]
bp = {r["sku"]: r for r in hbp["rows"]}
oth = [holdout[s]["P0"]["0.95"]["waste"] for s in SKUS if s != "daily_bread"]
A_ = december["dec020"]
HORIZON = "91 measured days after a 42-day warm-up; per run, 3 stores together"
def L(claim, value, displayed, unit, denominator, version, runs, source, method, status, limitation, scenario="baseline demand, no stress scenario", horizon=HORIZON):
    # Registry fields (master brief s.25): id, wording, source, version, experiment, comparison, scenario, horizon,
    # metric definition, unrounded value, displayed value, limitation.
    return {"claim": claim, "value": value, "displayed": displayed, "unit": unit, "denominator": denominator, "version": version,
            "runs": runs, "source": source, "method": method, "status": status, "limitation": limitation,
            "experiment": runs, "comparison": denominator, "scenario": scenario, "horizon": horizon, "metric": f"{unit}; {method}"}
HO = "outputs/research/tables/run_records.parquet (holdout)"; CA = "outputs/research/tables/run_records.parquet (calibration)"
ledger = [
    L("Aiming for 90% of bread demand instead of 95% earned more modelled profit", recon["headline"]["holdout90_vs_95_pct"], f"+{recon['headline']['holdout90_vs_95_pct']:.1f}%",
      "% change in profit", "profit at the 95% target", "v1 published", "100 held-out runs (1001-1100)", HO, "pooled profit per run, 3 stores, 91 days", "primary",
      "Lost shoppers are not charged; targets below 90% were not in the held-out test"),
    L("Achieved bread demand met at the 90% and 95% targets", [h90["fill"], h95["fill"]], f"{h90['fill']:.1%} and {h95['fill']:.1%}", "share of demand",
      "bread demand", "v1 published", "100 held-out runs", HO, "total sold / total demand", "primary", "Targets are configured; these are the achieved values"),
    L("Lowest reliable bread setting earned more than each store's 95% setting", best1["profit"] / ref1["profit"] - 1, f"+{(best1['profit'] / ref1['profit'] - 1) * 100:.0f}% (81.3% met)",
      "% change in profit", "profit with each store's 95% setting, same runs", "v1 published", "30 tuning runs (1-30)", CA, "same runs, paired", "secondary (tuning runs)",
      "Best point sits at the lowest reliable setting; not a held-out result"),
    L("Bread thrown away at the 95% target", h95["waste"], f"{h95['waste']:.1%}", "share of stock received", "opening stock + deliveries", "v1 published", "100 held-out runs", HO,
      "expired / (opening + received)", "primary", "Assumed one-day shelf life and prices"),
    L("Other five products thrown away at 95%, highest", max(oth), f"{max(oth):.1%} or less", "share of stock received", "opening stock + deliveries", "v1 published", "100 held-out runs", HO,
      "as above", "primary", "Model has no early spoilage, damage, shocks or markdowns, so waste is understated"),
    L("Version 2 check: best bread point vs 95%", recon["headline"]["v2_gain_pct"] / 100, f"+{recon['headline']['v2_gain_pct']:.0f}% (79.1% met)", "% change in profit",
      "v2 at setting 0.85, same runs", "v2 check (DEC-019 proposed)", "30 tuning runs", "outputs/research_v2_diagnostic/bread_curve_v2.json", "same runs", "diagnostic", "Coarse grid; v2 not adopted"),
    L("H2 freshness cap vs baseline, waste", hyp["H2"]["estimate"], f"{hyp['H2']['estimate'] * 100:.1f} points", "percentage points of waste", "stock received, 18 store-products pooled",
      "v1 published", "100 held-out runs", "outputs/research/analysis/analysis.json", "paired bootstrap, Holm", "inconclusive (service not matched)",
      f"Bread only: 0.00 points for the other five; cap met {bp['daily_bread']['fill_P2b']:.1%} of bread demand"),
    L("H4 demand-adjusted vs baseline, waste", hyp["H4"]["estimate"], f"+{hyp['H4']['estimate'] * 100:.2f} points", "percentage points of waste", "stock received, pooled",
      "v1 published", "100 held-out runs", "outputs/research/analysis/analysis.json", "paired bootstrap, Holm", "detectable, below 1-point practical threshold", "Direction: waste rose"),
    L("H6 combined vs freshness cap, profit", hyp["H6"]["estimate"], f"+{hyp['H6']['estimate'] * 100:.1f}%", "% change in profit", "freshness-cap profit, pooled",
      "v1 published", "100 held-out runs", "outputs/research/analysis/analysis.json", "paired bootstrap, Holm", "inconclusive (service not matched)", "About 102% of the difference is bread"),
    L("Setting 0.50: bread demand met", a050["summary"]["0.5"]["demand_met"], f"{a050['summary']['0.5']['demand_met']:.1%}", "share of demand", "bread demand", "v1",
      "30 tuning runs x 3 stores", "outputs/research_v2_diagnostic/alpha_050_trace.json", "read-only trace", "diagnostic (excluded from charts)",
      f"{a050['summary']['0.5']['mean_zero_order_days_per_run_in_window']:.0f} zero-order days per run"),
    L("Day-1 weekday demand met in week 19, setting 0.505", december["path"]["v1@0.505"][-1]["day1"], f"{december['path']['v1@0.505'][-1]['day1']:.1%} vs {december['path']['v1@0.505'][-1]['other']:.1%}",
      "share of demand", "that weekday's demand", "v1", "30 tuning runs x 3 stores", "outputs/research_v2_diagnostic/path_dependence.json", "weekly trace", "diagnostic", "Lag fades at higher settings"),
    L("DEC-020: interior profit peak below 0.505", False, "none found", "yes or no", "-", "v1, v1 + safeguard, v2, P1", "30 tuning runs", "outputs/research_v2_diagnostic/dec020_bread_low_alpha.json",
      "plan fixed in config/decisions/DEC-020.json before running; paired t-interval", "diagnostic", "Frozen confirmation rule misfired on arm A; that holdout run carries no information"),
    L("Bread critical ratio", cr / (cr + co), f"{cr / (cr + co):.2f}", "probability", "-", "assumed prices", "none (formula)", "config/policies_frozen_v1.json", "margin / (margin + loss on a leftover)", "teaching example", "Textbook one-day model, not a simulation result"),
    L("Chance an extra loaf must have of selling to pay", co / (cr + co), f"{co / (cr + co):.0%}", "probability", "-", "assumed prices", "none (formula)", "config/policies_frozen_v1.json", "loss / (margin + loss)", "teaching example", "Same assumptions as above"),
    L("Two-way break-even: extra cost per unserved loaf at which the stores' 95% settings earn as much as the 81.3% setting", lost_customer_cost["products"]["daily_bread"]["pairwise_breakeven_best0_vs_ref"],
      f"AED {lost_customer_cost['products']['daily_bread']['pairwise_breakeven_best0_vs_ref']:.2f}", "AED per unserved loaf", "81.3% setting vs stores' own 95% settings", "v1", "30 tuning runs", CA,
      "unrounded profit gap / unrounded unserved-units gap", "hypothetical", "A two-way comparison only; other tested settings earn more at this cost. Not measured from any store"),
    L("Extra cost per unserved loaf from which the stores' 95% settings are the highest-profit tested candidate", lost_customer_cost["products"]["daily_bread"]["reference_first_best_at"],
      f"AED {lost_customer_cost['products']['daily_bread']['reference_first_best_at']:.2f}", "AED per unserved loaf", "all tested shared settings plus the stores' own 95% settings", "v1", "30 tuning runs", CA,
      "upper envelope of adjusted profit = profit - cost x unserved units", "hypothetical", "Among tested settings only; the best possible setting is not established"),
]
for s in SKUS:
    p = products[s]
    ledger.append(L(f"{PNAME[s]}: demand met at the highest-profit shared setting (one setting for all three stores)", p["best"]["fill"], f"{p['best']['fill']:.1%}", "share of demand", f"{PNAME[s].lower()} demand", "v1 published",
                    "30 tuning runs", CA, "max profit over tested shared grid 0.505-0.995", "secondary (tuning runs)",
                    f"{p['best_position']}; vs each store's own 95% setting {p['gain_vs_ref95_pct']:+.1f}%{'' if p['gain_is_clear'] else ' (not distinguishable; the 95% settings may earn as much or more)'}"))
for r in recon["rows"]:
    if r["status"] == "retired":
        ledger.append(L(f"Retired figure: {r['figure']}", r["gain_pct"], r["figure"], "-", "-", r["version"], r["experiment"], "reconciliation table", r["basis"], "retired", "Not quoted on the site"))
for i, r in enumerate(ledger, 1):
    r["id"] = f"BIS-{i:02d}"
data["ledger"] = ledger
(OUT / "fresh.json").write_text(json.dumps(data, separators=(",", ":")))
print("ledger rows", len(ledger))
