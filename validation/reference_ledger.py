"""
Reference ledger — Before It Spoils pre-development validation package.

PURPOSE: a deliberately small, readable ORACLE that implements the frozen ledger equations (§2 of the validation
package) so that acceptance tests (AT-01 … AT-09) can be checked independently of the future simulator and of the
Excel workbook. It is NOT the production simulator: one location, deterministic demand, no forecasting, no policies
beyond the order-rounding rule.

Frozen equations implemented here
  Sellable ledger per lot b, day t:
      S_close = S_open + R_pass + T_in + REL + A_plus − SOLD − T_out − W − H − A_minus
  Hold ledger per lot:   H_close = H_open + R_fail + H − REL − REJ
  Disposed (cumulative): W + REJ (never re-enters)
  Lot invariant:         received + ΣA_plus = ΣSOLD + ΣT_out + ΣW + ΣREJ + ΣA_minus + S_close + H_close
  Event order per day:   receipt → eligibility gate → issue (FEFO/FIFO, unique key) → expiry → close
  Accounting (at lot unit cost c_b):
      opening@cost + receipts@cost + A_plus@cost
          = COGS + write-off(W) + reject(REJ)@cost + A_minus@cost + closing(sellable+hold)@cost
      Contribution = Revenue − COGS − write-off − reject@cost − disposal − holding − logistics
      Lost-sales margin = memo only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class Lot:
    lot_id: str
    receipt_day: int            # 0 = opening stock
    receipt_seq: int            # same-day receipt order (tie-break)
    units: int
    last_sellable_day: int      # sellable through the end of this day
    unit_cost: float
    passes_gate: bool = True    # eligibility gate result at receipt (False → Hold)
    synthetic: bool = False     # True for A_plus attribution lots
    # ledger state
    sellable: int = 0
    hold: int = 0
    received: bool = False
    flows: dict = field(default_factory=lambda: {k: 0 for k in
                        ("R_pass", "R_fail", "T_in", "REL", "A_plus", "SOLD", "T_out", "W", "H", "REJ", "A_minus")})

    def key(self, rule: str):
        if rule == "FEFO":
            return (self.last_sellable_day, self.receipt_day, self.receipt_seq, self.lot_id)
        if rule == "FIFO":
            return (self.receipt_day, self.receipt_seq, self.lot_id)
        raise ValueError(rule)


class Ledger:
    def __init__(self, lots, price, disposal_cost=0.0, holding_rate_per_day=0.0):
        self.lots = {l.lot_id: l for l in lots}
        if len(self.lots) != len(lots):
            raise ValueError("lot IDs must be unique")
        self.price = price
        self.disposal_cost = disposal_cost
        self.h = holding_rate_per_day
        self.day = 0
        self.demand_total = 0
        self.lost_total = 0
        self.holding_cost = 0.0
        self.opening_at_cost = 0.0
        self.daily = []
        for l in lots:
            if l.receipt_day == 0:
                self._receive(l, opening=True)

    # ------------------------------------------------------------------ flows
    def _receive(self, l: Lot, opening=False):
        if l.received:
            return
        l.received = True
        if opening:
            self.opening_at_cost += l.units * l.unit_cost
        if l.passes_gate and l.last_sellable_day >= max(self.day, 1 if opening else self.day):
            l.sellable += l.units
            l.flows["R_pass"] += l.units
        else:
            l.hold += l.units
            l.flows["R_fail"] += l.units

    def move_to_hold(self, lot_id, n):
        l = self.lots[lot_id]
        if not 0 <= n <= l.sellable:
            raise ValueError("cannot hold more than sellable")
        l.sellable -= n; l.hold += n; l.flows["H"] += n

    def release(self, lot_id, n, approved_by: str):
        """QA release: human, logged, and only if still within date."""
        if not approved_by:
            raise PermissionError("release requires a named human approver")
        l = self.lots[lot_id]
        if l.last_sellable_day < self.day:
            raise ValueError("cannot release out-of-date stock")
        if not 0 <= n <= l.hold:
            raise ValueError("cannot release more than held")
        l.hold -= n; l.sellable += n; l.flows["REL"] += n

    def reject(self, lot_id, n, approved_by: str):
        if not approved_by:
            raise PermissionError("rejection requires a named human approver")
        l = self.lots[lot_id]
        if not 0 <= n <= l.hold:
            raise ValueError("cannot reject more than held")
        l.hold -= n; l.flows["REJ"] += n

    def adjust_minus(self, n, rule="FEFO"):
        """Negative count correction: removed from sellable stock in issuing order (documented convention)."""
        for l in self._sellable_in_order(rule):
            take = min(n, l.sellable)
            l.sellable -= take; l.flows["A_minus"] += take; n -= take
            if n == 0:
                return
        if n:
            raise ValueError("adjustment exceeds sellable stock")

    def adjust_plus(self, n, sku_lots=None):
        """Positive count correction (frozen rule BIS-D18): book to a synthetic lot that copies the EARLIEST expiry
        and unit cost among open lots, and route it to HOLD (never directly sellable)."""
        open_lots = [l for l in self.lots.values() if l.received and (l.sellable + l.hold) > 0 and not l.synthetic] \
            or [l for l in self.lots.values() if l.received and not l.synthetic]
        ref = min(open_lots, key=lambda l: (l.last_sellable_day, l.receipt_day, l.receipt_seq, l.lot_id))
        lid = f"ADJ+{self.day}-{len([x for x in self.lots if x.startswith('ADJ+')])}"
        syn = Lot(lid, self.day, 99, n, ref.last_sellable_day, ref.unit_cost, synthetic=True)
        syn.received = True
        syn.hold = n
        syn.flows["A_plus"] = n
        self.lots[lid] = syn
        return lid

    def _sellable_in_order(self, rule):
        return sorted((l for l in self.lots.values() if l.sellable > 0), key=lambda l: l.key(rule))

    # ------------------------------------------------------------------ one day
    def step(self, demand: int, rule="FEFO"):
        self.day += 1
        t = self.day
        for l in sorted(self.lots.values(), key=lambda l: (l.receipt_day, l.receipt_seq, l.lot_id)):   # 1 receipt + gate
            if not l.received and l.receipt_day == t:
                self._receive(l)
        remaining = demand                                          # 2 issue in unique-key order
        sold_today = 0
        for l in self._sellable_in_order(rule):
            if l.last_sellable_day < t:
                continue
            take = min(remaining, l.sellable)
            l.sellable -= take; l.flows["SOLD"] += take
            remaining -= take; sold_today += take
            if remaining == 0:
                break
        lost = demand - sold_today
        wasted = 0
        for l in self.lots.values():                                # 3 expiry
            if l.sellable and l.last_sellable_day <= t:
                l.flows["W"] += l.sellable; wasted += l.sellable; l.sellable = 0
        # holding cost on closing sellable + hold units at cost
        self.holding_cost += self.h * sum((l.sellable + l.hold) * l.unit_cost for l in self.lots.values())
        self.demand_total += demand
        self.lost_total += lost
        self.daily.append({"day": t, "demand": demand, "sold": sold_today, "lost": lost, "wasted": wasted,
                           "closing_sellable": sum(l.sellable for l in self.lots.values()),
                           "closing_hold": sum(l.hold for l in self.lots.values())})
        self.check_invariants()
        return self.daily[-1]

    # ------------------------------------------------------------------ checks and totals
    def check_invariants(self):
        for l in self.lots.values():
            f = l.flows
            received = f["R_pass"] + f["R_fail"]
            lhs = received + f["A_plus"]
            rhs = f["SOLD"] + f["T_out"] + f["W"] + f["REJ"] + f["A_minus"] + l.sellable + l.hold
            if lhs != rhs:
                raise AssertionError(f"lot {l.lot_id} conservation broken: {lhs} != {rhs}")
            if l.sellable < 0 or l.hold < 0:
                raise AssertionError(f"lot {l.lot_id} negative state")
            if l.sellable > 0 and l.last_sellable_day < self.day:
                raise AssertionError(f"lot {l.lot_id} out-of-date stock still sellable")

    def totals(self):
        L = list(self.lots.values())
        s = lambda k: sum(l.flows[k] for l in L)
        cost = lambda k: sum(l.flows[k] * l.unit_cost for l in L)
        opening_units = sum(l.units for l in L if l.receipt_day == 0)
        receipts_units = sum(l.units for l in L if l.received and l.receipt_day > 0 and not l.synthetic)
        receipts_cost = sum(l.units * l.unit_cost for l in L if l.received and l.receipt_day > 0 and not l.synthetic)
        closing_units = sum(l.sellable + l.hold for l in L)
        closing_cost = sum((l.sellable + l.hold) * l.unit_cost for l in L)
        revenue = s("SOLD") * self.price
        cogs = cost("SOLD")
        write_off = cost("W")
        reject_cost = cost("REJ")
        disposal = (s("W") + s("REJ")) * self.disposal_cost
        contribution = revenue - cogs - write_off - reject_cost - disposal - self.holding_cost
        return {
            "units": {"opening": opening_units, "received": receipts_units, "sold": s("SOLD"), "wasted": s("W"),
                      "rejected": s("REJ"), "A_plus": s("A_plus"), "A_minus": s("A_minus"), "closing": closing_units,
                      "demand": self.demand_total, "lost": self.lost_total},
            "aed": {"revenue": revenue, "cogs": cogs, "write_off": write_off, "reject_at_cost": reject_cost,
                    "disposal": disposal, "holding": self.holding_cost, "contribution": contribution,
                    "opening_at_cost": self.opening_at_cost, "receipts_at_cost": receipts_cost,
                    "A_plus_at_cost": cost("A_plus"), "A_minus_at_cost": cost("A_minus"),
                    "closing_at_cost": closing_cost,
                    "memo_lost_sales_margin": self.lost_total * (self.price - (cogs / s("SOLD") if s("SOLD") else 0))},
        }

    def cost_identity_holds(self, tol=1e-9):
        a = self.totals()["aed"]
        lhs = a["opening_at_cost"] + a["receipts_at_cost"] + a["A_plus_at_cost"]
        rhs = a["cogs"] + a["write_off"] + a["reject_at_cost"] + a["A_minus_at_cost"] + a["closing_at_cost"]
        return abs(lhs - rhs) <= tol


def withdrawn_rev01_cost(totals, unit_cost, disposal_cost):
    """Revision 01 §16 cost, as written: c·(opening+receipts) + w·W with w = c + disposal. Kept ONLY to demonstrate the
    double count; never used as an objective."""
    u = totals["units"]
    return unit_cost * (u["opening"] + u["received"]) + u["wasted"] * (unit_cost + disposal_cost)


# ============================================================================ frozen order-rounding rule (R-CP)
def feasible_quantities(q_max, case_pack, moq):
    """All feasible order quantities up to q_max: 0 or a multiple of case_pack that is ≥ MOQ."""
    out = [0]
    n = max(1, math.ceil(moq / case_pack)) if moq > 0 else 1
    while n * case_pack <= q_max:
        out.append(n * case_pack); n += 1
    return out


def round_order(q_raw, case_pack, moq, cap=math.inf, cover_gap=False, tau=0.5):
    """Frozen rule R-CP (validation package §3).

    q_raw      continuous policy quantity (for capped policies q_raw ≤ cap already)
    cap        freshness cap (math.inf for uncapped policies P0, P1, P2a)
    cover_gap  True if projected sellable stock at the new lot's arrival < that day's mean demand (ASSUMED floor)
    tau        tolerated cap overshoot as a fraction of one case pack (frozen 0.5)

    Returns (quantity, reason_code). Reason codes feed Waste Anatomy attribution.
    """
    if q_raw <= 0:
        return 0, "NO_NEED"
    m = max(1, math.ceil(moq / case_pack)) if moq > 0 else 1
    q_hi = max(m, math.ceil(q_raw / case_pack)) * case_pack           # smallest feasible ≥ q_raw
    n_lo = math.floor(q_raw / case_pack)
    q_lo = n_lo * case_pack if n_lo >= m else 0                        # largest feasible ≤ q_raw (may be 0)
    if math.isinf(cap):
        return q_hi, ("MOQ_ROUND_UP" if q_hi == m * case_pack and q_raw < m * case_pack else "PACK_ROUND_UP")
    if q_hi <= cap + tau * case_pack:
        return q_hi, "WITHIN_CAP_TOLERANCE" if q_hi > cap else "WITHIN_CAP"
    if q_lo > 0:
        return q_lo, "ROUNDED_DOWN_BY_CAP"
    if cover_gap:
        return q_hi, "CAP_OVERRIDE_FOR_AVAILABILITY"
    return 0, "DEFERRED_BY_CAP"
