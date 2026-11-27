"""Stage B — manual authorization record. Never completed automatically.

The record binds to the exact validation evidence (hash of frn_acceptance.json, EVIDENCE_SHA256.txt, frozen config
hashes). If any of those change after authorization, the record becomes invalid and research stages stop.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json

from .. import config as cfgmod
from .. import paths, state

MANUAL = [
    ("C8_explicit_authorization", "I explicitly authorise Stage C analytical execution and Stage D website generation."),
]

# Former manual conditions C3–C7, removed from the authorization gate by Akash Gajjar (see config/decisions/DEC-018.json).
# They are recorded in every authorization record as deferred follow-ups and are NOT completed.
DEFERRED_STATUS = "DEFERRED — not completed"
DEFERRED_FOLLOWUPS = [
    ("C3_results_reviewed", "Gate report review: the FreshRetailNet acceptance report (frn_acceptance.md / .json) reviewed by a named reviewer."),
    ("C4_excel_rebuilt", "Excel FEFO rebuild: FEFO ledger rebuilt in Excel from a blank sheet, reproducing AT-01 and AT-02."),
    ("C5_date_marking_sources", "UAE date-marking sources (ADAFSA CoP 5/2019; GSO 150) read and recorded as binding vs guidance."),
    ("C6_practitioner_contacts", "Two practitioner contacts requested and outcomes (including no reply) recorded."),
    ("C7_last_dose_scope_split", "Last Dose scope split: scope split with Project 05 The Last Dose agreed in writing."),
]
MIN_NAME_LEN = 3


def evidence_hash() -> str:
    h = hashlib.sha256()
    for name in ("frn_acceptance.json", "EVIDENCE_SHA256.txt", "snapshot_manifest.json"):
        p = paths.FRN_REPORT / name
        h.update(name.encode())
        h.update(p.read_bytes() if p.exists() else b"MISSING")
    h.update(json.dumps(cfgmod.frozen_hashes(), sort_keys=True).encode())
    return h.hexdigest()


def auto_checks() -> dict:
    out = {}
    out["C1_tests_and_freeze"] = {"passed": state.status("validate") == "completed",
                                  "detail": "requires `./bis validate` to have completed on this machine"}
    acc_p = paths.FRN_REPORT / "frn_acceptance.json"
    if not acc_p.exists():
        out["C2_dataset_gates"] = {"passed": False, "detail": "no frn_acceptance.json — run `./bis inspect-data`"}
    else:
        acc = json.loads(acc_p.read_text())
        failed = acc["acceptance"]["failed_gates"]
        res_dir = paths.CONFIG / "authorization" / "gate_resolutions"
        unresolved = []
        for g in failed:
            rp = res_dir / f"{g}.json"
            ok = rp.exists() and json.loads(rp.read_text()).get("status") == "APPROVED"
            if not ok:
                unresolved.append(g)
        out["C2_dataset_gates"] = {"passed": not unresolved and acc["run"]["scope"] == "FULL",
                                   "detail": {"failed_gates": failed, "unresolved": unresolved,
                                              "resolution_files": str(res_dir)}}
    return out


def load() -> dict | None:
    return json.loads(paths.AUTHORIZATION.read_text()) if paths.AUTHORIZATION.exists() else None


def check() -> tuple[bool, list]:
    problems = []
    rec = load()
    if rec is None:
        return False, ["no authorization record — run `./bis authorize` after reviewing validation outputs"]
    if not rec.get("authorized"):
        problems.append("authorization record exists but authorized = false")
    for key, _ in MANUAL:
        if not rec.get("conditions", {}).get(key, {}).get("confirmed"):
            problems.append(f"condition {key} not confirmed")
    for key, v in auto_checks().items():
        if not v["passed"]:
            problems.append(f"automatic check {key} failed: {v['detail']}")
    try:
        if rec.get("evidence_hash") != evidence_hash():
            problems.append("validation evidence changed after authorization — re-run `./bis authorize`")
    except cfgmod.FrozenConfigError as e:
        problems.append(str(e))
    return (not problems), problems


def deferred_followups() -> dict:
    return {key: {"status": DEFERRED_STATUS, "text": text} for key, text in DEFERRED_FOLLOWUPS}


def _write_record(name: str, conds: dict, autos: dict, method: str, print_fn=print) -> dict:
    authorized = all(c["confirmed"] for c in conds.values()) and all(v["passed"] for v in autos.values()) \
        and len(name) >= MIN_NAME_LEN
    rec = {"authorized": authorized, "by": name,
           "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "method": method, "conditions": conds, "automatic_checks": autos,
           "deferred_followups": deferred_followups(), "evidence_hash": evidence_hash()}
    paths.AUTHORIZATION.parent.mkdir(parents=True, exist_ok=True)
    paths.AUTHORIZATION.write_text(json.dumps(rec, indent=1, default=str) + "\n")
    state.mark("authorize", "completed" if authorized else "failed", by=name)
    print_fn(f"\nAuthorization {'GRANTED' if authorized else 'NOT granted'} → {paths.AUTHORIZATION}")
    print_fn("Deferred follow-ups (" + DEFERRED_STATUS + "): " + ", ".join(k for k, _ in DEFERRED_FOLLOWUPS))
    return rec


def interactive(input_fn=input, print_fn=print) -> dict:
    print_fn("\nStage B — Authorization. Nothing is confirmed automatically. Type YES (exactly) to confirm a condition.\n")
    autos = auto_checks()
    for k, v in autos.items():
        print_fn(f"  [{'PASS' if v['passed'] else 'FAIL'}] {k}: {v['detail']}")
    name = input_fn("\nYour full name: ").strip()
    conds = {}
    for key, text in MANUAL:
        ans = input_fn(f"\n{key}\n  {text}\n  Confirm? (YES/no): ").strip()
        note = input_fn("  Evidence note / file path (optional): ").strip() if ans == "YES" else ""
        conds[key] = {"confirmed": ans == "YES", "note": note}
    return _write_record(name, conds, autos, "interactive", print_fn)


def non_interactive(name: str | None, confirm_explicit: bool, print_fn=print) -> dict:
    """`./bis authorize --by NAME --confirm-explicit-authorization`. Refuses (writes nothing, raises) if the name is
    shorter than 3 characters, the flag is absent, or any automatic check fails."""
    name = (name or "").strip()
    if not confirm_explicit:
        raise AuthorizationRefused("--confirm-explicit-authorization is required for non-interactive authorization")
    if len(name) < MIN_NAME_LEN:
        raise AuthorizationRefused(f"--by name must be at least {MIN_NAME_LEN} characters (got {name!r})")
    autos = auto_checks()
    for k, v in autos.items():
        print_fn(f"  [{'PASS' if v['passed'] else 'FAIL'}] {k}: {v['detail']}")
    failed = [k for k, v in autos.items() if not v["passed"]]
    if failed:
        raise AuthorizationRefused(f"automatic check(s) failed: {', '.join(failed)}")
    conds = {key: {"confirmed": True, "note": f"confirmed non-interactively via --confirm-explicit-authorization by {name}",
                   "text": text} for key, text in MANUAL}
    return _write_record(name, conds, autos, "non-interactive --confirm-explicit-authorization", print_fn)


class AuthorizationRefused(RuntimeError):
    pass
