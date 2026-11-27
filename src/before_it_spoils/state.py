"""Stage status tracking: completed / failed / pending / skipped, with timestamps and evidence hashes."""
from __future__ import annotations

import datetime as dt
import json

from . import paths

STAGES = ["validate", "inspect-data", "authorize", "real-data", "calibrate", "run-holdout", "run-stress-tests",
          "analyze", "export", "build"]


def load() -> dict:
    if paths.STATE.exists():
        return json.loads(paths.STATE.read_text())
    return {s: {"status": "pending"} for s in STAGES}


def mark(stage: str, status: str, **info) -> None:
    assert status in {"completed", "failed", "pending", "skipped", "running"}
    st = load()
    st[stage] = {"status": status, "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **info}
    paths.STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = paths.STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1))
    tmp.replace(paths.STATE)


def status(stage: str) -> str:
    return load().get(stage, {}).get("status", "pending")
