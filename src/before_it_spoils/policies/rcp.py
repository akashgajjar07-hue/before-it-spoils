"""Frozen order-rounding rule R-CP (validation package §4). Must agree with validation/reference_ledger.round_order
on every input (tested). Reason codes are exposed verbatim."""
from __future__ import annotations

import math

REASONS = ("NO_NEED", "PACK_ROUND_UP", "MOQ_ROUND_UP", "WITHIN_CAP", "WITHIN_CAP_TOLERANCE", "ROUNDED_DOWN_BY_CAP",
           "CAP_OVERRIDE_FOR_AVAILABILITY", "DEFERRED_BY_CAP")
TAU = 0.5


def round_order(q_raw, case_pack, moq, cap=math.inf, cover_gap=False, tau=TAU):
    if q_raw <= 0:
        return 0, "NO_NEED"
    m = max(1, math.ceil(moq / case_pack)) if moq > 0 else 1
    q_hi = max(m, math.ceil(q_raw / case_pack)) * case_pack
    n_lo = math.floor(q_raw / case_pack)
    q_lo = n_lo * case_pack if n_lo >= m else 0
    if math.isinf(cap):
        return q_hi, ("MOQ_ROUND_UP" if q_hi == m * case_pack and q_raw < m * case_pack else "PACK_ROUND_UP")
    if q_hi <= cap + tau * case_pack:
        return q_hi, "WITHIN_CAP_TOLERANCE" if q_hi > cap else "WITHIN_CAP"
    if q_lo > 0:
        return q_lo, "ROUNDED_DOWN_BY_CAP"
    if cover_gap:
        return q_hi, "CAP_OVERRIDE_FOR_AVAILABILITY"
    return 0, "DEFERRED_BY_CAP"


def classify(q, q_raw, cap, reason, case_pack, tau=TAU) -> dict:
    """Separate the order into below-cap, tolerance excess, override excess, rounding excess."""
    out = {"below_cap": 0.0, "tolerance_excess": 0.0, "override_excess": 0.0, "pack_moq_excess": 0.0,
           "deferred": reason == "DEFERRED_BY_CAP"}
    if math.isinf(cap):
        out["pack_moq_excess"] = max(0.0, q - q_raw)
        return out
    out["below_cap"] = min(q, cap)
    if reason == "WITHIN_CAP_TOLERANCE":
        out["tolerance_excess"] = q - cap
    elif reason == "CAP_OVERRIDE_FOR_AVAILABILITY":
        out["override_excess"] = q - cap
    effective_limit = cap + tau * case_pack
    out["effective_limit"] = effective_limit
    out["within_effective_limit"] = q <= effective_limit + 1e-9 or reason == "CAP_OVERRIDE_FOR_AVAILABILITY"
    return out


def largest_feasible_at_most(limit, case_pack, moq):
    if limit <= 0:
        return 0
    m = max(1, math.ceil(moq / case_pack)) if moq > 0 else 1
    n = math.floor(limit / case_pack)
    return n * case_pack if n >= m else 0
