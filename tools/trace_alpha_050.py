"""Read-only diagnostic: why does P0 bread at alpha 0.500 collapse while 0.505 does not? (2026-12-16)

Runs the frozen v1 model unchanged (empty store on day 1) for P0, daily_bread, every store and calibration seed, at
alpha 0.500 and 0.505. The planner's forecast function is wrapped *inside this script only* to record each call;
the simulation itself is not modified. For every run it records, per day: latent demand, recorded sales, the
forecast for the next day, the order-up-to level S, the order and its reason code.

Writes outputs/research_v2_diagnostic/alpha_050_trace.json and prints a summary.
Usage: PYTHONPATH=src python tools/trace_alpha_050.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from before_it_spoils.experiments import simulate
from before_it_spoils.experiments.stages import decision_opts, profiles_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "research_v2_diagnostic"
SEEDS = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())["seeds"]["calibration"]
STORES = ("S1", "S2", "S3")
ALPHAS = (0.5, 0.505)

_calls = []
_orig = simulate.dow_forecast


def _recording_forecast(values, weekdays, upto_index, target_weekdays, prior_mean, prior_cv, min_history=7):
    res = _orig(values, weekdays, upto_index, target_weekdays, prior_mean, prior_cv, min_history)
    _calls.append({"t": int(upto_index), "next_day_weekday": int(target_weekdays[0]), "forecast_next": float(res[0][0]),
                   "used_prior": bool(res[2])})
    return res


simulate.dow_forecast = _recording_forecast            # script-local wrapper; model code untouched


def one_run(ctx, do, alpha, store, seed):
    _calls.clear()
    r = simulate.run("P0", alpha, store, "daily_bread", seed, "baseline", ctx, trace=True, decision_opts=do)
    calls = list(_calls)
    dec = {d["day"]: d for d in r["trace"]["decisions"]}
    days = {d["day"]: d for d in r["trace"]["days"]}
    return r, calls, dec, days


def main():
    ctx = simulate.build_context("research", profiles_for("research"))
    do = decision_opts("research")
    warm, meas = ctx["warm"], ctx["measure"]
    summary = {}
    example = None
    for a in ALPHAS:
        agg = defaultdict(float)
        zero_order_days = []
        stuck_weekdays = []
        for st in STORES:
            for s in SEEDS:
                r, calls, dec, days = one_run(ctx, do, a, st, s)
                u = r["units"]
                agg["demand"] += u["demand"]; agg["sold"] += u["sold"]
                # forecasts by day: call index i is the decision at end of day i+1
                fc = {c["t"]: c for c in calls}
                zero_fc_days = [t + 1 for t, c in fc.items() if c["forecast_next"] == 0 and not c["used_prior"]]
                zero_in_window = [d for d in zero_fc_days if d > warm]
                zero_order_days.append(sum(1 for d in range(warm + 1, warm + meas + 1)
                                           if d - 1 in dec and dec[d - 1]["final_qty"] == 0))
                first_zero = min(zero_fc_days) if zero_fc_days else None
                wd = None if first_zero is None else (first_zero - 1) % 7
                stuck_weekdays.append({"store": st, "seed": s, "first_zero_forecast_day": first_zero,
                                       "weekday": wd, "zero_forecast_days_in_window": len(zero_in_window)})
                if example is None and a == 0.5 and first_zero is not None:
                    d1 = days.get(warm + 1)
                    rows = []
                    for d in range(warm - 6, warm + 22):
                        if d in dec and d + 1 in days:
                            x = dec[d]; y = days[d + 1]
                            rows.append({"decision_day": d, "for_day": d + 1, "weekday_of_for_day": d % 7,
                                         "forecast_for_day": round(x["forecast_mean_next_day"], 2),
                                         "order_up_to_S": x["order_up_to"], "order": x["final_qty"],
                                         "reason": x["reason"], "latent_demand_that_day": int(y.get("latent_demand", y.get("demand", -1))),
                                         "sold_that_day": int(y.get("sold", y.get("observed_sales", -1)))})
                    early = [{"day": c["t"] + 1, "weekday": c["next_day_weekday"], "forecast": round(c["forecast_next"], 2),
                              "used_prior": c["used_prior"]} for c in calls[:16]]
                    example = {"store": st, "seed": s, "alpha": a, "first_zero_forecast_day": first_zero,
                               "first_16_forecasts": early, "window_rows": rows}
        n = len(STORES) * len(SEEDS)
        summary[str(a)] = {"demand_met": agg["sold"] / agg["demand"],
                           "mean_zero_order_days_per_run_in_window": float(np.mean(zero_order_days)),
                           "runs_with_a_zero_forecast_after_prior": sum(1 for x in stuck_weekdays if x["first_zero_forecast_day"]),
                           "runs": n,
                           "first_zero_forecast_day_counts": dict(sorted(
                               {str(k): sum(1 for x in stuck_weekdays if x["first_zero_forecast_day"] == k)
                                for k in {x["first_zero_forecast_day"] for x in stuck_weekdays}}.items()))}
    out = {"provenance": "SIMULATED · v1 frozen model, P0 daily_bread, calibration seeds, 3 stores; read-only trace",
           "mechanism_checked": "censored-sales weekday forecast reaching zero; S = ceil(mu*prot + z*sigma_RL) with z = 0 at alpha 0.5",
           "summary": summary, "example_run": example}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "alpha_050_trace.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summary, indent=1))
    print("example keys", None if not example else (example["store"], example["seed"], example["first_zero_forecast_day"]))


if __name__ == "__main__":
    main()
