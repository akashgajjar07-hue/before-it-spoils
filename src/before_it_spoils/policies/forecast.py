"""Planner forecast: day-of-week mean over the trailing 28 days of the policy's input series.
P0/P2a/P2b use observed (censored) sales; P1/P3 use M2-v2 estimates. Information set: days <= t only."""
from __future__ import annotations

import math

import numpy as np

WINDOW = 28


def dow_forecast(values, weekdays, upto_index: int, target_weekdays, prior_mean: float, prior_cv: float,
                 min_history: int = 7) -> tuple:
    """Return (means for target weekdays, sigma, used_prior). values/weekdays are arrays over history days."""
    lo = max(0, upto_index - WINDOW)
    v = np.asarray(values[lo:upto_index], dtype=float)
    wd = np.asarray(weekdays[lo:upto_index], dtype=int)
    if v.size < min_history:
        means = np.full(len(target_weekdays), prior_mean)
        return means, max(prior_cv * prior_mean, 0.1 * prior_mean), True
    overall = float(v.mean())
    by_wd = {}
    for d in range(7):
        x = v[wd == d]
        by_wd[d] = float(x.mean()) if x.size else overall
    resid = v - np.array([by_wd[d] for d in wd])
    sigma = float(np.std(resid, ddof=1)) if v.size > 1 else 0.0
    sigma = max(sigma, 0.1 * overall) if overall > 0 else max(sigma, 0.1)
    return np.array([by_wd[d] for d in target_weekdays]), sigma, False


def nb_params(mean: float, sigma: float):
    """Moment-matched NB (shape k) or Poisson when sigma^2 <= mean (DEC-013)."""
    var = sigma * sigma
    if mean <= 0:
        return 0.0, math.inf
    if var <= mean + 1e-9:
        return mean, math.inf
    return mean, mean * mean / (var - mean)
