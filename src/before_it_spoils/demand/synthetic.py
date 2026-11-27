"""SYNTHETIC demonstration shapes — clearly labelled, never research evidence.
Used only by `bis smoke-test` / `bis demo` and by tests, and only when real train-split profiles are unavailable."""
from __future__ import annotations

import hashlib
import json

import numpy as np

from .profiles import flat_profile


def synthetic_profiles() -> dict:
    h = np.arange(24)
    w = np.where((h >= 7) & (h < 23), 0.6 + np.exp(-((h - 11) ** 2) / 6.0) + 1.3 * np.exp(-((h - 18.5) ** 2) / 5.0), 0.0)
    w = w / w.sum()
    dow = np.array([0.94, 0.92, 0.95, 0.98, 1.06, 1.12, 1.03])
    out = {"pooled": {"hourly": w.round(6).tolist(), "dow": (dow / dow.mean()).round(6).tolist(),
                      "provenance": "SYNTHETIC", "note": "Invented demonstration shape — not FreshRetailNet data"},
           "flat": {"hourly": flat_profile().round(6).tolist(), "dow": [1.0] * 7, "provenance": "ASSUMED"}}
    out["_hash"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()
    out["_provenance"] = "SYNTHETIC"
    return out
