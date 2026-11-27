"""Single entrypoint: ./bis <command>. Fail-closed staged workflow (A validation → B authorization → C analysis → D site)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

from . import config as cfgmod
from . import decisions as dec
from . import paths, state


def _banner(stage):
    print(f"\n━━━ {stage} ━━━", flush=True)


def cmd_test(a) -> int:
    _banner("Tests: validation package (562) + project suite")
    c1 = subprocess.call([sys.executable, "-m", "pytest", "-q", str(paths.VALIDATION / "tests")], cwd=paths.VALIDATION)
    c2 = subprocess.call([sys.executable, "-m", "pytest", "-q", str(paths.ROOT / "tests")] + (["-m", "not slow"] if a.fast else []),
                         cwd=paths.ROOT)
    return 0 if c1 == 0 and c2 == 0 else 1


def cmd_validate(a) -> int:
    _banner("Stage A — validation package")
    code = subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"], cwd=paths.VALIDATION)
    fc = subprocess.call([sys.executable, "-I", "freeze_check.py"], cwd=paths.VALIDATION)
    try:
        h = cfgmod.frozen_hashes()
        cfg_ok = True
    except cfgmod.FrozenConfigError as e:
        print(f"FROZEN CONFIG ERROR: {e}")
        cfg_ok, h = False, {}
    ok = code == 0 and fc == 0 and cfg_ok
    state.mark("validate", "completed" if ok else "failed", pytest=code, freeze_check=fc, config_hashes=h)
    print(f"validate: {'PASSED' if ok else 'FAILED'}")
    return 0 if ok else 1


def cmd_inspect(a) -> int:
    _banner("Stage A — FreshRetailNet-50K acceptance inspection (18 gates)")
    from .ingestion import frn
    code = frn.inspect_data(a.revision)
    print({0: "All 18 gates PASSED.", 2: "One or more mandatory gates FAILED — development stays blocked. Review "
           f"{paths.FRN_REPORT}/frn_acceptance.md; any resolution needs an APPROVED file in config/authorization/gate_resolutions/.",
           1: "Execution error (not a gate result)."}.get(code, str(code)))
    print(f"Artefacts: {paths.FRN_REPORT}")
    return code


def cmd_authorize(a) -> int:
    _banner("Stage B — authorization")
    from .validation import authorization
    pend = [d for d in dec.load_all().values() if d["status"] not in dec.ACCEPTED_STATES]
    if pend:
        print("Note: pending implementation decisions (review with `./bis decisions`):")
        for d in pend:
            print(f"  {d['id']}: {d['title']} [{d['status']}]")
    if a.confirm_explicit_authorization:
        try:
            rec = authorization.non_interactive(a.by, a.confirm_explicit_authorization)
        except authorization.AuthorizationRefused as e:
            print(f"Authorization REFUSED: {e}")
            return 2
    else:
        rec = authorization.interactive()
    return 0 if rec["authorized"] else 2


def cmd_decisions(a) -> int:
    if a.action == "list":
        for d in dec.summary_table():
            print(f"{d['id']}  {d['status']:<18} proposed={d['proposed']} accepted={d['accepted']}  {d['title']}")
        print("\nDetails: config/decisions/<ID>.json  ·  accept: ./bis decisions accept DEC-00X --by \"Your Name\" [--option B]")
        return 0
    if a.action == "show":
        print(json.dumps(dec.get(a.id), indent=1))
        return 0
    if a.action == "accept":
        if not a.id or not a.by:
            print("usage: ./bis decisions accept DEC-00X --by \"Full Name\" [--option A|B]")
            return 2
        d = dec.accept(a.id, a.by, a.option)
        print(f"{d['id']} → {d['status']} option {d.get('accepted_option')} by {d.get('accepted_by')}")
        return 0
    return 2


def _mode(a):
    return "exploratory" if getattr(a, "quick", False) else a.mode


def cmd_real(a) -> int:
    _banner("Stage C — real-data observatory (train split only)")
    from .experiments import stages
    stages.real_data()
    return 0


def cmd_calibrate(a) -> int:
    _banner(f"Stage C — calibration ({_mode(a)})")
    from .experiments import stages
    stages.calibrate(_mode(a), a.workers)
    return 0


def cmd_holdout(a) -> int:
    _banner(f"Stage C — holdout ({_mode(a)})")
    from .experiments import stages
    stages.holdout(_mode(a), a.workers)
    return 0


def cmd_stress(a) -> int:
    _banner(f"Stage C — stress and sensitivity ({_mode(a)})")
    from .experiments import stages
    stages.stress(_mode(a), a.workers)
    return 0


def cmd_analyze(a) -> int:
    _banner(f"Stage C — analysis ({_mode(a)})")
    from .analytics import analysis
    from .experiments import stages
    if _mode(a) == "research":
        stages.require_research("analyze")
    out = analysis.analyze(_mode(a))
    state.mark("analyze", "completed", mode=_mode(a))
    for k, v in out["hypotheses"].items():
        print(f"  {k}: {v.get('verdict', '(descriptive)')}")
    return 0


def cmd_export(a) -> int:
    _banner(f"Exports ({_mode(a)})")
    from .exports import decision_gap, excel, manifest, sqlrun
    from .experiments.stages import out_root
    mode = _mode(a)
    root = out_root(mode)
    an_p = root / "analysis" / "analysis.json"
    an = json.loads(an_p.read_text()) if an_p.exists() else None
    paths.DELIVERABLES.mkdir(parents=True, exist_ok=True)
    wb = excel.build(paths.DELIVERABLES / ("before_it_spoils_planning_workbook.xlsx" if mode == "research"
                                           else f"before_it_spoils_planning_workbook_{mode.upper()}.xlsx"), an, mode)
    print(f"Excel workbook → {wb}  (formulas are not recalculated until opened in Excel or LibreOffice)")
    sql_out = sqlrun.run_sql(mode)
    print(f"SQL results → {sql_out}")
    cens_p = paths.RESEARCH_OUT / "real" / "censoring.json"
    cens = json.loads(cens_p.read_text()) if (mode == "research" and cens_p.exists()) else None
    findings = decision_gap.build(an, cens, mode)
    dg = root / "decision_gap"
    dg.mkdir(parents=True, exist_ok=True)
    (dg / "findings.json").write_text(json.dumps(findings, indent=1, default=str))
    (dg / "findings.md").write_text(decision_gap.to_markdown(findings))
    arts = [wb, dg / "findings.json"] + ([an_p] if an else []) + sorted(sql_out.glob("*.csv"))
    rm = manifest.build(mode, arts)
    (root / "run_manifest.json").write_text(json.dumps(rm, indent=1, default=str))
    state.mark("export", "completed", mode=mode)
    print(f"Decision Gap findings → {dg}\nRun manifest → {root / 'run_manifest.json'}")
    return 0


def cmd_build(a) -> int:
    _banner(f"Stage D — website ({_mode(a)})")
    from .exports import frontend_data
    from .experiments.stages import out_root
    mode = _mode(a)
    if mode == "research":
        from .validation import authorization
        ok, _ = authorization.check()
        if not ok or not (out_root("research") / "analysis" / "analysis.json").exists():
            print("No authorised research outputs: building the site in PENDING-VALIDATION state (no metrics shown).")
    site = frontend_data.build(mode)
    state.mark("build", "completed", mode=mode)
    print(f"Site → {site}  ·  preview: ./bis preview")
    return 0


def cmd_preview(a) -> int:
    print(f"Serving {paths.SITE} at http://localhost:{a.port}  (Ctrl+C to stop)")
    return subprocess.call([sys.executable, "-m", "http.server", str(a.port), "--directory", str(paths.SITE)])


def cmd_demo(a) -> int:
    _banner("SYNTHETIC demonstration (labelled everywhere; not research)")
    from .analytics import analysis
    from .experiments import stages
    sub = None
    if a.smoke:
        sub = [("S1", "strawberries_250g"), ("S2", "daily_bread")]
    stages.calibrate("synthetic", a.workers, store_skus=sub)
    stages.holdout("synthetic", a.workers)
    stages.stress("synthetic", a.workers, scenarios=["rsl_minus_1", "rsl_minus_2", "shift_2h", "moq_doubled"] if a.smoke else None)
    analysis.analyze("synthetic")
    a.mode, a.quick = "synthetic", False
    cmd_export(a)
    cmd_build(a)
    return 0


def cmd_status(a) -> int:
    from .validation import authorization
    for k, v in state.load().items():
        print(f"  {k:<18} {v.get('status')}  {v.get('at', '')}")
    ok, problems = authorization.check()
    print(f"\nAuthorization: {'VALID' if ok else 'NOT VALID'}")
    for p in problems:
        print(f"  - {p}")
    pend = [d["id"] for d in dec.load_all().values() if d["status"] not in dec.ACCEPTED_STATES]
    print(f"Pending decisions: {', '.join(pend) or 'none'}")
    return 0


def cmd_run_all(a) -> int:
    from .experiments import stages
    from .validation import authorization
    steps = [("validate", lambda: cmd_validate(a))]
    if state.status("inspect-data") != "completed" or a.reinspect:
        steps.append(("inspect-data", lambda: cmd_inspect(a)))
    for name, fn in steps:
        code = fn()
        if code != 0:
            print(f"\nSTOPPED at {name} (exit {code}). Nothing downstream was run.")
            return code
    ok, problems = authorization.check()
    if not ok:
        print("\nSTOPPED at Stage B — authorization is required before analytical execution:")
        for p in problems:
            print(f"  - {p}")
        print("Review the validation outputs, then run `./bis authorize`.")
        return 3
    pend = [d for d in dec.load_all().values() if d["status"] not in dec.ACCEPTED_STATES]
    if pend:
        print("\nSTOPPED — implementation decisions must be accepted first: " + ", ".join(d["id"] for d in pend))
        print("Review with `./bis decisions list` / `./bis decisions show DEC-00X`.")
        return 3
    a.mode, a.quick = "research", False
    for name, fn in (("real-data", lambda: cmd_real(a)), ("calibrate", lambda: cmd_calibrate(a)),
                     ("run-holdout", lambda: cmd_holdout(a)), ("run-stress-tests", lambda: cmd_stress(a)),
                     ("analyze", lambda: cmd_analyze(a)), ("export", lambda: cmd_export(a)), ("build", lambda: cmd_build(a))):
        try:
            code = fn()
        except stages.StageBlocked as e:
            print(f"\nSTOPPED at {name}: {e}")
            return 3
        if code != 0:
            print(f"\nSTOPPED at {name} (exit {code}).")
            return code
    print("\nrun-all complete. Outputs: outputs/research · deliverables/ · reports/sql/research · site/")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bis", description="Before It Spoils — fail-closed research pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    def add(name, fn, **kw):
        p = sub.add_parser(name, **kw); p.set_defaults(fn=fn); return p
    p = add("test", cmd_test); p.add_argument("--fast", action="store_true")
    add("validate", cmd_validate)
    p = add("inspect-data", cmd_inspect); p.add_argument("--revision", default=None)
    p = add("authorize", cmd_authorize); p.add_argument("--by", default=None)
    p.add_argument("--confirm-explicit-authorization", action="store_true")
    p = add("decisions", cmd_decisions); p.add_argument("action", choices=["list", "show", "accept"], nargs="?", default="list")
    p.add_argument("id", nargs="?"); p.add_argument("--by"); p.add_argument("--option")
    add("real-data", cmd_real)
    for name, fn in (("calibrate", cmd_calibrate), ("run-holdout", cmd_holdout), ("run-stress-tests", cmd_stress),
                     ("analyze", cmd_analyze), ("export", cmd_export), ("build", cmd_build)):
        p = add(name, fn)
        p.add_argument("--mode", choices=["research", "synthetic", "exploratory"], default="research")
        p.add_argument("--quick", action="store_true", help="EXPLORATORY reduced run (labelled; never replaces research)")
        p.add_argument("--workers", type=int, default=None)
    p = add("demo", cmd_demo); p.add_argument("--workers", type=int, default=None); p.add_argument("--smoke", action="store_true")
    p = add("smoke-test", cmd_demo); p.add_argument("--workers", type=int, default=None); p.set_defaults(smoke=True)
    p = add("preview", cmd_preview); p.add_argument("--port", type=int, default=8000)
    add("status", cmd_status)
    p = add("run-all", cmd_run_all); p.add_argument("--workers", type=int, default=None); p.add_argument("--reinspect", action="store_true")
    p.add_argument("--revision", default=None)
    a = ap.parse_args(argv)
    if not hasattr(a, "mode"):
        a.mode, a.quick = "research", False
    from .experiments.stages import StageBlocked
    try:
        return a.fn(a)
    except (StageBlocked, dec.DecisionPending) as e:
        print(f"\nBLOCKED: {e}")
        return 3
    except cfgmod.FrozenConfigError as e:
        print(f"\nFROZEN CONFIG ERROR: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
