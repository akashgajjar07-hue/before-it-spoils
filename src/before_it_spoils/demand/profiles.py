"""Dimensionless demand shapes. Real-data use: TRAIN split only, fully-available days only."""
from __future__ import annotations

import numpy as np

HOURS = 24


def hourly_profile(hours_sale: np.ndarray, fully_available: np.ndarray, prior=None, prior_weight_days: float = 0.0):
    """Ratio-of-sums profile from fully available days, optionally shrunk to a prior with weight n/(n+prior_weight)."""
    hs = np.asarray(hours_sale, dtype=float)
    fa = np.asarray(fully_available, dtype=bool)
    if hs.ndim != 2 or hs.shape[1] != HOURS:
        raise ValueError("hours_sale must be [days, 24]")
    sel = hs[fa]
    n = int(sel.shape[0])
    tot = sel.sum()
    emp = sel.sum(axis=0) / tot if tot > 0 else None
    if prior is None:
        if emp is None:
            raise ValueError("no fully-available days with positive sales and no prior")
        return emp, n
    prior = np.asarray(prior, dtype=float)
    prior = prior / prior.sum()
    if emp is None:
        return prior, 0
    wgt = n / (n + prior_weight_days) if prior_weight_days > 0 else 1.0
    out = wgt * emp + (1 - wgt) * prior
    return out / out.sum(), n


def dow_index(daily_totals: np.ndarray, weekdays: np.ndarray, fully_available: np.ndarray) -> np.ndarray:
    """Mean daily total by weekday over fully available days, normalised to mean 1 (weekday 0 = Monday)."""
    t = np.asarray(daily_totals, dtype=float)
    wd = np.asarray(weekdays, dtype=int)
    fa = np.asarray(fully_available, dtype=bool)
    idx = np.ones(7)
    means = []
    for d in range(7):
        m = t[fa & (wd == d)]
        means.append(m.mean() if m.size else np.nan)
    means = np.array(means)
    if np.all(np.isnan(means)) or np.nanmean(means) <= 0:
        return idx
    means = np.where(np.isnan(means), np.nanmean(means), means)
    return means / means.mean()


def flat_profile(open_hour: int = 7, close_hour: int = 23) -> np.ndarray:
    w = np.zeros(HOURS)
    w[open_hour:close_hour] = 1.0
    return w / w.sum()
