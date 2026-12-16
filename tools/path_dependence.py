"""Read-only diagnostic: does the day-1 empty store still shape bread results after the 42-day warm-up? (2026-12-16)

For P0 daily_bread, calibration seeds, 3 stores, it runs the v1 model (empty store on day 1) and the v2 diagnostic
variant (DEC-019 option B, one cycle of opening stock, PROPOSED) at the same alphas and the same random numbers.
Demand draws and the planner's forecasts are recorded by script-local wrappers; the model code is not modified.

Per week it reports demand met (sold / demand) and the planner's forecast as a share of the expected demand,
separately for the weekday of day 1 (the weekday that starts with a forced stockout in v1) and the other six.
Writes outputs/research_v2_diagnostic/path_dependence.json.
Usage: PYTHONPATH=src python tools/path_dependence.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from before_it_spoils import decisions as dec
from before_it_spoils.experiments import simulate
from before_it_spoils.experiments.stages import decision_opts, profiles_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "research_v2_diagnostic"
SEEDS = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())["seeds"]["calibration"]
STORES = ("S1", "S2", "S3")
ALPHAS = (0.505, 0.55, 0.7, 0.875)

_draws = {}
_fc = {}
_Base = simulate.DemandModel
_orig_fc = simulate.dow_forecast


class _RecDM(_Base):
    def draw(self, day, rng_daily, rng_intraday):
        res = super().draw(day, rng_daily, rng_intraday)
        _draws[day] = (int(res[0]), float(self.mean_for(day)))
        return res


def _rec_fc(values, weekdays, upto_index, target_weekdays, prior_mean, prior_cv, min_history=7):
    res = _orig_fc(values, weekdays, upto_index, target_weekdays, prior_mean, prior_cv, min_history)
    _fc[upto_index + 1] = float(res[0][0])
    _fc["sales"] = np.asarray(values, dtype=float)
    return res


simulate.DemandModel = _RecDM          # script-local wrappers; simulation logic untouched
simulate.dow_forecast = _rec_fc


def main():
    ctx = simulate.build_context("research", profiles_for("research"))
    base = decision_opts("research")
    variants = {"v1": base, "v2": {**base, "DEC-019": dec.get("DEC-019")["options"]["B"]}}
    T = ctx["warm"] + ctx["measure"]
    weeks = T // 7
    out = {}
    for vname, do in variants.items():
        for a in ALPHAS:
            acc = defaultdict(lambda: np.zeros(weeks))
            for st in STORES:
                for s in SEEDS:
                    _draws.clear(); _fc.clear()
                    simulate.run("P0", a, st, "daily_bread", s, "baseline", ctx, decision_opts=do)
                    sales = _fc["sales"]                       # observed sales for days 1..T-1
                    for t in range(1, T):
                        w = (t - 1) // 7
                        if w >= weeks:
                            continue
                        g = "day1_weekday" if (t - 1) % 7 == 0 else "other_weekdays"
                        dem, exp_mean = _draws[t]
                        acc[g + "_demand"][w] += dem
                        acc[g + "_sold"][w] += sales[t - 1]
                        if t in _fc:
                            acc[g + "_forecast"][w] += _fc[t]
                            acc[g + "_expected"][w] += exp_mean
            rows = []
            for w in range(weeks):
                r = {"week": w + 1, "in_measurement": (w * 7) >= ctx["warm"]}
                for g in ("day1_weekday", "other_weekdays"):
                    d_, s_ = acc[g + "_demand"][w], acc[g + "_sold"][w]
                    e_, f_ = acc[g + "_expected"][w], acc[g + "_forecast"][w]
                    r[g + "_demand_met"] = round(s_ / d_, 4) if d_ else None
                    r[g + "_forecast_vs_expected"] = round(f_ / e_, 4) if e_ else None
                rows.append(r)
            out[f"{vname}@{a}"] = rows
            last = rows[-1]
            print(vname, a, "week1", rows[0]["day1_weekday_demand_met"], "week7", rows[6]["day1_weekday_demand_met"],
                  "week19", last["day1_weekday_demand_met"], "others week19", last["other_weekdays_demand_met"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "path_dependence.json").write_text(json.dumps({
        "provenance": "SIMULATED · read-only diagnostic. v1 = frozen model; v2 = DEC-019 B opening stock (PROPOSED)",
        "policy": "P0", "sku": "daily_bread", "stores": STORES, "seeds": f"calibration {SEEDS[0]}-{SEEDS[-1]}",
        "note": "Week 19 covers days 127-133; day 133 has no next-day forecast so the last week holds 6 forecast days.",
        "series": out}, indent=1))


if __name__ == "__main__":
    main()
