"""DEC-020: bounded bread diagnostic below the tested safety range (authorised 2026-12-16, diagnostic only).

Arms, grid, seeds and evaluation rules are frozen in config/decisions/DEC-020.json and read from there.
The zero-forecast safeguard is a script-local wrapper; the model source code is not modified.
Writes outputs/research_v2_diagnostic/dec020_bread_low_alpha.json.
Usage: PYTHONPATH=src python tools/dec020_bread_low_alpha.py
"""
from __future__ import annotations

import json
import math
import time
from collections import defaultdict
from pathlib import Path
from statistics import NormalDist

import numpy as np

from before_it_spoils import decisions as dec
from before_it_spoils.experiments import simulate
from before_it_spoils.experiments.stages import decision_opts, profiles_for
from before_it_spoils.policies import forecast as fcmod

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "research_v2_diagnostic"
D20 = json.loads((ROOT / "config/decisions/DEC-020.json").read_text())
SEEDS_ALL = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())["seeds"]
STORES = ("S1", "S2", "S3")
GRID = tuple(D20["grid"])
WINDOW = fcmod.WINDOW


def guarded(means, values, upto_index, used_prior):
    """The DEC-020 safeguard. means: weekday forecasts for the target days; values: the planner's input series
    (days 1..t). Replaces an exact-zero weekday forecast by the trailing 28-day mean when that mean is positive.
    Uses only history up to the decision day. Returns (new_means, fired)."""
    if used_prior:
        return means, False
    lo = max(0, upto_index - WINDOW)
    v = np.asarray(values[lo:upto_index], dtype=float)
    overall = float(v.mean()) if v.size else 0.0
    m = np.asarray(means, dtype=float)
    if overall <= 0 or not (m == 0).any():
        return m, False
    return np.where(m == 0, overall, m), True


_orig = simulate.dow_forecast
_state = {"guard": False, "fired": 0}


def _fc(values, weekdays, upto_index, target_weekdays, prior_mean, prior_cv, min_history=7):
    means, sigma, used_prior = _orig(values, weekdays, upto_index, target_weekdays, prior_mean, prior_cv, min_history)
    if _state["guard"]:
        means, fired = guarded(means, values, upto_index, used_prior)
        _state["fired"] += int(fired)
    return means, sigma, used_prior


simulate.dow_forecast = _fc


def _arm_opts(base, arm):
    v2 = arm in ("C_v2", "D_v2_guard")
    policy = "P1" if arm == "E_P1_v1" else "P0"
    guard = arm in ("B_v1_guard", "D_v2_guard")
    do = {**base, "DEC-019": dec.get("DEC-019")["options"]["B"]} if v2 else base
    return policy, guard, do


def run_cell(ctx, do, policy, guard, a, seeds):
    _state["guard"] = guard
    per_seed = defaultdict(float)
    tot = defaultdict(float)
    zero_days = 0
    fired0 = _state["fired"]
    for s in seeds:
        for st in STORES:
            r = simulate.run(policy, a, st, "daily_bread", s, "baseline", ctx, decision_opts=do)
            u, m = r["units"], r["money"]
            tot["demand"] += u["demand"]; tot["sold"] += u["sold"]
            tot["wasted"] += u["wasted_expiry"] + u["wasted_in_hold"]
            tot["supplied"] += u["opening_sellable"] + u["received"]
            per_seed[s] += m["contribution"]
            zero_days += r["rcp_reasons"]["NO_NEED"]
    n = len(seeds)
    return {"alpha": a, "demand_met": tot["sold"] / tot["demand"], "waste": tot["wasted"] / tot["supplied"],
            "profit_per_seed_3_stores": sum(per_seed.values()) / n,
            "no_order_days_per_run": zero_days / (n * len(STORES)),
            "safeguard_fired_decisions_per_run": (_state["fired"] - fired0) / (n * len(STORES)),
            "_per_seed": dict(per_seed)}


def paired(a_map, b_map):
    keys = sorted(a_map)
    d = np.array([a_map[k] - b_map[k] for k in keys])
    mean = float(d.mean())
    se = float(d.std(ddof=1) / math.sqrt(len(d)))
    tcrit = {29: 2.045, 99: 1.984}.get(len(d) - 1, NormalDist().inv_cdf(0.975))
    return {"mean": mean, "lo95": mean - tcrit * se, "hi95": mean + tcrit * se, "n": len(d)}


def main():
    t0 = time.time()
    ctx = simulate.build_context("research", profiles_for("research"))
    base = decision_opts("research")
    cal = SEEDS_ALL["calibration"]
    result = {"provenance": "SIMULATED · DEC-020 DIAGNOSTIC (not a frozen result). Calibration seeds "
                            f"{cal[0]}-{cal[-1]}, 3 stores, common random numbers across arms and alphas.",
              "decision": "config/decisions/DEC-020.json", "arms": {}}
    # self-check: arm A at 0.505 must reproduce the published v1 curve point exactly
    for arm in D20["arms"]:
        policy, guard, do = _arm_opts(base, arm)
        rows = [run_cell(ctx, do, policy, guard, a, cal) for a in GRID]
        ref = next(r for r in rows if r["alpha"] == 0.505)
        for r in rows:
            r["paired_vs_0505"] = paired(r["_per_seed"], ref["_per_seed"]) if r is not ref else None
        best = max(rows, key=lambda r: r["profit_per_seed_3_stores"])
        i = rows.index(best)
        interior = 0 < i < len(rows) - 1
        if interior:
            left = paired(best["_per_seed"], rows[i - 1]["_per_seed"])
            right = paired(best["_per_seed"], rows[i + 1]["_per_seed"])
            meets = left["lo95"] > 0 and right["lo95"] > 0
        else:
            left = right = None
            meets = False
        result["arms"][arm] = {"policy": policy, "safeguard": guard, "rows": rows,
                               "highest_profit_alpha": best["alpha"], "highest_is_interior": interior,
                               "vs_left_neighbour": left, "vs_right_neighbour": right,
                               "meets_interior_maximum_rule": meets}
        print(f"{arm:12s} best {best['alpha']:.3f} interior={interior} rule={meets}  " + "  ".join(
            f"{r['alpha']:.3f}:{r['demand_met']*100:.1f}%/{r['profit_per_seed_3_stores']:,.0f}" for r in rows))
    published = json.loads((OUT / "bread_curve_v1.json").read_text())["rows"]
    a_rows = {r["alpha"]: r for r in result["arms"]["A_v1"]["rows"]}
    check = []
    for p in published:
        if p["alpha"] in a_rows:
            check.append({"alpha": p["alpha"], "published_fill": p["fill"], "rerun_fill": a_rows[p["alpha"]]["demand_met"],
                          "published_profit": p["contribution_per_seed_3_stores"],
                          "rerun_profit": a_rows[p["alpha"]]["profit_per_seed_3_stores"]})
    result["reproduces_published_v1"] = check
    # confirmation rule
    conf = {}
    for arm, rec in result["arms"].items():
        if rec["meets_interior_maximum_rule"]:
            policy, guard, do = _arm_opts(base, arm)
            ho = SEEDS_ALL["holdout"]
            b = run_cell(ctx, do, policy, guard, rec["highest_profit_alpha"], ho)
            r0 = run_cell(ctx, do, policy, guard, 0.505, ho)
            conf[arm] = {"alpha": rec["highest_profit_alpha"], "holdout": {k: v for k, v in b.items() if k != "_per_seed"},
                         "holdout_0505": {k: v for k, v in r0.items() if k != "_per_seed"},
                         "paired_vs_0505": paired(b["_per_seed"], r0["_per_seed"])}
    result["confirmation"] = conf or "not triggered: no arm met the interior-maximum rule"
    for rec in result["arms"].values():
        for r in rec["rows"]:
            r.pop("_per_seed", None)
    result["cpu_seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dec020_bread_low_alpha.json").write_text(json.dumps(result, indent=1))
    print("confirmation:", json.dumps(result["confirmation"], indent=1)[:1500])
    print("reproduces:", check)
    print("seconds", result["cpu_seconds"])


if __name__ == "__main__":
    main()
