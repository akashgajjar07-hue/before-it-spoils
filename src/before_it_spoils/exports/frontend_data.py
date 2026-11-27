"""Stage D data: compact, schema-validated JSON for the static site. Never fabricates metrics: missing research
outputs produce explicit PENDING payloads; synthetic mode stamps every payload SYNTHETIC."""
from __future__ import annotations

import datetime as dt
import json
import math
import shutil
from pathlib import Path

import jsonschema
import numpy as np

from .. import config as cfgmod
from .. import decisions as dec
from .. import paths, state
from ..experiments.stages import out_root
from ..inventory.engine import Inventory
from ..policies import projection, rcp
from ..rng import projection_stream


def _w(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, separators=(",", ":"), default=_d))


def _d(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    if isinstance(o, set):
        return sorted(o)
    raise TypeError(type(o))


def teaching() -> dict:
    """AT-01 worked case, computed by the production engine (HYPOTHETICAL inputs)."""
    out = {"provenance": "HYPOTHETICAL", "inputs": {"price": 10, "unit_cost": 6, "demand_per_day": 15,
           "lots": [["A", 0, 20, 4], ["B", 1, 30, 2], ["C", 3, 20, 6]]}}
    for rule in ("FIFO", "FEFO"):
        inv = Inventory("TEACH", "worked_case", 6.0, rule=rule)
        inv.add_opening_lot(20, 4, lot_id="A", receipt_day=0, receipt_seq=1)
        from ..inventory.engine import Order
        inv.place_order(Order("B", 0, 30, 1, 2, 2, "TEACH"))
        inv.place_order(Order("C", 0, 20, 3, 4, 4, "TEACH"))
        days = []
        for t in range(1, 5):
            inv.receive(t)
            r = inv.issue(t, 12, 15)
            e = inv.expire(t)
            inv.check(t + 1)
            days.append({"day": t, "sold": r["sold"], "lost": r["lost"], "expired": e["W"],
                         "lots": [{"lot": _alias(l), "sellable": l.sellable, "last_day": l.last_sellable_day,
                                   "sold_cum": l.flows["SOLD"], "expired_cum": l.flows["W"]} for l in inv.lots.values()]})
        tot = inv.totals()
        out[rule] = {"days": days, "sold": tot["SOLD"], "wasted": tot["W"], "closing": tot["sellable"],
                     "lost": sum(d["lost"] for d in days), "contribution": tot["SOLD"] * 10 - tot["SOLD"] * 6 - tot["W"] * 6}
    return out


def _alias(l):
    return "A" if l.lot_id == "A" else ("B" if l.receipt_day == 1 else "C")


def exhibition() -> dict:
    """Two stores, 100 units each, different remaining life. Computed with the frozen order logic (HYPOTHETICAL)."""
    mu, sigma, L, alpha, cp, rsl_new = 40.0, 12.0, 2, 0.95, 12, 3
    from statistics import NormalDist
    prot = 1 + L
    S = math.ceil(mu * prot + NormalDist().inv_cdf(alpha) * sigma * math.sqrt(prot))
    stores = {"A": [(4, 80), (1, 20)], "B": [(4, 20), (1, 80)]}
    out = {"provenance": "HYPOTHETICAL", "note": "Illustrative calculation with the frozen formulas (protection R+L as in the Rev-03 workbook); not a simulation result.",
           "params": {"mean_daily_demand": mu, "sigma": sigma, "lead_time_days": L, "alpha": alpha, "case_pack": cp,
                      "incoming_life_days": rsl_new, "order_up_to": S}, "stores": {}}
    for name, lots in stores.items():
        t = 0
        lots_view = [(t + life, q) for life, q in lots]
        pr = projection.project(t, lots_view, [], {d: mu for d in range(1, 12)}, sigma, projection_stream(1, name, "exhibit", "P2b", 0),
                                200, list(range(1, L)), L, L + rsl_new - 1)
        IP = sum(q for _, q in lots)
        q_std = max(0, S - IP)
        q_age = max(0, S - IP + pr["expected_outdating"])
        std = rcp.round_order(q_std, cp, 0)
        age = rcp.round_order(min(q_age, pr["cap"]), cp, 0, pr["cap"], pr["stock_at_arrival"] < mu)
        out["stores"][name] = {"lots": [{"remaining_life_days": life, "units": q} for life, q in lots], "units": IP,
                               "expected_outdating_before_arrival": round(pr["expected_outdating"], 2),
                               "freshness_cap": round(pr["cap"], 2), "standard_order": std[0], "standard_reason": std[1],
                               "age_aware_order": age[0], "age_aware_reason": age[1]}
    return out


def _pending(name, reason):
    return {"status": "PENDING", "artifact": name, "reason": reason}


def build(mode: str, site: Path | None = None) -> Path:
    site = site or paths.SITE
    if site.exists():
        shutil.rmtree(site)
    shutil.copytree(paths.FRONTEND_SRC, site)
    data = site / "data"
    root = out_root(mode) if mode in ("research", "synthetic", "exploratory") else None
    analysis_p = root / "analysis" / "analysis.json" if root else None
    has_analysis = bool(analysis_p and analysis_p.exists())
    banner = {"research": None if has_analysis else "PENDING VALIDATION — no authorised research outputs yet. Nothing on this site is a research result.",
              "synthetic": "SYNTHETIC DEMONSTRATION — invented demand shapes, reduced seeds, unaccepted decisions. Not research evidence.",
              "exploratory": "EXPLORATORY QUICK RUN — reduced seeds and grid. Cannot replace the frozen research run."}[mode]
    status = {"mode": mode, "banner": banner, "has_results": has_analysis,
              "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "provenance": {"research": "SIMULATED (fictional network) + REAL/DERIVED (FreshRetailNet shapes)",
                             "synthetic": "SYNTHETIC", "exploratory": "EXPLORATORY"}[mode],
              "stages": state.load()}
    _w(data / "status.json", status)
    _w(data / "teaching.json", teaching())
    _w(data / "exhibition.json", exhibition())
    # real-data observatory
    real = paths.RESEARCH_OUT / "real"
    if mode == "research" and (real / "observatory.json").exists():
        _w(data / "observatory.json", {"status": "OK", **json.loads((real / "observatory.json").read_text()),
                                       "censoring": json.loads((real / "censoring.json").read_text())})
    else:
        _w(data / "observatory.json", _pending("observatory", "Real FreshRetailNet observations appear only after the 18 acceptance gates pass, authorization is recorded and `./bis real-data` has run. Synthetic mode never shows invented 'real' data."))
    # traces
    idx = []
    tdir = root / "traces" if root else None
    if tdir and tdir.exists():
        for p in sorted(tdir.glob("*.json")):
            d = json.loads(p.read_text())
            pol, st, sk = p.stem.split("__")
            compact = {"key": d["key"], "summary": {"fill": d["summary"]["ratios"]["unit_fill_rate"], "waste_rate": d["summary"]["ratios"]["waste_rate"],
                                                    "contribution": d["summary"]["money"]["contribution"]},
                       "days": d["trace"]["days"], "decisions": d["trace"]["decisions"],
                       "lots": [{k: v for k, v in l.items() if k != "events"} for l in d["trace"]["lots"]]}
            _w(data / "traces" / p.name, compact)
            idx.append({"policy": pol, "store": st, "sku": sk, "file": f"traces/{p.name}"})
    _w(data / "traces" / "index.json", {"status": "OK" if idx else "PENDING", "traces": idx, "provenance": status["provenance"]})
    # studio + frontier
    if has_analysis:
        an = json.loads(analysis_p.read_text())
        _w(data / "frontier.json", {"status": "OK", "frontier": an["frontier"], "hypotheses": an["hypotheses"],
                                    "stress": an["stress"], "stress_skipped": an["stress_skipped"], "failures": an["failures"],
                                    "unattainable": an["unattainable_targets"], "matching_tolerance_pp": an["matching_tolerance_pp"],
                                    "holdout_policy": an["holdout_summaries"]["policy"],
                                    "holdout_store_sku": an["holdout_summaries"]["policy_store_sku"], "integrity": an["integrity"]})
    else:
        _w(data / "frontier.json", _pending("frontier", "No analysis outputs for this mode."))
    _w(data / "studio.json", studio(tdir, has_analysis and json.loads(analysis_p.read_text())))
    _w(data / "evidence.json", evidence(mode))
    validate(data)
    return site


def studio(tdir, an):
    if not tdir or not tdir.exists():
        return _pending("studio", "No decision traces yet.")
    should_not, must_inc = None, None
    for p in tdir.glob("*.json"):
        d = json.loads(p.read_text())
        for x in d["trace"]["decisions"]:
            if x["day"] <= 42:
                continue
            gap_down = x["standard_proposal"] - x["final_qty"]
            gap_up = x["age_adjusted_proposal"] - x["standard_proposal"]
            if x["policy"] in ("P2b", "P3") and gap_down > 0 and (should_not is None or gap_down > should_not[0]):
                should_not = (gap_down, x)
            if x["policy"] in ("P2a", "P2b", "P3") and gap_up > 0 and (must_inc is None or gap_up > must_inc[0]):
                must_inc = (gap_up, x)
    pss = (an or {}).get("holdout_summaries", {}).get("policy_store_sku", {}) if an else {}

    def alt(x):
        if not x:
            return None
        k0, k1 = f"P0|{x['store']}|{x['sku']}", f"{x['policy']}|{x['store']}|{x['sku']}"
        if k0 in pss and k1 in pss:
            return {"source": "holdout paired summaries (all holdout seeds, whole measurement window)",
                    "P0": {"fill": pss[k0]["unit_fill_rate"], "waste_rate": pss[k0]["waste_rate"], "contribution": pss[k0]["aed"]["contribution"]},
                    x["policy"]: {"fill": pss[k1]["unit_fill_rate"], "waste_rate": pss[k1]["waste_rate"], "contribution": pss[k1]["aed"]["contribution"]}}
        return None
    return {"status": "OK", "should_not_be_placed": should_not and {**should_not[1], "alternative_outcomes": alt(should_not[1])},
            "must_be_increased": must_inc and {**must_inc[1], "alternative_outcomes": alt(must_inc[1])},
            "note": "Cases are the largest gaps found in the exported decision traces (first holdout seed)."}


def evidence(mode):
    regs = json.loads((paths.ROOT / "research" / "registers.json").read_text())
    acc = paths.FRN_REPORT / "frn_acceptance.json"
    gates = None
    if acc.exists():
        a = json.loads(acc.read_text())
        gates = {"passed": a["acceptance"]["passed"], "failed": a["acceptance"]["failed_gates"], "revision": a["run"]["revision"],
                 "gates": {k: {"passed": v["passed"], "criterion": v["criterion"]} for k, v in a["gates"].items()}}
    ev = paths.FRN_REPORT / "EVIDENCE_SHA256.txt"
    mf = out_root(mode) / "run_manifest.json" if mode != "pending" else None
    return {"registers": regs, "decisions": dec.summary_table(), "gates": gates or _pending("gates", "Run `./bis inspect-data`."),
            "evidence_sha256": ev.read_text() if ev.exists() else None, "frozen_config_sha256": cfgmod.frozen_hashes(),
            "run_manifest": json.loads(mf.read_text()) if mf and mf.exists() else None, "mode": mode}


def validate(data_dir: Path):
    for sp in sorted(paths.SCHEMAS.glob("*.schema.json")):
        name = sp.name.replace(".schema.json", ".json")
        target = data_dir / name if name != "trace.json" else None
        schema = json.loads(sp.read_text())
        if target is not None:
            jsonschema.validate(json.loads(target.read_text()), schema)
        else:
            for tp in (data_dir / "traces").glob("*__*.json"):
                jsonschema.validate(json.loads(tp.read_text()), schema)
