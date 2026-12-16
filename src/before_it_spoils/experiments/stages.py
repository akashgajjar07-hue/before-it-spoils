"""Stage C orchestration: real-data processing, calibration, holdout, stress/sensitivity — fail-closed."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .. import config as cfgmod
from .. import decisions as dec
from .. import paths, state
from ..demand.synthetic import synthetic_profiles
from . import records, runner, simulate


class StageBlocked(RuntimeError):
    pass


def out_root(mode: str) -> Path:
    return {"research": paths.RESEARCH_OUT, "synthetic": paths.SYNTHETIC_OUT, "exploratory": paths.EXPLORATORY_OUT}[mode]


def require_research(stage: str, decisions_required: bool = True):
    from ..validation import authorization
    ok, problems = authorization.check()
    if not ok:
        raise StageBlocked(f"{stage} blocked (Stage B):\n  - " + "\n  - ".join(problems))
    pend = dec.blocking(stage) if decisions_required else []
    if pend:
        raise StageBlocked(f"{stage} blocked by pending decisions: " + ", ".join(f"{d['id']} ({d['title']})" for d in pend))
    from ..ingestion.frn import authenticated_snapshot
    authenticated_snapshot()


def profiles_for(mode: str) -> dict:
    if mode == "synthetic":
        return synthetic_profiles()
    p = paths.PROCESSED / "profiles_train.json"
    if not p.exists():
        raise StageBlocked("data/processed/profiles_train.json missing — run `./bis real-data` first")
    return json.loads(p.read_text())


def decision_opts(mode: str) -> dict:
    out = {}
    for d in ("DEC-002", "DEC-008", "DEC-009", "DEC-010", "DEC-019"):
        try:
            out[d] = dec.option(d, mode)
        except dec.DecisionPending:
            out[d] = None
    return out


def real_data():
    from ..analytics import observatory
    from ..ingestion import frn, reader
    require_research("real-data")
    snap = frn.authenticated_snapshot()
    sel_path = paths.FRN_REPORT / "selected_series.csv"
    series_list = reader.selected_series(sel_path)
    series = reader.read_train_series(snap, series_list)
    sel_sha = frn.sha256(sel_path)
    prof = observatory.build_profiles(series, snap["revision"], sel_sha)
    paths.PROCESSED.mkdir(parents=True, exist_ok=True)
    (paths.PROCESSED / "profiles_train.json").write_text(json.dumps(prof, indent=1))
    out = paths.RESEARCH_OUT / "real"
    out.mkdir(parents=True, exist_ok=True)
    (out / "observatory.json").write_text(json.dumps({**observatory.observatory(series), "revision": snap["revision"],
                                                      "licence": snap["licence"], "selection_sha256": sel_sha}, indent=1))
    (out / "censoring.json").write_text(json.dumps(observatory.censoring_experiment(series), indent=1))
    state.mark("real-data", "completed", series=len(series))
    print(f"real-data complete: {len(series)} series → {out}")


def _seeds(mode, kind, exp):
    s = exp["seeds"]
    if mode == "research":
        return {"calibration": s["calibration"], "holdout": s["holdout"], "stress": s["stress"]}[kind]
    if mode == "exploratory":
        return {"calibration": s["calibration"][:3], "holdout": s["holdout"][:10], "stress": s["stress"][:5]}[kind]
    return {"calibration": s["calibration"][:2], "holdout": s["holdout"][:4], "stress": s["stress"][:2]}[kind]


def _grid(mode):
    g = cfgmod.alpha_grid()
    return g if mode == "research" else g[::10] + [g[-1]] if mode == "exploratory" else [0.5, 0.7, 0.8, 0.9, 0.95, 0.99]


def calibrate(mode="research", workers=None, policies=None, store_skus=None):
    if mode in ("research", "exploratory"):
        require_research("calibrate", decisions_required=(mode == "research"))
    state.mark("calibrate", "running", mode=mode)
    ctx = simulate.build_context(mode, profiles_for(mode))
    exp = cfgmod.experiment()
    seeds = _seeds(mode, "calibration", exp)
    tasks = [{"kind": "calibration", "scenario": "baseline", "policy": p, "store": st, "sku": sk, "alpha": a, "seeds": seeds}
             for p in (policies or simulate.POLICIES) for st, sk in (store_skus or _store_skus(ctx)) for a in _grid(mode)]
    out = out_root(mode) / "calibration"
    runner.run_tasks(tasks, out, ctx, decision_opts(mode), workers, label=f"calibrate:{mode}")
    freeze(mode)
    state.mark("calibrate", "completed", mode=mode, tasks=len(tasks))


def _store_skus(ctx):
    return [(st, sk) for st in ctx["stores"] for sk in ctx["skus"]]


def freeze(mode):
    """Smallest alpha on the grid whose MEAN per-seed achieved unit fill rate >= target (frozen rule)."""
    out = out_root(mode) / "calibration"
    res = runner.load_results(out)
    targets = cfgmod.experiment()["calibration"]["target_achieved_fill_rates"]
    by = {}
    for r in res:
        t = r["task"]
        fills = [x["sold"] / x["demand"] for x in r["records"] if x["demand"] > 0]
        by.setdefault((t["policy"], t["store"], t["sku"]), []).append((t["alpha"], sum(fills) / len(fills) if fills else None))
    params = {}
    for (p, st, sk), pts in sorted(by.items()):
        pts.sort()
        for tg in targets:
            hit = next((a for a, f in pts if f is not None and f >= tg), None)
            params[f"{p}|{st}|{sk}|{tg}"] = {
                "policy": p, "store": st, "sku": sk, "target": tg,
                "alpha": hit if hit is not None else pts[-1][0], "attainable": hit is not None,
                "achieved_calibration_fill": next((f for a, f in pts if a == (hit if hit is not None else pts[-1][0])), None)}
    payload = {"mode": mode, "rule": "smallest alpha with mean per-seed achieved fill >= target; unattainable -> max alpha, flagged",
               "params": params}
    blob = json.dumps(payload, sort_keys=True).encode()
    payload["sha256"] = hashlib.sha256(blob).hexdigest()
    (out / "calibrated_params.json").write_text(json.dumps(payload, indent=1))
    return payload


def load_frozen_params(mode):
    p = out_root(mode) / "calibration" / "calibrated_params.json"
    if not p.exists():
        raise StageBlocked("calibrated_params.json missing — run calibration first")
    d = json.loads(p.read_text())
    sha = d.pop("sha256")
    if hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest() != sha:
        raise StageBlocked("calibrated_params.json was modified after freezing")
    d["sha256"] = sha
    return d


def holdout(mode="research", workers=None):
    if mode in ("research", "exploratory"):
        require_research("run-holdout", decisions_required=(mode == "research"))
    ctx = simulate.build_context(mode, profiles_for(mode))
    fp = load_frozen_params(mode)
    seeds = _seeds(mode, "holdout", cfgmod.experiment())
    tasks = [{"kind": "holdout", "scenario": "baseline", "policy": v["policy"], "store": v["store"], "sku": v["sku"],
              "alpha": v["alpha"], "target": v["target"], "calib_sha": fp["sha256"], "seeds": seeds}
             for v in fp["params"].values()]
    runner.run_tasks(tasks, out_root(mode) / "holdout", ctx, decision_opts(mode), workers, label=f"holdout:{mode}")
    write_traces(mode, ctx, fp, seeds[0])
    state.mark("run-holdout", "completed", mode=mode, calib_sha=fp["sha256"])


def write_traces(mode, ctx, fp, seed):
    primary = cfgmod.experiment()["calibration"]["primary_target"]
    tdir = out_root(mode) / "traces"
    tdir.mkdir(parents=True, exist_ok=True)
    dopts = decision_opts(mode)
    for v in fp["params"].values():
        if v["target"] != primary:
            continue
        p = tdir / f"{v['policy']}__{v['store']}__{v['sku']}.json"
        if p.exists():
            continue
        r = simulate.run(v["policy"], v["alpha"], v["store"], v["sku"], seed, "baseline", ctx, trace=True, decision_opts=dopts)
        p.write_text(json.dumps({"key": r["key"], "trace": r["trace"], "summary": {k: r[k] for k in ("units", "ratios", "money")}}))


def stress(mode="research", workers=None, scenarios=None):
    if mode in ("research", "exploratory"):
        require_research("run-stress-tests", decisions_required=(mode == "research"))
    ctx = simulate.build_context(mode, profiles_for(mode))
    fp = load_frozen_params(mode)
    primary = cfgmod.experiment()["calibration"]["primary_target"]
    seeds = _seeds(mode, "stress", cfgmod.experiment())
    dopts = decision_opts(mode)
    run_list, skipped = [], {}
    for sc in (scenarios or (simulate.STRESS + simulate.SENSITIVITY)):
        need = simulate.SCENARIO_DECISIONS.get(sc, []) + (["DEC-010"] if sc in simulate.STRESS else [])
        missing = [d for d in need if dopts.get(d) is None or (mode == "research" and dopts[d]["_status"] not in dec.ACCEPTED_STATES)]
        if missing:
            skipped[sc] = f"SKIPPED — pending decisions {missing}"
            continue
        run_list.append(sc)
    tasks = [{"kind": "stress", "scenario": sc, "policy": v["policy"], "store": v["store"], "sku": v["sku"],
              "alpha": v["alpha"], "calib_sha": fp["sha256"], "seeds": seeds}
             for sc in run_list for v in fp["params"].values() if v["target"] == primary]
    out = out_root(mode) / "stress"
    runner.run_tasks(tasks, out, ctx, dopts, workers, label=f"stress:{mode}")
    (out / "skipped.json").write_text(json.dumps(skipped, indent=1))
    state.mark("run-stress-tests", "completed", mode=mode, skipped=list(skipped))
