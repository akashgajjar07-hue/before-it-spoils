"""Financial ledger: one consistent contribution objective; cost identity tested on every window.

Currency: AED. Internal arithmetic in float64; identity tolerance 1e-6 AED. Reported values are rounded half-up to
2 decimals only at export (exports.fmt). Payment convention (ASSUMED): units are paid on receipt, so paid = received.

Window identity (Sellable AND Hold balances at both boundaries):
  opening(S+Q)@cost + receipts@cost + A+@cost = COGS + write-off(W+WH)@cost + REJ@cost + A-@cost + closing(S+Q)@cost
Contribution = Revenue - COGS - write-off - REJ@cost - disposal - holding - logistics  [- A-@cost + A+@cost under DEC-002 A]
Memo only (never deducted): lost-sales margin, markdown revenue reduction (markdown out of MVP).
"""
from __future__ import annotations

from ..inventory.engine import FLOW_KEYS

TOL = 1e-6


def snapshot(inv) -> dict:
    units = {k: 0 for k in FLOW_KEYS}
    cost = {k: 0.0 for k in FLOW_KEYS}
    s_u = q_u = 0
    s_c = q_c = 0.0
    for l in inv.lots.values():
        for k in FLOW_KEYS:
            units[k] += l.flows[k]
            cost[k] += l.flows[k] * l.unit_cost
        s_u += l.sellable; q_u += l.hold
        s_c += l.sellable * l.unit_cost; q_c += l.hold * l.unit_cost
    return {"units": units, "cost": cost, "sellable_units": s_u, "hold_units": q_u,
            "sellable_cost": s_c, "hold_cost": q_c}


def window(start: dict, end: dict, revenue: float, holding: float, disposal_per_unit: float,
           ordered_units: int, logistics: float = 0.0, include_adjustments: bool = True,
           lost_units: int = 0, price: float = 0.0, unit_cost: float = 0.0) -> dict:
    du = {k: end["units"][k] - start["units"][k] for k in FLOW_KEYS}
    dc = {k: end["cost"][k] - start["cost"][k] for k in FLOW_KEYS}
    opening_cost = start["sellable_cost"] + start["hold_cost"]
    closing_cost = end["sellable_cost"] + end["hold_cost"]
    receipts_units = du["R_pass"] + du["R_fail"]
    receipts_cost = dc["R_pass"] + dc["R_fail"]
    cogs = dc["SOLD"]
    write_off = dc["W"] + dc["WH"]
    reject_cost = dc["REJ"]
    disposal = (du["W"] + du["WH"] + du["REJ"]) * disposal_per_unit
    lhs = opening_cost + receipts_cost + dc["A_plus"]
    rhs = cogs + write_off + reject_cost + dc["A_minus"] + closing_cost
    contribution = revenue - cogs - write_off - reject_cost - disposal - holding - logistics
    if include_adjustments:
        contribution += dc["A_plus"] - dc["A_minus"]
    return {
        "revenue": revenue, "cogs": cogs, "write_off_expiry": dc["W"], "write_off_expired_in_hold": dc["WH"],
        "write_off": write_off, "reject_at_cost": reject_cost, "disposal": disposal, "holding": holding,
        "logistics": logistics, "adjust_plus_at_cost": dc["A_plus"], "adjust_minus_at_cost": dc["A_minus"],
        "adjustments_in_contribution": include_adjustments, "contribution": contribution,
        "opening_sellable_cost": start["sellable_cost"], "opening_hold_cost": start["hold_cost"],
        "closing_sellable_cost": end["sellable_cost"], "closing_hold_cost": end["hold_cost"],
        "terminal_inventory_cost": closing_cost, "receipts_cost": receipts_cost,
        "procurement": {"ordered_units": ordered_units, "received_units": receipts_units, "paid_units": receipts_units,
                        "paid_aed": receipts_cost, "payment_convention": "ASSUMED: paid on receipt"},
        "memo_lost_sales_margin": lost_units * (price - unit_cost),
        "identity": {"lhs": lhs, "rhs": rhs, "holds": abs(lhs - rhs) <= TOL},
        "units": du, "opening_units": {"sellable": start["sellable_units"], "hold": start["hold_units"]},
        "closing_units": {"sellable": end["sellable_units"], "hold": end["hold_units"]},
    }


def withdrawn_rev01_cost(opening_units, received_units, wasted_units, unit_cost, disposal):
    """Revision 01 §16 cost (c·(opening+receipts) + w·W with w = c + disposal). Demonstration only: double counts."""
    return unit_cost * (opening_units + received_units) + wasted_units * (unit_cost + disposal)
