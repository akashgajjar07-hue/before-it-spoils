"""Paired bootstrap, two-sided p-values, Holm step-down, verdict rule (DEC-005 / DEC-006)."""
from __future__ import annotations

import numpy as np


def paired_bootstrap(diffs, B: int, seed: int):
    d = np.asarray(diffs, dtype=float)
    d = d[~np.isnan(d)]
    if d.size == 0:
        return {"n": 0, "mean": None, "ci95": [None, None], "p_two_sided": None, "boot": None}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, d.size, size=(B, d.size))
    boot = d[idx].mean(axis=1)
    p = min(1.0, 2 * min((boot <= 0).mean(), (boot >= 0).mean()))
    p = max(p, 1.0 / B)
    return {"n": int(d.size), "mean": float(d.mean()), "ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
            "p_two_sided": float(p), "boot": boot}


def holm(pvals: dict, alpha: float = 0.05) -> dict:
    items = sorted([(p, k) for k, p in pvals.items() if p is not None])
    m = len(items)
    out, running, reject_ok = {}, 0.0, True
    for i, (p, k) in enumerate(items):
        adj = min(1.0, max(running, (m - i) * p))
        running = adj
        level = alpha / (m - i)
        reject_ok = reject_ok and p <= level
        out[k] = {"p": p, "p_holm": adj, "alpha_i": level, "reject": bool(reject_ok)}
    for k, p in pvals.items():
        if p is None:
            out[k] = {"p": None, "p_holm": None, "alpha_i": None, "reject": False}
    return out


def holm_ci(boot, alpha_i):
    if boot is None or alpha_i is None:
        return [None, None]
    return [float(np.percentile(boot, 100 * alpha_i / 2)), float(np.percentile(boot, 100 * (1 - alpha_i / 2)))]


def verdict(matched: bool | None, holm_reject: bool, estimate, threshold, direction: str):
    if matched is None:
        return "BLOCKED — matching tolerance decision (DEC-005) pending"
    if not matched:
        return "INCONCLUSIVE — service not matched within tolerance"
    if estimate is None:
        return "NOT EVALUABLE"
    if direction == "two-sided":
        if not holm_reject:
            return "NO DETECTABLE DIFFERENCE"
        return f"DETECTABLE DIFFERENCE ({'positive' if estimate > 0 else 'negative'})" + \
            ("" if abs(estimate) >= threshold else " BELOW PRACTICAL THRESHOLD")
    beyond = estimate <= -threshold if direction == "decrease" else estimate >= threshold
    right_dir = estimate < 0 if direction == "decrease" else estimate > 0
    if holm_reject and beyond:
        return "SUPPORTED"
    if holm_reject and right_dir:
        return "DETECTABLE BELOW PRACTICAL THRESHOLD"
    return "NOT SUPPORTED"


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = ~(np.isnan(x) | np.isnan(y))
    x, y = x[ok], y[ok]
    if x.size < 3:
        return None
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
    return float(np.corrcoef(rx, ry)[0, 1])
