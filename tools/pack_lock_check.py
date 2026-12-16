"""Read-only diagnostic (2026-12-16): at alpha <= 0.5 (z <= 0), does censoring plus case-pack rounding lock
bread orders at a pack multiple? Counts measurement-window decisions where the order-up-to level S is exactly a
multiple of the case pack (so the order adds no rounding headroom) and the next day sold out at exactly that order.
Runs v1 and the v2 DEC-019 B variant (PROPOSED) on calibration seeds, 3 stores. Model code is not modified.
Usage: PYTHONPATH=src python tools/pack_lock_check.py"""
import json
from pathlib import Path

from before_it_spoils import decisions as dec
from before_it_spoils.experiments import simulate
from before_it_spoils.experiments.stages import decision_opts, profiles_for

ROOT = Path(__file__).resolve().parents[1]
SEEDS = json.loads((ROOT / "config/experiment_frozen_v1.json").read_text())["seeds"]["calibration"]
ctx = simulate.build_context("research", profiles_for("research"))
base = decision_opts("research")
res = {}
for vname, do in (("v1", base), ("v2", {**base, "DEC-019": dec.get("DEC-019")["options"]["B"]})):
    for a in (0.45, 0.5, 0.505, 0.55):
        n = lock = sold_out = 0
        for st in ("S1", "S2", "S3"):
            for s in SEEDS:
                r = simulate.run("P0", a, st, "daily_bread", s, "baseline", ctx, trace=True, decision_opts=do)
                days = {d["day"]: d for d in r["trace"]["days"]}
                for x in r["trace"]["decisions"]:
                    t = x["day"]
                    if t <= ctx["warm"] or t + 1 not in days or x["final_qty"] == 0:
                        continue
                    n += 1
                    y = days[t + 1]
                    so = y["observed_sales"] == x["final_qty"] and y["latent_demand"] > x["final_qty"]
                    sold_out += so
                    lock += so and x["order_up_to"] % x["case_pack"] == 0 and x["final_qty"] == x["order_up_to"]
        res[f"{vname}@{a}"] = {"decisions": n, "sold_out_share": round(sold_out / n, 4),
                               "sold_out_at_exact_pack_S_share": round(lock / n, 4)}
        print(vname, a, res[f"{vname}@{a}"])
(ROOT / "outputs/research_v2_diagnostic/pack_lock_check.json").write_text(json.dumps(
    {"provenance": "SIMULATED · read-only diagnostic, P0 daily_bread, calibration seeds, 3 stores", "rows": res}, indent=1))
