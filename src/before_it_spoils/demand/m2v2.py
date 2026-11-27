"""M2-v2 hidden-demand reconstruction (supporting layer).

    A_t   = hours that were available (in stock) on day t — any number of windows
    W_t   = sum_{h in A_t} w(h)            (share of expected daily demand that fell in available hours)
    D_hat = max(S_t, S_t / W_t)            if W_t >= W_min (0.35, frozen)
          = max(S_t, fallback)              if 0 < W_t < W_min            -> FALLBACK_LOW_SHARE
          = max(S_t, fallback)              if W_t == 0 (full-day stockout) -> IMPUTED_FULL_DAY (forecast-based)
    fallback = DOW-adjusted mean of fully-available days in the information set available at the decision time.
The estimate is never below observed sales. A sensitivity range (profile bootstrap) is NOT a calibrated interval.
"""
from __future__ import annotations

import numpy as np

W_MIN = 0.35
NO_STOCKOUT, RESCALED, FALLBACK_LOW, IMPUTED = "NO_STOCKOUT", "RESCALED", "FALLBACK_LOW_SHARE", "IMPUTED_FULL_DAY"


def estimate_day(observed: float, available: np.ndarray, profile: np.ndarray, fallback: float,
                 w_min: float = W_MIN) -> dict:
    available = np.asarray(available, dtype=bool)
    profile = np.asarray(profile, dtype=float)
    operating = profile > 0
    if (available | ~operating).all():
        return {"observed": observed, "estimate": observed, "method": NO_STOCKOUT, "share": 1.0}
    W = float(profile[available].sum())
    if W >= w_min:
        return {"observed": observed, "estimate": max(observed, observed / W), "method": RESCALED, "share": W}
    method = IMPUTED if W <= 1e-12 else FALLBACK_LOW
    return {"observed": observed, "estimate": max(observed, float(fallback)), "method": method, "share": W}


def sensitivity_range(observed, available, profile_samples, fallback, w_min=W_MIN):
    """Range of estimates across bootstrap profiles — a SENSITIVITY range, not a confidence interval."""
    ests = [estimate_day(observed, available, p, fallback, w_min)["estimate"] for p in profile_samples]
    return float(np.min(ests)), float(np.max(ests))


def dow_fallback(history_totals, history_weekdays, history_fully_available, weekday: int) -> float:
    t = np.asarray(history_totals, dtype=float)
    wd = np.asarray(history_weekdays, dtype=int)
    fa = np.asarray(history_fully_available, dtype=bool)
    same = t[fa & (wd == weekday)]
    if same.size:
        return float(same.mean())
    allfa = t[fa]
    return float(allfa.mean()) if allfa.size else float(np.mean(t)) if t.size else 0.0
