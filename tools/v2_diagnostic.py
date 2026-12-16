"""Research v2 targeted diagnostic (2026-12-16). EXPLORATORY: does not replace any v1 result.

Runs the frozen v1 alphas (primary target 0.95) on the 100 holdout seeds for every policy x store x SKU, twice:
  v1  = exactly as published (empty store on day 1)
  v2  = DEC-019 option B (one cycle of opening stock)
plus P2a under DEC-001 option B (outdating counted over the protection period) to test whether P2a can differ from P0.
Writes outputs/research_v2_diagnostic/summary.json. Usage: PYTHONPATH=src python tools/v2_diagnostic.py [workers]
"""
from __future__ import annotations

import copy
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from before_it_spoils import decisions as dec
from before_it_spoils.experiments import simulate
from before_it_spoils.experiments.stages import decision_opts, profiles_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "research_v2_diagnostic"
CP = json.loads((ROOT / "outputs/research/calibration/calibrated_params.json").read_text())["params"]
SEEDS = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())["seeds"]["holdout"]
TARGET = 0.95
_CTX = {}


def _init():
    ctx = simulate.build_context("research", profiles_for("research"))
    ctx_b = copy.deepcopy(ctx)
    d1 = dec.get("DEC-001")
    ctx_b["opts"]["DEC-001"] = {**d1["options"]["B"], "_decision": "DEC-001", "_option": "B", "_status": "DIAGNOSTIC"}
    base = decision_opts("research")
    _CTX.update(v1=(ctx, {**base, "DEC-019": None}),
                v2=(ctx, {**base, "DEC-019": dec.get("DEC-019")["options"]["B"]}),
                p2a_dec001B=(ctx_b, {**base, "DEC-019": None}))


def _cell(job):
    variant, pol, store, sku = job
    ctx, do = _CTX[variant]
    a = CP[f"{pol}|{store}|{sku}|{TARGET}"]["alpha"]
    acc = defaultdict(float)
    for s in SEEDS:
        r = simulate.run(pol, a, store, sku, s, "baseline", ctx, decision_opts=do)
        u, m = r["units"], r["money"]
        acc["demand"] += u["demand"]; acc["sold"] += u["sold"]
        acc["wasted"] += u["wasted_expiry"] + u["wasted_in_hold"]
        acc["supplied"] += u["opening_sellable"] + u["received"]
        acc["contribution"] += m["contribution"]
        acc["zero_order_days"] += r["rcp_reasons"]["NO_NEED"]
    return variant, pol, store, sku, a, dict(acc)


def main(workers=4):
    stores = ("S1", "S2", "S3")
    skus = ("strawberries_250g", "milk_1l", "bagged_salad_150g", "yoghurt_500g", "tomatoes_kg", "daily_bread")
    jobs = [(v, p, st, sk) for v in ("v1", "v2") for p in simulate.POLICIES for st in stores for sk in skus]
    jobs += [("p2a_dec001B", "P2a", st, sk) for st in stores for sk in skus]
    rows = []
    with ProcessPoolExecutor(workers, initializer=_init) as ex:
        for v, p, st, sk, a, acc in ex.map(_cell, jobs):
            rows.append({"variant": v, "policy": p, "store": st, "sku": sk, "alpha": a, **acc,
                         "fill": acc["sold"] / acc["demand"], "waste_rate": acc["wasted"] / acc["supplied"]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps({"provenance": "SIMULATED · EXPLORATORY diagnostic, not a frozen result",
                                                  "seeds": "holdout 1001-1100", "target": TARGET, "rows": rows}, indent=1))
    print(f"wrote {len(rows)} cells")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
