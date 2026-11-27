"""Stage C analysis: network/store/SKU aggregation, frontier, unattainable targets, hypotheses H1–H7, Decision Gap."""
from __future__ import annotations

import json
from collections import defaultdict

import numpy as np

from .. import config as cfgmod
from .. import decisions as dec
from ..experiments import records, runner
from ..experiments.stages import out_root, load_frozen_params
from . import stats


def _group(results, keyf):
    g = defaultdict(list)
    for r in results:
        for rec in r["records"]:
            g[keyf(r["task"], rec)].append(rec)
    return g


def per_seed_network(results, policy, scenario="baseline", target=None):
    """{seed: summarised network record} pooled across all 18 store-SKUs for one policy."""
    g = defaultdict(list)
    for r in results:
        t = r["task"]
        if t["policy"] != policy or t["scenario"] != scenario or (target is not None and t.get("target") != target):
            continue
        for rec in r["records"]:
            g[rec["seed"]].append(rec)
    return {s: records.summarise(v) for s, v in g.items()}


def frontier(cal_results):
    pts = defaultdict(list)
    for r in cal_results:
        t = r["task"]
        pts[(t["policy"], t["alpha"])].extend(r["records"])
        pts[(t["policy"], t["store"], t["sku"], t["alpha"])].extend(r["records"])
    net, cell = [], []
    for k, recs in pts.items():
        s = records.summarise(recs)
        row = {"alpha": k[-1], "policy": k[0], "fill": s["unit_fill_rate"]["value"], "waste_rate": s["waste_rate"]["value"],
               "contribution": s["aed"]["contribution"] / max(1, len({x["seed"] for x in recs})),
               "life_at_sale": s["remaining_life_at_sale"]["value"],
               "inventory_cost": s["aed"]["terminal_inventory_cost"] / max(1, len({x["seed"] for x in recs})),
               "kind": "OBSERVED calibration grid point", "provenance": "SIMULATED"}
        (net if len(k) == 2 else cell).append({**row, **({"store": k[1], "sku": k[2]} if len(k) == 4 else {})})
    for rows in (net,):
        for p in {r["policy"] for r in rows}:
            pr = [r for r in rows if r["policy"] == p and r["fill"] is not None and r["waste_rate"] is not None]
            for r in pr:
                r["non_dominated"] = not any(o["fill"] >= r["fill"] and o["waste_rate"] <= r["waste_rate"] and
                                             (o["fill"] > r["fill"] or o["waste_rate"] < r["waste_rate"]) for o in pr)
    return {"network": sorted(net, key=lambda r: (r["policy"], r["alpha"])), "store_sku": cell}


def interpolate_at_fill(points, target):
    """EXPLORATORY linear interpolation of waste between adjacent observed grid points (never extrapolated)."""
    pts = sorted([(p["fill"], p["waste_rate"]) for p in points if p["fill"] is not None and p["waste_rate"] is not None])
    for (f0, w0), (f1, w1) in zip(pts, pts[1:]):
        if f0 <= target <= f1 and f1 > f0:
            return {"waste_rate": w0 + (w1 - w0) * (target - f0) / (f1 - f0), "kind": "EXPLORATORY interpolation"}
    return {"waste_rate": None, "kind": "outside observed range — not extrapolated"}


def analyze(mode="research"):
    exp = cfgmod.experiment()
    root = out_root(mode)
    B = 10000 if "10,000" in exp["statistics"]["ci"] else int(exp["statistics"]["ci"])
    bseed = int(exp["seeds"]["bootstrap_seed"])
    primary = exp["calibration"]["primary_target"]
    thr_pp = exp["statistics"]["practical_thresholds"]["waste_rate_pp"] / 100.0
    thr_c = exp["statistics"]["practical_thresholds"]["contribution_pct"] / 100.0
    try:
        tol = dec.option("DEC-005", mode)["tolerance_pp"] / 100.0
    except dec.DecisionPending:
        tol = None
    try:
        dec.option("DEC-006", mode)
        rule_ok = True
    except dec.DecisionPending:
        rule_ok = False
    fp = load_frozen_params(mode)
    cal = runner.load_results(root / "calibration")
    hold = runner.load_results(root / "holdout")
    stress = runner.load_results(root / "stress") if (root / "stress" / "tasks").exists() else []
    out = {"mode": mode, "calibration_sha256": fp["sha256"], "matching_tolerance_pp": None if tol is None else tol * 100,
           "verdict_rule": "DEC-006 option A" if rule_ok else "PENDING (DEC-006)"}

    # ---------------- summaries at every level (holdout, primary target)
    levels = {}
    for name, kf in {"policy": lambda t, r: t["policy"], "policy_store": lambda t, r: (t["policy"], t["store"]),
                     "policy_sku": lambda t, r: (t["policy"], t["sku"]),
                     "policy_store_sku": lambda t, r: (t["policy"], t["store"], t["sku"])}.items():
        g = _group([r for r in hold if r["task"].get("target") == primary], kf)
        levels[name] = {"|".join(k) if isinstance(k, tuple) else k: records.summarise(v) for k, v in g.items()}
    out["holdout_summaries"] = levels
    out["simple_mean_of_store_sku_fill"] = {
        p: records.simple_mean_of_ratios({k: v for k, v in _group([r for r in hold if r["task"].get("target") == primary and r["task"]["policy"] == p],
                                                                    lambda t, r: (t["store"], t["sku"])).items()}, "unit_fill_rate")
        for p in ("P0", "P1", "P2a", "P2b", "P3")}
    out["unattainable_targets"] = [v for v in fp["params"].values() if not v["attainable"]]
    out["frontier"] = frontier(cal)
    out["frontier"]["interpolations"] = {p: interpolate_at_fill([x for x in out["frontier"]["network"] if x["policy"] == p], primary)
                                         for p in ("P0", "P1", "P2a", "P2b", "P3")}

    # ---------------- paired comparisons vs P0 (holdout, primary target)
    net = {p: per_seed_network(hold, p, target=primary) for p in ("P0", "P1", "P2a", "P2b", "P3")}

    def paired(pa, pb, metric, rel=False, src=None):
        A, Bn = (src or net)[pa], (src or net)[pb]
        seeds = sorted(set(A) & set(Bn))
        def val(s, m):
            if m == "contribution":
                return s["aed"]["contribution"]
            return s[m]["value"]
        diffs = []
        for sd in seeds:
            a, b = val(A[sd], metric), val(Bn[sd], metric)
            if a is None or b is None:
                diffs.append(np.nan); continue
            diffs.append((a - b) / abs(b) if rel and b else a - b)
        res = stats.paired_bootstrap(diffs, B, bseed)
        fa = np.nanmean([A[s]["unit_fill_rate"]["value"] or np.nan for s in seeds]) if seeds else np.nan
        fb = np.nanmean([Bn[s]["unit_fill_rate"]["value"] or np.nan for s in seeds]) if seeds else np.nan
        res["achieved_fill"] = {pa: float(fa), pb: float(fb), "difference_pp": float((fa - fb) * 100)}
        res["matched"] = None if tol is None else bool(abs(fa - fb) <= tol)
        return res

    comps = {"H2": paired("P2b", "P0", "waste_rate"), "H4": paired("P1", "P0", "waste_rate"),
             "H6": paired("P3", "P2b", "contribution", rel=True)}
    shift = [r for r in stress if r["task"]["scenario"] == "shift_2h"]
    if shift:
        sn = {p: per_seed_network(shift, p, scenario="shift_2h") for p in ("P0", "P1")}
        comps["H4_shift_2h"] = paired("P1", "P0", "waste_rate", src=sn)
    hp = holm({k: v["p_two_sided"] for k, v in comps.items() if k in ("H2", "H4", "H6")}) if rule_ok else {}
    hyps = {}
    spec = {"H2": ("decrease", thr_pp), "H4": ("two-sided", thr_pp), "H6": ("two-sided", thr_c)}
    for k, (direction, thr) in spec.items():
        c = comps[k]
        h = hp.get(k, {})
        hyps[k] = {"type": "confirmatory", "estimate": c["mean"], "ci95_unadjusted": c["ci95"], "p_two_sided": c["p_two_sided"],
                   "p_holm": h.get("p_holm"), "ci_holm_equivalent": stats.holm_ci(c["boot"], h.get("alpha_i")),
                   "achieved_fill": c["achieved_fill"], "matched": c["matched"], "n_seeds": c["n"],
                   "verdict": stats.verdict(c["matched"], h.get("reject", False), c["mean"], thr, direction) if rule_ok
                   else "BLOCKED — verdict rule decision (DEC-006) pending"}
    if "H4_shift_2h" in comps:
        c = comps["H4_shift_2h"]
        hyps["H4"]["under_2h_shift"] = {"estimate": c["mean"], "ci95_unadjusted": c["ci95"], "matched": c["matched"],
                                        "achieved_fill": c["achieved_fill"], "note": "secondary (not in Holm family)"}
    hyps["H1"] = {"type": "control", "verdict": "SEE TEST SUITE: AT-01/AT-02 replicated by the production engine "
                  "(tests/test_core.py); deterministic, not statistical"}
    # H3 mechanism: from traces (P2a decisions where expected outdating > 0)
    tr_dir = root / "traces"
    h3n = h3d = 0
    for p in tr_dir.glob("P2a__*.json") if tr_dir.exists() else []:
        for d in json.loads(p.read_text())["trace"]["decisions"]:
            if d["expected_outdating"] > 0:
                h3d += 1
                h3n += int(d["age_adjusted_proposal"] > d["standard_proposal"])
    hyps["H3"] = {"type": "mechanism (descriptive)", "share_of_days_P2a_orders_more": {"numerator": h3n, "denominator": h3d,
                  "value": h3n / h3d if h3d else None}, "source": "trace seed only (first holdout seed)"}
    # H5: forecast accuracy vs contribution ranking across policy x store-SKU
    pss = levels["policy_store_sku"]
    acc_, con_ = [], []
    for k, s in pss.items():
        acc_.append(s["forecast_wape"]["value"] if s["forecast_wape"]["value"] is not None else np.nan)
        con_.append(s["aed"]["contribution"])
    rho = stats.spearman(-np.array(acc_), con_)
    hyps["H5"] = {"type": "Decision Gap (descriptive)", "spearman_accuracy_vs_contribution": rho,
                  "interpretation": None if rho is None else ("rankings agree perfectly" if rho >= 0.999 else "rankings differ (rho < 1)"),
                  "note": "computed across policy x store-SKU holdout cells; contribution scale differs by SKU"}
    # H7: P2b - P2a waste advantage vs RSL shortening
    h7 = {}
    for sc, label in (("baseline", "0"), ("rsl_minus_1", "-1"), ("rsl_minus_2", "-2")):
        src = hold if sc == "baseline" else [r for r in stress if r["task"]["scenario"] == sc]
        if sc == "baseline":
            a, b = per_seed_network(src, "P2b", target=primary), per_seed_network(src, "P2a", target=primary)
        else:
            a, b = per_seed_network(src, "P2b", scenario=sc), per_seed_network(src, "P2a", scenario=sc)
        seeds = sorted(set(a) & set(b))
        d = [a[s]["waste_rate"]["value"] - b[s]["waste_rate"]["value"] for s in seeds
             if a[s]["waste_rate"]["value"] is not None and b[s]["waste_rate"]["value"] is not None]
        h7[label] = {"mean_difference": float(np.mean(d)) if d else None, "n_seeds": len(d)}
    hyps["H7"] = {"type": "stress (descriptive)", "P2b_minus_P2a_waste_rate_by_rsl_shift": h7}
    out["hypotheses"] = hyps

    # ---------------- stress table
    st_rows = []
    for sc in sorted({r["task"]["scenario"] for r in stress}):
        for p in ("P0", "P1", "P2a", "P2b", "P3"):
            g = [rec for r in stress if r["task"]["scenario"] == sc and r["task"]["policy"] == p for rec in r["records"]]
            if g:
                s = records.summarise(g)
                st_rows.append({"scenario": sc, "policy": p, "fill": s["unit_fill_rate"], "waste_rate": s["waste_rate"],
                                "contribution_per_seed": s["aed"]["contribution"] / max(1, len({x['seed'] for x in g})),
                                "cap_overrides": s["rcp"]["rcp_CAP_OVERRIDE_FOR_AVAILABILITY"],
                                "deferred": s["rcp"]["rcp_DEFERRED_BY_CAP"]})
    out["stress"] = st_rows
    skp = root / "stress" / "skipped.json"
    out["stress_skipped"] = json.loads(skp.read_text()) if skp.exists() else {}
    out["failures"] = [r for r in st_rows if r["policy"] in ("P2b", "P3") and any(
        x["scenario"] == r["scenario"] and x["policy"] == "P0" and r["fill"]["value"] is not None and x["fill"]["value"] is not None
        and r["fill"]["value"] < x["fill"]["value"] - 0.02 for x in st_rows)]
    out["integrity"] = {"identity_failures": sum(records.summarise([rec for r in hold for rec in r["records"]])["identity_failures"] for _ in [0]),
                        "effective_limit_violations": sum(rec["effective_limit_violations"] for r in hold for rec in r["records"])}
    adir = root / "analysis"
    adir.mkdir(parents=True, exist_ok=True)
    (adir / "analysis.json").write_text(json.dumps(out, indent=1, default=_np))
    return out


def holm(p):
    return stats.holm(p)


def _np(o):
    if isinstance(o, np.ndarray):
        return None
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    raise TypeError(type(o))
