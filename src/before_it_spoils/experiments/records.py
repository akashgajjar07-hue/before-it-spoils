"""Compact per-seed result records (field list + rows) and ratio aggregation with explicit numerators/denominators."""
from __future__ import annotations

from ..policies.rcp import REASONS

FIELDS = (
    "seed", "demand", "sold", "lost", "wasted_expiry", "wasted_in_hold", "rejected", "received", "ordered",
    "opening_sellable", "opening_hold", "closing_sellable", "closing_hold", "adjust_plus", "adjust_minus",
    "revenue", "cogs", "write_off", "reject_at_cost", "disposal", "holding", "contribution", "terminal_inventory_cost",
    "memo_lost_sales_margin", "average_inventory_cost",
    "csl_num", "days", "stockout_days", "stockout_hours", "life_num", "life_den",
    "fc_bias_num", "fc_abs_num", "fc_den", "pin_num", "pin_den", "rec_bias_num", "rec_abs_num", "obs_bias_num",
    "tolerance_units", "override_units", "pack_moq_units", "capacity_truncations", "effective_limit_violations",
    "identity_holds", "shifted_days",
) + tuple(f"rcp_{r}" for r in REASONS)


def compact(res: dict) -> list:
    u, m, r, ex = res["units"], res["money"], res["ratios"], res["rcp_excess"]
    row = {
        "seed": res["key"]["seed"], **{k: u[k] for k in ("demand", "sold", "lost", "wasted_expiry", "wasted_in_hold",
                                                         "rejected", "received", "ordered", "opening_sellable",
                                                         "opening_hold", "closing_sellable", "closing_hold",
                                                         "adjust_plus", "adjust_minus")},
        **{k: m.get(k, 0.0) for k in ("revenue", "cogs", "write_off", "reject_at_cost", "disposal", "holding",
                                       "contribution", "terminal_inventory_cost", "memo_lost_sales_margin")},
        "average_inventory_cost": m.get("average_inventory_cost", 0.0) or 0.0,
        "csl_num": r["cycle_service_level"]["numerator"], "days": r["cycle_service_level"]["denominator"],
        "stockout_days": r["stockout_frequency"]["numerator"], "stockout_hours": r["stockout_hours_per_day"]["numerator"],
        "life_num": r["remaining_life_at_sale"]["numerator"], "life_den": r["remaining_life_at_sale"]["denominator"],
        "fc_bias_num": r["forecast_bias"]["numerator"], "fc_abs_num": r["forecast_wape"]["numerator"],
        "fc_den": r["forecast_wape"]["denominator"], "pin_num": r["forecast_pinball_cr"]["numerator"],
        "pin_den": r["forecast_pinball_cr"]["denominator"], "rec_bias_num": r["reconstruction_bias"]["numerator"],
        "rec_abs_num": r["reconstruction_wape"]["numerator"], "obs_bias_num": r["observed_sales_bias"]["numerator"],
        "tolerance_units": ex["tolerance_units"], "override_units": ex["override_units"],
        "pack_moq_units": ex["pack_moq_units"], "capacity_truncations": ex["capacity_truncations"],
        "effective_limit_violations": ex["effective_limit_violations"],
        "identity_holds": 1 if res["identity"]["holds"] else 0, "shifted_days": res["shifted_days"],
        **{f"rcp_{k}": v for k, v in res["rcp_reasons"].items()},
    }
    return [row[f] for f in FIELDS]


def as_dicts(rows):
    return [dict(zip(FIELDS, r)) for r in rows]


def ratio(num, den):
    num, den = float(num), float(den)
    return {"numerator": num, "denominator": den, "value": (num / den) if den else None}


def summarise(recs: list) -> dict:
    """Aggregate (pooled) ratios over a list of record dicts: sum numerators, sum denominators.
    Zero denominator -> value None (never 0 or 1)."""
    S = lambda k: sum(float(x[k]) for x in recs)
    wasted = S("wasted_expiry") + S("wasted_in_hold")
    return {
        "n_records": len(recs),
        "unit_fill_rate": ratio(S("sold"), S("demand")),
        "cycle_service_level": ratio(S("csl_num"), S("days")),
        "stockout_frequency": ratio(S("stockout_days"), S("days")),
        "stockout_hours_per_day": ratio(S("stockout_hours"), S("days")),
        "waste_rate": ratio(wasted, S("opening_sellable") + S("received")),
        "remaining_life_at_sale": ratio(S("life_num"), S("life_den")),
        "forecast_bias": ratio(S("fc_bias_num"), S("fc_den")),
        "forecast_wape": ratio(S("fc_abs_num"), S("fc_den")),
        "forecast_pinball_cr": ratio(S("pin_num"), S("pin_den")),
        "reconstruction_bias": ratio(S("rec_bias_num"), S("demand")),
        "reconstruction_wape": ratio(S("rec_abs_num"), S("demand")),
        "observed_sales_bias": ratio(S("obs_bias_num"), S("demand")),
        "inventory_turnover": ratio(S("cogs"), S("average_inventory_cost")),
        "units": {k: S(k) for k in ("demand", "sold", "lost", "wasted_expiry", "wasted_in_hold", "rejected",
                                    "received", "ordered", "closing_sellable", "closing_hold")},
        "aed": {k: S(k) for k in ("revenue", "cogs", "write_off", "reject_at_cost", "disposal", "holding",
                                  "contribution", "terminal_inventory_cost", "memo_lost_sales_margin")},
        "rcp": {k: S(k) for k in FIELDS if k.startswith("rcp_")} | {k: S(k) for k in (
            "tolerance_units", "override_units", "pack_moq_units", "capacity_truncations", "effective_limit_violations")},
        "identity_failures": int(len(recs) - S("identity_holds")),
    }


def simple_mean_of_ratios(groups: dict, metric: str) -> dict:
    """Unweighted mean of per-group ratio values (labelled separately from pooled network ratios)."""
    vals = [summarise(g)[metric]["value"] for g in groups.values()]
    vals = [v for v in vals if v is not None]
    return {"value": sum(vals) / len(vals) if vals else None, "n_groups": len(vals), "kind": "simple mean of ratios"}
