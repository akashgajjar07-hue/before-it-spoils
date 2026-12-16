"""P0 bread trade-off curve behind the 'bread service target' finding (2026-12-16).

Runs policy P0 on daily_bread at a grid of alphas over the calibration seeds, all three stores, and reports
fill, waste rate and contribution (AED per 91-day measurement window, summed over the 3 stores, mean per seed).
--variant v1 (default) = the published model: every run starts with an empty store.
--variant v2 = DEC-019 option B (one cycle of opening stock). PROPOSED, not accepted: exploratory only.
Writes outputs/research_v2_diagnostic/bread_curve_<variant>.json. Usage: PYTHONPATH=src python tools/bread_curve.py [--variant v1|v2]
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from before_it_spoils import decisions as dec
from before_it_spoils.experiments import simulate
from before_it_spoils.experiments.stages import decision_opts, profiles_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "research_v2_diagnostic"
SEEDS = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())["seeds"]["calibration"]
ALPHAS = (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95)
STORES = ("S1", "S2", "S3")
_C = {}


def _init(variant):
    ctx = simulate.build_context("research", profiles_for("research"))
    d19 = dec.get("DEC-019")["options"]["B"] if variant == "v2" else None
    _C.update(ctx=ctx, do={**decision_opts("research"), "DEC-019": d19})


def _cell(job):
    a, st = job
    acc = defaultdict(float)
    for s in SEEDS:
        r = simulate.run("P0", a, st, "daily_bread", s, "baseline", _C["ctx"], decision_opts=_C["do"])
        u, m = r["units"], r["money"]
        acc["demand"] += u["demand"]; acc["sold"] += u["sold"]
        acc["wasted"] += u["wasted_expiry"] + u["wasted_in_hold"]
        acc["supplied"] += u["opening_sellable"] + u["received"]
        acc["contribution"] += m["contribution"]
    return a, acc


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", default="v1", choices=("v1", "v2")); ap.add_argument("--workers", type=int, default=4)
    v = ap.parse_args()
    tot = defaultdict(lambda: defaultdict(float))
    with ProcessPoolExecutor(v.workers, initializer=_init, initargs=(v.variant,)) as ex:
        for a, acc in ex.map(_cell, [(a, st) for a in ALPHAS for st in STORES]):
            for k, x in acc.items():
                tot[a][k] += x
    rows = [{"alpha": a, "fill": t["sold"] / t["demand"], "waste_rate": t["wasted"] / t["supplied"],
             "contribution_per_seed_3_stores": t["contribution"] / len(SEEDS)} for a, t in sorted(tot.items())]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"bread_curve_{v.variant}.json").write_text(json.dumps({
        "provenance": f"SIMULATED · {'v1 published model (empty store on day 1)' if v.variant == 'v1' else 'v2 EXPLORATORY, DEC-019 B opening stock (PROPOSED)'}",
        "policy": "P0", "sku": "daily_bread", "stores": STORES, "seeds": f"calibration {SEEDS[0]}-{SEEDS[-1]}",
        "prices_assumed": "see config (bread price 5, cost 3, disposal 0.30 AED)", "rows": rows}, indent=1))
    for r in rows:
        print(f"{r['alpha']:.2f}  fill {r['fill']:.3f}  waste {r['waste_rate']:.3f}  contribution {r['contribution_per_seed_3_stores']:,.0f}")


if __name__ == "__main__":
    main()
