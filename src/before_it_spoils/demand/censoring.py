"""Artificial censoring experiment on previously available observations (DEC-016).

Truth is known because only fully-available days are censored. The eval split is never touched. Errors are
dimensionless (normalised units cancel)."""
from __future__ import annotations

import numpy as np

from . import m2v2
from .profiles import hourly_profile


def _empirical_tau(fit_first_hours: np.ndarray, default=(14, 22)) -> np.ndarray:
    taus = np.asarray(fit_first_hours, dtype=int)
    return taus if taus.size else np.arange(*default)


def run_series(hours_sale, fully_available, weekdays, first_stockout_hours_fit, rng, design: str):
    """hours_sale [days,24] (train days, chronological); returns list of per-day results for the test third."""
    hs = np.asarray(hours_sale, dtype=float)
    fa = np.asarray(fully_available, dtype=bool)
    wd = np.asarray(weekdays, dtype=int)
    n = hs.shape[0]
    cut = (2 * n) // 3
    fit_idx = np.arange(cut)
    test_idx = np.array([i for i in range(cut, n) if fa[i] and hs[i].sum() > 0], dtype=int)
    if test_idx.size == 0 or not fa[fit_idx].any():
        return []
    try:
        profile, _ = hourly_profile(hs[fit_idx], fa[fit_idx])
    except ValueError:
        return []
    totals = hs.sum(axis=1)
    taus = np.sort(_empirical_tau(first_stockout_hours_fit))
    ranks = {i: r for r, i in enumerate(test_idx[np.argsort(totals[test_idx])])}
    out = []
    for i in test_idx:
        r = ranks[i] / max(1, test_idx.size - 1)
        u = rng.random()
        if design == "random":
            censor = True
            tau = int(taus[min(int(u * taus.size), taus.size - 1)])
        elif design == "demand_dependent":
            censor = rng.random() < 0.25 + 0.5 * r
            q = u * (1 - 0.6 * r)
            tau = int(taus[min(int(q * taus.size), taus.size - 1)])
        else:
            raise ValueError(design)
        if not censor:
            continue
        avail = np.arange(24) < tau
        observed = float(hs[i][avail].sum())
        truth = float(totals[i])
        fallback = m2v2.dow_fallback(totals[fit_idx], wd[fit_idx], fa[fit_idx], wd[i])
        est = m2v2.estimate_day(observed, avail, profile, fallback)
        m1 = fallback                                   # in-stock-day DOW mean (Project 1's method)
        out.append({"truth": truth, "M0": observed, "M1": m1, "M2": est["estimate"], "method": est["method"],
                    "share": est["share"], "tau": tau})
    return out


def summarise(rows: list) -> dict:
    if not rows:
        return {"n_days": 0}
    truth = np.array([r["truth"] for r in rows])
    res = {"n_days": len(rows)}
    for m in ("M0", "M1", "M2"):
        est = np.array([r[m] for r in rows])
        den = float(truth.sum())
        res[m] = {"relative_bias": {"numerator": float((est - truth).sum()), "denominator": den,
                                    "value": float((est - truth).sum() / den) if den else None},
                  "wape": {"numerator": float(np.abs(est - truth).sum()), "denominator": den,
                           "value": float(np.abs(est - truth).sum() / den) if den else None}}
    meth = [r["method"] for r in rows]
    res["m2_method_counts"] = {k: meth.count(k) for k in sorted(set(meth))}
    shares = np.array([r["share"] for r in rows])
    for name, mask in (("early_censoring_share_lt_0.5", shares < 0.5), ("late_censoring_share_ge_0.5", shares >= 0.5)):
        if mask.any():
            t = truth[mask]
            res[name] = {m: float((np.array([r[m] for r, k in zip(rows, mask) if k]) - t).sum() / t.sum()) if t.sum() else None
                         for m in ("M0", "M1", "M2")}
            res[name]["n_days"] = int(mask.sum())
    return res
