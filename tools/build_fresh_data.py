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

cal = collections.defaultdict(acc); hold = collections.defaultdict(acc); hold_alpha = collections.defaultdict(dict)
seeds = collections.defaultdict(set)
for r in t:
    if r["scenario"] != "baseline":
        continue
    if r["kind"] == "calibration":
        a = round(float(r["alpha"]), 3)
        key = ("cal", r["sku"], r["policy"], a)
        bucket = cal[key]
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
    "skus": {s: {k: skus_cfg[s][k] for k in ("mean_daily_units", "cv", "rsl_at_receipt_days", "price_aed", "cost_aed", "case_pack", "date_type")} for s in SKUS},
    "disposal_aed": pol_cfg["common"]["costs"]["disposal_aed_per_unit"],
    "curves": curves, "holdout": holdout,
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
