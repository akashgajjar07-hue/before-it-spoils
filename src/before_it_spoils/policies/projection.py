"""Internal cohort projection (sample-average approximation, N = 200 paths, independent RNG stream).

Projects existing sellable lots + confirmed pipeline forward under FEFO with the planner's own demand distribution.
Never uses latent demand or future external random numbers.
Returns: expected outdating over the requested horizon, expected sellable stock at the start of the planned arrival
day, and the freshness cap for a new lot arriving that day with the planned incoming life.
"""
from __future__ import annotations

import math

import numpy as np

from .forecast import nb_params


def _draw(rng, mean, sigma, n):
    m, k = nb_params(mean, sigma)
    if m <= 0:
        return np.zeros(n)
    if math.isinf(k):
        return rng.poisson(m, size=n).astype(float)
    return rng.poisson(rng.gamma(shape=k, scale=m / k, size=n)).astype(float)


def project(day: int, lots, pipeline, means_by_day: dict, sigma: float, rng, n_paths: int,
            outdating_days: list, arrival_day: int, new_last_day: int) -> dict:
    """lots: [(last_day_believed, qty)]; pipeline: [(arrival_day, qty, believed_last_day)];
    means_by_day: {d: forecast mean}; outdating_days: days whose end-of-day outdating counts toward W_hat."""
    horizon_end = max([new_last_day, arrival_day] + list(outdating_days))
    cohorts = [[ld, np.full(n_paths, float(q))] for ld, q in lots if q > 0 and ld > day]
    pending = sorted(pipeline)
    outdated = np.zeros(n_paths)
    window_demand = np.zeros(n_paths)
    issued_ahead = np.zeros(n_paths)
    stock_at_arrival = np.zeros(n_paths)
    for d in range(day + 1, horizon_end + 1):
        for a, q, ld in [p for p in pending if p[0] == d]:
            cohorts.append([ld, np.full(n_paths, float(q))])
        cohorts.sort(key=lambda c: c[0])
        if d == arrival_day:
            stock_at_arrival = sum((c[1] for c in cohorts if c[0] >= d), np.zeros(n_paths))
        dem = _draw(rng, means_by_day.get(d, 0.0), sigma, n_paths)
        if arrival_day <= d <= new_last_day:
            window_demand += dem
        remaining = dem.copy()
        for c in cohorts:
            if c[0] < d:
                continue
            take = np.minimum(remaining, c[1])
            c[1] -= take
            remaining -= take
            if arrival_day <= d <= new_last_day and c[0] <= new_last_day:
                issued_ahead += take
        for c in cohorts:
            if c[0] == d:
                if d in outdating_days:
                    outdated += c[1]
                c[1] = np.zeros(n_paths)
        cohorts = [c for c in cohorts if c[0] > d]
    cap = np.maximum(0.0, window_demand - issued_ahead)
    return {"expected_outdating": float(outdated.mean()), "stock_at_arrival": float(stock_at_arrival.mean()),
            "cap": float(cap.mean()), "window_demand": float(window_demand.mean()),
            "issued_ahead": float(issued_ahead.mean())}
