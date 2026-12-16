"""Versioned decision registry.

The frozen package left a number of implementation ambiguities (and two genuine contradictions). None of them is
resolved silently: each is a JSON record in config/decisions/. Research-mode stages that depend on a decision refuse
to run until its status is ACCEPTED (by Akash, with name and date) or ACCEPTED_BY_BRIEF (explicitly mandated by the
implementation brief). Synthetic demonstrations may run on PROPOSED options and are labelled accordingly.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import paths

ACCEPTED_STATES = {"ACCEPTED", "ACCEPTED_BY_BRIEF"}


class DecisionPending(RuntimeError):
    pass


def _path(dec_id: str) -> Path:
    return paths.DECISIONS / f"{dec_id}.json"


def load_all() -> dict:
    out = {}
    for p in sorted(paths.DECISIONS.glob("DEC-*.json")):
        d = json.loads(p.read_text())
        out[d["id"]] = d
    return out


def get(dec_id: str) -> dict:
    return json.loads(_path(dec_id).read_text())


def option(dec_id: str, mode: str = "research") -> dict:
    """Return the parameters of the governing option.
    research mode: requires ACCEPTED/ACCEPTED_BY_BRIEF; synthetic/exploratory: PROPOSED option allowed (labelled)."""
    d = get(dec_id)
    if d["status"] in ACCEPTED_STATES:
        key = d.get("accepted_option") or d["proposed_option"]
        return {**d["options"][key], "_decision": dec_id, "_option": key, "_status": d["status"]}
    if mode == "research":
        raise DecisionPending(
            f"{dec_id} ({d['title']}) is {d['status']}. Review config/decisions/{dec_id}.json and run "
            f"`./bis decisions accept {dec_id} --by \"Your Name\"` (or choose another option) before research runs.")
    key = d["proposed_option"]
    return {**d["options"][key], "_decision": dec_id, "_option": key, "_status": "PROPOSED (unaccepted — demo only)"}


def blocking(stage: str) -> list:
    return [d for d in load_all().values() if stage in d.get("blocks", []) and d["status"] not in ACCEPTED_STATES]


def accept(dec_id: str, by: str, opt: str | None = None) -> dict:
    if not by or len(by.strip()) < 3:
        raise ValueError("a named person is required to accept a decision")
    d = get(dec_id)
    if d["status"] == "ACCEPTED_BY_BRIEF":
        return d
    opt = opt or d["proposed_option"]
    if opt not in d["options"]:
        raise ValueError(f"{dec_id} has no option {opt}; options: {sorted(d['options'])}")
    d.update(status="ACCEPTED", accepted_option=opt, accepted_by=by.strip(),
             accepted_on=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    d["version"] = int(d.get("version", 1)) + 1
    _path(dec_id).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    return d


def summary_table() -> list:
    return [{"id": d["id"], "title": d["title"], "status": d["status"], "proposed": d["proposed_option"],
             "accepted": d.get("accepted_option"), "blocks": d.get("blocks", [])} for d in load_all().values()]


def blocking_pending() -> list:
    """Decisions that are not accepted AND block a pipeline stage. Opt-in research diagnostics (DEC-019, DEC-020)
    have no blocked stages, so they never stop the published v1 pipeline; their own scripts label their outputs."""
    return [d for d in load_all().values() if d["status"] not in ACCEPTED_STATES and d.get("blocks")]
