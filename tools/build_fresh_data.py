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
            "lost_margin_memo": round(b["memo_lost_sales_margin"] / n)}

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
