"""Reproducible run manifest."""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.metadata as md
import json
import platform
import subprocess

from .. import __version__, config as cfgmod, paths, state


def _git():
    try:
        return subprocess.run(["git", "describe", "--always", "--dirty"], cwd=paths.ROOT, capture_output=True,
                              text=True, timeout=5).stdout.strip() or None
    except Exception:
        return None


def source_tree_hash() -> str:
    h = hashlib.sha256()
    for p in sorted((paths.ROOT / "src").rglob("*.py")):
        h.update(str(p.relative_to(paths.ROOT)).encode()); h.update(p.read_bytes())
    return h.hexdigest()


def build(mode: str, artifacts: list) -> dict:
    deps = {}
    for d in ("numpy", "pyarrow", "duckdb", "openpyxl", "huggingface_hub", "jsonschema", "pytest"):
        try:
            deps[d] = md.version(d)
        except md.PackageNotFoundError:
            deps[d] = None
    rev = (paths.FRN_REPORT / "frn_revision.txt").read_text().strip() if (paths.FRN_REPORT / "frn_revision.txt").exists() else None
    man = paths.FRN_REPORT / "snapshot_manifest.json"
    calib = None
    from ..experiments.stages import out_root
    cp = out_root(mode) / "calibration" / "calibrated_params.json"
    if cp.exists():
        calib = json.loads(cp.read_text()).get("sha256")
    exp = cfgmod.experiment()
    return {
        "code_version": {"package": __version__, "git": _git(), "source_tree_sha256": source_tree_hash()},
        "mode": mode, "dataset_revision": rev,
        "dataset_manifest_sha256": hashlib.sha256(man.read_bytes()).hexdigest() if man.exists() else None,
        "frozen_config_sha256": cfgmod.frozen_hashes(), "calibration_params_sha256": calib,
        "seeds": exp["seeds"], "dependencies": deps, "python": platform.python_version(), "platform": platform.platform(),
        "executed_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stage_status": state.load(),
        "artifacts": {str(p.relative_to(paths.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts if p.exists()},
    }
