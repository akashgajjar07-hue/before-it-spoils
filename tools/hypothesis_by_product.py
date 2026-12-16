"""Read-only (2026-12-16): split the pooled H2 (waste, P2b vs P0) and H6 (profit, P3 vs P2b) holdout comparisons by
product, from outputs/research/analysis/analysis.json (holdout, primary 95% target, 100 seeds x 3 stores).
Shows how much of each pooled difference comes from bread. Pooled waste = sum wasted / sum supplied (units)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
a = json.loads((ROOT / "outputs/research/analysis/analysis.json").read_text())
ps = a["holdout_summaries"]["policy_sku"]
skus = sorted({k.split("|")[1] for k in ps})


def pooled_waste(pol, keep):
    n = sum(ps[f"{pol}|{s}"]["waste_rate"]["numerator"] for s in keep)
    d = sum(ps[f"{pol}|{s}"]["waste_rate"]["denominator"] for s in keep)
    return n / d


def contrib(pol, s):
    return ps[f"{pol}|{s}"]["aed"]["contribution"]


rows = []
for s in skus:
    rows.append({"sku": s,
                 "waste_P0": ps[f"P0|{s}"]["waste_rate"]["value"], "waste_P2b": ps[f"P2b|{s}"]["waste_rate"]["value"],
                 "waste_P1": ps[f"P1|{s}"]["waste_rate"]["value"],
                 "fill_P0": ps[f"P0|{s}"]["unit_fill_rate"]["value"], "fill_P2b": ps[f"P2b|{s}"]["unit_fill_rate"]["value"],
                 "fill_P3": ps[f"P3|{s}"]["unit_fill_rate"]["value"],
                 "profit_diff_P3_minus_P2b_aed_total": contrib("P3", s) - contrib("P2b", s)})
others = [s for s in skus if s != "daily_bread"]
h2_all = pooled_waste("P2b", skus) - pooled_waste("P0", skus)
h2_wo = pooled_waste("P2b", others) - pooled_waste("P0", others)
h6_tot = sum(r["profit_diff_P3_minus_P2b_aed_total"] for r in rows)
h6_bread = next(r for r in rows if r["sku"] == "daily_bread")["profit_diff_P3_minus_P2b_aed_total"]
h4_all = pooled_waste("P1", skus) - pooled_waste("P0", skus)
h4_wo = pooled_waste("P1", others) - pooled_waste("P0", others)
out = {"provenance": "SIMULATED · holdout 100 seeds, 3 stores, primary target 95%; pooled over seeds (point estimates only)",
       "rows": rows,
       "H2_pooled_waste_diff_pp": h2_all * 100, "H2_pooled_waste_diff_without_bread_pp": h2_wo * 100,
       "H4_pooled_waste_diff_pp": h4_all * 100, "H4_pooled_waste_diff_without_bread_pp": h4_wo * 100,
       "H6_profit_diff_total_aed": h6_tot, "H6_profit_diff_bread_aed": h6_bread, "H6_bread_share": h6_bread / h6_tot}
(ROOT / "outputs/research_v2_diagnostic/hypothesis_by_product.json").write_text(json.dumps(out, indent=1))
for r in rows:
    print(f"{r['sku']:22s} waste P0 {r['waste_P0']*100:6.2f} P2b {r['waste_P2b']*100:6.2f} P1 {r['waste_P1']*100:6.2f} | fill P0 {r['fill_P0']*100:5.1f} P2b {r['fill_P2b']*100:5.1f} P3 {r['fill_P3']*100:5.1f} | P3-P2b AED {r['profit_diff_P3_minus_P2b_aed_total']:12,.0f}")
print({k: v for k, v in out.items() if k != "rows"})
