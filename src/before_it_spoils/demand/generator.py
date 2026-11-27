"""Integer demand for the SIMULATOR layer only (never fitted to FreshRetailNet's normalised sales).

Two-stage design (DEC-003):
  daily total   D_t ~ NB(mean m_t, dispersion k)  with  Var[D_t] = m_t + m_t^2 / k,  Poisson as k -> inf
                drawn as Poisson(Gamma(shape=k, scale=m_t/k)) — always exactly two draws per day (one for Poisson)
  hourly counts (D_t,0..D_t,23) ~ Multinomial(D_t, w_t(h))
The intraday profile w only allocates the total, so changing it can never change the daily distribution.
"""
from __future__ import annotations

import math

import numpy as np

HOURS = 24


def k_from_cv(mean: float, cv: float) -> float:
    """NB dispersion implied by a coefficient of variation: CV^2 = 1/m + 1/k. Poisson if CV^2 <= 1/m."""
    excess = cv * cv - 1.0 / mean
    return math.inf if excess <= 1e-12 else 1.0 / excess


def resolve_k(mean: float, cv: float, dispersion) -> float:
    if dispersion in ("cv_implied", None):
        return k_from_cv(mean, cv)
    if dispersion == "poisson":
        return math.inf
    return float(dispersion)


def nb_pmf_upto(mean: float, k: float, n_max: int) -> np.ndarray:
    if math.isinf(k):
        logp = np.array([-mean + i * math.log(mean) - math.lgamma(i + 1) for i in range(n_max + 1)]) if mean > 0 \
            else np.array([0.0] + [-np.inf] * n_max)
    else:
        p = k / (k + mean)
        logp = np.array([math.lgamma(i + k) - math.lgamma(k) - math.lgamma(i + 1) + k * math.log(p)
                         + (i * math.log(1 - p) if mean > 0 else (0.0 if i == 0 else -np.inf)) for i in range(n_max + 1)])
    return np.exp(logp)


def nb_quantile(mean: float, k: float, q: float) -> int:
    n_max = int(mean + 20 * math.sqrt(mean + (mean * mean / k if not math.isinf(k) else 0)) + 20)
    cdf = np.cumsum(nb_pmf_upto(mean, k, n_max))
    idx = int(np.searchsorted(cdf, q - 1e-12))
    return min(idx, n_max)


def draw_daily(rng: np.random.Generator, mean: float, k: float) -> int:
    if mean <= 0:
        rng.random()
        return 0
    if math.isinf(k):
        rng.random()                       # keep a constant 2 draws/day so streams stay aligned across k settings
        return int(rng.poisson(mean))
    lam = rng.gamma(shape=k, scale=mean / k)
    return int(rng.poisson(lam))


def shift_profile(w: np.ndarray, hours: int) -> np.ndarray:
    """Move demand `hours` earlier: w'(h) = w(h + hours); demand that would fall before hour 0 is folded into the
    first operating hour. Total weight preserved, then renormalised."""
    if hours == 0:
        return w.copy()
    out = np.zeros_like(w)
    for h in range(HOURS):
        out[max(0, h - hours)] += w[h]
    first_open = int(np.argmax(w > 0)) if (w > 0).any() else 0
    early = out[:first_open].sum()
    out[:first_open] = 0
    out[first_open] += early
    return out / out.sum()


class DemandModel:
    """One store-SKU. weekday(t) = (t - 1) % 7 with day 1 = Monday (ASSUMED calendar origin)."""

    def __init__(self, mean_daily: float, k: float, dow_index, hourly_profile, shift_hours: int = 0,
                 shift_quantile: float = 0.8, step: dict | None = None):
        self.m = float(mean_daily)
        self.k = k
        self.dow = np.asarray(dow_index, dtype=float)
        self.dow = self.dow / self.dow.mean()
        w = np.asarray(hourly_profile, dtype=float)
        self.w = w / w.sum()
        self.w_shift = shift_profile(self.w, shift_hours) if shift_hours else self.w
        self.shift_hours = shift_hours
        self.step = step or {}               # {"from_day": int, "factor": float}
        self._q = {}
        self.shift_quantile = shift_quantile

    def mean_for(self, day: int) -> float:
        m = self.m * self.dow[(day - 1) % 7]
        if self.step and day >= self.step["from_day"]:
            m *= self.step["factor"]
        return m

    def threshold(self, mean: float) -> int:
        key = round(mean, 6)
        if key not in self._q:
            self._q[key] = nb_quantile(mean, self.k, self.shift_quantile)
        return self._q[key]

    def draw(self, day: int, rng_daily: np.random.Generator, rng_intraday: np.random.Generator):
        mean = self.mean_for(day)
        total = draw_daily(rng_daily, mean, self.k)
        shifted = bool(self.shift_hours) and total > self.threshold(mean)
        w = self.w_shift if shifted else self.w
        hourly = rng_intraday.multinomial(total, w)
        return total, hourly.astype(np.int64), shifted
