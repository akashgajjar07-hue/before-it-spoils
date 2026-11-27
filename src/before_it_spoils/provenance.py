"""Provenance labels used on every exported number and artefact."""
from __future__ import annotations

REAL = "REAL"                  # directly observed in a documented source
DERIVED = "DERIVED"            # computed from identified source inputs
ASSUMED = "ASSUMED"            # documented modelling assumption
SIMULATED = "SIMULATED"        # produced by the fictional simulator
SYNTHETIC = "SYNTHETIC"        # test fixture / demonstration data — never research evidence
HYPOTHETICAL = "HYPOTHETICAL"  # illustrative teaching values
EXPLORATORY = "EXPLORATORY"    # reduced-scope run; cannot replace the frozen research run

ALL = {REAL, DERIVED, ASSUMED, SIMULATED, SYNTHETIC, HYPOTHETICAL, EXPLORATORY}


def label(value, provenance: str, note: str | None = None) -> dict:
    if provenance not in ALL:
        raise ValueError(f"unknown provenance {provenance}")
    out = {"value": value, "provenance": provenance}
    if note:
        out["note"] = note
    return out
