"""Auditable lot-level inventory engine (one store × one SKU).

States: SELLABLE, HOLD, DISPOSED (expired / expired-in-hold / rejected), EXITED (sold).
Per-lot ledgers (all flows non-negative integers):
    sellable = R_pass + REL            - SOLD - W - H - A_minus
    hold     = R_fail + H + A_plus     - REL - REJ - WH
    lot invariant: R_pass + R_fail + A_plus = SOLD + W + WH + REJ + A_minus + sellable + hold
Daily event order (primary): receipt -> eligibility gate -> hourly issue -> expiry (sellable W, hold WH) -> close.
Robustness variant "pull_at_start": lots on their last sellable day are expired at the START of the day, except
same-day receipts when DEC-008 option A is in force.
FEFO key: (last_sellable_day, receipt_day, receipt_seq, lot_id) — tuple comparison, never a numeric composite.
FIFO key: (receipt_day, receipt_seq, lot_id). Freshest-first (customer picking): reverse of FEFO.
"""
from __future__ import annotations

from dataclasses import dataclass, field


class InventoryError(RuntimeError):
    pass


class UnverifiedLotError(ValueError):
    """Release attempted on a lot whose identity/expiry has not been verified by a named person (DEC-007)."""


class ApprovalRequired(PermissionError):
    pass


FLOW_KEYS = ("R_pass", "R_fail", "REL", "H", "A_plus", "A_minus", "SOLD", "W", "WH", "REJ")


@dataclass
class Lot:
    lot_id: str
    sku: str
    store: str
    receipt_day: int
    receipt_seq: int
    qty_received: int
    unit_cost: float
    last_sellable_day: int
    expiry_verified: bool = True
    synthetic: bool = False
    provenance: str = "SIMULATED"
    believed_last_sellable_day: int | None = None       # planner's view (shelf-life misinformation scenario)
    sellable: int = 0
    hold: int = 0
    flows: dict = field(default_factory=lambda: {k: 0 for k in FLOW_KEYS})
    history: list = field(default_factory=list)
    sold_life_days: int = 0                              # sum over sold units of remaining life at sale

    def remaining_life(self, day: int) -> int:
        return self.last_sellable_day - day + 1

    def fefo_key(self):
        return (self.last_sellable_day, self.receipt_day, self.receipt_seq, self.lot_id)

    def fifo_key(self):
        return (self.receipt_day, self.receipt_seq, self.lot_id)

    def log(self, day, hour, event, qty, actor=None):
        self.history.append((day, hour, event, int(qty), actor))

    @property
    def disposed(self) -> int:
        f = self.flows
        return f["W"] + f["WH"] + f["REJ"]

    def check(self):
        f = self.flows
        s = f["R_pass"] + f["REL"] - f["SOLD"] - f["W"] - f["H"] - f["A_minus"]
        q = f["R_fail"] + f["H"] + f["A_plus"] - f["REL"] - f["REJ"] - f["WH"]
        if s != self.sellable or q != self.hold:
            raise InventoryError(f"lot {self.lot_id}: ledger mismatch sellable {self.sellable} vs {s}, hold {self.hold} vs {q}")
        if self.sellable < 0 or self.hold < 0 or any(v < 0 for v in f.values()):
            raise InventoryError(f"lot {self.lot_id}: negative quantity {f} sellable={self.sellable} hold={self.hold}")
        lhs = f["R_pass"] + f["R_fail"] + f["A_plus"]
        rhs = f["SOLD"] + f["W"] + f["WH"] + f["REJ"] + f["A_minus"] + self.sellable + self.hold
        if lhs != rhs:
            raise InventoryError(f"lot {self.lot_id}: conservation broken {lhs} != {rhs}")


@dataclass
class Order:
    order_id: str
    placed_day: int
    qty: int
    arrival_day: int
    rsl_true: int
    rsl_believed: int
    reason: str
    excess_over_cap: float = 0.0
    capacity_truncated: bool = False


class Inventory:
    def __init__(self, store: str, sku: str, unit_cost: float, rule: str = "FEFO", pull_at_start: bool = False,
                 exempt_same_day: bool = True):
        if rule not in ("FEFO", "FIFO"):
            raise ValueError(rule)
        self.store, self.sku, self.unit_cost = store, sku, float(unit_cost)
        self.rule = rule
        self.pull_at_start = pull_at_start
        self.exempt_same_day = exempt_same_day
        self.lots: dict[str, Lot] = {}
        self.pipeline: list[Order] = []
        self.received_orders: list[Order] = []
        self._seq: dict[int, int] = {}
        self._n_lots = 0
        self._n_adj = 0
        self.day = 0

    # ------------------------------------------------------------------ helpers
    def _new_lot_id(self, day):
        self._n_lots += 1
        return f"{self.store}|{self.sku}|L{self._n_lots:05d}"

    def _next_seq(self, day):
        self._seq[day] = self._seq.get(day, 0) + 1
        return self._seq[day]

    def sellable_lots(self, day: int):
        return [l for l in self.lots.values() if l.sellable > 0 and l.last_sellable_day >= day]

    def total_sellable(self) -> int:
        return sum(l.sellable for l in self.lots.values())

    def total_hold(self) -> int:
        return sum(l.hold for l in self.lots.values())

    def value_at_cost(self) -> float:
        return sum((l.sellable + l.hold) * l.unit_cost for l in self.lots.values())

    # ------------------------------------------------------------------ inbound
    def add_opening_lot(self, qty, last_sellable_day, unit_cost=None, receipt_day=0, lot_id=None, receipt_seq=None):
        lid = lot_id or self._new_lot_id(receipt_day)
        lot = Lot(lid, self.sku, self.store, receipt_day, receipt_seq or self._next_seq(receipt_day), int(qty),
                  float(unit_cost if unit_cost is not None else self.unit_cost), int(last_sellable_day),
                  believed_last_sellable_day=int(last_sellable_day))
        self.lots[lid] = lot
        self._gate(lot, max(receipt_day, 1) if receipt_day == 0 else receipt_day)
        return lid

    def _gate(self, lot: Lot, day: int):
        """Conservative demonstration eligibility constraint: a lot already past its last sellable day on receipt
        goes to HOLD (never sellable). This is not a food-safety determination."""
        if lot.last_sellable_day >= day:
            lot.sellable += lot.qty_received
            lot.flows["R_pass"] += lot.qty_received
            lot.log(day, None, "RECEIVED_SELLABLE", lot.qty_received)
        else:
            lot.hold += lot.qty_received
            lot.flows["R_fail"] += lot.qty_received
            lot.log(day, None, "RECEIVED_OUTSIDE_ELIGIBILITY_TO_HOLD", lot.qty_received)

    def place_order(self, order: Order):
        if order.qty < 0:
            raise InventoryError("negative order")
        if order.qty > 0:
            self.pipeline.append(order)

    def receive(self, day: int) -> list:
        due = sorted([o for o in self.pipeline if o.arrival_day == day], key=lambda o: (o.placed_day, o.order_id))
        lots = []
        for o in due:
            self.pipeline.remove(o)
            self.received_orders.append(o)
            lid = self._new_lot_id(day)
            lot = Lot(lid, self.sku, self.store, day, self._next_seq(day), o.qty, self.unit_cost,
                      day + o.rsl_true - 1, believed_last_sellable_day=day + o.rsl_believed - 1)
            self.lots[lid] = lot
            self._gate(lot, day)
            lots.append(lot)
        return lots

    # ------------------------------------------------------------------ issuing
    def start_of_day(self, day: int) -> int:
        self.day = day
        pulled = 0
        if self.pull_at_start:
            for l in self.lots.values():
                if l.sellable and l.last_sellable_day == day and not (self.exempt_same_day and l.receipt_day == day):
                    l.flows["W"] += l.sellable
                    l.log(day, 0, "PULLED_START_OF_LAST_DAY", l.sellable)
                    pulled += l.sellable
                    l.sellable = 0
        return pulled

    def issue(self, day: int, hour: int, demand: int, fresh_pickers: int = 0) -> dict:
        """Serve `demand` units this hour. `fresh_pickers` of them take the freshest lots first; the rest FEFO/FIFO.
        Fresh pickers are served first within the hour (documented convention)."""
        if fresh_pickers > demand or demand < 0:
            raise InventoryError("invalid demand split")
        available_at_start = any(l.sellable > 0 and l.last_sellable_day >= day for l in self.lots.values())
        sold = 0
        lots = self.sellable_lots(day)
        fresh_order = sorted(lots, key=Lot.fefo_key, reverse=True)
        base_order = sorted(lots, key=Lot.fefo_key if self.rule == "FEFO" else Lot.fifo_key)
        for want, order in ((fresh_pickers, fresh_order), (demand - fresh_pickers, base_order)):
            for l in order:
                if want == 0:
                    break
                take = min(want, l.sellable)
                if take <= 0:
                    continue
                l.sellable -= take
                l.flows["SOLD"] += take
                l.sold_life_days += take * l.remaining_life(day)
                l.log(day, hour, "SOLD", take)
                want -= take
                sold += take
        return {"sold": sold, "lost": demand - sold, "available_at_start": available_at_start}

    # ------------------------------------------------------------------ end of day
    def expire(self, day: int) -> dict:
        w = wh = 0
        for l in self.lots.values():
            if l.sellable and l.last_sellable_day <= day:
                l.flows["W"] += l.sellable
                l.log(day, 23, "EXPIRED", l.sellable)
                w += l.sellable
                l.sellable = 0
            if l.hold and l.last_sellable_day <= day:
                l.flows["WH"] += l.hold
                l.log(day, 23, "EXPIRED_IN_HOLD", l.hold)
                wh += l.hold
                l.hold = 0
        return {"W": w, "WH": wh}

    # ------------------------------------------------------------------ hold / QA (named human approval)
    def move_to_hold(self, lot_id, n, day, reason="QA_CONCERN"):
        l = self.lots[lot_id]
        if not 0 <= n <= l.sellable:
            raise InventoryError("cannot hold more than sellable")
        l.sellable -= n; l.hold += n; l.flows["H"] += n
        l.log(day, None, f"TO_HOLD:{reason}", n)

    def resolve_identity(self, lot_id, verified_last_sellable_day: int, by: str, day: int):
        if not by or len(by.strip()) < 3:
            raise ApprovalRequired("identity resolution requires a named person")
        l = self.lots[lot_id]
        l.last_sellable_day = int(verified_last_sellable_day)
        l.believed_last_sellable_day = int(verified_last_sellable_day)
        l.expiry_verified = True
        l.log(day, None, "IDENTITY_RESOLVED", 0, by)

    def release(self, lot_id, n, by: str, day: int):
        if not by or len(by.strip()) < 3:
            raise ApprovalRequired("release requires a named approver")
        l = self.lots[lot_id]
        if not l.expiry_verified:
            raise UnverifiedLotError(f"lot {lot_id} has an unverified (copied) expiry — resolve identity first")
        if l.last_sellable_day < day:
            raise ValueError("cannot release out-of-date stock")
        if not 0 <= n <= l.hold:
            raise InventoryError("cannot release more than held")
        l.hold -= n; l.sellable += n; l.flows["REL"] += n
        l.log(day, None, "RELEASED", n, by)

    def reject(self, lot_id, n, by: str, day: int):
        if not by or len(by.strip()) < 3:
            raise ApprovalRequired("rejection requires a named approver")
        l = self.lots[lot_id]
        if not 0 <= n <= l.hold:
            raise InventoryError("cannot reject more than held")
        l.hold -= n; l.flows["REJ"] += n
        l.log(day, None, "REJECTED", n, by)

    # ------------------------------------------------------------------ count corrections
    def adjust_minus(self, n, day):
        """Negative count correction: removed from sellable stock in issuing order (documented convention)."""
        remaining = n
        for l in sorted(self.sellable_lots(day) + [x for x in self.lots.values() if x.sellable and x.last_sellable_day < day],
                        key=Lot.fefo_key):
            take = min(remaining, l.sellable)
            if take:
                l.sellable -= take; l.flows["A_minus"] += take
                l.log(day, None, "COUNT_ADJUST_MINUS", take)
                remaining -= take
            if remaining == 0:
                break
        return n - remaining

    def adjust_plus(self, n, day) -> str | None:
        """Positive count correction (BIS-D18 + DEC-007): synthetic lot copying the earliest open expiry and its
        cost, routed to HOLD, expiry flagged UNVERIFIED (cannot be released until resolved)."""
        if n <= 0:
            return None
        ref_pool = [l for l in self.lots.values() if (l.sellable + l.hold) > 0 and not l.synthetic] or \
                   [l for l in self.lots.values() if not l.synthetic]
        if not ref_pool:
            last, cost = day, self.unit_cost
        else:
            ref = min(ref_pool, key=Lot.fefo_key)
            last, cost = ref.last_sellable_day, ref.unit_cost
        self._n_adj += 1
        lid = f"{self.store}|{self.sku}|ADJ{self._n_adj:04d}"
        lot = Lot(lid, self.sku, self.store, day, self._next_seq(day), 0, cost, last, expiry_verified=False,
                  synthetic=True, believed_last_sellable_day=last)
        lot.hold = n
        lot.flows["A_plus"] = n
        lot.log(day, None, "COUNT_ADJUST_PLUS_TO_HOLD_UNVERIFIED_EXPIRY", n)
        self.lots[lid] = lot
        return lid

    # ------------------------------------------------------------------ audit
    def check(self, day: int | None = None):
        for l in self.lots.values():
            l.check()
            if day is not None and l.sellable > 0 and l.last_sellable_day < day:
                raise InventoryError(f"lot {l.lot_id} out of date but sellable on day {day}")

    def totals(self) -> dict:
        t = {k: 0 for k in FLOW_KEYS}
        for l in self.lots.values():
            for k in FLOW_KEYS:
                t[k] += l.flows[k]
        t["sellable"] = self.total_sellable()
        t["hold"] = self.total_hold()
        return t
